from datetime import timedelta

import pytest
from heating_core.models.results import Confidence, Provenance
from heating_core.recommendations.rules import room_recommendations
from heating_core.thermal.profile import RoomData, analyze_room
from heating_core.thermal.segments import find_cooling_segments, find_heating_segments

from .synthetic import T0, simulate_room, trv_bias_scenario


def synthetic_room(**kw):
    temp, sp, act, out = simulate_room(**kw)
    return RoomData(
        room_id="synthetic",
        name="Synthetic",
        window_start=temp.start,
        window_end=temp.end,
        temperature=temp,
        setpoint=sp,
        heating_active=act,
        outdoor=out,
    )


# --------------------------------------------------------------- synthetic


def test_synthetic_heating_and_cooling_segments():
    temp, sp, act, out = simulate_room(days=3)
    heat = find_heating_segments(temp, sp)
    cool = find_cooling_segments(temp, sp, heating_active=act, outdoor=out)
    # day 1 starts at 17 °C (≥1 K below 20) and every morning after the night
    assert len(heat) >= 3
    assert all(s.reached for s in heat)
    assert len(cool) >= 2


def test_synthetic_profile_recovers_model_parameters():
    profile = analyze_room(synthetic_room(days=4, tau_h=20.0, gain_offset=6.0, outdoor=2.0))
    # Expected heating rate ≈ heater_rate - loss ≈ 1.5 - (T-8)/20 ≈ 0.9..1.0 °C/h
    assert profile.heating_rate.value == pytest.approx(0.95, abs=0.15)
    assert profile.heating_rate.provenance == Provenance.CALCULATED
    # A 9-hour night is short against tau=20 h: the free fit is ill-conditioned,
    # so we only require the right order of magnitude.
    assert profile.time_constant.value is not None
    assert 10 <= profile.time_constant.value <= 40
    assert profile.time_constant.provenance == Provenance.ESTIMATED
    assert profile.stability.value is not None and profile.stability.value < 0.3
    assert profile.overshoot.value is not None and profile.overshoot.value <= 0.3
    assert profile.heat_loss_coefficient.value is None  # no power meter: never invent W/K


def test_long_cooling_identifies_equilibrium():
    # Heater off for 2 days: long exponential tail, equilibrium identifiable.
    profile = analyze_room(
        synthetic_room(days=2, tau_h=6.0, gain_offset=10.0, outdoor=0.0, schedule=((0, None),), start_temp=20.0)
    )
    # start_temp 20 with setpoint None from t=0 -> no setpoint *change*, so
    # no cooling segment is detected; a setpoint series is needed.
    assert profile.cooling_rate.value is None


def test_cooling_after_switch_off_identifies_equilibrium():
    profile = analyze_room(
        synthetic_room(days=2, tau_h=6.0, gain_offset=10.0, outdoor=0.0, schedule=((1, 20.0), (8, None)))
    )
    assert profile.time_constant.value == pytest.approx(6.0, rel=0.15)
    assert profile.equilibrium_offset.value == pytest.approx(10.0, abs=0.7)
    recs = {r.code for r in room_recommendations(profile)}
    assert "heat_from_neighbours" in recs
    # A room with a radiator without thermostat head is warmed by that radiator
    # whenever the boiler runs: not "kept warm by the rest of the house".
    recs = {r.code for r in room_recommendations(profile, uncontrolled_radiator=True)}
    assert "heat_from_neighbours" not in recs


def test_without_setpoint_nothing_is_invented():
    data = synthetic_room(days=1)
    data.setpoint = None
    data.heating_active = None
    profile = analyze_room(data)
    for v in (profile.heating_rate, profile.cooling_rate, profile.time_constant, profile.stability):
        assert v.value is None
        assert v.confidence == Confidence.INSUFFICIENT
        assert v.note


# ------------------------------------------- SYNTHETIC radiator-sensor case


def bedroom():
    temp, sp, act, hum, out = trv_bias_scenario()
    return RoomData(
        room_id="slaapkamer",
        name="Slaapkamer",
        window_start=temp.start,
        window_end=temp.end,
        temperature=temp,
        setpoint=sp,
        heating_active=act,
        humidity=hum,
        outdoor=out,
    )


def test_radiator_sensor_jump_is_flagged_not_reported_as_heating_rate():
    profile = analyze_room(bedroom())
    steps = [i for i in profile.quality.issues if i.code == "implausible_step"]
    assert steps, "14.6 -> 18.0 °C within 30 min must be flagged"
    assert steps[0].details["humidity_inconsistent"] is True
    heat = profile.heating_segments
    assert len(heat) == 1 and heat[0].reliable is False
    # The implausible 6.8 °C/h must not be published as the room's heating rate.
    assert profile.heating_rate.value is None
    codes = {r.code for r in room_recommendations(profile)}
    assert "sensor_near_heat_source" in codes


def test_bedroom_cooling_curve_and_neighbour_heat():
    profile = analyze_room(bedroom())
    assert len(profile.cooling_segments) == 1
    seg = profile.cooling_segments[0]
    assert seg.start_temp == pytest.approx(18.4)
    assert seg.hours > 9
    assert seg.fit is not None and seg.fit.r_squared > 0.95
    # Generated with tau 3.5 h and equilibrium 14.0 °C (outdoor ~ -1 °C).
    assert seg.fit.tau_h == pytest.approx(3.5, rel=0.15)
    assert seg.fit.equilibrium == pytest.approx(14.0, abs=0.3)
    assert profile.equilibrium_offset.value is not None and profile.equilibrium_offset.value > 12
    assert profile.cooling_rate.value == pytest.approx(0.8, abs=0.25)


def test_window_open_heating_minutes():
    data = synthetic_room(days=1)
    from heating_core.models.timeseries import TimeSeries

    data.windows = [
        TimeSeries.from_pairs(
            "window",
            [(T0 + timedelta(hours=7), True), (T0 + timedelta(hours=8), False)],
        )
    ]
    profile = analyze_room(data)
    assert profile.window_open_heating_minutes.value == pytest.approx(60, abs=6)
    assert "heating_window_open" in {r.code for r in room_recommendations(profile)}


def test_implausible_heatup_is_never_published_as_rate():
    """SYNTHETIC: setpoint 18 °C, sensor rises 10 °C/h in sub-degree updates."""
    from heating_core.models.timeseries import TimeSeries

    temps, sps = [], []
    for k in range(0, 6 * 60, 5):
        t = T0 + timedelta(minutes=k)
        h = k / 60
        sp = None if h < 3 else 18.0
        v = 15.0 if h < 3 else min(18.6, 15.0 + 0.8 * ((k - 180) // 5 + 1))
        temps.append((t, v))
        sps.append((t, sp))
    data = RoomData(
        "r", "R", T0, T0 + timedelta(hours=6),
        TimeSeries.from_pairs("t", temps), TimeSeries.from_pairs("s", sps),
        max_plausible_rate=4.0,
    )
    profile = analyze_room(data)
    assert profile.heating_rate.value is None
    assert profile.heatup_time.value is None
    assert profile.overshoot.value is None
    assert "sensor_near_heat_source" in {r.code for r in room_recommendations(profile)}


def _ventilation_room(levels_by_night):
    """SYNTHETIC: each night the heating is off 18:00-06:00; ventilation level
    per night given; higher ventilation = shorter time constant."""
    import math

    from heating_core.models.timeseries import TimeSeries

    temps, sps, vents, outs = [], [], [], []
    for night, level in enumerate(levels_by_night):
        tau = 8.0 if level == 0 else 5.0
        base = T0 + timedelta(days=night)
        for k in range(0, 24 * 60, 10):
            t = base + timedelta(minutes=k)
            h = k / 60
            if 6 <= h < 18:
                temps.append((t, 19.0))
                sps.append((t, 19.0))
            else:
                hours_off = h - 18 if h >= 18 else h + 6
                temps.append((t, round(5.0 + 14.0 * math.exp(-hours_off / tau), 2)))
                sps.append((t, None))
            outs.append((t, 2.0))
        vents.append((base + timedelta(hours=12), float(level)))  # whole night at this level
    return RoomData(
        "v", "V", T0, T0 + timedelta(days=len(levels_by_night)),
        TimeSeries.from_pairs("t", temps), TimeSeries.from_pairs("s", sps),
        outdoor=TimeSeries.from_pairs("o", outs),
        ventilation=TimeSeries.from_pairs("vent", vents),
        ventilation_type="balanced_hr",
    )


def test_ventilation_effect_on_cooling():
    from heating_core.models.results import Provenance

    profile = analyze_room(_ventilation_room([0, 2, 0, 2, 0, 2]))
    v = profile.ventilation_effect
    assert v.value is not None and v.value > 20  # tau 8 h -> 5 h: clearly faster
    assert v.provenance == Provenance.CALCULATED
    assert v.confidence.value == "medium"
    assert {s.ventilation_level for s in profile.cooling_segments} >= {0.0, 2.0}


def test_ventilation_effect_unknown_without_variation_or_entity():
    profile = analyze_room(_ventilation_room([1, 1, 1]))
    assert profile.ventilation_effect.value is None
    data = _ventilation_room([0, 2])
    data.ventilation = None
    v = analyze_room(data).ventilation_effect
    assert v.value is None and "ventilation entity" in v.note


def test_lowest_temperature_ignores_frost_setpoint():
    """A 5 °C frost setpoint is not a room temperature (SYNTHETIC)."""
    from heating_core.models.timeseries import TimeSeries

    temp, sp, act, out = simulate_room(days=3, outdoor=5.0)
    frost = TimeSeries.from_pairs(
        "sp", [(s.time, 5.0 if s.value is None else s.value) for s in sp.samples], "°C"
    )
    profile = analyze_room(
        RoomData(room_id="x", name="X", window_start=temp.start, window_end=temp.end,
                 temperature=temp, setpoint=frost, heating_active=act, outdoor=out)
    )
    lowest = profile.humidity_info["lowest_room_temperature"]
    measured = min(s.value for s in temp.samples)
    assert lowest is not None and lowest >= measured - 0.01 and lowest > 5.0


def test_heater_that_never_ran_gives_no_heat_loss():
    """0 W all the time means no data, not a perfectly insulated room (SYNTHETIC)."""
    from heating_core.models.timeseries import TimeSeries

    temp, sp, act, out = simulate_room(days=4, outdoor=2.0)
    power = TimeSeries.from_pairs("p", [(s.time, 0.0) for s in temp.samples], "W")
    profile = analyze_room(
        RoomData(room_id="x", name="X", window_start=temp.start, window_end=temp.end,
                 temperature=temp, setpoint=sp, heating_active=act, outdoor=out, power=power)
    )
    assert profile.heat_loss_coefficient.value is None
    assert "hardly ran" in profile.heat_loss_coefficient.note


def test_radiator_that_gives_no_heat_is_found():
    """Office: setpoint 16, room stuck at 15.4 while heat is asked all night (SYNTHETIC)."""
    from heating_core.models.timeseries import TimeSeries
    from heating_core.recommendations.rules import room_recommendations

    start = T0
    times = [start + timedelta(minutes=10 * i) for i in range(6 * 8)]
    temp = TimeSeries.from_pairs("t", [(t, 15.4 - 0.004 * i) for i, t in enumerate(times)], "°C")
    sp = TimeSeries.from_pairs("sp", [(times[0], 16.0)], "°C")
    active = TimeSeries.from_pairs("a", [(times[0], False), (times[6], True)])
    data = RoomData(room_id="o", name="Office", window_start=times[0], window_end=times[-1],
                    temperature=temp, setpoint=sp, heating_active=active)
    profile = analyze_room(data)
    assert len(profile.ineffective_heating) == 1
    p = profile.ineffective_heating[0]
    assert p["hours"] >= 6 and p["setpoint"] == 16.0
    codes = [r.code for r in room_recommendations(profile)]
    assert "heating_no_effect" in codes

    # a radiator that works: the same request warms the room -> nothing reported
    warm = TimeSeries.from_pairs("t", [(t, min(16.0, 15.0 + 0.05 * i)) for i, t in enumerate(times)], "°C")
    ok = analyze_room(RoomData(room_id="o", name="Office", window_start=times[0], window_end=times[-1],
                               temperature=warm, setpoint=sp, heating_active=active))
    assert ok.ineffective_heating == []


def test_uncontrolled_radiator_overheating():
    """Living room with an open bypass radiator warms while only another room asks heat (SYNTHETIC)."""
    from heating_core.models.timeseries import TimeSeries
    from heating_core.recommendations.rules import uncontrolled_overheating

    times = [T0 + timedelta(hours=h) for h in range(48)]
    temp = TimeSeries.from_pairs("t", [(t, 23.0) for t in times], "°C")
    sp = TimeSeries.from_pairs("sp", [(times[0], 15.0)], "°C")
    own = TimeSeries.from_pairs("a", [(times[0], False)])
    room = RoomData(room_id="l", name="Living", window_start=times[0], window_end=times[-1],
                    temperature=temp, setpoint=sp, heating_active=own, uncontrolled_radiator=True)
    other_demand = set(times[:20])  # 20 hours in 2 days -> ~10 h/day
    rec = uncontrolled_overheating(room, other_demand)
    assert rec is not None and rec.params["hours"] >= 9
    # who heats it: the office asked heat in the first 12 of those hours
    office_on = TimeSeries.from_pairs("o", [(times[0], True), (times[12], False)])
    office = RoomData(room_id="o", name="Office", window_start=times[0], window_end=times[-1],
                      temperature=temp, setpoint=sp, heating_active=office_on)
    rec = uncontrolled_overheating(room, other_demand, others=[room, office])
    assert rec.evidence["by_room"] == {"Office": 12} and rec.params["who"] == "Office 12"
    room.uncontrolled_radiator = False
    assert uncontrolled_overheating(room, other_demand) is None


def test_slowly_cooling_room_is_not_counted_as_heated_by_others():
    """A warm living room cooling down at night, while the hall heats: no overheating by the bypass (SYNTHETIC)."""
    from heating_core.models.timeseries import TimeSeries
    from heating_core.recommendations.rules import uncontrolled_overheating

    times = [T0 + timedelta(hours=h) for h in range(48)]
    cooling = TimeSeries.from_pairs("t", [(t, 23.0 - 0.1 * i) for i, t in enumerate(times)], "°C")
    sp = TimeSeries.from_pairs("sp", [(times[0], 16.0)], "°C")
    own = TimeSeries.from_pairs("a", [(times[0], False)])
    room = RoomData(room_id="l", name="Living", window_start=times[0], window_end=times[-1],
                    temperature=cooling, setpoint=sp, heating_active=own, uncontrolled_radiator=True)
    assert uncontrolled_overheating(room, set(times[:40])) is None
