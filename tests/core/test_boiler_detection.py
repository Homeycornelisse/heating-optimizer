"""Regression tests: burner detection, water sensors, activity classes, cycling.

ALL DATA SYNTHETIC. Expected values are set by construction (the scenario
says what really happened) or by hand calculation in the docstring, never
by running the code under test. Numbers refer to the scenario list in
docs/VALIDATION.md, section "Boiler analysis (0.18.0-beta.2)".
"""

from datetime import UTC, datetime, timedelta

import pytest
from heating_core.analytics import intervals as iv
from heating_core.analytics.boiler import analyze_boiler, assess_cycling, running_periods
from heating_core.analytics.boiler_analysis import BoilerInputs, analyze
from heating_core.analytics.burner import (
    DetectionParams,
    detect_power,
    detect_signal,
    gas_consistency,
    power_levels,
)
from heating_core.analytics.cycling_causes import SetpointChange, cycling_causes
from heating_core.analytics.water import WaterKind, classify_water_sensor, hourly_liters, water_usage

from .synthetic_boiler import BURNER, GAP, PUMP, STANDBY, T0, cycling_day, gas_readings, trace

H = timedelta(hours=1)
M = timedelta(minutes=1)


def at(minutes: float) -> datetime:
    return T0 + timedelta(minutes=minutes)


def minutes(periods) -> float:
    return iv.minutes(iv.total(periods))


# ------------------------------------------------------------------ intervals


def test_intervals_merge_subtract_and_never_negative():
    a = [(at(0), at(60)), (at(30), at(90))]
    assert iv.merge(a) == [(at(0), at(90))]
    assert minutes(a) == 90  # overlap counted once
    assert iv.subtract([(at(0), at(60))], [(at(10), at(20)), (at(50), at(70))]) == [(at(0), at(10)), (at(20), at(50))]
    assert iv.intersect([(at(0), at(60))], [(at(30), at(90)), (at(40), at(100))]) == [(at(30), at(60))]
    assert iv.subtract([(at(0), at(10))], [(at(-5), at(20))]) == []


# ------------------------------------------------------------------ 1. fluctuation around the threshold


def test_1_long_pump_run_wobbling_around_the_threshold_is_not_many_starts():
    """Pump runs 4 h at 54-60 W, burner never on. Truth: 0 burner starts.

    A burner threshold of 55 W lies inside the pump band: the old single
    threshold counts every wobble; the new detection shows the raw crossings
    but few filtered starts, and says the threshold is unreliable.
    """
    samples, truth, end = trace([(30, STANDBY), (240, PUMP), (30, STANDBY)], seed=3)
    assert truth == []
    old = running_periods(samples, 55, end)
    assert len(old) > 10  # the old count: many "starts"
    det = detect_power(samples, DetectionParams(55), T0, end)
    assert det.raw_crossings == len(old)
    assert det.starts <= 2
    assert det.near_threshold_share > 0.15
    a = analyze(BoilerInputs(T0, end, DetectionParams(55), power=samples))
    assert a.reliability in ("low", "insufficient")
    assert "threshold_in_steady_band" in a.reliability_reasons
    # with the threshold above the pump band: no burner at all, all pump
    good = detect_power(samples, DetectionParams(66), T0, end)
    assert good.starts == 0 and minutes(good.pump_only) == pytest.approx(240, abs=0.5)


# ------------------------------------------------------------------ 2. real short cycles


def test_2_separate_short_heating_cycles_are_each_counted():
    """Six 3-minute burns with 7-minute pump pauses. Truth: 6 starts of 3 min."""
    states = [(20, STANDBY)] + [(3, BURNER), (7, PUMP)] * 6 + [(20, STANDBY)]
    samples, truth, end = trace(states)
    det = detect_power(samples, DetectionParams(66), T0, end)
    assert det.starts == 6 == len(truth)
    for (s, e), (ts, te) in zip(det.burner, truth, strict=True):
        assert abs(s - ts) <= timedelta(seconds=15) and abs(e - te) <= timedelta(seconds=15)
    assert det.raw_crossings == 6 and det.rejected_blips == 0


def test_2b_a_single_spike_is_rejected_and_counted_not_hidden():
    """One 10-second spike to 80 W during pump time: not a burner run, but visible as a rejected blip."""
    samples = [(at(0), 57.0), (at(10), 80.0), (at(10) + timedelta(seconds=10), 57.0), (at(20), 2.0)]
    det = detect_power(samples, DetectionParams(66), T0, at(30))
    assert det.starts == 0 and det.rejected_blips == 1 and det.raw_crossings == 1


def test_2c_short_dip_inside_a_burn_is_bridged_and_counted():
    """A 40-second dip to pump level inside an 8-minute burn: one run, one bridged dip."""
    samples = [(at(0), 72.0), (at(4), 57.0), (at(4) + timedelta(seconds=40), 72.0), (at(8), 2.0)]
    det = detect_power(samples, DetectionParams(66), T0, at(20))
    assert det.starts == 1 and det.bridged_dips == 1
    assert det.burner[0] == (at(0), at(8))


# ------------------------------------------------------------------ 3. pump without burner signal


def test_3_pump_activity_without_burner_threshold_is_activity_not_burner():
    samples, _truth, end = trace([(10, STANDBY), (120, PUMP), (10, STANDBY)])
    a = analyze(BoilerInputs(T0, end, DetectionParams(None), power=samples))
    d = a.as_dict()
    assert a.basis == "activity" and d["starts"]["estimated"] is None and d["starts"]["activity"] == 1
    assert d["burner"]["hours"] is None  # unknown, not 0
    assert a.reliability == "low" and "no_burner_threshold" in a.reliability_reasons
    assert a.cycle.status in ("insufficient", "unreliable")


# ------------------------------------------------------------------ 4. missing measurements


def test_4_missing_power_readings_are_unknown_not_off():
    """10 h burning-cycles, then 3 h unavailable, then 11 h standby. Unknown time is not 'off'."""
    states = [(30, PUMP)] + [(5, BURNER), (5, PUMP)] * 57 + [(180, GAP), (660, STANDBY)]
    samples, truth, end = trace(states)
    det = detect_power(samples, DetectionParams(66), T0, end)
    assert minutes(det.unknown) == pytest.approx(180, abs=0.5)
    assert det.coverage == pytest.approx(1 - 180 / iv.minutes(end - T0), abs=0.001)
    assert det.starts == len(truth)
    # 24 h window but only 21 h measured; 12 h needed: judged; with 13 h unknown it would not be
    r = assess_cycling(det.burner, start=T0, end=end, method="indirect", unknown=det.unknown)
    assert r.measured_hours == pytest.approx(21.0, abs=0.1)
    r = assess_cycling(det.burner, start=T0, end=end, method="indirect", unknown=[(at(0), at(13 * 60))])
    assert r.status == "insufficient"


# ------------------------------------------------------------------ 5. irregular intervals


def test_5_irregular_sample_intervals_give_the_same_runs():
    states = [(20, STANDBY)] + [(4, BURNER), (8, PUMP)] * 10 + [(20, STANDBY)]
    regular, truth, end = trace(states, seed=5)
    irregular, _t, end2 = trace(states, seed=5, step=timedelta(seconds=5), jitter=timedelta(seconds=55))
    a = detect_power(regular, DetectionParams(66), T0, end)
    b = detect_power(irregular, DetectionParams(66), T0, end2)
    assert a.starts == b.starts == len(truth) == 10
    assert minutes(b.burner) == pytest.approx(40, abs=10 * 1.1)  # each edge within one sample spacing


# ------------------------------------------------------------------ 6-8. hot water in context


def _flow(events, end):
    """Flow sensor in l/min: ``events`` (start min, end min, l/min)."""
    pts = [(T0, 0.0)]
    for s, e, rate in events:
        pts += [(at(s), rate), (at(e), 0.0)]
    return sorted(pts)


def test_6_shower_without_heat_demand_is_likely_hot_water():
    """Burner 60-68 while 8 l/min flows 59-68; no room asks heat. Truth: 8 min hot water."""
    power = [(T0, 2.0), (at(60), 75.0), (at(68), 57.0), (at(70), 2.0)]
    a = analyze(BoilerInputs(T0, at(120), DetectionParams(66), power=power, demand={"r": [(T0, 0.0)]},
                             water=_flow([(59, 68, 8.0)], at(120)), water_kind=WaterKind.FLOW_L_MIN))
    assert a.classes["dhw_likely"] == pytest.approx(8)
    assert a.classes["dhw_possible"] == 0 and a.classes.get("space_heating", 0) == 0
    assert a.dhw_status == "estimated"


def test_7_shower_during_heat_demand_is_possible_hot_water_not_zero():
    """Heat demand all morning; shower 10 min during a burn. Old code: 0 min hot water.

    The overlap (10 min) is *possible* hot water, not dropped and not
    certain. The classes still add up to the burner time.
    """
    power = [(T0, 57.0), (at(30), 75.0), (at(90), 57.0), (at(120), 2.0)]
    demand = {"living": [(T0, 40.0), (at(120), 0.0)]}
    water = _flow([(50, 60, 8.0)], at(120))
    a = analyze(BoilerInputs(T0, at(120), DetectionParams(66), power=power, demand=demand, water=water,
                             water_kind=WaterKind.FLOW_L_MIN))
    assert a.classes["dhw_possible"] == pytest.approx(10)
    assert a.classes["dhw_likely"] == 0
    assert a.classes["space_heating"] == pytest.approx(50)
    burn = minutes(a.detection.burner)
    assert sum(a.classes[k] for k in ("space_heating", "dhw_likely", "dhw_possible", "unassigned")) == pytest.approx(burn)
    # the old subtraction gave 0; the fixed legacy report keeps the overlap apart
    old = analyze_boiler(a.detection.burner, [(T0, at(120))], [(at(50), at(60))])
    assert old.hot_water_minutes == 0 and old.hot_water_possible_minutes == 10


def test_8_cold_water_during_space_heating_is_not_called_hot_water():
    """A toilet flush (1 min) during heating: at most 'possible', never 'likely'. Flush without burner: nothing."""
    power = [(T0, 57.0), (at(10), 75.0), (at(40), 57.0), (at(60), 2.0)]
    demand = {"r": [(T0, 50.0), (at(60), 0.0)]}
    water = _flow([(20, 21, 6.0), (50, 51, 6.0)], at(60))
    a = analyze(BoilerInputs(T0, at(60), DetectionParams(66), power=power, demand=demand, water=water,
                             water_kind=WaterKind.FLOW_L_MIN))
    assert a.classes["dhw_likely"] == 0 and a.classes["dhw_possible"] == pytest.approx(1)
    assert a.classes["space_heating"] == pytest.approx(29)


# ------------------------------------------------------------------ 9-11, 14. water sensors


def test_9_cumulative_meter_in_m3():
    """+0.040 m³ (40 l) reported at 10:00: about 6.7 min of flow before it (at 6 l/min); timing estimated."""
    assert classify_water_sensor("m³", "total_increasing", "water") == (WaterKind.METER_M3, "unit")
    w = water_usage([(T0, 100.0), (at(600), 100.04)], WaterKind.METER_M3, T0, at(720))
    assert w.liters == pytest.approx(40) and w.estimated_timing
    (s, e), = w.periods
    assert e == at(600) and e - s == timedelta(minutes=40 / 6)


def test_10_flow_sensor_in_l_min_l_h_and_m3_h():
    """8 l/min for 5 minutes = 40 l, whatever the unit."""
    for unit, value, kind in (("L/min", 8.0, WaterKind.FLOW_L_MIN), ("l/h", 480.0, WaterKind.FLOW_L_H),
                              ("m³/h", 0.48, WaterKind.FLOW_M3_H)):
        assert classify_water_sensor(unit, "measurement", "volume_flow_rate")[0] == kind
        w = water_usage([(T0, 0.0), (at(10), value), (at(15), 0.0)], kind, T0, at(60))
        assert w.liters == pytest.approx(40) and w.periods == [(at(10), at(15))] and not w.estimated_timing
    # a flow sensor read as a meter (the old coordinator) would have made 8 000 l of it
    wrong = water_usage([(T0, 0.0), (at(10), 8.0), (at(15), 0.0)], WaterKind.METER_M3, T0, at(60))
    assert wrong.issues.get("outlier") == 1 and wrong.liters == 0
    # no unit: the user has to choose
    assert classify_water_sensor(None, "measurement", None)[0] == WaterKind.UNKNOWN
    assert classify_water_sensor(None, None, None, "flow_l_min") == (WaterKind.FLOW_L_MIN, "user")


def test_11_meter_reset_negative_step_and_outlier():
    pts = [(at(0), 500.0), (at(10), 500.010), (at(20), 500.005), (at(30), 500.020), (at(40), 0.004),
           (at(50), 0.006), (at(60), 9.0)]
    w = water_usage(pts, WaterKind.METER_M3, T0, at(120))
    # 10 l + (glitch ignored) 10 l + reset: 4 l + 2 l; the 9 m³ jump is an outlier
    assert w.liters == pytest.approx(26)
    assert w.issues == {"negative": 1, "reset": 1, "outlier": 1}


def test_14_missing_water_data_is_unknown_not_zero():
    power = [(T0, 2.0), (at(60), 75.0), (at(70), 2.0)]
    water = [(T0, None)]
    a = analyze(BoilerInputs(T0, at(120), DetectionParams(66), power=power, water=water,
                             water_kind=WaterKind.FLOW_L_MIN))
    d = a.as_dict()
    assert d["dhw"]["status"] == "unknown" and d["dhw"]["minutes"] is None
    assert d["dhw"]["reason"] == "too_little_water_data"
    # no water sensor at all
    b = analyze(BoilerInputs(T0, at(120), DetectionParams(66), power=power)).as_dict()
    assert b["dhw"]["status"] == "unknown" and b["dhw"]["reason"] == "no_water_sensor"


def test_14b_partial_water_data_is_classified_only_where_measured():
    power = [(T0, 2.0), (at(10), 75.0), (at(20), 2.0), (at(70), 75.0), (at(80), 2.0)]
    water = [(T0, None), (at(60), 0.0), (at(72), 8.0), (at(78), 0.0)]
    a = analyze(BoilerInputs(T0, at(120), DetectionParams(66), power=power, demand={"r": [(T0, 0.0)]},
                             water=water, water_kind=WaterKind.FLOW_L_MIN))
    assert a.classes["insufficient_data"] == pytest.approx(10)  # the first burn: no water reading
    assert a.classes["dhw_likely"] == pytest.approx(6)


def test_hourly_liters_from_statistics_for_meter_and_flow():
    rows = [(T0, 0.05, None), (T0 + H, None, 2.0)]
    assert hourly_liters(rows, WaterKind.METER_M3)[0] == (T0, pytest.approx(50))
    assert hourly_liters(rows, WaterKind.FLOW_L_MIN)[1] == (T0 + H, pytest.approx(120))
    assert hourly_liters(rows, WaterKind.UNKNOWN) == [(T0, None), (T0 + H, None)]


# ------------------------------------------------------------------ 12. overlapping demand


def test_12_overlapping_demand_of_two_rooms_counts_once():
    """Room A 10-12 h, room B 11-13 h; burner 10-13 h.

    Installation hours 3, room hours 4. The old code summed overlaps per
    room: 180 - 240 = -60 minutes "without demand".
    """
    a = [(at(600), at(720))]
    b = [(at(660), at(780))]
    runs = [(at(600), at(780))]
    r = analyze_boiler(runs, a + b)
    assert r.no_demand_minutes == 0
    an = analyze(BoilerInputs(T0, at(1440), DetectionParams(66),
                              power=[(T0, 2.0), (at(600), 75.0), (at(780), 2.0)],
                              demand={"a": [(T0, 0.0), (at(600), 30.0), (at(720), 0.0)],
                                      "b": [(T0, 0.0), (at(660), 30.0), (at(780), 0.0)]}))
    d = an.as_dict()["demand"]
    assert d["installation_hours"] == 3.0 and d["room_hours"] == 4.0 and d["clock_hours"] == 24.0
    assert an.classes["space_heating"] == 180 and an.classes["unassigned"] == 0


# ------------------------------------------------------------------ 13. cycling across a clock hour


def test_13_cycling_split_by_a_clock_hour_is_still_found():
    """Short runs at 10:48, 10:55, 11:02, 11:09 (2 min, 5-min pauses): 2 + 2 per clock hour.

    Per clock hour (the old method) no hour reaches three runs; within any
    60 minutes there are four.
    """
    runs = [(at(m), at(m + 2)) for m in (648, 655, 662, 669)]
    r = assess_cycling(runs, start=T0, end=at(1440), method="indirect", demand=[(at(600), at(720))])
    assert r.status == "suspected" and r.counts["short_cycling"] == 4 and r.cycling_hours == 2


# ------------------------------------------------------------------ 18. unreliable detection


def test_18_unreliable_detection_gives_no_cycling_verdict():
    samples, _truth, end = trace([(60, STANDBY), *cycling_day(110)[1:]], seed=11)
    a = analyze(BoilerInputs(T0, end, DetectionParams(55), power=samples,
                             demand={"r": [(T0, 50.0)]}))
    assert a.reliability in ("low", "insufficient")
    assert a.cycle.status == "unreliable" and a.cycle.share is None
    # a suggestion is offered, never applied
    assert a.suggestion["burner_threshold"] == pytest.approx(66, abs=2) and a.inputs.params.burner_on == 55


# ------------------------------------------------------------------ 19. heat pump


def test_19_heat_pump_is_not_judged_by_boiler_criteria():
    samples, _t, end = trace(cycling_day(120))
    a = analyze(BoilerInputs(T0, end, DetectionParams(66), power=samples, applicable=False))
    assert a.cycle.status == "not_applicable" and a.cycle.share is None
    assert "not_gas_boiler" in a.reliability_reasons


# ------------------------------------------------------------------ practice case (section 2 of the assignment)


def test_practice_case_threshold_in_pump_band_versus_suggested_threshold():
    """Shaped after the owner's case: pump 54-60 W, burner 68-90 W, thresholds 20/55 W.

    Truth: 100 burns of 2 min with 5-min pump pauses. With 55 W the result
    is flagged unreliable; the suggested threshold (from the power levels
    alone) finds the 100 burns and the gas meter agrees.
    """
    samples, truth, end = trace(cycling_day(100), seed=7)
    gas = gas_readings(truth, T0, end, rate_m3_h=1.5)
    bad = analyze(BoilerInputs(T0, end, DetectionParams(55, pump_on=20), power=samples, gas=gas))
    assert bad.reliability in ("low", "insufficient") and bad.cycle.status == "unreliable"
    sug = power_levels(samples, T0, end).suggested_burner
    assert 62 <= sug <= 68
    good = analyze(BoilerInputs(T0, end, DetectionParams(sug, pump_on=20), power=samples, gas=gas))
    assert good.detection.starts == len(truth) == 100
    assert good.gas_check.verdict == "consistent" and good.gas_check.rate == pytest.approx(1.5, abs=0.1)
    assert good.reliability == "high"


# ------------------------------------------------------------------ direct signal, gas check, levels


def test_direct_burner_signal_gives_confirmed_starts():
    sig = [(T0, False), (at(10), True), (at(14), False), (at(30), True), (at(33), False), (at(40), None)]
    det = detect_signal(sig, T0, at(60))
    assert det.method == "direct" and det.starts == 2 and minutes(det.unknown) == 20
    a = analyze(BoilerInputs(T0, at(60), burner_signal=sig)).as_dict()
    assert a["starts"]["confirmed"] == 2 and a["starts"]["estimated"] is None and a["estimated"] is False


def test_gas_check_flags_burner_hours_that_gas_does_not_follow():
    """Gas only in the morning, detected burner time only in the evening: inconsistent."""
    burner = [(at(1080 + 10 * i), at(1085 + 10 * i)) for i in range(30)]
    gas = [(at(0), 0.0)] + [(at(m), round(0.1 * (k + 1), 3)) for k, m in enumerate(range(60, 600, 30))] + [(at(1440), 1.8)]
    chk = gas_consistency(burner, gas, T0, at(1440))
    assert chk.verdict == "inconsistent" and chk.gas_without_burner > 0.9


def test_power_levels_find_standby_pump_and_burner():
    samples, _t, end = trace(cycling_day(60))
    lv = power_levels(samples, T0, end)
    ws = [w for w, _ in lv.levels]
    assert len(ws) == 3 and ws[0] < 10 and 54 <= ws[1] <= 60 and 68 <= ws[2] <= 80 and lv.separable


# ------------------------------------------------------------------ causes (advice only)


def test_cycling_causes_tell_boiler_side_from_control_side():
    """Burns every 7 min during one long demand: the boiler's own on/off (installer), not room control."""
    burner = [(at(60 + 7 * i), at(62 + 7 * i)) for i in range(40)]
    rooms = {"living": [(at(55), at(400))]}  # first burn 5 min into the request: a demand start
    c = cycling_causes(burner, start=T0, end=at(1440), room_demand=rooms)
    assert c["status"] == "ok" and c["within_demand"] == 39 and c["at_demand_start"] == 1
    assert [x["code"] for x in c["contributors"]] == ["boiler_cycles_within_demand"]
    assert "burner_starts" in c["shadow"]["unknown_effects"]

    # starts right after target increases by the optimizer, each a new short demand
    burner = [(at(100 + 60 * i), at(103 + 60 * i)) for i in range(8)]
    rooms = {"a": [(at(99 + 60 * i), at(110 + 60 * i)) for i in range(8)]}
    changes = [SetpointChange(at(98 + 60 * i), "a", 17.0, 19.0, True) for i in range(8)]
    c = cycling_causes(burner, start=T0, end=at(1440), room_demand=rooms, setpoints=changes)
    codes = [x["code"] for x in c["contributors"]]
    assert "setpoint_changes" in codes and c["after_setpoint_increase_by_optimizer"] == 8
    assert cycling_causes(burner, start=T0, end=at(1440), room_demand=rooms, reliable=False)["status"] == "insufficient"


def test_classes_partition_the_burner_time_exactly():
    """Whatever mix of demand and water: the classes add up to the burner time, none negative."""
    samples, _truth, end = trace(cycling_day(40), seed=2)
    demand = {"a": [(T0, 0.0), (at(60), 30.0), (at(200), 0.0)], "b": [(T0, 0.0), (at(150), 30.0), (at(250), 0.0)]}
    water = _flow([(70, 80, 7.0), (180, 186, 9.0), (260, 262, 5.0)], end)
    a = analyze(BoilerInputs(T0, end, DetectionParams(66), power=samples, demand=demand, water=water,
                             water_kind=WaterKind.FLOW_L_MIN))
    parts = ("space_heating", "dhw_likely", "dhw_possible", "keep_warm", "unassigned")
    assert all(a.classes[k] >= 0 for k in parts)
    assert sum(a.classes[k] for k in parts) == pytest.approx(minutes(a.detection.burner))


def test_reliability_is_never_high_for_activity_only_or_low_coverage():
    """1 h of readings, then the plug became unavailable: 23 h unknown."""
    samples, _t, end = trace([(60, PUMP), (1, GAP)])
    a = analyze(BoilerInputs(T0, T0 + 24 * H, DetectionParams(66), power=samples))
    assert a.reliability == "insufficient" and "low_coverage" in a.reliability_reasons


def test_no_boiler_data_at_all():
    a = analyze(BoilerInputs(T0, T0 + 24 * H))
    d = a.as_dict()
    assert a.reliability == "insufficient" and d["method"] == "none" and d["starts"]["estimated"] is None
    assert a.cycle.status == "insufficient"


def test_detection_params_from_config_and_defaults():
    p = DetectionParams.from_config({"burner_threshold": 66, "run_threshold": 20, "confirm_seconds": 45})
    assert p.burner_on == 66 and p.burner_off_w == 63 and p.pump_off_w == 17
    assert p.confirm == timedelta(seconds=45) and p.bridge == timedelta(seconds=60)
    assert DetectionParams.from_config({"burner_threshold": 66, "burner_off_threshold": 70}).burner_off_w == 66


def test_utc_everywhere():
    assert T0.tzinfo is UTC


# ------------------------------------------------------------------ rating plate


def test_rating_plate_rules_out_an_impossible_gas_rate():
    """Burner minimum 8.0 kW gross (rating plate) = 0.82 m³/h at 9.769 kWh/m³.

    Threshold 55 W in the pump band counts pump time as burner time: gas per
    "burner hour" 0.43 m³/h, about half the burner's minimum. Impossible, so
    the detection is rejected, even where the hour-by-hour fit looks good.
    """
    samples, truth, end = trace(cycling_day(100), seed=7)
    gas = gas_readings(truth, T0, end, rate_m3_h=1.5)
    plate = {"min_input_kw": 8.0, "max_input_kw": 36.3}
    bad = analyze(BoilerInputs(T0, end, DetectionParams(55), power=samples, gas=gas, **plate))
    assert bad.gas_check.rate < 8.0 / 9.769 * 0.85
    assert bad.gas_check.verdict == "inconsistent" and bad.gas_check.rate_out_of_range == "below"
    assert "rate_below_minimum" in bad.reliability_reasons
    good = analyze(BoilerInputs(T0, end, DetectionParams(66), power=samples, gas=gas, **plate))
    assert good.gas_check.verdict == "consistent" and good.reliability == "high"
    assert good.as_dict()["rating"]["rate_range_m3_h"] == [0.7, 4.09]


def test_load_below_the_burner_minimum_explains_unavoidable_cycling():
    """Demand 10 h; gas 1.5 m³/h × 2/7 of the time ≈ 0.43 m³/h ≈ 4.2 kW < 8 kW minimum.

    By hand: 100 burns × 2 min = 200 min × 1.5 m³/h = 5.0 m³ over the
    demand hours (~11.8 h) ≈ 0.42 m³/h × 9.769 ≈ 4.1 kW: ratio ≈ 0.52.
    """
    samples, truth, end = trace(cycling_day(100), seed=7)
    gas = gas_readings(truth, T0, end, rate_m3_h=1.5)
    demand = {"r": [(T0, 0.0), (at(30), 40.0), (at(30 + 700), 0.0)]}
    a = analyze(BoilerInputs(T0, end, DetectionParams(66), power=samples, gas=gas, demand=demand,
                             min_input_kw=8.0, max_input_kw=36.3))
    assert a.load["below_minimum"] and a.load["ratio"] == pytest.approx(0.52, abs=0.08)
    c = cycling_causes(a.detection.burner, start=T0, end=end, room_demand={"r": a.demand_installation}, load=a.load)
    assert c["contributors"][0]["code"] == "load_below_minimum" and c["contributors"][0]["party"] == "installer"
    # without a rating plate: no load verdict at all, not a guess
    assert analyze(BoilerInputs(T0, end, DetectionParams(66), power=samples, gas=gas, demand=demand)).load is None


def test_timeline_for_the_panel_lists_burner_and_pump_only_periods():
    """Six 3-minute burns 20 min after the start, 7-minute pump pauses: minutes from the window start."""
    states = [(20, STANDBY)] + [(3, BURNER), (7, PUMP)] * 6 + [(20, STANDBY)]
    samples, truth, end = trace(states)
    d = analyze(BoilerInputs(T0, end, DetectionParams(66), power=samples)).as_dict()
    burner = d["timeline"]["burner"]
    assert len(burner) == 6
    assert burner[0][0] == pytest.approx(20, abs=0.3) and burner[0][1] == pytest.approx(23, abs=0.3)
    assert burner[1][0] == pytest.approx(30, abs=0.3)
    assert len(d["timeline"]["pump_only"]) >= 5
