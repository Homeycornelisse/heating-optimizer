"""Comfort advice per room. All data SYNTHETIC with a known truth."""

import random
from datetime import UTC, date, datetime, timedelta

import pytest
from heating_core.analytics.comfort_advice import (
    ADVICE_DAYS,
    ROOM_TYPES,
    comfort_advice,
    daily_room_records,
    gas_per_room_hour,
    local_days,
    merge_records,
    room_type_for,
)
from heating_core.models.timeseries import TimeSeries

HALL = ROOM_TYPES["circulation"]
LIVING = ROOM_TYPES["living"]
BEDROOM = ROOM_TYPES["bedroom"]


def season(days=100, setpoint=lambda i: 18.0, free=lambda o: 12.0 + 0.4 * o, k=1.5, seed=1, noise=0.15):
    """Daily records of a room held at ``setpoint`` with a known free temperature and k."""
    rnd = random.Random(seed)
    out = {}
    for i in range(days):
        o = 5.0 + 7.0 * ((i * 37) % 100) / 100.0 - 3.5 + rnd.uniform(-1, 1)  # about -0.5 .. 10.5 °C
        tf = free(o)
        s = setpoint(i)
        if s > tf:
            t = s + rnd.gauss(0, noise)
            h = max(0.0, k * (t - tf) + rnd.gauss(0, 0.2))
        else:
            t, h = tf + rnd.gauss(0, noise), 0.0
        out[(date(2026, 10, 1) + timedelta(days=i)).isoformat()] = {"h": h, "t": t, "o": o}
    return out


def test_room_types_from_names():
    assert room_type_for("Gang") is HALL
    assert room_type_for("Overloop boven") is HALL
    assert room_type_for("Kantoor") is LIVING and room_type_for("Woonkamer") is LIVING
    assert room_type_for("Slaapkamer") is BEDROOM
    assert room_type_for("Badkamer").key == "bathroom"
    assert room_type_for("Zolder") is None  # unknown: no advice rather than a guess


def test_learning_until_90_days():
    adv = comfort_advice(season(days=ADVICE_DAYS - 1), HALL, main_comfort=21.0)
    assert adv.status == "learning" and adv.days == ADVICE_DAYS - 1 and adv.advice is None
    assert adv.minimum == 18.0  # 21 - 3: the step from the living room


def test_unheated_hall_gets_the_minimum_and_the_free_temperature_is_found():
    # Thermostat off (5 °C): every day free. Free temperature 12 + 0.4*o.
    adv = comfort_advice(season(setpoint=lambda i: 5.0), HALL, main_comfort=21.0)
    assert adv.status == "ready" and adv.method == "free_days"
    expected = 12.0 + 0.4 * adv.typical_outdoor
    assert adv.free_temperature == pytest.approx(expected, abs=0.3)
    assert adv.cost_per_degree_month is None  # never heated: cost unknown
    assert adv.advice == 18.0 and adv.reason == "minimum"


def test_always_heated_room_uses_the_regression_and_finds_k():
    # Held at 17-19 °C, never free.
    adv = comfort_advice(
        season(setpoint=lambda i: 17.0 + (i % 5) * 0.5), HALL, main_comfort=21.0,
        gas_m3_per_room_hour=0.08, gas_price=1.40,
    )
    assert adv.method == "regression"
    assert adv.hours_per_degree == pytest.approx(1.5, rel=0.15)
    assert adv.free_temperature == pytest.approx(12.0 + 0.4 * adv.typical_outdoor, abs=0.6)
    # 1.5 h/°C/day * 0.08 m³/h * € 1.40 * 30.4 = about € 5.1 per degree per month
    assert adv.cost_per_degree_month == pytest.approx(5.1, rel=0.2)
    assert adv.advice == 18.0 and adv.reason == "minimum"


def test_cheap_degrees_give_the_ideal():
    adv = comfort_advice(
        season(setpoint=lambda i: 17.0 + (i % 5) * 0.5, k=0.2), HALL, main_comfort=19.0,
        gas_m3_per_room_hour=0.08, gas_price=1.40,
    )
    assert adv.cost_per_degree_month < 1.0
    assert adv.advice == 18.0 and adv.reason == "cheap"  # ideal of a hall


def test_room_that_is_warm_by_itself_gets_its_free_temperature():
    # A bedroom above the living room: free at 17.5 °C whatever the weather.
    adv = comfort_advice(season(setpoint=lambda i: 15.0, free=lambda o: 17.5), BEDROOM)
    assert adv.reason == "free" and adv.advice == 17.0  # rounded down to 0.5, within 16..18


def test_free_temperature_mixed_with_heated_days_gives_k():
    # Setpoint 16: free on mild days (12 + 0.4*o >= 16 for o >= 10), heated otherwise.
    data = season(days=200, setpoint=lambda i: 16.0 if i % 2 else 5.0)
    adv = comfort_advice(data, HALL, main_comfort=20.0, gas_m3_per_room_hour=0.08, gas_price=1.40)
    assert adv.method == "free_days"
    assert adv.hours_per_degree == pytest.approx(1.5, rel=0.15)


def test_too_few_cold_days():
    warm = {k: {**v, "o": 17.0} for k, v in season().items()}
    adv = comfort_advice(warm, HALL, main_comfort=21.0)
    assert adv.status == "insufficient" and adv.reason == "too_few_heating_days"


def test_no_type_no_advice():
    adv = comfort_advice(season(), None)
    assert adv.status == "no_type" and adv.advice is None


# ------------------------------------------------------------ daily records


def test_daily_records_need_coverage_and_skip_excluded_spikes():
    tz = UTC
    start = datetime(2026, 11, 1, tzinfo=tz)
    temp = TimeSeries.from_pairs("t", [(start, 18.0), (start + timedelta(hours=12), 40.0),
                                       (start + timedelta(hours=12, minutes=10), 18.0),
                                       (start + timedelta(days=1, hours=6), None)])
    heat = TimeSeries.from_pairs("h", [(start, True), (start + timedelta(hours=6), False)])
    days = local_days(start, start + timedelta(days=2), tz)
    spike = (start + timedelta(hours=12), start + timedelta(hours=12, minutes=10))

    recs = daily_room_records(temp, heat, {date(2026, 11, 1): 4.0, date(2026, 11, 2): 3.0}, days,
                              excluded=lambda t: spike[0] <= t < spike[1])
    assert list(recs) == ["2026-11-01"]  # day 2: temperature only 6 h
    day = recs["2026-11-01"]
    assert day["t"] == pytest.approx(18.0) and day["h"] == pytest.approx(6.0) and day["o"] == 4.0


def test_merge_keeps_stored_days_and_drops_old_ones():
    old = {"2025-01-01": {"h": 1}, "2026-11-01": {"h": 2}}
    merged = merge_records(old, {"2026-11-01": {"h": 9}, "2026-11-02": {"h": 3}}, date(2026, 11, 3))
    assert merged == {"2026-11-01": {"h": 2}, "2026-11-02": {"h": 3}}


def test_gas_per_room_hour_uses_days_known_for_every_room():
    rooms = {
        "a": {f"2026-11-{d:02d}": {"h": 4.0} for d in range(1, 21)},
        "b": {f"2026-11-{d:02d}": {"h": 1.0} for d in range(1, 20)},  # day 20 missing
    }
    house = {f"2026-11-{d:02d}": {"gas": 2.0} for d in range(1, 21)}
    assert gas_per_room_hour(rooms, house) == pytest.approx(2.0 / 5.0)
