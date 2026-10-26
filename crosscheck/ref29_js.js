// node crosscheck/ref29_js.js results/ref29/ref29_delivery_times.csv [nx nr axial airArea]
// Runs the 46 Ref 29 tests through the JS port, prints the time to 45 C next to Python's.
const D = require("../web/deadleg.js");
const fs = require("fs");
const [csv, nx = "250", nr = "6", axial = "1", air = "inf"] = process.argv.slice(2);
const lines = fs.readFileSync(csv, "utf8").trim().split("\n");
const head = lines[0].split(",");
const rows = lines.slice(1).map((l) => Object.fromEntries(l.split(",").map((v, i) => [head[i], v])));
let maxd = 0, t0 = Date.now();
const out = [];
for (const r of rows) {
  const L = +r.length_m, Q = +r.flow_l_per_min, H = +r.H_s;
  const P = D.pipeGeometry({ od: r.OD_mm / 1000, wall: r.wall_mm / 1000, material: "mlcp" });
  const C = P.Ai * L / (Q / 60000);
  const res = D.simulate({ pipe: { od: r.OD_mm / 1000, wall: r.wall_mm / 1000, material: "mlcp" }, length: L, flow: Q,
    duration: H + 3 * C + 90, T0: 19, Tin: 50, inletDelay: H, airArea: air === "inf" ? Infinity : +air,
    nx: +nx, nr: +nr, axial: axial === "1" });
  const t = res.timeToReach(45);
  maxd = Math.max(maxd, Math.abs(t - +r.model_s));
  out.push([r.manufacturer, r.OD_mm, L, Q, +r.model_s, +t.toFixed(3)]);
}
console.log(out.map((o) => o.join("\t")).join("\n"));
console.log("max |JS - Python| =", maxd.toFixed(3), "s;", Date.now() - t0, "ms");
