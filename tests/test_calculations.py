"""Spot checks of individual calculations against published or hand-worked figures."""

import csv
import math
from pathlib import Path

import pytest

from deadleg import PRESETS, Scenario, simulate
from deadleg import correlations as corr
from deadleg import properties as p
from deadleg.io import compare


# Water at 3 bar, IAPWS-95 / IAPWS viscosity and conductivity formulations
# (as computed by CoolProp). properties.py claims about 1 % over 5-95 degC.
WATER = {20: (998.30, 4183.4, 1.0015e-3, 0.5981),
         50: (988.12, 4180.9, 0.5466e-3, 0.6407),
         80: (971.88, 4196.3, 0.3541e-3, 0.6671)}


@pytest.mark.parametrize("T", WATER)
def test_water_density_viscosity_conductivity_match_iapws(T):
    rho, _, mu, k = WATER[T]
    assert p.water_density(T) == pytest.approx(rho, rel=0.001)
    assert p.water_viscosity(T) == pytest.approx(mu, rel=0.01)
    assert p.water_conductivity(T) == pytest.approx(k, rel=0.01)


@pytest.mark.parametrize("T", [
    20,
    50,
    pytest.param(80, marks=pytest.mark.xfail(
        strict=True, reason="known defect: the cp polynomial reads 3 % high at 80 degC (8.5 % at 95 degC)")),
])
def test_water_specific_heat_matches_iapws(T):
    assert p.water_cp(T) == pytest.approx(WATER[T][1], rel=0.002)


# Dry air at 1 atm (CoolProp, Lemmon et al.).
@pytest.mark.parametrize("T, rho, cp, k, nu", [
    (20, 1.2046, 1006.1, 0.02587, 1.511e-5),
    (60, 1.0596, 1008.0, 0.02880, 1.897e-5),
])
def test_air_properties_match_published(T, rho, cp, k, nu):
    assert p.air_density(T) == pytest.approx(rho, rel=0.002)
    assert p.air_cp(T) == pytest.approx(cp, rel=0.005)
    assert p.air_conductivity(T) == pytest.approx(k, rel=0.01)
    assert p.air_kinematic_viscosity(T) == pytest.approx(nu, rel=0.01)


def test_gnielinski_hand_worked():
    # Re = 1e4, Pr = 7: f = (0.790 ln Re - 1.64)^-2 = 0.031480;
    # Nu = (f/8)(Re-1000)Pr / (1 + 12.7 sqrt(f/8)(Pr^(2/3)-1)) = 247.9 / 3.119 = 79.5
    assert corr.internal_nusselt(1.0e4, 7.0) == pytest.approx(79.5, abs=0.1)
    # half way through the transition range: mean of 3.66 and 79.5
    assert corr.internal_nusselt(6150.0, 7.0) == pytest.approx(41.58, abs=0.1)


def test_churchill_chu_hand_worked():
    # 12 mm pipe, surface 55 degC in 20 degC air. Air at the 37.5 degC film:
    # k = 0.02717 W/mK, nu = 1.676e-5 m2/s, Pr = 0.706, so Ra = g beta dT D^3 Pr / nu^2 = 4800;
    # Nu = (0.60 + 0.387 Ra^(1/6) / 1.205)^2 = 3.683; h = Nu k / D = 8.34 W/m2K
    assert corr.natural_convection_htc(55.0, 20.0, 0.012) == pytest.approx(8.34, rel=0.02)


def test_radiation_coefficient_hand_worked():
    # 0.9 x 5.670374e-8 x (313.15^2 + 293.15^2) x (313.15 + 293.15) = 5.693 W/m2K
    assert corr.radiation_htc(40.0, 20.0, 0.9) == pytest.approx(5.693, abs=0.002)


def test_copper_tube_water_content():
    # EN 1057 tables: 10 x 0.6 mm holds 0.061 l/m, 12 x 0.6 mm 0.092 l/m
    assert PRESETS["copper_10x0.6"].water_volume_per_m * 1000 == pytest.approx(0.061, abs=0.0005)
    assert PRESETS["copper_12x0.6"].water_volume_per_m * 1000 == pytest.approx(0.092, abs=0.0005)


def test_volume_run_off_is_flow_times_time():
    r = simulate(Scenario(PRESETS["copper_10x0.6"], 5.0, 3.0, duration=20.0, n_axial=100))
    # 3 l/min = 0.05 l/s
    assert r.volume_to_reach(45.0) == pytest.approx(0.05 * r.time_to_reach(45.0), abs=1e-3)


def test_compare_statistics_hand_worked():
    r = simulate(Scenario(PRESETS["copper_10x0.6"], 1.0, 3.0, duration=10.0, n_axial=20))
    t = [1.0, 5.0]
    model = r.outlet_at(t)
    out = compare(r, t, [model[0] - 3.0, model[1] + 4.0], thresholds=())
    assert out["bias_C"] == pytest.approx(-0.5)
    assert out["rmse_C"] == pytest.approx(math.sqrt(12.5))
    assert out["max_abs_C"] == pytest.approx(4.0)


def test_ref29_regression_and_error_statistics(tmp_path, monkeypatch):
    """Test 1 of the field trial (12 mm x 25 m, 4 l/min) through the validation script,
    with made-up measurements so that no trial data is needed."""
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "examples"))
    from ref29_validation import run

    # pipe contents pi 4.4^2 mm2 x 25 m = 1.5205 l, clear time C = 22.81 s at 4 l/min
    row = {"manufacturer": "A", "OD_mm": 12, "wall_mm_table1": 1.6, "length_m": 25, "flow_l_per_min": 4,
           "H_s_table2": 8.4, "C_s_clear_time_calc": 22.81, "time_to_45C_s": 60, "result_vs_45s": "fail"}
    rows = [row, {**row, "manufacturer": "B"}]
    with open(tmp_path / "delivery_time_tests.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        w.writeheader()
        w.writerows(rows)
    for name, tcol in (("5m", "time_s"), ("25m", "time_s_shifted_minus5_recommended")):
        (tmp_path / f"fig{3 if name == '5m' else 4}_trace_mfrB_14p2mm_6lpm_{name}.csv").write_text(
            f"{tcol},outlet_temp_C_approx\n0,19\n90,49\n")
    out_rows, stats, _ = run(tmp_path, tmp_path / "out", T_supply=50.0)
    # H + C + 1.262 x (wall mass 1.3265 kg) / (4/60 l/s) = 8.4 + 22.81 + 25.11 = 56.32 s
    assert out_rows[0]["paper_formula_s"] == pytest.approx(56.32, abs=0.01)
    # errors are against the middle of the 5 s reading window: 56.32 - 57.5
    assert stats["A_paper_formula"]["bias_s"] == pytest.approx(-1.18, abs=0.01)
    assert stats["A_paper_formula"]["rmse_s"] == pytest.approx(1.18, abs=0.01)
