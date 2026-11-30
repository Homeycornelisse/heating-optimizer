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


# ------------------------------------------------------------------ against a frozen reference (SYNTHETIC)


def _ref_days(n, factor=1.0, start=date(2026, 12, 1)):
    from datetime import timedelta

    return [(start + timedelta(days=i), (0.3 + 0.3 * max(0.0, 14.0 - 5.0)) * factor, 5.0) for i in range(n)]


REF = {"id": "abc123", "limit": 14.0, "base": 0.3, "slope": 0.3, "rmse_m3_per_day": 0.2}


def test_breakdown_measured_expected_saved_with_margin():
    from heating_core.analytics.savings import savings_breakdown

    b = savings_breakdown(_ref_days(30, factor=0.8), REF, since=date(2026, 12, 1), comfort_cold_share=0.0)
    assert b["expected_m3"] == 90.0 and b["actual_m3"] == 72.0 and b["saved_m3"] == 18.0 and b["saved_pct"] == 20.0
    assert b["saved_low"] < 18 < b["saved_high"] and b["valid"] and b["note"] is None
    # no difference: the estimate is within its margin
    same = savings_breakdown(_ref_days(30), REF, since=date(2026, 12, 1), comfort_cold_share=0.0)
    assert same["saved_m3"] == 0.0 and same["note"] == "within_margin"


def test_breakdown_not_a_saving_when_colder_or_changed():
    from heating_core.analytics.savings import savings_breakdown

    cold = savings_breakdown(_ref_days(30, 0.8), REF, since=date(2026, 12, 1), comfort_cold_share=0.2)
    assert not cold["valid"] and cold["note"] == "comfort_lower" and cold["comfort_ok"] is False
    changed = savings_breakdown(_ref_days(30, 0.8), REF, since=date(2026, 12, 1), change_on=date(2026, 12, 10))
    assert not changed["valid"] and changed["note"] == "structural_change"
    few = savings_breakdown(_ref_days(5), REF, since=date(2026, 12, 1))
    assert few["note"] == "too_few_days" and few["saved_m3"] is None
    assert savings_breakdown(_ref_days(30), {}, since=date(2026, 12, 1))["note"] == "no_reference"
