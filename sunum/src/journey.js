// Road-map scenes: what we did at each stage, why, and which decision it led to.
import { gsap } from "gsap";
import {
  CLASS, DATA, EMPTY, FIELD_PILOT, MEMORY, MODELS, PILOT, QUESTION, RAW, REPO, ROADMAP, SCALE, TEAM, TEST, TOKENS,
  TUNING, WEIGHTS,
} from "./data.js";
import PAIRS from "./demo_pairs.json";
import { D, dec, el, int, pct, svgRoot, txt } from "./util.js";

const fadeIn = (nodes, o = {}) =>
  gsap.fromTo(nodes, { opacity: 0, y: o.y ?? 8 }, { opacity: 1, y: 0, duration: D(o.d ?? 0.5), stagger: D(o.stagger ?? 0.06), delay: D(o.delay ?? 0), ease: "power2.out" });
const growX = (rects, widths, o = {}) =>
  rects.forEach((r, i) => gsap.fromTo(r, { attr: { width: 0 } }, { attr: { width: Math.max(0.5, widths[i]) }, duration: D(o.d ?? 0.8), delay: D((o.delay ?? 0) + i * (o.stagger ?? 0.06)), ease: "power3.out" }));

/** "KARAR" box at the bottom of a scene: the decision this stage produced. */
function decision(svg, y, text, text2) {
  const g = el("g", {}, svg);
  el("rect", { x: 0, y, width: 712, height: text2 ? 70 : 52, rx: 4, fill: "rgba(240,164,58,0.06)", stroke: "#f0a43a", "stroke-opacity": 0.5 }, g);
  txt(g, 18, y + 31, "KARAR", { class: "t-sm", style: "fill:#f0a43a;letter-spacing:.16em" });
  txt(g, 92, y + 32, text, { class: "t-body", style: "fill:#ece9e4" });
  if (text2) txt(g, 92, y + 54, text2, { class: "t-body" });
  return g;
}
/** One labelled horizontal bar; returns parts for animation. */
function hbar(svg, { x, y, label, v, w, color = "#c9c5bf", op = 0.8, text, lx = 0, h = 14 }) {
  const g = el("g", {}, svg);
  if (label) txt(g, lx, y + h - 2, label, { class: "t-lbl" });
  const r = el("rect", { x, y, width: w, height: h, fill: color, opacity: op }, g);
  txt(g, x + w + 8, y + h - 2, text ?? String(v), { class: "t-sm", style: "fill:#c9c5bf" });
  return { g, r, w };
}

/* Goals: four research questions */
export const goals = {
  id: "sorular", kicker: "Hedef",
  title: "Dört soruyla başladık",
  line: "Asıl merakımız: ürün adının ötesindeki bilgiler (marka, açıklama, özellikler) modele yardım eder mi?",
  build(div) {
    const svg = svgRoot(div);
    const qs = [
      ["RQ1", "Ek ürün bilgileri sınıflandırmayı iyileştiriyor mu?", "cevap: aşama 10 ve 14"],
      ["RQ2", "Marka, açıklama ve özelliklerden hangisi daha çok katkı sağlıyor?", "cevap: aşama 10 ve 13"],
      ["RQ3", "Ek bilgiler “tamamlayıcı → tam eşleşme” karışıklığını azaltıyor mu?", "cevap: aşama 13 ve 14"],
      ["RQ4", "Farklı algoritmalar fark yaratıyor mu?", "cevap: aşama 11 ve 12"],
    ];
    this.rows = qs.map(([k, q, a], i) => {
      const y = 30 + i * 118;
      const g = el("g", {}, svg);
      el("line", { x1: 0, y1: y, x2: 712, y2: y, stroke: "rgba(236,233,228,0.1)" }, g);
      txt(g, 0, y + 44, k, { class: "t-mid", style: "fill:#f0a43a;font-size:24px" });
      txt(g, 90, y + 40, q, { class: "t-head", style: "font-size:16px" });
      txt(g, 90, y + 66, a, { class: "t-sm" });
      return g;
    });
    this.note = txt(svg, 0, 540, "Ana alan deneylerinden önce protokolü yazdık (aşama 07).", { class: "t-sm" });
  },
  enter() { fadeIn([...this.rows, this.note], { stagger: 0.12 }); },
};

/* Road map: five phases, fifteen stages */
export const roadmap = {
  id: "yolharitasi", kicker: "Yol haritası",
  title: "15 aşama, 5 dönem",
  line: "Her aşama bir soruyu cevapladı ve bir sonraki adımın kararını verdi. Sunum bu sırayı izliyor.",
  build(div) {
    const svg = svgRoot(div);
    el("line", { x1: 14, y1: 40, x2: 14, y2: 40 + 4 * 116, stroke: "rgba(236,233,228,0.18)" }, svg);
    this.prog = el("line", { x1: 14, y1: 40, x2: 14, y2: 40, stroke: "#f0a43a", "stroke-width": 2 }, svg);
    this.rows = ROADMAP.map((p, i) => {
      const y = 40 + i * 116;
      const g = el("g", {}, svg);
      el("circle", { cx: 14, cy: y, r: 6, fill: "#0e0f11", stroke: "#f0a43a", "stroke-width": 2 }, g);
      txt(g, 44, y + 6, p.stages, { class: "t-val", style: "fill:#f0a43a" });
      txt(g, 120, y + 6, p.phase, { class: "t-head", style: "font-size:18px;font-family:var(--head)" });
      txt(g, 120, y + 32, p.what, { class: "t-body" });
      txt(g, 120, y + 54, p.who, { class: "t-sm" });
      return g;
    });
  },
  enter() {
    gsap.fromTo(this.prog, { attr: { y2: 40 } }, { attr: { y2: 40 + 4 * 116 }, duration: D(1.6), ease: "power1.inOut" });
    fadeIn(this.rows, { stagger: 0.3 });
  },
};

/* 01 — data inspection */
export const inspect = {
  id: "veri", kicker: "Aşama 01 · Veri inceleme", stages: [1],
  title: "Önce veriyi tanıdık",
  line: "Sınıflar çok dengesiz, ürün alanlarının bir kısmı boş. İki bulgu da sonraki kararları belirledi.",
  build(div) {
    const svg = svgRoot(div);
    this.head = [
      txt(svg, 0, 16, `${int(RAW.exampleRows)} eşleşme (tüm pazarlar)  →  ABD pazarı, büyük sürüm`, { class: "t-sm" }),
      txt(svg, 0, 50, `${int(DATA.pairs)} eşleşme · ${int(DATA.queries)} sorgu · ${int(DATA.products)} ürün`, { class: "t-val", style: "font-size:16px" }),
    ];
    const X = 0, W = 712, y = 86, colX = [0, 180, 360, 540];
    let x = X;
    this.rects = []; this.widths = []; this.labels = [];
    ["E", "S", "I", "C"].forEach((k, i) => {
      const w = (DATA.classes[k] / DATA.pairs) * W;
      this.rects.push(el("rect", { x, y, width: w, height: 30, fill: CLASS[k].color, opacity: 0.9 }, svg));
      this.widths.push(w);
      const g = el("g", {}, svg);
      el("path", { d: `M${x + w / 2} ${y + 34} V${y + 46} H${colX[i] + 4} V${y + 56}`, class: "leader" }, g);
      txt(g, colX[i], y + 74, `${k} · ${CLASS[k].name}`, { class: "t-lbl", style: `fill:${CLASS[k].color}` });
      txt(g, colX[i], y + 96, pct(DATA.classes[k] / DATA.pairs), { class: "t-val" });
      this.labels.push(g); x += w;
    });
    txt(svg, 0, 250, "BOŞ ALAN ORANI · DOĞRULAMA SETİ", { class: "t-sm" });
    this.empty = [["marka", EMPTY.brand], ["açıklama", EMPTY.desc], ["özellik maddeleri", EMPTY.bullet]]
      .map(([l, v], i) => hbar(svg, { x: 170, y: 270 + i * 36, label: l, v, w: v * 500, text: pct(v), color: "#7a7f88" }));
    this.dec = decision(svg, 420, "Ana ölçüt Macro-F1: dört sınıfı eşit sayar, nadir C kaybolmaz.",
      "Boş alanlar için modele ayrıca “alan dolu mu?” bilgisi verildi.");
  },
  enter() {
    fadeIn(this.head);
    growX(this.rects, this.widths, { stagger: 0.15, delay: 0.2 });
    fadeIn(this.labels, { delay: 0.7, stagger: 0.1 });
    fadeIn(this.empty.map((b) => b.g), { delay: 1.0 });
    growX(this.empty.map((b) => b.r), this.empty.map((b) => b.w), { delay: 1.1 });
    fadeIn([this.dec], { delay: 1.7 });
  },
};

/* 02 — cleaning and leak-free split */
export const split = {
  id: "bolme", kicker: "Aşama 02 · Hazırlama", stages: [2],
  title: "Eğitim ve doğrulamada ortak sorgu yok",
  line: "Model ve ayar seçiminde test puanlarını kullanmadık. Son karşılaştırmayı 14. aşamada yaptık.",
  build(div) {
    const svg = svgRoot(div);
    txt(svg, 0, 16, "SORGU GRUBU · YAZIMI FARKLI AMA AYNI SORGU", { class: "t-sm" });
    const qs = ["iPhone 13 Case", "iphone 13  case", "IPHONE 13 CASE"];
    this.qs = qs.map((q, i) => {
      const g = el("g", {}, svg);
      el("rect", { x: 0, y: 34 + i * 46, width: 210, height: 34, rx: 4, fill: "none", stroke: "rgba(236,233,228,0.2)" }, g);
      txt(g, 14, 56 + i * 46, q, { class: "t-val", style: "white-space:pre" }).setAttribute("xml:space", "preserve");
      el("path", { d: `M214 ${51 + i * 46} C250 ${51 + i * 46}, 250 97, 290 97`, class: "leader" }, g);
      return g;
    });
    this.grp = el("g", {}, svg);
    el("rect", { x: 292, y: 76, width: 230, height: 42, rx: 4, fill: "rgba(240,164,58,0.08)", stroke: "#f0a43a" }, this.grp);
    txt(this.grp, 306, 102, "iphone 13 case", { class: "t-val", style: "fill:#f0a43a" });
    txt(this.grp, 292, 140, "normalize → tek grup", { class: "t-sm" });
    el("path", { d: "M526 97 H560", class: "leader" }, this.grp);
    txt(this.grp, 568, 92, "eğitim ya da", { class: "t-lbl" });
    txt(this.grp, 568, 110, "doğrulama", { class: "t-lbl" });

    const sp = DATA.splits, total = DATA.pairs, W = 712, y = 220, colX = [0, 240, 480];
    const parts = [
      { n: sp.train.rows, q: sp.train.queries, label: "eğitim", color: "#c9c5bf", op: 0.55 },
      { n: sp.validation.rows, q: sp.validation.queries, label: "doğrulama · model seçimi", color: "#c9c5bf", op: 0.85 },
      { n: sp.test.rows, q: sp.test.queries, label: "resmî test", color: "#f0a43a", op: 0.85 },
    ];
    txt(svg, 0, y - 16, "BÖLÜMLER", { class: "t-sm" });
    let x = 0;
    this.rects = []; this.widths = []; this.labels = [];
    parts.forEach((p, i) => {
      const w = (p.n / total) * W;
      this.rects.push(el("rect", { x, y, width: w, height: 30, fill: p.color, opacity: p.op }, svg));
      this.widths.push(w);
      const g = el("g", {}, svg);
      el("path", { d: `M${x + w / 2} ${y + 34} V${y + 46} H${colX[i] + 4} V${y + 56}`, class: "leader" }, g);
      txt(g, colX[i], y + 74, p.label, { class: "t-lbl", style: i === 2 ? "fill:#f0a43a" : "" });
      txt(g, colX[i], y + 96, `${int(p.n)} eşleşme`, { class: "t-val" });
      txt(g, colX[i], y + 116, `${int(p.q)} sorgu`, { class: "t-sm" });
      this.labels.push(g); x += w;
    });
    this.dec = decision(svg, 420, "Doğrulama için resmî eğitim gruplarının yaklaşık %10’unu ayırdık.",
      "Açıklama ve özelliklerdeki HTML etiketleri temizlendi.");
  },
  enter() {
    fadeIn(this.qs, { stagger: 0.15 });
    fadeIn([this.grp], { delay: 0.6 });
    growX(this.rects, this.widths, { delay: 0.9, stagger: 0.15 });
    fadeIn(this.labels, { delay: 1.3, stagger: 0.1 });
    fadeIn([this.dec], { delay: 1.8 });
  },
};

/* 03 — first pilot: accuracy is misleading */
export const baseline = {
  id: "pilot", kicker: "Aşama 03 · İlk model", stages: [3],
  title: "%69 doğruluk nasıl yanıltır?",
  line: "3.073 tamamlayıcıdan hep E diyen kural 0, ilk SGD modeli 17 tane buldu. Macro-F1 dört sınıfın F1 puanına eşit ağırlık verir.",
  build(div) {
    const svg = svgRoot(div);
    this.head = txt(svg, 0, 16, `PİLOT · ${int(PILOT.groups)} SORGU GRUBU · ${int(PILOT.rows)} EĞİTİM SATIRI · DOĞRULAMA SETİNDE ÖLÇÜLDÜ`, { class: "t-sm" });
    const legend = el("g", {}, svg);
    el("rect", { x: 0, y: 34, width: 12, height: 12, fill: "#7a7f88" }, legend);
    txt(legend, 20, 45, "hep “E” diyen sistem (dummy)", { class: "t-lbl" });
    el("rect", { x: 290, y: 34, width: 12, height: 12, fill: "#ece9e4" }, legend);
    txt(legend, 310, 45, "TF-IDF + SGD (ağırlıksız)", { class: "t-lbl" });
    this.legend = legend;
    const metrics = [
      ["Doğruluk", PILOT.dummy.acc, PILOT.sgd.acc, (v) => pct(v)],
      ["Macro-F1", PILOT.dummy.macroF1, PILOT.sgd.macroF1, (v) => dec(v, 3)],
      ["C'yi bulma oranı (recall)", PILOT.dummy.cRecall, PILOT.sgd.cRecall, (v) => pct(v, 2)],
    ];
    this.bars = [];
    this.groups = metrics.map(([l, a, b, f], i) => {
      const y = 86 + i * 96;
      const g = el("g", {}, svg);
      txt(g, 0, y + 10, l, { class: "t-head" });
      const b1 = hbar(g, { x: 0, y: y + 24, v: a, w: a * 560, text: f(a), color: "#7a7f88", op: 1 });
      const b2 = hbar(g, { x: 0, y: y + 46, v: b, w: b * 560, text: f(b), color: "#ece9e4", op: 0.9 });
      this.bars.push(b1, b2);
      return g;
    });
    this.note = txt(svg, 0, 392, `SGD bile tamamlayıcıların ${pct(PILOT.sgd.cToE)}'ini “tam eşleşme” sandı`, { class: "t-lbl", style: "fill:#f0a43a" });
    this.dec = decision(svg, 420, "Doğruluk yanıltıcı: model Macro-F1 ile seçilecek, C sınıfı ayrıca izlenecek.");
  },
  enter() {
    fadeIn([this.head, this.legend, ...this.groups], { stagger: 0.1 });
    growX(this.bars.map((b) => b.r), this.bars.map((b) => b.w), { delay: 0.3, stagger: 0.1 });
    fadeIn([this.note, this.dec], { delay: 1.3, stagger: 0.3 });
  },
};

/* 04–05 — class weights and tokenization */
export const tuneSmall = {
  id: "agirlik", kicker: "Aşama 04–05 · Pilot ayarları", stages: [4, 5],
  title: "İki küçük ayar, iki karar",
  line: "Nadir sınıfların hatalarına daha çok ağırlık verdik. Bulduğumuz tamamlayıcı sayısı 17’den 226’ya çıktı.",
  build(div) {
    const svg = svgRoot(div);
    txt(svg, 0, 16, "04 · SINIF AĞIRLIĞI  (ağırlıksız → dengeli)", { class: "t-sm", style: "fill:#f0a43a" });
    const N = WEIGHTS.none, B = WEIGHTS.balanced;
    const rows = [
      ["Macro-F1", dec(N.macroF1, 3), dec(B.macroF1, 3), "↑"],
      ["C'yi bulma oranı", pct(N.cRecall, 2), pct(B.cRecall, 2), "↑"],
      ["C → E hatası", pct(N.cToE), pct(B.cToE), "↓"],
      ["Doğruluk", pct(N.acc), pct(B.acc), "↓"],
    ];
    this.rows = rows.map(([l, a, b, s], i) => {
      const y = 50 + i * 40;
      const g = el("g", {}, svg);
      txt(g, 0, y, l, { class: "t-lbl" });
      txt(g, 300, y, a, { class: "t-val", "text-anchor": "end", style: "fill:#9a968f" });
      txt(g, 330, y, "→", { class: "t-val", style: "fill:#5f5c57" });
      txt(g, 450, y, b, { class: "t-val", "text-anchor": "end", style: "fill:#ece9e4" });
      txt(g, 470, y, s, { class: "t-val", style: `fill:${i < 3 ? "#4fc3a1" : "#9a968f"}` });
      el("line", { x1: 0, y1: y + 14, x2: 712, y2: y + 14, stroke: "rgba(236,233,228,0.06)" }, g);
      return g;
    });
    txt(svg, 0, 236, "05 · KELİME BÖLME KURALI", { class: "t-sm", style: "fill:#f0a43a" });
    const tk = [
      ["A · en az iki karakter", TOKENS.A],
      ["B · tek harf ve rakamlar dahil", TOKENS.B],
    ];
    this.tok = tk.map(([l, t], i) => {
      const y = 270 + i * 40;
      const g = el("g", {}, svg);
      txt(g, 0, y, l, { class: "t-lbl" });
      txt(g, 330, y, `Macro-F1 ${dec(t.macroF1, 4)}`, { class: "t-val" });
      txt(g, 530, y, `C F1 ${dec(t.cF1, 4)}`, { class: "t-val" });
      return g;
    });
    this.dec = decision(svg, 420, "Pilot ağırlıkları  C 1 → 11,58   E 1 → 0,36   •   C, E’nin 32 katı.",
      "B ile Macro-F1 +0,003, C F1 düştü. A ile devam ettik.");
  },
  enter() { fadeIn([...this.rows, ...this.tok], { stagger: 0.09 }); fadeIn([this.dec], { delay: 1.1 }); },
};

/* 06 — pilot vs full training data */
export const scale = {
  id: "tamveri", kicker: "Aşama 06 · Tam veri", stages: [6],
  title: "Veriyi 13,5 kat büyüttük",
  line: "Aynı 3.073 tamamlayıcının önce 226’sını, tam eğitimden sonra 986’sını bulduk.",
  build(div) {
    const svg = svgRoot(div);
    const P = SCALE.pilot, F = SCALE.full;
    const rows = [
      ["eğitim satırı", P.rows, F.rows, int],
      ["eğitimdeki C örneği", P.cTrain, F.cTrain, int],
      ["Macro-F1 (doğrulama)", P.macroF1, F.macroF1, (v) => dec(v, 3)],
      ["C'yi bulma oranı", P.cRecall, F.cRecall, (v) => pct(v)],
    ];
    const legend = el("g", {}, svg);
    el("rect", { x: 0, y: 4, width: 12, height: 12, fill: "#7a7f88" }, legend);
    txt(legend, 20, 15, "pilot", { class: "t-lbl" });
    el("rect", { x: 100, y: 4, width: 12, height: 12, fill: "#f0a43a" }, legend);
    txt(legend, 120, 15, "tam eğitim verisi", { class: "t-lbl" });
    this.legend = legend;
    this.bars = [];
    this.groups = rows.map(([l, a, b, f], i) => {
      const y = 50 + i * 88;
      const g = el("g", {}, svg);
      txt(g, 0, y + 10, l, { class: "t-head" });
      const m = Math.max(a, b);
      this.bars.push(hbar(g, { x: 0, y: y + 22, v: a, w: (a / m) * 540, text: f(a), color: "#7a7f88", op: 1 }));
      this.bars.push(hbar(g, { x: 0, y: y + 42, v: b, w: (b / m) * 540, text: f(b), color: "#f0a43a", op: 0.9 }));
      return g;
    });
    this.dec = decision(svg, 420, "Sırada ek ürün bilgileri var. Önce pilot, sonra tam eğitim.");
  },
  enter() {
    fadeIn([this.legend, ...this.groups], { stagger: 0.1 });
    growX(this.bars.map((b) => b.r), this.bars.map((b) => b.w), { delay: 0.3, stagger: 0.1 });
    fadeIn([this.dec], { delay: 1.4 });
  },
};

/* 07–08 — protocol and feature pilot */
export const protocol = {
  id: "protokol", kicker: "Aşama 07–08 · Altyapı", stages: [7, 8],
  title: "Önce kurallar, sonra deneyler",
  line: "7. aşamada ana deneyleri planladık. 8. aşamada beş seçeneği küçük bir eğitim grubunda sınadık. Sorgu ve başlık her deneyde var.",
  build(div) {
    const svg = svgRoot(div);
    txt(svg, 0, 16, "07 · DENEY MATRİSİ (2 × 2 × 2)", { class: "t-sm", style: "fill:#f0a43a" });
    const combos = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
    this.cells = combos.map(([b, d, u], i) => {
      const x = (i % 4) * 78, y = 34 + Math.floor(i / 4) * 92;
      const g = el("g", {}, svg);
      el("rect", { x, y, width: 70, height: 82, rx: 4, fill: "rgba(236,233,228,0.03)", stroke: "rgba(236,233,228,0.16)" }, g);
      txt(g, x + 10, y + 20, `EXP${i + 1}`, { class: "t-sm", style: "fill:#ece9e4" });
      [["M", b], ["A", d], ["Ö", u]].forEach(([l, on], k) =>
        txt(g, x + 10 + k * 18, y + 52, l, { class: "t-val", style: on ? "fill:#f0a43a" : "fill:#3c3a37" }));
      txt(g, x + 10, y + 72, "ad + …", { class: "t-sm" });
      return g;
    });
    this.legend = txt(svg, 0, 236, "M marka · A açıklama · Ö özellikler", { class: "t-sm" });

    const X = 360;
    txt(svg, X, 16, "08 · ÖZELLİK PİLOTU · MACRO-F1", { class: "t-sm", style: "fill:#f0a43a" });
    const lo = 0.315, hi = 0.335, BW = 230;
    this.pil = FIELD_PILOT.map((p, i) => hbar(svg, {
      x: X + 110, lx: X, y: 40 + i * 34, label: p.label, v: p.macroF1, w: ((p.macroF1 - lo) / (hi - lo)) * BW,
      text: dec(p.macroF1, 4), color: i === 0 ? "#7a7f88" : "#c9c5bf",
    }));
    this.axisNote = txt(svg, X, 222, "Eksen 0,315’ten başlar", { class: "t-sm" });
    this.check = txt(svg, 0, 300, "Altyapı testi: eski referansın 140.016 tahmini 0 farkla yeniden üretildi.", { class: "t-lbl", style: "fill:#4fc3a1" });
    this.dec = decision(svg, 420, "Pilottaki farklar küçük ve kararsız: hüküm vermek yerine",
      "sekiz koşulun hepsi tam veride çalıştırılacak.");
  },
  enter() {
    fadeIn([...this.cells, this.legend], { stagger: 0.05 });
    fadeIn(this.pil.map((b) => b.g), { delay: 0.4 });
    growX(this.pil.map((b) => b.r), this.pil.map((b) => b.w), { delay: 0.5 });
    fadeIn([this.axisNote, this.check, this.dec], { delay: 1.2, stagger: 0.25 });
  },
};

/* 09 — the memory wall */
export const memory = {
  id: "bellek", kicker: "Aşama 09 · Tam veri deneyleri", stages: [9],
  title: "Bellek duvarı",
  line: "Doğrudan yöntem için yaklaşık 9 GiB gerektiğini tahmin ettik. Başlangıçta 6,26 GiB boş RAM vardı.",
  build(div) {
    const svg = svgRoot(div);
    const X0 = 12, W = 630, max = 10, x = (v) => X0 + (v / max) * W;
    txt(svg, 0, 16, "ÖZELLİK MADDELERİ SÖZLÜĞÜNÜ ÖĞRENMEK İÇİN GEREKEN BELLEK", { class: "t-sm" });
    const rows = [
      ["doğrudan scikit-learn (ölçümden tahmin)", MEMORY.sklearnEstimate, "#c0392b", `≈ ${dec(MEMORY.sklearnEstimate, 0)} GiB`],
      ["disk tabanlı yöntemimiz (ölçülen tepe)", MEMORY.diskPeak, "#4fc3a1", `${dec(MEMORY.diskPeak, 2)} GiB`],
    ];
    this.bars = rows.map(([l, v, c, t], i) => {
      const y = 60 + i * 90;
      const g = el("g", {}, svg);
      txt(g, 0, y, l, { class: "t-head" });
      const r = el("rect", { x: X0, y: y + 14, width: x(v), height: 26, fill: c, opacity: 0.75 }, g);
      txt(g, x(v) + 10, y + 33, t, { class: "t-val" });
      return { g, r, w: x(v) };
    });
    const xa = x(MEMORY.available);
    this.ramMarker = el("g", {}, svg);
    el("line", { x1: xa, y1: 36, x2: xa, y2: 250, stroke: "#f0a43a", "stroke-dasharray": "4 4" }, this.ramMarker);
    txt(this.ramMarker, xa + 6, 262, `kullanılabilir RAM ≈ ${dec(MEMORY.available, 1)} GiB`, { class: "t-sm", style: "fill:#f0a43a" });
    el("line", { x1: X0, y1: 280, x2: W, y2: 280, class: "axis" }, svg);
    for (let v = 0; v <= max; v += 2) txt(svg, x(v), 298, `${v}`, { class: "t-sm", "text-anchor": "middle" });
    txt(svg, X0 + W + 22, 298, "GiB", { class: "t-sm" });
    this.how = [
      txt(svg, 0, 340, "Terimleri diskte saydık ve birleştirdik. Ardından IDF hesapladık.", { class: "t-lbl" }),
      txt(svg, 0, 366, "Kontrol örneklerinde sözlük ve IDF değerleri aynı çıktı.", { class: "t-lbl", style: "fill:#4fc3a1" }),
    ];
    this.dec = decision(svg, 420, "Sayım işlemini diske taşıdık. Böylece",
      "sekiz alan deneyi aynı bilgisayarda tam veride çalıştırılabildi.");
  },
  enter() {
    fadeIn(this.bars.map((b) => b.g), { stagger: 0.2 });
    growX(this.bars.map((b) => b.r), this.bars.map((b) => b.w), { delay: 0.2, stagger: 0.5, d: 1.1 });
    fadeIn([this.ramMarker], { delay: 0.6 });
    fadeIn([...this.how, this.dec], { delay: 1.6, stagger: 0.25 });
  },
};

/* 11–12 — stronger models and the SGD search */
export const models = {
  id: "modeller", kicker: "Aşama 11–12 · Model ve ayar", stages: [11, 12],
  title: "Üç alternatif de SGD’nin gerisinde kaldı",
  line: "Doğrulamada dört modeli ve altı SGD ayarını karşılaştırdık. Seçilen ayar 17 turda tamamlandı. Hinge (10⁻⁶) ise 30 turda yakınsamadı.",
  build(div) {
    const svg = svgRoot(div);
    txt(svg, 0, 16, "11 · ALGORİTMALAR · MACRO-F1 (DOĞRULAMA) · EĞİTİM SÜRESİ", { class: "t-sm", style: "fill:#f0a43a" });
    this.m = MODELS.map((m, i) => {
      const b = hbar(svg, {
        x: 260, lx: 0, y: 36 + i * 34, label: m.label, v: m.macroF1, w: (m.macroF1 / 0.45) * 280, text: dec(m.macroF1, 3),
        color: i === 0 ? "#f0a43a" : "#c9c5bf", op: i === 0 ? 0.95 : 0.45,
      });
      const s = m.fit >= 3600 ? `${int(Math.round(m.fit))} sn` : `${int(Math.round(m.fit))} sn`;
      txt(b.g, 712, 36 + i * 34 + 12, s, { class: "t-sm", "text-anchor": "end" });
      return b;
    });
    const Y = 200;
    txt(svg, 0, Y, "12 · SGD AYAR ARAMASI · MACRO-F1", { class: "t-sm", style: "fill:#f0a43a" });
    const alphas = ["1e-6", "1e-5", "1e-4"], losses = ["log_loss", "hinge"];
    alphas.forEach((a, j) => txt(svg, 160 + j * 150 + 65, Y + 30, `α = ${a}`, { class: "t-sm", "text-anchor": "middle" }));
    this.cells = [];
    losses.forEach((l, i) => {
      txt(svg, 0, Y + 72 + i * 64, l, { class: "t-lbl" });
      alphas.forEach((a, j) => {
        const t = TUNING.find((u) => u.loss === l && u.alpha === a);
        const g = el("g", {}, svg);
        const x = 160 + j * 150, y = Y + 44 + i * 64;
        el("rect", { x, y, width: 130, height: 52, rx: 4, fill: "#f0a43a", opacity: 0.08 + ((t.macroF1 - 0.36) / 0.05) * 0.5 }, g);
        if (t.ref) el("rect", { x, y, width: 130, height: 52, rx: 4, fill: "none", stroke: "#ece9e4" }, g);
        txt(g, x + 65, y + 32, dec(t.macroF1, 3), { class: "t-val", "text-anchor": "middle" });
        this.cells.push(g);
      });
    });
    const hi = TUNING.find((u) => u.loss === "log_loss" && u.alpha === "1e-4");
    this.note = txt(svg, 0, 392, `α = 1e-4: doğruluk ${pct(hi.acc)} ama Macro-F1 ${dec(hi.macroF1, 3)} ve C → E ${pct(hi.cToE)}`, { class: "t-sm" });
    this.dec = decision(svg, 420, "Seçilen model FULL-EXP6: TF-IDF + SGD (log-loss, α = 1e-5),",
      "Sorgu + başlık + marka + kısa özellikler. Macro-F1 0,4099.");
  },
  enter() {
    fadeIn(this.m.map((b) => b.g), { stagger: 0.08 });
    growX(this.m.map((b) => b.r), this.m.map((b) => b.w), { delay: 0.2, stagger: 0.08 });
    fadeIn(this.cells, { delay: 0.8, stagger: 0.06, y: 0 });
    fadeIn([this.note, this.dec], { delay: 1.4, stagger: 0.25 });
  },
};

/* 15 — deliverables: live demo + paper */
export const demo = {
  id: "demo", kicker: "Aşama 15 · Çıktılar", stages: [15],
  title: "Makale ve canlı demo",
  line: "EXP6 burada C, EXP1 ise E diyor. Bu yüzdeler kalibre edilmiş güven ölçüleri değildir. Canlı uygulama ayrıca hangi kelimelerin skoru artırıp azalttığını gösteriyor.",
  build(div) {
    const svg = svgRoot(div);
    div.insertAdjacentHTML("beforeend", '<a class="live" target="_blank" rel="noopener" href="http://127.0.0.1:8501/">Canlı demoyu aç ↗</a><span class="local">Yerel sunucu açıkken çalışır</span>');
    const p = PAIRS.protector;
    const card = el("g", {}, svg);
    el("rect", { x: 0, y: 0, width: 712, height: 330, rx: 8, fill: "rgba(236,233,228,0.03)", stroke: "rgba(236,233,228,0.14)" }, card);
    txt(card, 24, 32, "ÖNCEDEN HESAPLANMIŞ ÖRNEK", { class: "t-sm" });
    txt(card, 24, 64, "müşterinin aradığı", { class: "t-sm" });
    txt(card, 24, 86, p.query, { class: "t-val" });
    txt(card, 24, 118, "gösterilen ürün", { class: "t-sm" });
    txt(card, 24, 140, p.title, { class: "t-val" });
    const l = p.exp6.label;
    el("rect", { x: 24, y: 166, width: 190, height: 40, rx: 6, fill: CLASS[l].color }, card);
    txt(card, 40, 192, `${l} · ${CLASS[l].name}`, { class: "t-val", style: "fill:#0e0f11" });
    txt(card, 232, 192, `EXP1 (sorgu + başlık) → ${p.exp1.label} · ${CLASS[p.exp1.label].name}`, { class: "t-sm" });
    this.card = card;
    this.bars = ["C", "E", "I", "S"].map((k, i) => hbar(svg, {
      x: 150, lx: 24, y: 228 + i * 24, label: `${k} ${CLASS[k].name}`, v: p.exp6.probabilities[k],
      w: p.exp6.probabilities[k] * 420, text: pct(p.exp6.probabilities[k], 0), color: CLASS[k].color, op: 0.9, h: 12,
    }));
    const items = [
      ["Akademik makale", "dört araştırma sorusu, yöntem, sonuçlar ve sınırlar · reports/15"],
      ["Canlı demo", "140.016 doğrulama örneğinde arşivle 0 fark · app/"],
      ["Tekrar üretilebilir arşiv", "Deney betikleri, ayarlar ve tahminler proje deposunda."],
    ];
    this.items = items.map(([h, b], i) => {
      const g = el("g", {}, svg);
      txt(g, 0, 376 + i * 62, h, { class: "t-head" });
      txt(g, 0, 400 + i * 62, b, { class: "t-body" });
      return g;
    });
  },
  enter() {
    fadeIn([this.card]);
    fadeIn(this.bars.map((b) => b.g), { delay: 0.3 });
    growX(this.bars.map((b) => b.r), this.bars.map((b) => b.w), { delay: 0.4 });
    fadeIn(this.items, { delay: 1.0, stagger: 0.15 });
  },
};

/* Closing — the four questions answered, then the main question */
export const closing = {
  id: "kapanis", kicker: "Cevap",
  pre: QUESTION,
  title: "Ek bilgiler yardımcı oldu, ama tamamlayıcıları ayırmak hâlâ zor.",
  line: "Dört sınıfın ortalaması yükseldi, toplam doğruluk düştü. Testte 10.922 tamamlayıcının 3.121’ini bulduk, 5.741’ini tam eşleşme sandık.",
  build(div) {
    const svg = svgRoot(div);
    const d = TEST.diff;
    const ans = [
      ["RQ1", `Evet, küçük ama anlamlı: test Macro-F1 +${dec(d.macroF1[0] * 100, 2)} puan [${dec(d.macroF1[1] * 100, 2)}; ${dec(d.macroF1[2] * 100, 2)}]`],
      ["RQ2", "Özellik maddeleri en tutarlı katkı; açıklama C → E hatasını artırdı"],
      ["RQ3", `Azaltıyor ama sınırlı: C → E −${dec(-d.cToE[0] * 100, 1)} puan, hâlâ ${pct(TEST.exp6.cToE)}`],
      ["RQ4", "Hayır: LinearSVC, Naive Bayes ve boosting SGD'yi geçemedi"],
    ];
    txt(svg, 0, 16, "DÖRT SORUNUN CEVABI", { class: "t-sm", style: "fill:#f0a43a" });
    this.ans = ans.map(([k, a], i) => {
      const g = el("g", {}, svg);
      txt(g, 0, 56 + i * 50, k, { class: "t-val", style: "fill:#f0a43a" });
      txt(g, 60, 56 + i * 50, a, { class: "t-body", style: "fill:#ece9e4" });
      return g;
    });
    el("line", { x1: 0, y1: 270, x2: 712, y2: 270, stroke: "rgba(236,233,228,0.12)" }, svg);
    this.team = TEAM.map((n, i) => txt(svg, i * 230, 320, n, { class: "t-head", style: "font-size:21px;font-family:var(--head)" }));
    this.repo = txt(svg, 0, 360, REPO, { class: "t-lbl" });
    this.q = txt(svg, 0, 470, "Sorular?", { class: "t-head", style: "font-size:44px;font-family:var(--head);fill:#f0a43a" });
  },
  enter() {
    fadeIn(this.ans, { stagger: 0.2 });
    fadeIn(this.team, { delay: 0.9, stagger: 0.12 });
    fadeIn([this.repo, this.q], { delay: 1.4, stagger: 0.2 });
  },
};
