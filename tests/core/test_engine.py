import json
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from heating_core.engine import HomeData, analyze_home, heating_hours_from_series, local_day_start
from heating_core.models.config import HeatSourceConfig, HeatSourceType, HomeConfig
from heating_core.models.results import Confidence
from heating_core.models.timeseries import TimeSeries
from heating_core.report import to_csv, to_json
from heating_core.thermal.profile import RoomData

from .synthetic import simulate_room

AMS = ZoneInfo("Europe/Amsterdam")


def test_local_day_start_handles_dst():
    # 2026-03-29: clocks go forward in NL. Midnight is still 23:00 UTC the day before.
    now = datetime(2026, 3, 29, 12, 0, tzinfo=UTC)
    assert local_day_start(now, AMS) == datetime(2026, 3, 28, 23, 0, tzinfo=UTC)
    # 2026-10-25: clocks go back; midnight local = 22:00 UTC (CEST still active at 00:00).
    now = datetime(2026, 10, 25, 12, 0, tzinfo=UTC)
    assert local_day_start(now, AMS) == datetime(2026, 10, 24, 22, 0, tzinfo=UTC)


def test_heating_hours_from_series():
    t = datetime(2026, 1, 1, tzinfo=UTC)
    s = TimeSeries.from_pairs("a", [(t, False), (t + timedelta(minutes=90), True), (t + timedelta(minutes=100), False)])
    active, known = heating_hours_from_series([s], t, t + timedelta(hours=3))
    assert active == {t + timedelta(hours=1)}
    assert len(known) == 3


def build_home():
    temp, sp, act, out = simulate_room(days=3)
    end = temp.end
    day_start = local_day_start(end, AMS)
    room = RoomData("r1", "Room", temp.start, end, temp, sp, act, outdoor=out)
    # Synthetic gas meter: 0.1 m3 per heating 5-min step... simple: steady 0.05/h + reset
    readings = []
    value = 1000.0
    t = day_start - timedelta(hours=2)
    while t <= end:
        readings.append((t, round(value, 3)))
        value += 0.02
        t += timedelta(minutes=30)
    gas = TimeSeries.from_pairs("sensor.gas", readings, "m³")
    active, known = heating_hours_from_series([act], temp.start, end)
    hourly = []
    h = temp.start.replace(minute=0, second=0, microsecond=0)
    while h + timedelta(hours=1) <= end.replace(minute=0, second=0, microsecond=0):
        hourly.append((h, 0.04 + (0.25 if h in active else 0.0)))
        h += timedelta(hours=1)
    cfg = HomeConfig(heat_source=HeatSourceConfig(HeatSourceType.GAS_BOILER, 0.9), gas_price=1.25, electricity_price=0.30)
    return HomeData(
        config=cfg,
        now=end,
        tz=AMS,
        rooms=[room],
        gas_meter=gas,
        gas_hourly=hourly,
        heating_hours=active,
        demand_known_hours=known,
        outdoor_hourly=out,
        gas_price=1.25,
        electricity_price=0.30,
    )


def test_analyze_home_end_to_end():
    result = analyze_home(build_home())
    assert result.gas_today.value is not None and result.gas_today.value > 0
    assert result.heating_cost_today.unit == "EUR"
    assert result.heating_cost_month.value is not None
    assert result.breakeven_cop.value == pytest.approx(0.30 * 9.769 * 0.9 / 1.25, abs=0.01)
    # Only 3 days of data: no house heat loss may be claimed.
    assert result.house_heat_loss.value is None
    assert result.house_heat_loss.confidence == Confidence.INSUFFICIENT
    assert result.savings_potential.value is None
    assert 0 <= result.data_quality <= 100
    assert len(result.rooms) == 1


def test_non_gas_home_does_not_attribute_gas_to_heating():
    data = build_home()
    data.config.heat_source = HeatSourceConfig(HeatSourceType.HEAT_PUMP, 3.5)
    result = analyze_home(data)
    assert result.heating_gas_today.value is None
    assert result.heating_cost_today.value is None


def test_dynamic_gas_price():
    data = build_home()
    data.gas_price = TimeSeries.from_pairs("price", [(data.rooms[0].window_start, 1.0)])
    result = analyze_home(data)
    assert result.heating_cost_today.value is not None
    assert "Dynamic" in (result.heating_cost_today.note or "")


def test_exports():
    result = analyze_home(build_home())
    doc = json.loads(to_json(result, extra={"synthetic": True}))
    assert doc["meta"]["synthetic"] is True
    assert doc["rooms"][0]["values"]["heating_rate"]["provenance"] == "calculated"
    files = to_csv(result)
    assert set(files) == {"values.csv", "segments.csv", "data_issues.csv", "recommendations.csv", "daily.csv"}
    assert files["values.csv"].startswith("scope,metric,value")
    assert files["daily.csv"].startswith("date,gas_m3,outdoor_mean_c,degree_days")


def test_home_without_rooms_reports_unknown_heating_not_zero():
    data = build_home()
    data.rooms = []
    data.heating_hours = set()
    data.demand_known_hours = set()
    result = analyze_home(data)
    assert result.gas_today.value is not None  # the meter itself is still measured
    assert result.heating_gas_today.value is None
    assert result.heating_cost_today.value is None
    assert result.heating_cost_month.value is None
    assert result.data_quality is None
    assert "no_rooms" in {i.code for i in result.issues}


def test_user_provided_heat_loss_is_used_only_when_not_measured():
    from heating_core.models.results import Provenance

    data = build_home()
    data.config.known_heat_loss = 180.0
    result = analyze_home(data)
    assert result.house_heat_loss.value == 180.0
    assert result.house_heat_loss.provenance == Provenance.CONFIGURED
    # 180 W/K * 24 / 1000 * 2900 K·d * (1.25 / (9.769 * 0.9)) EUR/kWh
    assert result.season_cost.value == pytest.approx(180 * 24 / 1000 * 2900 * 1.25 / (9.769 * 0.9), abs=2)


def test_measured_savings_wired_into_home_result():
    data = build_home()
    result = analyze_home(data)
    assert result.measured_savings_percent.value is None
    assert "not been switched" in result.measured_savings_percent.note
    data.control_activated = data.now.date()
    result = analyze_home(data)
    assert result.measured_savings_percent.value is None  # only 3 days of synthetic data
    assert "≥10" in result.measured_savings_percent.note


def test_heating_limit_learned_and_used_for_degree_days():
    """60 days, gas follows max(0, 14 − T): limit learned, degree days on that base (SYNTHETIC)."""
    from heating_core.engine import daily_gas_and_degree_days

    now = datetime(2026, 11, 30, 12, tzinfo=UTC)
    start = now - timedelta(days=60)
    gas, out = [], []
    for h in range(60 * 24):
        t = start + timedelta(hours=h)
        temp = 20 - 15 * h / (60 * 24)  # September-like to winter-like
        out.append((t, temp))
        gas.append((t, (0.8 + 0.6 * max(0.0, 14.0 - temp)) / 24))
    data = HomeData(
        config=HomeConfig(), now=now, tz=UTC, rooms=[], gas_hourly=gas,
        outdoor_hourly=TimeSeries.from_pairs("out", out, "°C"),
    )
    result = analyze_home(data)
    assert result.heating_limit.is_known and abs(result.heating_limit.value - 14.0) <= 0.5
    assert result.as_dict()["values"]["heating_limit"]["value"] == result.heating_limit.value
    # no heat loss known: use is compared with the house's own earlier weeks
    si = result.score_inputs
    assert si.use_reference == "own_history" and abs(si.use_ratio - 1.0) < 0.1
    assert result.as_dict()["score_inputs"]["use_reference"] == "own_history"
    # degree days now count from the learned limit: a 16 °C day has none,
    # while the fixed 18 °C base would count 2
    i = 15  # about 16 °C
    assert result.daily_rows[i][2] == 0.0
    assert daily_gas_and_degree_days(data)[i][2] > 1.5


def test_reference_is_frozen_only_from_a_model_that_predicts_well():
    from datetime import date

    from heating_core.engine import _reference_candidate

    now = datetime(2026, 12, 30, 12, tzinfo=UTC)
    raw = []
    for i in range(60):
        t = 20 - 15 * i / 60
        raw.append((date(2026, 10, 1) + timedelta(days=i), 0.8 + 0.6 * max(0.0, 14.0 - t), [t] * 24))
    data = HomeData(config=HomeConfig(), now=now, tz=UTC, rooms=[])
    assert _reference_candidate(data, raw) is None  # control never activated
    data.control_activated = date(2026, 12, 1)
    ref = _reference_candidate(data, raw)
    assert ref is not None and abs(ref["limit"] - 14.0) <= 0.5 and abs(ref["slope"] - 0.6) < 0.05
    # use changed half way, with warm and cold days before and after the change (so a
    # change in time cannot be mistaken for "colder means more"): the model does not
    # predict the later days, so nothing is frozen
    import math

    mixed = []
    for i in range(60):
        t = 11 + 7 * math.sin(i / 2.5)
        g = (0.8 + 0.6 * max(0.0, 14.0 - t)) * (3 if i >= 45 else 1)
        mixed.append((date(2026, 10, 1) + timedelta(days=i), g, [t] * 24))
    assert _reference_candidate(data, mixed) is None


def test_waste_signs_are_room_hours_over_room_demand_hours():
    """Audit HO-A-012/013: numerator and denominator in the same unit (room-hours).

    Before 0.18 the numerator was summed per room while the denominator
    counted house-level clock hours with any demand, and heat from a radiator
    without thermostat head counted as waste. Now: signs per room, capped at
    that room's own demand; bypass hours are reported but are not waste.
    """
    from types import SimpleNamespace

    from heating_core.engine import _score_inputs
    from heating_core.models.results import Value

    now = datetime(2026, 11, 30, tzinfo=UTC)
    start = now - timedelta(days=10)

    def room(rid):
        return RoomData(room_id=rid, name=rid, window_start=start, window_end=now,
                        temperature=TimeSeries.from_pairs("t", [(start, 20.0)], "°C"))

    def profile(demand_h, window_min, ineffective_h=0.0):
        return SimpleNamespace(
            heating_hours_per_day=Value(demand_h, "h/d", "measured", "high"),
            window_open_heating_minutes=Value(window_min, "min", "measured", "high"),
            ineffective_heating=[{"hours": ineffective_h}] if ineffective_h else [],
            setpoint_deviation=Value.unknown("°C", "x"),
        )

    fit = SimpleNamespace(base_m3_per_day=None, limit=Value.unknown("°C", "x"), status="collecting", change=None)
    data = HomeData(config=HomeConfig(), now=now, tz=UTC, rooms=[room("a"), room("b")])
    data.heating_hours = {start + timedelta(hours=h) for h in range(0, 240, 4)}
    bypass = [SimpleNamespace(code="uncontrolled_overheating", evidence={"hours_per_day": 8.3})]
    # bypass heat alone is not waste
    si = _score_inputs(data, [profile(1.0, 0), profile(1.0, 0)], bypass, [], [], fit, ua=None, efficiency=0.9)
    assert si.heat_hours_per_day == 2.0 and si.waste_share == 0.0 and si.bypass_hours_per_day == 8.3
    # both rooms: 0.5 h/day heating with the window open (300 min in 10 days): 1 of 2 room-hours
    si = _score_inputs(data, [profile(1.0, 300), profile(1.0, 300)], [], [], [], fit, ua=None, efficiency=0.9)
    assert si.waste_hours_per_day == 1.0 and si.waste_share == 0.5
    # a room cannot show more signs than it asked for heat
    si = _score_inputs(data, [profile(0.5, 6000, 30.0), profile(1.5, 0)], [], [], [], fit, ua=None, efficiency=0.9)
    assert si.waste_hours_per_day == 0.5 and si.waste_share == 0.25


def test_structural_change_is_not_scored_as_saving_or_waste():
    from types import SimpleNamespace

    from heating_core.analytics.heating_limit import StructuralChange
    from heating_core.engine import _score_inputs

    now = datetime(2026, 11, 30, tzinfo=UTC)
    data = HomeData(config=HomeConfig(), now=now, tz=UTC, rooms=[])
    data.reference = {"limit": 14.0, "base": 0.2, "slope": 0.1, "until": "2026-11-01"}
    raw, rows = [], []
    for i in range(30):
        d = (now - timedelta(days=30 - i)).date()
        t = 4.0
        raw.append((d, 0.2 + 0.3 * 10, [t] * 24))
        rows.append((d, 0.2 + 0.3 * 10, 10.0))
    change = StructuralChange(on=(now - timedelta(days=25)).date(), before=0.1, after=0.3, change_pct=200,
                              f_stat=40.0, kind="unexplained", days_after=25)
    fit = SimpleNamespace(base_m3_per_day=0.2, change=change, validation_error_pct=10.0)
    si = _score_inputs(data, [], [], rows, raw, fit, ua=None, efficiency=0.9)
    assert si.use_ratio is None and si.missing["use"] == "structural_change"
    # with a heat loss from a label or calculation the comparison is absolute: still scored
    si2 = _score_inputs(data, [], [], rows, raw, fit, ua=85.0, efficiency=0.9)
    assert si2.use_ratio is not None


def test_reference_candidate_records_period_behaviour_and_quality():
    import math
    from datetime import date

    from heating_core.engine import _reference_candidate

    raw = []
    for i in range(60):
        t = 12 + 7 * math.sin(i / 2.5)
        raw.append((date(2026, 10, 1) + timedelta(days=i), 0.3 + 0.3 * max(0.0, 14.0 - t), [t] * 24))
    data = HomeData(config=HomeConfig(), now=datetime(2026, 12, 30, tzinfo=UTC), tz=UTC, rooms=[])
    data.control_activated = date(2026, 12, 1)
    ref = _reference_candidate(data, raw)
    for key in ("limit", "base", "slope", "r_squared", "rmse_m3_per_day", "validation_error_pct", "period_from",
                "period_until", "days", "confidence", "heating_behaviour", "comfort"):
        assert key in ref
    assert ref["heating_behaviour"]["control_active_during_period"] is False
    # a deliberate new reference: learned from that day on, control was on
    data.reference_from = date(2026, 10, 15)
    ref2 = _reference_candidate(data, raw)
    assert ref2["period_from"] == "2026-10-15" and ref2["heating_behaviour"]["control_active_during_period"]


def test_saving_sensors_follow_the_reference_breakdown():
    from heating_core.engine import _savings_values

    b = {"valid": True, "reference_id": "r1", "days": 30, "since": "2026-12-01", "saved_m3": 18.0, "saved_low": 10.0,
         "saved_high": 26.0, "saved_pct": 20.0, "note": None}
    pct, gas, cost = _savings_values(b, 1.25)
    assert gas.value == 18.0 and gas.low == 10.0 and gas.provenance.value == "estimated"
    assert cost.value == 22.5 and "not a proven cause" in gas.note
    pct, gas, cost = _savings_values({**b, "valid": False, "note": "comfort_lower"}, 1.25)
    assert gas.value is None and "too cold" in gas.note


def test_daily_log_records_and_comfort_advice_from_the_stored_log():
    from heating_core.analytics.comfort_advice import ADVICE_DAYS

    from .test_comfort_advice import season

    data = build_home()
    data.rooms[0].name = "Gang"
    data.main_comfort = 21.0
    result = analyze_home(data)
    new = result.new_room_days["r1"]
    assert new and all(set(v) == {"h", "t", "o"} for v in new.values())
    assert result.rooms[0].comfort_advice.status == "learning"
    assert result.rooms[0].comfort_advice.days == len(new)

    # With a stored log of 100 days (thermostat off all the time) the advice is ready.
    data.room_days = {"r1": season(setpoint=lambda i: 5.0)}
    adv = analyze_home(data).rooms[0].comfort_advice
    assert adv.days >= ADVICE_DAYS and adv.status == "ready"
    assert adv.advice == 18.0 and adv.details.get("step_rule") is True
