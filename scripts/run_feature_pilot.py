"""Verify the archived Balanced/A reference, then run five ESCI feature pilots."""

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import platform
from time import perf_counter
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil
import pyarrow.dataset as ds
import scipy
import sklearn
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import confusion_matrix
from sklearn.utils.class_weight import compute_class_weight
from threadpoolctl import threadpool_limits

from esci_features import FIELDS, FieldFeatures, assemble, csr_digest, require


ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports/tables"
DATA = ROOT / "data/processed"
KEY = ["product_id", "product_locale"]
LABELS = ["E", "S", "C", "I"]
CONDITIONS = {
    "PILOT-EXP1": ("title",),
    "PILOT-EXP2": ("title", "brand"),
    "PILOT-EXP3": ("title", "description"),
    "PILOT-EXP5": ("title", "bullet"),
    "PILOT-EXP8": ("title", "brand", "description", "bullet"),
}


def hashes(paths):
    result = {}
    for path in sorted(paths):
        with path.open("rb") as stream:
            result[path.relative_to(ROOT).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def array_digest(array):
    return hashlib.sha256(pd.util.hash_array(array).tobytes()).hexdigest()


def load_pilot(reference):
    saved = pd.read_csv(TABLES / "pilot_secilen_ornekler.csv")
    groups = pd.read_csv(TABLES / "pilot_secilen_gruplar.csv")["query_group"]
    archived = pd.read_csv(TABLES / "token_validation_tahminleri.csv")
    weight_predictions = pd.read_csv(TABLES / "weight_validation_tahminleri.csv")
    require(
        len(saved) == 92_928 and saved["example_id"].is_unique
        and len(groups) == 5000 and groups.is_unique and set(saved["query_group"]) == set(groups),
        "Invalid archived pilot sample",
    )
    columns = ["example_id", "query_id", "query_group", "query", "query_normalized",
               *KEY, "esci_label", "analysis_split"]
    eligible = pd.read_parquet(
        DATA / "us_matches_split.parquet", columns=columns,
        filters=[("analysis_split", "in", ["train", "validation"])],
    )
    require(set(eligible["analysis_split"]) == {"train", "validation"}, "Unexpected data split")
    assignments = eligible[["example_id", "analysis_split"]].sort_values("example_id")
    split_hash = hashlib.sha256(pd.util.hash_pandas_object(assignments, index=False).values.tobytes()).hexdigest()
    require(split_hash == reference["split_sha256"], "Train/validation assignments changed")
    train = eligible.loc[
        eligible["analysis_split"].eq("train") & eligible["query_group"].isin(groups)
    ].reset_index(drop=True)
    validation = eligible.loc[eligible["analysis_split"].eq("validation")].reset_index(drop=True)
    del eligible, assignments
    require(train[["example_id", "query_group"]].sort_values("example_id").reset_index(drop=True).equals(
        saved.sort_values("example_id").reset_index(drop=True)
    ), "Pilot group membership or IDs changed")
    require(array_digest(train["example_id"].to_numpy()) == reference["train_row_order_sha256"]
            and array_digest(train["esci_label"].to_numpy()) == reference["train_label_order_sha256"],
            "Train row or label order differs")
    identity = ["example_id", "query_group", "gercek_etiket"]
    require(
        len(validation) == 140_016 and validation["example_id"].is_unique
        and validation.rename(columns={"esci_label": "gercek_etiket"})[identity].equals(archived[identity])
        and archived[identity].equals(weight_predictions[identity])
        and archived["tahmin_A"].equals(weight_predictions["tahmin_balanced"]),
        "Validation rows, order, labels or archived baselines differ",
    )
    for name in ("query_id", "query_group", "query_normalized"):
        require(not set(train[name]).intersection(validation[name]), f"Overlapping {name}")
    weights = compute_class_weight("balanced", classes=np.array(LABELS), y=train["esci_label"].to_numpy())
    require(np.allclose(weights, [reference["balanced_weights"][label] for label in LABELS]),
            "Archived class weights differ")

    catalog = ds.dataset(DATA / "us_products_prepared.parquet", format="parquet")
    fields = [field for field, _ in FIELDS.values()]
    require(set(KEY + fields).issubset(catalog.schema.names), "Missing prepared product field")
    product_ids = pd.concat([train["product_id"], validation["product_id"]]).unique().tolist()
    batches = catalog.to_batches(
        columns=KEY + fields, filter=(ds.field("product_locale") == "us")
        & ds.field("product_id").isin(product_ids), batch_size=8192, batch_readahead=1,
    )
    products = pd.concat([batch.to_pandas() for batch in batches if batch.num_rows], ignore_index=True)
    joined = []
    for frame in (train, validation):
        result = frame.merge(products, on=KEY, how="left", validate="many_to_one", sort=False)
        require(result[["example_id", "esci_label"]].equals(frame[["example_id", "esci_label"]])
                and not result[["query", *fields]].isna().any().any(), "Missing or misaligned texts")
        joined.append(result)
    return *joined, archived


def matrix_stats(name, split, matrix):
    rows, columns = matrix.shape
    size = matrix.data.nbytes + matrix.indices.nbytes + matrix.indptr.nbytes
    return {
        "name": name, "split": split, "rows": rows, "features": columns, "nnz": matrix.nnz,
        "sparsity": 1 - matrix.nnz / (rows * columns), "csr_mib": size / 2**20,
        "value_bytes": matrix.data.itemsize, "index_bytes": matrix.indices.itemsize,
    }


def evaluate(actual, prediction):
    matrix = confusion_matrix(actual, prediction, labels=LABELS)
    support = matrix.sum(axis=1)
    predicted = matrix.sum(axis=0)
    diagonal = matrix.diagonal()
    precision = np.divide(diagonal, predicted, out=np.zeros(4), where=predicted != 0)
    recall = np.divide(diagonal, support, out=np.zeros(4), where=support != 0)
    denom = predicted + support
    f1 = np.divide(2 * diagonal, denom, out=np.zeros(4), where=denom != 0)
    metrics = {
        "accuracy": diagonal.sum() / matrix.sum(), "macro_f1": f1.mean(),
        "weighted_f1": np.average(f1, weights=support), "c_precision": precision[2],
        "c_recall": recall[2], "c_f1": f1[2], "e_recall": recall[0], "e_f1": f1[0],
        "c_to_e_count": matrix[2, 0], "c_to_e": matrix[2, 0] / max(support[2], 1),
        "e_to_c_count": matrix[0, 2], "e_to_c": matrix[0, 2] / max(support[0], 1),
    }
    classes = pd.DataFrame({
        "label": LABELS, "precision": precision, "recall": recall, "f1": f1, "support": support,
    })
    normalized = np.divide(matrix, support[:, None], out=np.zeros((4, 4)), where=support[:, None] != 0)
    return metrics, classes, matrix, normalized


def save_figures(output, scores, matrices):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    for ax, columns, title in (
        (axes[0], ["macro_f1", "c_f1"], "Macro-F1 ve Complement F1"),
        (axes[1], ["c_to_e", "e_to_c"], "İki yönlü hata oranı"),
    ):
        scores.set_index("condition")[columns].plot.bar(ax=ax, rot=20, width=0.72)
        ax.set(title=title, xlabel="Pilot koşulu", ylabel="Oran (0–1)")
        ax.grid(axis="y", alpha=0.25)
    fig.savefig(output / "pilot_karsilastirma.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, len(matrices), figsize=(16, 4), layout="constrained")
    for ax, (condition, matrix) in zip(axes, matrices.items()):
        image = ax.imshow(matrix, vmin=0, vmax=1, cmap="Blues")
        for (row, col), value in np.ndenumerate(matrix):
            ax.text(col, row, f"{value:.1%}", ha="center", va="center",
                    color="white" if value > 0.55 else "black", fontsize=8)
        ax.set(title=condition, xlabel="Tahmin", xticks=range(4), xticklabels=LABELS,
               yticks=range(4), yticklabels=LABELS)
    axes[0].set_ylabel("Gerçek")
    fig.colorbar(image, ax=axes, label="Gerçek sınıf içindeki oran")
    fig.savefig(output / "pilot_karisiklik.png", dpi=150)
    plt.close(fig)


def run(output):
    # Snapshot pre-existing files before creating any stage 08 outputs.
    protected = [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]
    for directory in ("data", "reports", "notebooks"):
        protected.extend(path for path in (ROOT / directory).rglob("*") if path.is_file())
    before = hashes(protected)
    output.mkdir(exist_ok=False)
    checks, timings, matrices, warning_rows = [], [], [], []
    process = psutil.Process()

    @contextmanager
    def stage(name):
        start = perf_counter()
        rss = process.memory_info().rss / 2**20
        try:
            yield
        finally:
            timings.append({"stage": name, "seconds": perf_counter() - start,
                            "rss_before_mib": rss, "rss_after_mib": process.memory_info().rss / 2**20})

    def check(name, condition):
        checks.append({"check": name, "passed": bool(condition)})
        require(condition, name)

    reference = json.loads((ROOT / "reports/weight_config.json").read_text(encoding="utf-8"))
    try:
        with stage("pilot_read_join"):
            train, validation, predictions = load_pilot(reference)
        checks.append({"check": "Archived split, pilot groups, IDs, labels, order, weights and catalog join",
                       "passed": True})
        rows = {"train": train, "validation": validation}
        ids = {split: frame["example_id"].to_numpy(copy=True) for split, frame in rows.items()}
        labels = {split: frame["esci_label"].to_numpy(copy=True) for split, frame in rows.items()}
        blocks = {split: {} for split in rows}
        vocabularies, missing_rows = {}, []
        scores, class_scores, confusions, subgroups = [], [], [], []
        figures = {}

        def build_block(name):
            builder = FieldFeatures(name, reference["tfidf"])
            with stage(f"{name}_tfidf_fit_train"):
                builder.fit(train)
            record = builder.vocabulary_record()
            for split, frame in rows.items():
                with stage(f"{name}_tfidf_transform_and_csr_{split}"):
                    block = builder.transform(frame)
                check(f"{name} {split} feature IDs", np.array_equal(block.example_ids, ids[split]))
                blocks[split][name] = block
                matrices.append(matrix_stats(name, split, block.matrix))
                missing_rows.append({"field": name, "split": split, "rows": len(frame),
                                     "missing": int(frame[builder.field].eq("").sum())})
            updated = builder.vocabulary_record()
            check(f"{name} transforms preserve vocabulary and IDF",
                  all(record[key] == updated[key] for key in ("vocabulary_sha256", "idf_sha256")))
            with (output / f"vocabulary_{name}.json").open("x", encoding="utf-8") as stream:
                json.dump(record, stream, default=int, ensure_ascii=False)
            vocabularies[name] = {key: value for key, value in record.items() if key not in ("vocabulary", "idf")}

        def run_condition(condition, fields):
            check(f"{condition} row and label order", all(
                np.array_equal(frame["example_id"], ids[split])
                and np.array_equal(frame["esci_label"], labels[split]) for split, frame in rows.items()
            ))
            model = SGDClassifier(**reference["models"]["balanced"])
            check(f"{condition} archived SGD parameters", model.get_params() == reference["models"]["balanced"])
            with threadpool_limits(limits=reference["numeric_thread_limit"]):
                with stage(f"{condition}_assemble_train"):
                    matrix = assemble(blocks["train"], fields, ids["train"])
                    matrices.append(matrix_stats(condition, "train", matrix))
                with stage(f"{condition}_fit"):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        model.fit(matrix, labels["train"])
                    warning_rows.extend({"condition": condition, "type": item.category.__name__,
                                         "message": str(item.message)} for item in caught)
                del matrix
                with stage(f"{condition}_assemble_validation"):
                    matrix = assemble(blocks["validation"], fields, ids["validation"])
                    matrices.append(matrix_stats(condition, "validation", matrix))
                with stage(f"{condition}_predict"):
                    prediction = model.predict(matrix)
                del matrix
            check(f"{condition} prediction count", len(prediction) == len(ids["validation"]))
            if condition == "PILOT-EXP1":
                mismatch = int(np.count_nonzero(prediction != predictions["tahmin_A"].to_numpy()))
                check(f"Archived Balanced/A prediction mismatches = {mismatch}", mismatch == 0)
            predictions[condition] = prediction
            result, classes, raw, normalized = evaluate(labels["validation"], prediction)
            scores.append({"condition": condition, **result, "n_iter": model.n_iter_, "warnings": len(caught)})
            class_scores.append(classes.assign(condition=condition))
            figures[condition] = normalized
            for (row, col), count in np.ndenumerate(raw):
                confusions.append({"condition": condition, "actual": LABELS[row], "predicted": LABELS[col],
                                   "count": count, "row_rate": normalized[row, col]})
            print(condition, f"Macro-F1={result['macro_f1']:.6f}", flush=True)

        build_block("title")
        title_hashes = {split: csr_digest(blocks[split]["title"].matrix) for split in rows}
        check("Reference vocabulary and IDF match",
              all(vocabularies["title"][key] == reference[key] for key in ("vocabulary_sha256", "idf_sha256")))
        check("Reference train and validation CSR match", title_hashes == reference["matrix_sha256"])
        run_condition("PILOT-EXP1", CONDITIONS["PILOT-EXP1"])
        for name in ("brand", "description", "bullet"):
            build_block(name)
        for condition, fields in list(CONDITIONS.items())[1:]:
            run_condition(condition, fields)
        check("Common title matrices remain byte-identical",
              all(csr_digest(blocks[split]["title"].matrix) == title_hashes[split] for split in rows))
        for name in ("brand", "description", "bullet"):
            missing = validation[FIELDS[name][0]].eq("").to_numpy()
            for status, mask in (("missing", missing), ("present", ~missing)):
                for condition in CONDITIONS:
                    if not mask.any():
                        continue
                    result, _, _, _ = evaluate(labels["validation"][mask], predictions[condition].to_numpy()[mask])
                    subgroups.append({"field": name, "status": status, "condition": condition,
                                      "rows": int(mask.sum()), **result})
        scores = pd.DataFrame(scores)
        deltas = [key for key in scores if key not in ("condition", "n_iter", "warnings")]
        for key in deltas:
            scores[f"delta_{key}"] = scores[key] - scores.loc[0, key]
        for name, frame in {
            "metrics": scores, "class_metrics": pd.concat(class_scores, ignore_index=True),
            "confusion": pd.DataFrame(confusions), "validation_predictions": predictions,
            "availability": pd.DataFrame(missing_rows), "availability_metrics": pd.DataFrame(subgroups),
        }.items():
            frame.to_csv(output / f"{name}.csv", index=False, encoding="utf-8-sig")
        saved = pd.read_csv(output / "validation_predictions.csv")
        check("Saved predictions and identity round-trip", saved.equals(predictions))
        save_figures(output, scores, figures)
        with stage("protected_file_hashes"):
            after = hashes(protected)
        check(f"All {len(before)} protected inputs and outputs unchanged", before == after)
        pd.DataFrame([{"path": path, "before_sha256": digest, "after_sha256": after[path]}
                      for path, digest in before.items()]).to_csv(output / "protected_sha256.csv", index=False)
        config = {
            "conditions": CONDITIONS, "train_rows": len(train), "train_groups": train["query_group"].nunique(),
            "validation_rows": len(validation), "validation_groups": validation["query_group"].nunique(),
            "fit_split": "train", "tfidf_base": reference["tfidf"], "sgd": reference["models"]["balanced"],
            "balanced_weights": reference["balanced_weights"], "numeric_thread_limit": reference["numeric_thread_limit"],
            "vocabularies": vocabularies, "title_csr_sha256": title_hashes, "split_sha256": reference["split_sha256"],
            "row_order_sha256": {split: array_digest(value) for split, value in ids.items()},
            "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                         "scipy": scipy.__version__, "scikit-learn": sklearn.__version__},
            "extra_blocks": ["field", "query_times_field", "abs_masked_query_minus_field", "available"],
            "official_test_evaluated": False,
        }
        (output / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    except Exception as error:
        checks.append({"check": f"{type(error).__name__}: {error}", "passed": False})
        raise
    finally:
        pd.DataFrame(checks).to_csv(output / "checks.csv", index=False, encoding="utf-8-sig")
        pd.DataFrame(timings).to_csv(output / "timings.csv", index=False)
        pd.DataFrame(matrices).to_csv(output / "matrices.csv", index=False)
        pd.DataFrame(warning_rows, columns=["condition", "type", "message"]).to_csv(
            output / "warnings.csv", index=False
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/08_pilot",
                        help="New directory for this run; its parent must exist")
    run(parser.parse_args().output_dir.resolve())
