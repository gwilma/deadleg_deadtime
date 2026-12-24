"""Water hammer with a pocket of gas next to the valve (SI units).

A diagnostic, not part of the screening: it asks what a few millilitres of trapped gas do
to a measured trace. It was written to explain the NAHB (2009) hot copper tests; see
docs/water-hammer.md, section 4, and examples/hot_copper.py.

The pipe is solved by the method of characteristics as in model.simulate_moc. At the valve,
water that arrives and cannot leave squeezes the gas, which follows p V^n = constant.
"""

from __future__ import annotations

import math

from .model import friction_factor, wave_speed
from .properties import P_ATM, Pipe, water_density, water_vapour_pressure, water_viscosity


def friction_loss(pipe: Pipe, length: float, flow: float, temperature: float) -> float:
    """Steady friction loss along the pipe, Pa."""
    rho, d, v = water_density(temperature), pipe.inner_diameter, flow / pipe.bore_area
    f = friction_factor(rho * v * d / water_viscosity(temperature), pipe.material.roughness / d)
    return f * length / d * rho * v * v / 2


def simulate_gas_pocket(pipe: Pipe, length: float, flow: float, supply: float, temperature: float, closure: float,
                        gas_volume: float, gas_pressure: float | None = None, gas_index: float = 1.2,
                        duration: float = 0.07, reaches: int = 12) -> tuple[list[float], list[float]]:
    """Times (s) and gauge pressures (Pa) at the valve.

    flow in m3/s; supply is the steady gauge pressure at the far end, Pa; gas_volume in m3
    at the gauge pressure gas_pressure (default: supply). gas_index is between 1.0
    (isothermal) and 1.4 (adiabatic); a small pocket loses some heat, hence 1.2.
    """
    rho, area = water_density(temperature), pipe.bore_area
    a = wave_speed(pipe, temperature)
    dt = length / reaches / a
    z = rho * a / area
    loss = friction_loss(pipe, length, flow, temperature)
    r = loss / reaches / flow**2
    p_open = supply - loss
    if p_open <= 0:
        raise ValueError("friction exceeds the supply pressure: this flow cannot be delivered")
    vapour = water_vapour_pressure(temperature) - P_ATM
    gas = ((supply if gas_pressure is None else gas_pressure) + P_ATM) * gas_volume**gas_index

    def pocket(p: float) -> float:
        return (gas / (p + P_ATM)) ** (1 / gas_index) if gas_volume else 0.0

    p = [supply - loss * i / reaches for i in range(reaches + 1)]
    q = [flow] * (reaches + 1)
    volume = pocket(p_open)
    times, valve = [0.0], [p_open]
    for step in range(1, int(duration / dt) + 1):
        t = step * dt
        opening = max(0.0, 1 - t / closure) if closure else 0.0
        plus = [p[i] + z * q[i] - r * q[i] * abs(q[i]) for i in range(reaches)]
        minus = [p[i] - z * q[i] + r * q[i] * abs(q[i]) for i in range(1, reaches + 1)]
        new_p, new_q = [supply], [(supply - minus[0]) / z]
        for i in range(1, reaches):
            new_p.append(max(vapour, (plus[i - 1] + minus[i]) / 2))
            new_q.append((plus[i - 1] - minus[i]) / (2 * z))
        # at the valve: water arriving = water through the valve + shrinkage of the gas
        low, high = vapour, max(plus[-1], valve[-1], p_open) + 1e5
        for _ in range(45):
            mid = (low + high) / 2
            spare = (plus[-1] - mid) / z - opening * flow * math.sqrt(max(mid, 0.0) / p_open) - (volume - pocket(mid)) / dt
            low, high = (mid, high) if spare > 0 else (low, mid)
        end = (low + high) / 2
        volume = pocket(end)
        new_p.append(end)
        new_q.append((plus[-1] - end) / z)
        p, q = new_p, new_q
        times.append(t)
        valve.append(end)
    return times, valve


def peak_times(times: list[float], pressures: list[float], gap: float = 0.045) -> list[int]:
    """Indices of the successive main peaks: each the highest point within `gap` seconds either side."""
    dt = times[1] - times[0]
    n = max(1, int(gap / dt))
    span = max(pressures) - min(pressures)
    out: list[int] = []
    for i in range(1, len(pressures) - 1):
        window = pressures[max(0, i - n): i + n + 1]
        if pressures[i] == max(window) and pressures[i] - min(window) > 0.05 * span and (not out or i - out[-1] > n):
            out.append(i)
    return out


def ringing_period(times: list[float], pressures: list[float]) -> float:
    """Time between the first two main peaks, s (inf if there is only one)."""
    k = peak_times(times, pressures)
    return times[k[1]] - times[k[0]] if len(k) > 1 else math.inf


def gas_volume_from_ringing(pipe: Pipe, length: float, flow: float, supply: float, temperature: float, closure: float,
                            period: float, gas_pressure: float, gas_index: float = 1.2) -> float:
    """The gas volume (m3 at gas_pressure) that makes the pipe ring with the measured period."""
    low, high = 0.2e-6, 25e-6
    for _ in range(9):
        mid = (low + high) / 2
        t, p = simulate_gas_pocket(pipe, length, flow, supply, temperature, closure, mid, gas_pressure, gas_index,
                                   duration=0.42, reaches=8)
        low, high = (mid, high) if ringing_period(t, p) < period else (low, mid)
    return (low + high) / 2
