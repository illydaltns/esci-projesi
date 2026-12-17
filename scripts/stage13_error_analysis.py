"""Stage 13: detailed validation error analysis of the selected model (FULL-EXP6).

Reads only archived validation predictions (reports/09_full, reports/10_full) and
raw product columns from data/processed. Writes reports/13_errors/. Does not train
models and never reads official test labels.

Text columns used for slices are raw (product_title, product_brand) or raw
availability flags, which are identical across Python versions; cleaned text
columns are not used.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_recall_fscore_support

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
PRED = ROOT / "reports/10_full/validation_predictions.csv"
OUT = ROOT / "reports/13_errors"
LABELS = ["E", "S", "C", "I"]
CONDITIONS = [f"FULL-EXP{i}" for i in range(1, 9)]
FIELDS = {  # brand, description, bullet
    "FULL-EXP1": (0, 0, 0), "FULL-EXP2": (1, 0, 0), "FULL-EXP3": (0, 1, 0), "FULL-EXP4": (1, 1, 0),
    "FULL-EXP5": (0, 0, 1), "FULL-EXP6": (1, 0, 1), "FULL-EXP7": (0, 1, 1), "FULL-EXP8": (1, 1, 1),
}
SELECTED, BASE = "FULL-EXP6", "FULL-EXP1"
TOKEN = re.compile(r"(?u)\b\w\w+\b")
# Cues that a title describes an add-on for another product (complement-like wording).
CUE = re.compile(r"\b(?:for|compatible|fits|replacement|refill|accessor(?:y|ies)|case|cover|charger|"
                 r"adapter|holder|mount|stand|strap|band|cable|filter|parts?)\b", re.I)
B, SEED = 2000, 42


def tokens(text):
    return set(TOKEN.findall(str(text).lower())) if isinstance(text, str) else set()


def load():
    pred = pd.read_csv(PRED)
    matches = pd.read_parquet(DATA / "us_matches_split.parquet",
                              columns=["example_id", "query", "product_id", "esci_label", "small_version",
                                       "analysis_split", "query_group"])
    train_products = set(matches.loc[matches["analysis_split"] == "train", "product_id"])
    val = matches[matches["analysis_split"] == "validation"]
    products = pd.read_parquet(DATA / "us_products_prepared.parquet",
                               columns=["product_id", "product_title", "product_brand",
                                        "product_brand_available", "product_description_available",
                                        "product_bullet_point_available"])
    val = val.merge(products, on="product_id", how="left", validate="many_to_one")
    df = pred.merge(val, on="example_id", how="left", validate="one_to_one", suffixes=("", "_m"))
    assert len(df) == len(pred) == 140_016, len(df)
    assert (df["gercek_etiket"] == df["esci_label"]).all(), "label mismatch"
    assert (df["query_group"] == df["query_group_m"]).all(), "group mismatch"
    df["seen_product"] = df["product_id"].isin(train_products)
    q = df["query"].map(tokens)
    t = df["product_title"].map(tokens)
    df["query_len"] = q.map(len)
    df["overlap"] = [len(a & b) / len(a) if a else 0.0 for a, b in zip(q, t)]
    df["title_cue"] = df["product_title"].fillna("").str.contains(CUE)
    return df


def rates(y, p):
    out = {"n": len(y), "accuracy": float((y == p).mean()) if len(y) else np.nan,
           "macro_f1": float(f1_score(y, p, labels=LABELS, average="macro", zero_division=0)) if len(y) else np.nan}
    for a, b in (("C", "E"), ("E", "C"), ("S", "E"), ("I", "E")):
        m = y == a
        out[f"{a.lower()}_to_{b.lower()}"] = float((p[m] == b).mean()) if m.any() else np.nan
        out[f"n_true_{a.lower()}"] = int(m.sum())
    m = y == "C"
    out["c_recall"] = float((p[m] == "C").mean()) if m.any() else np.nan
    return out


def slices(df):
    bins = {
        "query_len": pd.cut(df["query_len"], [-1, 2, 4, 6, 99], labels=["1-2", "3-4", "5-6", "7+"]),
        "overlap": pd.cut(df["overlap"], [-0.01, 0.0, 0.5, 0.999, 1.0], labels=["0", "(0,0.5]", "(0.5,1)", "1"]),
        "brand_available": df["product_brand_available"],
        "description_available": df["product_description_available"],
        "bullet_available": df["product_bullet_point_available"],
        "seen_product": df["seen_product"],
        "small_version": df["small_version"].astype(bool),
        "title_cue": df["title_cue"],
    }
    rows = []
    y = df["gercek_etiket"].to_numpy()
    for name, key in bins.items():
        for value in pd.Series(key).dropna().unique():
            m = (pd.Series(key) == value).to_numpy()
            for cond in (BASE, SELECTED):
                rows.append({"slice": name, "value": str(value), "condition": cond,
                             **rates(y[m], df[cond].to_numpy()[m])})
    return pd.DataFrame(rows).sort_values(["slice", "value", "condition"])


def confusion(df, cond):
    y, p = df["gercek_etiket"], df[cond]
    c = pd.crosstab(pd.Categorical(y, LABELS), pd.Categorical(p, LABELS), dropna=False)
    c = c.reindex(index=LABELS, columns=LABELS, fill_value=0)
    c.index.name, c.columns.name = "true", "predicted"
    return c


def class_table(df):
    rows = []
    for cond in (BASE, SELECTED):
        p, r, f, s = precision_recall_fscore_support(df["gercek_etiket"], df[cond], labels=LABELS, zero_division=0)
        for i, lab in enumerate(LABELS):
            rows.append({"condition": cond, "class": lab, "precision": p[i], "recall": r[i], "f1": f[i], "support": s[i]})
    return pd.DataFrame(rows)


def transitions(df):
    y, a, b = df["gercek_etiket"], df[BASE], df[SELECTED]
    rows = []
    for lab in LABELS + ["all"]:
        m = (y == lab) if lab != "all" else pd.Series(True, index=y.index)
        rows.append({"true": lab, "n": int(m.sum()),
                     "both_correct": int(((a == y) & (b == y) & m).sum()),
                     "fixed": int(((a != y) & (b == y) & m).sum()),
                     "broken": int(((a == y) & (b != y) & m).sum()),
                     "both_wrong": int(((a != y) & (b != y) & m).sum())})
    return pd.DataFrame(rows)


# ---------- paired query-group bootstrap on per-group confusion counts ----------
def group_counts(df, cond, groups):
    g = groups.to_numpy()
    yi = df["gercek_etiket"].map({l: i for i, l in enumerate(LABELS)}).to_numpy()
    pi = df[cond].map({l: i for i, l in enumerate(LABELS)}).to_numpy()
    counts = np.zeros((g.max() + 1, 16))
    np.add.at(counts, (g, yi * 4 + pi), 1)
    return counts


def metrics_from_counts(cm):  # cm: (..., 16)
    cm = cm.reshape(cm.shape[:-1] + (4, 4))
    tp = np.diagonal(cm, axis1=-2, axis2=-1)
    pred, true = cm.sum(-2), cm.sum(-1)
    f1 = np.where(pred + true > 0, 2 * tp / np.maximum(pred + true, 1e-12), 0.0)
    return {"macro_f1": f1.mean(-1), "c_f1": f1[..., 2],
            "c_to_e": cm[..., 2, 0] / np.maximum(true[..., 2], 1e-12),
            "e_to_c": cm[..., 0, 2] / np.maximum(true[..., 0], 1e-12),
            "accuracy": tp.sum(-1) / cm.sum((-2, -1))}


def bootstrap(df):
    groups, _ = pd.factorize(df["query_group"])
    groups = pd.Series(groups)
    counts = {c: group_counts(df, c, groups) for c in CONDITIONS}
    n_groups = groups.max() + 1
    rng = np.random.default_rng(SEED)
    weights = rng.multinomial(n_groups, np.full(n_groups, 1 / n_groups), size=B).astype(float)  # B x G
    boot = {c: metrics_from_counts(weights @ counts[c]) for c in CONDITIONS}
    point = {c: metrics_from_counts(counts[c].sum(0)) for c in CONDITIONS}
    rows = []

    def add(label, kind, plus, minus):
        for metric in ("macro_f1", "c_f1", "c_to_e", "e_to_c", "accuracy"):
            est = np.mean([point[c][metric] for c in plus]) - np.mean([point[c][metric] for c in minus])
            dist = np.mean([boot[c][metric] for c in plus], 0) - np.mean([boot[c][metric] for c in minus], 0)
            lo, hi = np.percentile(dist, [2.5, 97.5])
            rows.append({"comparison": label, "kind": kind, "metric": metric, "estimate": est,
                         "ci_low": lo, "ci_high": hi, "excludes_zero": bool(lo > 0 or hi < 0)})

    for c in CONDITIONS[1:]:
        add(f"{c} - {BASE}", "pairwise", [c], [BASE])
    for k, name in enumerate(("brand", "description", "bullet")):
        on = [c for c in CONDITIONS if FIELDS[c][k]]
        off = [c for c in CONDITIONS if not FIELDS[c][k]]
        add(f"main effect: {name}", "main_effect", on, off)
    # two-way interactions: (on,on)-(on,off)-(off,on)+(off,off), averaged over the third factor
    for i, j in ((0, 1), (0, 2), (1, 2)):
        names = ("brand", "description", "bullet")
        pp = [c for c in CONDITIONS if FIELDS[c][i] and FIELDS[c][j]]
        nn = [c for c in CONDITIONS if not FIELDS[c][i] and not FIELDS[c][j]]
        pn = [c for c in CONDITIONS if FIELDS[c][i] and not FIELDS[c][j]]
        np_ = [c for c in CONDITIONS if not FIELDS[c][i] and FIELDS[c][j]]
        add(f"interaction: {names[i]} x {names[j]}", "interaction", pp + nn, pn + np_)
    # 2^3 effects follow the usual definition: mean over the "+" cells minus mean over the "-" cells.
    return pd.DataFrame(rows), int(n_groups)


def samples(df):
    rng = np.random.default_rng(SEED)
    cols = ["example_id", "query_group", "query", "product_title", "product_brand", "gercek_etiket",
            BASE, SELECTED, "overlap", "title_cue", "seen_product"]
    out = []
    for true, pred, k in (("C", "E", 40), ("E", "C", 20), ("C", "C", 20)):
        idx = np.flatnonzero((df["gercek_etiket"] == true) & (df[SELECTED] == pred))
        pick = rng.choice(idx, size=min(k, len(idx)), replace=False)
        part = df.iloc[np.sort(pick)][cols].copy()
        part.insert(0, "sample", f"{true}->{pred}")
        out.append(part)
    s = pd.concat(out)
    s["product_title"] = s["product_title"].str.slice(0, 160)
    return s


def figure(sl):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    panels = [("title_cue", ["False", "True"], ["İpucu yok", "İpucu var"], "Başlıkta aksesuar/uyumluluk ipucu"),
              ("overlap", ["0", "(0,0.5]", "(0.5,1)", "1"], ["0", "(0, .5]", "(.5, 1)", "1"],
               "Sorgu sözcüklerinin başlıktaki payı"),
              ("seen_product", ["False", "True"], ["Görülmemiş", "Görülmüş"], "Ürün train'de")]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharey="row")
    colors = {BASE: "#9aa5b1", SELECTED: "#2a6f97"}
    for col, (name, values, ticks, title) in enumerate(panels):
        part = sl[sl["slice"] == name]
        for row, metric, label in ((0, "c_to_e", "C → E oranı"), (1, "c_recall", "C recall")):
            ax = axes[row, col]
            x = np.arange(len(values))
            for k, cond in enumerate((BASE, SELECTED)):
                vals = [part[(part["value"] == v) & (part["condition"] == cond)][metric].iloc[0] for v in values]
                ax.bar(x + (k - 0.5) * 0.38, vals, 0.38, color=colors[cond], label=cond)
            ax.set_xticks(x, ticks)
            ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
            ax.spines[["top", "right"]].set_visible(False)
            if col == 0:
                ax.set_ylabel(label)
            if row == 0:
                ax.set_title(title, fontsize=10)
    axes[0, 0].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "c_hatalari_dilimler.png", dpi=130)
    plt.close(fig)


def run():
    OUT.mkdir(exist_ok=True)
    df = load()
    y = df["gercek_etiket"].to_numpy()
    overall = pd.DataFrame([{"condition": c, **rates(y, df[c].to_numpy())} for c in CONDITIONS])
    overall.to_csv(OUT / "overall.csv", index=False)
    for c in (BASE, SELECTED):
        cm = confusion(df, c)
        cm.to_csv(OUT / f"confusion_{c}.csv")
        cm.div(cm.sum(axis=1), axis=0).to_csv(OUT / f"confusion_{c}_normalized.csv")
    class_table(df).to_csv(OUT / "class_metrics.csv", index=False)
    transitions(df).to_csv(OUT / "transitions.csv", index=False)
    sl = slices(df)
    sl.to_csv(OUT / "slices.csv", index=False)
    ci, n_groups = bootstrap(df)
    ci.to_csv(OUT / "bootstrap_ci.csv", index=False)
    samples(df).to_csv(OUT / "samples.csv", index=False)
    figure(sl)
    # error concentration by query group for the selected model
    df["err"] = df[SELECTED] != df["gercek_etiket"]
    g = df.groupby("query_group").agg(n=("err", "size"), errors=("err", "sum"),
                                      has_c=("gercek_etiket", lambda s: (s == "C").any()))
    g["error_rate"] = g["errors"] / g["n"]
    g = g.sort_values("errors", ascending=False)
    share = g["errors"].cumsum() / g["errors"].sum()
    groups_summary = {
        "groups": int(len(g)), "groups_with_c": int(g["has_c"].sum()),
        "groups_for_50pct_errors": int((share < 0.5).sum() + 1),
        "groups_for_80pct_errors": int((share < 0.8).sum() + 1),
        "groups_all_correct": int((g["errors"] == 0).sum()),
        "groups_all_wrong": int((g["errors"] == g["n"]).sum()),
    }
    config = {"stage": "13 detailed error analysis", "selected": SELECTED, "baseline": BASE,
              "predictions": PRED.relative_to(ROOT).as_posix(), "bootstrap_resamples": B, "seed": SEED,
              "bootstrap_unit": "query_group", "query_groups": n_groups, "cue_regex": CUE.pattern,
              "token_pattern": TOKEN.pattern, "official_test_used": False, "group_errors": groups_summary,
              "rows": int(len(df))}
    (OUT / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(config, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
