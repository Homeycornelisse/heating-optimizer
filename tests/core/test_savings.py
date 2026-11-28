"""Measured savings against a weather-normalised baseline (SYNTHETIC data)."""

from datetime import date, timedelta

import pytest
from heating_core.analytics.savings import degree_days, measured_savings


def days(start, n, gas_fn, dd_fn):
    return [(start + timedelta(days=i), gas_fn(i), dd_fn(i)) for i in range(n)]


def test_degree_days():
    assert degree_days([8.0] * 24) == pytest.approx(10.0)
    assert degree_days([20.0] * 24) == 0.0


def test_saving_of_ten_percent_is_found():
    start = date(2026, 1, 1)
    activated = start + timedelta(days=30)
    dd = lambda i: 8 + (i * 7 % 11)  # noqa: E731 - varying weather 8..18 K·d
    before = days(start, 30, lambda i: 1.0 + 0.4 * dd(i), dd)
    after = days(activated, 21, lambda i: (1.0 + 0.4 * dd(i + 30)) * 0.9, lambda i: dd(i + 30))
    res = measured_savings(before + after, activated)
    assert res.percent.value == pytest.approx(10, abs=0.6)
    assert res.gas.value > 0 and res.gas.low <= res.gas.value <= res.gas.high
    assert res.gas.provenance.value == "calculated"


def test_needs_enough_days():
    start = date(2026, 1, 1)
    res = measured_savings(days(start, 5, lambda i: 5, lambda i: 10 + i), start + timedelta(days=5))
    assert res.gas.value is None and "≥10" in res.gas.note
