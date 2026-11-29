"""Learning the heating limit from gas use against outdoor temperature (SYNTHETIC)."""

import random
from datetime import date, timedelta

from heating_core.analytics.assessment import season_from_outdoor
from heating_core.analytics.heating_limit import learn_heating_limit


def _days(limit: float, temps: list[float], base=0.8, slope=0.6, noise=0.15, seed=1):
    rnd = random.Random(seed)
    start = date(2026, 9, 1)
    return [
        (start + timedelta(days=i), max(0.0, base + slope * max(0.0, limit - t) + rnd.uniform(-noise, noise)), t)
        for i, t in enumerate(temps)
    ]


def test_learns_a_low_limit_for_a_well_insulated_house():
    temps = [20 - 0.25 * i for i in range(60)]  # September 20 °C down to 5 °C
    fit = learn_heating_limit(_days(13.5, temps))
    assert fit.limit.is_known and abs(fit.limit.value - 13.5) <= 0.5
    assert fit.limit.confidence.value == "medium"
    assert abs(fit.m3_per_degree_day - 0.6) < 0.1 and abs(fit.base_m3_per_day - 0.8) < 0.2


def test_learns_a_high_limit_for_a_draughty_house():
    temps = [22 - 0.3 * i for i in range(50)]
    fit = learn_heating_limit(_days(17.0, temps))
    assert abs(fit.limit.value - 17.0) <= 0.5


def test_unknown_without_warm_days_or_enough_data():
    # only winter days: the flat part is never seen
    winter = learn_heating_limit(_days(14.0, [8 - 0.1 * i for i in range(40)]))
    assert not winter.limit.is_known and "warm days" in winter.limit.note
    assert not learn_heating_limit(_days(14.0, [10.0] * 5)).limit.is_known
    assert not learn_heating_limit(_days(14.0, [10.0] * 20)).limit.is_known  # no spread
    # gas that does not follow the weather at all
    rnd = random.Random(3)
    chaos = [(date(2026, 9, 1) + timedelta(days=i), rnd.uniform(0, 6), 20 - 0.3 * i) for i in range(40)]
    assert not learn_heating_limit(chaos).limit.is_known
    # gas that falls when it gets colder (e.g. away all winter)
    upside = [(d, 5 - g, t) for d, g, t in _days(14.0, [20 - 0.3 * i for i in range(40)], noise=0)]
    assert not learn_heating_limit(upside).limit.is_known


def test_season_band_follows_the_learned_limit():
    assert season_from_outdoor(15.2, None, limit=13.5) == "summer"  # above 14.5
    assert season_from_outdoor(15.2, None) == "heating"  # default band 14.5-16.5: middle, below 15.5
    assert season_from_outdoor(12.4, "summer", limit=13.5) == "heating"
    assert season_from_outdoor(13.6, "summer", limit=13.5) == "summer"  # inside the band: keep


def test_band_behaviour_and_validation():
    temps = [20 - 0.25 * i for i in range(60)]
    days = _days(13.5, temps)
    fit = learn_heating_limit(days)
    assert fit.limit.low <= fit.limit.value <= fit.limit.high and fit.limit.high - fit.limit.low <= 2
    assert fit.validation_error_pct is not None and fit.validation_error_pct < 25
    # heating switched on late: cold days at hot-water level are left out
    late = [(d, (0.8 if t < 11 and i < 45 else g), t) for i, (d, g, t) in enumerate(days)]
    fit_late = learn_heating_limit(late)
    assert fit_late.excluded_days > 0 and abs(fit_late.limit.value - 13.5) <= 1.0
    # use doubles in the last weeks: validation shows the model no longer predicts well
    changed = [(d, g * (2 if i >= 45 else 1), t) for i, (d, g, t) in enumerate(days)]
    fit_changed = learn_heating_limit(changed)
    assert fit_changed.validation_error_pct is None or fit_changed.validation_error_pct > 25
