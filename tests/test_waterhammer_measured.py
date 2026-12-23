"""The water hammer model against published measurements and independent solutions.

NAHB Research Center (2009), "Surge Pressure in Plumbing Pipe Materials", as tabulated in
the PPI/PPFA PEX design guide (Tables 8.7 and 8.8): first-peak gauge pressure in psi,
including 60 psi static, at a fast solenoid valve ending a 20 ft run of nominal 1/2 in pipe.
Values from Tables 1 and 2 of the report. Its Table 4 gives 149 and 109 psi for hot CPVC and
PE-X 2 at 2.5 gpm, where Table 2 gives 157 and 122; Table 2 is used.
"""

import pytest

from waterhammer import MATERIALS, VALVE_CLOSURE_TIMES, Pipe, arrester_volume, simulate_moc, wave_speed
from waterhammer.properties import P_ATM, WallMaterial

PSI, GPM = 6894.757, 3.785411784 / 60_000
LENGTH = 20 * 0.3048
FLOWS = (2, 2.5, 3, 4, 6)
COLD, HOT = (54 - 32) / 1.8, (130 - 32) / 1.8
# CTS 1/2 in: outside diameter 0.625 in; Type L copper, SDR 11 CPVC, SDR 9 PE-X walls
PIPES = {
    "copper": Pipe(15.875, 1.016, MATERIALS["copper"]),
    "cpvc": Pipe(15.875, 1.443, MATERIALS["cpvc"]),
    "pex1": Pipe(15.875, 1.778, MATERIALS["pex"]),
    "pex2": Pipe(15.875, 1.778, MATERIALS["pex"]),
}
MEASURED = {
    ("copper", COLD): (194, 239, 266, 318, 422),
    ("cpvc", COLD): (155, 173, 201, 222, 296),
    ("pex1", COLD): (143, 168, 177, 212, 274),
    ("pex2", COLD): (136, 150, 169, 193, 244),
    ("copper", HOT): (149, 181, 204, 250, 306),
    ("cpvc", HOT): (142, 157, 174, 203, 252),
    ("pex1", HOT): (108, 113, 124, 141, 175),
    ("pex2", HOT): (113, 122, 123, 141, 174),
}


def ratios(name, temp):
    """Predicted / measured surge above static, one per flow rate."""
    out = []
    for gpm, psi in zip(FLOWS, MEASURED[name, temp], strict=True):
        r = simulate_moc(PIPES[name], LENGTH, gpm * GPM, 60 * PSI, temp, VALVE_CLOSURE_TIMES["solenoid"])
        out.append((r.peak_gauge_pa - 60 * PSI) / ((psi - 60) * PSI))
    return out


@pytest.mark.parametrize("name", ["copper", "cpvc", "pex1", "pex2"])
def test_cold_surge_against_nahb(name):
    r = ratios(name, COLD)
    assert sum(r) / len(r) == pytest.approx(1.0, abs=0.20)
    assert min(r) > 0.75 and max(r) < 1.35


@pytest.mark.parametrize("name, low, high", [("copper", 1.4, 1.8), ("cpvc", 0.8, 1.05), ("pex1", 0.95, 1.3), ("pex2", 0.85, 1.3)])
def test_hot_surge_against_nahb(name, low, high):
    # Hot copper measured about 0.6 of theory, unexplained: the model errs on the high (safe) side.
    r = ratios(name, HOT)
    assert low < sum(r) / len(r) < high


def test_copper_beats_plastic_at_every_flow():
    for gpm in FLOWS:
        peak = {n: simulate_moc(p, LENGTH, gpm * GPM, 60 * PSI, COLD, 0.01).peak_gauge_pa for n, p in PIPES.items()}
        assert peak["copper"] > peak["cpvc"] > peak["pex1"]


@pytest.mark.parametrize("od, wall, modulus, temp, measured", [
    # Bergant & Simpson rig, Adelaide: 22 mm bore, 1.6 mm wall, measured 1319 m/s
    (25.2, 1.6, 117e9, 20, 1319),
    # Adamkowski & Lewandowski (2006): 16 mm bore, 1 mm wall, measured 1298 m/s
    (18.0, 1.0, 117e9, 20, 1298),
])
def test_copper_wave_speed_against_laboratory_rigs(od, wall, modulus, temp, measured):
    pipe = Pipe(od, wall, WallMaterial("copper", [(0, modulus)], 0.34, 1.5e-6))
    assert wave_speed(pipe, temp) == pytest.approx(measured, rel=0.03)


ESSLINGEN = Pipe(15, 1.0, MATERIALS["copper"])  # 13 mm bore, 9 m long, water at 15 C


def esslingen_peak(flow_l_min, closure):
    """Peak at the tap, bar, with 3 bar flow pressure there before it shuts."""
    q = flow_l_min / 60_000
    friction = 3e5 - simulate_moc(ESSLINGEN, 9.0, q, 3e5, 15, closure).valve_gauge_pa[0]
    return simulate_moc(ESSLINGEN, 9.0, q, 3e5 + friction, 15, closure).peak_gauge_pa / 1e5


def test_slammed_mixer_taps_exceed_10_bar():
    """SBZ/Esslingen (2021): slammed in 20 ms, more than half of 32 mixers passed 10 bar."""
    assert esslingen_peak(6, 0.02) > 9.5
    assert 12 < esslingen_peak(9, 0.02) < 24


def test_typical_mixer_time_matches_the_100_ms_tests():
    """Same tests, 100 ms lever travel: only a few taps stayed under 7 bar and one passed 10 bar."""
    assert 7 < esslingen_peak(12, VALVE_CLOSURE_TIMES["single_lever_mixer"]) < 10


def rise_with_arrester(v0, rho, area, length, v, p_static, n):
    """Integrate the rigid water column against a gas cushion until it stops."""
    p0 = p_static + P_ATM
    vol, p, dt = v0, p0, 2e-6
    while v > 0:
        v -= (p - p0) / (rho * length) * dt
        vol -= area * v * dt
        p = p0 * (v0 / vol) ** n
    return p - p0


@pytest.mark.parametrize("n", [1.0, 1.2, 1.4])
def test_arrester_volume_holds_the_rise_to_the_limit(n):
    case = (985.0, 6.08e-5, 8.0, 1.64, 3e5)
    v0 = arrester_volume(*case, 2e5, n)
    assert rise_with_arrester(v0, *case, n) == pytest.approx(2e5, rel=0.01)
