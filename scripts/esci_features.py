"""Independent sparse query/product feature blocks for ESCI."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import chain
import json

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer


FIELDS = {
    "title": ("product_title_clean", 50_000),
    "brand": ("product_brand_clean", 10_000),
    "description": ("product_description_clean", 50_000),
    "bullet": ("product_bullet_point_clean", 30_000),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def csr_digest(matrix):
    digest = sha256(str((matrix.shape, str(matrix.dtype))).encode())
    for array in (matrix.data, matrix.indices, matrix.indptr):
        digest.update(memoryview(array))
    return digest.hexdigest()


@dataclass(frozen=True)
class FeatureBlock:
    example_ids: np.ndarray
    matrix: sparse.csr_matrix


def validate_matrix(matrix, row_count):
    require(
        sparse.isspmatrix_csr(matrix) and matrix.dtype == np.float32
        and matrix.shape[0] == row_count and np.isfinite(matrix.data).all(),
        "Expected a finite, aligned CSR float32 matrix",
    )


def assemble(blocks, fields, example_ids):
    require(fields and len(fields) == len(set(fields)), "Select unique feature blocks")
    matrices = []
    for name in fields:
        block = blocks[name]
        require(np.array_equal(block.example_ids, example_ids), f"Misaligned IDs: {name}")
        validate_matrix(block.matrix, len(example_ids))
        matrices.append(block.matrix)
    matrix = matrices[0] if len(matrices) == 1 else sparse.hstack(
        matrices, format="csr", dtype=np.float32
    )
    validate_matrix(matrix, len(example_ids))
    return matrix


class FieldFeatures:
    def __init__(self, name, base_parameters):
        self.name = name
        self.field, self.max_features = FIELDS[name]
        parameters = dict(base_parameters, max_features=self.max_features)
        parameters["dtype"] = np.dtype(parameters["dtype"]).type
        parameters["ngram_range"] = tuple(parameters["ngram_range"])
        self.vectorizer = TfidfVectorizer(**parameters)

    def fit(self, train):
        require(set(train["analysis_split"]) == {"train"}, "Fit requires train only")
        self.vectorizer.fit(chain(train["query"], train[self.field]))

    def transform(self, rows):
        require(rows["example_id"].is_unique, "Feature rows must have unique IDs")
        require(not rows[["query", self.field]].isna().any().any(), "Unexpected null text")
        query = self.vectorizer.transform(rows["query"]).tocsr()
        product = self.vectorizer.transform(rows[self.field]).tocsr()
        overlap = query.multiply(product).tocsr()
        overlap.eliminate_zeros()
        missing = rows[self.field].eq("").to_numpy()

        if self.name == "title":
            require(not missing.any(), "Missing title in reference data")
            difference = (query - product).tocsr()
            parts = [query, product, overlap]
        else:
            present = ~missing
            # Rows with blank product text must contribute no query-only signal.
            masked_query = query.multiply(present[:, None]).tocsr()
            masked_query.eliminate_zeros()
            difference = (masked_query - product).tocsr()
            present_rows = np.flatnonzero(present)
            availability = sparse.csr_matrix(
                (np.ones(len(present_rows), dtype=np.float32),
                 (present_rows, np.zeros(len(present_rows), dtype=np.int32))),
                shape=(len(rows), 1),
            )
            parts = [product, overlap, difference, availability]
        np.abs(difference.data, out=difference.data)
        difference.eliminate_zeros()
        if self.name == "title":
            parts.append(difference)
        matrix = sparse.hstack(parts, format="csr", dtype=np.float32)
        validate_matrix(matrix, len(rows))
        require(not np.diff(matrix.indptr)[missing].any(), f"Nonzero missing rows: {self.field}")
        return FeatureBlock(rows["example_id"].to_numpy(copy=True), matrix)

    def vocabulary_record(self):
        vocabulary = self.vectorizer.vocabulary_
        idf = self.vectorizer.idf_
        encoded = json.dumps(vocabulary, sort_keys=True, default=int).encode()
        return {
            "field": self.field,
            "max_features": self.max_features,
            "size": len(vocabulary),
            "vocabulary_sha256": sha256(encoded).hexdigest(),
            "idf_sha256": sha256(idf.tobytes()).hexdigest(),
            "vocabulary": vocabulary,
            "idf": idf.tolist(),
        }
