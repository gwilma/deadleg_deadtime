"""Run web/waterhammer_screening.js under Node and compare it with waterhammer/screening.py.

    python web/check_screening_js.py      (needs node)
"""

from __future__ import annotations

import itertools
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from build_waterhammer_page import model_js, screening_js  # noqa: E402

from waterhammer import PRESETS  # noqa: E402
from waterhammer.screening import Case, screen  # noqa: E402

RUNNER = """
const [,, W, S, cases] = process.argv; const M = require(W), H = require(S);
console.log(JSON.stringify(JSON.parse(cases).map(c => {
  const p = M.DATA.presets[c.preset];
  const r = H.screen(Object.assign({}, c, {pipe: M.makePipe(p.od, p.wall, p.material, p.al, p.name)}));
  if (r.closureTimeNeeded === Infinity) r.closureTimeNeeded = null;
  r.tracePeak = Math.max(...r.trace.p); delete r.trace; return r; })));
"""


def cases() -> list[dict]:
    out = [dict(preset=p, length=L, velocity=v, staticPressure=3e5, temperature=T, device=d)
           for p, (L, v), T, d in itertools.product(
               ["copper_15x0.7", "pex_16x2.2", "mlcp_12x1.6", "cpvc_16x1.5"],
               [(3.0, 0.6), (12.0, 1.7)], [12.0, 60.0], ["solenoid", "lever_mixer", "float_valve"])]
    out += [dict(preset="pb_15x1.9", length=70.0, velocity=1.1, staticPressure=6.5e5, temperature=10.0, device="pump_stop"),
            dict(preset="stainless_15x0.6", length=8.0, velocity=1.4, staticPressure=5e5, temperature=20.0,
                 device="custom", customClosureTime=0.03, gasFraction=0.001, fixtureUnits=40, rating=16e5)]
    return out


def python(c: dict) -> dict:
    r = screen(Case(PRESETS[c["preset"]], c["length"], c["velocity"], c["staticPressure"], c["temperature"],
                    c["device"], c.get("customClosureTime"), c.get("rating"), gas_fraction=c.get("gasFraction", 0.0),
                    fixture_units=c.get("fixtureUnits", 1)))
    a = r.arrester
    return {
        "band": r.band, "headline": r.headline, "reasons": r.reasons, "assumptions": r.assumptions,
        "specialist": r.specialist, "waveSpeed": r.wave_speed, "period": r.period, "suddenSurge": r.sudden_surge,
        "surge": r.surge, "typicalSurge": r.typical_surge, "minimumPressure": r.minimum_pressure, "rating": r.rating,
        "columnSeparation": r.column_separation, "velocityAllowed": r.velocity_allowed,
        "closureTimeNeeded": r.closure_time_needed if math.isfinite(r.closure_time_needed) else None,
        "arrester": a and {"sizeClass": a.size_class, "gasVolume": a.gas_volume, "position": a.position, "note": a.note},
        "tracePeak": max(r.trace[1]),
    }


def same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(a, dict):
        return isinstance(b, dict) and all(same(v, b[k]) for k, v in a.items())
    return a == b


def main() -> int:
    cs = cases()
    with tempfile.TemporaryDirectory() as d:
        w, s, r = (Path(d) / n for n in ("waterhammer.js", "screening.js", "run.js"))
        w.write_text(model_js()), s.write_text(screening_js()), r.write_text(RUNNER)
        js = json.loads(subprocess.run(["node", r, w, s, json.dumps(cs)], capture_output=True, text=True, check=True).stdout)
    bad, bands = 0, {}
    for c, j in zip(cs, js, strict=True):
        p = python(c)
        bands[p["band"]] = bands.get(p["band"], 0) + 1
        for k, v in p.items():
            if not same(v, j[k]):
                bad += 1
                print(c, k, "python", v, "js", j[k])
    print(f"{len(cs)} cases, bands {bands}, {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
