"""Stage 11 CPU model comparison against archived FULL-EXP6."""

import argparse
from importlib.metadata import version
import json
import platform
from pathlib import PureWindowsPath
import shutil
import subprocess
import warnings

import joblib
import numpy as np
import pandas as pd
import psutil
from scipy import sparse
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.naive_bayes import ComplementNB
from threadpoolctl import threadpool_limits

import run_full_experiments as full
from run_feature_pilot import evaluate
from stage10_results import align_predictions, read_json, write_json

ROOT = full.ROOT
ARCHIVE = ROOT / "reports/10_full"
OUT = ROOT / "reports/11_models"
COLAB = ROOT / "linearsvc_cpu_01"
CACHE = ROOT / "data/cache_10/full"
FIELDS = ("title", "brand", "bullet")
IDENTITY = ["example_id", "query_group", "gercek_etiket"]
METRICS = ["accuracy", "macro_f1", "c_precision", "c_recall", "c_f1", "c_to_e", "e_recall"]
REFERENCE = "FULL-EXP6"
CANDIDATES = ("ComplementNB", "HistGradientBoosting")
CHUNK = 8192
SEED = 42
THREADS = 4
TRAIN_ROWS, VAL_ROWS = 1_253_047, 140_016
PARTS = {"title": ("query", "product", "overlap", "difference"),
         "brand": ("product", "overlap", "difference"),
         "bullet": ("product", "overlap", "difference")}
FEATURE_NAMES = [f"{field}_{part}_{stat}" for field in FIELDS for part in PARTS[field]
                 for stat in ("nnz", "sum", "sum_squares")] + ["brand_available", "bullet_available"]


def model_for(name):
    if name == "ComplementNB":
        return ComplementNB(alpha=1, norm=False, force_alpha=True)
    return HistGradientBoostingClassifier(max_iter=60, max_leaf_nodes=31, max_bins=63, learning_rate=0.1,
                                          l2_regularization=1, min_samples_leaf=20, class_weight="balanced",
                                          early_stopping=False, random_state=SEED)


def archived_reference():
    verified_path = ARCHIVE / "verified_blocks.json"
    manifest = read_json(verified_path)
    ref_log = read_json(ARCHIVE / f"logs/condition_{REFERENCE}.json")
    ref_pred = ARCHIVE / f"validation_predictions_{REFERENCE}.csv"
    full.require(ref_log["extra"]["status"] == "ok"
                 and full.file_sha(verified_path) == ref_log["extra"]["verified_blocks_sha256"]
                 and full.file_sha(ref_pred) == ref_log["extra"]["predictions_sha256"]
                 and all(row["passed"] for row in ref_log["checks"]), "Reference provenance failed")
    config = read_json(ARCHIVE / "config.json")
    full.require(config["conditions"][REFERENCE] == list(FIELDS)
                 and config["fit_split"] == "train" and not config["official_test_evaluated"],
                 "Reference fields or split differ")
    reference = pd.read_csv(ref_pred)
    full.require(list(reference) == [*IDENTITY, REFERENCE] and len(reference) == VAL_ROWS
                 and reference[IDENTITY].notna().all().all() and reference.example_id.is_unique
                 and reference[REFERENCE].isin(full.LABELS).all()
                 and full.array_digest(reference.example_id.to_numpy()) == manifest["row_order_sha256"]["validation"]
                 and full.array_digest(reference.gercek_etiket.to_numpy()) == manifest["label_order_sha256"]["validation"],
                 "Invalid FULL-EXP6 validation predictions")
    return reference, manifest, config


def dataset(verify_csr):
    reference, manifest, config = archived_reference()
    versions = {package: version(package) for package in config["versions"] if package != "python"}
    versions["python"] = platform.python_version()
    full.require(versions == config["versions"], "Stage 10 runtime differs")
    inputs = read_json(ARCHIVE / "input_paths.json")
    for item in inputs:
        path = full.DATA / PureWindowsPath(item["path"]).name
        full.require(full.file_sha(path) == item["sha256"],
                     f"Prepared input differs: {path}")
    match = full.DATA / "us_matches_split.parquet"
    rows = pd.read_parquet(match, columns=["example_id", "query_group", "esci_label", "analysis_split"],
                           filters=[("analysis_split", "in", ["train", "validation"])], use_threads=False)
    splits, labels = {}, {}
    for split, count in (("train", TRAIN_ROWS), ("validation", VAL_ROWS)):
        split_rows = rows.loc[rows["analysis_split"].eq(split)]
        ids = split_rows["example_id"].to_numpy()
        label = split_rows["esci_label"].to_numpy()
        full.require(len(ids) == count and split_rows["example_id"].is_unique
                     and full.array_digest(ids) == manifest["row_order_sha256"][split]
                     and full.array_digest(label) == manifest["label_order_sha256"][split]
                     and set(label) == set(full.LABELS), f"Input IDs or labels differ: {split}")
        labels[split] = label
        splits[split] = []
        for field in FIELDS:
            block = full.DiskCSR(CACHE / f"{field}_{split}")
            full.require(block.meta == manifest["blocks"][field][f"{split}_block"]
                         and np.array_equal(block.example_ids, ids), f"Block provenance failed: {field} {split}")
            if verify_csr:
                full.require(full.streamed_digest(block.shape, block.dir / "data.bin",
                                                 block.dir / "indices.bin", block.indptr) == block.meta["sha256"],
                             f"Block checksum differs: {field} {split}")
            splits[split].append(block)
        full.require(sum(block.shape[1] for block in splits[split]) == 320_002, "Unexpected EXP6 width")
    identity = split_rows.rename(columns={"esci_label": "gercek_etiket"})[IDENTITY].reset_index(drop=True)
    full.require(identity.equals(reference[IDENTITY]), "Reference IDs, labels or groups differ")
    provenance = {"versions": versions, "inputs": inputs, "matches_read": str(match.resolve()),
                  "catalog_access": "Verified stage 10 caches; catalog Parquet hashed, not decoded again",
                  "blocks_manifest_sha256": full.file_sha(ARCHIVE / "verified_blocks.json"),
                  "reference_predictions_sha256": full.file_sha(ARCHIVE / f"validation_predictions_{REFERENCE}.csv"),
                  "plan_sha256": full.file_sha(OUT / "plan.md"),
                  "block_paths": {split: [str(block.dir) for block in blocks] for split, blocks in splits.items()},
                  "official_test_evaluated": False, "train_rows": TRAIN_ROWS, "validation_rows": VAL_ROWS,
                  "label_order": full.LABELS}
    return splits, labels, reference, provenance


def sparse_chunk(blocks, start, stop):
    return sparse.hstack([block.rows(start, stop) for block in blocks], format="csr", dtype=np.float32)


def summaries(blocks, count):
    dense = np.empty((count, len(FEATURE_NAMES)), dtype=np.float32)
    for start in range(0, count, CHUNK):
        stop = min(start + CHUNK, count)
        column = 0
        for field, block in zip(FIELDS, blocks):
            matrix = block.rows(start, stop)
            width = full.FIELDS[field][1]
            for i in range(len(PARTS[field])):
                part = matrix[:, i * width:(i + 1) * width]
                dense[start:stop, column] = part.getnnz(axis=1)
                dense[start:stop, column + 1] = np.asarray(part.sum(axis=1)).ravel()
                dense[start:stop, column + 2] = np.asarray(part.multiply(part).sum(axis=1)).ravel()
                column += 3
            if field != "title":
                dense[start:stop, 30 + (field == "bullet")] = matrix[:, -1].toarray().ravel()
    full.require(np.isfinite(dense).all(), "Nonfinite histogram input")
    return dense


def hardware():
    mem = psutil.virtual_memory()
    gpu = shutil.which("nvidia-smi")
    gpu_info = subprocess.run([gpu, "--query-gpu=name,memory.total,memory.free,driver_version", "--format=csv"],
                              capture_output=True, text=True, check=False).stdout.strip() if gpu else ""
    return {"platform": platform.platform(), "processor": platform.processor(),
            "physical_cores": psutil.cpu_count(logical=False), "logical_cores": psutil.cpu_count(),
            "ram_bytes": mem.total, "available_ram_bytes": mem.available,
            "swap_free_bytes": psutil.swap_memory().free, "free_disk_bytes": shutil.disk_usage(ROOT).free,
            "gpu_probe": gpu_info, "compute_device": "cpu", "numeric_threads": THREADS}


def init():
    manifest = OUT / "protected_before.json"
    if manifest.exists():
        for name, digest in read_json(manifest).items():
            full.require(full.file_sha(ROOT / name) == digest, f"Protected file changed: {name}")
        return
    files = [path for directory in (ARCHIVE, ROOT / "pilot_validation_3121")
             for path in directory.rglob("*") if path.is_file()]
    files.extend(ROOT / name for name in ("scripts/run_full_experiments.py", "scripts/stage10_results.py",
                                        "reports/10_tam_veri_alan_deneyleri_raporu.md"))
    write_json(manifest, {path.relative_to(ROOT).as_posix(): full.file_sha(path) for path in sorted(files)})


def run(name, smoke):
    tag = f"smoke_{name}" if smoke else name
    mon = full.Monitor(tag)
    with mon.stage("verify_inputs"):
        blocks, labels, reference, provenance = dataset(verify_csr=True)
    train_count, validation_count = (4096, 1024) if smoke else (TRAIN_ROWS, VAL_ROWS)
    y = labels["train"][:train_count]
    classes = np.asarray(full.LABELS)
    full.require(set(y) == set(classes), "Training has missing classes")
    model = model_for(name)
    dense = name == "HistGradientBoosting"
    device = hardware()
    mon.extra.update({"hardware": device, "provenance": provenance, "model": name, "seed": SEED,
                      "scope": "smoke" if smoke else "full", "fields": ["query", *FIELDS],
                      "feature_count": len(FEATURE_NAMES) if dense else 320_002,
                      "features": FEATURE_NAMES if dense else PARTS,
                      "parameters": model.get_params(), "fit_rows": train_count,
                      "predict_rows": validation_count, "rss_sampling_seconds": mon.interval})
    with threadpool_limits(limits=THREADS), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if dense:
            with mon.stage("feature_summaries_train"):
                training = summaries(blocks["train"], train_count)
            mon.check("Histogram train shape", training.shape == (train_count, len(FEATURE_NAMES)))
            with mon.stage("fit"):
                model.fit(training, y)
            del training
            with mon.stage("feature_summaries_validation"):
                testing = summaries(blocks["validation"], validation_count)
            with mon.stage("predict"):
                prediction = model.predict(testing)
        else:
            weights = full.compute_class_weight("balanced", classes=classes, y=y)
            mapping = dict(zip(classes, weights))
            mon.extra["balanced_weights"] = mapping
            trained = 0
            with mon.stage("fit"):
                for start in range(0, train_count, CHUNK):
                    stop = min(start + CHUNK, train_count)
                    matrix = sparse_chunk(blocks["train"], start, stop)
                    weight = np.fromiter((mapping[label] for label in y[start:stop]), dtype=np.float64)
                    model.partial_fit(matrix, y[start:stop], classes=classes, sample_weight=weight)
                    trained += matrix.shape[0]
            mon.check("All train rows passed through partial_fit", trained == train_count)
            with mon.stage("predict"):
                prediction = np.concatenate([model.predict(sparse_chunk(blocks["validation"], start,
                                            min(start + CHUNK, validation_count)))
                                            for start in range(0, validation_count, CHUNK)])
    mon.check("Model classes and input dimensionality",
              set(model.classes_) == set(full.LABELS) and model.n_features_in_ == mon.extra["feature_count"])
    frame = reference[IDENTITY].iloc[:validation_count].copy()
    frame[name] = prediction
    path = OUT / f"validation_predictions_{tag}.csv"
    frame.to_csv(path, index=False)
    readback = pd.read_csv(path)
    aligned = align_predictions(name, readback, frame[IDENTITY])
    mon.check("Predictions round-trip with correct schema, classes and identity",
              list(readback) == [*IDENTITY, name] and np.array_equal(aligned, prediction))
    mon.extra["warnings"] = [{"category": w.category.__name__, "message": str(w.message)} for w in caught]
    mon.extra["prediction_sha256"] = full.file_sha(path)
    if not smoke:
        scores, _, confusion, _ = evaluate(frame.gercek_etiket, aligned)
        mon.check("Confusion total and actual C support match",
                  int(confusion.sum()) == VAL_ROWS and confusion[2].sum() == frame.gercek_etiket.eq("C").sum())
        mon.extra["metrics"] = scores
        model_path = OUT / f"{name}.joblib"
        joblib.dump(model, model_path)
        mon.extra["model_sha256"] = full.file_sha(model_path)
    mon.save()


def summarize(verify_inputs=False):
    if verify_inputs:
        dataset(verify_csr=True)
    reference, _, config = archived_reference()
    provenance = read_json(OUT / "config.json")["provenance"]
    for key, path in {
        "blocks_manifest_sha256": ARCHIVE / "verified_blocks.json",
        "reference_predictions_sha256": ARCHIVE / f"validation_predictions_{REFERENCE}.csv",
        "plan_sha256": OUT / "plan.md",
    }.items():
        full.require(provenance[key] == full.file_sha(path), f"Archived provenance differs: {path}")
    full.require(provenance["versions"] == config["versions"]
                 and provenance["inputs"] == read_json(ARCHIVE / "input_paths.json"),
                 "Archived runtime or input provenance differs")
    metrics_archive = pd.read_csv(ARCHIVE / "metrics.csv").set_index("condition")
    logs, summary, classes, confusion, checks, timings, warning_rows = [], [], [], [], [], [], []
    complement_counts = []
    comparisons = reference[IDENTITY + [REFERENCE]].copy()
    completed_path = COLAB / "completed.json"
    linear_base = COLAB if completed_path.exists() else OUT
    has_linear = linear_base == COLAB or (linear_base / "logs/LinearSVC.json").exists()
    candidates = (*CANDIDATES, "LinearSVC") if has_linear else CANDIDATES
    run_names = (REFERENCE, *candidates)
    for name in run_names:
        archived = name == REFERENCE
        base = ARCHIVE if archived else OUT
        colab = name == "LinearSVC" and linear_base == COLAB
        if colab:
            base = COLAB
        log_name = f"condition_{name}" if archived else name
        log = read_json(base / "logs" / f"{log_name}.json")
        extra = log["extra"]
        if name == "LinearSVC":
            fit = read_json(base / "logs/LinearSVC_fit.json")
            full.require(fit["extra"]["status"] == "ok"
                         and fit["extra"]["provenance"] == extra["provenance"]
                         and fit["extra"]["model_sha256"] == extra["model_sha256"], "LinearSVC fit differs")
            log = {"extra": {**fit["extra"], **extra,
                            "sampled_peak_rss_mib": max(fit["extra"]["sampled_peak_rss_mib"],
                                                        extra["sampled_peak_rss_mib"])},
                   "timings": fit["timings"] + log["timings"], "checks": fit["checks"] + log["checks"]}
            extra = log["extra"]
        full.require(extra["status"] == "ok" and all(item["passed"] for item in log["checks"]), f"Incomplete {name}")
        if not archived:
            smoke = read_json(base / "logs" / f"smoke_{name}.json")
            full.require(smoke["extra"]["status"] == "ok" and all(item["passed"] for item in smoke["checks"]),
                         f"Technical smoke failed: {name}")
            path = base / f"validation_predictions_{name}.csv"
            model_path = base / f"{name}.joblib"
            recorded = extra["provenance"]
            if colab:
                completed = read_json(completed_path)
                for artifact, key, log_key in (
                    (model_path, "model_sha256", "model_sha256"),
                    (path, "predictions_sha256", "prediction_sha256"),
                ):
                    full.require(full.file_sha(artifact) == completed[key] == extra[log_key],
                                 f"SHA-256 differs: {artifact}")
                full.require(completed["train_rows"] == TRAIN_ROWS and completed["validation_rows"] == VAL_ROWS,
                             f"Row counts differ: {completed_path}")
                for key in ("blocks_manifest_sha256", "reference_predictions_sha256", "plan_sha256",
                            "official_test_evaluated", "train_rows", "validation_rows", "label_order"):
                    full.require(recorded[key] == provenance[key], f"Colab provenance differs: {key}")
                full.require(sorted(item["sha256"] for item in recorded["inputs"])
                             == sorted(item["sha256"] for item in provenance["inputs"]),
                             "Colab provenance differs: input SHA-256")
                checks.append({"command": name, "check": "Colab completion, artifact SHA-256 and input provenance",
                               "passed": True, "detail": "linearsvc_cpu_01/completed.json"})
            full.require(extra["fit_rows"] == TRAIN_ROWS and extra["predict_rows"] == VAL_ROWS
                         and (colab or recorded == provenance)
                         and extra["prediction_sha256"] == full.file_sha(path)
                         and extra["model_sha256"] == full.file_sha(model_path), f"Stale or incomplete {name}")
            predictions = pd.read_csv(path)
            full.require(list(predictions) == [*IDENTITY, name], f"Wrong output columns: {name}")
            full.require(predictions.example_id.notna().all(), f"Missing example_id: {path}")
            comparisons[name] = align_predictions(name, predictions, comparisons[IDENTITY])
            warning_rows.extend({"model": name, **item} for item in extra["warnings"])
            logs.append(log)
        scores, per_class, raw, _ = evaluate(comparisons.gercek_etiket, comparisons[name])
        expected = metrics_archive.loc[name] if archived else extra["metrics"]
        for key in scores if colab else METRICS:
            np.testing.assert_allclose(scores[key], expected[key], rtol=0, atol=1e-12, err_msg=f"{name}: {key}")
        full.require(raw.sum() == VAL_ROWS and raw[2].sum() == comparisons.gercek_etiket.eq("C").sum(),
                     f"Confusion totals differ: {name}")
        seconds = {item["stage"]: item["seconds"] for item in log["timings"]}
        summary.append({"model": name, "algorithm": "TF-IDF + SGD" if archived else name,
                        "fields": "query+title+brand+bullet",
                        "features": "Stage 10 TF-IDF" if name != "HistGradientBoosting" else "32 TF-IDF-derived summaries",
                        "training_scope": "full", "train_rows": TRAIN_ROWS, "validation_rows": VAL_ROWS,
                        "source": (base / f"validation_predictions_{name}.csv").relative_to(ROOT).as_posix(),
                        **{k: scores[k] for k in METRICS},
                        "c_correct_count": int(raw[2, 2]), "c_to_e_count": int(raw[2, 0]),
                        "fit_seconds": seconds["sgd_fit" if archived else "fit"], "predict_seconds": seconds["predict"],
                        "training_input_seconds": seconds.get("assemble_train", seconds.get("feature_summaries_train", 0)),
                        "validation_input_seconds": seconds.get("feature_summaries_validation", 0),
                        "model_pipeline_sampled_peak_rss_mib": max(item["sampled_peak_rss_mib"]
                          for item in log["timings"] if item["stage"] != "verify_inputs"),
                        "whole_run_sampled_peak_rss_mib": extra["sampled_peak_rss_mib"]})
        classes.append(per_class.assign(model=name))
        complement_counts.append({"model": name, "actual_c": int(raw[2].sum()),
                                  "correct_c": int(raw[2, 2]), "c_to_e": int(raw[2, 0]),
                                  "predicted_c": int(raw[:, 2].sum())})
        confusion.extend({"model": name, "actual": actual, "predicted": predicted,
                          "count": int(raw[i, j])}
                         for i, actual in enumerate(full.LABELS) for j, predicted in enumerate(full.LABELS))
        timings.extend({"model": name, **item} for item in log["timings"])
        checks.extend(log["checks"])
        checks.append({"command": name, "check": "140016 unique aligned predictions, labels, groups; metrics and confusion",
                       "passed": True, "detail": ""})
    protected = read_json(OUT / "protected_before.json")
    for name, digest in protected.items():
        full.require(full.file_sha(ROOT / name) == digest, f"Protected file changed: {name}")
    checks.append({"command": "summarize", "check": "Protected previous outputs unchanged",
                   "passed": True, "detail": f"{len(protected)} files"})
    table = pd.DataFrame(summary)
    changes = table.set_index("model").loc[list(candidates), METRICS] - table.set_index("model").loc[REFERENCE, METRICS]
    interval = full.bootstrap(comparisons, "gercek_etiket", run_names,
                              [(name, REFERENCE) for name in candidates], "full")
    counts = pd.DataFrame(complement_counts)
    if linear_base == COLAB:
        for filename, computed in (("complement_counts.csv", counts), ("bootstrap_ci.csv", interval)):
            saved = pd.read_csv(COLAB / filename)
            pd.testing.assert_frame_equal(saved, computed, check_exact=False, rtol=0, atol=1e-12,
                                          obj=str(COLAB / filename))
        checks.append({"command": "summarize", "check": "Colab complement counts and query-group bootstrap match",
                       "passed": True, "detail": "complement_counts.csv, bootstrap_ci.csv"})
    if "LinearSVC" in candidates:
        previous_names = [REFERENCE, *CANDIDATES]
        old_predictions = pd.read_csv(OUT / "comparison_predictions.csv",
                                      usecols=[*IDENTITY, *previous_names])
        full.require(old_predictions.equals(comparisons[[*IDENTITY, *previous_names]]),
                     "Previously reported predictions changed")
        old_metrics = pd.read_csv(OUT / "metrics.csv", float_precision="round_trip").iloc[:3]
        pd.testing.assert_frame_equal(old_metrics, table.iloc[:3], check_exact=True)
        old_interval = pd.read_csv(OUT / "bootstrap_ci.csv", float_precision="round_trip")
        old_interval = old_interval[~old_interval.comparison.str.startswith("LinearSVC")]
        pd.testing.assert_frame_equal(old_interval, interval.iloc[:len(old_interval)], check_exact=True)
        checks.append({"command": "summarize", "check": "Previous predictions, metrics and bootstrap rows match",
                       "passed": True, "detail": "FULL-EXP6, ComplementNB, HistGradientBoosting"})
    table.to_csv(OUT / "metrics.csv", index=False)
    pd.concat(classes, ignore_index=True).to_csv(OUT / "class_metrics.csv", index=False)
    pd.DataFrame(confusion).to_csv(OUT / "confusion.csv", index=False)
    pd.DataFrame(checks).to_csv(OUT / "checks.csv", index=False)
    pd.DataFrame(timings).to_csv(OUT / "timings.csv", index=False)
    pd.DataFrame(warning_rows, columns=["model", "category", "message"]).to_csv(OUT / "warnings.csv", index=False)
    comparisons.to_csv(OUT / "comparison_predictions.csv", index=False)
    full.require(pd.read_csv(OUT / "comparison_predictions.csv").equals(comparisons), "Combined CSV round-trip failed")
    np.testing.assert_allclose(pd.read_csv(OUT / "metrics.csv")[METRICS], table[METRICS], rtol=0, atol=1e-12)
    changes.mul(100).to_csv(OUT / "delta_percentage_points.csv")
    interval.to_csv(OUT / "bootstrap_ci.csv", index=False)
    counts.to_csv(OUT / "complement_counts.csv", index=False)
    write_json(OUT / "config.json", {"provenance": provenance, "fields": FIELDS,
               "settings": {log["extra"]["model"]: log["extra"]["parameters"] for log in logs},
               **({"linearsvc_colab_completion": completed_path.relative_to(ROOT).as_posix(),
                   "linearsvc_training_environment": "Google Colab CPU"} if linear_base == COLAB else {}),
               "seed": SEED, "bootstrap_seed": SEED, "bootstrap_resamples": 2000, "model_device": "CPU",
               "reference": REFERENCE, "historical_exp7_c_f1": float(metrics_archive.loc["FULL-EXP7", "c_f1"]),
               "historical_exp7_role": "different product fields; context only"})
    report(table, changes, interval, metrics_archive, counts, linear_base)
    print(f"Checked {len(checks)} entries; {len(comparisons)} aligned validation records.", flush=True)


def report(table, changes, interval, historical, counts, linear_base):
    def percent(value):
        return "%" + f"{100 * value:.4f}".replace(".", ",")

    def points(value):
        return f"{100 * value:+.4f}".replace(".", ",")

    names = {"FULL-EXP6": "TF-IDF + SGD", "ComplementNB": "TF-IDF + Complement Naive Bayes",
             "HistGradientBoosting": "Özet özellikler + Histogram Gradient Boosting",
             "LinearSVC": "TF-IDF + LinearSVC"}
    candidates = list(changes.index)
    linear = "LinearSVC" in candidates
    colab = linear and linear_base == COLAB
    text = ["# Aşama 11 · Daha güçlü modellerin karşılaştırılması", "",
            f"{'Üç' if linear else 'İki'} CPU adayı, 10. aşamadaki FULL-EXP6 ile aynı 1.253.047 eğitim ve 140.016 doğrulama kaydında "
            "karşılaştırıldı. Alanlar sorgu, başlık, marka ve bullet olarak sabitlendi. Resmî test değerlendirmesi yapılmadı.",
            "", "## Model seçimi", "",
            "Complement Naive Bayes, aşama 10’daki 320.002 sütunlu seyrek TF-IDF gösterimini parça parça kullandı. "
            "Histogram Gradient Boosting, aynı bloklardan elde edilen 32 alan özetiyle doğrusal olmayan ilişkileri "
            "öğrendi. Bu adayın farkı model ile gösterimin birlikte etkisini ölçer. TF-IDF sözlükleri ve IDF değerleri "
            "10. aşamanın eğitimden öğrenilmiş bloklarından geldi. Ağaçların aralıkları yalnız eğitimde belirlendi. "
            "Eksik alanı olan kayıtlar korundu. [Eğitim öncesi plan](11_models/plan.md)", "",
            "## Doğrulama sonuçları", "",
            "| Model | Kaynak | Accuracy | Macro-F1 | C precision | C recall | C F1 | C → E | E recall | Fit (sn) | Tahmin (sn) |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in table.itertuples(index=False):
        source = "10 arşivi" if row.model == REFERENCE else "11 tam veri"
        if colab and row.model == "LinearSVC":
            source = "Colab CPU"
        text.append("| " + " | ".join([names[row.model], source,
                     *(percent(getattr(row, k)) for k in METRICS), f"{row.fit_seconds:.2f}",
                     f"{row.predict_seconds:.2f}"]) + " |")
    text.extend(["", "C → E paydası gerçek etiketi C olan 3.073 kayıttır. "
                 f"Açıklama alanı içeren FULL-EXP7’nin C F1 değeri {percent(historical.loc['FULL-EXP7', 'c_f1'])}. "
                 "Ana karşılaştırmada FULL-EXP6 kullanıldı. [10. aşama sonuçları](10_full/metrics.csv)", "",
                 "## Aynı alanlı SGD’ye göre farklar", "",
                 "| Aday | " + " | ".join(METRICS) + " |", "|---|" + "---:|" * len(METRICS)])
    for name in candidates:
        text.append("| " + " | ".join([names[name], *(points(changes.loc[name, k]) for k in METRICS)]) + " |")
    text.extend(["", "Bu tablodaki farklar yüzde puandır. 7.489 sorgu grubundan 2.000 eşleştirilmiş bootstrap "
                 "tekrarıyla %95 güven aralıkları hesaplandı. [Tüm güven aralıkları](11_models/bootstrap_ci.csv)", "",
                 "| Aday | Macro-F1 farkı | %95 Macro-F1 aralığı | %95 C F1 aralığı |",
                 "|---|---:|---:|---:|"])
    indexed = table.set_index("model")
    for name in candidates:
        bands = interval.loc[interval.comparison.eq(f"{name} - {REFERENCE}")].set_index("metric")
        ranges = [f"{points(bands.loc[metric, 'ci95_low'])} ile {points(bands.loc[metric, 'ci95_high'])}"
                  for metric in ("macro_f1", "c_f1")]
        text.append(f"| {names[name]} | {points(changes.loc[name, 'macro_f1'])} | " + " | ".join(ranges) + " |")
    text.extend(["", "## Tamamlayıcı ürün sayıları", "",
                 "| Model | Gerçek C | Doğru C | Tam eşleşme tahmini verilen gerçek C | C tahmini |",
                 "|---|---:|---:|---:|---:|"])
    for row in counts.itertuples(index=False):
        text.append(f"| {names[row.model]} | {row.actual_c} | {row.correct_c} | {row.c_to_e} | {row.predicted_c} |")
    text.extend(["", "[Tamamlayıcı ürün sayıları](11_models/complement_counts.csv)"])
    if all(changes.loc[name, "c_recall"] > 0 and changes.loc[name, "c_precision"] < 0
           and changes.loc[name, "e_recall"] < 0 for name in CANDIDATES):
        text.extend(["", "İki aday daha fazla gerçek tamamlayıcıyı yakaladı ve daha azını tam eşleşme sandı. "
                     "Buna karşılık tamamlayıcı diye işaretledikleri ürünlerin daha küçük bir bölümü gerçekten "
                     "tamamlayıcıydı. Gerçek tam eşleşmeleri yakalama oranı da iki adayda düştü. "
                     "Tamamlayıcı F1’i bu nedenle C recall artışına rağmen geriledi."])
    text.extend(["", "## Süre ve bellek", "",
                 "| Model | Eğitim girdisi hazırlığı (sn) | Fit (sn) | Doğrulama özeti (sn) | Tahmin (sn) | Örneklenmiş tepe RSS (MiB) |",
                 "|---|---:|---:|---:|---:|---:|"])
    for row in table.itertuples(index=False):
        text.append(f"| {names[row.model]} | {row.training_input_seconds:.2f} | {row.fit_seconds:.2f} | "
                    f"{row.validation_input_seconds:.2f} | {row.predict_seconds:.2f} | "
                    f"{row.model_pipeline_sampled_peak_rss_mib:.1f} |")
    best = max(indexed.index, key=lambda name: (indexed.loc[name, "macro_f1"], indexed.loc[name, "c_f1"]))
    recommendation = (f"12. aşamada öncelik {names[best]} ayarlarına verilebilir. "
                      f"Bu model en yüksek doğrulama Macro-F1’ini ({percent(indexed.loc[best, 'macro_f1'])}) verdi.")
    if linear:
        fit = read_json(linear_base / "logs/LinearSVC_fit.json")["extra"]
        log_dir = "../linearsvc_cpu_01/logs" if colab else "11_models/logs"
        position = text.index("## Süre ve bellek")
        text[position:position] = [
            "## LinearSVC", "",
            "LinearSVC, SGD ve Complement Naive Bayes ile aynı 320.002 sütunlu seyrek TF-IDF bloklarını "
            "kullandı. Eğitim float64 disk eşlemeli CSR ile, doğrulama ayrı süreçte seyrek parçalarla yapıldı. "
            "Primal L2 ve squared hinge ayarları eğitim öncesinde sabitlendi. "
            "[Eğitim öncesi plan](11_models/linearsvc_plan.md)", "",
            f"SGD’ye göre C precision {points(changes.loc['LinearSVC', 'c_precision'])}, "
            f"C recall {points(changes.loc['LinearSVC', 'c_recall'])}, "
            f"C F1 {points(changes.loc['LinearSVC', 'c_f1'])}, "
            f"C → E {points(changes.loc['LinearSVC', 'c_to_e'])} ve "
            f"E recall {points(changes.loc['LinearSVC', 'e_recall'])} yüzde puan değişti.", "",
            f"Eğitimde sınıflar arasında en yüksek iterasyon sayısı {fit['n_iter']}. "
            f"Yakınsama uyarısı {'alındı' if not fit['converged'] else 'alınmadı'}. "
            f"Eğitim sürecinde en düşük örneklenen kullanılabilir RAM {fit['min_system_available_mib']:.1f} MiB. "
            f"[Eğitim günlüğü]({log_dir}/LinearSVC_fit.json) · "
            f"[Kaynak ölçümleri]({log_dir}/LinearSVC_fit_resources.csv)", ""]
        if colab:
            position = text.index("## Süre ve bellek")
            text[position:position] = [
                "LinearSVC’nin eğitim süresi Google Colab CPU ortamında ölçüldü. "
                "Bu aşamada metrikler ve güven aralıkları kayıtlı tahminlerden yeniden hesaplandı. "
                "[Colab tamamlanma kaydı](../linearsvc_cpu_01/completed.json) · "
                "[Tahmin günlüğü](../linearsvc_cpu_01/logs/LinearSVC.json)", ""]
    text.extend(["", "RSS, girdi doğrulamasından sonraki aşamalarda 0,5 saniye aralıklarla örneklenen süreç "
                 "belleğidir. ComplementNB fit ve tahmin sürelerine seyrek parçaları okuma dahildir. Ağaç özetleme "
                 "süreleri ayrı gösterildi. Aşama 10 SGD süreleri kendi koşusundan alındı. "
                 "[Çalışma süreleri](11_models/timings.csv)", "",
                 "## 12. aşama için çıkarım", "", recommendation, "",
                 "## Doğrulama ve yeniden çalıştırma", "",
                 "Her adayın tahmin dosyası yeniden okundu. 140.016 benzersiz kimliğin tümü referanstaki gerçek "
                 "etiket ve sorgu grubuyla eşleşti. Metrikler ve karışıklık matrisi toplamları tahminlerden "
                 "doğrulandı. Arşiv doğrulaması FULL-EXP6 tahmininin ve blok bildiriminin SHA-256 değerlerini "
                 "çalışma günlükleriyle karşılaştırır. Parquet ve CSR dosyaları eldeyse "
                 "`summarize --verify-inputs` ile bunların SHA-256 değerleri de kontrol edilebilir. "
                 "[Kontroller](11_models/checks.csv) · [Ayarlar ve girdi yolları](11_models/config.json) · "
                 "[Yeniden çalıştırma](../README.md#aşama-11-model-karşılaştırması)"])
    (ROOT / "reports/11_daha_guclu_modeller_raporu.md").write_text("\n".join(text) + "\n", encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "smoke", "train", "summarize"))
    parser.add_argument("--model", choices=CANDIDATES)
    parser.add_argument("--verify-inputs", action="store_true", help="Also verify local Stage 10 Parquet/CSR files")
    args = parser.parse_args()
    full.LOGS = OUT / "logs"
    full.FLOOR_GIB = 0.25
    if args.command == "init":
        init()
    elif args.command == "summarize":
        summarize(verify_inputs=args.verify_inputs)
    elif args.model:
        run(args.model, smoke=args.command == "smoke")
    else:
        parser.error("--model is required with smoke or train")


if __name__ == "__main__":
    main()
