// The water hammer view of the dead leg page. It shares the pipe, length, flow and hot supply
// temperature with the dead leg view; the sums are in waterhammer.js and waterhammer_screening.js.
(function () {
  "use strict";
  const P = window.DeadlegPage, W = window.WaterHammer, H = window.HammerScreening, D = window.Deadleg;
  const $ = (id) => document.getElementById(id);
  const page = document.querySelector(".page");
  const { el, fmt, niceTicks } = P;
  const WALLS = { copper: "Copper", stainless: "Stainless steel", pex: "PE-X", pb: "Polybutylene", cpvc: "CPVC", mlcp: "Multilayer" };
  const ALUMINIUM_MM = 0.2; // assumed, as in the waterhammer presets
  const ICON = { none: "✓", reduce: "!", arrester: "✕", error: "?" };

  for (const [k, d] of Object.entries(H.DEVICES)) $("wh-device").add(new Option(d.label, k));
  for (const [k, name] of Object.entries(WALLS)) $("wh-wall").add(new Option(name, k));

  function readCase() {
    const s = P.readInputs();
    const pipe = typeof s.pipe === "string" ? D.PRESETS[s.pipe] : s.pipe;
    const wall = $("wh-wall").value || pipe.material;
    const mm = (m) => +(m * 1000).toFixed(6);
    const p = W.makePipe(mm(pipe.od), mm(pipe.wall), wall === "mlcp" ? "pert" : wall, wall === "mlcp" ? Math.min(ALUMINIUM_MM, mm(pipe.wall) / 2) : 0);
    const custom = $("wh-device").value === "custom", rating = parseFloat($("wh-rating").value);
    $("wh-tc-row").hidden = !custom;
    const size = `${WALLS[wall]} ${mm(pipe.od)} × ${mm(pipe.wall)} mm`;
    return { size, flow: s.flow, pipe: p, length: s.length, velocity: s.flow / 60000 / p.area,
      staticPressure: parseFloat($("wh-ps").value) * 1e5, temperature: $("wh-water").value === "cold" ? 10 : s.Tin,
      device: $("wh-device").value, customClosureTime: custom ? parseFloat($("wh-tc").value) / 1000 : null,
      rating: Number.isFinite(rating) ? rating * 1e5 : null };
  }

  function list(box, items) {
    const ul = document.createElement("ul");
    for (const t of items) { const li = document.createElement("li"); li.textContent = t; ul.appendChild(li); }
    box.appendChild(ul);
  }
  function para(box, text, strong) {
    const p = document.createElement("p");
    if (strong) { const b = document.createElement("strong"); b.textContent = strong + " "; p.appendChild(b); }
    p.append(text); box.appendChild(p);
  }
  function verdict(band, headline) {
    const box = $("wh-verdict");
    box.textContent = ""; box.dataset.band = band;
    const h = document.createElement("h2"), i = document.createElement("span");
    i.textContent = ICON[band]; i.setAttribute("aria-hidden", "true");
    h.append(i, headline); box.appendChild(h);
    return box;
  }

  let last = null;
  function run() {
    if (page.dataset.view !== "hammer") return;
    let c, r;
    try { c = readCase(); r = H.screen(c); } catch (e) {
      last = null;
      para(verdict("error", "Check the inputs"), e.message);
      for (const id of ["wh-chart", "wh-numbers", "wh-sub", "wh-cap", "wh-assumptions", "wh-rating-hint"]) $(id).textContent = "";
      $("wh-table").tBodies[0].textContent = ""; $("wh-tip").hidden = true;
      return;
    }
    last = { c, r };
    const box = verdict(r.band, r.headline);
    list(box, r.reasons);
    if (r.arrester) {
      const a = r.arrester;
      para(box, `${a.sizeClass ? `PDI size ${a.sizeClass} or larger` : "Ask the maker for a size"}, holding at least ${fmt(a.gasVolume * 1e6, 0)} ml of gas at the rest pressure. ${a.note}`, "Size:");
      para(box, a.position + ".", "Position:");
    }
    if (r.specialist.length) para(box, r.specialist.join(" "), "Get a surge analysis:");
    $("wh-assumptions").textContent = "";
    for (const t of r.assumptions) { const li = document.createElement("li"); li.textContent = t; $("wh-assumptions").appendChild(li); }
    $("wh-rating-hint").textContent = c.rating === null
      ? `Auto takes ${fmt(r.rating / 1e5)} bar for this pipe at ${fmt(c.temperature, 0)} °C. Use the maker’s figure for the weakest part if you have it.` : "Your figure, for the weakest part of the system.";
    const box2 = $("wh-numbers"); box2.textContent = "";
    for (const [k, v, u, key] of [
      ["Rise above rest pressure", fmt(r.surge / 1e5), "bar", true], ["Peak pressure", fmt(r.peakPressure / 1e5), "bar"],
      ["Rise if stopped at once", fmt(r.suddenSurge / 1e5), "bar"], ["Water velocity", fmt(c.velocity, 2), "m/s"],
      ["Wave speed", fmt(r.waveSpeed, 0), "m/s"], ["Pipe period, 2L/a", fmt(r.period * 1000), "ms"]]) {
      const d = document.createElement("div"); d.className = "num" + (key ? " key" : "");
      const a = document.createElement("span"); a.className = "k"; a.textContent = k;
      const b = document.createElement("span"); b.className = "v"; b.textContent = v;
      const s = document.createElement("small"); s.textContent = u; b.appendChild(s);
      d.append(a, b); box2.appendChild(d);
    }
    draw();
  }

  let plot = null;
  function draw() {
    if (!last) return;
    const { c, r } = last, econ = P.isEcon(), svg = $("wh-chart");
    svg.textContent = ""; $("wh-tip").hidden = true;
    const W0 = Math.round(Math.max(320, Math.min(680, svg.getBoundingClientRect().width || 680))), H0 = W0 < 520 ? 310 : 360;
    svg.setAttribute("viewBox", `0 0 ${W0} ${H0}`);
    // from just before the valve moves to a few wave cycles after it shuts
    const end = (r.closureTime + 5 * r.period) * 1000, lead = end * 0.04;
    const xs = [-lead], ys = [r.trace.p[0] / 1e5];
    let parted = -1;
    for (let i = 0; i < r.trace.t.length && r.trace.t[i] * 1000 <= end; i++) {
      if (parted < 0 && r.trace.p[i] <= r.vapour) parted = xs.length;
      xs.push(r.trace.t[i] * 1000); ys.push(r.trace.p[i] / 1e5);
    }
    const vap = r.vapour / 1e5, rest = c.staticPressure / 1e5, limit = rest + H.RULE.surgeLimit / 1e5, rating = r.rating / 1e5;
    const yTicks = niceTicks(Math.floor(Math.min(0, vap < 0 && Math.min(...ys) < 0 ? -1 : 0)), Math.max(rating, limit, ...ys) * 1.04, 6);
    const lo = Math.min(yTicks[0], Math.min(...ys) < 0 ? -1.2 : 0), hi = yTicks[yTicks.length - 1];
    const m = econ ? { l: 8, r: 40, t: 34, b: 44 } : { l: 48, r: 14, t: 26, b: 46 };
    const X = (v) => m.l + (v + lead) / (end + lead) * (W0 - m.l - m.r), Y = (v) => H0 - m.b - (v - lo) / (hi - lo) * (H0 - m.t - m.b);
    const g = el(svg, "g", {}), right = W0 - m.r;
    const xTicks = niceTicks(0, end, W0 < 520 ? 4 : 6, false);
    for (const v of yTicks) {
      if (econ) { el(g, "line", { x1: m.l, x2: W0, y1: Y(v), y2: Y(v), class: v === 0 ? "base" : "grid" }); el(g, "text", { x: W0 - 2, y: Y(v) - 4, "text-anchor": "end" }, String(v)); }
      else { el(g, "line", { x1: m.l - 12, x2: m.l - 8, y1: Y(v), y2: Y(v), class: "axis" }); el(g, "text", { x: m.l - 16, y: Y(v) + 4, "text-anchor": "end" }, String(v)); }
    }
    if (!econ) { el(g, "line", { x1: m.l - 8, x2: m.l - 8, y1: Y(yTicks[0]), y2: Y(hi), class: "axis" }); el(g, "line", { x1: X(0), x2: X(end), y1: H0 - m.b + 8, y2: H0 - m.b + 8, class: "axis" }); }
    el(g, "text", { x: econ ? m.l : 4, y: 12 }, "bar above atmospheric");
    for (const v of xTicks) {
      const y = econ ? H0 - m.b : H0 - m.b + 8;
      el(g, "line", { x1: X(v), x2: X(v), y1: y, y2: y + 4, class: "axis" });
      el(g, "text", { x: X(v), y: y + 19, "text-anchor": "middle" }, String(v));
    }
    el(g, "text", { x: right, y: H0 - 3, "text-anchor": "end" }, "milliseconds after the valve starts to close");
    // reference lines, each named with its number at the right-hand end
    const refs = [[rating, "Pressure rating"], [limit, "Allowed: rest plus 2 bar"], [rest, "At rest"]];
    for (const [v] of refs) el(g, "line", { x1: m.l, x2: right, y1: Y(v), y2: Y(v), class: "wh-ref" });
    const path = (from, to) => { let d = ""; for (let i = from; i < to; i++) d += (d ? "L" : "M") + X(xs[i]).toFixed(1) + " " + Y(Math.max(ys[i], vap)).toFixed(1); return d; };
    const cut = parted < 0 ? xs.length : parted + 1;
    el(g, "path", { d: path(0, cut), class: "s1" });
    if (cut < xs.length) el(g, "path", { d: path(cut - 1, xs.length), class: "wh-after" });
    const halo = "paint-order:stroke;stroke:var(--bg);stroke-width:4px;stroke-linejoin:round";
    for (const [v, name] of refs) {
      const y = name === "At rest" ? Y(v) + 15 : Y(v) - 5;
      el(g, "text", { x: right - 2, y, "text-anchor": "end", class: "lbl", style: halo }, `${name}, ${fmt(v)}`);
    }
    let k = 0; for (let i = 1; i < cut; i++) if (ys[i] > ys[k] + 1e-6) k = i;
    el(g, "circle", { cx: X(xs[k]), cy: Y(ys[k]), r: 4, class: "dot" });
    const late = X(xs[k]) > W0 * 0.6;
    el(g, "text", { x: X(xs[k]) + (late ? -9 : 9), y: Y(ys[k]) - 5, "text-anchor": late ? "end" : "start", class: "lbl", style: halo }, `Peak ${fmt(ys[k])}`);
    const cross = el(g, "line", { y1: m.t, y2: H0 - m.b, class: "cur", visibility: "hidden" });
    plot = { xs, ys, X, Y, W0, cross, m, end, lead, vap, i: k, cut };
    $("wh-sub").textContent = `${c.size}, ${fmt(c.length)} m, ${fmt(c.flow)} l/min; ${H.DEVICES[c.device].label.replace(/ \(.*/, "").toLowerCase()} closing in ${fmt(r.closureTime * 1000, 0)} ms on water at ${fmt(c.temperature, 0)} °C`;
    $("wh-cap").textContent = cut < xs.length
      ? "Simulated. The line is dotted once the pressure reaches the vapour pressure of water: after that the column may part, which this model does not follow, so ignore the later peaks."
      : "Simulated by the method of characteristics. The pulse runs up the pipe, reflects where the pressure is steady and returns after 2L/a.";
    if (r.peakPressure / 1e5 - ys[k] > 0.05) $("wh-cap").textContent += ` The verdict uses the higher closed-form estimate, a peak of ${fmt(r.peakPressure / 1e5)} bar.`;
    const tb = $("wh-table").tBodies[0]; tb.textContent = "";
    const rows = 20;
    for (let j = 0; j <= rows; j++) {
      const i = Math.min(xs.length - 1, 1 + Math.round(j / rows * (xs.length - 2)));
      const tr = tb.insertRow(); tr.insertCell().textContent = fmt(xs[i]); tr.insertCell().textContent = tipText(i);
    }
  }
  const tipText = (i) => (last && plot0(i) <= last.r.vapour / 1e5 ? "at vapour pressure" : fmt(plot0(i), 2));
  const plot0 = (i) => plot.ys[i];

  function showAt(i) {
    if (!plot) return;
    plot.i = Math.max(0, Math.min(plot.xs.length - 1, i));
    const x = plot.X(plot.xs[plot.i]);
    plot.cross.setAttribute("x1", x); plot.cross.setAttribute("x2", x); plot.cross.setAttribute("visibility", "visible");
    const tip = $("wh-tip"), t = tipText(plot.i), scale = $("wh-chart").getBoundingClientRect().width / plot.W0;
    tip.textContent = ""; const b = document.createElement("strong"); b.textContent = t.startsWith("at") ? t : t + " bar";
    tip.append(b, ` at ${fmt(Math.max(0, plot.xs[plot.i]))} ms`); tip.hidden = false;
    const w = tip.offsetWidth; let left = x * scale + 10;
    if (left + w > plot.W0 * scale) left = x * scale - w - 10;
    tip.style.left = Math.max(0, left) + "px"; tip.style.top = "22px";
  }
  function hide() { if (plot) plot.cross.setAttribute("visibility", "hidden"); $("wh-tip").hidden = true; }
  const svg = $("wh-chart");
  svg.addEventListener("pointermove", (e) => {
    if (!plot || !last) return;
    const b = svg.getBoundingClientRect(), px = (e.clientX - b.left) / b.width * plot.W0;
    let lo = 0, hi = plot.xs.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (plot.X(plot.xs[mid]) < px) lo = mid; else hi = mid; }
    showAt(px - plot.X(plot.xs[lo]) < plot.X(plot.xs[hi]) - px ? lo : hi);
  });
  svg.addEventListener("pointerleave", hide);
  svg.addEventListener("focus", () => plot && last && showAt(plot.i));
  svg.addEventListener("blur", hide);
  svg.addEventListener("keydown", (e) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!step || !plot || !last) return;
    e.preventDefault(); showAt(plot.i + step * Math.max(1, Math.round(plot.xs.length / 100)));
  });

  function setView(v) {
    page.dataset.view = v;
    for (const b of document.querySelectorAll("[data-set-view]")) b.setAttribute("aria-pressed", String(b.dataset.setView === v));
    P.redraw(); run();
  }
  for (const b of document.querySelectorAll("[data-set-view]")) b.addEventListener("click", () => {
    setView(b.dataset.setView);
    try { history.replaceState(null, "", b.dataset.setView === "hammer" ? "#water-hammer" : location.pathname + location.search); } catch (e) { /* sandboxed frame */ }
  });
  let timer = null;
  const schedule = () => { clearTimeout(timer); timer = setTimeout(run, 140); };
  $("inputs").addEventListener("input", schedule);
  $("inputs").addEventListener("change", schedule);
  window.addEventListener("deadleg:redraw", () => { if (page.dataset.view === "hammer") draw(); });
  window.addEventListener("resize", () => { if (page.dataset.view === "hammer") draw(); });
  setView(location.hash === "#water-hammer" ? "hammer" : "wait");
})();
