import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-ext-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-ext-500.css";
import "@fontsource/space-grotesk/latin-600.css";
import "@fontsource/space-grotesk/latin-ext-600.css";
import "@fontsource/jetbrains-mono/latin-400.css";
import "@fontsource/jetbrains-mono/latin-ext-400.css";
import "@fontsource/jetbrains-mono/latin-500.css";
import "@fontsource/jetbrains-mono/latin-ext-500.css";
import "./style.css";

import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { ScrollToPlugin } from "gsap/ScrollToPlugin";
import { SCENES } from "./deck.js";
import NOTES from "./notes.json";
import { D, RM } from "./util.js";

gsap.registerPlugin(ScrollTrigger, ScrollToPlugin);

const $ = (id) => document.getElementById(id);
const stage = $("stage"), textEl = $("text-inner"), vizRoot = $("viz"), notesEl = $("notes");
const N = SCENES.length;
let current = -1, target = 0, navTween = null, textTl = null, vizTl = null;
window.__deck = { errors: [], current: () => current, count: N, ids: SCENES.map(s => s.id) };   // read by the screenshot script

function report(where, err) {
  window.__deck.errors.push(`${where}: ${err && err.message ? err.message : err}`);
  console.error(where, err);
}

// ---- stage scaling: design size 1280x720, letterboxed into any window
function fit() {
  stage.style.setProperty("--s", Math.min(innerWidth / 1280, innerHeight / 720));
}
addEventListener("resize", fit);
fit();

// ---- build scene containers; a failing scene shows a quiet placeholder instead of breaking the deck
const vizEls = SCENES.map((scene, i) => {
  const div = document.createElement("div");
  div.className = "viz";
  div.dataset.scene = i;
  vizRoot.appendChild(div);
  return div;
});
// Build after fonts are ready so text measurements (label collision checks) use the real fonts.
const built = document.fonts.ready.then(() => {
  SCENES.forEach((scene, i) => {
    try { scene.build(vizEls[i]); }
    catch (err) { report(`build ${scene.id}`, err); vizEls[i].innerHTML = `<div class="fail">bu panel yüklenemedi</div>`; scene.broken = true; }
  });
});

// ---- scroll steps, dots
const steps = $("steps"), dots = $("dots");
SCENES.forEach((scene, i) => {
  const s = document.createElement("section");
  s.className = "step";
  s.id = `s${i + 1}`;
  steps.appendChild(s);
  const b = document.createElement("button");
  b.title = `${i + 1}. ${scene.kicker}`;
  b.setAttribute("aria-label", b.title);
  b.onclick = () => go(i);
  dots.appendChild(b);
  ScrollTrigger.create({
    trigger: s, start: "top 50%", end: "bottom 50%",
    onToggle: (self) => { if (self.isActive) built.then(() => show(i)); },
  });
});
ScrollTrigger.create({
  trigger: steps, start: "top top", end: "bottom bottom",
  snap: RM ? 1 / (N - 1) : { snapTo: 1 / (N - 1), duration: { min: 0.25, max: 0.7 }, ease: "power2.inOut", delay: 0.05 },
  onUpdate: (self) => gsap.set("#progress", { width: `${(self.progress * 100).toFixed(2)}%` }),
});

function textHTML(scene, i) {
  const strip = scene.stages
    ? `<div class="strip">${Array.from({ length: 15 }, (_, k) => {
        const n = k + 1, on = scene.stages.includes(n), past = n < Math.min(...scene.stages);
        return `<span class="${on ? "on" : past ? "past" : ""}">${String(n).padStart(2, "0")}</span>`;
      }).join("")}</div>`
    : "";
  return strip + `<div class="kicker"><span class="n">${String(i + 1).padStart(2, "0")}/${N}</span>${scene.kicker}</div>` +
         (scene.pre ? `<div class="q">${scene.pre}</div>` : "") +
         `<h1>${scene.title}</h1>` + (scene.line ? `<p>${scene.line}</p>` : "");
}

// ---- show scene i: old text and visual leave completely before the new ones arrive
function show(i, replay = false) {
  if (i === current && !replay) return;
  const prev = current;
  current = i;
  if (!(navTween && navTween.isActive())) target = i;   // manual scrolling also moves the target
  [...dots.children].forEach((d, k) => d.classList.toggle("on", k === i));
  renderNotes();

  textTl && textTl.kill();
  textTl = gsap.timeline()
    .to(textEl, { autoAlpha: 0, y: -8, duration: D(0.22), ease: "power1.in" })
    .add(() => { textEl.innerHTML = textHTML(SCENES[i], i); })
    .fromTo(textEl, { autoAlpha: 0, y: 12 }, { autoAlpha: 1, y: 0, duration: D(0.5), ease: "power2.out" });

  vizTl && vizTl.kill();
  const others = vizEls.filter((_, k) => k !== i);
  vizTl = gsap.timeline()
    .to(others, { autoAlpha: 0, duration: D(0.22) })
    .add(() => {
      if (prev >= 0 && prev !== i) safe(() => SCENES[prev].leave && SCENES[prev].leave(), `leave ${SCENES[prev].id}`);
      gsap.set(vizEls[i], { autoAlpha: 1 });
      if (!SCENES[i].broken) safe(() => SCENES[i].enter(), `enter ${SCENES[i].id}`);
    });
}
function safe(fn, where) { try { fn(); } catch (err) { report(where, err); } }

// ---- navigation
// Repeated key presses accumulate on `target`, so fast presses skip several scenes as expected.
function go(i) {
  i = Math.max(0, Math.min(N - 1, i));
  target = i;
  navTween && navTween.kill();
  navTween = gsap.to(window, { scrollTo: { y: i * innerHeight, autoKill: false }, duration: D(0.8), ease: "power2.inOut" });
}
addEventListener("keydown", (e) => {
  if (e.target.closest && e.target.closest("input, textarea")) return;
  const k = e.key;
  if (e.target.closest?.("a,button") && k === "Enter") return;
  if (k === "ArrowDown" || k === " " || k === "PageDown") { e.preventDefault(); go(target + 1); }
  else if (k === "ArrowUp" || k === "PageUp") { e.preventDefault(); go(target - 1); }
  else if (k === "Home") { e.preventDefault(); go(0); }
  else if (k === "End") { e.preventDefault(); go(N - 1); }
  else if (k === "Enter") { e.preventDefault(); show(current, true); }
  else if (k === "n" || k === "N") { notesEl.hidden = !notesEl.hidden; renderNotes(); }
  else if (k === "f" || k === "F") {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen().catch(() => {});
  } else if (SCENES[current] && typeof SCENES[current].key === "function") {
    safe(() => SCENES[current].key(k), `key ${SCENES[current].id}`);
  }
});

function renderNotes() {
  if (notesEl.hidden || current < 0) return;
  const s = SCENES[current];
  notesEl.innerHTML = `<b>KONUŞMACI NOTU · ${current + 1}/${N} · ${s.kicker}</b>${NOTES[s.id] || ""}`;
}

// ---- frame loop: every scene ticks in its own try/catch; a broken panel is switched off, the deck keeps running
const t0 = performance.now();
function frame(now) {
  for (let i = 0; i < N; i++) {
    const s = SCENES[i];
    if (!s.tick || s.broken || (i !== current)) continue;
    try { s.tick((now - t0) / 1000); }
    catch (err) { report(`tick ${s.id}`, err); s.broken = true; }
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// Start at whichever step the page was left on.
built.then(() => {
  ScrollTrigger.refresh();
  if (current < 0) show(Math.round(scrollY / innerHeight));
});
