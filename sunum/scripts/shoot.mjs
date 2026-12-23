// Screenshot + layout check of the built deck (dist/index.html opened from file://, like on the day).
// For every scene: navigate with the keyboard, wait for the animation, take a 1280x720 screenshot and check
//  - exactly one scene text is visible,
//  - no visual text overlaps the text column, another label, or leaves the visual area,
//  - no console errors and no errors recorded by the deck's own try/catch.
// Usage: npm run build && npm run shots
import { chromium } from "playwright";
import { readFileSync, mkdirSync, existsSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(import.meta.dirname, "..");
const file = resolve(root, "dist/index.html");
if (!existsSync(file)) throw new Error("dist/index.html missing: run `npm run build` first");
mkdirSync(resolve(root, "screenshots"), { recursive: true });

// Use Playwright's own browser if installed; otherwise fall back to any Chromium already in ms-playwright
// (or CHROMIUM_PATH), so no extra download is needed.
async function launch() {
  try { return await chromium.launch(); } catch (err) {
    const { readdirSync } = await import("node:fs");
    const base = resolve(process.env.LOCALAPPDATA || "", "ms-playwright");
    const found = process.env.CHROMIUM_PATH || (existsSync(base) && readdirSync(base)
      .filter((d) => d.startsWith("chromium-")).sort().reverse()
      .map((d) => resolve(base, d, "chrome-win64", "chrome.exe")).find(existsSync));
    if (!found) throw err;
    console.log("using " + found);
    return chromium.launch({ executablePath: found });
  }
}
const browser = await launch();
const width = Number(process.env.WIDTH || 1280);
const height = width === 1366 ? 768 : width * 9 / 16;
const fast = !!process.env.FAST;
const page = await browser.newPage({offline:true, reducedMotion:fast ? "reduce":"no-preference", viewport:{width,height}});
const notes = JSON.parse(readFileSync(resolve(root,"src/notes.json"),"utf8"));
const consoleErrors = [];
page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text()));
page.on("pageerror", (e) => consoleErrors.push(String(e)));
await page.goto(pathToFileURL(file).href);
await page.waitForFunction(() => window.__deck && window.__deck.current() === 0, null, { timeout: 10000 });

const count = await page.evaluate(() => window.__deck.count);
const ids = await page.evaluate(() => window.__deck.ids);
if(count !== 22 || new Set(ids).size !== count || ids.some(id => !notes[id]) || Object.keys(notes).length !== count) throw Error("Scene / note mismatch");
const results = [];
for (let i = 0; i < count; i++) {
  if (i > 0) await page.keyboard.press("ArrowDown");
  await page.waitForFunction((k) => window.__deck.current() === k, i, { timeout: 5000 });
  await page.waitForTimeout(fast ? 100 : 3200);
  const name = `screenshots/${String(i + 1).padStart(2, "0")}.png`;
  if(width===1280) await page.screenshot({ path: resolve(root, name) });
  const check = await page.evaluate(() => {
    const issues = [];
    const textBox = document.getElementById("text-inner").getBoundingClientRect();
    const vizBox = document.getElementById("viz").getBoundingClientRect();
    const visibleTexts = [...document.querySelectorAll("#text-inner h1")].filter((e) => getComputedStyle(e).visibility !== "hidden");
    if (visibleTexts.length !== 1) issues.push(`visible scene titles: ${visibleTexts.length}`);
    const active = [...document.querySelectorAll(".viz")].filter((v) => parseFloat(getComputedStyle(v).opacity) > 0.01);
    if (active.length !== 1) issues.push(`visible visual panels: ${active.length}`);
    const stage = document.getElementById("stage").getBoundingClientRect();
    if (!active[0]?.textContent.trim() || active[0]?.querySelector(".fail")) issues.push("empty panel");
    if (/\[object |undefined|NaN/.test(document.getElementById("text-inner").textContent + active[0]?.textContent)) issues.push("invalid text");
    const nodes = active.flatMap((v) => [...v.querySelectorAll("text, .toggle, .sheet > *, .live, .local")])
      .filter((n) => n.textContent.trim() && parseFloat(getComputedStyle(n).opacity) > 0.01);
    const boxes = nodes.map((n) => ({ n, b: n.getBoundingClientRect(), s: n.textContent.trim().slice(0, 40) }))
      .filter((x) => x.b.width > 0 && x.b.height > 0);
    const hit = (a, b, pad = 1) => a.left < b.right - pad && b.left < a.right - pad && a.top < b.bottom - pad && b.top < a.bottom - pad;
    for (const x of boxes) {
      if (hit(x.b, textBox)) issues.push(`overlaps text column: "${x.s}"`);
      if (x.b.left < vizBox.left - 2 || x.b.right > vizBox.right + 2 || x.b.top < vizBox.top - 2 || x.b.bottom > vizBox.bottom + 2)
        issues.push(`outside visual area: "${x.s}"`);
    }
    for (let a = 0; a < boxes.length; a++)
      for (let b = a + 1; b < boxes.length; b++)
        if (!boxes[a].n.contains(boxes[b].n) && !boxes[b].n.contains(boxes[a].n) && hit(boxes[a].b, boxes[b].b, 2))
          issues.push(`labels overlap: "${boxes[a].s}" × "${boxes[b].s}"`);
    if (textBox.bottom > stage.bottom - 34 || textBox.top < stage.top + 10) issues.push("text column clipped");
    return { issues, deckErrors: window.__deck.errors.slice() };
  });
  await page.keyboard.press("n");
  if (!(await page.locator("#notes").textContent()).endsWith(notes[ids[i]])) check.issues.push("wrong note");
  await page.keyboard.press("n");
  if(i===12){
    for(const [key,id] of [["0",1],["1",2],["2",4],["1",3],["3",7],["1",8],["2",6],["1",5],["6",6]]){
      await page.keyboard.press(key);
      if(!(await page.locator(".viz").nth(i).textContent()).includes("FULL-EXP"+id)) check.issues.push("wrong experiment "+id);
    }
  }
  results.push({ scene: i + 1, shot: name, ...check });
}

// keyboard walk back to the start, then forward again quickly (stress: fast key presses)
for (let i = 0; i < count; i++) await page.keyboard.press("ArrowUp");
await page.waitForFunction(() => window.__deck.current() === 0, null, { timeout: 8000 });
for (let i = 0; i < count; i++) { await page.keyboard.press("ArrowDown"); await page.waitForTimeout(fast?35:250); }
await page.waitForTimeout(1500);
const end = await page.evaluate(() => ({
  current: window.__deck.current(),
  titles: [...document.querySelectorAll("#text-inner h1")].length,
  opacity: getComputedStyle(document.getElementById("text-inner")).opacity,
}));
await page.keyboard.press("n");
await page.waitForTimeout(300);
if(width===1280) await page.screenshot({ path: resolve(root, "screenshots/notes.png") });
for (const key of ["Home","End","Enter","f","f"]) {
  await page.keyboard.press(key);
  await page.waitForTimeout(fast?300:1500);
  if(key==="Home" || key==="End"){
    if(await page.evaluate(()=>window.__deck.current()) !== (key==="Home"?0:count-1)) consoleErrors.push(key);
  }
  if(key==="f") console.log("Fullscreen",await page.evaluate(()=>!!document.fullscreenElement));
}
await browser.close();

let ok = true;
for (const r of results) {
  const bad = r.issues.length || r.deckErrors.length;
  ok &&= !bad;
  console.log(`${bad ? "FAIL" : "OK  "} scene ${String(r.scene).padStart(2)}  ${r.shot}`);
  for (const s of r.issues) console.log("       - " + s);
  for (const s of r.deckErrors) console.log("       ! " + s);
}
console.log(`fast walk: ended on scene ${end.current + 1}/${count}, titles in DOM ${end.titles}, text opacity ${end.opacity}`);
if (end.current !== count - 1 || end.titles !== 1) ok = false;
console.log(consoleErrors.length ? "console errors:\n  " + consoleErrors.join("\n  ") : "console errors: none");
if (consoleErrors.length) ok = false;
process.exitCode = ok ? 0 : 1;
