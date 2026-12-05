"""Rebuild the US ESCI preparation artifacts in a new output directory."""

import argparse
import hashlib
import html
import json
import math
import platform
import unicodedata
from html.parser import HTMLParser
from itertools import zip_longest
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[1]
KEY = ["product_id", "product_locale"]
FIELDS = ["product_title", "product_brand", "product_description", "product_bullet_point"]
HTML_FIELDS = FIELDS[2:]
MATCH_COLUMNS = [
    "example_id", "query", "query_id", *KEY, "esci_label", "small_version",
    "large_version", "split",
]
MATCH_NAME = "us_matches_split.parquet"
PRODUCT_NAME = "us_products_prepared.parquet"
CONFIG_NAME = "preparation_config.json"
BATCH_SIZE = 8192
SEED = 42
VALIDATION_FRACTION = 0.1
TAGS = set(
    ("a abbr address article aside b bdi bdo blockquote body br button caption center "
     "cite code col colgroup dd del details dfn div dl dt em fieldset figcaption figure "
     "font footer form h1 h2 h3 h4 h5 h6 head header hr html i img input ins kbd label "
     "legend li link main mark meta nav noscript ol optgroup option p param picture pre "
     "q s samp script section select small source span strike strong style sub summary "
     "sup table tbody td textarea tfoot th thead time title tr tt u ul var video wbr").split()
)
SUPPRESSED_TAGS = {"script", "style"}


class ProductTextParser(HTMLParser):
    """Apply the tag and raw-text rules recorded in notebook 02."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts = []
        self.suppressed = None

    def handle_starttag(self, tag, attrs):
        if self.suppressed:
            return
        if tag in SUPPRESSED_TAGS:
            self.suppressed = tag
        self.parts.append(" " if tag in TAGS else self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        if not self.suppressed:
            self.parts.append(" " if tag in TAGS else self.get_starttag_text())

    def handle_endtag(self, tag):
        if self.suppressed:
            if tag == self.suppressed:
                self.suppressed = None
                self.parts.append(" ")
            return
        self.parts.append(" " if tag in TAGS else f"</{tag}>")

    def handle_data(self, data):
        if not self.suppressed:
            self.parts.append(data)

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")

    def handle_comment(self, data):
        self.handle_data(" ")


def clean_text(value, parse_html):
    if pd.isna(value):
        return ""
    text = html.unescape(str(value))
    if parse_html and "<" in text:
        parser = ProductTextParser()
        parser.feed(text)
        parser.close()
        text = "".join(parser.parts)
    return " ".join(html.unescape(text).split())


def normalize_query(query):
    return " ".join(unicodedata.normalize("NFKC", query).casefold().split())


def query_groups(matches):
    # Union query IDs that share a normalized text, including across original splits.
    # Repeated texts for one ID automatically belong to the same component.
    parents = {}
    first_id = {}

    def root(query_id):
        parents.setdefault(query_id, query_id)
        while query_id != parents[query_id]:
            parents[query_id] = parents[parents[query_id]]
            query_id = parents[query_id]
        return query_id

    pairs = matches[["query_id", "query_normalized"]].drop_duplicates()
    for query_id, normalized in pairs.itertuples(index=False, name=None):
        left = root(query_id)
        right = root(first_id.setdefault(normalized, query_id))
        if left != right:
            parents[max(left, right)] = min(left, right)
    return matches["query_id"].map({key: f"qg_{root(key)}" for key in parents})


def prepare_matches(source):
    matches = pd.read_parquet(
        source,
        columns=MATCH_COLUMNS,
        filters=[("product_locale", "==", "us"), ("large_version", "==", 1)],
    ).reset_index(drop=True)
    matches = matches.rename(columns={"split": "original_split"})
    if (
        matches[["example_id", "query", "query_id", *KEY]].isna().any().any()
        or not matches["example_id"].is_unique
        or set(matches["original_split"]) != {"train", "test"}
        or set(matches["esci_label"]) != set("ESCI")
    ):
        raise ValueError("Unexpected match keys, labels or original splits")
    matches["query_normalized"] = matches["query"].map(normalize_query)
    matches["query_group"] = query_groups(matches)
    train = matches["original_split"].eq("train")
    groups = sorted(matches.loc[train, "query_group"].unique())
    count = math.ceil(len(groups) * VALIDATION_FRACTION)
    selection = np.random.RandomState(SEED).permutation(len(groups))[:count]
    validation = {groups[index] for index in selection}
    matches["analysis_split"] = matches["original_split"]
    matches.loc[train & matches["query_group"].isin(validation), "analysis_split"] = "validation"
    for column in ("query_id", "query_normalized", "query_group"):
        by_split = matches.loc[train, [column, "analysis_split"]].drop_duplicates()
        if by_split[column].duplicated().any():
            raise ValueError(f"Train-validation overlap in {column}")
    return matches


def prepare_product_batch(batch):
    products = batch.to_pandas()
    for field in FIELDS:
        raw = products[field]
        products[f"{field}_available"] = raw.notna() & raw.fillna("").str.strip().ne("")
        products[f"{field}_clean"] = raw.map(lambda value: clean_text(value, field in HTML_FIELDS))
    for field in FIELDS:
        products[f"{field}_clean_available"] = products[f"{field}_clean"].ne("")
    return pa.Table.from_pandas(products, preserve_index=False)


def prepare_products(source, destination):
    catalog = ds.dataset(source, format="parquet")
    batches = catalog.to_batches(
        columns=KEY + FIELDS,
        filter=ds.field("product_locale") == "us",
        batch_size=BATCH_SIZE,
        batch_readahead=1,
    )
    tables = (prepare_product_batch(batch) for batch in batches if batch.num_rows)
    first = next(tables, None)
    if first is None:
        raise ValueError("No US products found")
    with pq.ParquetWriter(destination, first.schema) as writer:
        writer.write_table(first)
        for table in tables:
            writer.write_table(table)


def verify_join(matches, products):
    product_keys = pd.read_parquet(products, columns=KEY)
    if product_keys.isna().any().any():
        raise ValueError("Null catalog key")
    match_keys = matches[KEY].drop_duplicates()
    joined = match_keys.merge(product_keys, on=KEY, how="left", validate="many_to_one", indicator=True)
    if len(joined) != len(match_keys) or not joined["_merge"].eq("both").all():
        raise ValueError("Catalog join loses or duplicates match keys")
    return len(product_keys), len(match_keys)


def verify_parquet(candidate, reference):
    """Compare every ordered value and field without loading the product texts at once."""
    with pq.ParquetFile(candidate) as actual, pq.ParquetFile(reference) as expected:
        if actual.metadata.num_rows != expected.metadata.num_rows:
            raise ValueError(f"Row count mismatch: {candidate.name}")
        if not actual.schema_arrow.equals(expected.schema_arrow):
            raise ValueError(f"Column names, order or types differ: {candidate.name}")
        count = 0
        for current, saved in zip_longest(
            actual.iter_batches(batch_size=BATCH_SIZE),
            expected.iter_batches(batch_size=BATCH_SIZE),
        ):
            if current is None or saved is None or not current.equals(saved):
                columns = (
                    [name for index, name in enumerate(current.schema.names)
                     if not current.column(index).equals(saved.column(index))]
                    if current is not None and saved is not None else []
                )
                raise ValueError(f"{candidate.name}: mismatch near row {count}, columns {columns}")
            count += current.num_rows
    print(f"{candidate.name}: {count:,} rows, all ordered values and Arrow field types match")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(raw_dir, output, reference):
    examples = raw_dir / "shopping_queries_dataset_examples.parquet"
    products = raw_dir / "shopping_queries_dataset_products.parquet"
    # Exclusive creation prevents writing into an existing canonical or candidate directory.
    output.mkdir(parents=True, exist_ok=False)
    matches = prepare_matches(examples)
    matches.to_parquet(output / MATCH_NAME, index=False)
    print(pd.crosstab(matches["analysis_split"], matches["esci_label"]).reindex(columns=list("ESCI")))
    prepare_products(products, output / PRODUCT_NAME)
    catalog_rows, matched_keys = verify_join(matches, output / PRODUCT_NAME)
    print(f"Many-to-one join: {len(matches):,} matches, {matched_keys:,} used keys, {catalog_rows:,} catalog rows")

    if reference is not None:
        for filename in (MATCH_NAME, PRODUCT_NAME):
            verify_parquet(output / filename, reference / filename)

    config = {
        "scope": {"product_locale": "us", "large_version": 1, "drop_missing_fields": False},
        "split": {
            "random_state": SEED,
            "validation_group_fraction": VALIDATION_FRACTION,
            "algorithm": "connected components named for minimum query_id; lexically sorted train group names; RandomState permutation; ceil",
            "normalization": "Unicode NFKC, casefold, whitespace collapse; punctuation retained",
            "original_test_unchanged": True,
        },
        "cleaning": {
            "version": 2,
            "html_fields": HTML_FIELDS,
            "sequence": "unescape, parse known tags and suppress script/style for HTML fields, unescape, collapse whitespace",
            "missing_clean_text": "",
            "raw_preserved": True,
            "availability": {"_available": "non-null and non-whitespace raw text", "_clean_available": "nonempty cleaned text"},
        },
        "protocol": "docs/deney_protokolu.md",
        "versions": {
            "python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "pyarrow": pa.__version__,
        },
        "raw_sha256": {path.name: sha256(path) for path in (examples, products)},
        "output_sha256": {name: sha256(output / name) for name in (MATCH_NAME, PRODUCT_NAME)},
        "reference_values_verified": reference is not None,
    }
    with (output / CONFIG_NAME).open("x", encoding="utf-8") as stream:
        json.dump(config, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for candidate files")
    parser.add_argument("--reference-dir", type=Path, help="Existing prepared files to compare read-only")
    args = parser.parse_args()
    output = args.output_dir.resolve()
    canonical = (ROOT / "data" / "processed").resolve()
    if output.is_relative_to(canonical):
        parser.error("--output-dir must be outside data/processed")
    build(args.raw_dir.resolve(), output, args.reference_dir)


if __name__ == "__main__":
    main()
