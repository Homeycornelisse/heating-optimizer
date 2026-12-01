"""Gas today around local midnight, and the traceable monthly gas and cost breakdown (SYNTHETIC)."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from heating_core.engine import HomeData, analyze_home, local_month_start
from heating_core.models.config import HomeConfig
from heating_core.models.timeseries import TimeSeries

AMS = ZoneInfo("Europe/Amsterdam")
H = timedelta(hours=1)


def _home(now, readings, hourly, heating_hours, price=1.25):
    known = {t for t, _ in hourly} | heating_hours | {now.replace(minute=0, second=0, microsecond=0) - k * H for k in range(48)}
    return HomeData(
        config=HomeConfig(gas_price=price),
        now=now,
        tz=AMS,
        rooms=[],
        gas_meter=TimeSeries.from_pairs("sensor.gas", readings, "m³"),
        gas_hourly=hourly,
        heating_hours=heating_hours,
        demand_known_hours=known,
        gas_price=price,
    )


def test_16_overnight_reading_is_counted_today_in_the_hour_it_arrived():
    """Last reading 21:00 yesterday, next 07:10 today (+0.5 m³), heat asked 07:00-08:00 local.

    The rise happened this morning. The old code put it in the hour of the
    *previous* reading (yesterday 21:00), before local midnight, so today's
    heating gas missed it until the hourly statistics caught up.
    """
    now = datetime(2026, 11, 30, 6, 30, tzinfo=UTC)  # 07:30 local
    readings = [(datetime(2026, 11, 29, 20, 0, tzinfo=UTC), 100.0), (datetime(2026, 11, 30, 6, 10, tzinfo=UTC), 100.5)]
    # statistics compiled up to 05:00 UTC, all zero (no gas overnight)
    hourly = [(datetime(2026, 11, 29, 0, tzinfo=UTC) + k * H, 0.0) for k in range(30)]
    heating = {datetime(2026, 11, 30, 6, tzinfo=UTC)}
    r = analyze_home(_home(now, readings, hourly, heating))
    assert r.gas_today.value == pytest.approx(0.5)
    assert r.heating_gas_today.value == pytest.approx(0.5)


def test_month_start_is_local_midnight_also_across_dst():
    # 1 November (CET, UTC+1) and 1 April (CEST, UTC+2)
    assert local_month_start(datetime(2026, 11, 30, 12, tzinfo=UTC), AMS) == datetime(2026, 10, 31, 23, tzinfo=UTC)
    assert local_month_start(datetime(2026, 4, 15, 12, tzinfo=UTC), AMS) == datetime(2026, 3, 31, 22, tzinfo=UTC)


def test_monthly_breakdown_adds_up_and_says_how():
    """10 days: 1 m³ per heating hour 06-22 h... simplified: 2 heating hours of 1 m³ and 22 other hours of 0.05 m³ a day.

    By hand: total = 10 × (2 + 22 × 0.05) = 31 m³; baseline = median of
    non-heating hours = 0.05; heating = 10 × 2 × (1 − 0.05) = 19 m³; other = 12 m³.
    """
    now = datetime(2026, 11, 11, 0, 0, tzinfo=UTC)  # 01:00 local on 11 Nov
    start = local_month_start(now, AMS)
    hourly, heating = [], set()
    for d in range(10):
        for h in range(24):
            t = start + timedelta(days=d, hours=h)
            if h in (7, 18):
                hourly.append((t, 1.0))
                heating.add(t)
            else:
                hourly.append((t, 0.05))
    data = _home(now, [(start, 1000.0), (now, 1031.0)], hourly, heating)
    r = analyze_home(data)
    g = r.gas_breakdown
    assert g["total_m3"] == pytest.approx(31.0)
    assert g["heating_m3"]["value"] == pytest.approx(19.0)
    assert g["other_m3"] == pytest.approx(12.0)
    assert g["dhw_m3"] is None and g["dhw_reason"] == "not_separable_from_cooking"
    assert g["price"] == {"value": 1.25, "source": "fixed"}
    assert g["cost"]["total"]["value"] == pytest.approx(31 * 1.25)
    assert g["cost"]["heating"]["value"] == pytest.approx(19 * 1.25)
    assert g["cost"]["other"] == pytest.approx(12 * 1.25)
    assert g["period"]["start"].startswith("2026-11-01T00:00:00+01:00") and g["period"]["timezone"] == "Europe/Amsterdam"
    assert g["method"] == "baseline_split"


def test_dynamic_tariff_prices_the_total_per_hour_too():
    """Heating cost was priced per hour, the total at today's price: two tariffs for one month."""
    now = datetime(2026, 11, 3, 0, 0, tzinfo=UTC)
    start = local_month_start(now, AMS)
    hourly = [(start + k * H, 1.0) for k in range(48)]
    # 1.00 €/m³ the first day, 2.00 €/m³ the second (current) day
    price = TimeSeries.from_pairs("sensor.price", [(start, 1.0), (start + 24 * H, 2.0)])
    data = _home(now, [(start, 0.0), (now, 48.0)], hourly, set())
    data.gas_price = price
    r = analyze_home(data)
    assert r.gas_cost_month.value == pytest.approx(24 * 1.0 + 24 * 2.0)  # not 48 × 2.00
    assert r.gas_breakdown["price"]["source"] == "entity_hourly"
