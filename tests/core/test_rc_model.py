import math

import pytest
from heating_core.thermal.rc_model import fit_cooling, time_to_reach

from .synthetic import exponential


def test_fit_recovers_tau_and_equilibrium():
    pts = exponential(tau_h=8.0, te=12.0, t0=20.0, hours=12)
    fit = fit_cooling([p[0] for p in pts], [p[1] for p in pts])
    assert fit is not None
    assert fit.tau_h == pytest.approx(8.0, rel=0.03)
    assert fit.equilibrium == pytest.approx(12.0, abs=0.1)
    assert fit.r_squared > 0.999
    assert not fit.at_bound


def test_fixed_equilibrium():
    pts = exponential(tau_h=30.0, te=3.0, t0=19.0, hours=6)
    fit = fit_cooling([p[0] for p in pts], [p[1] for p in pts], fixed_equilibrium=3.0)
    assert fit is not None and fit.fixed_equilibrium
    assert fit.tau_h == pytest.approx(30.0, rel=0.03)


def test_flat_series_is_not_fitted():
    assert fit_cooling([0, 1, 2, 3, 4], [18.0] * 5) is None


def test_rising_series_is_not_fitted_as_cooling():
    assert fit_cooling([0, 1, 2, 3, 4], [15, 16, 17, 18, 19]) is None


def test_time_to_reach():
    pts = exponential(tau_h=10.0, te=10.0, t0=20.0, hours=10)
    fit = fit_cooling([p[0] for p in pts], [p[1] for p in pts])
    hours = time_to_reach(fit, 20.0, 15.0)
    assert hours == pytest.approx(10.0 * math.log(2), rel=0.05)
    assert time_to_reach(fit, 20.0, 9.0) is None  # below equilibrium: never
