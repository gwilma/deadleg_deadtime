"""Crashes that are fixed; each test failed before its fix."""

import math

import numpy as np
import pytest

from deadleg import PRESETS, Scenario, simulate
from deadleg.io import compare, summary

PIPE = PRESETS["copper_10x0.6"]


def test_summary_of_a_schedule_that_starts_with_a_pause():
    sc = Scenario(PIPE, 2.0, [(5.0, 0.0), (20.0, 3.0)], n_axial=20)
    # plug-flow time is that of the first flowing segment
    assert summary(simulate(sc))["plug_flow_time_s"] == pytest.approx(sc.plug_flow_time(3.0))


def test_summary_of_a_schedule_with_no_flow():
    sc = Scenario(PIPE, 2.0, [(5.0, 0.0)], n_axial=20)
    assert math.isnan(summary(simulate(sc))["plug_flow_time_s"])


def test_compare_with_sample_interval_when_threshold_is_not_reached():
    r = simulate(Scenario(PIPE, 5.0, 3.0, duration=2.0, n_axial=20))
    out = compare(r, [0.0, 1.0], [20.0, 20.0], sample_interval=5.0)
    assert math.isnan(out["model_reading_to_45C_s"])


def test_numpy_integer_flow_and_inlet_temperature():
    kw = dict(length=2.0, duration=5.0, n_axial=10)
    a = simulate(Scenario(PIPE, flow=np.int64(3), T_inlet=np.int64(55), **kw))
    b = simulate(Scenario(PIPE, flow=3.0, T_inlet=55.0, **kw))
    assert np.array_equal(a.T_out, b.T_out)
