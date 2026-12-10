"""Train and verify the Stage 12 SGD grid using the Stage 10 archive."""
import argparse
import csv
from decimal import Decimal
import gc
from importlib.metadata import version
from pathlib import Path
import platform
import shutil
import tempfile
from time import perf_counter
import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import SGDClassifier
from sklearn.utils.class_weight import compute_class_weight
from threadpoolctl import threadpool_limits

from run_stage11_models import (
    ARCHIVE, CACHE, FIELDS, IDENTITY, METRICS, REFERENCE, ROOT,
    TRAIN_ROWS, VAL_ROWS, archived_reference, dataset, evaluate, full,
    read_json, sparse_chunk, write_json,
)
from stage10_results import align_predictions

OUT = ROOT / "reports/12_sgd"
REF_MODEL = ARCHIVE / "models/FULL-EXP6.npz"
REF_LOG = ARCHIVE / "logs/condition_FULL-EXP6.json"
REF_PRED = ARCHIVE / "validation_predictions_FULL-EXP6.csv"
PLAN = OUT / "plan.json"


def planned_grid():
    _, manifest, config = archived_reference()
    recorded = read_json(ARCHIVE / "models/FULL-EXP6_params.json")
    settings = recorded["sgd"]
    full.require(settings == config["sgd"] and recorded["fields"] == list(FIELDS)
                 and recorded["class_weights"] == manifest["balanced_weights"],
                 "Reference fit settings differ")
    alpha = Decimal(str(settings["alpha"]))
    other_loss = "log_loss" if settings["loss"] == "hinge" else "hinge"
    candidates = {REFERENCE: settings}
    for loss in (settings["loss"], other_loss):
        for multiplier in (Decimal("0.1"), Decimal("1"), Decimal("10")):
            params = dict(settings, alpha=float(alpha * multiplier), loss=loss)
            if params != settings:
                candidates[f"SGD-{loss}-{params['alpha']:.0e}"] = params
    versions = {key: version(key) for key in config["versions"] if key != "python"}
    versions["python"] = platform.python_version()
    full.require(versions == config["versions"], "Use the recorded Stage 10 runtime")
    return {
        "protocol": "docs/deney_protokolu.md: only general selection rules; use the requested alpha/loss grid",
        "selection": ["macro_f1 descending", "c_f1 descending", "c_to_e ascending",
                      "if still tied, first in recorded order (reference first)"],
        "bootstrap": {"resamples": 2000, "seed": 42, "unit": "query_group"},
        "fields": ["query", *FIELDS], "train_rows": TRAIN_ROWS, "validation_rows": VAL_ROWS,
        "official_test_evaluated": False,
        "versions": versions, "numeric_thread_limit": config["numeric_thread_limit"],
        "balanced_weights": recorded["class_weights"],
        "reference_params_sha256": full.file_sha(ARCHIVE / "models/FULL-EXP6_params.json"),
        "blocks_manifest_sha256": full.file_sha(ARCHIVE / "verified_blocks.json"),
        "candidates": candidates,
    }


def scores(path, reference, name):
    frame = pd.read_csv(path)
    full.require(list(frame) == [*IDENTITY, name], f"Unexpected CSV columns: {path}")
    predictions = align_predictions(name, frame, reference)
    metrics, _, confusion, _ = evaluate(reference.gercek_etiket.to_numpy(), predictions.to_numpy())
    c, e = full.LABELS.index("C"), full.LABELS.index("E")
    full.require(int(confusion[c].sum()) == 3073, "Unexpected Complement support")
    return {**metrics, "c_correct_count": int(confusion[c, c])}, predictions


def reference_result(reference):
    metrics, predictions = scores(REF_PRED, reference, REFERENCE)
    log = read_json(REF_LOG)
    params = read_json(ARCHIVE / "models/FULL-EXP6_params.json")
    with (ROOT / "reports/11_models/metrics.csv").open(encoding="utf-8", newline="") as archive:
        row = next(row for row in csv.DictReader(archive) if row["model"] == REFERENCE)
    full.require(all(metrics[key] == value for key, value in log["extra"]["validation_metrics"].items())
                 and all(metrics[key] == float(row[key]) for key in (*METRICS, "c_correct_count", "c_to_e_count"))
                 and full.file_sha(REF_MODEL) == log["extra"]["model_sha256"],
                 "Reference metrics or model differ from archive")
    fit = next(t["seconds"] for t in log["timings"] if t["stage"] == "sgd_fit")
    return metrics, predictions, dict(n_iter=params["n_iter"], fit_seconds=fit, warnings=params["warnings"])


def verify_run(name, params, reference, plan):
    folder = OUT / name
    run = read_json(folder / "run.json")
    full.require(run["model"] == name and run["params"] == params
                 and run["train_rows"] == TRAIN_ROWS and run["validation_rows"] == VAL_ROWS
                 and run["class_weights"] == plan["balanced_weights"]
                 and run["plan_sha256"] == full.file_sha(PLAN)
                 and run["model_sha256"] == full.file_sha(folder / "model.npz")
                 and run["predictions_sha256"] == full.file_sha(folder / "validation_predictions.csv"),
                 f"Run integrity failed: {name}")
    metrics, predictions = scores(folder / "validation_predictions.csv", reference, name)
    full.require(metrics == run["metrics"], f"Metrics differ: {name}")
    return metrics, predictions, run


def train(name, params, blocks, labels, reference, plan):
    folder = OUT / name
    scratch = ROOT / "data"
    train_blocks = blocks["train"]
    full.require(shutil.disk_usage(scratch).free >= sum(b.meta["csr_bytes"] for b in train_blocks) + 2**30,
                 "Insufficient disk for memory-mapped CSR")
    model = SGDClassifier(**params)
    print(f"Training {name}", flush=True)
    with threadpool_limits(limits=plan["numeric_thread_limit"]):
        with tempfile.TemporaryDirectory(prefix="stage12_csr_", dir=scratch) as temp:
            matrix = full.assemble_from_disk(train_blocks, train_blocks[0].example_ids,
                                             chunk=8192, backing=Path(temp))
            try:
                full.require(matrix.shape == (TRAIN_ROWS, 320_002) and matrix.nnz == 331_586_672,
                             "Training matrix differs from FULL-EXP6")
                start = perf_counter()
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    model.fit(matrix, labels)
                elapsed = perf_counter() - start
            finally:
                del matrix
                gc.collect()
        prediction = np.concatenate([
            model.predict(sparse_chunk(blocks["validation"], start, min(start + 8192, VAL_ROWS)))
            for start in range(0, VAL_ROWS, 8192)
        ])
    # Publish the directory only after all three files have been written and the CSV has passed readback.
    with tempfile.TemporaryDirectory(prefix="stage12_run_", dir=scratch) as temp:
        output = Path(temp) / name
        output.mkdir()
        model_path = output / "model.npz"
        np.savez(model_path, coef=model.coef_, intercept=model.intercept_, classes=model.classes_,
                 n_iter=np.array(model.n_iter_), t=np.array(model.t_))
        pred_path = output / "validation_predictions.csv"
        reference[IDENTITY].assign(**{name: prediction}).to_csv(pred_path, index=False)
        metrics, _ = scores(pred_path, reference, name)
        write_json(output / "run.json", {
            "model": name, "params": model.get_params(), "class_weights": plan["balanced_weights"],
            "plan_sha256": full.file_sha(PLAN), "model_sha256": full.file_sha(model_path),
            "predictions_sha256": full.file_sha(pred_path), "fit_seconds": elapsed,
            "train_rows": TRAIN_ROWS, "validation_rows": VAL_ROWS, "n_iter": int(model.n_iter_),
            "warnings": [{"category": w.category.__name__, "message": str(w.message)} for w in caught],
            "metrics": metrics,
        })
        output.rename(folder)
    print(f"Verified {name}: {elapsed:.1f} s, {model.n_iter_} iterations", flush=True)


def verify_selected_model(path, params, blocks, expected, n_iter, threads):
    model = SGDClassifier(**params)
    with np.load(path, allow_pickle=False) as saved:
        model.coef_ = saved["coef"]
        model.intercept_ = saved["intercept"]
        model.classes_ = saved["classes"]
        model.n_iter_ = int(saved["n_iter"])
        model.t_ = float(saved["t"])
    model.n_features_in_ = sum(block.shape[1] for block in blocks)
    full.require(model.n_iter_ == n_iter and model.coef_.shape == (4, model.n_features_in_)
                 and set(model.classes_) == set(full.LABELS), "Selected model metadata differs")
    with threadpool_limits(limits=threads):
        for start in range(0, VAL_ROWS, 8192):
            stop = min(start + 8192, VAL_ROWS)
            actual = model.predict(sparse_chunk(blocks, start, stop))
            full.require(np.array_equal(actual, expected.iloc[start:stop].to_numpy()),
                         f"Selected model prediction mismatch at row {start}")


def summarize(plan, reference, ref, validation_blocks):
    rows, predictions, checks = [], reference[IDENTITY].copy(), []
    for name, params in plan["candidates"].items():
        metrics, predictions[name], run = ref if name == REFERENCE else verify_run(name, params, reference, plan)
        rows.append({"model": name, "loss": params["loss"], "alpha": params["alpha"],
                     **metrics, "fit_seconds": run["fit_seconds"], "n_iter": run["n_iter"],
                     "warning_count": len(run["warnings"])})
        checks.append({"model": name, "validation_rows": len(predictions),
                       "unique_ids": True, "identity_matches": True, "predictions_valid": True,
                       "metrics_match": True})
    selected = max(rows, key=lambda row: (row["macro_f1"], row["c_f1"], -row["c_to_e"]))
    name = selected["model"]
    pd.DataFrame(rows).to_csv(OUT / "metrics.csv", index=False)
    deltas = {key: 100 * (selected[key] - rows[0][key]) for key in METRICS}
    if name == REFERENCE:
        model_path, prediction_path = REF_MODEL, REF_PRED
    else:
        model_path, prediction_path = OUT / name / "model.npz", OUT / name / "validation_predictions.csv"
        intervals = full.bootstrap(predictions, "gercek_etiket", [name, REFERENCE],
                                   [(name, REFERENCE)], "full", resamples=plan["bootstrap"]["resamples"],
                                   seed=plan["bootstrap"]["seed"])
        intervals.to_csv(OUT / "bootstrap_ci.csv", index=False)
    verify_selected_model(model_path, plan["candidates"][name], validation_blocks,
                          predictions[name], selected["n_iter"], plan["numeric_thread_limit"])
    for check in checks:
        check["model_replay_verified"] = True if check["model"] == name else None
    pd.DataFrame(checks).to_csv(OUT / "checks.csv", index=False)
    write_json(OUT / "selected.json", {
        "model": name, "params": plan["candidates"][name], "delta_percentage_points": deltas,
        "model_path": model_path.relative_to(ROOT).as_posix(),
        "model_sha256": full.file_sha(model_path),
        "predictions_path": prediction_path.relative_to(ROOT).as_posix(),
        "predictions_sha256": full.file_sha(prediction_path),
        "prediction_column": name, "verified_candidates": len(rows), "complement_support": 3073,
    })
    print(f"Selected {name}: {deltas}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "run", "summarize"))
    args = parser.parse_args()
    plan = planned_grid()
    if args.command == "plan":
        OUT.mkdir(parents=True, exist_ok=True)
        if not PLAN.exists():
            write_json(PLAN, plan)
        else:
            full.require(read_json(PLAN) == plan, "Existing plan differs")
        return
    full.require(read_json(PLAN) == plan, "Saved plan differs from archive or runtime")
    blocks, labels, reference, provenance = dataset(verify_csr=True)
    provenance["plan_sha256"] = full.file_sha(PLAN)  # Replace the Stage 11 plan checksum.
    cached_labels = np.load(CACHE / "train_labels.npy")
    full.require(np.array_equal(labels["train"], cached_labels), "Cached training labels differ")
    ordered = np.array(full.LABELS)
    weights = dict(zip(full.LABELS, compute_class_weight("balanced", classes=ordered, y=cached_labels)))
    full.require(weights == plan["balanced_weights"], "Training class weights differ")
    ref = reference_result(reference)
    write_json(OUT / "provenance.json", provenance)
    if args.command == "run":
        for name, params in plan["candidates"].items():
            if name == REFERENCE:
                continue
            if (OUT / name).exists():
                verify_run(name, params, reference, plan)
                print(f"Reusing verified {name}", flush=True)
            else:
                train(name, params, blocks, cached_labels, reference, plan)
    summarize(plan, reference, ref, blocks["validation"])


if __name__ == "__main__":
    main()
