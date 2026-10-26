"""Write excel/ref29_tests.csv: the 46 FairHeat (Ref 29) tests with the model's predictions.

    python crosscheck/ref29_tables.py

Columns: the test inputs and the measured time to 45 degC (first 5 s probe
reading at or above 45 degC), the full Python model (from
results/ref29/ref29_delivery_times.csv: 250 cells, 6 wall layers, air held at
19 degC; and the 1.5 m x 0.3 m enclosed-air run), the Python model on the
workbook's grid (40 cells, 5 layers, no axial conduction, 360 steps), and the
paper's own regression. The workbook and the web page both read this file.
"""
import csv
import math
from pathlib import Path

from deadleg import MLCP, Pipe, Scenario, simulate

ROOT = Path(__file__).resolve().parent.parent
T0, T_SUPPLY = 19.0, 50.0


def grid_time(od, wall, L, Q, H):
    pipe = Pipe(od / 1e3, wall / 1e3, MLCP)
    dt = (L / 40) / (Q / 60000 / pipe.bore_area)
    sc = Scenario(pipe, L, Q, duration=360 * dt, T_initial=T0,
                  T_inlet=([0.0, H - 1e-3, H + 1e-3, 1e5], [T0, T0, T_SUPPLY, T_SUPPLY]),
                  air_volume=math.inf, n_axial=40, n_radial=5, wall_axial_conduction=False)
    return simulate(sc).time_to_reach(45.0)


def main():
    full = list(csv.DictReader(open(ROOT / "results/ref29/ref29_delivery_times.csv")))
    air = list(csv.DictReader(open(ROOT / "results/ref29_air_1.5x0.3m/ref29_delivery_times.csv")))
    out = []
    for i, (r, a) in enumerate(zip(full, air), 1):
        od, wall, L, Q, H = (float(r[k]) for k in ("OD_mm", "wall_mm", "length_m", "flow_l_per_min", "H_s"))
        assert (od, L, Q) == (float(a["OD_mm"]), float(a["length_m"]), float(a["flow_l_per_min"]))
        out.append({
            "test": i, "manufacturer": r["manufacturer"], "OD_mm": od, "wall_mm": wall, "length_m": L,
            "flow_lpm": Q, "H_s": H, "measured_s": float(r["measured_s"]),
            "model_full_s": float(r["model_s"]), "model_air_1.5x0.3_s": float(a["model_s"]),
            "model_grid_s": round(grid_time(od, wall, L, Q, H), 3),
            "paper_formula_s": float(r["paper_formula_s"]),
        })
    path = ROOT / "excel/ref29_tests.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    d = [abs(o["model_grid_s"] - o["model_full_s"]) for o in out]
    print(f"wrote {path}; workbook grid vs full model: max {max(d):.2f} s, mean {sum(d) / len(d):.2f} s")


if __name__ == "__main__":
    main()
