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
