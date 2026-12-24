"""Why did hot copper surge less than theory in the NAHB (2009) tests?

    python examples/hot_copper.py   -> results/waterhammer/hot_copper.csv and tables on screen

Data: examples/data/nahb_traces.csv, taken from the vector drawings in Figures 3B, 4B and 5B of
"Surge Pressure in Plumbing Pipe Materials" (NAHB Research Center, March 2009). The peaks match
those printed in the report to about 1 psi. Findings: docs/water-hammer.md, section 4.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_waterhammer_measured import COLD, FLOWS, GPM, HOT, LENGTH, MEASURED, PIPES, PSI  # noqa: E402

from waterhammer import simulate_moc, wave_speed  # noqa: E402
from waterhammer.gas_cushion import (  # noqa: E402
    friction_loss,
    gas_volume_from_ringing,
    peak_times,
    ringing_period,
    simulate_gas_pocket,
)
from waterhammer.properties import water_density  # noqa: E402

STATIC = 60 * PSI


def traces() -> dict[tuple[str, str], tuple[list[float], list[float]]]:
    out = defaultdict(lambda: ([], []))
    with (ROOT / "examples" / "data" / "nahb_traces.csv").open() as fh:
        for r in csv.DictReader(fh):
            t, p = out[r["test"], r["pipe"]]
            t.append(float(r["time_ms"]) / 1e3), p.append(float(r["pressure_psi"]) * PSI)
    return dict(out)


def flowing(t, p) -> float:
    """Pressure at the valve before it shuts, Pa."""
    return median(x for s, x in zip(t, p) if s < 0.42)


def first_pulse(t, p) -> tuple[float, float, float]:
    """Width at half height (s), impulse above static (Pa s) and peak (Pa) of the first pulse."""
    i = peak_times(t, p)[0]
    j = k = i
    while p[j] > STATIC:
        j -= 1
    while p[k] > STATIC:
        k += 1
    dt, half = t[1] - t[0], (p[i] + STATIC) / 2
    return sum(x > half for x in p[j:k]) * dt, sum(x - STATIC for x in p[j:k]) * dt, p[i]


def closing_times() -> list[float]:
    """The closing time that reproduces each COLD copper peak: the hot tests play no part."""
    out = []
    for gpm, psi in zip(FLOWS, MEASURED["copper", COLD]):
        low, high = 0.0095, 0.03
        for _ in range(14):
            mid = (low + high) / 2
            peak = simulate_moc(PIPES["copper"], LENGTH, gpm * GPM, STATIC, COLD, mid, periods_after=2).peak_gauge_pa
            low, high = (mid, high) if peak > psi * PSI else (low, mid)
        out.append(high)
    return out


def rise_ratios(pipe: str, gas_ml: float, closures: list[float]) -> list[float]:
    """Predicted / measured first rise above static, hot water, one per flow."""
    out = []
    for gpm, psi, tc in zip(FLOWS, MEASURED[pipe, HOT], closures):
        _, p = simulate_gas_pocket(PIPES[pipe], LENGTH, gpm * GPM, STATIC, HOT, tc, gas_ml * 1e-6)
        out.append((max(p) - STATIC) / ((psi - 60) * PSI))
    return out


def ringing_volume(test: str, pipe: str, gpm: float, trace) -> tuple[float, float]:
    """Measured ringing period (s) and the gas volume (m3 at 60 psi) that gives it."""
    period, p0 = ringing_period(*trace), flowing(*trace)
    supply = p0 + friction_loss(PIPES[pipe], LENGTH, gpm * GPM, HOT)
    return period, gas_volume_from_ringing(PIPES[pipe], LENGTH, gpm * GPM, supply, HOT, 0.010, period, STATIC)


def main() -> None:
    data = traces()
    print("1. First pulse, hot water: is momentum missing?")
    print("   test          pipe    width ms  solid-water 2L/a ms  impulse / (rho L v); 2 = full stop and rebound")
    for (test, pipe), tr in data.items():
        if not test.startswith("hot"):
            continue
        gpm = float(test[4:-3])
        width, impulse, _ = first_pulse(*tr)
        v = gpm * GPM / PIPES[pipe].bore_area
        print(f"   {test:12} {pipe:7} {width * 1e3:7.1f} {2 * LENGTH / wave_speed(PIPES[pipe], HOT) * 1e3:14.1f}"
              f" {impulse / (water_density(HOT) * LENGTH * v):20.2f}")
    print("2. Gas volume from the ringing period alone")
    for (test, pipe), tr in data.items():
        if test.startswith("hot"):
            period, vol = ringing_volume(test, pipe, float(test[4:-3]), tr)
            solid = 4 * LENGTH / wave_speed(PIPES[pipe], HOT)
            print(f"   {test:12} {pipe:7} rings every {period * 1e3:4.0f} ms (solid water {solid * 1e3:3.0f}) -> {vol * 1e6:.1f} ml")
    closures = closing_times()
    print("3. Closing times from the cold copper peaks, ms:", [round(c * 1e3, 1) for c in closures])
    rows = []
    for pipe in PIPES:
        for label, ml, tcs in (("no gas, 10 ms", 0, [0.010] * 5), ("no gas", 0, closures), ("3 ml gas", 3, closures)):
            r = rise_ratios(pipe, ml, tcs)
            rows.append([pipe, label, *[round(x, 2) for x in r], round(mean(r), 2)])
    print("4. Predicted / measured first rise, hot water, at", FLOWS, "gpm and mean")
    for r in rows:
        print("  ", r)
    out = ROOT / "results" / "waterhammer" / "hot_copper.csv"
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pipe", "case", *[f"{f:g}_gpm" for f in FLOWS], "mean"])
        w.writerows(rows)
    print("wrote", out)


if __name__ == "__main__":
    main()
