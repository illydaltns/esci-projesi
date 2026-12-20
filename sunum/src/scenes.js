import { gsap } from "gsap";
import {
  CLASS, CUE, DATA, ERROR_EXAMPLE, ERROR_TYPES, EXPERIMENTS, MODEL, ORDER, QUESTION, REPO, SELECTED, TEAM, TEST,
} from "./data.js";
import PAIRS from "./demo_pairs.json";
import { D, RM, declutter, dec, el, grid, int, pct, svgRoot, txt } from "./util.js";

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
  line: QUESTION,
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

/* 02 ─ Everyday: a search box and four results, one per answer */
const everyday = {
  id: "gunluk", kicker: "Günlük hayatta",
  title: "Her aramada bir karar",
  line: "“iphone 13 kılıf” yazdığınızda gelen her ürün için bir sistem şunu tahmin ediyor: bu ürün aramaya ne kadar uyuyor?",
  build(div) {
    const svg = svgRoot(div);
    grid(svg, 0, 0, 720, 600);
    const box = el("g", {}, svg);
    el("rect", { x: 40, y: 34, width: 640, height: 52, rx: 6, fill: "#1b1e23", stroke: "rgba(236,233,228,0.18)" }, box);
    el("circle", { cx: 70, cy: 60, r: 8, fill: "none", stroke: "#9a968f", "stroke-width": 1.5 }, box);
    el("path", { d: "M76 66 L82 72", stroke: "#9a968f", "stroke-width": 1.5 }, box);
    this.q = txt(box, 96, 66, "", { class: "t-val", style: "font-size:17px" });
    this.caret = el("rect", { x: 96, y: 48, width: 2, height: 22, fill: "#f0a43a" }, box);
    const rows = [
      { k: "E", t: "Rugged Armor Case for iPhone 13, Black" },
      { k: "S", t: "Clear Shockproof Case for iPhone 12" },
      { k: "C", t: "Tempered Glass Screen Protector for iPhone 13" },
      { k: "I", t: "Non-Stick Frying Pan, 10 inch" },
    ];
    this.rows = rows.map((r, i) => {
      const y = 120 + i * 104;
      const g = el("g", {}, svg);
      el("rect", { x: 40, y, width: 640, height: 88, rx: 6, fill: "rgba(236,233,228,0.025)", stroke: "rgba(236,233,228,0.08)" }, g);
      el("rect", { x: 56, y: y + 14, width: 60, height: 60, rx: 4, fill: "rgba(236,233,228,0.06)" }, g);
      txt(g, 134, y + 38, r.t, { class: "t-head" });
      txt(g, 134, y + 62, `sonuç ${i + 1}`, { class: "t-sm" });
      const tag = el("g", {}, g);
      el("rect", { x: 540, y: y + 28, width: 124, height: 32, rx: 16, fill: "none", stroke: CLASS[r.k].color }, tag);
      txt(tag, 556, y + 49, r.k, { class: "t-val", fill: CLASS[r.k].color, style: `fill:${CLASS[r.k].color}` });
      txt(tag, 576, y + 49, CLASS[r.k].name, { class: "t-lbl", style: `fill:${CLASS[r.k].color}` });
      return { g, tag };
    });
    this.note = txt(svg, 40, 562, "temsilî arama sonuçları · ürün adları örnek olarak yazıldı", { class: "t-sm" });
  },
  enter() {
    const s = "iphone 13 kılıf", o = { n: 0 };
    gsap.set(this.rows.map((r) => r.tag), { opacity: 0 });
    gsap.to(o, {
      n: s.length, duration: D(0.9), ease: "none", roundProps: "n",
      onUpdate: () => { this.q.textContent = s.slice(0, o.n); this.caret.setAttribute("x", 98 + this.q.getComputedTextLength()); },
    });
    fadeIn(this.rows.map((r) => r.g), { delay: 0.9, stagger: 0.12 });
    fadeIn(this.rows.map((r) => r.tag), { delay: 1.6, stagger: 0.28, y: 0 });
    fadeIn([this.note], { delay: 2.4 });
  },
  tick(t) { this.caret.setAttribute("opacity", RM ? 1 : (Math.sin(t * 6) > 0 ? 1 : 0.15)); },
};

/* 03 ─ Data: class distribution and the query-group split */
const data = {
  id: "veri", kicker: "Veri",
  title: "1,8 milyon etiketli eşleşme",
  line: "Amazon'un yayımladığı ESCI veri seti: her arama–ürün çiftine insanlar dört etiketten birini verdi.",
  build(div) {
    const svg = svgRoot(div);
    const X = 40, W = 640;
    const bar = (y, parts, title, total) => {
      txt(svg, X, y - 18, title, { class: "t-sm" });
      let x = X;
      const rects = [], widths = [], labels = [];
      const colX = [X, X + 165, X + 330, X + 495];
      parts.forEach((p, i) => {
        const w = (p.n / total) * W;
        const r = el("rect", { x, y, width: w, height: 34, fill: p.color, opacity: p.op ?? 0.9 }, svg);
        rects.push(r); widths.push(w);
        const cx = x + w / 2;
        const g = el("g", {}, svg);
        el("path", { d: `M${cx} ${y + 38} V${y + 52} H${colX[i] + 6} V${y + 62}`, class: "leader" }, g);
        const t1 = txt(g, colX[i], y + 82, p.label, { class: "t-lbl", style: `fill:${p.color}` });
        txt(g, colX[i], y + 104, int(p.n), { class: "t-val" });
        txt(g, colX[i], y + 124, pct(p.n / total), { class: "t-sm" });
        if (p.sub) txt(g, colX[i], y + 142, p.sub, { class: "t-sm" });
        labels.push(g); x += w;
      });
      return { rects, widths, labels };
    };
    this.a = bar(70, ["E", "S", "I", "C"].map((k) => ({ n: DATA.classes[k], color: CLASS[k].color, label: `${k} · ${CLASS[k].name}` })),
      `SINIF DAĞILIMI · ${int(DATA.pairs)} EŞLEŞME`, DATA.pairs);
    const sp = DATA.splits;
    this.b = bar(330, [
      { n: sp.train.rows, color: "#c9c5bf", op: 0.55, label: "eğitim", sub: `${int(sp.train.queries)} sorgu` },
      { n: sp.validation.rows, color: "#c9c5bf", op: 0.8, label: "doğrulama", sub: `${int(sp.validation.queries)} sorgu` },
      { n: sp.test.rows, color: "#f0a43a", op: 0.85, label: "test · bir kez açıldı", sub: `${int(sp.test.queries)} sorgu` },
    ], "BÖLÜMLER · AYNI SORGU İKİ BÖLÜME BİRDEN DÜŞMEZ", DATA.pairs);
    this.src = txt(svg, X, 560, "Kaynak: Amazon Shopping Queries Dataset (ESCI), ABD pazarı, “large” sürüm", { class: "t-sm" });
  },
  enter() {
    growX(this.a.rects, this.a.widths, { stagger: 0.18 });
    fadeIn(this.a.labels, { delay: 0.6, stagger: 0.1 });
    growX(this.b.rects, this.b.widths, { delay: 1.0, stagger: 0.18 });
    fadeIn(this.b.labels, { delay: 1.5, stagger: 0.1 });
    fadeIn([this.src], { delay: 1.9 });
  },
};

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
    txt(svg, 380, 70, words.slice(cut).join(" "), { class: "t-val" });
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
      txt(svg, 20, 548, `ortak kelimelerin katkısı  Σ q·t = ${dec(dot, 3)}   (0 = hiç ortak yok, 1 = aynı metin)`, { class: "t-lbl", style: "fill:#f0a43a" }),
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
  line: "Alanları açıp kapatın (1, 2, 3): her kombinasyon, ayrı eğitilmiş gerçek bir modelin sonucu.",
  build(div) {
    this.state = { brand: 1, desc: 0, bullet: 1 };
    const bar = document.createElement("div");
    bar.className = "toggles";
    bar.innerHTML = `<button class="toggle fixed" aria-pressed="true" tabindex="-1">ürün adı · hep açık</button>` +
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
    txt(svg, X0, 560, "M marka · A açıklama · Ö özellikler (ürün adı her deneyde var)", { class: "t-sm" });
    const name = (e) => [e.brand && "M", e.desc && "A", e.bullet && "Ö"].filter(Boolean).join("+") || "yalnız ad";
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
  key(k) { const m = { 1: "brand", 2: "desc", 3: "bullet" }[k]; if (m) this.flip(m); },
  update(first = false) {
    const e = this.current();
    this.buttons.forEach((b) => b.setAttribute("aria-pressed", String(Boolean(this.state[b.dataset.k]))));
    gsap.to(this.view, {
      m: e.macroF1, c: e.cF1, a: e.acc, duration: D(first ? 1.0 : 0.5), ease: "power2.out",
      onUpdate: () => {
        this.big.textContent = dec(this.view.m, 4);
        this.cf1.textContent = dec(this.view.c, 3);
        this.acc.textContent = pct(this.view.a);
      },
    });
    this.idTxt.textContent = e.id + (e.id === SELECTED ? " · seçilen model" : "");
    this.pts.forEach((p) => {
      const on = p.e === e;
      p.c.setAttribute("fill", on ? "#f0a43a" : "#0e0f11");
      p.c.setAttribute("stroke", on ? "#f0a43a" : "#c9c5bf");
      p.c.setAttribute("r", on ? 7 : 5);
      p.t.style.fill = on ? "#f0a43a" : "";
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
  line: "Her sınıf için bir skor hesaplanır; en yüksek skor tahmin olur.",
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

/* 07 ─ Training and selection: eight experiments on validation, test kept locked */
const training = {
  id: "egitim", kicker: "Eğitim ve seçim",
  title: "Sekiz deney, tek seçim",
  line: "Model doğrulama setinde seçildi; test seti bu sırada kilitli kaldı.",
  build(div) {
    const svg = svgRoot(div);
    const lo = 0.39, hi = 0.412, X0 = 290, X1 = 640;
    const x = (v) => X0 + ((v - lo) / (hi - lo)) * (X1 - X0);
    txt(svg, 0, 24, "MACRO-F1 · DOĞRULAMA SETİ · EKSEN 0,390'DAN BAŞLAR", { class: "t-sm" });
    const name = (e) => "ad" + (e.brand ? " + marka" : "") + (e.desc ? " + açıklama" : "") + (e.bullet ? " + özellik" : "");
    this.rows = EXPERIMENTS.map((e, i) => {
      const y = 50 + i * 46;
      const sel = e.id === SELECTED;
      const g = el("g", {}, svg);
      txt(g, 0, y + 19, name(e), { class: "t-lbl", style: sel ? "fill:#f0a43a" : "" });
      const r = el("rect", { x: X0, y: y + 6, width: x(e.macroF1) - X0, height: 18, fill: sel ? "#f0a43a" : "#c9c5bf", opacity: sel ? 0.95 : 0.35 }, g);
      const v = txt(g, x(e.macroF1) + 8, y + 20, dec(e.macroF1, 4) + (sel ? "  seçilen" : ""), { class: "t-sm", style: sel ? "fill:#f0a43a" : "" });
      return { g, r, w: x(e.macroF1) - X0, v };
    });
    const yA = 50 + 8 * 46 + 8;
    el("line", { x1: X0, y1: yA, x2: X1, y2: yA, class: "axis" }, svg);
    for (let v = 0.39; v <= 0.4101; v += 0.005) {
      el("line", { x1: x(v), y1: yA, x2: x(v), y2: yA + 5, class: "axis" }, svg);
      txt(svg, x(v), yA + 20, dec(v, 3), { class: "t-sm", "text-anchor": "middle" });
    }
    this.facts = [
      txt(svg, 0, 500, "EĞİTİM", { class: "t-sm" }),
      txt(svg, 0, 524, `SGD · log-loss · L2 (α = 1e-5) · ${MODEL.iterations} tur · ${int(DATA.splits.train.rows)} eğitim satırı`, { class: "t-lbl" }),
      txt(svg, 0, 548, `dengeli sınıf ağırlıkları: C × ${dec(MODEL.classWeights.C, 1)} · I × ${dec(MODEL.classWeights.I, 1)} · S × ${dec(MODEL.classWeights.S, 1)} · E × ${dec(MODEL.classWeights.E, 2)}`, { class: "t-lbl" }),
      txt(svg, 0, 576, "kayıp eğrisi kaydedilmedi; bu yüzden burada gösterilmiyor", { class: "t-sm" }),
    ];
  },
  enter() {
    fadeIn(this.rows.map((r) => r.g), { stagger: 0.06 });
    growX(this.rows.map((r) => r.r), this.rows.map((r) => r.w), { delay: 0.2, stagger: 0.06 });
    fadeIn(this.facts, { delay: 1.0, stagger: 0.12 });
  },
};

/* 08 ─ Results on the official test set */
const results = {
  id: "sonuc", kicker: "Sonuçlar · resmî test",
  title: "Testte Macro-F1: 0,404",
  line: "Hep “E” diyen bir sistem daha yüksek doğruluk alırdı. Bu yüzden her sınıfı eşit sayan Macro-F1'e bakıyoruz.",
  build(div) {
    const svg = svgRoot(div);
    const X = 110, Y = 70, C = 78;
    txt(svg, X + 2 * C, 26, "TAHMİN", { class: "t-sm", "text-anchor": "middle" });
    const g0 = el("g", { transform: `translate(30 ${Y + 2 * C}) rotate(-90)` }, svg);
    txt(g0, 0, 0, "GERÇEK", { class: "t-sm", "text-anchor": "middle" });
    this.cells = [];
    ORDER.forEach((k, j) => txt(svg, X + j * C + C / 2, Y - 14, k, { class: "t-val", "text-anchor": "middle", style: `fill:${CLASS[k].color}` }));
    ORDER.forEach((t, i) => {
      const row = TEST.confusion[t], tot = ORDER.reduce((s, p) => s + row[p], 0);
      txt(svg, X - 16, Y + i * C + C / 2 + 5, t, { class: "t-val", "text-anchor": "end", style: `fill:${CLASS[t].color}` });
      ORDER.forEach((p, j) => {
        const share = row[p] / tot;
        const g = el("g", {}, svg);
        el("rect", { x: X + j * C + 1, y: Y + i * C + 1, width: C - 2, height: C - 2, fill: "#f0a43a", opacity: 0.06 + 0.8 * share }, g);
        if (i === j) el("rect", { x: X + j * C + 1, y: Y + i * C + 1, width: C - 2, height: C - 2, fill: "none", stroke: "#ece9e4", "stroke-width": 1 }, g);
        txt(g, X + j * C + C / 2, Y + i * C + C / 2 + 5, pct(share, 0), { class: "t-val", "text-anchor": "middle", style: share > 0.45 ? "fill:#0e0f11" : "" });
        this.cells.push(g);
      });
    });
    txt(svg, X, Y + 4 * C + 22, "satır yüzdeleri (her satır = %100)", { class: "t-sm" });
    // read-outs
    const R = 470;
    this.read = [
      [txt(svg, R, 90, "DOĞRULUK", { class: "t-sm" }), txt(svg, R, 128, pct(TEST.exp6.acc), { class: "t-mid" })],
      [txt(svg, R, 180, "MACRO-F1", { class: "t-sm" }), txt(svg, R, 218, dec(TEST.exp6.macroF1, 3), { class: "t-mid", style: "fill:#f0a43a" })],
      [txt(svg, R, 270, "HEP “E” DESEYDİK", { class: "t-sm" }),
       txt(svg, R, 296, `doğruluk ${pct(TEST.alwaysE.acc)}`, { class: "t-lbl" }),
       txt(svg, R, 318, `Macro-F1 ${dec(TEST.alwaysE.macroF1, 3)}`, { class: "t-lbl" })],
      [txt(svg, R, 370, "REFERANSA GÖRE (YALNIZ AD)", { class: "t-sm" }),
       txt(svg, R, 396, `Macro-F1 +${dec(TEST.diff.macroF1[0] * 100, 2)} puan`, { class: "t-lbl", style: "fill:#4fc3a1" }),
       txt(svg, R, 418, `%95 GA [${dec(TEST.diff.macroF1[1] * 100, 2)}; ${dec(TEST.diff.macroF1[2] * 100, 2)}]`, { class: "t-sm" })],
    ].flat();
    // per-class F1
    const yF = 460;
    txt(svg, X, yF - 14, `SINIF BAZINDA F1 · ${int(TEST.n)} TEST EŞLEŞMESİ`, { class: "t-sm" });
    this.f1 = ORDER.map((k, i) => {
      const y = yF + i * 26;
      const g = el("g", {}, svg);
      txt(g, X, y + 12, `${k} ${CLASS[k].name}`, { class: "t-lbl", style: `fill:${CLASS[k].color}` });
      const r = el("rect", { x: X + 150, y: y + 2, width: TEST.exp6.f1[k] * 300, height: 12, fill: CLASS[k].color, opacity: 0.85 }, g);
      txt(g, X + 158 + TEST.exp6.f1[k] * 300, y + 13, dec(TEST.exp6.f1[k], 3), { class: "t-sm" });
      return { g, r, w: TEST.exp6.f1[k] * 300 };
    });
  },
  enter() {
    fadeIn(this.cells, { stagger: 0.03, y: 0 });
    fadeIn(this.read, { delay: 0.6, stagger: 0.08 });
    fadeIn(this.f1.map((f) => f.g), { delay: 0.9, stagger: 0.08 });
    growX(this.f1.map((f) => f.r), this.f1.map((f) => f.w), { delay: 1.0 });
  },
};

/* 09 ─ Where it fails */
const errors = {
  id: "hata", kicker: "Model nerede yanılıyor",
  title: "Tamamlayıcıların yarısı “aranan ürün” sanılıyor",
  line: "Model, ürün adındaki “for”, “compatible”, “case” gibi kelimelere yaslanıyor; anlamı bilmiyor.",
  build(div) {
    const svg = svgRoot(div);
    this.a = [
      txt(svg, 0, 24, "C → E HATASI · TEST", { class: "t-sm" }),
      txt(svg, 0, 100, pct(TEST.exp6.cToE), { class: "t-big", style: "fill:#f0a43a" }),
      txt(svg, 0, 136, `${int(TEST.support.C)} tamamlayıcının ${int(TEST.exp6.cToECount)}'i “tam eşleşme” sanıldı`, { class: "t-lbl" }),
    ];
    // cue words vs C recall (validation)
    const X = 400;
    txt(svg, X, 24, "C'Yİ DOĞRU BULMA ORANI · DOĞRULAMA", { class: "t-sm" });
    this.cue = [["ürün adında ipucu kelimesi var", CUE.withCue], ["ipucu kelimesi yok", CUE.withoutCue]].map(([l, v], i) => {
      const y = 46 + i * 44;
      const g = el("g", {}, svg);
      txt(g, X, y + 10, l, { class: "t-lbl" });
      const r = el("rect", { x: X, y: y + 18, width: v * 500, height: 12, fill: i ? "#7a7f88" : "#f0a43a" }, g);
      txt(g, X + v * 500 + 8, y + 29, pct(v), { class: "t-val" });
      return { g, r, w: v * 500 };
    });
    // 40 hand-checked errors
    const Y = 190;
    txt(svg, 0, Y, "ELLE İNCELENEN 40 C → E HATASI", { class: "t-sm" });
    this.types = ERROR_TYPES.map((t, i) => {
      const y = Y + 18 + i * 40;
      const g = el("g", {}, svg);
      txt(g, 0, y + 16, t.label, { class: "t-lbl" });
      const r = el("rect", { x: 290, y: y + 5, width: t.n * 20, height: 14, fill: "#c9c5bf", opacity: 0.6 }, g);
      txt(g, 298 + t.n * 20, y + 17, String(t.n), { class: "t-val" });
      return { g, r, w: t.n * 20 };
    });
    // example
    const yE = 400;
    const card = el("g", {}, svg);
    el("rect", { x: 0, y: yE, width: 700, height: 130, rx: 6, fill: "rgba(236,233,228,0.03)", stroke: "rgba(236,233,228,0.14)" }, card);
    txt(card, 22, yE + 30, "ÖRNEK · DOĞRULAMA SETİNDEN", { class: "t-sm" });
    txt(card, 22, yE + 60, `arama:   ${ERROR_EXAMPLE.query}`, { class: "t-val" });
    txt(card, 22, yE + 88, `ürün:    ${ERROR_EXAMPLE.title}`, { class: "t-val" });
    txt(card, 22, yE + 114, "gerçek", { class: "t-sm" });
    txt(card, 80, yE + 114, `C ${CLASS.C.name}`, { class: "t-lbl", style: `fill:${CLASS.C.color}` });
    txt(card, 220, yE + 114, "model", { class: "t-sm" });
    txt(card, 270, yE + 114, `E ${CLASS.E.name}`, { class: "t-lbl", style: `fill:${CLASS.E.color}` });
    this.card = card;
    this.note = txt(svg, 0, 566, `ek alanlar C → E'yi ${dec(-TEST.diff.cToE[0] * 100, 2)} puan azalttı (%95 GA ${dec(-TEST.diff.cToE[2] * 100, 2)}–${dec(-TEST.diff.cToE[1] * 100, 2)}); sorun sürüyor`, { class: "t-sm" });
  },
  enter() {
    fadeIn(this.a, { stagger: 0.1 });
    fadeIn(this.cue.map((c) => c.g), { delay: 0.4 });
    growX(this.cue.map((c) => c.r), this.cue.map((c) => c.w), { delay: 0.5, stagger: 0.2 });
    fadeIn(this.types.map((t) => t.g), { delay: 0.9, stagger: 0.08 });
    growX(this.types.map((t) => t.r), this.types.map((t) => t.w), { delay: 1.0, stagger: 0.08 });
    fadeIn([this.card, this.note], { delay: 1.5, stagger: 0.2 });
  },
};

/* 10 ─ Mandatory scientific caveats */
const caveats = {
  id: "uyari", kicker: "Bilimsel uyarı",
  title: "Bu model neyi bilmiyor?",
  line: "Sonuçlar bu veriyle ve bu modelle sınırlıdır.",
  build(div) {
    const svg = svgRoot(div);
    el("rect", { x: 0, y: 0, width: 712, height: 590, rx: 4, fill: "rgba(240,164,58,0.03)", stroke: "#f0a43a", "stroke-opacity": 0.55 }, svg);
    txt(svg, 24, 34, "SINIRLAR VE DİKKAT EDİLMESİ GEREKENLER", { class: "t-sm", style: "fill:#f0a43a" });
    const items = [
      ["Anlam yok", "Kelimeleri sayar; kelime sırasını ve bağlamı görmez."],
      ["Tek pazar, tek dil", "Yalnız ABD ve İngilizce; başka pazara genellenemez."],
      ["Etiketler kusursuz değil", "İncelenen 40 hatanın 4'ünde etiket tartışmalı."],
      ["Olasılıklar kalibre değil", "Sınıf ağırlıkları nedeniyle güven skoru gibi okunmamalı."],
      ["Doğruluk yanıltıcı", `Hep “E” diyen sistem: ${pct(TEST.alwaysE.acc)} · model: ${pct(TEST.exp6.acc)}.`],
      ["Yeni ürünler", "Ek alanların C kazancı yalnız eğitimde görülmüş ürünlerde çıktı."],
      ["İnsan denetimi", "Sıralama kararlarında sürekli ölçüm ve insan kontrolü gerekir."],
    ];
    this.items = items.map(([h, b], i) => {
      const y = 70 + i * 72;
      const g = el("g", {}, svg);
      txt(g, 24, y + 20, String(i + 1).padStart(2, "0"), { class: "t-lbl", style: "fill:#f0a43a" });
      txt(g, 70, y + 20, h, { class: "t-head" });
      txt(g, 70, y + 44, b, { class: "t-body" });
      if (i < items.length - 1) el("line", { x1: 24, y1: y + 60, x2: 688, y2: y + 60, stroke: "rgba(236,233,228,0.07)" }, g);
      return g;
    });
  },
  enter() { fadeIn(this.items, { stagger: 0.1 }); },
};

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

/* 12 ─ Closing: the question returns with its answer */
const closing = {
  id: "kapanis", kicker: "Cevap",
  pre: QUESTION,
  title: "Çoğu zaman evet; ama kelimelere bakıyor, anlamı bilmiyor.",
  line: "Tamamlayıcı ürünlerin yarısını hâlâ aranan ürün sanıyor.",
  build(div) {
    const svg = svgRoot(div);
    this.nums = [
      txt(svg, 40, 120, "TEST MACRO-F1", { class: "t-sm" }),
      txt(svg, 40, 164, dec(TEST.exp6.macroF1, 3), { class: "t-mid", style: "fill:#f0a43a" }),
      txt(svg, 260, 120, "C → E", { class: "t-sm" }),
      txt(svg, 260, 164, pct(TEST.exp6.cToE), { class: "t-mid" }),
      txt(svg, 480, 120, "EĞİTİM VERİSİ", { class: "t-sm" }),
      txt(svg, 480, 164, "1,25 M", { class: "t-mid" }),
    ];
    el("line", { x1: 40, y1: 230, x2: 680, y2: 230, stroke: "rgba(236,233,228,0.12)" }, svg);
    this.team = TEAM.map((n, i) => txt(svg, 40, 300 + i * 44, n, { class: "t-head", style: "font-size:26px;font-family:var(--head)" }));
    this.repo = txt(svg, 40, 460, REPO, { class: "t-lbl" });
    this.q = txt(svg, 40, 540, "Sorular?", { class: "t-head", style: "font-size:40px;font-family:var(--head);fill:#f0a43a" });
  },
  enter() {
    fadeIn(this.nums, { stagger: 0.06 });
    fadeIn(this.team, { delay: 0.5, stagger: 0.12 });
    fadeIn([this.repo, this.q], { delay: 1.0, stagger: 0.2 });
  },
};

export { opening, everyday, data, concept, interactive, architecture, training, results, errors, caveats, next, closing };
