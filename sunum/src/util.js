export const NS = "http://www.w3.org/2000/svg";
export const RM = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
export const D = (seconds) => (RM ? 0 : seconds);

export function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
export function txt(parent, x, y, s, attrs = {}) {
  const t = el("text", { x, y, ...attrs }, parent);
  t.textContent = s;
  return t;
}
export function svgRoot(div) {
  return el("svg", { viewBox: "0 0 720 600", width: 720, height: 600 }, div);
}
export const pct = (x, d = 1) => "%" + (x * 100).toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d });
export const dec = (x, d = 3) => x.toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d });
export const int = (n) => n.toLocaleString("tr-TR");

export function grid(svg, x0, y0, w, h, step = 40) {
  const g = el("g", { class: "grid" }, svg);
  for (let x = x0; x <= x0 + w + 0.1; x += step) el("line", { x1: x, y1: y0, x2: x, y2: y0 + h }, g);
  for (let y = y0; y <= y0 + h + 0.1; y += step) el("line", { x1: x0, y1: y, x2: x0 + w, y2: y }, g);
  return g;
}

/**
 * Collision-aware label placement: labels are processed in order and each one is pushed along `axis`
 * until its bounding box no longer intersects any label placed before it (or the given obstacles).
 */
export function declutter(nodes, { axis = "y", pad = 4, obstacles = [] } = {}) {
  const placed = obstacles.map((b) => ({ ...b }));
  for (const n of nodes) {
    const b = n.getBBox();
    let shift = 0;
    for (let guard = 0; guard < 50; guard++) {
      const box = axis === "y" ? { x: b.x, y: b.y + shift, width: b.width, height: b.height }
                               : { x: b.x + shift, y: b.y, width: b.width, height: b.height };
      const hit = placed.find((p) => box.x < p.x + p.width + pad && p.x < box.x + box.width + pad &&
                                     box.y < p.y + p.height + pad && p.y < box.y + box.height + pad);
      if (!hit) { placed.push(box); break; }
      shift = axis === "y" ? hit.y + hit.height + pad - b.y : hit.x + hit.width + pad - b.x;
    }
    if (shift) n.setAttribute("transform", axis === "y" ? `translate(0 ${shift})` : `translate(${shift} 0)`);
  }
}
