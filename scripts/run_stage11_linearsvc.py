"""Train and validate the full Stage 11 LinearSVC experiment."""

import argparse
import csv
import gc
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import perf_counter
import warnings

import joblib
import numpy as np
import pandas as pd
import psutil
from scipy import sparse
from sklearn.exceptions import ConvergenceWarning
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

import run_stage11_models as stage
from run_stage11_models import OUT, full, read_json, write_json

NAME = "LinearSVC"
MODEL = OUT / f"{NAME}.joblib"
LOGS = OUT / "logs"
PLAN = OUT / "linearsvc_plan.md"


def model_for(scope):
    return LinearSVC(C=1.0, penalty="l2", loss="squared_hinge", dual=False,
                     class_weight="balanced", tol=1e-4, max_iter=1000,
                     random_state=stage.SEED, verbose=scope == "full")


def sample_resources(mon, stop):
    process = psutil.Process()
    process.cpu_percent()
    with (LOGS / f"{mon.command}_resources.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["elapsed_seconds", "stage", "cpu_percent_one_core", "rss_bytes",
                         "private_bytes", "available_bytes", "disk_read_bytes", "disk_write_bytes"])
        while not stop.wait(5):
            memory = process.memory_info()
            disk = psutil.disk_io_counters()
            writer.writerow([round(perf_counter() - mon.t0, 3), mon.stage_name, process.cpu_percent(),
                             memory.rss, getattr(memory, "private", None), psutil.virtual_memory().available,
                             disk.read_bytes if disk else None, disk.write_bytes if disk else None])
            output.flush()


def mapped_train(blocks, rows, directory):
    indptr = np.zeros(rows + 1, dtype=np.int32)
    for block in blocks:
        indptr += block.indptr[:rows + 1]
    nnz = int(indptr[-1])
    paths = [directory / "data.bin", directory / "indices.bin"]
    with paths[0].open("wb") as data, paths[1].open("wb") as indices:
        for start in range(0, rows, stage.CHUNK):
            stop = min(rows, start + stage.CHUNK)
            chunk = stage.sparse_chunk(blocks, start, stop)
            full.require(chunk.nnz == indptr[stop] - indptr[start]
                         and chunk.has_sorted_indices and chunk.has_canonical_format
                         and np.isfinite(chunk.data).all(), "Invalid EXP6 chunk")
            chunk.data.astype(np.float64).tofile(data)
            chunk.indices.tofile(indices)
    data = np.memmap(paths[0], mode="r", dtype=np.float64, shape=(nnz,))
    indices = np.memmap(paths[1], mode="r", dtype=np.int32, shape=(nnz,))
    matrix = sparse.csr_matrix((data, indices, indptr), shape=(rows, 320_002), copy=False)
    full.require(np.shares_memory(matrix.data, data) and np.shares_memory(matrix.indices, indices),
                 "CSR copied mapped arrays")
    return matrix


def fit(scope, mon):
    with mon.stage("verify_inputs"):
        blocks, labels, _, provenance = stage.dataset(verify_csr=True)
    rows = stage.TRAIN_ROWS if scope == "full" else 4096
    train = blocks["train"]
    y = labels["train"][:rows]
    del blocks, labels, _
    nnz = sum(int(block.indptr[rows]) for block in train)
    device = stage.hardware()
    model = model_for(scope)
    preflight = {"hardware": device, "provenance": provenance, "model": NAME, "scope": scope,
                 "plan_sha256": full.file_sha(PLAN), "parameters": model.get_params(),
                 "fit_rows": rows, "feature_count": 320_002, "stored_entries": nnz,
                 "source_csr_bytes": nnz * 8 + (rows + 1) * 4,
                 "fit_csr_bytes": nnz * 12 + (rows + 1) * 4, "fit_data_dtype": "float64",
                 "fit_index_dtype": "int32", "liblinear_node_bytes": (nnz + 2 * rows) * 16}
    mon.extra.update(preflight)
    write_json(LOGS / f"{mon.command}_preflight.json", preflight)
    print(preflight | {"provenance": "verified"}, flush=True)
    mon.check("Free disk for mapped CSR", device["free_disk_bytes"] > preflight["fit_csr_bytes"])
    with TemporaryDirectory(prefix="linearsvc_", dir=stage.CACHE) as directory:
        with mon.stage("assemble_train"):
            matrix = mapped_train(train, rows, Path(directory))
        del train
        gc.collect()
        mon.matrix(NAME, "train", matrix)
        with warnings.catch_warnings(record=True) as caught, threadpool_limits(limits=1):
            warnings.simplefilter("always")
            with mon.stage("fit"):
                model.fit(matrix, y)
        mon.extra.update(n_iter=int(model.n_iter_),
                         converged=not any(issubclass(w.category, ConvergenceWarning) for w in caught),
                         warnings=[{"category": w.category.__name__, "message": str(w.message)} for w in caught])
        if scope == "full":
            with mon.stage("save_model"):
                temporary = MODEL.with_suffix(".tmp")
                joblib.dump(model, temporary)
                temporary.replace(MODEL)
                mon.extra["model_sha256"] = full.file_sha(MODEL)
        del matrix
    if scope == "smoke":
        predict(mon, model)


def predict(mon, model=None):
    smoke = model is not None
    if not smoke:
        fit_log = read_json(LOGS / "LinearSVC_fit.json")
        extra = fit_log["extra"]
        mon.check("Full fitted model checksum", extra["status"] == "ok" and
                  extra["model_sha256"] == full.file_sha(MODEL))
        model = joblib.load(MODEL)
    with mon.stage("verify_inputs"):
        blocks, _, reference, provenance = stage.dataset(verify_csr=True)
    if not smoke:
        mon.check("Fit and predict used the same provenance", extra["provenance"] == provenance)
        mon.extra["model_sha256"] = extra["model_sha256"]
    count = 1024 if smoke else stage.VAL_ROWS
    validation = blocks["validation"]
    del blocks, _
    mon.check("Model classes and feature count",
              set(model.classes_) == set(full.LABELS) and model.n_features_in_ == 320_002)
    with mon.stage("predict"), threadpool_limits(limits=1):
        prediction = np.concatenate([
            model.predict(stage.sparse_chunk(validation, start, min(start + stage.CHUNK, count)))
            for start in range(0, count, stage.CHUNK)])
    frame = reference[stage.IDENTITY].iloc[:count].copy()
    frame[NAME] = prediction
    tag = f"smoke_{NAME}" if smoke else NAME
    path = OUT / f"validation_predictions_{tag}.csv"
    temporary = path.with_suffix(".tmp")
    frame.to_csv(temporary, index=False)
    readback = pd.read_csv(temporary)
    aligned = stage.align_predictions(NAME, readback, frame[stage.IDENTITY])
    mon.check("Predictions round-trip with reference identity, labels and groups",
              list(readback) == [*stage.IDENTITY, NAME] and np.array_equal(aligned, prediction))
    temporary.replace(path)
    mon.extra.update(predict_rows=count, prediction_sha256=full.file_sha(path), provenance=provenance)
    if not smoke:
        scores, _, confusion, _ = stage.evaluate(frame.gercek_etiket, aligned)
        mon.check("Validation and C support", confusion.sum() == stage.VAL_ROWS and confusion[2].sum() == 3073)
        mon.extra["metrics"] = scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("smoke", "fit", "predict"))
    args = parser.parse_args()
    full.LOGS = LOGS
    full.FLOOR_GIB = 0.25
    tag = {"smoke": "smoke_LinearSVC", "fit": "LinearSVC_fit", "predict": "LinearSVC"}[args.command]
    if args.command == "fit":
        full.require(not MODEL.exists(), "A fitted LinearSVC exists; use predict")
    mon = full.Monitor(tag)
    stop = Event()
    sampler = Thread(target=sample_resources, args=(mon, stop), daemon=True)
    sampler.start()
    try:
        if args.command == "predict":
            predict(mon)
        else:
            fit("full" if args.command == "fit" else "smoke", mon)
    except BaseException as error:
        mon.extra.update(status="failed", error=repr(error))
        raise
    finally:
        stop.set()
        sampler.join()
        mon.save()


if __name__ == "__main__":
    main()
