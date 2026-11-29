"""Score inputs: gas use against physics or the house's own history (SYNTHETIC)."""

from datetime import date, timedelta

from heating_core.analytics.score import ScoreInputs, combine, heating_per_degree_day, part_scores, use_ratio


def _rows(n, gas_per_dd, base=0.2, dd=10.0, start=date(2026, 10, 1)):
    return [(start + timedelta(days=i), base + gas_per_dd * dd, dd) for i in range(n)]


def test_heating_per_degree_day_removes_hot_water():
    rows = _rows(7, 0.3)
    assert abs(heating_per_degree_day(rows, 0.2) - 0.3) < 1e-9
    assert heating_per_degree_day(rows[:3], 0.2) is None  # too few days
    assert heating_per_degree_day([(date(2026, 10, 1), 1.0, 0.5)] * 5, 0.2) is None  # no heating weather


def test_use_against_physics():
    today = date(2026, 10, 30)
    rows = _rows(30, 0.33)
    # UA 100 W/K, efficiency 0.9: 100·24/1000/(9.769·0.9) = 0.273 m³ per degree day
    ratio, ref, week, expected = use_ratio(rows, today, ua=100.0, efficiency=0.9, base_load=0.2)
    assert ref == "physics" and abs(expected - 0.273) < 0.001 and abs(ratio - 0.33 / 0.273) < 0.01


def test_use_against_own_history_and_unknown():
    today = date(2026, 11, 30)
    start = today - timedelta(days=60)
    raw = []
    rows = []
    for i in range(60):
        t = 20 - 15 * i / 60
        dd = max(0.0, 14 - t)
        per_dd = 0.3 if i < 53 else 0.4  # last week worse
        g = 0.2 + per_dd * dd
        raw.append((start + timedelta(days=i), g, t))
        rows.append((start + timedelta(days=i), g, dd))
    ratio, ref, week, expected = use_ratio(rows, today, ua=None, efficiency=0.9, base_load=0.2, raw_days=raw)
    assert ref == "own_history" and abs(expected - 0.3) < 0.02 and ratio > 1.25
    # without history and without heat loss: no reference
    assert use_ratio(rows[-7:], today, ua=None, efficiency=0.9, base_load=0.2)[0] is None
    assert use_ratio([], today, ua=100, efficiency=0.9, base_load=0.2)[0] is None


def test_parts_and_combination():
    parts = part_scores(ScoreInputs(use_ratio=1.1, waste_share=0.05, comfort_deviation=0.2))
    assert parts == {"use": 85, "waste": 85, "comfort": 100}
    score, lost = combine(parts)
    assert score == 100 - sum(lost.values()) and lost == {"use": 8, "waste": 4, "comfort": 0}
    assert combine({}) == (None, {})
