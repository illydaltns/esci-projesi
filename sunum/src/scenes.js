import { gsap } from "gsap";
import {
  PILOT, WEIGHTS, CLASS, CUE, DATA, EXPERIMENTS, MODEL, ORDER, QUESTION, SELECTED, TEAM, TEST,
} from "./data.js";
import PAIRS from "./demo_pairs.json";
import { D, RM, dec, el, int, pct, svgRoot, txt } from "./util.js";

const fadeIn = (nodes, o = {}) =>
  gsap.fromTo(nodes, { opacity: 0, y: o.y ?? 8 }, { opacity: 1, y: 0, duration: D(o.d ?? 0.5), stagger: D(o.stagger ?? 0.06), delay: D(o.delay ?? 0), ease: "power2.out" });
const growX = (rects, widths, o = {}) =>
  rects.forEach((r, i) => gsap.fromTo(r, { attr: { width: 0 } }, { attr: { width: widths[i] }, duration: D(o.d ?? 0.8), delay: D((o.delay ?? 0) + i * (o.stagger ?? 0.06)), ease: "power3.out" }));

// Deterministic pseudo-random numbers, so every run of the deck looks the same.
function rng(seed) { return () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296); }

/* 01 ─ Opening: every dot ≈ 1,000 real query-product pairs, settling into the class proportions */
const opening = {
  id: "acilis", kicker: "Açılış",
  title: "Aradığın şey mi,<br>yanında satılan mı?",
  line: QUESTION + "<br><br>Veri Madenciliği · Amazon ESCI<br>E-ticarette ürün ilgililiği sınıflandırması<br><br>" + TEAM.join("<br>"),
  build(div) {
    const DOTS = 1800, COLS = 60, CELL = 10, X0 = 60, Y0 = 130;
    const per = DATA.pairs / DOTS;
    const order = ["E", "S", "I", "C"];
    let counts = order.map((k) => Math.round(DATA.classes[k] / per));
    counts[0] += DOTS - counts.reduce((a, b) => a + b, 0);
    const r = rng(7);
    this.dots = [];
    let idx = 0;
    order.forEach((k, c) => {
      for (let j = 0; j < counts[c]; j++, idx++) {
        const col = Math.floor(idx / 30), row = idx % 30;
        this.dots.push({ k, sx: 20 + r() * 680, sy: 40 + r() * 440, tx: X0 + col * CELL, ty: Y0 + row * CELL, ph: r() * 6.28 });
      }
    });
    this.blocks = order.map((k, c) => {
      const start = counts.slice(0, c).reduce((a, b) => a + b, 0);
      return { k, x0: X0 + Math.floor(start / 30) * CELL, x1: X0 + Math.ceil((start + counts[c]) / 30) * CELL, n: counts[c] };
    });
    const cv = document.createElement("canvas");
    cv.width = 1440; cv.height = 1200;
    div.appendChild(cv);
    this.ctx = cv.getContext("2d");
    this.ctx.scale(2, 2);
    const svg = svgRoot(div);
    this.svg = svg;
    this.cap = [
      txt(svg, 60, 40, "1 nokta ≈ 1.000 arama–ürün eşleşmesi", { class: "t-sm" }),
      txt(svg, 60, 92, `${int(DATA.pairs)} eşleşme`, { class: "t-mid" }),
    ];
    // block labels in fixed columns under the waffle; elbow leaders keep their left-to-right order
    const colX = [60, 230, 400, 560];
    this.labels = this.blocks.map((b, i) => {
      const g = el("g", {}, svg);
      const cx = (b.x0 + b.x1) / 2;
      el("path", { d: `M${cx} 436 V450 H${colX[i] + 4} V462`, class: "leader" }, g);
      const t = txt(g, colX[i], 482, `${b.k} · ${CLASS[b.k].name}`, { class: "t-lbl" });
      t.style.fill = CLASS[b.k].color;
      txt(g, colX[i], 504, pct(DATA.classes[b.k] / DATA.pairs), { class: "t-val" });
      return { g, t };
    });
    this.p = { v: 1 };
  },
  enter() {
    gsap.fromTo(this.p, { v: 0 }, { v: 1, duration: D(2.6), delay: D(0.3), ease: "power3.inOut" });
    fadeIn(this.cap, { delay: 0.2 });
    fadeIn(this.labels.map((l) => l.g), { delay: D(2.2), stagger: 0.12 });
  },
  tick(t) {
    const c = this.ctx, p = this.p.v;
    c.clearRect(0, 0, 720, 600);
    // oscilloscope grid + sweep
    c.strokeStyle = "rgba(236,233,228,0.05)"; c.lineWidth = 1;
    for (let x = 0; x <= 720; x += 40) { c.beginPath(); c.moveTo(x + 0.5, 0); c.lineTo(x + 0.5, 600); c.stroke(); }
    for (let y = 0; y <= 600; y += 40) { c.beginPath(); c.moveTo(0, y + 0.5); c.lineTo(720, y + 0.5); c.stroke(); }
    const sweep = RM ? -100 : ((t * 140) % 900) - 90;
    const g = c.createLinearGradient(sweep - 80, 0, sweep, 0);
    g.addColorStop(0, "rgba(240,164,58,0)"); g.addColorStop(1, "rgba(240,164,58,0.07)");
    c.fillStyle = g; c.fillRect(sweep - 80, 0, 80, 600);
    const e = p * p * (3 - 2 * p);
    for (const d of this.dots) {
      const wob = RM ? 0 : (1 - e) * 6 * Math.sin(t * 0.8 + d.ph);
      const x = d.sx + (d.tx - d.sx) * e + wob, y = d.sy + (d.ty - d.sy) * e + wob * 0.6;
      const near = Math.max(0, 1 - Math.abs(x - sweep) / 60);
      c.fillStyle = CLASS[d.k].color;
      c.globalAlpha = 0.55 + 0.45 * near;
      c.fillRect(x, y, 6.5, 6.5);
    }
    c.globalAlpha = 1;
  },
};

// Responsive content inside the scaled stage, using the same transition timing as SVG.
function panel(meta, html) {
  return { ...meta,
    build(div) { this.div = div; div.innerHTML = '<section class="sheet">'+html+'</section>'; },
    enter() {
      fadeIn(this.div.querySelectorAll(".sheet > *"), { stagger: 0.14 });
      gsap.fromTo(this.div.querySelectorAll(".meter i"), {scaleX:0}, {scaleX:1, transformOrigin:"left", duration:D(.65), stagger:D(.14), delay:D(.25)});
    }
  };
}

const everyday = panel({
  id:"gunluk", kicker:"Problem", title:"Aynı ürün, farklı ihtiyaç",
  line:"Sorgu, müşterinin arama kutusuna yazdığı metin. Başlık, satıcının ilanda kullandığı ürün adı. Her çifte bir etiket veriyoruz."
}, `<small>ÖRNEK SORGU</small><strong>Kırmızı kablosuz fare</strong>
${["Kırmızı kablosuz fare","Mavi kablosuz fare","Fare altlığı","Tava"].map((t,i)=>{
  const k=ORDER[i];
  return `<div class="pair"><b style="color:${CLASS[k].color}">${k}</b><span>${t}</span><em style="color:${CLASS[k].color}">${CLASS[k].name}</em></div>`;
}).join("")}
<aside>Müşteri “fare altlığı” ararsa aynı altlık bu kez tam eşleşme olur.</aside>`);

const steps = [
  ["Hep E diyen kural", PILOT.dummy], ["İlk SGD · pilot", PILOT.sgd],
  ["Dengeli SGD · pilot", WEIGHTS.balanced], ["Tam eğitim · EXP1", EXPERIMENTS[0]],
  ["Ek bilgiler · EXP6", EXPERIMENTS[5]]
];
export const growth = panel({
  id:"gelisim", kicker:"Doğrulama · 140.016 eşleşme", stages:[3,4,6,10],
  title:"3.073 tamamlayıcı ürünün kaçını bulduk?",
  line:"En büyük artış tam eğitim verisine geçince geldi. Marka ve kısa özellikleri eklediğimizde 18 tamamlayıcı daha bulduk."
}, `<small>İLK MODELDEN SON MODELE GELİŞİM</small>
<div class="grow head"><span>Yöntem</span><span>Doğru C</span><span>Yakalama</span><span>Doğruluk</span><span>Macro-F1</span></div>
${steps.map(([name,m])=>`<div class="grow"><span>${name}</span><b>${int(Math.round(m.cRecall*3073))}</b><span>${pct(m.cRecall,2)}</span><span>${pct(m.acc,2)}</span><span>${dec(m.macroF1,4)}</span>
<div class="meter"><i style="width:${100*m.cRecall}%"></i></div></div>`).join("")}
<small>Çubuklar 0 ile 3.073 arasındaki doğru C sayısını gösterir.</small>
<aside>92.928 → 1.253.047 eğitim örneği &nbsp; · &nbsp; 760 ek doğru</aside>`);

/* 04 ─ Concept: TF-IDF vectors of a real query and title (values from the trained vectorizer) */
const concept = {
  id: "tfidf", kicker: "Temel kavram",
  title: "Kelimeler sayıya dönüşür",
  line: "Nadir kelimeler daha çok ağırlık taşır. Arama ile ürün adının ortak kelimeleri modelin ilk ipucudur.",
  build(div) {
    const svg = svgRoot(div);
    const pair = PAIRS.protector;
    const K = 230, RH = 30, Y0 = 96;
    txt(svg, 20, 30, "ARAMA", { class: "t-sm" });
    txt(svg, 20, 52, pair.query, { class: "t-val" });
    txt(svg, 380, 30, "ÜRÜN ADI", { class: "t-sm" });
    const words = pair.title.split(" "), cut = Math.ceil(words.length / 2);
    txt(svg, 380, 52, words.slice(0, cut).join(" "), { class: "t-val" });
    txt(svg, 380, 76, words.slice(cut).join(" "), { class: "t-val" });
    const shared = new Set(pair.terms.query.map((t) => t[0]).filter((w) => pair.terms.title.some((u) => u[0] === w)));
    const column = (terms, xl, xb, withIdf) => terms.map(([w, v, idf], i) => {
      const y = Y0 + i * RH;
      const g = el("g", {}, svg);
      const on = shared.has(w);
      txt(g, xl, y + 12, w, { class: "t-lbl", style: on ? "fill:#f0a43a" : "" });
      const r = el("rect", { x: xb, y: y + 2, width: v * K, height: 12, fill: on ? "#f0a43a" : "#c9c5bf", opacity: on ? 0.95 : 0.45 }, g);
      txt(g, xb + v * K + 6, y + 13, dec(v, 2), { class: "t-sm" });
      if (withIdf) txt(g, 712, y + 13, `idf ${dec(idf, 1)}`, { class: "t-sm", "text-anchor": "end" });
      return { g, r, w: v * K, y: y + 8, term: w };
    });
    this.q = column(pair.terms.query, 20, 130, false);
    this.t = column(pair.terms.title, 380, 518, true);
    this.links = this.q.filter((r) => shared.has(r.term)).map((r) => {
      const u = this.t.find((x) => x.term === r.term);
      return el("path", { d: `M340 ${r.y} C358 ${r.y}, 358 ${u.y}, 374 ${u.y}`, stroke: "#f0a43a", "stroke-width": 1.4, fill: "none", class: "glow", style: "color:#f0a43a" }, svg);
    });
    const dot = pair.terms.query.reduce((s, [w, v]) => s + v * (pair.terms.title.find((u) => u[0] === w)?.[1] ?? 0), 0);
    this.formula = [
      txt(svg, 20, 520, "ağırlık = (1 + log tf) × idf  ·  her vektörün uzunluğu 1'e ölçeklenir", { class: "t-lbl" }),
      txt(svg, 20, 548, `Metin benzerliği  Σ q·t = ${dec(dot, 3)}   (1 = aynı normalize vektör)`, { class: "t-lbl", style: "fill:#f0a43a" }),
      txt(svg, 20, 576, "değerler eğitilmiş modelin sözlüğünden · ürün adı sözlüğü 50.000 terim", { class: "t-sm" }),
    ];
  },
  enter() {
    const all = [...this.q, ...this.t];
    fadeIn(all.map((r) => r.g), { stagger: 0.04 });
    growX(all.map((r) => r.r), all.map((r) => r.w), { delay: 0.2, stagger: 0.04 });
    this.links.forEach((p, i) => {
      const L = p.getTotalLength();
      gsap.fromTo(p, { strokeDasharray: L, strokeDashoffset: L }, { strokeDashoffset: 0, duration: D(0.7), delay: D(1.2 + i * 0.2) });
    });
    fadeIn(this.formula, { delay: 1.8, stagger: 0.15 });
  },
};

/* 05 ─ Interactive: switch product fields on/off, see the real validation result of that experiment */
const interactive = {
  id: "etkilesim", kicker: "Deney",
  title: "Hangi ürün bilgisi işe yarıyor?",
  line: "1, 2, 3 ile alanları değiştirin. 0 ile EXP1’e, 6 ile EXP6’ya dönün.<br><br>EXP6 ve EXP8 çok yakın. EXP7 doğrulukta (%65,73) ve C F1’de (0,2421) önde.<br><br>Kısa özellikler Macro-F1’e ortalama 0,53 puan ekledi.",
  build(div) {
    this.state = { brand: 1, desc: 0, bullet: 1 };
    const bar = document.createElement("div");
    bar.className = "toggles";
    bar.innerHTML = `<button class="toggle fixed" aria-pressed="true" tabindex="-1">Sorgu + başlık</button>` +
      [["brand", "1", "marka"], ["desc", "2", "açıklama"], ["bullet", "3", "özellikler"]]
        .map(([k, n, l]) => `<button class="toggle" data-k="${k}"><span class="k">${n}</span>${l}</button>`).join("");
    div.appendChild(bar);
    this.buttons = [...bar.querySelectorAll("[data-k]")];
    this.buttons.forEach((b) => (b.onclick = () => this.flip(b.dataset.k)));
    const svg = svgRoot(div);
    txt(svg, 0, 110, "MACRO-F1 · doğrulama", { class: "t-sm" });
    this.big = txt(svg, 0, 180, "", { class: "t-big" });
    txt(svg, 330, 110, "C (TAMAMLAYICI) F1", { class: "t-sm" });
    this.cf1 = txt(svg, 330, 150, "", { class: "t-mid" });
    txt(svg, 530, 110, "DOĞRULUK", { class: "t-sm" });
    this.acc = txt(svg, 530, 150, "", { class: "t-mid" });
    this.idTxt = txt(svg, 330, 180, "", { class: "t-sm" });
    // dot plot of all eight experiments
    const X0 = 30, X1 = 690, lo = 0.395, hi = 0.412, Y = 430;
    this.x = (v) => X0 + ((v - lo) / (hi - lo)) * (X1 - X0);
    el("line", { x1: X0, y1: Y, x2: X1, y2: Y, class: "axis" }, svg);
    for (let v = 0.395; v <= 0.4121; v += 0.005) {
      el("line", { x1: this.x(v), y1: Y, x2: this.x(v), y2: Y + 6, class: "axis" }, svg);
      txt(svg, this.x(v), Y + 24, dec(v, 3), { class: "t-sm", "text-anchor": "middle" });
    }
    txt(svg, X0, 540, "sekiz deney · doğrulama seti 140.016 eşleşme · eksen 0,395'ten başlar", { class: "t-sm" });
    txt(svg, X0, 560, "M marka · A açıklama · Ö özellikler (sorgu ve başlık sabit)", { class: "t-sm" });
    const name = (e) => [e.brand && "M", e.desc && "A", e.bullet && "Ö"].filter(Boolean).join("+") || "EXP1";
    // labels sit in evenly spaced slots (in value order) above the axis; diagonal leaders never cross
    const sorted = [...EXPERIMENTS].sort((a, b) => a.macroF1 - b.macroF1);
    const slot = (i) => X0 + 40 + i * ((X1 - X0 - 80) / (sorted.length - 1));
    this.pts = sorted.map((e, i) => {
      const g = el("g", {}, svg);
      const x = this.x(e.macroF1), sx = slot(i);
      el("path", { d: `M${x} ${Y - 8} V${Y - 30} L${sx} ${Y - 62}`, class: "leader" }, g);
      const c = el("circle", { cx: x, cy: Y, r: 5, fill: "#0e0f11", stroke: "#c9c5bf", "stroke-width": 1.5 }, g);
      const t = txt(g, sx, Y - 70, name(e), { class: "t-lbl", "text-anchor": "middle" });
      if (e.id === SELECTED) txt(g, sx, Y - 92, "seçilen", { class: "t-sm", "text-anchor": "middle", style: "fill:#f0a43a" });
      return { e, g, c, t };
    });
    this.view = { m: 0, c: 0, a: 0 };
  },
  current() {
    const s = this.state;
    return EXPERIMENTS.find((e) => e.brand === s.brand && e.desc === s.desc && e.bullet === s.bullet);
  },
  flip(k) { this.state[k] = this.state[k] ? 0 : 1; this.update(); },
  key(k) { if (k === "0" || k === "6") { const on = Number(k === "6"); this.state = {brand:on, desc:0, bullet:on}; this.update(); return; } const m = { 1: "brand", 2: "desc", 3: "bullet" }[k]; if (m) this.flip(m); },
  update(first = false) {
    const e = this.current();
    this.buttons.forEach((b) => b.setAttribute("aria-pressed", String(Boolean(this.state[b.dataset.k]))));
    gsap.to(this.view, {
      m: e.macroF1, c: e.cF1, a: e.acc, duration: D(first ? 1.0 : 0.5), ease: "power2.out",
      onUpdate: () => {
        this.big.textContent = dec(this.view.m, 4);
        this.cf1.textContent = dec(this.view.c, 4);
        this.acc.textContent = pct(this.view.a, 2);
      },
    });
    this.idTxt.textContent = e.id + (e.id === SELECTED ? " · seçilen model" : "");
    this.pts.forEach((p) => {
      const on = p.e === e;
      p.c.setAttribute("fill", on ? "#f0a43a" : "#0e0f11");
      p.c.setAttribute("stroke", on ? "#f0a43a" : "#c9c5bf");
      p.c.setAttribute("r", on ? 7 : 5);
      p.t.style.fontWeight = on ? "700" : "400"; if (on) p.g.parentNode.append(p.g); p.t.style.fill = on ? "#f0a43a" : "";
    });
  },
  enter() {
    this.state = { brand: 1, desc: 0, bullet: 1 };
    this.view = { m: 0.39, c: 0.2, a: 0.6 };
    this.update(true);
    fadeIn(this.pts.map((p) => p.g), { delay: 0.3, stagger: 0.07 });
  },
};

/* 06 ─ Architecture: from text to four scores */
const architecture = {
  id: "mimari", kicker: "Model mimarisi",
  title: "Doğrusal bir model, 1,28 milyon ağırlık",
  line: "320.002 özellik × 4 sınıf = 1.280.008 katsayı. Ayrıca dört sabit terim var. En yüksek skoru alan sınıfı seçiyoruz.",
  build(div) {
    const svg = svgRoot(div);
    const steps = [
      ["GİRDİ", "arama + ürün adı, marka, özellik maddeleri"],
      ["TEMİZLEME", "HTML etiketleri ve fazla boşluklar silinir"],
      ["TF-IDF", `sözlükler: ürün adı ${int(MODEL.vocab.title)} · marka ${int(MODEL.vocab.brand)} · özellikler ${int(MODEL.vocab.bullet)}`],
      ["BLOKLAR", "arama, ürün, ortak kelimeler (q·t), fark |q − t|"],
      ["VEKTÖR", `${int(MODEL.features)} boyut · neredeyse hepsi sıfır (seyrek)`],
    ];
    const X = 60, W = 600, H = 56, GAP = 36;
    this.boxes = steps.map(([k, v], i) => {
      const y = 10 + i * (H + GAP);
      const g = el("g", {}, svg);
      el("rect", { x: X, y, width: W, height: H, rx: 4, fill: "rgba(236,233,228,0.03)", stroke: "rgba(236,233,228,0.16)" }, g);
      txt(g, X + 18, y + 33, `${String(i + 1).padStart(2, "0")}  ${k}`, { class: "t-lbl", style: "fill:#f0a43a" });
      txt(g, X + 170, y + 34, v, { class: "t-body" });
      return g;
    });
    const yS = 10 + 5 * (H + GAP);
    this.scores = ORDER.map((k, i) => {
      const g = el("g", {}, svg);
      const x = X + i * 156;
      el("rect", { x, y: yS, width: 132, height: H, rx: 4, fill: "none", stroke: CLASS[k].color }, g);
      txt(g, x + 16, yS + 35, k, { class: "t-val", style: `fill:${CLASS[k].color};font-size:18px` });
      txt(g, x + 40, yS + 35, "skor", { class: "t-sm" });
      return g;
    });
    txt(svg, X, yS + H + 34, `06  SKOR   4 sınıf × ${int(MODEL.features)} = ${int(MODEL.weights)} ağırlık · en yüksek skor kazanır`, { class: "t-sm" });
    this.wires = [];
    for (let i = 0; i < 5; i++) {
      const y1 = 10 + i * (H + GAP) + H, y2 = y1 + GAP;
      el("line", { x1: 360, y1, x2: 360, y2, stroke: "rgba(236,233,228,0.2)" }, svg);
      this.wires.push({ y1, y2, dot: el("circle", { cx: 360, cy: y1, r: 3, fill: "#f0a43a", class: "glow", style: "color:#f0a43a" }, svg) });
    }
  },
  enter() { fadeIn([...this.boxes, ...this.scores], { stagger: 0.12 }); },
  tick(t) {
    this.wires.forEach((w, i) => {
      const f = RM ? 0.5 : ((t * 0.9 + i * 0.18) % 1);
      w.dot.setAttribute("cy", w.y1 + (w.y2 - w.y1) * f);
      w.dot.setAttribute("opacity", RM ? 1 : Math.sin(f * Math.PI));
    });
  },
};

const errors = panel({
  id:"hata", kicker:"Hata analizi", title:"Tamamlayıcılar ne zaman karışıyor?",
  line:"Başlıkta “for”, “compatible” veya “case” gibi ifadeler varsa model tamamlayıcı ürünleri daha sık tanıyor. Bu ilişki tek başına neden göstermez."
}, `<small>DOĞRULAMA · 3.073 GERÇEK TAMAMLAYICI</small>
<strong>%52,81 → %48,45</strong>
<p>Tam eşleşme sanılan ürün sayısı EXP1’de 1.623, EXP6’da 1.489.</p>
<small>EXP6 · TAMAMLAYICILARI YAKALAMA ORANI</small>
${[[CUE.withCue,"İpucu var",CUE.nWith],[CUE.withoutCue,"İpucu yok",CUE.nWithout]].map(([rate,t,n])=>`<div class="cue">${t} · ${int(n)} ürün <b>${pct(rate)}</b><div class="meter"><i style="width:${100*rate}%"></i></div></div>`).join("")}
<aside>40 yanlış C → E tahminini elle inceledik. 17’sinde uyumluluk ifadesi vardı, 12’sinde eşlikçi ürünü tanımak zordu. 7’si gündelik bilgi gerektiriyordu, 4 etiket tartışmalıydı.</aside>`);

const results = panel({
  id:"sonuc", kicker:"Aşama 14 · Resmî test", stages:[14], title:"Dört sınıfın ortalaması arttı, doğruluk düştü",
  line:"425.762 çiftte toplam 3.003 daha az doğru cevap verdik. Tamamlayıcıları tam eşleşme sanma hatası 380 azaldı, doğru tanınan tamamlayıcı sayısı ise 28 arttı."
}, `<small>TEST · EXP1 SORGU + BAŞLIK &nbsp; / &nbsp; EXP6 AYRICA MARKA + ÖZELLİKLER</small>
<div class="compare head"><span>Ölçü</span><span>EXP1</span><span>EXP6</span><span>Fark (puan)</span></div>
${[["Macro-F1","macroF1"],["Doğruluk","acc"],["C → E hatası","cToE"],["C yakalama","cRecall"],["C F1","cF1"]].map(([name,k])=>{
 const x=TEST.exp1[k], y=TEST.exp6[k], fmt=k.endsWith("F1")?v=>dec(v,4):v=>pct(v,2);
 return `<div class="compare"><span>${name}</span><span>${fmt(x)}</span><span>${fmt(y)}</span><b>${y>x?"+":""}${dec(100*(y-x),2)}</b></div>`;
}).join("")}
<p>Macro-F1 farkı için %95 güven aralığı +1,02 ile +1,42 puan.</p>
<div class="matrix"><div><small>EXP6 · GERÇEK ↓ &nbsp; TAHMİN →</small>
<table><thead><tr><th></th>${ORDER.map(k=>`<th>${k}</th>`).join("")}</tr></thead>
<tbody>${ORDER.map(k=>`<tr><th>${k}</th>${ORDER.map(t=>`<td class="${t===k?'match':''}">${pct(TEST.confusion[k][t]/TEST.support[k],0)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
<div><b>10.922 gerçek C</b><p>C → E &nbsp; 6.121 → 5.741<br>Doğru C &nbsp; 3.093 → 3.121</p>
<small>Satır yüzdeleri yuvarlandı. Toplam %99 veya %101 olabilir.</small></div></div>
<small>Karşılaştırma için hep E diyen kuralın doğruluğu ${pct(TEST.alwaysE.acc)}, Macro-F1’i ${dec(TEST.alwaysE.macroF1)}.</small>`);

const caveats = panel({id:"uyari", kicker:"Sınırlar",title:"Bu sonuçlar neyi göstermiyor?",
  line:"Modelin farklı pazarlarda, dillerde veya gerçek bir alışveriş sitesinde aynı başarıyı göstereceğini henüz bilmiyoruz."
}, `<small>01 &nbsp; DİL VE BAĞLAM</small><p>Model komşu kelimelerin sırasını kısmen kullanıyor. Uzun bağlamı ve arama niyetini çözmekte zorlanıyor.</p>
<small>02 &nbsp; YENİ ÜRÜNLER</small><p>Doğrulamada C yakalama oranı yalnızca eğitimde görülen ürünlerde arttı. Yeni ürünlerde %31,7’den %31,1’e indi.</p>
<small>03 &nbsp; GÜVEN VE ETİKETLER</small><p>Model skorları kalibre edilmedi. Elle incelediğimiz 40 hatadan 4’ünde veri etiketinin kendisi tartışmalıydı.</p>`);

/* 11 ─ Uses and next steps */
const next = {
  id: "sonraki", kicker: "Kullanım ve sonraki adımlar",
  title: "Nerede işe yarar, sonra ne?",
  line: "Aynı soru arama, öneri ve reklam sistemlerinin hepsinde var.",
  build(div) {
    const svg = svgRoot(div);
    const col = (x, head, rows) => {
      const out = [txt(svg, x, 30, head, { class: "t-sm", style: "fill:#f0a43a" })];
      rows.forEach(([h, b], i) => {
        const y = 70 + i * 120;
        const g = el("g", {}, svg);
        el("line", { x1: x, y1: y, x2: x + 320, y2: y, stroke: "rgba(236,233,228,0.12)" }, g);
        txt(g, x, y + 30, h, { class: "t-head" });
        txt(g, x, y + 54, b[0], { class: "t-body" });
        if (b[1]) txt(g, x, y + 74, b[1], { class: "t-body" });
        out.push(g);
      });
      return out;
    };
    this.a = col(0, "NEREDE KULLANILIR", [
      ["Arama sıralaması", ["Tam eşleşmeleri üste taşımak"]],
      ["“Birlikte alınanlar”", ["Tamamlayıcı ürünleri ayrı göstermek"]],
      ["Reklam eşleştirme", ["Alakasız reklamları elemek"]],
      ["Katalog kalitesi", ["Yanlış listelenmiş ürünleri bulmak"]],
    ]);
    this.b = col(380, "SONRAKİ ADIMLAR", [
      ["Sorgu niyeti", ["Arama bir aksesuar mı istiyor,", "ana ürün mü?"]],
      ["“for X” yapısı", ["X'in aramayla eşleşip eşleşmediği"]],
      ["Kategori bilgisi", ["Ürün türünü modele vermek"]],
      ["Bağlam kuran modeller", ["Cümleyi bütün okuyan", "çapraz kodlayıcılar (cross-encoder)"]],
    ]);
  },
  enter() { fadeIn(this.a, { stagger: 0.1 }); fadeIn(this.b, { delay: 0.5, stagger: 0.1 }); },
};

export { opening, everyday, concept, interactive, architecture, results, errors, caveats, next };
