"""Stage 14: one-time evaluation of the selected model (FULL-EXP6) and the reference (FULL-EXP1)
on the official ESCI test split.

Nothing is fitted here. TF-IDF vectorizers are rebuilt from the archived train-only vocabularies
and IDF values (reports/10_full/vocabulary_*.json) and models from the archived coefficients
(reports/10_full/models/FULL-EXP6.npz, reports/09_full/models/FULL-EXP1.npz).

Commands
  verify    Rebuild validation feature blocks, compare their SHA-256 with the stage 10 records and
            reproduce the archived validation predictions of both models (must be 0 differences).
  evaluate  Transform the official test split in chunks, predict, and write reports/14_test/.
            Refuses to run unless `verify` passed for the same data directory.
"""
import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score, precision_recall_fscore_support

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from esci_features import FieldFeatures, csr_digest  # noqa: E402

OUT = ROOT / "reports/14_test"
LABELS = ["E", "S", "C", "I"]
MODELS = {
    "FULL-EXP1": {"fields": ("title",), "path": ROOT / "reports/09_full/models/FULL-EXP1.npz"},
    "FULL-EXP6": {"fields": ("title", "brand", "bullet"), "path": ROOT / "reports/10_full/models/FULL-EXP6.npz"},
}
VOCAB = {f: ROOT / f"reports/10_full/vocabulary_{f}.json" for f in ("title", "brand", "bullet")}
VERIFIED = ROOT / "reports/10_full/verified_blocks.json"
VAL_PRED = ROOT / "reports/10_full/validation_predictions.csv"
ACCEPTED_SPLIT_SHA = "3cd36d2c0fa5fb8eb7ffde22160763c423c77de25e428cf07ab0b9b9d537959b"
CHUNK, B, SEED = 50_000, 2000, 42


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def base_parameters():
    return json.loads((ROOT / "reports/weight_config.json").read_text(encoding="utf-8"))["tfidf"]


def rebuild(field):
    record = json.loads(VOCAB[field].read_text(encoding="utf-8"))
    features = FieldFeatures(field, base_parameters())
    params = features.vectorizer.get_params()
    params["vocabulary"] = record["vocabulary"]
    vec = TfidfVectorizer(**params)
    vec.fit(["placeholder"])  # fixed vocabulary: fit only initialises the object, idf_ is replaced below
    vec.idf_ = np.asarray(record["idf"], dtype=params["dtype"])
    vocabulary_sha = hashlib.sha256(json.dumps(vec.vocabulary_, sort_keys=True, default=int).encode()).hexdigest()
    idf_sha = hashlib.sha256(vec.idf_.tobytes()).hexdigest()
    assert vocabulary_sha == record["vocabulary_sha256"] and idf_sha == record["idf_sha256"], field
    features.vectorizer = vec
    return features, {"vocabulary_sha256": vocabulary_sha, "idf_sha256": idf_sha, "size": len(vec.vocabulary_)}


def load_model(name):
    z = np.load(MODELS[name]["path"], allow_pickle=False)
    return {"coef": z["coef"], "intercept": z["intercept"], "classes": z["classes"].astype(str),
            "sha256": sha256_file(MODELS[name]["path"])}


def load_split(data, split):
    rows = pd.read_parquet(data / "us_matches_split.parquet",
                           columns=["example_id", "query", "query_id", "query_group", "product_id",
                                    "product_locale", "esci_label", "analysis_split"],
                           filters=[("analysis_split", "==", split)])
    rows = rows.reset_index(drop=True)
    assert rows["example_id"].is_unique
    ids = rows["product_id"].unique().tolist()
    cols = ["product_id", "product_locale", "product_title_clean", "product_brand_clean", "product_bullet_point_clean"]
    table = pq.read_table(data / "us_products_prepared.parquet", columns=cols,
                          filters=[("product_locale", "==", "us"), ("product_id", "in", ids)])
    products = table.to_pandas()
    assert not products.duplicated(["product_id", "product_locale"]).any()
    merged = rows.merge(products, on=["product_id", "product_locale"], how="left", validate="many_to_one")
    assert len(merged) == len(rows) and (merged["example_id"].to_numpy() == rows["example_id"].to_numpy()).all()
    for c in cols[2:]:
        assert not merged[c].isna().any(), f"missing catalog text {c}"
    return merged


def block(features, rows):
    frame = pd.DataFrame({"example_id": rows["example_id"].to_numpy(), "query": rows["query"].to_numpy(),
                          features.field: rows[features.field].to_numpy(),
                          "analysis_split": rows["analysis_split"].to_numpy()})
    return features.transform(frame).matrix


def predict(model, matrix):
    scores = matrix @ model["coef"].T.astype(np.float64) + model["intercept"]
    return model["classes"][np.asarray(scores).argmax(1)]


def predict_split(rows, features, models, record_blocks=False):
    """Predict in chunks; optionally keep whole blocks (validation only) for digests."""
    out = {name: [] for name in models}
    kept = {f: [] for f in features}
    for start in range(0, len(rows), CHUNK):
        part = rows.iloc[start:start + CHUNK]
        blocks = {f: block(features[f], part) for f in features}
        for name, model in models.items():
            m = sparse.hstack([blocks[f] for f in MODELS[name]["fields"]], format="csr", dtype=np.float32)
            out[name].append(predict(model, m))
        if record_blocks:
            for f in features:
                kept[f].append(blocks[f])
    preds = {name: np.concatenate(v) for name, v in out.items()}
    whole = {f: sparse.vstack(v, format="csr", dtype=np.float32) for f, v in kept.items()} if record_blocks else {}
    return preds, whole


def metrics(y, p):
    out = {"n": int(len(y)), "accuracy": float((y == p).mean()),
           "macro_f1": float(f1_score(y, p, labels=LABELS, average="macro", zero_division=0)),
           "weighted_f1": float(f1_score(y, p, labels=LABELS, average="weighted", zero_division=0))}
    pr, rc, f1, sup = precision_recall_fscore_support(y, p, labels=LABELS, zero_division=0)
    for i, lab in enumerate(LABELS):
        out[f"{lab.lower()}_precision"], out[f"{lab.lower()}_recall"], out[f"{lab.lower()}_f1"] = \
            float(pr[i]), float(rc[i]), float(f1[i])
        out[f"{lab.lower()}_support"] = int(sup[i])
    out["c_to_e"] = float((p[y == "C"] == "E").mean())
    out["e_to_c"] = float((p[y == "E"] == "C").mean())
    out["c_to_e_count"] = int(((y == "C") & (p == "E")).sum())
    out["e_to_c_count"] = int(((y == "E") & (p == "C")).sum())
    return out


def group_bootstrap(y, preds, groups):
    g, _ = pd.factorize(groups)
    lab = {l: i for i, l in enumerate(LABELS)}
    yi = np.vectorize(lab.get)(y)
    counts = {}
    for name, p in preds.items():
        pi = np.vectorize(lab.get)(p)
        c = np.zeros((g.max() + 1, 16))
        np.add.at(c, (g, yi * 4 + pi), 1)
        counts[name] = c
    rng = np.random.default_rng(SEED)
    n = g.max() + 1
    w = rng.multinomial(n, np.full(n, 1 / n), size=B).astype(float)

    def m(cm):
        cm = cm.reshape(cm.shape[:-1] + (4, 4))
        tp = np.diagonal(cm, axis1=-2, axis2=-1)
        pred, true = cm.sum(-2), cm.sum(-1)
        f1 = np.where(pred + true > 0, 2 * tp / np.maximum(pred + true, 1e-12), 0.0)
        return {"macro_f1": f1.mean(-1), "c_f1": f1[..., 2], "accuracy": tp.sum(-1) / cm.sum((-2, -1)),
                "c_to_e": cm[..., 2, 0] / np.maximum(true[..., 2], 1e-12),
                "e_to_c": cm[..., 0, 2] / np.maximum(true[..., 0], 1e-12)}

    a, b = m(w @ counts["FULL-EXP6"]), m(w @ counts["FULL-EXP1"])
    pa, pb = m(counts["FULL-EXP6"].sum(0)), m(counts["FULL-EXP1"].sum(0))
    rows = []
    for k in a:
        lo, hi = np.percentile(a[k] - b[k], [2.5, 97.5])
        rows.append({"comparison": "FULL-EXP6 - FULL-EXP1", "metric": k, "estimate": float(pa[k] - pb[k]),
                     "ci_low": float(lo), "ci_high": float(hi), "excludes_zero": bool(lo > 0 or hi < 0)})
    return pd.DataFrame(rows), int(n)


def environment(data):
    import sklearn, scipy, pyarrow
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "scipy": scipy.__version__, "scikit-learn": sklearn.__version__, "pyarrow": pyarrow.__version__,
            "data_dir": str(data),
            "matches_sha256": sha256_file(data / "us_matches_split.parquet"),
            "products_sha256": sha256_file(data / "us_products_prepared.parquet")}


def cmd_verify(args):
    OUT.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    env = environment(args.data_dir)
    assert env["matches_sha256"] == ACCEPTED_SPLIT_SHA, "split file differs from the accepted archive"
    features, vocab = {}, {}
    for f in VOCAB:
        features[f], vocab[f] = rebuild(f)
    models = {n: load_model(n) for n in MODELS}
    rows = load_split(args.data_dir, "validation")
    preds, whole = predict_split(rows, features, models, record_blocks=True)
    verified = json.loads(VERIFIED.read_text(encoding="utf-8"))["blocks"]
    archived = pd.read_csv(VAL_PRED)
    assert (archived["example_id"].to_numpy() == rows["example_id"].to_numpy()).all(), "validation order"
    checks = []
    for f, m in whole.items():
        ref = verified[f]["validation_block"]
        digest = csr_digest(m)
        checks.append({"check": f"validation {f} block SHA-256 equals stage 10 record",
                       "passed": digest == ref["sha256"] and m.nnz == ref["nnz"], "value": digest})
    for name in MODELS:
        diff = int((preds[name] != archived[name].to_numpy()).sum())
        checks.append({"check": f"{name} validation predictions equal archive (0 differences)",
                       "passed": diff == 0, "value": diff})
    checks.append({"check": "validation labels equal archive",
                   "passed": bool((rows["esci_label"].to_numpy() == archived["gercek_etiket"].to_numpy()).all()),
                   "value": ""})
    ok = all(c["passed"] for c in checks)
    record = {"passed": ok, "environment": env, "vocabularies": vocab,
              "models": {n: {"path": MODELS[n]["path"].relative_to(ROOT).as_posix(), "sha256": models[n]["sha256"],
                             "fields": MODELS[n]["fields"]} for n in MODELS},
              "checks": checks, "seconds": round(time.perf_counter() - t0, 1)}
    (OUT / "verify.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    for c in checks:
        print(("OK  " if c["passed"] else "FAIL"), c["check"], c["value"])
    if not ok:
        raise SystemExit("verification failed; test evaluation must not run")


def cmd_evaluate(args):
    verify = json.loads((OUT / "verify.json").read_text(encoding="utf-8"))
    env = environment(args.data_dir)
    assert verify["passed"] and verify["environment"]["products_sha256"] == env["products_sha256"], \
        "run `verify` successfully with the same data directory first"
    assert not (OUT / "test_predictions.csv").exists(), "test already evaluated; refusing to run again"
    t0 = time.perf_counter()
    features = {f: rebuild(f)[0] for f in VOCAB}
    models = {n: load_model(n) for n in MODELS}
    rows = load_split(args.data_dir, "test")
    assert len(rows) == 425_762
    preds, _ = predict_split(rows, features, models)
    seconds = time.perf_counter() - t0
    y = rows["esci_label"].to_numpy()
    pd.DataFrame({"example_id": rows["example_id"], "query_id": rows["query_id"], "gercek_etiket": y,
                  **{n: preds[n] for n in MODELS}}).to_csv(OUT / "test_predictions.csv", index=False)
    table = pd.DataFrame([{"model": n, "split": "test", **metrics(y, preds[n])} for n in MODELS])
    val = pd.read_csv(VAL_PRED)
    vy = val["gercek_etiket"].to_numpy()
    table = pd.concat([table, pd.DataFrame([{"model": n, "split": "validation", **metrics(vy, val[n].to_numpy())}
                                            for n in MODELS])], ignore_index=True)
    table.to_csv(OUT / "metrics.csv", index=False)
    conf = []
    for n in MODELS:
        c = pd.crosstab(pd.Categorical(y, LABELS), pd.Categorical(preds[n], LABELS), dropna=False)
        for t in LABELS:
            for p in LABELS:
                conf.append({"model": n, "true": t, "predicted": p, "count": int(c.loc[t, p]),
                             "row_share": float(c.loc[t, p] / c.loc[t].sum())})
    pd.DataFrame(conf).to_csv(OUT / "confusion.csv", index=False)
    ci, groups = group_bootstrap(y, preds, rows["query_group"])
    ci.to_csv(OUT / "bootstrap_ci.csv", index=False)
    config = {"stage": "14 official test evaluation", "evaluated_once": True, "models": verify["models"],
              "vocabularies": verify["vocabularies"], "environment": env, "test_rows": int(len(rows)),
              "test_query_groups": groups, "bootstrap": {"resamples": B, "seed": SEED, "unit": "query_group"},
              "transform_predict_seconds": round(seconds, 1),
              "class_distribution": {l: int((y == l).sum()) for l in LABELS}}
    (OUT / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(table[["model", "split", "accuracy", "macro_f1", "c_f1", "c_to_e", "e_to_c"]].to_string(index=False))
    print(ci.to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["verify", "evaluate"])
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data/processed",
                        help="Folder with us_matches_split.parquet and us_products_prepared.parquet")
    args = parser.parse_args()
    args.data_dir = args.data_dir.resolve()
    {"verify": cmd_verify, "evaluate": cmd_evaluate}[args.command](args)


if __name__ == "__main__":
    main()
