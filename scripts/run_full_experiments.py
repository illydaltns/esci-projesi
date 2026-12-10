"""Memory-aware full-train field experiments for stages 09 and 10.

Every command runs in its own process so that train/validation blocks, texts and
models have separate lifecycles.  Representation, vocabulary limits, missing-field
policy and Balanced SGD settings are the archived stage 08 ones; only *how* the
same values are computed and stored changes:

* TF-IDF vocabularies are fitted with an exact, disk-partitioned re-implementation
  of scikit-learn's CountVectorizer/TfidfTransformer fit (weighted unique documents),
  verified against scikit-learn itself before use.
* Transforms are applied in row chunks with the unchanged ``FieldFeatures.transform``
  and written to disk as raw CSR arrays.
* Condition matrices are assembled chunk by chunk into preallocated float32/int32
  CSR arrays, so no full-size temporary copy is created.

Stage 09 defaults to its archived workflow. Use --stage 10 for the separate
outputs and disk-backed training path, with verification in stage10_results.py.
"""

import argparse
from contextlib import ExitStack, contextmanager, nullcontext
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import threading
import time
import warnings

import numpy as np
import pandas as pd
import psutil
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import scipy
from scipy import sparse
import sklearn
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.utils.class_weight import compute_class_weight
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esci_features import FIELDS, FieldFeatures, assemble, csr_digest, require  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
TABLES = ROOT / "reports/tables"
OUT = ROOT / "reports/09_full"
LOGS = OUT / "logs"
MODELS = OUT / "models"
CACHE = ROOT / "data/cache_09"
KEY = ["product_id", "product_locale"]
LABELS = ["E", "S", "C", "I"]
GIB = 2**30
FLOOR_GIB = 1.5            # minimum system-available RAM; below this the process aborts itself
OVERHEAD_GIB = 0.8         # process baseline + chunk buffers used in the pre-flight estimate
CONDITIONS = {
    "FULL-EXP1": ("title",),
    "FULL-EXP2": ("title", "brand"),
    "FULL-EXP5": ("title", "bullet"),
}
STAGE10_CONDITIONS = {
    **CONDITIONS,
    "FULL-EXP3": ("title", "description"),
    "FULL-EXP4": ("title", "brand", "description"),
    "FULL-EXP6": ("title", "brand", "bullet"),
    "FULL-EXP7": ("title", "description", "bullet"),
    "FULL-EXP8": ("title", "brand", "description", "bullet"),
}
STAGE10_NEW = tuple(name for name in STAGE10_CONDITIONS if name not in CONDITIONS)
STAGE10 = False
PILOT_NAME = {"FULL-EXP1": "PILOT-EXP1", "FULL-EXP2": "PILOT-EXP2", "FULL-EXP5": "PILOT-EXP5"}
NB06_VOCAB_SHA = "d01859e99c159ea49d01b1fc8d28135804aa182813137839352ef1e0d49449f8"
NB06_SGD = dict(loss="log_loss", penalty="l2", alpha=1e-5, max_iter=30, tol=1e-3, random_state=42,
                early_stopping=False, class_weight="balanced", n_jobs=1)
RECORD = np.dtype([("h1", "<i8"), ("h2", "<i8"), ("df", "<i8"), ("tf", "<i8")])


# --------------------------------------------------------------------------- monitoring
class Monitor:
    """Samples process RSS and system-available RAM; aborts below the safety floor."""

    def __init__(self, command, interval=0.5):
        LOGS.mkdir(parents=True, exist_ok=True)
        self.command, self.interval = command, interval
        self.proc = psutil.Process()
        self.t0 = time.perf_counter()
        self.stage_name = "start"
        self.samples, self.timings, self.checks, self.matrices = [], [], [], []
        self.extra = {"command": command, "python": platform.python_version()}
        self.trim_working_set = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    def _sample(self):
        rss = self.proc.memory_info().rss
        avail = psutil.virtual_memory().available
        with self._lock:
            self.samples.append((time.perf_counter() - self.t0, self.stage_name, rss, avail))
        return rss, avail

    def _run(self):
        while not self._stop.is_set():
            rss, avail = self._sample()
            if (self.trim_working_set is not None and self.stage_name == "sgd_fit"
                    and avail < (FLOOR_GIB + 0.15) * GIB and self.trim_working_set()):
                self.extra["working_set_trims"] = self.extra.get("working_set_trims", 0) + 1
                rss, avail = self._sample()
            if avail < FLOOR_GIB * GIB:
                self.extra["status"] = "aborted_low_memory"
                self.extra["abort_detail"] = f"available={avail / GIB:.2f} GiB rss={rss / GIB:.2f} GiB stage={self.stage_name}"
                print("ABORT", self.extra["abort_detail"], flush=True)
                self.save()
                os._exit(3)
            time.sleep(self.interval)

    @contextmanager
    def stage(self, name):
        previous, self.stage_name = self.stage_name, name
        start = time.perf_counter()
        rss0, _ = self._sample()
        try:
            yield
        finally:
            rss1, avail1 = self._sample()
            with self._lock:
                peak = max([s[2] for s in self.samples if s[1] == name] + [rss0, rss1])
                min_avail = min([s[3] for s in self.samples if s[1] == name] + [avail1])
            seconds = time.perf_counter() - start
            self.timings.append({"command": self.command, "stage": name, "seconds": seconds,
                                 "rss_before_mib": rss0 / 2**20, "rss_after_mib": rss1 / 2**20,
                                 "sampled_peak_rss_mib": peak / 2**20,
                                 "min_system_available_mib": min_avail / 2**20})
            print(f"[{self.command}:{name}] {seconds:.1f}s peak RSS {peak / GIB:.2f} GiB", flush=True)
            self.stage_name = previous

    def check(self, name, condition, detail=""):
        self.checks.append({"command": self.command, "check": name, "passed": bool(condition),
                            "detail": str(detail)})
        if not condition:
            self.extra["status"] = "failed"
            self.save()
            raise ValueError(f"{name}: {detail}")

    def record(self, name, condition, detail=""):
        """Non-fatal comparison: recorded (and reported) but does not stop the run."""
        self.checks.append({"command": self.command, "check": name, "passed": bool(condition),
                            "detail": str(detail)})

    def matrix(self, name, split, matrix=None, meta=None):
        if matrix is not None:
            rows, cols = matrix.shape
            nnz = matrix.nnz
            size = matrix.data.nbytes + matrix.indices.nbytes + matrix.indptr.nbytes
        else:
            rows, cols = meta["shape"]
            nnz, size = meta["nnz"], meta["csr_bytes"]
        self.matrices.append({"command": self.command, "name": name, "split": split, "rows": rows,
                              "features": cols, "nnz": nnz, "sparsity": 1 - nnz / (rows * cols),
                              "csr_mib": size / 2**20})

    def save(self):
        self._stop.set()
        info = self.proc.memory_info()
        self.extra.setdefault("status", "ok")
        self.extra["os_peak_working_set_mib"] = getattr(info, "peak_wset", info.rss) / 2**20
        with self._lock:
            samples = list(self.samples)
        self.extra["sampled_peak_rss_mib"] = max((s[2] for s in samples), default=0) / 2**20
        self.extra["min_system_available_mib"] = min((s[3] for s in samples), default=0) / 2**20
        self.extra["seconds_total"] = time.perf_counter() - self.t0
        log = {"extra": self.extra, "timings": self.timings, "checks": self.checks, "matrices": self.matrices}
        (LOGS / f"{self.command}.json").write_text(json.dumps(log, indent=2, default=_jsonable), encoding="utf-8")
        pd.DataFrame(samples, columns=["t_seconds", "stage", "rss_bytes", "available_bytes"]).to_csv(
            LOGS / f"{self.command}_memory.csv", index=False)


def _jsonable(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (set, tuple)):
        return list(value)
    if isinstance(value, Path):
        return value.as_posix()
    return str(value)


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def array_digest(array):
    return hashlib.sha256(pd.util.hash_array(array).tobytes()).hexdigest()


def reference_config():
    return json.loads((ROOT / "reports/weight_config.json").read_text(encoding="utf-8"))


def tfidf_parameters(base, max_features):
    parameters = dict(base, max_features=max_features)
    parameters["dtype"] = np.dtype(parameters["dtype"]).type
    parameters["ngram_range"] = tuple(parameters["ngram_range"])
    return parameters


# --------------------------------------------------------------------------- data access
def load_rows(mon, reference, pilot=False):
    columns = ["example_id", "query_id", "query_group", "query", "query_normalized",
               *KEY, "esci_label", "analysis_split"]
    path = (DATA / "us_matches_split.parquet").resolve(strict=True)
    eligible = pd.read_parquet(path, columns=columns,
                               filters=[("analysis_split", "in", ["train", "validation"])],
                               use_threads=not STAGE10)
    if STAGE10:
        mon.extra["matches_read"] = str(path)
    assignments = eligible[["example_id", "analysis_split"]].sort_values("example_id")
    split_hash = hashlib.sha256(pd.util.hash_pandas_object(assignments, index=False).values.tobytes()).hexdigest()
    mon.check("Train/validation assignments equal archived split hash", split_hash == reference["split_sha256"])
    train = eligible.loc[eligible["analysis_split"].eq("train")].reset_index(drop=True)
    validation = eligible.loc[eligible["analysis_split"].eq("validation")].reset_index(drop=True)
    del eligible, assignments
    mon.check("Full train rows = 1,253,047", len(train) == 1_253_047)
    mon.check("Validation rows = 140,016", len(validation) == 140_016 and validation["example_id"].is_unique)
    for name in ("query_id", "query_group", "query_normalized"):
        mon.check(f"No train/validation overlap in {name}", not set(train[name]).intersection(validation[name]))
    if pilot:
        saved = pd.read_csv(TABLES / "pilot_secilen_ornekler.csv")
        groups = pd.read_csv(TABLES / "pilot_secilen_gruplar.csv")["query_group"]
        train = train.loc[train["query_group"].isin(groups)].reset_index(drop=True)
        mon.check("Pilot train membership equals archived sample", train[["example_id", "query_group"]].sort_values(
            "example_id").reset_index(drop=True).equals(saved.sort_values("example_id").reset_index(drop=True)))
        mon.check("Pilot train row/label order equals archived hashes",
                  array_digest(train["example_id"].to_numpy()) == reference["train_row_order_sha256"]
                  and array_digest(train["esci_label"].to_numpy()) == reference["train_label_order_sha256"])
    if STAGE10:
        mon.check("Training IDs are unique", train["example_id"].is_unique)
        mon.extra["row_order_sha256"] = {
            split: array_digest(frame["example_id"].to_numpy())
            for split, frame in (("train", train), ("validation", validation))
        }
        mon.extra["label_order_sha256"] = {
            split: array_digest(frame["esci_label"].to_numpy())
            for split, frame in (("train", train), ("validation", validation))
        }
        train = train.drop(columns=["query_id", "query_normalized"])
        validation = validation.drop(columns=["query_id", "query_normalized"])
    return train, validation


def load_field(field_column, frames, mon=None):
    """Read only one prepared product field for the products used by the given frames."""
    ids = pd.concat([frame["product_id"] for frame in frames]).unique().tolist()
    path = (DATA / "us_products_prepared.parquet").resolve(strict=True)
    columns = KEY + [field_column]
    if STAGE10:
        parquet = pq.ParquetFile(path, memory_map=True)
        value_set = pa.array(ids, type=parquet.schema_arrow.field("product_id").type)
        CACHE.mkdir(parents=True, exist_ok=True)
        text_path = CACHE / f"{mon.command}_{field_column}_{sum(map(len, frames))}.arrow"
        schema = pa.schema([parquet.schema_arrow.field(column) for column in columns])
        with pa.OSFile(str(text_path), "wb") as stream, pa.ipc.new_file(stream, schema) as writer:
            for batch in parquet.iter_batches(batch_size=8192, columns=columns, use_threads=False):
                ids_in_batch = batch.column("product_id")
                eligible = pc.and_(pc.equal(batch.column("product_locale"), "us"),
                                   pc.is_in(ids_in_batch, value_set=value_set))
                writer.write_batch(batch.select(columns).filter(eligible))
        parquet.close()
        with pa.memory_map(str(text_path)) as stream:
            table = pa.ipc.open_file(stream).read_all()
        pa.default_memory_pool().release_unused()
    else:
        catalog = ds.dataset(path, format="parquet")
        predicate = (ds.field("product_locale") == "us") & ds.field("product_id").isin(ids)
        table = catalog.to_table(columns=columns, filter=predicate)
    if STAGE10:
        mon.extra["products_read_path"] = str(path)
    products = table.to_pandas(types_mapper=pd.ArrowDtype) if STAGE10 else table.to_pandas()
    del table
    require(not products.duplicated(KEY).any(), "Duplicate catalog keys")
    index = pd.MultiIndex.from_frame(products[KEY])
    positions = []
    for frame in frames:
        pos = index.get_indexer(pd.MultiIndex.from_frame(frame[KEY]))
        require((pos >= 0).all(), f"Missing catalog rows for {field_column}")
        positions.append(pos)
    texts = products[field_column].reset_index(drop=True)
    require(not texts.isna().any(), f"Null prepared text in {field_column}")
    return texts, positions


def text_frame(rows, texts, positions, field_column, start=0, stop=None):
    stop = len(rows) if stop is None else stop
    return pd.DataFrame({
        "example_id": rows["example_id"].iloc[start:stop].to_numpy(),
        "query": rows["query"].iloc[start:stop].to_numpy(),
        field_column: texts.take(positions[start:stop]).to_numpy(),
        "analysis_split": rows["analysis_split"].iloc[start:stop].to_numpy(),
    })


# --------------------------------------------------------------------------- exact vocabulary fit
def weighted_documents(train, texts, train_positions):
    """The fit corpus (each train query + each train product text) as unique texts with multiplicities."""
    queries = train["query"].value_counts(sort=False)
    counts = np.bincount(train_positions, minlength=len(texts))
    used = np.flatnonzero(counts)
    if STAGE10:
        # Keep long product strings Arrow-backed. One document per product with
        # its occurrence count yields the same DF and TF as deduplicating by text.
        present = texts.ne("").to_numpy(dtype=bool)
        used = used[present[used]]
        query_docs = pd.Series(queries.index, dtype=texts.dtype)
        docs = WeightedTexts(query_docs, texts, used)
        weights = np.concatenate([queries.to_numpy(dtype=np.int64), counts[used]])
        return docs, weights, 2 * len(train)
    products = pd.Series(counts[used], index=texts.take(used).to_numpy()).groupby(level=0, sort=False).sum()
    docs = pd.concat([queries, products])
    docs = docs[docs.index != ""]          # empty documents add samples but no terms
    return docs.index.to_numpy(dtype=object), docs.to_numpy(dtype=np.int64), 2 * len(train)


class WeightedTexts:
    """Read each fit chunk from the original Arrow text buffers."""

    def __init__(self, queries, products, positions):
        self.queries = queries
        self.products = products
        self.positions = positions

    def __len__(self):
        return len(self.queries) + len(self.positions)

    def __getitem__(self, chunk):
        boundary = len(self.queries)
        start, stop, _ = chunk.indices(len(self))
        start_product = max(0, start - boundary)
        stop_product = max(0, stop - boundary)
        return [*self.queries.iloc[start:min(stop, boundary)],
                *self.products.take(self.positions[start_product:stop_product])]


def counting_vectorizer(parameters):
    keys = ("input", "encoding", "decode_error", "strip_accents", "lowercase", "preprocessor", "tokenizer",
            "stop_words", "token_pattern", "ngram_range", "analyzer")
    return CountVectorizer(**{key: parameters[key] for key in keys}, dtype=np.int64)


def term_keys(terms):
    h1 = np.fromiter((hash(term) for term in terms), dtype=np.int64, count=len(terms))
    h2 = np.fromiter((hash(term + "\x1f") for term in terms), dtype=np.int64, count=len(terms))
    return h1, h2


def chunk_counts(counter, texts, weights):
    try:
        matrix = counter.fit_transform(list(texts))
    except ValueError:                       # chunk without any token
        return None, None, None
    binary = matrix.copy()
    binary.data[:] = 1
    df = binary.T @ weights
    tf = matrix.T @ weights
    return counter.get_feature_names_out(), df, tf


def exact_fit(name, parameters, docs, weights, n_docs, mon, workdir, chunk=20_000, partitions=64):
    """Return a TfidfVectorizer equal to TfidfVectorizer(**parameters).fit(corpus) without holding
    the full document-term matrix: weighted counts are partitioned on disk by 128-bit term keys."""
    require(isinstance(parameters["min_df"], int) and parameters["max_df"] == 1.0 and not parameters["binary"],
            "exact_fit supports integer min_df, max_df=1.0 and binary=False")
    limit, min_df = parameters["max_features"], parameters["min_df"]
    counter = counting_vectorizer(parameters)
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True)
    handles = [open(workdir / f"part_{p:03d}.bin", "wb") for p in range(partitions)]
    records_written = 0
    with mon.stage(f"{name}_exact_fit_count"):
        try:
            for start in range(0, len(docs), chunk):
                terms, df, tf = chunk_counts(counter, docs[start:start + chunk], weights[start:start + chunk])
                if terms is None:
                    continue
                h1, h2 = term_keys(terms)
                part = (h1 & (partitions - 1)).astype(np.int64)
                order = np.argsort(part, kind="stable")
                block = np.empty(len(terms), dtype=RECORD)
                block["h1"], block["h2"], block["df"], block["tf"] = h1[order], h2[order], df[order], tf[order]
                bounds = np.searchsorted(part[order], np.arange(partitions + 1))
                for p in range(partitions):
                    if bounds[p + 1] > bounds[p]:
                        block[bounds[p]:bounds[p + 1]].tofile(handles[p])
                records_written += len(terms)
                del terms, df, tf, h1, h2, part, order, block
        finally:
            for handle in handles:
                handle.close()
    keys1, keys2, dfs, tfs = [], [], [], []
    unique_terms = 0
    with mon.stage(f"{name}_exact_fit_reduce"):
        for p in range(partitions):
            path = workdir / f"part_{p:03d}.bin"
            records = np.fromfile(path, dtype=RECORD)
            path.unlink()
            if not len(records):
                continue
            records = records[np.lexsort((records["h2"], records["h1"]))]
            new = np.ones(len(records), dtype=bool)
            new[1:] = (records["h1"][1:] != records["h1"][:-1]) | (records["h2"][1:] != records["h2"][:-1])
            starts = np.flatnonzero(new)
            df = np.add.reduceat(records["df"], starts)
            tf = np.add.reduceat(records["tf"], starts)
            unique_terms += len(starts)
            keep = df >= min_df
            keys1.append(records["h1"][starts][keep])
            keys2.append(records["h2"][starts][keep])
            dfs.append(df[keep])
            tfs.append(tf[keep])
            del records, new, starts, df, tf, keep
        keys1, keys2 = np.concatenate(keys1), np.concatenate(keys2)
        dfs, tfs = np.concatenate(dfs), np.concatenate(tfs)
    masked = len(dfs)
    stats = {"field": name, "unique_documents": len(docs), "n_samples": n_docs, "records_written": records_written,
             "unique_terms": unique_terms, "terms_with_min_df": masked, "max_term_frequency": int(tfs.max())}
    selected = np.arange(masked)
    straddle = False
    if limit is not None and masked > limit:
        threshold = np.partition(tfs, masked - limit)[masked - limit]
        above, ties = int((tfs > threshold).sum()), int((tfs == threshold).sum())
        straddle = above + ties > limit
        stats.update({"cutoff_term_frequency": int(threshold), "terms_above_cutoff": above, "terms_at_cutoff": ties,
                      "tie_straddles_cutoff": straddle})
        if not straddle:
            selected = np.flatnonzero(tfs >= threshold)
    if straddle:
        # scikit-learn: (-tfs[mask]).argsort()[:limit] over features in alphabetical order, with tfs being
        # float32 column sums.  Rebuild exactly that array and make the same call.
        mon.check(f"{name}: all term frequencies exact in float32 (max < 2^24)", tfs.max() < 2**24, int(tfs.max()))
        names = recover_terms(name, counter, docs, keys1, keys2, chunk, mon, "recover_all_min_df_terms")
        with mon.stage(f"{name}_exact_fit_alphabetical_argsort"):
            order = np.argsort(names, kind="stable")
            alphabetical_tf = tfs[order].astype(np.float32)
            selected = order[(-alphabetical_tf).argsort()[:limit]]
            del alphabetical_tf, order
        terms_selected = names[selected]
        del names
    else:
        terms_selected = recover_terms(name, counter, docs, keys1[selected], keys2[selected], chunk, mon,
                                       "recover_selected_terms")
    df_selected = dfs[selected]
    alphabetical = np.argsort(terms_selected, kind="stable")
    terms = terms_selected[alphabetical].tolist()
    vocabulary = {term: index for index, term in enumerate(terms)}
    mon.check(f"{name}: selected vocabulary terms are unique", len(vocabulary) == len(terms))
    df = df_selected[alphabetical].astype(np.float32)
    df += 1.0                                     # TfidfTransformer.fit with smooth_idf=True, float32 counts
    idf = np.full_like(df, fill_value=n_docs + 1, dtype=np.float32)
    idf /= df
    np.log(idf, out=idf)
    idf += 1.0
    vectorizer = TfidfVectorizer(**parameters)
    vectorizer.vocabulary_ = vocabulary
    vectorizer.fixed_vocabulary_ = False
    vectorizer.idf_ = idf
    shutil.rmtree(workdir, ignore_errors=True)
    stats["vocabulary_size"] = len(vocabulary)
    return vectorizer, stats


def recover_terms(name, counter, docs, keys1, keys2, chunk, mon, stage):
    """Map 128-bit term keys back to their strings with a second counting pass (object array aligned to keys)."""
    count = len(keys1)
    order = np.argsort(keys1, kind="stable")
    sorted_h1 = keys1[order]
    mon.check(f"{name}: first 64-bit key unique among {count:,} terms", count < 2 or bool(np.all(np.diff(sorted_h1) != 0)))
    names = np.empty(count, dtype=object)
    filled = np.zeros(count, dtype=bool)
    with mon.stage(f"{name}_exact_fit_{stage}"):
        for start in range(0, len(docs), chunk):
            try:
                terms = counter.fit(list(docs[start:start + chunk])).get_feature_names_out()
            except ValueError:
                continue
            h1 = np.fromiter((hash(term) for term in terms), dtype=np.int64, count=len(terms))
            pos = np.searchsorted(sorted_h1, h1)
            pos[pos == count] = 0
            hit = sorted_h1[pos] == h1
            if not hit.any():
                continue
            candidates = terms[hit]
            target = order[pos[hit]]
            h2 = np.fromiter((hash(term + "\x1f") for term in candidates), dtype=np.int64, count=len(candidates))
            match = h2 == keys2[target]
            target, candidates = target[match], candidates[match]
            seen = filled[target]
            require(all(names[t] == c for t, c in zip(target[seen], candidates[seen])),
                    f"{name}: 128-bit term key collision")
            names[target[~seen]] = candidates[~seen]
            filled[target] = True
            if filled.all():
                break
    mon.check(f"{name}: every required term recovered ({count:,})", bool(filled.all()))
    return names


def vocabulary_record(vectorizer, field_column, max_features):
    vocabulary = vectorizer.vocabulary_
    encoded = json.dumps(vocabulary, sort_keys=True, default=int).encode()
    return {"field": field_column, "max_features": max_features, "size": len(vocabulary),
            "vocabulary_sha256": hashlib.sha256(encoded).hexdigest(),
            "idf_sha256": hashlib.sha256(vectorizer.idf_.tobytes()).hexdigest(),
            "vocabulary": vocabulary, "idf": vectorizer.idf_.tolist()}


# --------------------------------------------------------------------------- disk CSR blocks
class DiskCSR:
    def __init__(self, directory):
        self.dir = Path(directory)
        self.meta = json.loads((self.dir / "meta.json").read_text(encoding="utf-8"))
        self.indptr = np.load(self.dir / "indptr.npy")
        self.example_ids = np.load(self.dir / "example_ids.npy")
        self.shape = tuple(self.meta["shape"])

    def rows(self, start, stop):
        lo, hi = int(self.indptr[start]), int(self.indptr[stop])
        data = np.fromfile(self.dir / "data.bin", dtype=np.float32, count=hi - lo, offset=4 * lo)
        indices = np.fromfile(self.dir / "indices.bin", dtype=np.int32, count=hi - lo, offset=4 * lo)
        indptr = (self.indptr[start:stop + 1] - lo).astype(np.int32)
        return sparse.csr_matrix((data, indices, indptr), shape=(stop - start, self.shape[1]))


def streamed_digest(shape, data_path, indices_path, indptr):
    digest = hashlib.sha256(str(((int(shape[0]), int(shape[1])), "float32")).encode())
    for path in (data_path, indices_path):
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(64 * 2**20), b""):
                digest.update(chunk)
    digest.update(memoryview(indptr))
    return digest.hexdigest()


def write_block(directory, builder, rows, texts, positions, mon, chunk=50_000):
    """Chunked FieldFeatures.transform written as raw CSR arrays; returns the block meta."""
    directory = Path(directory)
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)
    indptr = [np.zeros(1, dtype=np.int64)]
    nnz, width, missing = 0, None, np.zeros(len(rows), dtype=bool)
    with (directory / "data.bin").open("wb") as data_file, (directory / "indices.bin").open("wb") as index_file:
        for start in range(0, len(rows), chunk):
            stop = min(start + chunk, len(rows))
            frame = text_frame(rows, texts, positions, builder.field, start, stop)
            missing[start:stop] = frame[builder.field].eq("").to_numpy()
            block = builder.transform(frame)
            require(np.array_equal(block.example_ids, rows["example_id"].iloc[start:stop].to_numpy()),
                    "Chunk example_id misalignment")
            matrix = block.matrix
            width = matrix.shape[1] if width is None else width
            require(matrix.shape[1] == width, "Chunk width changed")
            matrix.data.astype(np.float32, copy=False).tofile(data_file)
            matrix.indices.astype(np.int32, copy=False).tofile(index_file)
            indptr.append(matrix.indptr[1:].astype(np.int64) + nnz)
            nnz += matrix.nnz
            del frame, block, matrix
    indptr = np.concatenate(indptr)
    index_dtype = np.int32 if max(nnz, width) < 2**31 else np.int64
    indptr = indptr.astype(index_dtype)
    np.save(directory / "indptr.npy", indptr)
    np.save(directory / "example_ids.npy", rows["example_id"].to_numpy())
    np.save(directory / "missing.npy", missing)
    meta = {"shape": [len(rows), int(width)], "nnz": int(nnz), "index_dtype": np.dtype(index_dtype).name,
            "csr_bytes": int(nnz * 8 + indptr.nbytes),
            "sha256": streamed_digest((len(rows), width), directory / "data.bin", directory / "indices.bin", indptr)}
    (directory / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def assemble_from_disk(blocks, example_ids, chunk=50_000, backing=None):
    """Equivalent of esci_features.assemble for on-disk blocks, without full-size temporaries."""
    for block in blocks:
        require(np.array_equal(block.example_ids, example_ids), f"Misaligned block {block.dir.name}")
    rows = len(example_ids)
    lengths = sum(np.diff(block.indptr.astype(np.int64)) for block in blocks)
    indptr = np.zeros(rows + 1, dtype=np.int64)
    np.cumsum(lengths, out=indptr[1:])
    nnz, width = int(indptr[-1]), sum(block.shape[1] for block in blocks)
    index_dtype = np.int32 if max(nnz, width) < 2**31 else np.int64
    with ExitStack() as files:
        if backing is None:
            data = np.empty(nnz, dtype=np.float32)
            indices = np.empty(nnz, dtype=index_dtype)
        else:
            data_file = files.enter_context((backing / "data.bin").open("wb"))
            index_file = files.enter_context((backing / "indices.bin").open("wb"))
        for start in range(0, rows, chunk):
            stop = min(start + chunk, rows)
            parts = [block.rows(start, stop) for block in blocks]
            piece = parts[0] if len(parts) == 1 else sparse.hstack(parts, format="csr", dtype=np.float32)
            lo, hi = indptr[start], indptr[stop]
            require(piece.nnz == hi - lo, "Assembled chunk size differs")
            require(np.isfinite(piece.data).all(), "Assembled chunk contains nonfinite values")
            if backing is None:
                data[lo:hi] = piece.data
                indices[lo:hi] = piece.indices
            else:
                piece.data.tofile(data_file)
                piece.indices.astype(index_dtype, copy=False).tofile(index_file)
            del parts, piece
    if backing is not None:
        # Map the completed files for SGD after closing the streaming writers.
        data = np.memmap(backing / "data.bin", mode="r+", shape=(nnz,), dtype=np.float32)
        indices = np.memmap(backing / "indices.bin", mode="r+", shape=(nnz,), dtype=index_dtype)
    matrix = sparse.csr_matrix((data, indices, indptr.astype(index_dtype)), shape=(rows, width), copy=False)
    require(np.shares_memory(matrix.data, data) and np.shares_memory(matrix.indices, indices),
            "CSR constructor copied the preallocated arrays")
    require(matrix.dtype == np.float32, "Assembled matrix is not float32")
    return matrix


def block_dir(scope, field, split):
    return CACHE / scope / f"{field}_{split}"


# --------------------------------------------------------------------------- commands
def protected_paths():
    paths = [ROOT / "requirements.txt", *(ROOT / "docs").glob("*")]
    if not STAGE10:
        paths.append(ROOT / "README.md")
    editable_scripts = {"run_full_experiments.py", "stage10_results.py"} if STAGE10 else {"run_full_experiments.py"}
    paths += [p for p in (ROOT / "scripts").glob("*.py") if p.name not in editable_scripts]
    if STAGE10:
        paths += [p for p in (ROOT / "pilot_validation_3121").glob("*") if p.is_file()]
    for directory in ("notebooks", "reports"):
        paths += [p for p in (ROOT / directory).rglob("*") if p.is_file() and OUT not in p.parents]
    paths += [p for p in (ROOT / "data").glob("*.parquet")] + [p for p in DATA.glob("*") if p.is_file()]
    return sorted(set(paths))


def cmd_init(_):
    mon = Monitor("init")
    OUT.mkdir(parents=True, exist_ok=True)
    with mon.stage("protected_hashes"):
        hashes = {p.relative_to(ROOT).as_posix(): file_sha(p) for p in protected_paths()}
    (OUT / "protected_before.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
    vm = psutil.virtual_memory()
    disk = shutil.disk_usage(ROOT)
    import pyarrow, threadpoolctl
    hardware = {
        "ram_total_gib": vm.total / GIB, "ram_available_gib_at_start": vm.available / GIB,
        "cpu_physical_cores": psutil.cpu_count(logical=False), "cpu_logical_cores": psutil.cpu_count(logical=True),
        "cpu": platform.processor(), "disk_free_gib": disk.free / GIB, "disk_total_gib": disk.total / GIB,
        "swap_total_gib": psutil.swap_memory().total / GIB, "platform": platform.platform(),
        "safety_floor_available_gib": FLOOR_GIB,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                     "scipy": scipy.__version__, "scikit-learn": sklearn.__version__, "pyarrow": pyarrow.__version__,
                     "psutil": psutil.__version__, "threadpoolctl": threadpoolctl.__version__},
    }
    (OUT / "hardware.json").write_text(json.dumps(hardware, indent=2), encoding="utf-8")
    mon.extra["protected_files"] = len(hashes)
    mon.save()


def cmd_regress(_):
    """Pilot regression: exact fit, chunked transform and disk assembly reproduce stage 08 exactly."""
    mon = Monitor("regress")
    reference = reference_config()
    pilot_config = json.loads((ROOT / "reports/08_pilot/config.json").read_text(encoding="utf-8"))
    archived = pd.read_csv(ROOT / "reports/08_pilot/validation_predictions.csv")
    with mon.stage("read_rows"):
        train, validation = load_rows(mon, reference, pilot=True)
        mon.check("Validation order equals archived predictions",
                  np.array_equal(validation["example_id"].to_numpy(), archived["example_id"].to_numpy()))
    direct_blocks = {"train": {}, "validation": {}}
    for name in ("title", "brand", "bullet"):
        field_column, max_features = FIELDS[name]
        parameters = tfidf_parameters(reference["tfidf"], max_features)
        with mon.stage(f"{name}_read_field"):
            texts, (pos_train, pos_val) = load_field(field_column, [train, validation])
        with mon.stage(f"{name}_sklearn_fit"):
            direct = FieldFeatures(name, reference["tfidf"])
            direct.fit(text_frame(train, texts, pos_train, field_column))
            direct_record = vocabulary_record(direct.vectorizer, field_column, max_features)
        archived_record = reference if name == "title" else pilot_config["vocabularies"][name]
        mon.check(f"{name}: scikit-learn pilot vocabulary/IDF equal archived stage 08",
                  all(direct_record[k] == archived_record[k] for k in ("vocabulary_sha256", "idf_sha256")))
        docs, weights, n_docs = weighted_documents(train, texts, pos_train)
        vectorizer, stats = exact_fit(name, parameters, docs, weights, n_docs, mon, CACHE / "tmp_counts")
        exact_record = vocabulary_record(vectorizer, field_column, max_features)
        mon.extra[f"exact_fit_{name}"] = stats
        mon.check(f"{name}: exact disk fit equals scikit-learn fit (vocabulary and IDF bytes)",
                  all(direct_record[k] == exact_record[k] for k in ("vocabulary_sha256", "idf_sha256")))
        builder = FieldFeatures(name, reference["tfidf"])
        builder.vectorizer = vectorizer
        for split, rows, pos in (("train", train, pos_train), ("validation", validation, pos_val)):
            with mon.stage(f"{name}_{split}_chunked_transform"):
                meta = write_block(block_dir("pilot", name, split), builder, rows, texts, pos, mon, chunk=20_000)
            with mon.stage(f"{name}_{split}_direct_transform"):
                block = direct.transform(text_frame(rows, texts, pos, field_column))
                direct_blocks[split][name] = block
            mon.check(f"{name} {split}: chunked disk CSR equals direct transform (sha256)",
                      meta["sha256"] == csr_digest(block.matrix), meta["sha256"])
            if name == "title":
                mon.check(f"title {split}: CSR equals archived Balanced/A matrix hash",
                          meta["sha256"] == reference["matrix_sha256"][split])
        del texts, direct, vectorizer, builder
        gc.collect()
    ids = {"train": train["example_id"].to_numpy(), "validation": validation["example_id"].to_numpy()}
    labels = train["esci_label"].to_numpy()
    for condition, fields in CONDITIONS.items():
        matrices = {}
        for split in ("train", "validation"):
            blocks = [DiskCSR(block_dir("pilot", f, split)) for f in fields]
            matrices[split] = assemble_from_disk(blocks, ids[split], chunk=20_000)
            expected = assemble(direct_blocks[split], fields, ids[split])
            mon.check(f"{condition} {split}: disk assembly equals esci_features.assemble (sha256)",
                      csr_digest(matrices[split]) == csr_digest(expected))
        model = SGDClassifier(**reference["models"]["balanced"])
        with threadpool_limits(limits=reference["numeric_thread_limit"]):
            with mon.stage(f"{condition}_pilot_fit"):
                model.fit(matrices["train"], labels)
            prediction = model.predict(matrices["validation"])
        mismatch = int((prediction != archived[PILOT_NAME[condition]].to_numpy()).sum())
        mon.extra[f"{condition}_pilot_prediction_mismatches"] = mismatch
        mon.check(f"{PILOT_NAME[condition]}: predictions equal archived stage 08 ({mismatch} differences)", mismatch == 0)
    shutil.rmtree(CACHE / "pilot", ignore_errors=True)
    mon.save()


def cmd_subset_check(args):
    """Exact fit vs scikit-learn on a larger full-train prefix (memory-feasible size)."""
    mon = Monitor(f"subset_check_{args.field}")
    reference = reference_config()
    with mon.stage("read_rows"):
        train, validation = load_rows(mon, reference)
        train = train.iloc[: int(len(train) * args.frac)].reset_index(drop=True)
    field_column, max_features = FIELDS[args.field]
    parameters = tfidf_parameters(reference["tfidf"], max_features)
    with mon.stage("read_field"):
        texts, (pos_train,) = load_field(field_column, [train], mon)
    docs, weights, n_docs = weighted_documents(train, texts, pos_train)
    vectorizer, stats = exact_fit(args.field, parameters, docs, weights, n_docs, mon, CACHE / "tmp_counts")
    exact_record = vocabulary_record(vectorizer, field_column, max_features)
    del docs, weights, vectorizer
    gc.collect()
    with mon.stage("sklearn_fit"):
        direct = FieldFeatures(args.field, reference["tfidf"])
        direct.fit(text_frame(train, texts, pos_train, field_column))
    direct_record = vocabulary_record(direct.vectorizer, field_column, max_features)
    mon.extra.update({"rows": len(train), "fraction": args.frac, "exact_fit": stats})
    mon.check(f"{args.field} {args.frac:.1%} full-train prefix ({len(train):,} rows): exact fit equals scikit-learn",
              all(direct_record[k] == exact_record[k] for k in ("vocabulary_sha256", "idf_sha256")))
    if STAGE10:
        sample = train.iloc[:32]
        ids = sample["example_id"].to_numpy()
        sample_blocks = {}
        with tempfile.TemporaryDirectory(dir=CACHE) as path:
            directory = Path(path)
            for name, (column, _) in FIELDS.items():
                sample_texts, (positions,) = load_field(column, [sample], mon)
                builder = FieldFeatures(name, reference["tfidf"])
                builder.fit(text_frame(sample, sample_texts, positions, column))
                write_block(directory / name, builder, sample, sample_texts, positions, mon, chunk=7)
                sample_blocks[name] = DiskCSR(directory / name)
            for name, fields in STAGE10_CONDITIONS.items():
                selected = [sample_blocks[field] for field in fields]
                expected = sparse.hstack([block.rows(0, len(ids)) for block in selected], format="csr")
                matrix = assemble_from_disk(selected, ids, chunk=7, backing=directory)
                mon.check(f"{name}: sample IDs, width and feature values match selected blocks",
                          matrix.shape == expected.shape and csr_digest(matrix) == csr_digest(expected))
                del matrix
    mon.save()


def cmd_blocks(args):
    name = args.field
    mon = Monitor(f"blocks_{name}")
    reference = reference_config()
    field_column, max_features = FIELDS[name]
    parameters = tfidf_parameters(reference["tfidf"], max_features)
    with mon.stage("read_rows"):
        train, validation = load_rows(mon, reference)
    with mon.stage("read_field"):
        texts, (pos_train, pos_val) = load_field(field_column, [train, validation], mon)
    mon.extra["products_read"] = len(texts)
    with mon.stage("weighted_documents"):
        docs, weights, n_docs = weighted_documents(train, texts, pos_train)
    vectorizer, stats = exact_fit(name, parameters, docs, weights, n_docs, mon, CACHE / "tmp_counts",
                                  chunk=5_000 if STAGE10 else 20_000)
    del docs, weights
    gc.collect()
    record = vocabulary_record(vectorizer, field_column, max_features)
    mon.extra["exact_fit"] = stats
    mon.extra["vocabulary"] = {k: v for k, v in record.items() if k not in ("vocabulary", "idf")}
    if name == "title" and not STAGE10:
        mon.record("title: full-train vocabulary equals notebook 06 (sha256)", record["vocabulary_sha256"] == NB06_VOCAB_SHA,
                   f"new={record['vocabulary_sha256']} nb06={NB06_VOCAB_SHA}")
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"vocabulary_{name}.json").open("w", encoding="utf-8") as stream:
        json.dump(record, stream, default=int, ensure_ascii=False)
    builder = FieldFeatures(name, reference["tfidf"])
    builder.vectorizer = vectorizer
    for split, rows, pos in (("train", train, pos_train), ("validation", validation, pos_val)):
        with mon.stage(f"transform_{split}"):
            meta = write_block(block_dir("full", name, split), builder, rows, texts, pos, mon,
                               chunk=8_192 if STAGE10 else 50_000)
        mon.matrix(name, split, meta=meta)
        mon.extra[f"{split}_block"] = meta
        mon.extra[f"{split}_missing_rows"] = int(np.load(block_dir("full", name, split) / "missing.npy").sum())
    mon.check(f"{name}: transform kept vocabulary and IDF",
              vocabulary_record(vectorizer, field_column, max_features)["idf_sha256"] == record["idf_sha256"])
    np.save(CACHE / "full" / "train_labels.npy", train["esci_label"].to_numpy(dtype="U1"))
    np.save(CACHE / "full" / "validation_labels.npy", validation["esci_label"].to_numpy(dtype="U1"))
    np.save(CACHE / "full" / "validation_groups.npy", validation["query_group"].to_numpy(dtype=object), allow_pickle=True)
    mon.save()


def cmd_reference(_):
    """Verify the archived FULL-EXP1 metrics and the equivalence of the new title block with notebook 06."""
    mon = Monitor("reference")
    reference = reference_config()
    full = json.loads((ROOT / "reports/full_config.json").read_text(encoding="utf-8"))
    saved = pd.read_csv(TABLES / "full_validation_tahminleri.csv")
    from run_feature_pilot import evaluate
    metrics, _, _, _ = evaluate(saved["gercek_etiket"].to_numpy(), saved["tahmin_tam_veri"].to_numpy())
    expected = {"accuracy": 0.6552, "macro_f1": 0.3978, "c_f1": 0.2204, "c_recall": 0.3209, "c_to_e": 0.5281,
                "e_to_c": 0.0335}
    for key, value in expected.items():
        mon.check(f"FULL-EXP1 {key} recomputed from saved predictions = {value}", round(metrics[key], 4) == value,
                  metrics[key])
    for key, archived_key in (("accuracy", "accuracy"), ("macro_f1", "macro_f1"), ("c_f1", "complement_f1")):
        mon.check(f"FULL-EXP1 {key} equals full_config.json to 1e-12",
                  abs(metrics[key] - full["metrics_full"][archived_key]) < 1e-12)
    title_log = json.loads((LOGS / "blocks_title.json").read_text(encoding="utf-8"))
    validation_block = DiskCSR(block_dir("full", "title", "validation"))
    train_block = DiskCSR(block_dir("full", "title", "train"))
    new_vocab = title_log["extra"]["vocabulary"]["vocabulary_sha256"]
    mon.check("notebook 06 config vocabulary hash is the archived constant", full["vocabulary_sha256"] == NB06_VOCAB_SHA)
    mon.record("Title vocabulary (full train, new flow) equals notebook 06", new_vocab == NB06_VOCAB_SHA,
               f"new={new_vocab}")
    mon.check("Validation row order equals notebook 06 saved predictions",
              np.array_equal(validation_block.example_ids, saved["example_id"].to_numpy()))
    mon.check("Title block width = 200,000 ([Q, T, Q*T, |Q-T|])", train_block.shape[1] == 200_000)
    mon.check("Train rows = 1,253,047 in parquet order (no re-sorting; same filter as notebook 06)",
              train_block.shape[0] == 1_253_047)
    nb06 = SGDClassifier(**NB06_SGD).get_params()
    mon.check("Notebook 06 SGD parameters equal archived Balanced parameters", nb06 == reference["models"]["balanced"])
    labels = np.load(CACHE / "full" / "train_labels.npy")
    weights = compute_class_weight("balanced", classes=np.array(LABELS), y=labels)
    mon.check("Full-train balanced weights equal notebook 06",
              np.allclose(weights, [full["class_weights"][label] for label in LABELS], rtol=0, atol=1e-12))
    mon.record("Title train CSR nnz equals notebook 06 (61,294,276)", train_block.meta["nnz"] == 61_294_276,
               f"new={train_block.meta['nnz']}")
    mon.extra.update({"nb06_metrics_recomputed": metrics, "new_title_vocab_sha256": new_vocab,
                      "nb06_title_vocab_sha256": NB06_VOCAB_SHA, "new_title_train_nnz": train_block.meta["nnz"],
                      "nb06_title_train_nnz": 61_294_276})
    rerun_path = CACHE / "full" / "prediction_FULL-EXP1.npy"
    mon.check("FULL-EXP1 was re-produced with the new flow", rerun_path.exists())
    rerun = np.load(rerun_path)
    nb06_pred = saved["tahmin_tam_veri"].to_numpy()
    rerun_metrics, _, _, _ = evaluate(saved["gercek_etiket"].to_numpy(), rerun)
    differences = int((rerun != nb06_pred).sum())
    mon.record(f"FULL-EXP1 re-run predictions equal notebook 06 ({differences:,} differences)", differences == 0)
    mon.extra.update({"rerun_metrics": rerun_metrics, "rerun_vs_nb06_prediction_differences": differences,
                      "rerun_minus_nb06": {k: rerun_metrics[k] - metrics[k] for k in metrics}})
    mon.save()


def cmd_condition(args):
    name = args.name
    fields = (STAGE10_CONDITIONS if STAGE10 else CONDITIONS)[name]
    mon = Monitor(f"condition_{name}")
    if STAGE10 and os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        trim = ctypes.WinDLL("psapi").EmptyWorkingSet
        trim.argtypes = (wintypes.HANDLE,)
        trim.restype = wintypes.BOOL
        process = kernel.GetCurrentProcess()
        mon.trim_working_set = lambda: trim(process)
    reference = reference_config()
    verified = None
    if STAGE10:
        verified = json.loads((OUT / "verified_blocks.json").read_text(encoding="utf-8"))
    train_blocks = [DiskCSR(block_dir("full", f, "train")) for f in fields]
    if STAGE10:
        mon.check("Train CSR metadata matches verified blocks",
                  all(block.meta == verified["blocks"][field]["train_block"]
                      for field, block in zip(fields, train_blocks)))
        mon.extra["verified_blocks_sha256"] = file_sha(OUT / "verified_blocks.json")
    matrix_bytes = sum(b.meta["nnz"] for b in train_blocks) * 8
    need = 0.5 if STAGE10 else OVERHEAD_GIB + matrix_bytes / GIB
    available = psutil.virtual_memory().available / GIB
    mon.extra.update({"preflight_need_gib": need, "preflight_available_gib": available})
    if STAGE10:
        disk_free = shutil.disk_usage(CACHE).free
        mon.extra.update({"train_data_indices_bytes": matrix_bytes, "disk_free_bytes": disk_free})
        mon.check("Free disk for assembled training CSR", disk_free >= matrix_bytes + GIB)
    mon.check(f"Pre-flight memory: need {need:.2f} GiB + floor {FLOOR_GIB} GiB <= available {available:.2f} GiB",
              need + FLOOR_GIB <= available)
    labels = np.load(CACHE / "full" / "train_labels.npy")
    ids = train_blocks[0].example_ids
    if STAGE10:
        mon.check("Train ID and label order remain verified",
                  array_digest(ids) == verified["row_order_sha256"]["train"]
                  and array_digest(labels.astype(object)) == verified["label_order_sha256"]["train"])
    model = SGDClassifier(**reference["models"]["balanced"])
    mon.check("Archived Balanced SGD parameters", model.get_params() == reference["models"]["balanced"])
    caught = []
    with threadpool_limits(limits=reference["numeric_thread_limit"]):
        with tempfile.TemporaryDirectory(dir=CACHE) if STAGE10 else nullcontext() as backing:
            with mon.stage("assemble_train"):
                matrix = assemble_from_disk(train_blocks, ids, chunk=8_192 if STAGE10 else 50_000,
                                            backing=Path(backing) if backing else None)
            mon.matrix(name, "train", matrix)
            try:
                with mon.stage("sgd_fit"):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        model.fit(matrix, labels)
            finally:
                del matrix
                gc.collect()
        validation_blocks = [DiskCSR(block_dir("full", f, "validation")) for f in fields]
        if STAGE10:
            validation_ids = validation_blocks[0].example_ids
            mon.check("Validation CSR metadata and IDs match verified blocks",
                      all(block.meta == verified["blocks"][field]["validation_block"]
                          and np.array_equal(block.example_ids, validation_ids)
                          for field, block in zip(fields, validation_blocks)))
            nnz = sum(block.meta["nnz"] for block in validation_blocks)
            rows = len(validation_ids)
            mon.matrix(name, "validation", meta={"shape": [rows, model.n_features_in_], "nnz": nnz,
                                                "csr_bytes": 8 * nnz + 4 * (rows + 1)})
            with mon.stage("predict"):
                prediction = np.concatenate([
                    model.predict(sparse.hstack([block.rows(start, min(start + 8192, rows))
                                                 for block in validation_blocks], format="csr"))
                    for start in range(0, rows, 8192)
                ])
        else:
            with mon.stage("assemble_validation"):
                matrix = assemble_from_disk(validation_blocks, validation_blocks[0].example_ids)
            mon.matrix(name, "validation", matrix)
            with mon.stage("predict"):
                prediction = model.predict(matrix)
            del matrix
    MODELS.mkdir(parents=True, exist_ok=True)
    np.savez(MODELS / f"{name}.npz", coef=model.coef_, intercept=model.intercept_, classes=model.classes_,
             n_iter=np.array(model.n_iter_), t=np.array(model.t_))
    (MODELS / f"{name}_params.json").write_text(json.dumps({
        "condition": name, "fields": fields, "sgd": model.get_params(), "n_iter": int(model.n_iter_),
        "class_weights": dict(zip(LABELS, compute_class_weight("balanced", classes=np.array(LABELS), y=labels))),
        "warnings": [str(w.message) for w in caught]}, indent=2, default=_jsonable), encoding="utf-8")
    np.save(CACHE / "full" / f"prediction_{name}.npy", prediction.astype("U1"))
    mon.extra.update({"n_iter": int(model.n_iter_), "warnings": len(caught),
                      "model_sha256": file_sha(MODELS / f"{name}.npz")})
    mon.check(f"{name}: prediction count", len(prediction) == len(validation_blocks[0].example_ids))
    if STAGE10:
        saved = pd.read_csv(ROOT / "reports/09_full/validation_predictions.csv",
                            usecols=["example_id", "query_group", "gercek_etiket"])
        mon.check("Validation IDs and labels equal stage 09 in order",
                  np.array_equal(saved["example_id"], validation_blocks[0].example_ids)
                  and np.array_equal(saved["gercek_etiket"], np.load(CACHE / "full/validation_labels.npy")))
        saved[name] = prediction
        saved.to_csv(OUT / f"validation_predictions_{name}.csv", index=False)
        from run_feature_pilot import evaluate
        metrics, _, _, _ = evaluate(saved["gercek_etiket"], prediction)
        mon.extra["validation_metrics"] = metrics
        mon.extra["predictions_sha256"] = file_sha(OUT / f"validation_predictions_{name}.csv")
    mon.save()


def metrics_from_confusion(conf):
    """conf: (..., 4, 4) counts -> macro_f1, c_f1, c_to_e, e_to_c."""
    diag = np.diagonal(conf, axis1=-2, axis2=-1)
    support, predicted = conf.sum(axis=-1), conf.sum(axis=-2)
    denom = support + predicted
    f1 = np.divide(2 * diag, denom, out=np.zeros(diag.shape), where=denom != 0)
    return {"macro_f1": f1.mean(axis=-1), "c_f1": f1[..., 2],
            "c_to_e": conf[..., 2, 0] / np.maximum(support[..., 2], 1),
            "e_to_c": conf[..., 0, 2] / np.maximum(support[..., 0], 1)}


def bootstrap(frame, truth, models, comparisons, scale, resamples=2000, seed=42):
    groups, group_index = np.unique(frame["query_group"].to_numpy(), return_inverse=True)
    codes = {label: i for i, label in enumerate(LABELS)}
    actual = frame[truth].map(codes).to_numpy()
    per_group = {}
    for model in models:
        predicted = frame[model].map(codes).to_numpy()
        table = np.zeros((len(groups), 16), dtype=np.int64)
        np.add.at(table, (group_index, actual * 4 + predicted), 1)
        per_group[model] = table
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(groups), size=(resamples, len(groups)))
    counts = np.zeros((resamples, len(groups)), dtype=np.int32)
    for row in range(resamples):
        counts[row] = np.bincount(draws[row], minlength=len(groups))
    boot = {m: metrics_from_confusion((counts @ t).reshape(resamples, 4, 4)) for m, t in per_group.items()}
    point = {m: metrics_from_confusion(t.sum(axis=0).reshape(4, 4)) for m, t in per_group.items()}
    rows = []
    for a, b in comparisons:
        for metric in ("macro_f1", "c_f1", "c_to_e", "e_to_c"):
            diff = boot[a][metric] - boot[b][metric]
            low, high = np.percentile(diff, [2.5, 97.5])
            rows.append({"scale": scale, "comparison": f"{a} - {b}", "metric": metric,
                         "difference": point[a][metric] - point[b][metric], "ci95_low": low, "ci95_high": high,
                         "excludes_zero": bool(low > 0 or high < 0), "resamples": resamples,
                         "groups": len(groups), "seed": seed})
    return pd.DataFrame(rows)


def cmd_evaluate(_):
    mon = Monitor("evaluate")
    from run_feature_pilot import evaluate
    saved = pd.read_csv(TABLES / "full_validation_tahminleri.csv")
    groups = np.load(CACHE / "full" / "validation_groups.npy", allow_pickle=True)
    truth = np.load(CACHE / "full" / "validation_labels.npy")
    ids = DiskCSR(block_dir("full", "title", "validation")).example_ids
    mon.check("Validation identity equals notebook 06 predictions", np.array_equal(ids, saved["example_id"].to_numpy())
              and np.array_equal(truth, saved["gercek_etiket"].to_numpy())
              and np.array_equal(groups, saved["query_group"].to_numpy()))
    mon.check("FULL-EXP1 re-run (new flow) exists", (CACHE / "full" / "prediction_FULL-EXP1.npy").exists())
    predictions = pd.DataFrame({"example_id": ids, "query_group": groups, "gercek_etiket": truth,
                                "FULL-EXP1-NB06": saved["tahmin_tam_veri"].to_numpy()})
    done = [c for c in ("FULL-EXP2", "FULL-EXP5") if (CACHE / "full" / f"prediction_{c}.npy").exists()]
    for condition in ["FULL-EXP1", *done]:
        predictions[condition] = np.load(CACHE / "full" / f"prediction_{condition}.npy")
    conditions = ["FULL-EXP1-NB06", "FULL-EXP1", *done]
    fields_of = dict(CONDITIONS, **{"FULL-EXP1-NB06": ("title",)})
    scores, classes, confusions = [], [], []
    for condition in conditions:
        result, per_class, raw, normalized = evaluate(truth, predictions[condition].to_numpy())
        scores.append({"condition": condition, "fields": "+".join(fields_of[condition]), **result})
        classes.append(per_class.assign(condition=condition))
        for (r, c), count in np.ndenumerate(raw):
            confusions.append({"condition": condition, "actual": LABELS[r], "predicted": LABELS[c],
                               "count": int(count), "row_rate": normalized[r, c]})
    scores = pd.DataFrame(scores)
    base = scores.set_index("condition").loc["FULL-EXP1"]
    for key in [k for k in scores if k not in ("condition", "fields")]:
        scores[f"delta_{key}"] = scores[key] - base[key]
    OUT.mkdir(parents=True, exist_ok=True)
    scores.to_csv(OUT / "metrics.csv", index=False, encoding="utf-8-sig")
    pd.concat(classes, ignore_index=True).to_csv(OUT / "class_metrics.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(confusions).to_csv(OUT / "confusion.csv", index=False, encoding="utf-8-sig")
    predictions.to_csv(OUT / "validation_predictions.csv", index=False, encoding="utf-8-sig")
    roundtrip = pd.read_csv(OUT / "validation_predictions.csv")
    mon.check("Saved predictions round-trip", list(roundtrip.columns) == list(predictions.columns) and all(
        np.array_equal(roundtrip[c].astype(str).to_numpy(), predictions[c].astype(str).to_numpy())
        for c in predictions.columns))

    # pilot vs full field contributions
    pilot = pd.read_csv(ROOT / "reports/08_pilot/metrics.csv").set_index("condition")
    contrib = []
    for condition in done:
        for metric in ("accuracy", "macro_f1", "weighted_f1", "c_f1", "c_recall", "c_precision", "c_to_e", "e_to_c", "e_recall"):
            full_delta = scores.set_index("condition").loc[condition, metric] - base[metric]
            pilot_delta = pilot.loc[PILOT_NAME[condition], metric] - pilot.loc["PILOT-EXP1", metric]
            contrib.append({"field": CONDITIONS[condition][1], "metric": metric, "pilot_delta": pilot_delta,
                            "full_delta": full_delta, "same_direction": bool(np.sign(pilot_delta) == np.sign(full_delta))})
    pd.DataFrame(contrib).to_csv(OUT / "field_contributions.csv", index=False, encoding="utf-8-sig")

    # error transitions relative to FULL-EXP1
    transitions = []
    reference_pred = predictions["FULL-EXP1"].to_numpy()
    for condition in done:
        pred = predictions[condition].to_numpy()
        masks = {
            "reference_C_to_E_now_correct_C": (truth == "C") & (reference_pred == "E") & (pred == "C"),
            "reference_C_to_E_now_S_or_I": (truth == "C") & (reference_pred == "E") & np.isin(pred, ["S", "I"]),
            "new_C_to_E": (truth == "C") & (reference_pred != "E") & (pred == "E"),
            "reference_E_to_C_now_correct_E": (truth == "E") & (reference_pred == "C") & (pred == "E"),
            "new_E_to_C": (truth == "E") & (reference_pred != "C") & (pred == "C"),
            "wrong_to_correct": (reference_pred != truth) & (pred == truth),
            "correct_to_wrong": (reference_pred == truth) & (pred != truth),
        }
        transitions += [{"condition": condition, "transition": k, "count": int(v.sum())} for k, v in masks.items()]
    pd.DataFrame(transitions).to_csv(OUT / "error_transitions.csv", index=False, encoding="utf-8-sig")

    # availability slices
    slices = []
    for field in ("brand", "bullet"):
        path = block_dir("full", field, "validation") / "missing.npy"
        if not path.exists():
            continue
        missing = np.load(path)
        for status, mask in (("missing", missing), ("present", ~missing)):
            for condition in conditions:
                result, _, _, _ = evaluate(truth[mask], predictions[condition].to_numpy()[mask])
                slices.append({"field": field, "status": status, "rows": int(mask.sum()),
                               "true_C": int((truth[mask] == "C").sum()), "condition": condition, **result})
    pd.DataFrame(slices).to_csv(OUT / "availability_metrics.csv", index=False, encoding="utf-8-sig")

    # paired query-group bootstrap (full and pilot)
    with mon.stage("bootstrap"):
        comparisons = [(c, "FULL-EXP1") for c in done]
        if len(done) == 2:
            comparisons.append(("FULL-EXP5", "FULL-EXP2"))
        frames = [bootstrap(predictions, "gercek_etiket", conditions,
                            comparisons + [("FULL-EXP1", "FULL-EXP1-NB06")], "full")]
        archived = pd.read_csv(ROOT / "reports/08_pilot/validation_predictions.csv")
        pilot_models = ["PILOT-EXP1"] + [PILOT_NAME[c] for c in done]
        pilot_comparisons = [(PILOT_NAME[a], PILOT_NAME[b]) for a, b in comparisons]
        frames.append(bootstrap(archived, "gercek_etiket", pilot_models, pilot_comparisons, "pilot"))
        pd.concat(frames, ignore_index=True).to_csv(OUT / "bootstrap_ci.csv", index=False, encoding="utf-8-sig")

    # aggregate logs
    logs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(LOGS.glob("*.json"))]
    pd.DataFrame([c for log in logs for c in log["checks"]]).to_csv(OUT / "checks.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([t for log in logs for t in log["timings"]]).to_csv(OUT / "timings.csv", index=False)
    pd.DataFrame([m for log in logs for m in log["matrices"]]).to_csv(OUT / "matrices.csv", index=False)
    pd.DataFrame([{k: v for k, v in log["extra"].items() if not isinstance(v, (dict, list))} for log in logs]).to_csv(
        OUT / "process_memory.csv", index=False)

    # figures
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    scores.set_index("condition")[["macro_f1", "c_f1"]].plot.bar(ax=axes[0], rot=0, width=0.7)
    axes[0].set(title="Macro-F1 ve Complement F1 (tam veri)", ylabel="Değer", xlabel="")
    scores.set_index("condition")[["c_to_e", "e_to_c"]].plot.bar(ax=axes[1], rot=0, width=0.7)
    axes[1].set(title="C→E ve E→C oranı (tam veri)", ylabel="Oran", xlabel="")
    for ax in axes:
        ax.grid(axis="y", alpha=0.25)
    fig.savefig(OUT / "full_karsilastirma.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, len(conditions), figsize=(5 * len(conditions), 4.2), layout="constrained")
    axes = np.atleast_1d(axes)
    conf = pd.DataFrame(confusions)
    for ax, condition in zip(axes, conditions):
        matrix = conf[conf["condition"] == condition].pivot(index="actual", columns="predicted",
                                                             values="row_rate").loc[LABELS, LABELS].to_numpy()
        image = ax.imshow(matrix, vmin=0, vmax=1, cmap="Blues")
        for (r, c), value in np.ndenumerate(matrix):
            ax.text(c, r, f"{value:.1%}", ha="center", va="center", fontsize=8,
                    color="white" if value > 0.55 else "black")
        ax.set(title=condition, xlabel="Tahmin", xticks=range(4), xticklabels=LABELS, yticks=range(4),
               yticklabels=LABELS)
    axes[0].set_ylabel("Gerçek")
    fig.colorbar(image, ax=list(axes), label="Gerçek sınıf içindeki oran")
    fig.savefig(OUT / "full_karisiklik.png", dpi=150)
    plt.close(fig)

    # protected inputs and config
    with mon.stage("protected_hashes"):
        before = json.loads((OUT / "protected_before.json").read_text(encoding="utf-8"))
        after = {name: file_sha(ROOT / name) for name in before}
    changed = [name for name in before if before[name] != after[name]]
    pd.DataFrame([{"path": n, "before_sha256": before[n], "after_sha256": after[n]} for n in before]).to_csv(
        OUT / "protected_sha256.csv", index=False)
    mon.check(f"All {len(before)} protected files unchanged", not changed, changed)
    reference = reference_config()
    config = {
        "stage": "09 full-train field experiments", "conditions": {c: fields_of[c] for c in conditions},
        "reference_condition": ("FULL-EXP1 re-produced with the new flow (notebook 06 equivalence could not be "
                                "proven: title vocabulary differs); FULL-EXP1-NB06 = archived notebook 06 predictions"),
        "train_rows": 1_253_047, "validation_rows": 140_016, "fit_split": "train",
        "tfidf_base": reference["tfidf"], "max_features": {k: v[1] for k, v in FIELDS.items()},
        "sgd": reference["models"]["balanced"], "numeric_thread_limit": reference["numeric_thread_limit"],
        "extra_blocks": ["field", "query_times_field", "abs_masked_query_minus_field", "available"],
        "memory_safety_floor_available_gib": FLOOR_GIB, "bootstrap": {"resamples": 2000, "unit": "query_group", "seed": 42},
        "official_test_evaluated": False,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                     "scipy": scipy.__version__, "scikit-learn": sklearn.__version__},
    }
    (OUT / "config.json").write_text(json.dumps(config, indent=2, default=_jsonable), encoding="utf-8")
    mon.save()
    checks = pd.read_csv(OUT / "checks.csv")
    print(f"checks passed {int(checks['passed'].sum())}/{len(checks)}")


def main():
    global STAGE10, OUT, LOGS, MODELS, CACHE, FLOOR_GIB
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=("09", "10"), default="09")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init").set_defaults(func=cmd_init)
    sub.add_parser("regress").set_defaults(func=cmd_regress)
    s = sub.add_parser("subset-check")
    s.add_argument("--field", default="bullet", choices=FIELDS)
    s.add_argument("--frac", type=float, default=0.2)
    s.set_defaults(func=cmd_subset_check)
    b = sub.add_parser("blocks")
    b.add_argument("--field", required=True, choices=FIELDS)
    b.set_defaults(func=cmd_blocks)
    sub.add_parser("reference").set_defaults(func=cmd_reference)
    c = sub.add_parser("condition")
    c.add_argument("--name", required=True, choices=STAGE10_CONDITIONS)
    c.set_defaults(func=cmd_condition)
    sub.add_parser("evaluate").set_defaults(func=cmd_evaluate)
    args = parser.parse_args()
    if args.stage == "10":
        STAGE10 = True
        OUT = ROOT / "reports/10_full"
        LOGS, MODELS = OUT / "logs", OUT / "models"
        CACHE = ROOT / "data/cache_10"
        # Stage 10 maps the largest arrays onto disk and uses smaller Arrow/CSR chunks.
        FLOOR_GIB = 0.25
        if args.command not in ("init", "subset-check", "blocks", "condition"):
            parser.error("Stage 10 uses its own verification and evaluation workflow")
    elif getattr(args, "field", None) == "description" or getattr(args, "name", None) in STAGE10_NEW:
        parser.error("This field or condition requires --stage 10")
    args.func(args)


if __name__ == "__main__":
    main()
