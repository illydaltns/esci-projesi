"""Verify stage 10 inputs and blocks, and assemble the eight-condition report."""

import argparse
from importlib.metadata import version
import json
from itertools import combinations
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd

import run_full_experiments as full
from run_feature_pilot import evaluate

ROOT = full.ROOT
OUT = ROOT / "reports/10_full"
ARCHIVE = ROOT / "reports/09_full"
CACHE = ROOT / "data/cache_10"
PILOT = ROOT / "pilot_validation_3121"
IDENTITY = ["example_id", "query_group", "gercek_etiket"]
METRICS = ["accuracy", "macro_f1", "c_precision", "c_recall", "c_f1", "c_to_e", "e_recall"]
TURKISH_FIELDS = {"title": "başlık", "brand": "marka", "description": "açıklama", "bullet": "bullet"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=full._jsonable), encoding="utf-8")


def inputs():
    archived = read_json(ROOT / "reports/08_pilot/config.json")
    runtime = {name: version(name) for name in archived["versions"] if name != "python"}
    runtime["python"] = platform.python_version()
    full.require(runtime == archived["versions"], f"Archive versions differ: {runtime}")
    comparison = pd.read_csv(PILOT / "prediction_comparison.csv").set_index("experiment")
    full.require(comparison.index.is_unique and set(comparison.index) == {"PILOT-EXP3", "PILOT-EXP8"}
                 and comparison["compared"].eq(140_016).all()
                 and comparison.drop(columns="compared").eq(0).all().all(), "Pilot verification failed")
    original = pd.read_csv(ROOT / "reports/08_pilot/protected_sha256.csv").set_index("path")
    reads = read_json(PILOT / "input_paths.json")
    paths = {full.DATA / name for name in ("us_matches_split.parquet", "us_products_prepared.parquet")}
    full.require(len(reads) == 2 and {Path(row["path"]).resolve() for row in reads} == paths,
                 "Pilot data paths differ")
    for row in reads:
        path = Path(row["path"]).resolve()
        key = path.relative_to(ROOT).as_posix()
        full.require(full.file_sha(path) == row["sha256"] == original.at[key, "before_sha256"],
                     f"Pilot or archive digest differs for {key}")
    old_inputs = read_json(ARCHIVE / "protected_before.json")
    matches = "data/processed/us_matches_split.parquet"
    full.require(old_inputs[matches] == original.at[matches, "before_sha256"],
                 "Stage 09 matches Parquet differs")
    stage09 = read_json(ARCHIVE / "config.json")
    reference = full.reference_config()
    for key, value in {"tfidf_base": reference["tfidf"], "sgd": reference["models"]["balanced"],
                       "numeric_thread_limit": reference["numeric_thread_limit"]}.items():
        full.require(value == stage09[key] == archived[key], f"Archive settings differ: {key}")
    full.require(stage09["max_features"] == {name: field[1] for name, field in full.FIELDS.items()},
                 "Field vocabulary limits differ")
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "input_paths.json", [
        {"pilot_reader": row["reader"], "path": row["path"], "sha256": row["sha256"]} for row in reads
    ])
    print("Pilot inputs, predictions, package versions and training settings verified.", flush=True)


def blocks():
    inputs()
    verified, archive_comparison = {}, {}
    row_order, label_order, ids_by_split = None, None, {}
    for field in full.FIELDS:
        log = read_json(OUT / "logs" / f"blocks_{field}.json")
        metadata = log["extra"]
        full.require(metadata["status"] == "ok" and all(row["passed"] for row in log["checks"]),
                     f"Block checks failed: {field}")
        full.require(Path(metadata["matches_read"]) == full.DATA / "us_matches_split.parquet"
                     and Path(metadata["products_read_path"]) == full.DATA / "us_products_prepared.parquet",
                     f"Unexpected inputs for {field}")
        row_order = row_order or metadata["row_order_sha256"]
        label_order = label_order or metadata["label_order_sha256"]
        full.require(metadata["row_order_sha256"] == row_order and metadata["label_order_sha256"] == label_order,
                     f"Row or label ordering differs for {field}")
        for split, count in (("train", 1_253_047), ("validation", 140_016)):
            block = full.DiskCSR(CACHE / "full" / f"{field}_{split}")
            width = full.FIELDS[field][1] * (4 if field == "title" else 3) + (field != "title")
            full.require(block.shape == (count, width)
                         and np.array_equal(block.example_ids, ids_by_split.setdefault(split, block.example_ids))
                         and full.array_digest(block.example_ids) == row_order[split],
                         f"Shape or ID check failed for {field}/{split}")
            full.require(full.streamed_digest(block.shape, block.dir / "data.bin",
                                             block.dir / "indices.bin", block.indptr)
                         == metadata[f"{split}_block"]["sha256"], f"Block digest failed for {field}/{split}")
            labels = np.load(CACHE / "full" / f"{split}_labels.npy")
            full.require(full.array_digest(pd.Series(labels).to_numpy()) == label_order[split]
                         or full.array_digest(labels.astype(object)) == label_order[split],
                         f"Saved labels differ for {split}")
        if field != "description":
            old = read_json(ARCHIVE / "logs" / f"blocks_{field}.json")["extra"]
            names = ("vocabulary", "train_block", "validation_block")
            differences = {key: {"stage09": old[key], "stage10": metadata[key]}
                           for key in names if metadata[key] != old[key]}
            archive_comparison[field] = {"equal": not differences, "differences": differences}
            if field in ("title", "brand"):
                full.require(not differences, f"Stage 09 {field} reference differs")
        verified[field] = {key: metadata[key] for key in ("vocabulary", "train_block", "validation_block")}
    saved = pd.read_csv(ARCHIVE / "validation_predictions.csv", usecols=IDENTITY)
    full.require(np.array_equal(saved["example_id"], ids_by_split["validation"])
                 and np.array_equal(saved["gercek_etiket"], np.load(CACHE / "full/validation_labels.npy"))
                 and np.array_equal(saved["query_group"], np.load(CACHE / "full/validation_groups.npy",
                                                                   allow_pickle=True)),
                 "Validation set differs from stage 09")
    labels = np.load(CACHE / "full/train_labels.npy")
    weights = full.compute_class_weight("balanced", classes=np.array(full.LABELS), y=labels)
    old_weights = read_json(ROOT / "reports/full_config.json")["class_weights"]
    full.require(np.allclose(weights, [old_weights[label] for label in full.LABELS], rtol=0, atol=1e-12),
                 "Full train class weights differ")
    write_json(OUT / "verified_blocks.json", {"blocks": verified, "row_order_sha256": row_order,
                "label_order_sha256": label_order, "stage09_comparison": archive_comparison,
                "balanced_weights": dict(zip(full.LABELS, weights))})
    reads = read_json(OUT / "input_paths.json")
    readers = {"us_matches_split.parquet": "pandas.read_parquet",
               "us_products_prepared.parquet": "pyarrow.parquet.ParquetFile.iter_batches"}
    for row in reads:
        row["stage10_reader"] = readers[Path(row["path"]).name]
    write_json(OUT / "input_paths.json", reads)
    print("All matrices and row/label orders verified. Stage 09 comparisons:",
          {field: comparison["equal"] for field, comparison in archive_comparison.items()}, flush=True)


def load_condition(name, verified):
    path = OUT / f"validation_predictions_{name}.csv"
    log = read_json(OUT / "logs" / f"condition_{name}.json")
    model = OUT / "models" / f"{name}.npz"
    params = read_json(OUT / "models" / f"{name}_params.json")
    metadata = log["extra"]
    full.require(metadata["status"] == "ok" and all(item["passed"] for item in log["checks"])
                 and full.file_sha(path) == metadata["predictions_sha256"]
                 and full.file_sha(model) == metadata["model_sha256"]
                 and full.file_sha(OUT / "verified_blocks.json") == metadata["verified_blocks_sha256"],
                 f"Incomplete, modified or outdated output for {name}")
    full.require(params["fields"] == list(full.STAGE10_CONDITIONS[name])
                 and params["sgd"] == full.reference_config()["models"]["balanced"]
                 and params["class_weights"] == verified["balanced_weights"]
                 and [row["rows"] for row in log["matrices"]] == [1_253_047, 140_016],
                 f"Training conditions differ for {name}")
    return pd.read_csv(path), log, path, params["warnings"]


def align_predictions(name, predictions, validation):
    full.require(len(predictions) == len(validation) and predictions.example_id.is_unique
                 and set(predictions.example_id) == set(validation.example_id), f"Invalid IDs for {name}")
    aligned = predictions.set_index("example_id").loc[validation.example_id].reset_index()
    full.require(aligned[IDENTITY].equals(validation[IDENTITY]) and aligned[name].isin(full.LABELS).all(),
                 f"Validation labels or predictions differ for {name}")
    return aligned[name]


def pending():
    verified = read_json(OUT / "verified_blocks.json")
    validation = pd.read_csv(ARCHIVE / "validation_predictions.csv", usecols=IDENTITY)
    for name in full.STAGE10_NEW:
        try:
            predictions, log, _, _ = load_condition(name, verified)
            metrics, _, _, _ = evaluate(validation.gercek_etiket, align_predictions(name, predictions, validation))
            np.testing.assert_allclose([metrics[key] for key in METRICS],
                                       [log["extra"]["validation_metrics"][key] for key in METRICS],
                                       rtol=0, atol=1e-12)
        except (OSError, ValueError, KeyError, AssertionError) as error:
            print(f"{name} requires a run: {error}", file=sys.stderr)
            print(name)


def summarize():
    verified = read_json(OUT / "verified_blocks.json")
    archive_predictions = pd.read_csv(ARCHIVE / "validation_predictions.csv")
    archive_scores = pd.read_csv(ARCHIVE / "metrics.csv").set_index("condition")
    validation = archive_predictions[IDENTITY].copy()
    full.require(len(validation) == 140_016 and validation.example_id.is_unique
                 and validation.example_id.notna().all(), "Invalid archive validation IDs")
    scores, class_scores, confusions, logs, warnings = [], [], [], [], []
    for number in range(1, 9):
        name = f"FULL-EXP{number}"
        fields = full.STAGE10_CONDITIONS[name]
        if name in full.STAGE10_NEW:
            predictions, log, source, condition_warnings = load_condition(name, verified)
            logs.append(log)
            warnings.extend({"condition": name, "message": message} for message in condition_warnings)
        else:
            predictions = archive_predictions
            source = ARCHIVE / "metrics.csv"
        validation[name] = align_predictions(name, predictions, validation)
        metrics, classes, raw, rates = evaluate(validation.gercek_etiket, validation[name])
        if name in full.CONDITIONS:
            np.testing.assert_allclose([metrics[key] for key in METRICS], archive_scores.loc[name, METRICS].astype(float),
                                       rtol=0, atol=1e-12)
        else:
            np.testing.assert_allclose([metrics[key] for key in METRICS],
                                       [log["extra"]["validation_metrics"][key] for key in METRICS],
                                       rtol=0, atol=1e-12)
        scores.append({"condition": name, "fields": "query+" + "+".join(fields),
                       "source": source.relative_to(ROOT).as_posix(), **{key: metrics[key] for key in METRICS}})
        class_scores.append(classes.assign(condition=name))
        for i, actual in enumerate(full.LABELS):
            for j, predicted in enumerate(full.LABELS):
                confusions.append({"condition": name, "actual": actual, "predicted": predicted,
                                   "count": raw[i, j], "row_rate": rates[i, j]})
    before = read_json(OUT / "protected_before.json")
    rows = [{"path": name, "before_sha256": digest, "after_sha256": full.file_sha(ROOT / name)}
            for name, digest in before.items()]
    full.require(all(row["before_sha256"] == row["after_sha256"] for row in rows), "Protected files changed")
    pd.DataFrame(rows).to_csv(OUT / "protected_sha256.csv", index=False)
    scores = pd.DataFrame(scores)
    scores.to_csv(OUT / "metrics.csv", index=False)
    np.testing.assert_allclose(pd.read_csv(OUT / "metrics.csv")[METRICS], scores[METRICS], rtol=0, atol=1e-12)
    validation.to_csv(OUT / "validation_predictions.csv", index=False)
    full.require(pd.read_csv(OUT / "validation_predictions.csv").equals(validation),
                 "Combined predictions failed read-back")
    pd.concat(class_scores, ignore_index=True).to_csv(OUT / "class_metrics.csv", index=False)
    pd.DataFrame(confusions).to_csv(OUT / "confusion.csv", index=False)
    pd.DataFrame(warnings, columns=["condition", "message"]).to_csv(OUT / "warnings.csv", index=False)
    other_logs = [read_json(OUT / "logs" / f"{name}.json") for name in
                  ("init", "subset_check_description", *(f"blocks_{field}" for field in full.FIELDS))]
    for key, filename in (("checks", "checks.csv"), ("timings", "timings.csv"), ("matrices", "matrices.csv")):
        records = [row for log in other_logs + logs for row in log[key]]
        if key == "checks":
            records.extend({"command": "summarize", "check": name, "passed": True, "detail": detail}
                           for name, detail in (
                               ("Common title matches Stage 09", "vocabulary, IDF, train and validation CSR"),
                               ("Validation IDs, labels and metrics match", "8 conditions, 140016 unique IDs each"),
                               ("Protected files unchanged", f"{len(rows)} files"),
                           ))
        pd.DataFrame(records).to_csv(OUT / filename, index=False)
    config = read_json(ARCHIVE / "config.json")
    config.update(stage="10 full-train field experiments", conditions=full.STAGE10_CONDITIONS,
                  versions=read_json(OUT / "hardware.json")["versions"], fit_split="train",
                  reference_condition="FULL-EXP1 archived in stage 09; common CSR blocks verified",
                  memory_safety_floor_available_gib=read_json(OUT / "hardware.json")["safety_floor_available_gib"],
                  **verified)
    config.pop("bootstrap", None)
    write_json(OUT / "config.json", config)
    bridge = None
    if (OUT / "logs/condition_FULL-EXP5.json").is_file():
        predictions, log, _, _ = load_condition("FULL-EXP5", verified)
        bridge_prediction = align_predictions("FULL-EXP5", predictions, validation)
        metrics, _, _, _ = evaluate(validation.gercek_etiket, bridge_prediction)
        np.testing.assert_allclose([metrics[key] for key in METRICS],
                                   [log["extra"]["validation_metrics"][key] for key in METRICS],
                                   rtol=0, atol=1e-12)
        bridge = {"metrics": metrics,
                  "different_predictions_vs_stage09": int((bridge_prediction != validation["FULL-EXP5"]).sum()),
                  "validation_rows": len(validation),
                  "source": "reports/10_full/validation_predictions_FULL-EXP5.csv"}
        write_json(OUT / "bullet_reference.json", bridge)
    report(scores, bridge)


def report(scores, bridge):
    def percentage(value):
        return f"{100 * value:.4f}".replace(".", ",") + "%"

    def integer(value):
        return f"{value:,}".replace(",", ".")

    labels = ["Deney", "Alanlar", "Kaynak", "Accuracy", "Macro-F1", "C precision", "C recall", "C F1",
              "C → E", "E recall"]
    lines = ["# Aşama 10 · Tam veri alan deneyleri", "",
             "Beş yeni koşul 1.253.047 eğitim kaydıyla eğitildi ve aynı 140.016 doğrulama kaydında değerlendirildi. "
             "TF-IDF sözlükleri ve IDF değerleri eğitimden öğrenildi. Resmî test kullanılmadı. "
             "C → E oranının paydası gerçek etiketi C olan 3.073 doğrulama kaydıdır.", "",
             "## Doğrulama sonuçları", "", "| " + " | ".join(labels) + " |",
             "| " + " | ".join(["---"] * len(labels)) + " |"]
    for row in scores.itertuples(index=False):
        name = row.condition
        fields = "sorgu + " + " + ".join(TURKISH_FIELDS[field] for field in full.STAGE10_CONDITIONS[name])
        source = "10" if name in full.STAGE10_NEW else "09"
        link = row.source.removeprefix("reports/")
        values = [name, fields, f"[{source}]({link})", *(percentage(getattr(row, key)) for key in METRICS)]
        lines.append("| " + " | ".join(values) + " |")
    best_macro = scores.loc[scores.macro_f1.idxmax()]
    best_c = scores.loc[scores.c_f1.idxmax()]
    best_error = scores.loc[scores.c_to_e.idxmin()]
    exp8 = read_json(OUT / "logs/condition_FULL-EXP8.json")["extra"]
    old_bullet = read_json(ARCHIVE / "vocabulary_bullet.json")
    new_bullet = read_json(OUT / "vocabulary_bullet.json")
    old_terms, new_terms = old_bullet["vocabulary"], new_bullet["vocabulary"]
    new_terms_count = len(new_terms.keys() - old_terms.keys())
    changed_idf = sum(old_bullet["idf"][old_terms[term]] != new_bullet["idf"][new_terms[term]]
                      for term in old_terms.keys() & new_terms.keys())
    old_block = read_json(ARCHIVE / "logs/blocks_bullet.json")["extra"]
    new_block = read_json(OUT / "logs/blocks_bullet.json")["extra"]
    lines.extend(["", f"En yüksek Macro-F1 {best_macro.condition} koşulunda {percentage(best_macro.macro_f1)} oldu. "
                  f"C sınıfında en yüksek F1 {best_c.condition} koşulunda {percentage(best_c.c_f1)} oldu. "
                  f"En düşük C → E hata oranı {best_error.condition} koşulunda {percentage(best_error.c_to_e)} oldu.",
                  "", "## Tek alan ekleme karşılaştırmaları", "",
                  "| Eklenen alan | Karşılaştırma | Δ Accuracy (puan) | Δ Macro-F1 (puan) | Δ C F1 (puan) | Δ C → E (puan) |",
                  "|---|---|---:|---:|---:|---:|"])
    for left, right in combinations(scores.itertuples(index=False), 2):
        a, b = set(full.STAGE10_CONDITIONS[left.condition]), set(full.STAGE10_CONDITIONS[right.condition])
        if a < b and len(b - a) == 1:
            deltas = [f"{100 * (getattr(right, key) - getattr(left, key)):+.4f}".replace(".", ",")
                      for key in ("accuracy", "macro_f1", "c_f1", "c_to_e")]
            lines.append("| " + " | ".join([TURKISH_FIELDS[next(iter(b - a))],
                         f"{left.condition} → {right.condition}"
                         + (" †" if left.condition == "FULL-EXP5" else ""), *deltas]) + " |")
    lines.extend(["", "Farklar ortak doğrulama kümesindeki gözlemlerdir. Küçük farklar için istatistiksel "
                  "üstünlük sonucu çıkarılmadı. † FULL-EXP5 → FULL-EXP6 ve FULL-EXP5 → FULL-EXP7 "
                  "karşılaştırmalarında bullet bloğu da değiştiği için fark, yalnızca eklenen alana atfedilemez."])
    if bridge:
        metrics = bridge["metrics"]
        differences = integer(bridge["different_predictions_vs_stage09"])
        lines.extend(["", "## Bullet referans kontrolü", "",
                      f"10 verisiyle eğitilen ek FULL-EXP5 referansında Macro-F1 {percentage(metrics['macro_f1'])}, "
                      f"C F1 {percentage(metrics['c_f1'])} ve C → E {percentage(metrics['c_to_e'])} oldu. "
                      f"09 arşivine göre 140.016 kaydın {differences} tanesinde tahmin değişti. Ana tablodaki "
                      "FULL-EXP5 satırı 09 arşivinden alınmıştır. [Referans ölçümleri](10_full/bullet_reference.json)",
                      "", "| Eklenen alan | Aynı veriyle karşılaştırma | Δ Accuracy (puan) | Δ Macro-F1 (puan) | "
                      "Δ C F1 (puan) | Δ C → E (puan) |", "|---|---|---:|---:|---:|---:|"])
        for field, name in (("marka", "FULL-EXP6"), ("açıklama", "FULL-EXP7")):
            row = scores.set_index("condition").loc[name]
            deltas = [f"{100 * (row[key] - metrics[key]):+.4f}".replace(".", ",")
                      for key in ("accuracy", "macro_f1", "c_f1", "c_to_e")]
            lines.append("| " + " | ".join([field, f"FULL-EXP5 → {name}", *deltas]) + " |")
    lines.extend(["", "## Girdi ve kontroller", "",
                  "- PILOT-EXP3 ve PILOT-EXP8 için ayrı ayrı 140.016 eşleşme ve sıfır eksik, fazla, yinelenen kimlik "
                  "ve tahmin farkı doğrulandı. [Pilot karşılaştırması](../pilot_validation_3121/prediction_comparison.csv)",
                  "- Betik, kabul edilmiş iki Parquet dosyasını `data/processed/` altından okudu. "
                  "İki dosyanın da SHA-256 özeti 08 arşiviyle eşleşti. [Girdi yolları ve özetler](10_full/input_paths.json)",
                  "- 09 arşivi Python 3.13.7 ve farklı bir ürün Parquet kopyası kullandı. Yeni koşullar Python 3.12.1 "
                  "kullandı ve eşleşme Parquet dosyasının 09 ile aynı olduğu doğrulandı. Başlık ve marka alanlarının "
                  "sözlük, IDF ve eğitim/doğrulama CSR özetleri 09 arşiviyle birebir eşleşti. "
                  "Bu nedenle FULL-EXP1 yeniden eğitilmedi. FULL-EXP1-NB06 ayrı bir koşul olarak sayılmadı.",
                  f"- Bullet sözlüğüne {new_terms_count} yeni terim girdi ve iki sözlükte ortak olan "
                  f"{changed_idf} terimin IDF değeri değişti. Eğitim CSR öğe sayısı "
                  f"{integer(old_block['train_block']['nnz'])} → {integer(new_block['train_block']['nnz'])}, "
                  f"doğrulama CSR öğe sayısı {integer(old_block['validation_block']['nnz'])} → "
                  f"{integer(new_block['validation_block']['nnz'])} oldu. "
                  "10’da bullet kullanan tüm koşullar aynı yeni bloğu kullandı. [Blok karşılaştırması](10_full/verified_blocks.json)",
                  "- Açıklama sözlüğü ve IDF değerleri 6.265 kayıtla scikit-learn’e karşı kontrol edildi. "
                  "32 kayıtlık matris kontrolünde sekiz koşulun alan seçimi, genişliği ve kimlik sırası doğrulandı. "
                  "[Küçük kontrol kaydı](10_full/logs/subset_check_description.json)",
                  "- Yeni tahminler ortak doğrulama kaydıyla kimlik ve gerçek etiket üzerinden eşleştirildi. "
                  "08 ve 09 arşivleri ile kabul edilmiş veri dosyalarının aynı kaldığı doğrulandı. "
                  "[Dosya özetleri](10_full/protected_sha256.csv)",
                  f"- FULL-EXP8 öncesi {exp8['disk_free_bytes'] / full.GIB:.2f} GiB boş disk alanı ve "
                  f"{exp8['preflight_available_gib']:.2f} GiB kullanılabilir RAM ölçüldü. Eğitim matrisinin veri ve "
                  f"sütun dizinleri {exp8['train_data_indices_bytes'] / full.GIB:.2f} GiB tuttu "
                  "ve diske eşlenerek işlendi. [FULL-EXP8 çalışma kaydı](10_full/logs/condition_FULL-EXP8.json)",
                  "- [Çalıştırma komutları](../README.md#aşama-10-tam-veri-deneylerinin-tamamlanması), "
                  "[paketler ve donanım](10_full/hardware.json), [ayarlar](10_full/config.json), "
                  "[süreler](10_full/timings.csv), [uyarılar](10_full/warnings.csv) ve [kontroller](10_full/checks.csv)."])
    interrupted = OUT / "logs/condition_FULL-EXP7_aborted_low_memory.json"
    if interrupted.is_file():
        lines.append("- FULL-EXP7’nin ilk denemesi kullanılabilir RAM 0,17 GiB’ye düşünce durdu. CSR dizileri "
                     "parçalar halinde dosyaya yazılıp eğitim için sonradan belleğe eşlendi. Tamamlanan koşulların "
                     "çıktıları doğrulandı ve yalnızca bekleyen koşullar yürütüldü. "
                     "[İlk denemenin kaydı](10_full/logs/condition_FULL-EXP7_aborted_low_memory.json)")
    if (OUT / "logs/condition_FULL-EXP7_aborted_fit_memory.json").is_file():
        lines.append("- Sonraki FULL-EXP7 denemesi eğitimde 0,16 GiB kullanılabilir RAM ile durdu. "
                     "Yeniden denemede Windows, bellek baskısı sırasında yalnızca deney sürecinin çalışma kümesini "
                     "küçülttü. Eğitim kayıtları, seyrek matris değerleri ve model ayarları korundu. "
                     "[Kesinti kaydı](10_full/logs/condition_FULL-EXP7_aborted_fit_memory.json)")
    (ROOT / "reports/10_tam_veri_alan_deneyleri_raporu.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inputs", "blocks", "pending", "summarize"))
    args = parser.parse_args()
    {"inputs": inputs, "blocks": blocks, "pending": pending, "summarize": summarize}[args.command]()
