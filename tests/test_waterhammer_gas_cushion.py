"""The gas-cushion diagnostic, and what it says about the NAHB (2009) hot copper tests."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

import hot_copper as hc  # noqa: E402

from waterhammer import simulate_moc, wave_speed  # noqa: E402
from waterhammer.gas_cushion import ringing_period, simulate_gas_pocket  # noqa: E402
from waterhammer.properties import P_ATM, water_density  # noqa: E402

CU, Q = hc.PIPES["copper"], 2.5 * hc.GPM


@pytest.fixture(scope="module")
def data():
    return hc.traces()


def test_no_gas_agrees_with_the_main_model():
    _, p = simulate_gas_pocket(CU, hc.LENGTH, Q, hc.STATIC, hc.HOT, 0.01, 0.0, reaches=20)
    main = simulate_moc(CU, hc.LENGTH, Q, hc.STATIC, hc.HOT, 0.01, reaches=20)
    assert max(p) == pytest.approx(main.peak_gauge_pa, rel=1e-6)


def test_ringing_tends_to_mass_on_a_gas_spring():
    """A big pocket and a small flow: period 2 pi sqrt(rho L V / (n p A)), worked by hand."""
    v0, n = 50e-6, 1.2
    t, p = simulate_gas_pocket(CU, hc.LENGTH, Q / 20, hc.STATIC, hc.HOT, 0.0, v0, gas_index=n, duration=1.0)
    hand = 2 * math.pi * math.sqrt(water_density(hc.HOT) * hc.LENGTH * v0 / (n * (hc.STATIC + P_ATM) * CU.bore_area))
    assert ringing_period(t, p) == pytest.approx(hand, rel=0.04)


def test_extracted_traces_match_the_printed_peaks(data):
    for (test, pipe), psi in {("hot_2.5gpm", "copper"): 180.6, ("hot_2.5gpm", "pex1"): 113.3,
                              ("cold_2.5gpm", "copper"): 238.5, ("hot_6gpm", "copper"): 306}.items():
        assert max(data[test, pipe][1]) / hc.PSI == pytest.approx(psi, abs=2.5)


def test_hot_copper_rings_far_too_slowly_for_solid_water(data):
    measured = ringing_period(*data["hot_2.5gpm", "copper"])
    assert measured == pytest.approx(0.101, abs=0.003)
    assert measured > 5 * 4 * hc.LENGTH / wave_speed(CU, hc.HOT)


@pytest.mark.parametrize("pipe", ["copper", "cpvc", "pex1", "pex2"])
@pytest.mark.parametrize("gpm", [2.5, 6])
def test_no_momentum_is_missing_from_the_hot_pulses(data, pipe, gpm):
    """Full stop and rebound of the column gives 2 rho L v, whatever the shape of the pulse."""
    _, impulse, _ = hc.first_pulse(*data[f"hot_{gpm:g}gpm", pipe])
    v = gpm * hc.GPM / hc.PIPES[pipe].bore_area
    # reading "above static" off a drifting baseline costs some accuracy: 1.86 to 2.35 observed
    assert 1.8 < impulse / (water_density(hc.HOT) * hc.LENGTH * v) < 2.4


@pytest.mark.parametrize("pipe", ["copper", "cpvc", "pex1", "pex2"])
def test_every_pipe_rings_as_if_about_3_ml_of_gas_were_trapped(data, pipe):
    _, volume = hc.ringing_volume("hot_2.5gpm", pipe, 2.5, data["hot_2.5gpm", pipe])
    assert volume == pytest.approx(3.1e-6, abs=0.6e-6)


def test_3_ml_of_gas_closes_most_of_the_hot_copper_gap():
    closures = hc.closing_times()  # from the cold tests only
    without, with_gas = (hc.rise_ratios("copper", ml, closures) for ml in (0, 3))
    assert sum(without) / 5 > 1.4
    assert sum(with_gas) / 5 == pytest.approx(1.0, abs=0.12)
    assert all(abs(r - 1) < 0.2 for r in with_gas[:4])
    assert with_gas[4] > 1.4  # 6 gpm is NOT explained: keep this visible


def test_the_same_gas_barely_touches_pex():
    closures = hc.closing_times()
    for a, b in zip(hc.rise_ratios("pex1", 0, closures), hc.rise_ratios("pex1", 3, closures)):
        assert b == pytest.approx(a, rel=0.03)
