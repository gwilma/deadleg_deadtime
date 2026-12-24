"""Three-band water hammer screening of one pipe run, in SI units.

`screen(Case(...))` answers one question: does this run need a device to absorb
the pressure pulse when its closing device shuts? The answer is one of

    NONE      no device needed
    REDUCE    reduce the velocity or use a slower-closing fitting
    ARRESTER  fit an arrester (with size class, gas volume and position)

Units: m, m/s, s, Pa (gauge unless named absolute), degrees C, m3. The wave speed
and the method-of-characteristics simulation come from `model.py`; this module adds
the closing devices, the pressure ratings, entrained gas and the decision rule.
Sources and reasoning: docs/water-hammer.md. A screening tool, not a design guarantee.
web/waterhammer_screening.js is a port; web/check_screening_js.py compares the two.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from .model import arrester_volume, simulate_moc, surge_closed_form, wave_speed
from .properties import P_ATM, Pipe, _interp, water_density, water_vapour_pressure

NONE, REDUCE, ARRESTER = "none", "reduce", "arrester"

# Decision rule. The first is from the guidance; the rest are this tool's own judgement.
SURGE_LIMIT = 2e5  # Pa above rest pressure: DIN 1988-200
MIN_VELOCITY_FRACTION = 0.5  # a cut to less than half the velocity is not called modest
PRACTICAL_CLOSURE = 1.0  # s: slower than this is not a fitting people will accept
LONG_RUN = 50.0  # m: beyond this, ask for a surge analysis
TALL_STATIC = 6e5  # Pa: a sign of a tall building or boosted supply
# PDI-WH 201 practice, from manufacturers' sheets
PDI_CLASSES = (("A", 11), ("B", 32), ("C", 60), ("D", 113), ("E", 154), ("F", 330))  # upper fixture units
PDI_HIGH_PRESSURE = 65 * 6894.757  # Pa: next size up above this
PDI_SHORT_BRANCH = 20 * 0.3048  # m


@dataclass(frozen=True)
class Device:
    """Effective closure times in s: the time over which the opening shrinks to nothing."""

    label: str
    brisk: float  # used for the verdict
    typical: float
    can_be_slowed: bool  # a slower fitting, or gentler use, is a realistic option
    basis: str
    pumped: bool = False


DEVICES: dict[str, Device] = {
    "solenoid": Device("Solenoid valve (washing machine, dishwasher, electric shower)", 0.010, 0.120, False,
                       "The brisk time is fitted to the NAHB (2009) tests of a fast direct-acting valve. The typical time is "
                       "for a valve that just meets the 3 bar limit in the appliance valve standard, IEC 60730-2-8."),
    "electronic_tap": Device("Electronic (sensor) tap", 0.010, 0.120, False,
                             "A solenoid valve inside the tap: treated as one. EN 15091 also limits the rise to 3 bar in its test."),
    "lever_mixer": Device("Single-lever mixer tap", 0.020, 0.050, True,
                          "VDI 6006 gives 10 to 20 ms for a fast closure. Tests at Esslingen (2021) show that a normal "
                          "100 ms push of the lever acts like about 50 ms, because the flow stops late in the travel."),
    "quarter_turn": Device("Quarter-turn tap or ball valve", 0.050, 0.150, True, "Estimate: no measurement found."),
    "thermostatic": Device("Thermostatic mixer or shower valve", 0.100, 0.300, True, "Estimate: no measurement found."),
    "float_valve": Device("Float-operated valve", 0.200, 1.000, True,
                          "Estimate of the last part of the stroke; a bouncing float can be much worse."),
    "screw_down": Device("Screw-down (washer) tap", 0.500, 1.000, True, "Estimate: no measurement found."),
    "pump_stop": Device("Pump stopping against a check valve", 0.0, 0.0, False,
                        "Taken as a sudden stop, because the run-down time is not known.", pumped=True),
    "custom": Device("Other: enter the closure time", 0.0, 0.0, True, "Entered by the user."),
}

# Working pressure against water temperature, (C, Pa gauge). Metals: 10 bar, the usual
# permissible operating pressure of an installation, since fittings govern, not the tube.
_RATINGS = {
    "copper": [(0, 10e5)],
    "stainless steel": [(0, 10e5)],
    "PE-X": [(20, 12e5), (65, 6e5), (82, 3e5)],  # JG Speedfit literature
    "PB": [(20, 12e5), (65, 6e5), (82, 3e5)],  # JG Speedfit rates its PB and PE-X alike
    "PE-RT": [(0, 10e5)],  # multilayer: typical maker's figure to 70 C, not verified
    "CPVC": [(23, 27.6e5), (82, 6.9e5)],  # FlowGuard Gold: 400 psi at 73 F, 100 psi at 180 F
}


def pressure_rating(pipe: Pipe, temperature: float) -> float:
    """Default working pressure of the pipe system, Pa gauge. Use the maker's figure if known."""
    return _interp(_RATINGS[pipe.material.name], temperature)


@dataclass(frozen=True)
class Case:
    pipe: Pipe
    length: float  # m, closing device back to the nearest point of steady pressure
    velocity: float  # m/s before closure
    static_pressure: float  # Pa gauge, at rest
    temperature: float  # C, water
    device: str
    custom_closure_time: float | None = None  # s, for device "custom"
    rating: float | None = None  # Pa gauge; None takes pressure_rating()
    surge_limit: float = SURGE_LIMIT
    gas_fraction: float = 0.0  # free gas by volume at line pressure; 0 is the cautious choice
    fixture_units: int = 1  # total on the branch, for the PDI size class


@dataclass(frozen=True)
class ArresterChoice:
    size_class: str  # PDI-WH 201 letter, or "" when the maker's sizing is needed
    gas_volume: float  # m3 at rest pressure
    position: str
    note: str


@dataclass(frozen=True)
class Screening:
    band: str
    headline: str
    reasons: list[str]
    assumptions: list[str]
    specialist: list[str]  # why a full surge analysis is needed; empty if it is not
    wave_speed: float  # m/s
    period: float  # s, 2L/a
    closure_time: float  # s, used for the verdict
    sudden_surge: float  # Pa, Joukowsky rho a v
    surge: float  # Pa above rest pressure, at closure_time
    typical_surge: float  # Pa, at the device's typical closure time
    peak_pressure: float  # Pa gauge
    minimum_pressure: float  # Pa gauge, before any column separation is allowed for
    rating: float  # Pa gauge
    column_separation: bool
    velocity_allowed: float  # m/s, largest that passes at this closure time
    closure_time_needed: float  # s, shortest that passes at this velocity
    arrester: ArresterChoice | None = None
    trace: tuple[list[float], list[float]] = field(default=((), ()), repr=False)  # s, Pa gauge


def wave_speed_with_gas(pipe: Pipe, temperature: float, absolute_pressure: float, gas_fraction: float) -> float:
    """Wave speed (m/s) with free gas spread evenly through the water (isothermal, homogeneous mixture).

    The gas adds its own compressibility: 1/(rho a^2) = 1/(rho a0^2) + g/p. This holds for
    small bubbles, not for a trapped pocket, which can make the surge worse.
    """
    if not 0 <= gas_fraction < 0.1:
        raise ValueError("gas fraction must be from 0 to 0.1")
    a0, rho = wave_speed(pipe, temperature), water_density(temperature)
    return 1 / math.sqrt(1 / a0**2 + rho * gas_fraction / absolute_pressure)


def _check(case: Case) -> None:
    if case.device not in DEVICES:
        raise ValueError(f"unknown closing device {case.device!r}")
    if case.device == "custom" and (case.custom_closure_time is None or not 0 <= case.custom_closure_time <= 60):
        raise ValueError("enter a closure time from 0 to 60 s")
    for name in ("length", "velocity", "static_pressure", "surge_limit"):
        if not (math.isfinite(getattr(case, name)) and getattr(case, name) > 0):
            raise ValueError(f"{name.replace('_', ' ')} must be more than zero")
    if not 0 < case.temperature < 100:
        raise ValueError("temperature must be between 0 and 100 C")


class _Run:
    """The surge and lowest pressure of one case, for any velocity and closure time."""

    def __init__(self, case: Case):
        self.case = case
        self.rho = water_density(case.temperature)
        p_abs = case.static_pressure + P_ATM
        a0 = wave_speed(case.pipe, case.temperature)
        self.a = wave_speed_with_gas(case.pipe, case.temperature, p_abs, case.gas_fraction)
        self.gas_factor = self.a / a0  # the simulation knows nothing of gas: scale the pipe instead
        self.rating = case.rating if case.rating is not None else pressure_rating(case.pipe, case.temperature)
        self.vapour = water_vapour_pressure(case.temperature) - P_ATM

    def simulate(self, velocity: float, closure: float):
        c = self.case
        return simulate_moc(c.pipe, c.length, velocity * c.pipe.bore_area, c.static_pressure, c.temperature,
                            closure, wave_speed_factor=self.gas_factor)

    def surge(self, velocity: float, closure: float, moc=None) -> float:
        moc = moc or self.simulate(velocity, closure)
        closed, _ = surge_closed_form(self.rho, self.a, velocity, self.case.length, closure)
        return max(closed, moc.peak_gauge_pa - self.case.static_pressure)

    @property
    def allowed_surge(self) -> float:
        """The surge limit, or the headroom to the rating if that is less."""
        return min(self.case.surge_limit, self.rating - self.case.static_pressure)

    def passes(self, velocity: float, closure: float) -> bool:
        moc = self.simulate(velocity, closure)
        return self.surge(velocity, closure, moc) <= self.allowed_surge and moc.min_gauge_pa > self.vapour


def _bisect(ok, good: float, bad: float, steps: int = 14) -> float:
    """The edge between a value that passes and one that does not, on the passing side."""
    for _ in range(steps):
        mid = (good + bad) / 2
        good, bad = (mid, bad) if ok(mid) else (good, mid)
    return good


def _choose_arrester(case: Case, run: _Run) -> ArresterChoice:
    volume = arrester_volume(run.rho, case.pipe.bore_area, case.length, case.velocity, case.static_pressure,
                             run.allowed_surge)
    letters = [c for c, _ in PDI_CLASSES]
    i = next((k for k, (_, top) in enumerate(PDI_CLASSES) if case.fixture_units <= top), None)
    notes = [f"PDI class for a branch of up to {PDI_CLASSES[i][1]} fixture units"] if i is not None else []
    if i is not None and case.static_pressure > PDI_HIGH_PRESSURE:
        i += 1
        notes.append("one size up because the supply is above 4.5 bar")
    if i is not None and case.length > PDI_SHORT_BRANCH:
        i += 1
        notes.append("one size up because the run is longer than 6 m; check the long-run table in PDI-WH 201")
    size = letters[i] if i is not None and i < len(letters) else ""
    if not size:
        notes = ["Beyond the PDI size classes used here: ask the maker to size it"]
    position = "On the run at the closing valve, as close to it as possible, where it can be reached and replaced"
    return ArresterChoice(size, volume, position, "; ".join(notes) + ".")


def _bar(p: float) -> str:
    return f"{p / 1e5:.1f} bar"


def screen(case: Case) -> Screening:
    """Screen one run. Raises ValueError for inputs that make no physical sense."""
    _check(case)
    run, device = _Run(case), DEVICES[case.device]
    if run.rating <= case.static_pressure:
        raise ValueError("the static pressure is already at or above the system's rating")
    brisk, typical = device.brisk, device.typical
    if case.device == "custom":
        brisk = typical = case.custom_closure_time
    v, static = case.velocity, case.static_pressure

    moc = run.simulate(v, brisk)
    surge = run.surge(v, brisk, moc)
    typical_surge = surge if typical == brisk else run.surge(v, typical)
    peak, lowest = static + surge, moc.min_gauge_pa
    separation = lowest <= run.vapour

    velocity_allowed, closure_needed = v, brisk
    band = NONE
    if not (surge <= run.allowed_surge and not separation):
        velocity_allowed = _bisect(lambda x: run.passes(x, brisk), 0.0, v)
        slow = PRACTICAL_CLOSURE
        closure_needed = _bisect(lambda t: run.passes(v, t), slow, brisk) if run.passes(v, slow) else math.inf
        modest_cut = velocity_allowed >= MIN_VELOCITY_FRACTION * v
        slower_works = device.can_be_slowed and closure_needed <= slow and peak <= run.rating
        band = REDUCE if modest_cut or slower_works else ARRESTER

    reasons = _reasons(case, run, device, band, brisk, typical, surge, typical_surge, peak, separation,
                       velocity_allowed, closure_needed)
    headline = {
        NONE: "No device needed",
        REDUCE: "Reduce the velocity or use a slower-closing fitting",
        ARRESTER: "Fit a water hammer arrester",
    }[band]
    return Screening(
        band=band, headline=headline, reasons=reasons, assumptions=_assumptions(case, run, device, brisk),
        specialist=_specialist(case, device), wave_speed=run.a, period=2 * case.length / run.a, closure_time=brisk,
        sudden_surge=run.rho * run.a * v, surge=surge, typical_surge=typical_surge, peak_pressure=peak,
        minimum_pressure=lowest, rating=run.rating, column_separation=separation, velocity_allowed=velocity_allowed,
        closure_time_needed=closure_needed, arrester=_choose_arrester(case, run) if band == ARRESTER else None,
        trace=(moc.times, moc.valve_gauge_pa))


def _reasons(case, run, device, band, brisk, typical, surge, typical_surge, peak, separation, v_ok, t_ok) -> list[str]:
    ms = f"{brisk * 1e3:.0f} ms" if brisk else "at once"
    closing = f"closing in {ms}" if brisk else "stopping the flow at once"
    if band == NONE:
        return [f"With the valve {closing}, the pressure rises {_bar(surge)}, within the {_bar(run.allowed_surge)} allowed.",
                f"The peak of {_bar(peak)} is below the system's {_bar(run.rating)} rating."]
    out = [f"With the valve {closing}, the pressure rises {_bar(surge)}; {_bar(run.allowed_surge)} is allowed."]
    if peak > run.rating:
        out.append(f"The peak of {_bar(peak)} is above the system's {_bar(run.rating)} rating.")
    if separation:
        out.append("The low-pressure wave that follows would reach the water's vapour pressure, so the water column "
                   "could part and slam back together.")
    if typical > brisk:
        out.append(f"At a more typical {typical * 1e3:.0f} ms the rise would be {_bar(typical_surge)}.")
    if v_ok >= MIN_VELOCITY_FRACTION * case.velocity:
        out.append(f"Cutting the velocity from {case.velocity:.2f} to {v_ok:.2f} m/s, with a larger pipe or a flow "
                   "limiter, brings it within the limit.")
    elif band == ARRESTER:
        out.append(f"The velocity would have to fall from {case.velocity:.2f} to {v_ok:.2f} m/s, "
                   "which is too large a cut to rely on.")
    if band == REDUCE and device.can_be_slowed and peak <= run.rating and math.isfinite(t_ok):
        out.append(f"A fitting that shuts off the flow over at least {t_ok * 1e3:.0f} ms also brings it within the limit.")
    if band == ARRESTER and not device.can_be_slowed:
        out.append("The valve closes itself, so gentler use cannot be relied on.")
    elif band == ARRESTER and peak > run.rating:
        out.append("Gentle use cannot be relied on when a brisk closure would exceed the rating.")
    return out


def _assumptions(case, run, device, brisk) -> list[str]:
    return [
        f"The valve's opening shrinks steadily to nothing in {brisk * 1e3:.0f} ms. {device.basis}",
        "One straight pipe of one size, held along its length, from a point of steady pressure to the valve.",
        f"Water at {case.temperature:.0f} °C with "
        + (f"{case.gas_fraction * 100:.2g}% free gas." if case.gas_fraction else "no free gas, which gives the highest wave speed."),
        f"A rise of {_bar(case.surge_limit)} above rest pressure is acceptable, and the peak must stay below {_bar(run.rating)}.",
        "Friction is steady, the pipe wall is elastic, and branches, hoses and other valves are left out.",
    ]


def _specialist(case, device) -> list[str]:
    out = []
    if device.pumped:
        out.append("A pump stopping needs a surge analysis with the pump's run-down and check valve.")
    if case.length > LONG_RUN:
        out.append(f"The run is long: over {LONG_RUN:.0f} m.")
    if case.static_pressure > TALL_STATIC:
        out.append(f"The static pressure is over {_bar(TALL_STATIC)}, which suggests a tall building or a boosted supply.")
    return out


def with_flow(case: Case, flow: float) -> Case:
    """The same case at a volume flow in m3/s."""
    return replace(case, velocity=flow / case.pipe.bore_area)
