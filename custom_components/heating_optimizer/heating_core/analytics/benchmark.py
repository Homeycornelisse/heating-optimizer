"""Comparison with similar households (CBS) in a normal year.

The question this answers is different from the weather-corrected tile
("do I heat smarter than before?"): "does my home, with my household, use
a lot or little gas compared with similar homes?". That depends mostly on
the building (insulation, size, age), so it is shown as context on the
details page, never as a score.

Both sides are total gas (heating, hot water and cooking):

* **Similar households**: CBS, "De energierekening" (januari 2026), average
  natural gas use per household profile, m³ per year. The profile is chosen
  by the user; there is no guess from other settings, because CBS does not
  publish the boundaries of "klein/middelgroot/groot" and "oud/nieuw" in
  the table itself.
* **This home in a normal year**: the gas model learned from the home's own
  days, ``base m³/day × 365 + m³ per degree day × normal-year degree days``,
  with degree days counted from the home's own heating limit. Normal-year
  degree days come from KNMI De Bilt 1991-2020 monthly normals with a normal
  day-to-day spread, scaled so that the 18 °C total equals the configured
  ``season_degree_days`` (default 2900, the usual Dutch figure). Elsewhere
  the user sets that one number. See docs/CALCULATIONS.md, section 20.
"""

from __future__ import annotations

import math
from typing import Any

#: CBS, De energierekening januari 2026, table "Gemiddeld aardgasverbruik
#: per profielgroep" (m³ per year; 2024 provisional). Homes mainly heated
#: with natural gas. Values as published; they are actual use in that year.
CBS_SOURCE = "CBS, De energierekening januari 2026 (aardgasverbruik per profielgroep)"
CBS_GAS_M3: dict[str, dict[int, int]] = {
    "single_new_small_apartment": {2019: 650, 2020: 650, 2021: 650, 2022: 580, 2023: 530, 2024: 550},
    "single_old_small_apartment": {2019: 860, 2020: 850, 2021: 850, 2022: 750, 2023: 670, 2024: 690},
    "multi_old_small_apartment": {2019: 1060, 2020: 1060, 2021: 1060, 2022: 940, 2023: 840, 2024: 860},
    "single_old_small_terraced": {2019: 1120, 2020: 1100, 2021: 1110, 2022: 940, 2023: 830, 2024: 850},
    "single_old_medium_terraced": {2019: 1330, 2020: 1300, 2021: 1320, 2022: 1120, 2023: 980, 2024: 1010},
    "multi_old_small_terraced": {2019: 1300, 2020: 1270, 2021: 1280, 2022: 1080, 2023: 960, 2024: 1000},
    "multi_new_medium_terraced": {2019: 1140, 2020: 1130, 2021: 1130, 2022: 970, 2023: 870, 2024: 900},
    "multi_old_medium_terraced": {2019: 1460, 2020: 1440, 2021: 1450, 2022: 1220, 2023: 1070, 2024: 1110},
    "multi_old_large_terraced": {2019: 2070, 2020: 2020, 2021: 2050, 2022: 1720, 2023: 1470, 2024: 1520},
    "multi_old_large_detached": {2019: 2600, 2020: 2540, 2021: 2540, 2022: 2130, 2023: 1780, 2024: 1850},
}
CBS_PROVISIONAL_YEARS = {2024}
COMPARISON_PROFILES: tuple[str, ...] = tuple(CBS_GAS_M3)

#: KNMI De Bilt 1991-2020: monthly mean temperature (°C), and the usual
#: spread of daily means around it (°C), used to count degree days at any base.
_MONTH_MEAN = (3.6, 3.9, 6.5, 9.6, 13.1, 15.9, 18.0, 17.6, 14.6, 10.8, 6.7, 4.0)
_MONTH_SPREAD = (3.8, 3.8, 3.3, 3.0, 2.9, 2.8, 2.7, 2.6, 2.6, 2.9, 3.2, 3.6)
_MONTH_DAYS = (31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _climate_degree_days(base: float) -> float:
    """Σ over a normal year of max(0, base − daily mean), daily means normal around the monthly mean."""
    total = 0.0
    for mean, sd, n in zip(_MONTH_MEAN, _MONTH_SPREAD, _MONTH_DAYS, strict=True):
        z = (base - mean) / sd
        pdf = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
        cdf = 0.5 * (1 + math.erf(z / math.sqrt(2)))
        total += n * (sd * pdf + (base - mean) * cdf)
    return total


def normal_year_degree_days(base: float, season_degree_days_18: float = 2900.0) -> float:
    """Degree days of a normal year counted from ``base``, scaled to the configured 18 °C total."""
    return _climate_degree_days(base) * season_degree_days_18 / _climate_degree_days(18.0)


def normal_year_gas(base_m3_per_day: float, m3_per_degree_day: float, limit: float,
                    season_degree_days_18: float = 2900.0) -> float:
    """Total gas of a normal year from a gas model (fixed use + use per degree day)."""
    return base_m3_per_day * 365.0 + m3_per_degree_day * normal_year_degree_days(limit, season_degree_days_18)


def compare_with_households(
    profile: str | None,
    *,
    now_model: dict[str, float] | None,
    before_model: dict[str, float] | None = None,
    season_degree_days_18: float = 2900.0,
    confidence: str | None = None,
) -> dict[str, Any]:
    """This home in a normal year next to the CBS average of its profile.

    ``now_model`` / ``before_model``: {"base", "slope", "limit"} of the gas
    model learned from recent days, and the frozen one from before automatic
    control (if any). Returns a dict for the panel; ``status`` tells what
    is missing ("no_profile", "no_model") or "ok".
    """
    out: dict[str, Any] = {"profile": profile, "source": CBS_SOURCE, "status": "ok"}
    if not profile or profile not in CBS_GAS_M3:
        out["status"] = "no_profile"
        return out
    series = CBS_GAS_M3[profile]
    year = max(series)
    out.update(cbs_year=year, cbs_m3=series[year], cbs_provisional=year in CBS_PROVISIONAL_YEARS,
               cbs_previous_year=year - 1, cbs_previous_m3=series.get(year - 1))

    def home(model: dict[str, float] | None) -> float | None:
        if not model or any(model.get(k) is None for k in ("base", "slope", "limit")):
            return None
        return round(normal_year_gas(model["base"], model["slope"], model["limit"], season_degree_days_18))

    now, before = home(now_model), home(before_model)
    if now is None and before is None:
        out["status"] = "no_model"
        return out
    out["home_now_m3"] = now
    out["home_before_m3"] = before
    out["confidence"] = confidence
    if now is not None:
        out["difference_pct"] = round(100.0 * (now / series[year] - 1.0))
    if before is not None:
        out["difference_before_pct"] = round(100.0 * (before / series[year] - 1.0))
    if now_model:
        out["normal_degree_days"] = round(normal_year_degree_days(now_model["limit"], season_degree_days_18))
    return out
