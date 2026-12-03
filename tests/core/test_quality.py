from datetime import UTC, datetime, timedelta

import pytest
from heating_core.models.timeseries import Sample, TimeSeries
from heating_core.validation.quality import (
    clean_temperature_series,
    counter_deltas,
    detect_flatline,
    detect_gaps,
    detect_steps,
    expected_rh_after_warming,
    normalize_unit,
    quality_score,
)

T = datetime(2026, 1, 1, tzinfo=UTC)


def ts(values, minutes=5, name="sensor.x"):
    return TimeSeries.from_pairs(name, [(T + timedelta(minutes=i * minutes), v) for i, v in enumerate(values)])


def test_sample_requires_timezone():
    with pytest.raises(ValueError):
        Sample(datetime(2026, 1, 1), 1.0)


@pytest.mark.parametrize(
    ("value", "unit", "expected", "canon"),
    [
        (68.0, "°F", 20.0, "°C"),
        (1500.0, "Wh", 1.5, "kWh"),
        (2.0, "MWh", 2000.0, "kWh"),
        (100.0, "ft³", 2.83168, "m³"),
        (1.2, "kW", 1200.0, "W"),
        (5.0, "weird", 5.0, "weird"),
    ],
)
def test_normalize_unit(value, unit, expected, canon):
    v, u = normalize_unit(value, unit)
    assert v == pytest.approx(expected)
    assert u == canon


def test_flatline_detected():
    series = ts([23.0] * 200, minutes=60)  # 200 hours constant
    runs = detect_flatline(series, timedelta(hours=12), min_samples=3)
    assert len(runs) == 1
    assert runs[0][2] == 23.0


def test_normal_variation_is_not_flatline():
    series = ts([20 + (i % 3) * 0.1 for i in range(100)], minutes=60)
    assert detect_flatline(series, timedelta(hours=12)) == []


def test_step_detected():
    series = ts([14.6, 14.6, 18.0, 18.2])  # +3.4 °C in 5 minutes, then +0.2
    steps = detect_steps(series, max_rate_per_hour=4.0)
    assert len(steps) == 1
    assert steps[0].before == pytest.approx(14.6)
    assert steps[0].after in (pytest.approx(18.0), pytest.approx(18.2))


def test_jump_in_small_updates_is_detected():
    # +3.6 °C in four 5-minute updates of 0.9 °C: no single update is >= 1 °C
    series = ts([14.7, 14.7, 15.6, 16.5, 17.4, 18.3, 18.3])
    steps = detect_steps(series, max_rate_per_hour=4.0)
    assert len(steps) == 1
    assert steps[0].before == pytest.approx(14.7)
    assert steps[0].after == pytest.approx(18.3)


def test_normal_heating_curve_is_not_a_step():
    # 1.5 °C per hour in 5-minute updates: plausible radiator heating
    series = ts([16.0 + 0.125 * i for i in range(24)])
    assert detect_steps(series, max_rate_per_hour=4.0) == []


def test_slow_large_change_after_silence_is_not_a_step():
    series = TimeSeries.from_pairs("x", [(T, 15.0), (T + timedelta(hours=3), 18.0)])
    assert detect_steps(series, max_rate_per_hour=4.0) == []


def test_gaps():
    series = ts([20.0, None, None, 20.5])
    gaps = detect_gaps(series, timedelta(hours=6), T, T + timedelta(minutes=15))
    assert gaps == [(T + timedelta(minutes=5), T + timedelta(minutes=15))]


def test_out_of_range_values_become_unavailable_and_are_not_invented():
    series = ts([20.0, 85.0, 20.1])
    clean, report = clean_temperature_series(series, window_start=T, window_end=T + timedelta(minutes=15))
    assert [s.value for s in clean] == [20.0, None, 20.1]
    assert any(i.code == "out_of_range" for i in report.issues)
    assert report.valid_samples == 2


def test_rh_physics():
    # Warming air at constant absolute humidity lowers RH.
    rh = expected_rh_after_warming(37.3, 14.6, 18.0)
    assert 28 < rh < 31


def test_step_with_inconsistent_humidity_is_flagged():
    temp = ts([14.6, 18.0])
    hum = ts([37.3, 35.0], name="sensor.h")
    _, report = clean_temperature_series(temp, window_start=T, window_end=T + timedelta(minutes=10), humidity=hum)
    step = next(i for i in report.issues if i.code == "implausible_step")
    assert step.details["humidity_inconsistent"] is True


def test_counter_reset_and_decrease():
    series = ts([100.0, 100.5, 101.0, 100.9, 101.2, 0.3, 0.8])
    deltas, issues = counter_deltas(series)
    total = sum(d[2] for d in deltas)
    # 0.5 + 0.5 + (glitch 100.9 ignored) 0.2 + reset 0.3 + 0.5
    assert total == pytest.approx(2.0)
    codes = [i.code for i in issues]
    assert "counter_reset" in codes and "counter_decrease" in codes


def test_unavailable_meter_readings_do_not_create_consumption():
    series = ts([10.0, None, "unavailable", 10.4])
    deltas, _ = counter_deltas(series)
    assert sum(d[2] for d in deltas) == pytest.approx(0.4)


def test_quality_score_bounds():
    series = ts([20.0] * 10)
    _, report = clean_temperature_series(series, window_start=T, window_end=T + timedelta(minutes=50))
    assert 0 <= quality_score(report) <= 100


def test_repeated_problem_of_one_kind_counts_once_in_the_score():
    """Nine jumps of a thermostat measuring its radiator are one problem, not 0 %."""
    from heating_core.models.results import DataIssue, IssueSeverity
    from heating_core.validation.quality import QualityReport

    def issue(code, sev=IssueSeverity.WARNING):
        return DataIssue(code, "climate.x", sev, "test")

    report = QualityReport("climate.x", total_samples=500, valid_samples=500, coverage=0.95)
    report.issues = [issue("implausible_step") for _ in range(9)] + [issue("implausible_heating_rate")] * 2
    assert quality_score(report) == pytest.approx(95 - 10 - 10)
    report.issues.append(issue("gap", IssueSeverity.INFO))
    assert quality_score(report) == pytest.approx(75)  # info costs nothing
