from datetime import date, timedelta

import pytest
from heating_core.analytics.house import degree_hours, estimate_house_heat_loss, season_estimate
from heating_core.models.timeseries import TimeSeries

from .synthetic import T0


def signature(ua_w_per_k=150.0, gains_kwh=5.0, days=30):
    out = []
    for i in range(days):
        dt = 10 + (i % 10)  # 10..19 K
        q = ua_w_per_k * 24 / 1000 * dt - gains_kwh
        out.append((date(2026, 1, 1) + timedelta(days=i), q, dt))
    return out


def test_energy_signature_recovers_ua():
    loss = estimate_house_heat_loss(signature())
    assert loss.ua.value == pytest.approx(150.0, rel=0.01)
    assert loss.ua.low <= loss.ua.value <= loss.ua.high
    assert loss.intercept_kwh_per_day == pytest.approx(-5.0, abs=0.1)


def test_energy_signature_needs_enough_days_and_spread():
    assert estimate_house_heat_loss(signature(days=5)).ua.value is None
    flat = [(d, q, 12.0) for d, q, _ in signature()]
    assert estimate_house_heat_loss(flat).ua.value is None


def test_season_estimate_requires_loss_and_price():
    loss = estimate_house_heat_loss(signature())
    v = season_estimate(loss, season_degree_days=2900, heat_cost_per_kwh=0.144)
    # 150 W/K * 24 h / 1000 * 2900 K·d = 10440 kWh * 0.144 = 1503 EUR
    assert v.value == pytest.approx(1503, abs=2)
    assert season_estimate(loss, season_degree_days=2900, heat_cost_per_kwh=None).value is None


def test_degree_hours():
    out = TimeSeries.from_pairs("out", [(T0, 8.0), (T0 + timedelta(hours=2), 20.0)])
    assert degree_hours(out, 18.0, end=T0 + timedelta(hours=3)) == pytest.approx(20.0)
