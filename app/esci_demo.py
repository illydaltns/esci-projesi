"""Live prediction core for the ESCI demo.

Nothing is fitted here. The TF-IDF vectorizers and the linear models are rebuilt from the archived
artifacts with the same functions stage 14 used for the official test evaluation, and raw user text
goes through the same cleaning function that produced data/processed (scripts/prepare_data.py).
So a row typed into the demo is processed exactly like a validation/test row.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_data import clean_text  # noqa: E402
from stage14_test_evaluation import MODELS, VOCAB, load_model, rebuild  # noqa: E402

LABEL_NAMES = {"E": "Exact (tam eşleşme)", "S": "Substitute (ikame)",
               "C": "Complement (tamamlayıcı)", "I": "Irrelevant (ilgisiz)"}
# Layout of each field block, in the order FieldFeatures.transform stacks them.
PARTS = {
    "title": ["sorgu", "başlık", "sorgu∩başlık", "|sorgu−başlık|"],
    "other": ["ürün", "sorgu∩ürün", "|sorgu−ürün|", "alan dolu"],
}


class Predictor:
    def __init__(self):
        self.features, self.terms = {}, {}
        for field in VOCAB:
            self.features[field] = rebuild(field)[0]
            vocab = self.features[field].vectorizer.vocabulary_
            names = np.empty(len(vocab), dtype=object)
            for term, index in vocab.items():
                names[index] = term
            self.terms[field] = names
        self.models = {name: load_model(name) for name in MODELS}
        self.names = {name: self._feature_names(MODELS[name]["fields"]) for name in MODELS}

    def _feature_names(self, fields):
        """Human-readable (field, part, term) for every column of a model's design matrix."""
        out = []
        for field in fields:
            terms = self.terms[field]
            if field == "title":
                for part in PARTS["title"]:
                    out += [(field, part, t) for t in terms]
            else:
                for part in PARTS["other"][:3]:
                    out += [(field, part, t) for t in terms]
                out.append((field, PARTS["other"][3], ""))
        return out

    @staticmethod
    def clean(query, title, brand="", bullet=""):
        # Query: raw text, as in us_matches_split.parquet (the vectorizer lowercases it).
        # Product: title/brand plain-text cleaning, bullet with HTML parsing (prepare_data.HTML_FIELDS).
        return {"query": str(query),
                "product_title_clean": clean_text(title or None, False),
                "product_brand_clean": clean_text(brand or None, False),
                "product_bullet_point_clean": clean_text(bullet or None, True)}

    def blocks(self, rows):
        """rows: DataFrame with query + cleaned product columns. Returns {field: csr block}."""
        rows = rows.reset_index(drop=True).copy()
        rows["example_id"] = np.arange(len(rows))
        out = {}
        for field, features in self.features.items():
            frame = pd.DataFrame({"example_id": rows["example_id"], "query": rows["query"],
                                  features.field: rows[features.field]})
            out[field] = features.transform(frame).matrix
        return out

    def scores(self, name, blocks):
        m = sparse.hstack([blocks[f] for f in MODELS[name]["fields"]], format="csr", dtype=np.float32)
        model = self.models[name]
        return m, np.asarray(m @ model["coef"].T.astype(np.float64) + model["intercept"])

    def predict_rows(self, rows):
        """Batch prediction (used by the consistency check)."""
        blocks = self.blocks(rows)
        return {name: self.models[name]["classes"][self.scores(name, blocks)[1].argmax(1)] for name in MODELS}

    def explain(self, query, title, brand="", bullet="", top=8):
        cleaned = self.clean(query, title, brand, bullet)
        if not cleaned["query"].strip() or not cleaned["product_title_clean"]:
            raise ValueError("Sorgu ve ürün başlığı boş olamaz.")
        blocks = self.blocks(pd.DataFrame([cleaned]))
        result = {"cleaned": cleaned, "models": {}}
        for name in MODELS:
            m, s = self.scores(name, blocks)
            model, s = self.models[name], s[0]
            classes = model["classes"]
            # SGDClassifier(loss="log_loss") is one-vs-rest: sklearn's predict_proba applies a sigmoid
            # to each class score and normalises the four values to sum to one.
            p = 1 / (1 + np.exp(-s))
            p = p / p.sum()
            k = int(s.argmax())
            row = m.getrow(0)
            contrib = row.data * model["coef"][k, row.indices]
            order = np.argsort(-np.abs(contrib))[:top]
            names = self.names[name]
            result["models"][name] = {
                "fields": list(MODELS[name]["fields"]),
                "label": str(classes[k]),
                "probabilities": {str(c): float(v) for c, v in zip(classes, p)},
                "scores": {str(c): float(v) for c, v in zip(classes, s)},
                "contributions": [{"field": names[row.indices[i]][0], "part": names[row.indices[i]][1],
                                   "term": names[row.indices[i]][2], "value": float(contrib[i])}
                                  for i in order],
            }
        return result
