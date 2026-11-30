"""Independent reference tests (audit phase B, docs/MODEL_VALIDATION.md).

The expected values here are NOT taken from the implementation. They come
from hand calculations written out in the docstrings, from published
physical constants, or from synthetic data whose true parameters are known.
A test that fails here means the implementation and the independent
calculation disagree; do not change the expected value to make it pass
without writing down why the reference calculation was wrong.
"""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pytest

from heating_core.analytics.heating_limit import learn_heating_limit
from heating_core.analytics.savings import degree_days
from heating_core.analytics.score import GAS_KWH_PER_M3, heating_per_degree_day, use_comparison
from heating_core.models.config import HomeConfig
from heating_core.models.status import ModelStatus

# ------------------------------------------------------------ units, by hand


def test_gas_energy_content_is_the_upper_heating_value_of_groningen_gas():
    """35.17 MJ/m³ (upper heating value, Groningen quality) / 3.6 MJ/kWh = 9.769 kWh/m³.

    The default boiler efficiency (0.90) is stated on the same upper heating
    value basis (models/config.py). Mixing a lower-heating-value efficiency
    (e.g. "107 %") with this energy content would overstate the heat by
    about 11 % (35.17 / 31.65).
    """
    assert GAS_KWH_PER_M3 == pytest.approx(35.17 / 3.6, abs=0.001)
    assert HomeConfig().gas_kwh_per_m3 == pytest.approx(GAS_KWH_PER_M3, abs=1e-9)


def test_heat_loss_to_gas_per_degree_day_by_hand():
    """85 W/K for one K·day: 85 W × 24 h = 2040 Wh = 2.040 kWh of heat.

    Gas: 2.040 kWh / (9.769 kWh/m³ × 0.90) = 2.040 / 8.7921 = 0.23203 m³.
    This is the "0.23 m³ per degree day" of the owner's dashboard.
    """
    rows = [(date(2026, 11, d), 0.2 + 0.23203 * 10.0, 10.0) for d in range(20, 30)]
    c = use_comparison(rows, date(2026, 11, 30), ua=85.0, efficiency=0.90, base_load=0.2)
    assert c.expected == pytest.approx(0.232, abs=0.0005)
    assert c.ratio == pytest.approx(1.0, abs=0.002)


def test_degree_days_by_hand():
    """Base 18 °C, hourly means: 12 h at 8 °C and 12 h at 20 °C.

    (12 × 10 K + 12 × 0 K) / 24 = 5.0 K·day. The daily mean (14 °C) would
    give 4.0 K·day: hourly degree days are never below daily-mean ones
    (max is convex), which is why both sides of a comparison must use the
    same definition (audit HO-A-003).
    """
    hours = [8.0] * 12 + [20.0] * 12
    assert degree_days(hours, 18.0) == pytest.approx(5.0)
    assert max(0.0, 18.0 - sum(hours) / 24) == pytest.approx(4.0)
    assert degree_days([], 18.0) == 0.0
    assert degree_days([25.0] * 24, 18.0) == 0.0


def test_no_division_by_tiny_degree_days():
    """Days below 1 K·day are left out: hot water would dominate the ratio.

    A week of 0.5 K·day days with 0.3 m³ each would otherwise read as
    (0.3 − 0.2) / 0.5 = 0.2 m³/K·day from hot-water noise alone.
    """
    rows = [(date(2026, 10, d), 0.3, 0.5) for d in range(1, 8)]
    assert heating_per_degree_day(rows, 0.2) is None
    assert heating_per_degree_day([], 0.2) is None


# ---------------------------------------------- synthetic, known truth


TRUE_LIMIT, TRUE_BASE, TRUE_SLOPE = 15.5, 0.2, 0.232


def _season(seed: int, *, ar: float = 0.0, sd: float = 0.15, late_start: bool = False) -> list:
    """110 days from mid August to the end of November, known change point.

    gas = 0.2 + 0.232·max(0, 15.5 − T) + noise, noise AR(1) with coefficient
    ``ar``. ``late_start``: 18 days in October with the heating still off.
    """
    r = random.Random(seed)
    rows, e = [], 0.0
    for i in range(110):
        t = 22 - 21 * i / 109 + r.gauss(0, 2)
        e = ar * e + r.gauss(0, sd)
        g = TRUE_BASE + TRUE_SLOPE * max(0.0, TRUE_LIMIT - t) + e
        if late_start and 60 <= i < 78:
            g = TRUE_BASE + r.gauss(0, 0.05)
        rows.append((date(2026, 8, 12) + timedelta(days=i), max(0.0, g), t))
    return rows[-90:]


def test_change_point_is_recovered_and_its_band_covers_the_truth():
    """With independent noise the ~95 % band should hold the true limit in most seasons.

    Measured at the time of the audit: 95 % coverage over 200 seasons. The
    test asks for 85 % over 100, so it is not flaky.
    """
    fits = [learn_heating_limit(_season(s)) for s in range(100)]
    known = [f for f in fits if f.limit.is_known]
    assert len(known) >= 95
    covered = sum(1 for f in known if f.limit.low <= TRUE_LIMIT <= f.limit.high)
    assert covered / len(known) >= 0.85
    mean_slope = sum(f.m3_per_degree_day for f in known) / len(known)
    assert mean_slope == pytest.approx(TRUE_SLOPE, rel=0.05)


def test_band_is_too_narrow_with_correlated_errors_known_limitation():
    """Known limitation HO-A-005: the band assumes independent daily errors.

    With AR(1) errors (ρ = 0.7, as weather and habits make neighbouring days
    alike) the nominal 95 % band covered the true limit in about 66-80 % of
    seasons at the time of the audit. This test pins that the gap exists, so
    a fix (e.g. a block bootstrap) shows up as a deliberate change.
    """
    fits = [learn_heating_limit(_season(s, ar=0.7)) for s in range(100)]
    known = [f for f in fits if f.limit.is_known]
    covered = sum(1 for f in known if f.limit.low <= TRUE_LIMIT <= f.limit.high) / len(known)
    assert covered < 0.93


def test_a_correct_house_is_rarely_penalised():
    """Property: a house that uses exactly what its true heat loss needs.

    The physics reference (UA from the true slope) is then right by
    construction. A scored excess (validated comparison whose lower band end
    lies above 1 + tolerance) is a false accusation. Allowed: at most 3 % of
    seasons, also with correlated errors and a late start of the heating.
    """
    ua = TRUE_SLOPE * GAS_KWH_PER_M3 * 0.9 / 0.024
    false = n = 0
    for s in range(100):
        rows = _season(s, ar=0.7, late_start=True)
        f = learn_heating_limit(rows)
        if not f.limit.is_known:
            continue
        n += 1
        today = rows[-1][0] + timedelta(days=1)
        dd = [(d, g, max(0.0, f.limit.value - t)) for d, g, t in rows]
        c = use_comparison(
            dd, today, ua=ua, efficiency=0.9, base_load=f.base_m3_per_day, raw_days=rows,
            limit=(f.limit.low, f.limit.value, f.limit.high), limit_status=f.status,
        )
        if c.ratio is not None and c.status == ModelStatus.VALIDATED and c.low > 1 + c.tolerance:
            false += 1
    assert n >= 80 and false / n <= 0.03


def test_extrapolation_to_colder_weather_is_flagged_and_not_validated():
    """Scenario of the owner's house (docs/MODEL_VALIDATION.md §4), synthetic.

    Training days are summer and early autumn with hardly any heating; the
    unseen days are a cold late November in which use per degree day is
    higher than the summer-heavy fit expects. The check must report the
    extrapolation, and the model must not become 'validated'.
    """
    r = random.Random(7)
    rows = []
    for i in range(104):
        t = 22 - 22 * i / 103 + r.gauss(0, 1.5)
        slope = 0.25 if i < 85 else 0.42  # colder weeks: longer comfort periods, more rooms in use
        rows.append((date(2026, 8, 12) + timedelta(days=i), max(0.0, 0.2 + slope * max(0.0, 13.5 - t) + r.gauss(0, 0.05)), t))
    f = learn_heating_limit(rows[-90:])
    assert f.limit.is_known
    assert f.validation_extrapolates is True
    assert f.validation_error_pct is not None and f.validation_error_pct > 25
    assert f.validation_nmbe_pct is not None and f.validation_nmbe_pct > 0  # unseen days use more: bias, not noise
    assert f.status == ModelStatus.PROVISIONAL
    # and the steeper cold weeks pull the knee down (true change point 13.5 °C):
    # fewer degree days, so more gas per degree day against a physics reference
    assert f.limit.value < 13.5


def test_physics_band_follows_the_heating_limit_band():
    """Hand check of the band: one week at 3 °C, limit 13.5 (12.5-15.0), base 0.2.

    Heating gas 0.33 m³/K·day at 13.5 means 0.33 × 10.5 = 3.465 m³/day.
    At 12.5: 3.465 / 9.5 = 0.3647; at 15.0: 3.465 / 12 = 0.2888 m³/K·day.
    Against 0.23203 (85 W/K, η 0.90): ratio 1.244 (at 15.0) to 1.572 (at 12.5).
    """
    days = [(date(2026, 11, 22) + timedelta(days=i), 0.2 + 3.465, 3.0) for i in range(8)]
    dd = [(d, g, 13.5 - t) for d, g, t in days]
    c = use_comparison(
        dd, date(2026, 11, 30), ua=85.0, efficiency=0.9, base_load=0.2, raw_days=days,
        limit=(12.5, 13.5, 15.0), limit_status="provisional",
    )
    assert c.ratio == pytest.approx(0.33 / 0.23203, rel=0.002)
    assert c.low == pytest.approx(0.2888 / 0.23203, rel=0.002)
    assert c.high == pytest.approx(0.3647 / 0.23203, rel=0.002)
    assert c.status == ModelStatus.PROVISIONAL
    assert math.isclose(c.tolerance, 0.15, abs_tol=1e-9)  # efficiency entered: only the UA assumption
