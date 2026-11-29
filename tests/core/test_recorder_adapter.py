"""Pure helpers of the recorder adapter (SYNTHETIC)."""

from datetime import UTC, datetime, timedelta

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import State  # noqa: E402

from custom_components.heating_optimizer.adapters import ha_recorder as rec  # noqa: E402

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def _st(entity_id, state, minutes, **attrs):
    s = State(entity_id, state, attrs)
    s.last_changed = s.last_updated = T0 + timedelta(minutes=minutes)
    return s


def test_binary_series_handles_numbers_words_and_unavailable():
    ts = rec.binary_series("b", [_st("b.x", "on", 0), _st("b.x", "12", 1), _st("b.x", "0", 2),
                                 _st("b.x", "unavailable", 3)])
    assert [s.value for s in ts.samples] == [True, True, False, None]


def test_stats_series_accepts_timestamps_and_datetimes():
    rows = [{"start": T0.timestamp(), "mean": 1.5}, {"start": T0 + timedelta(hours=1), "mean": "2"},
            {"start": None, "mean": 3}]
    ts = rec.stats_series("s", rows, "mean", "°C")
    assert [(s.time, s.value) for s in ts.samples] == [(T0, 1.5), (T0 + timedelta(hours=1), 2.0)]


def test_climate_series_splits_attributes():
    states = [
        _st("climate.x", "heat", 0, current_temperature=19.0, temperature=20.0, hvac_action="heating",
            current_humidity=50),
        _st("climate.x", "off", 5, current_temperature=18.5),
        _st("climate.x", "unavailable", 10),
    ]
    out = rec.climate_series("climate.x", states, "°C")
    assert set(out) >= {"temperature", "setpoint"}
    assert [s.value for s in out["temperature"].samples] == [19.0, 18.5, None]


def test_price_merges_long_term_and_recent_values():
    from unittest.mock import MagicMock

    hass = MagicMock()
    assert rec._price(hass, None, 0.3, {}, {}) == 0.3
    # no values at all: the fixed price
    assert rec._price(hass, "sensor.p", 0.3, {}, {}) == 0.3
    means = {"sensor.p": [{"start": T0.timestamp(), "mean": 0.25}, {"start": (T0 + timedelta(hours=2)).timestamp(), "mean": 0.9}]}
    states = {"sensor.p": [_st("sensor.p", "0.4", 60)]}
    ts = rec._price(hass, "sensor.p", 0.3, states, means)
    # long-term values before the first recent one, then the recent ones
    assert [s.value for s in ts.samples] == [0.25, 0.4]


def test_fetch_plan_covers_all_inputs():
    from custom_components.heating_optimizer.heating_core.models.config import HomeConfig, RoomConfig

    room = RoomConfig(room_id="r", name="R", climate="climate.r", temperature="sensor.t", heat_demand="sensor.d",
                      windows=["binary_sensor.w"], ventilation="fan.v")
    home = HomeConfig(rooms=[room], outdoor_temperature="sensor.o", gas_meter="sensor.g",
                      gas_price_entity="sensor.gp", electricity_price_entity="sensor.ep")
    plan = rec.build_plan(home)
    assert {"climate.r", "fan.v"} <= plan.attribute_ids
    assert {"sensor.t", "sensor.d", "binary_sensor.w", "sensor.o", "sensor.g", "sensor.gp", "sensor.ep"} <= plan.history_ids
    assert "sensor.g" in plan.stat_change_ids and {"sensor.t", "sensor.o", "sensor.gp"} <= plan.stat_mean_ids


def test_demand_series_ignores_text_such_as_a_tado_mode():
    ts = rec.demand_series("d", [_st("s.x", "45", 0), _st("s.x", "0", 1), _st("s.x", "heating", 2),
                                 _st("s.x", "HOME", 3), _st("s.x", "off", 4)])
    assert [s.value for s in ts.samples] == [True, False, True, None, False]
