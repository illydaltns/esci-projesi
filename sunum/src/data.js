// Every number in the presentation comes from this file. Sources are repo-relative paths.
// Nothing here is estimated; derived values are computed below from the listed counts.

// data/processed/us_matches_split.parquet (US market, large version)
export const DATA = {
  pairs: 1818825, queries: 97345, products: 1215851,
  classes: { E: 1247558, S: 369313, C: 40049, I: 161905 },   // train + validation + test
  splits: {
    train: { rows: 1253047, queries: 67399 },
    validation: { rows: 140016, queries: 7489 },
    test: { rows: 425762, queries: 22458 },
  },
};

// reports/10_full/models/FULL-EXP6.npz (coef shape 4 x 320002), FULL-EXP6_params.json, 14_test/config.json
export const MODEL = {
  vocab: { title: 50000, brand: 10000, bullet: 30000 },
  // title block: [Q, T, Q*T, |Q-T|] = 4 x 50000; brand/bullet: [F, Q*F, |Q-F|, present] = 3 x V + 1
  features: 4 * 50000 + (3 * 10000 + 1) + (3 * 30000 + 1),   // 320002
  classes: 4,
  iterations: 17, alpha: 1e-5,
  classWeights: { E: 0.3587, S: 1.2714, C: 12.0236, I: 2.9173 },
};
MODEL.weights = MODEL.features * MODEL.classes;               // 1280008

// reports/10_full/metrics.csv (validation, 140016 rows); fields beyond query + title
export const EXPERIMENTS = [
  { id: "FULL-EXP1", brand: 0, desc: 0, bullet: 0, macroF1: 0.39784, cF1: 0.22036, acc: 0.65516 },
  { id: "FULL-EXP2", brand: 1, desc: 0, bullet: 0, macroF1: 0.40623, cF1: 0.22555, acc: 0.64978 },
  { id: "FULL-EXP3", brand: 0, desc: 1, bullet: 0, macroF1: 0.40284, cF1: 0.22933, acc: 0.65568 },
  { id: "FULL-EXP4", brand: 1, desc: 1, bullet: 0, macroF1: 0.40911, cF1: 0.23050, acc: 0.65064 },
  { id: "FULL-EXP5", brand: 0, desc: 0, bullet: 1, macroF1: 0.40904, cF1: 0.23851, acc: 0.65293 },
  { id: "FULL-EXP6", brand: 1, desc: 0, bullet: 1, macroF1: 0.40992, cF1: 0.23230, acc: 0.64563 },
  { id: "FULL-EXP7", brand: 0, desc: 1, bullet: 1, macroF1: 0.40864, cF1: 0.24207, acc: 0.65729 },
  { id: "FULL-EXP8", brand: 1, desc: 1, bullet: 1, macroF1: 0.40974, cF1: 0.23262, acc: 0.65465 },
];
export const SELECTED = "FULL-EXP6";

// reports/14_test/metrics.csv, confusion.csv, bootstrap_ci.csv (official test, evaluated once)
export const TEST = {
  n: 425762,
  support: { E: 277348, S: 95054, C: 10922, I: 42438 },
  exp6: { acc: 0.61758, macroF1: 0.40442, weightedF1: 0.60482,
          f1: { E: 0.76354, S: 0.31354, C: 0.22211, I: 0.31851 }, cToE: 0.52564, cToECount: 5741 },
  exp1: { acc: 0.62463, macroF1: 0.39220, f1: { E: 0.77140, S: 0.27706, C: 0.21472, I: 0.30559 }, cToE: 0.56043 },
  // rows = true class, columns = predicted class, counts (FULL-EXP6)
  confusion: {
    E: { E: 221456, S: 28622, C: 8930, I: 18340 },
    S: { E: 56494, S: 24559, C: 2953, I: 11048 },
    C: { E: 5741, S: 1007, C: 3121, I: 1053 },
    I: { E: 19041, S: 7415, C: 2177, I: 13805 },
  },
  diff: { macroF1: [0.01223, 0.01024, 0.01424], cToE: [-0.03479, -0.04313, -0.02704] }, // estimate, 95% CI
};
// "Always answer E" reference, computed from the test supports above
const eShare = TEST.support.E / TEST.n;
TEST.alwaysE = { acc: eShare, macroF1: (2 * eShare / (1 + eShare)) / 4 };

// reports/13_errors/slices.csv (validation, FULL-EXP6): C recall by cue word in the title
export const CUE = { withCue: 0.41814, withoutCue: 0.15993, nWith: 1985, nWithout: 1088 };
// reports/13_errors/samples_annotated.csv: 40 hand-checked C->E errors
export const ERROR_TYPES = [
  { label: "Uyumluluk ifadesi olan aksesuar", n: 17, ex: "nuc compute module → Timetec 8GB DDR4 SODIMM for Intel NUC" },
  { label: "Aynı alandan eşlikçi ürün", n: 12, ex: "kastking … fishing rod → KastKing Baitcasting Reels" },
  { label: "Dünya bilgisi gerekiyor", n: 7, ex: "" },
  { label: "Etiket tartışmalı", n: 4, ex: "apple watch band 44mm steel → Steel Strap for Apple Watch 44mm" },
];
// app/examples.json (validation row, true C, predicted E by FULL-EXP6)
export const ERROR_EXAMPLE = { query: "byredo hair perfume", title: "Byredo Gypsy Water Eau De Parfum Spray 50ml/1.6oz", truth: "C", pred: "E" };

export const CLASS = {
  E: { name: "Tam eşleşme", en: "Exact", color: "#4fc3a1" },
  S: { name: "Benzeri", en: "Substitute", color: "#7d9cff" },
  C: { name: "Tamamlayıcı", en: "Complement", color: "#f0a43a" },
  I: { name: "Alakasız", en: "Irrelevant", color: "#7a7f88" },
};
export const ORDER = ["E", "S", "C", "I"];

export const TEAM = ["Ilayda Altuntas", "Zeynep Öksüz", "Tuğçe Gezer"];
export const REPO = "github.com/illydaltns/esci-projesi";
export const QUESTION = "Bir arama motoru, aradığın şey ile onun yanında satılan şeyi ayırt edebilir mi?";

// ---- The road map, stage by stage (validation numbers unless noted) ----
// reports/veri_inceleme_raporu.md, 08_ozellik_muhendisligi_pilot_raporu.md (empty fields, validation)
export const RAW = { exampleRows: 2621288, productRows: 1814924 };
export const EMPTY = { brand: 0.0446, desc: 0.5031, bullet: 0.1171 };
// reports/baseline_pilot_raporu.md (pilot: 5,000 train query groups = 92,928 rows)
export const PILOT = {
  rows: 92928, groups: 5000,
  dummy: { acc: 0.6928, macroF1: 0.2046, cRecall: 0.0 },
  sgd: { acc: 0.6816, macroF1: 0.2797, cRecall: 0.0055, cToE: 0.8978 },
};
// reports/sinif_agirligi_raporu.md
export const WEIGHTS = {
  none: { acc: 0.6816, macroF1: 0.2797, cRecall: 0.0055, cToE: 0.8978 },
  balanced: { acc: 0.6454, macroF1: 0.3270, cRecall: 0.0735, cToE: 0.7445 },
};
// reports/tokenizasyon_kontrolu_raporu.md (A: words of 2+ chars, B: also 1-char words)
export const TOKENS = { A: { macroF1: 0.3270, cF1: 0.0949 }, B: { macroF1: 0.3298, cF1: 0.0886 } };
// reports/tam_veri_baseline_raporu.md
export const SCALE = {
  pilot: { rows: 92928, cTrain: 2007, macroF1: 0.3270, cRecall: 0.0735 },
  full: { rows: 1253047, cTrain: 26054, macroF1: 0.3978, cRecall: 0.3209 },
};
// reports/08_ozellik_muhendisligi_pilot_raporu.md (pilot, one extra field at a time)
export const FIELD_PILOT = [
  { label: "yalnız ad", macroF1: 0.32700 },
  { label: "+ marka", macroF1: 0.33115 },
  { label: "+ açıklama", macroF1: 0.32003 },
  { label: "+ özellikler", macroF1: 0.32611 },
  { label: "+ üç alan", macroF1: 0.32372 },
];
// reports/09_tam_veri_alan_deneyleri_raporu.md
export const MEMORY = { available: 6.26, sklearnEstimate: 9.0, diskPeak: 4.78, total: 15.68 };
// reports/11_daha_guclu_modeller_raporu.md (same split, validation)
export const MODELS = [
  { label: "TF-IDF + SGD", macroF1: 0.40992, fit: 129.76, note: "seçilen" },
  { label: "TF-IDF + LinearSVC", macroF1: 0.37630, fit: 10249.72 },
  { label: "özet özellik + Gradient Boosting", macroF1: 0.31291, fit: 27.16 },
  { label: "TF-IDF + Complement NB", macroF1: 0.27959, fit: 14.64 },
];
// reports/12_sgd/rapor.md (loss x alpha, FULL-EXP6 fields)
export const TUNING = [
  { loss: "log_loss", alpha: "1e-6", macroF1: 0.39212 },
  { loss: "log_loss", alpha: "1e-5", macroF1: 0.40992, ref: true },
  { loss: "log_loss", alpha: "1e-4", macroF1: 0.38962, acc: 0.66599, cToE: 0.58054 },
  { loss: "hinge", alpha: "1e-6", macroF1: 0.38878 },
  { loss: "hinge", alpha: "1e-5", macroF1: 0.39214 },
  { loss: "hinge", alpha: "1e-4", macroF1: 0.36270 },
];
export const ROADMAP = [
  { phase: "Keşif", stages: "01–02", what: "veri inceleme · temizleme ve bölme", who: "Ilayda" },
  { phase: "Pilot", stages: "03–06", what: "ilk model · sınıf ağırlığı · tokenizasyon · tam veri", who: "Ilayda" },
  { phase: "Altyapı", stages: "07–08", what: "deney protokolü · özellik pilotu", who: "Ilayda" },
  { phase: "Deneyler", stages: "09–12", what: "8 alan deneyi · model karşılaştırma · ayar araması", who: "Zeynep (09) · Tuğçe (10–12)" },
  { phase: "Değerlendirme", stages: "13–15", what: "hata analizi · resmî test · makale ve demo", who: "Zeynep" },
];
