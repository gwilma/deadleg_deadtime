"""Three-band water hammer screening: hand calculations, bands and properties (SI units)."""

import math
from dataclasses import replace

import pytest

from waterhammer import PRESETS, Pipe
from waterhammer.screening import (
    ARRESTER,
    DEVICES,
    NONE,
    REDUCE,
    Case,
    pressure_rating,
    screen,
    wave_speed_with_gas,
)

CU15, CU22, PEX15, CPVC = (PRESETS[k] for k in ("copper_15x0.7", "copper_22x0.9", "pex_16x2.2", "cpvc_16x1.5"))
BASE = Case(pipe=CU15, length=6.0, velocity=1.0, static_pressure=3e5, temperature=55.0, device="solenoid")


# --- hand calculations -------------------------------------------------------

def test_hand_calculation_copper():
    """15 x 0.7 copper, 20 C, 1 m/s, worked by hand in docs/water-hammer.md, section 2."""
    r = screen(replace(BASE, temperature=20.0))
    # K/rho = 1482.3^2; D/e = 13.6/0.7 = 19.43; psi = 0.978; E = 116.6 GPa -> a = 1273 m/s
    assert r.wave_speed == pytest.approx(1273, abs=3)
    assert r.period == pytest.approx(2 * 6 / 1273, rel=0.003)
    assert r.sudden_surge == pytest.approx(998.2 * 1273 * 1.0, rel=0.003)  # 12.7 bar


def test_pipe_period_is_two_l_over_a():
    r = screen(BASE)
    assert r.period == pytest.approx(2 * BASE.length / r.wave_speed)


def test_published_example_two_inch_copper():
    """Published example: 2 in Type L copper (50.4 mm bore, 1.78 mm wall, E 117 GPa) -> 1190 m/s.

    That source uses the thin-wall formula with no restraint term; ours is within 3%."""
    r = screen(replace(BASE, pipe=Pipe(54.0, 1.78, PRESETS["copper_15x0.7"].material), temperature=20.0))
    assert r.wave_speed == pytest.approx(1190, rel=0.03)


def test_published_example_copper_at_2_26_m_s():
    """SBZ (2021): 15 x 1 copper at 18 l/min, 2.26 m/s, wave speed 1284 m/s, stopped at once -> 29.0 bar."""
    r = screen(replace(BASE, pipe=Pipe(15, 1.0, CU15.material), velocity=18 / 60_000 / 1.3273e-4, temperature=15.0))
    assert r.wave_speed == pytest.approx(1284, rel=0.03)
    assert r.sudden_surge == pytest.approx(29.0e5, rel=0.03)


def test_typical_solenoid_time_just_meets_the_appliance_valve_standard():
    """IEC 60730-2-8: from 6 bar static and at most 2 m/s, the peak must stay within 9 bar."""
    r = screen(replace(BASE, pipe=Pipe(15, 1.0, CU15.material), length=9.0, velocity=2.0, static_pressure=6e5,
                       temperature=15.0, rating=30e5))
    assert r.typical_surge == pytest.approx(3e5, rel=0.03)


# --- bands -------------------------------------------------------------------

def test_gentle_case_needs_nothing():
    r = screen(replace(BASE, velocity=0.5, length=3.0, device="screw_down"))
    assert r.band == NONE and r.arrester is None
    assert r.reasons


def test_solenoid_on_fast_copper_needs_an_arrester():
    r = screen(replace(BASE, velocity=1.5))
    assert r.band == ARRESTER
    assert r.arrester.size_class == "A" and "valve" in r.arrester.position
    assert r.arrester.gas_volume > 0


def test_lever_tap_can_be_slowed():
    r = screen(replace(BASE, velocity=1.0, device="lever_mixer"))
    assert r.band == REDUCE
    assert r.closure_time < r.closure_time_needed <= 1.0


def test_modest_velocity_cut_is_preferred_to_an_arrester():
    just_over = replace(BASE, pipe=PEX15, length=10.0)
    limit = screen(replace(just_over, velocity=2.0)).velocity_allowed
    assert screen(replace(just_over, velocity=0.98 * limit)).band == NONE
    assert screen(replace(just_over, velocity=1.5 * limit)).band == REDUCE
    assert screen(replace(just_over, velocity=2.5 * limit)).band == ARRESTER


def test_peak_over_the_rating_cannot_rely_on_gentle_hands():
    r = screen(replace(BASE, velocity=2.0, device="lever_mixer", rating=8e5))
    assert r.peak_pressure > 8e5 and r.band == ARRESTER


def test_arrester_goes_up_a_size_above_65_psi():
    low = screen(replace(BASE, velocity=1.5, static_pressure=4.0e5))
    high = screen(replace(BASE, velocity=1.5, static_pressure=5.0e5))
    assert (low.arrester.size_class, high.arrester.size_class) == ("A", "B")


def test_specialist_flags():
    assert not screen(BASE).specialist
    assert any("pump" in s for s in screen(replace(BASE, device="pump_stop")).specialist)
    assert any("long" in s for s in screen(replace(BASE, length=60.0)).specialist)
    assert screen(replace(BASE, velocity=2.0)).column_separation
    assert not screen(replace(BASE, velocity=0.1)).column_separation


# --- properties --------------------------------------------------------------

PIPES = [CU15, CU22, PEX15, CPVC, PRESETS["pb_15x1.9"], PRESETS["mlcp_16x2.0"], PRESETS["stainless_15x0.6"]]


@pytest.mark.parametrize("pipe", PIPES, ids=lambda p: p.name)
@pytest.mark.parametrize("closure", [0.0, 0.02, 0.1])
def test_surge_rises_with_velocity(pipe, closure):
    surges = [screen(replace(BASE, pipe=pipe, velocity=v, device="custom", custom_closure_time=closure)).surge
              for v in (0.25, 0.5, 1.0, 1.5, 2.0)]
    assert surges == sorted(surges) and len(set(surges)) == len(surges)


@pytest.mark.parametrize("pipe", PIPES, ids=lambda p: p.name)
@pytest.mark.parametrize("length", [1.0, 6.0, 20.0])
@pytest.mark.parametrize("temperature", [10.0, 60.0])
def test_slower_closure_never_exceeds_sudden(pipe, length, temperature):
    case = replace(BASE, pipe=pipe, length=length, temperature=temperature, device="custom")
    sudden = screen(replace(case, custom_closure_time=0.0)).surge
    last = sudden
    for tc in (0.005, 0.02, 0.05, 0.2):
        s = screen(replace(case, custom_closure_time=tc)).surge
        assert s <= sudden * (1 + 1e-9)
        assert s <= last * 1.01  # and falls, apart from time-step noise
        last = s


def test_stiffer_wall_gives_a_faster_wave():
    m = CU15.material
    speeds = [screen(replace(BASE, pipe=Pipe(15, 0.7, replace(m, modulus=[(0, e)])))).wave_speed
              for e in (1e9, 5e9, 50e9, 117e9, 200e9)]
    assert speeds == sorted(speeds)
    assert speeds[-1] < 1550  # never faster than sound in water


def test_material_order():
    a = [screen(replace(BASE, pipe=Pipe(15, 1.9, PRESETS[k].material))).wave_speed
         for k in ("pb_15x1.9", "pex_16x2.2", "cpvc_16x1.5", "copper_15x0.7", "stainless_15x0.6")]
    assert a == sorted(a)


def test_plastic_softens_with_heat():
    for p in (PEX15, CPVC, PRESETS["pb_15x1.9"]):
        assert wave_speed_with_gas(p, 70.0, 4e5, 0.0) < wave_speed_with_gas(p, 10.0, 4e5, 0.0)


def test_entrained_gas_slows_the_wave():
    speeds = [wave_speed_with_gas(CU15, 20.0, 4e5, g) for g in (0.0, 1e-4, 1e-3, 1e-2)]
    assert speeds == sorted(speeds, reverse=True)
    assert speeds[0] == pytest.approx(1273, abs=3)
    # hand check at 0.1% gas, 4 bar abs: 1/(rho a^2) = 1/(998.2*1273^2) + 0.001/(4e5) (isothermal)
    assert speeds[2] == pytest.approx(math.sqrt(1 / (998.2 * (1 / (998.2 * 1273**2) + 0.001 / 4e5))), rel=0.01)


def test_plastic_rating_falls_with_heat_and_copper_holds():
    assert pressure_rating(PEX15, 20) == pytest.approx(12e5)
    assert pressure_rating(PEX15, 65) == pytest.approx(6e5)
    assert pressure_rating(CU15, 20) == pressure_rating(CU15, 65)


# --- inputs ------------------------------------------------------------------

@pytest.mark.parametrize("bad", [dict(length=0), dict(velocity=-1), dict(static_pressure=0), dict(temperature=101),
                                 dict(device="nonesuch"), dict(device="custom", custom_closure_time=None),
                                 dict(length=60.0, velocity=6.0)])
def test_bad_inputs_are_refused(bad):
    with pytest.raises(ValueError):
        screen(replace(BASE, **bad))


def test_every_device_states_its_basis():
    for d in DEVICES.values():
        assert d.basis and 0 <= d.brisk <= d.typical
