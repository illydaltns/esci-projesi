"""Check that the demo pipeline reproduces the archived validation predictions.

Starts from the RAW Amazon files (not data/processed): raw query text and raw product text go through
Predictor.clean + Predictor.predict_rows, i.e. exactly what happens when a user types into the demo.
The predictions are compared with reports/10_full/validation_predictions.csv.
Also writes app/examples.json (a few validation rows offered as one-click examples in the UI).

Usage: python app/verify_demo.py [--data-dir data/processed] [--raw-dir data]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esci_demo import MODELS, ROOT, Predictor  # noqa: E402

CHUNK = 20_000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=ROOT / "data/processed")
    ap.add_argument("--raw-dir", type=Path, default=ROOT / "data")
    args = ap.parse_args()
    t0 = time.perf_counter()

    split = pd.read_parquet(args.data_dir / "us_matches_split.parquet",
                            columns=["example_id", "query", "product_id", "analysis_split"],
                            filters=[("analysis_split", "==", "validation")]).reset_index(drop=True)
    raw_q = pd.read_parquet(args.raw_dir / "shopping_queries_dataset_examples.parquet",
                            columns=["example_id", "query"])
    rows = split.merge(raw_q, on="example_id", how="left", suffixes=("", "_raw"), validate="one_to_one")
    assert (rows["query"] == rows["query_raw"]).all(), "processed query differs from raw query"
    ids = rows["product_id"].unique().tolist()
    products = pd.read_parquet(args.raw_dir / "shopping_queries_dataset_products.parquet",
                               columns=["product_id", "product_locale", "product_title", "product_brand",
                                        "product_bullet_point"],
                               filters=[("product_locale", "==", "us"), ("product_id", "in", ids)])
    rows = rows.merge(products, on="product_id", how="left", validate="many_to_one")

    predictor = Predictor()
    cleaned = pd.DataFrame([Predictor.clean(*r) for r in rows[["query", "product_title", "product_brand",
                                                                "product_bullet_point"]]
                            .itertuples(index=False, name=None)])
    preds = {name: [] for name in MODELS}
    for start in range(0, len(cleaned), CHUNK):
        for name, p in predictor.predict_rows(cleaned.iloc[start:start + CHUNK]).items():
            preds[name].extend(p)

    archive = pd.read_csv(ROOT / "reports/10_full/validation_predictions.csv")
    assert (archive["example_id"].to_numpy() == rows["example_id"].to_numpy()).all(), "row order"
    ok = True
    for name in MODELS:
        diff = int((pd.Series(preds[name]) != archive[name]).sum())
        ok &= diff == 0
        print(f"{'OK  ' if diff == 0 else 'FAIL'} {name}: {diff} / {len(rows)} predictions differ from archive")

    # One-click examples: one validation row per true class where FULL-EXP6 is right, plus one complement
    # row that the model mistakes for exact (the main error type of stage 13). Only readable rows
    # (plain lowercase query, short title, brand and bullet present); fixed seed, so the file is reproducible.
    rows["true"], rows["pred"] = archive["gercek_etiket"].to_numpy(), archive["FULL-EXP6"].to_numpy()
    readable = (rows["query"].str.fullmatch(r"[a-z][a-z0-9 ]{9,40}") & rows["product_title"].str.len().le(140)
                & rows["product_brand"].notna() & rows["product_bullet_point"].notna())
    picks = [rows[readable & (rows["true"] == c) & (rows["pred"] == c)].sample(1, random_state=42).iloc[0]
             for c in "ESCI"]
    picks.append(rows[readable & (rows["true"] == "C") & (rows["pred"] == "E")].sample(1, random_state=42).iloc[0])
    examples = [{"label": r["true"], "note": ("doğru tahmin" if r["true"] == r["pred"] else "tipik hata: C→E"),
                 "query": r["query"], "title": r["product_title"],
                 "brand": r["product_brand"] if pd.notna(r["product_brand"]) else "",
                 "bullet": r["product_bullet_point"] if pd.notna(r["product_bullet_point"]) else ""}
                for r in picks]
    (ROOT / "app/examples.json").write_text(json.dumps(examples, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"examples.json: {len(examples)} examples; {time.perf_counter() - t0:.0f} s")
    if not ok:
        raise SystemExit("demo pipeline does not reproduce the archive")


if __name__ == "__main__":
    main()
