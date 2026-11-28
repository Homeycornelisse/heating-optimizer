"""Humidity comfort and mould risk. All data SYNTHETIC."""

from datetime import timedelta

import pytest
from heating_core.analytics.humidity import (
    analyze_humidity,
    dew_point,
    surface_factor,
    temp_for_vapour_pressure,
)
from heating_core.models.results import Provenance
from heating_core.models.timeseries import TimeSeries
from heating_core.recommendations.rules import room_recommendations
from heating_core.thermal.profile import RoomData, analyze_room
from heating_core.validation.quality import saturation_vapor_pressure

from .synthetic import T0


def const(name, value, days=8):
    return TimeSeries.from_pairs(name, [(T0 + timedelta(hours=h), value) for h in range(days * 24 + 1)])


def test_dew_point_and_inverse():
    # 20 °C at 50 % has a dew point of about 9.3 °C
    assert dew_point(20.0, 50.0) == pytest.approx(9.3, abs=0.1)
    assert temp_for_vapour_pressure(saturation_vapor_pressure(12.0)) == pytest.approx(12.0, abs=1e-6)


def test_surface_factor_by_insulation():
    assert surface_factor("poor") < surface_factor("good") < surface_factor("very_good")
    assert surface_factor(None) == 0.6


def test_mould_risk_with_humid_room_and_moderate_insulation():
    end = T0 + timedelta(days=8)
    res = analyze_humidity(const("t", 20.0), const("h", 50.0), const("o", 0.0), T0, end, insulation="moderate")
    # surface = 0 + 0.6 * 20 = 12 °C -> RH_surface = 83 %: risky all day
    assert res.mould_risk_hours.value == pytest.approx(24.0, abs=0.5)
    assert res.mould_risk_hours.provenance == Provenance.ESTIMATED
    # minimum safe room temperature: surface must stay >= ~12.6 °C -> 12.6 / 0.6 ≈ 21 °C
    assert res.min_safe_temperature.value == pytest.approx(21.0, abs=0.3)
    assert res.comfort_share.value == 100.0


def test_no_mould_risk_for_dry_bedroom_pattern():
    # 37 % at 14.6 °C with -1 °C outside (pattern seen in a real bedroom; values here are generated)
    end = T0 + timedelta(days=8)
    res = analyze_humidity(const("t", 14.6), const("h", 37.0), const("o", -1.0), T0, end)
    assert res.mould_risk_hours.value == 0.0
    assert res.min_safe_temperature.value < 10
    assert res.comfort_share.value == 0.0
    assert res.below_share == 100.0


def test_comfort_share_is_time_weighted():
    end = T0 + timedelta(days=2)
    hum = TimeSeries.from_pairs("h", [(T0, 35.0), (T0 + timedelta(days=1), 50.0)])
    res = analyze_humidity(const("t", 20.0, 2), hum, None, T0, end)
    assert res.comfort_share.value == pytest.approx(50.0, abs=1)
    assert res.mould_risk_hours.value is None  # no outdoor sensor: no surface estimate


def test_without_humidity_sensor_everything_unknown():
    res = analyze_humidity(const("t", 20.0), None, const("o", 0.0), T0, T0 + timedelta(days=8))
    assert res.comfort_share.value is None and res.mould_risk_hours.value is None


def _room(temp, rh, out, insulation=None):
    return RoomData(
        "h", "Badkamer", T0, T0 + timedelta(days=8),
        # small realistic fluctuation; an exactly constant value is flagged as a frozen sensor
        TimeSeries.from_pairs("t", [(T0 + timedelta(hours=h), temp + 0.1 * (h % 2)) for h in range(8 * 24 + 1)]),
        humidity=const("h", rh), outdoor=const("o", out), insulation=insulation,
    )


def test_recommendations_humid_and_dry():
    humid = {r.code for r in room_recommendations(analyze_room(_room(20.0, 68.0, 0.0)))}
    assert {"humidity_high", "mould_risk_setback"} <= humid
    dry = {r.code for r in room_recommendations(analyze_room(_room(20.0, 32.0, 0.0, "good")))}
    assert "humidity_low" in dry and "mould_risk_setback" not in dry
