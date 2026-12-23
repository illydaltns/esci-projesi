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
  {
    "id": "FULL-EXP1",
    "brand": 0,
    "desc": 0,
    "bullet": 0,
    "acc": 0.6551608387612844,
    "macroF1": 0.3978390895818796,
    "cRecall": 0.32085909534656687,
    "cToE": 0.5281483891962252,
    "cF1": 0.22035981673930047
  },
  {
    "id": "FULL-EXP2",
    "brand": 1,
    "desc": 0,
    "bullet": 0,
    "acc": 0.6497757399154382,
    "macroF1": 0.4062281339437862,
    "cRecall": 0.30100878620240806,
    "cToE": 0.5206638464041653,
    "cF1": 0.22555474274567178
  },
  {
    "id": "FULL-EXP3",
    "brand": 0,
    "desc": 1,
    "bullet": 0,
    "acc": 0.6556822077476859,
    "macroF1": 0.40284228073638834,
    "cRecall": 0.3163032866905304,
    "cToE": 0.5278229742922226,
    "cF1": 0.22932641264598325
  },
  {
    "id": "FULL-EXP4",
    "brand": 1,
    "desc": 1,
    "bullet": 0,
    "acc": 0.6506399268655011,
    "macroF1": 0.40911076639467264,
    "cRecall": 0.2938496583143508,
    "cToE": 0.5252196550602017,
    "cF1": 0.2305041480536056
  },
  {
    "id": "FULL-EXP5",
    "brand": 0,
    "desc": 0,
    "bullet": 1,
    "acc": 0.6529253799565764,
    "macroF1": 0.4090427268919592,
    "cRecall": 0.31565245688252525,
    "cToE": 0.5128538887081028,
    "cF1": 0.23850504057044505
  },
  {
    "id": "FULL-EXP6",
    "brand": 1,
    "desc": 0,
    "bullet": 1,
    "acc": 0.6456333561878642,
    "macroF1": 0.4099159239626476,
    "cRecall": 0.32671656361861373,
    "cToE": 0.4845427920598763,
    "cF1": 0.23229986117538176
  },
  {
    "id": "FULL-EXP7",
    "brand": 0,
    "desc": 1,
    "bullet": 1,
    "acc": 0.6572891669523483,
    "macroF1": 0.40864324025494975,
    "cRecall": 0.30914415880247315,
    "cToE": 0.5235925805401888,
    "cF1": 0.24206905338259652
  },
  {
    "id": "FULL-EXP8",
    "brand": 1,
    "desc": 1,
    "bullet": 1,
    "acc": 0.6546537538567021,
    "macroF1": 0.4097367777448147,
    "cRecall": 0.3169541164985356,
    "cToE": 0.510250569476082,
    "cF1": 0.23262479101982325
  }
];
export const SELECTED = "FULL-EXP6";

// reports/14_test/metrics.csv, confusion.csv, bootstrap_ci.csv (official test, evaluated once)
export const TEST = {
  n: 425762,
  support: { E: 277348, S: 95054, C: 10922, I: 42438 },
  exp6: {"acc": 0.6175774258858235, "macroF1": 0.4044248244239145, "cRecall": 0.28575352499542206, "cToE": 0.5256363303424282, "cF1": 0.22211151834323736, "weightedF1": 0.604824419334799, "f1": {"E": 0.7635360639911737, "S": 0.31353849492841046, "C": 0.22211151834323736, "I": 0.31851322043283653}, "cToECount": 5741},
  exp1: {"acc": 0.624630662200948, "macroF1": 0.3921963352824693, "cRecall": 0.2831898919611793, "cToE": 0.5604284929500092, "cF1": 0.21472456524002917, "weightedF1": 0.60032959280189, "f1": {"E": 0.7714048602234016, "S": 0.27706324058602066, "C": 0.21472456524002917, "I": 0.30559267508042565}, "cToECount": 6121},
  // rows = true class, columns = predicted class, counts (FULL-EXP6)
  confusion: {
    E: { E: 221456, S: 28622, C: 8930, I: 18340 },
    S: { E: 56494, S: 24559, C: 2953, I: 11048 },
    C: { E: 5741, S: 1007, C: 3121, I: 1053 },
    I: { E: 19041, S: 7415, C: 2177, I: 13805 },
  },
  diff: {"macroF1": [0.012228489141445198, 0.010242373065656606, 0.014239816963575102], "cToE": [-0.034792162607581, -0.04312523527450647, -0.027041829939507003]},
};
// "Always answer E" reference, computed from the test supports above
const eShare = TEST.support.E / TEST.n;
TEST.alwaysE = { acc: eShare, macroF1: (2 * eShare / (1 + eShare)) / 4 };

// reports/13_errors/slices.csv (validation, FULL-EXP6): C recall by cue word in the title
export const CUE = { withCue: 830/1985, withoutCue: 174/1088, nWith: 1985, nWithout: 1088 };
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
  S: { name: "Alternatif", en: "Substitute", color: "#7d9cff" },
  C: { name: "Tamamlayıcı", en: "Complement", color: "#f0a43a" },
  I: { name: "İlgisiz", en: "Irrelevant", color: "#a0a6b1" },
};
export const ORDER = ["E", "S", "C", "I"];

export const TEAM = ["İlayda Altuntas", "Zeynep Öksüz", "Tuğçe Gezer"];
export const REPO = "github.com/illydaltns/esci-projesi";
export const QUESTION = "Bir arama motoru, aradığın şey ile onun yanında satılan şeyi ayırt edebilir mi?";

// ---- The road map, stage by stage (validation numbers unless noted) ----
// reports/veri_inceleme_raporu.md, 08_ozellik_muhendisligi_pilot_raporu.md (empty fields, validation)
export const RAW = { exampleRows: 2621288, productRows: 1814924 };
export const EMPTY = { brand: 6251/140016, desc: 70448/140016, bullet: 16397/140016 };
// reports/baseline_pilot_raporu.md (pilot: 5,000 train query groups = 92,928 rows)
export const PILOT = {
  "rows": 92928,
  "groups": 5000,
  "dummy": {
    "acc": 0.6927565421094732,
    "macroF1": 0.20462379700691524,
    "cRecall": 0.0,
    "cToE": 1.0
  },
  "sgd": {
    "acc": 0.6816149582904811,
    "macroF1": 0.2796745526122991,
    "cRecall": 0.005532053368044257,
    "cToE": 0.8978197201431826
  }
};
// reports/sinif_agirligi_raporu.md
export const WEIGHTS = {
  "none": {
    "acc": 0.6816149582904811,
    "macroF1": 0.2796745526122991,
    "cRecall": 0.005532053368044257,
    "cToE": 0.8978197201431826
  },
  "balanced": {
    "acc": 0.6453976688378471,
    "macroF1": 0.32699975253612207,
    "cRecall": 0.07354376830458835,
    "cToE": 0.7445493003579564
  }
};
// reports/tokenizasyon_kontrolu_raporu.md (A: words of 2+ chars, B: also 1-char words)
export const TOKENS = {
  "A": {
    "macroF1": 0.32699975253612207,
    "cF1": 0.09485834207764952
  },
  "B": {
    "macroF1": 0.32982607817493115,
    "cF1": 0.088604898828541
  }
};
// reports/tam_veri_baseline_raporu.md
export const SCALE = {
  "pilot": {
    "rows": 92928,
    "cTrain": 2007,
    "acc": 0.6453976688378471,
    "macroF1": 0.32699975253612207,
    "cRecall": 0.07354376830458835,
    "cToE": 0.7445493003579564
  },
  "full": {
    "rows": 1253047,
    "cTrain": 26054,
    "id": "FULL-EXP1",
    "brand": 0,
    "desc": 0,
    "bullet": 0,
    "acc": 0.6551608387612844,
    "macroF1": 0.3978390895818796,
    "cRecall": 0.32085909534656687,
    "cToE": 0.5281483891962252,
    "cF1": 0.22035981673930047
  }
};
// reports/08_ozellik_muhendisligi_pilot_raporu.md (pilot, one extra field at a time)
export const FIELD_PILOT = [
  {
    "label": "EXP1",
    "macroF1": 0.32699975253612207
  },
  {
    "label": "+ marka",
    "macroF1": 0.3311499131299077
  },
  {
    "label": "+ açıklama",
    "macroF1": 0.32002508599763435
  },
  {
    "label": "+ özellikler",
    "macroF1": 0.32611322763332196
  },
  {
    "label": "+ üç alan",
    "macroF1": 0.32371511356539784
  }
];
// reports/09_tam_veri_alan_deneyleri_raporu.md
export const MEMORY = { available: 6.26, sklearnEstimate: 9.0, diskPeak: 4.78, total: 15.68 };
// reports/11_daha_guclu_modeller_raporu.md (same split, validation)
export const MODELS = [
  {
    "label": "TF-IDF + SGD",
    "macroF1": 0.4099159239626476,
    "fit": 129.75965640000504
  },
  {
    "label": "TF-IDF + LinearSVC",
    "macroF1": 0.376299176683246,
    "fit": 10249.716250054
  },
  {
    "label": "Özet + Hist. Gradient Boosting",
    "macroF1": 0.3129133815019978,
    "fit": 27.164066999999932
  },
  {
    "label": "TF-IDF + Complement NB",
    "macroF1": 0.2795900886657281,
    "fit": 14.643353599999955
  }
];
// reports/12_sgd/rapor.md (loss x alpha, FULL-EXP6 fields)
export const TUNING = [
  {
    "loss": "log_loss",
    "alpha": "1e-5",
    "ref": true,
    "acc": 0.6456333561878642,
    "macroF1": 0.4099159239626476,
    "cRecall": 0.32671656361861373,
    "cToE": 0.4845427920598763,
    "cF1": 0.23229986117538176
  },
  {
    "loss": "log_loss",
    "alpha": "1e-6",
    "ref": false,
    "acc": 0.6149797166038167,
    "macroF1": 0.39211757266946096,
    "cRecall": 0.23234624145785876,
    "cToE": 0.47868532378782946,
    "cF1": 0.2018945284886187
  },
  {
    "loss": "log_loss",
    "alpha": "1e-4",
    "ref": false,
    "acc": 0.6659881727802537,
    "macroF1": 0.3896201403783185,
    "cRecall": 0.3244386592905955,
    "cToE": 0.5805401887406443,
    "cF1": 0.24418319862845947
  },
  {
    "loss": "hinge",
    "alpha": "1e-6",
    "ref": false,
    "acc": 0.6213075648497315,
    "macroF1": 0.3887780632535849,
    "cRecall": 0.29775463716238204,
    "cToE": 0.4770582492678165,
    "cF1": 0.18588115794819707
  },
  {
    "loss": "hinge",
    "alpha": "1e-5",
    "ref": false,
    "acc": 0.6392697977374014,
    "macroF1": 0.3921411681091645,
    "cRecall": 0.35893263911487144,
    "cToE": 0.4594858444516759,
    "cF1": 0.20219981668194317
  },
  {
    "loss": "hinge",
    "alpha": "1e-4",
    "ref": false,
    "acc": 0.6487472860244543,
    "macroF1": 0.36270299152165253,
    "cRecall": 0.43312723722746505,
    "cToE": 0.4835665473478685,
    "cF1": 0.19788878977103777
  }
];
export const ROADMAP = [
  { phase: "Keşif", stages: "01–02", what: "veri inceleme · temizleme ve bölme", who: "İlayda" },
  { phase: "Pilot", stages: "03–06", what: "ilk model · sınıf ağırlığı · tokenizasyon · tam veri", who: "İlayda" },
  { phase: "Altyapı", stages: "07–08", what: "deney protokolü · özellik pilotu", who: "İlayda" },
  { phase: "Deneyler", stages: "09–12", what: "8 alan deneyi · model karşılaştırma · ayar araması", who: "Zeynep (09) · Tuğçe (10–12)" },
  { phase: "Değerlendirme", stages: "13–15", what: "hata analizi · resmî test · makale ve demo", who: "Zeynep" },
];
