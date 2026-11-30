"""Boiler runs from a smart-plug power series. All data SYNTHETIC."""

from datetime import UTC, datetime, timedelta

from heating_core.analytics.boiler import analyze_boiler, condensing, running_periods

T0 = datetime(2026, 11, 29, 0, 0, tzinfo=UTC)


def series(pattern):
    """pattern: list of (minutes, watts)."""
    out, t = [], T0
    for minutes, watts in pattern:
        out.append((t, watts))
        t += timedelta(minutes=minutes)
    return out, t


def test_runs_hours_and_short_cycling():
    # 8 short runs of 5 min with 5 min pauses (pump/burner at 80 W, standby 2 W)
    data, end = series([(5, 80), (5, 2)] * 8)
    runs = running_periods(data, 20, end)
    r = analyze_boiler(runs)
    assert r.starts == 8 and r.short_runs == 8 and r.hours == 0.7
    assert r.median_run_minutes == 5.0 and r.short_cycling and "short_cycling" in r.findings


def test_long_runs_are_fine_and_demand_overlap():
    data, end = series([(60, 2), (120, 75), (60, 2), (90, 75), (30, 2)])
    runs = running_periods(data, 20, end)
    assert len(runs) == 2
    # rooms asked heat only during the first run
    demand = [(T0 + timedelta(minutes=60), T0 + timedelta(minutes=180))]
    r = analyze_boiler(runs, demand)
    assert not r.short_cycling and r.hours == 3.5
    assert r.no_demand_minutes == 90 and "runs_without_demand" in r.findings


def test_ongoing_run_and_condensing():
    data, end = series([(10, 2), (30, 70)])
    runs = running_periods(data, 20, end)
    assert runs[-1][1] == end
    assert condensing(48.0) is True and condensing(60.0) is False and condensing(None) is None


def test_hot_water_from_water_meter_and_settings_comparison():
    from datetime import date

    from heating_core.analytics.boiler import compare_settings

    data, end = series([(30, 2), (60, 75), (30, 2), (10, 75), (10, 2)])
    runs = running_periods(data, 20, end)
    demand = [(T0 + timedelta(minutes=30), T0 + timedelta(minutes=90))]  # first run: heating
    water = [(T0 + timedelta(minutes=118), T0 + timedelta(minutes=132))]  # shower during 2nd run
    r = analyze_boiler(runs, demand, water)
    assert r.hot_water_minutes == 10

    rows = [(date(2026, 11, d), 2.0 if d < 10 else 1.6, 10.0) for d in range(1, 20)]
    res = compare_settings(rows, [(date(2026, 11, 10), 60.0), (date(2026, 11, 1), 70.0)])
    assert [x["value"] for x in res] == [70.0, 60.0]
    assert res[0]["gas_per_dd"] == 0.2 and res[1]["gas_per_dd"] == 0.16 and res[1]["until"] is None


def test_meter_readings_become_short_flow_periods():
    """+20 L reported hours after the last reading: about 3 minutes of flow, not hours (SYNTHETIC)."""
    from heating_core.analytics.boiler import water_periods_from_meter

    readings = [(T0, 74.257), (T0 + timedelta(hours=4, minutes=35), 74.277), (T0 + timedelta(hours=5), 74.277)]
    periods = water_periods_from_meter(readings)
    assert len(periods) == 1
    start, end = periods[0]
    assert end == T0 + timedelta(hours=4, minutes=35)
    assert timedelta(minutes=3) <= end - start <= timedelta(minutes=4)
    # boiler ran 4 hours around it with no room demand: only the overlap counts as hot water
    runs = [(T0 + timedelta(hours=1), T0 + timedelta(hours=5))]
    assert analyze_boiler(runs, [], periods).hot_water_minutes in (3, 4)


def test_energy_from_power_series():
    from heating_core.analytics.boiler import energy_kwh

    # 1 h at 2 W, 1 h at 60 W -> 0.062 kWh
    data, end = series([(60, 2), (60, 60)])
    assert energy_kwh(data, end) == 0.062
    assert energy_kwh([], end) is None


def test_hot_water_profile_learns_weekday_hours():
    """SYNTHETIC: shower on weekdays at 7, never in the weekend; toilet use ignored."""
    from heating_core.analytics.boiler import hot_water_profile

    start = datetime(2026, 1, 5)  # a Monday
    rows = []
    for day in range(14):
        for hour in range(24):
            t = start + timedelta(days=day, hours=hour)
            liters, power = 0.0, 2.0
            if hour == 7 and t.weekday() < 5:
                liters, power = 40.0, 60.0  # shower
            if hour == 12:
                liters, power = 6.0, 2.0  # toilet: cold water, boiler idle
            rows.append((t, liters, power))
    p = hot_water_profile(rows)
    assert p.days == 14
    assert p.share[(0, 7)] == 1.0 and (5, 7) not in p.share and (0, 12) not in p.share
    assert p.needed(datetime(2026, 1, 19, 6, 10)) is True  # Monday, the hour before
    assert p.needed(datetime(2026, 1, 19, 14, 0)) is False
    assert p.needed(datetime(2026, 1, 24, 7, 0)) is False  # Saturday
    assert p.hours()[0] == [7]
    # too little data: unknown
    assert hot_water_profile(rows[:24 * 3]).needed(datetime(2026, 1, 19, 7)) is None


def test_no_pattern_means_keep_hot_water_on():
    """29 days of irregular, small use: no hour stands out, so never 'not needed' (SYNTHETIC)."""
    from heating_core.analytics.boiler import HotWaterProfile

    irregular = HotWaterProfile(days=29, share={(0, 7): 0.25, (3, 21): 0.2})
    assert irregular.needed(datetime(2026, 11, 30, 14)) is None
    regular = HotWaterProfile(days=29, share={(0, 7): 0.75})
    assert regular.needed(datetime(2026, 11, 30, 14)) is False  # a Monday afternoon


# ------------------------------------------------------------------ cycling in context (SYNTHETIC)

C0 = datetime(2026, 11, 30, tzinfo=UTC)


def _runs(starts_min, length_min):
    return [(C0 + timedelta(minutes=m), C0 + timedelta(minutes=m + length_min)) for m in starts_min]


def test_normal_short_cycles_are_not_short_cycling():
    from heating_core.analytics.boiler import assess_cycling

    # one short run at the end of each heat request, a few hours apart
    burner = _runs([0, 180, 360, 540], 6)
    demand = _runs([0, 180, 360, 540], 7)
    r = assess_cycling(burner, start=C0, end=C0 + timedelta(hours=24), method="indirect", demand=demand)
    assert r.status == "ok" and r.cycling_hours == 0 and r.counts["short_normal"] == 4 and r.share == 0.0


def test_suspected_and_repeated_short_cycling():
    from heating_core.analytics.boiler import assess_cycling

    # 1.5 minute runs every 6 minutes for 2 hours, during heat demand
    burner = _runs(range(0, 120, 6), 1.5)
    demand = [(C0, C0 + timedelta(hours=3))]
    r = assess_cycling(burner, start=C0, end=C0 + timedelta(hours=24), method="indirect", demand=demand)
    assert r.status == "suspected" and r.cycling_hours == 2 and r.demand_hours == 3
    assert abs(r.share - 2 / 3) < 0.01 and r.median_rest_minutes == 4.5
    burner = _runs(range(0, 300, 6), 1.5)  # 5 hours
    r = assess_cycling(burner, start=C0, end=C0 + timedelta(hours=24), method="direct",
                       demand=[(C0, C0 + timedelta(hours=6))])
    assert r.status == "repeated" and r.cycling_hours == 5 and r.method == "direct"


def test_hot_water_runs_and_pump_time_are_kept_apart():
    from heating_core.analytics.boiler import assess_cycling

    burner = _runs([60, 70, 80], 3)  # three short runs in one hour, but: a shower, no heat demand
    water = [(C0 + timedelta(minutes=58), C0 + timedelta(minutes=86))]
    pump = [(C0 + timedelta(minutes=55), C0 + timedelta(minutes=95))]
    r = assess_cycling(burner, start=C0, end=C0 + timedelta(hours=24), method="indirect", demand=[],
                       water=water, pump=pump)
    assert r.counts["hot_water"] == 3 and r.cycling_hours == 0
    assert r.pump_only_minutes == 31  # 40 min of pump, 9 of it with the burner


def test_not_enough_data_or_not_a_boiler():
    from heating_core.analytics.boiler import assess_cycling

    r = assess_cycling(_runs([0], 2), start=C0, end=C0 + timedelta(hours=6), method="indirect")
    assert r.status == "insufficient" and r.share is None
    hp = assess_cycling(_runs(range(0, 120, 6), 1.5), start=C0, end=C0 + timedelta(hours=24), method="indirect",
                        applicable=False)
    assert hp.status == "not_applicable" and hp.share is None
    # without heat-demand data every hour with burner activity counts as a demand hour
    r = assess_cycling(_runs(range(0, 60, 6), 1.5), start=C0, end=C0 + timedelta(hours=24), method="indirect")
    assert r.demand_hours == 1 and r.status == "suspected"
