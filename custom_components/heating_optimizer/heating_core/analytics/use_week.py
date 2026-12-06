"""This week's gas against what this home would have used at this weather.

Replaces "gas per degree day this week / earlier average" as the overview
tile. That ratio divided the fixed daily use (hot water, cooking) by the
degree days too, so a mild week looked bad and a cold one good, and its
baseline mixed every earlier day, including days with automatic control.

Here a gas model ``gas per day = fixed + per degree day × degree days`` is
used, with degree days counted from the model's own heating limit:

1. the frozen reference from before automatic control (``"reference"``),
   when it exists (it is only frozen when it predicts unseen days well);
2. otherwise a model fitted on the days before automatic control was
   switched on (``"before_control"``), or, without control, on the days
   before this week (``"before_week"``).

The week (last 7 complete days, a rolling window) is compared day by day
with that model. Fixed use and heating are reported separately, because
"more gas" from being at home more (hot water) is a different story than
warmer rooms.

Uncertainty. Two numbers, the larger one counts:

* the model's spread on its own training days (RMSE), and
* its error on days it had not seen (``model_error_pct``: mean absolute
  error per day as a share of the mean daily gas, from the validation of
  the heating limit). With ``σ ≈ 1.25 × MAE`` and days taken as
  independent, the 95 % band of a sum of ``n`` days is
  ``1.96 × 1.25 × MAE × √n``.

A difference inside that band is "within the uncertainty", not a result.
Days colder than every model day are counted: there the model extrapolates.

``since_against_model`` does the same from a chosen start date (e.g. the
day a new control went active): the number to steer on. A recorded change
to the house after the model period (e.g. hot water switched off on the
boiler) is reported with both: savings from it are not the control's.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

WEEK_DAYS = 7
MIN_WEEK_DAYS = 4
MIN_FIT_DAYS = 14
MIN_FIT_DEGREE_DAYS = 20.0
MIN_HEATING_DAYS_IN_FIT = 7


def degree_days(outdoor_mean: float, limit: float) -> float:
    return max(0.0, limit - outdoor_mean)


def fit_gas_model(days: list[tuple[date, float, float]], limit: float) -> dict[str, float] | None:
    """Least squares ``gas = fixed + slope × DD`` with fixed ≥ 0 and slope > 0.

    ``days``: (day, gas m³, outdoor mean °C). None without enough heating days.
    """
    pts = [(degree_days(o, limit), g) for _, g, o in days]
    heating = [p for p in pts if p[0] >= 1.0]
    if len(pts) < MIN_FIT_DAYS or len(heating) < MIN_HEATING_DAYS_IN_FIT or sum(x for x, _ in pts) < MIN_FIT_DEGREE_DAYS:
        return None
    n = len(pts)
    mx = sum(x for x, _ in pts) / n
    my = sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    if sxx <= 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in pts) / sxx
    fixed = my - slope * mx
    if fixed < 0:  # no negative fixed use: fit through the origin instead
        fixed = 0.0
        slope = sum(x * y for x, y in pts) / sum(x * x for x, _ in pts)
    if slope <= 0:
        return None
    resid = [y - (fixed + slope * x) for x, y in pts]
    rmse = (sum(r * r for r in resid) / n) ** 0.5
    return {"base": fixed, "slope": slope, "limit": limit, "days": n, "rmse": rmse}


#: σ / MAE for normally distributed errors (√(π/2))
SIGMA_PER_MAE = 1.25


def uncertainty_m3(model: dict[str, Any], expected: float, n: int, model_error_pct: float | None) -> float:
    """95 % band of a sum of ``n`` days (see module docstring)."""
    if n <= 0:
        return 0.0
    fit = 1.96 * float(model.get("rmse") or 0.0) * n ** 0.5
    unseen = 0.0
    if model_error_pct:
        mae_per_day = model_error_pct / 100.0 * expected / n
        unseen = 1.96 * SIGMA_PER_MAE * mae_per_day * n ** 0.5
    return max(fit, unseen)


def house_changes_between(changes: list[dict[str, Any]] | None, after: str | None, until: str) -> list[dict[str, Any]]:
    """Recorded changes to the house after the model period, up to ``until``."""
    out = []
    for c in changes or []:
        d = c.get("date")
        if d and (after is None or d > after) and d <= until:
            out.append(dict(c))
    return sorted(out, key=lambda c: c["date"])


def _compare(
    rows_in: list[tuple[date, float, float]], model: dict[str, Any], model_outdoor_min: float | None,
    model_error_pct: float | None,
) -> dict[str, Any]:
    rows = []
    for d, g, o in sorted(rows_in):
        dd = degree_days(o, model["limit"])
        expected = model["base"] + model["slope"] * dd
        rows.append({"day": d.isoformat(), "outdoor": round(o, 1), "degree_days": round(dd, 1),
                     "gas": round(g, 3), "expected": round(expected, 3), "difference": round(g - expected, 3)})
    measured = sum(r["gas"] for r in rows)
    expected = sum(r["expected"] for r in rows)
    margin = uncertainty_m3(model, expected, len(rows), model_error_pct)
    diff = measured - expected
    colder = (
        [r["day"] for r in rows if r["outdoor"] < model_outdoor_min - 0.5] if model_outdoor_min is not None else []
    )
    largest = max(rows, key=lambda r: abs(r["difference"])) if rows else None
    return {
        "days": len(rows),
        "measured_m3": round(measured, 2),
        "expected_m3": round(expected, 2),
        "difference_m3": round(diff, 2),
        "difference_pct": round(100.0 * (measured / expected - 1.0)) if expected > 0 else None,
        "margin_m3": round(margin, 2),
        "margin_pct": round(100.0 * margin / expected) if expected > 0 else None,
        "within_margin": abs(diff) <= margin,
        "model_error_pct": model_error_pct,
        "model_outdoor_min": model_outdoor_min,
        "extrapolated_days": colder,
        "largest_day": largest["day"] if largest else None,
        "rows": rows,
    }


def since_against_model(
    days: list[tuple[date, float, float]],
    start: date | None,
    today: date,
    use_week: dict[str, Any],
    house_changes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Gas from ``start`` up to yesterday against the same model as the week."""
    if start is None:
        return {"status": "no_start"}
    if use_week.get("status") != "ok":
        return {"status": "no_model", "start": start.isoformat()}
    period = [(d, g, o) for d, g, o in days if start <= d < today]
    out: dict[str, Any] = {"status": "ok", "start": start.isoformat(), "until": (today - timedelta(days=1)).isoformat()}
    if not period:
        out["status"] = "no_days"
        return out
    out.update(_compare(period, use_week["model"], use_week.get("model_outdoor_min"), use_week.get("model_error_pct")))
    out["method"] = use_week.get("method")
    out["house_changes"] = house_changes_between(house_changes, use_week.get("model_until"), out["until"])
    out["model_until"] = use_week.get("model_until")
    # part of the period trained the model itself: the comparison is weaker
    out["overlaps_model"] = bool(use_week.get("model_until")) and start.isoformat() <= use_week["model_until"]
    return out


def week_against_model(
    days: list[tuple[date, float, float]],
    today: date,
    *,
    reference: dict[str, Any] | None = None,
    control_activated: date | None = None,
    limit: float = 18.0,
    model_error_pct: float | None = None,
    house_changes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The last complete week against the home's own gas model (see module docstring)."""
    week_start = today - timedelta(days=WEEK_DAYS)
    week = [(d, g, o) for d, g, o in days if week_start <= d < today]
    out: dict[str, Any] = {"status": "ok", "week_from": week_start.isoformat(), "week_until": (today - timedelta(days=1)).isoformat()}
    if len(week) < MIN_WEEK_DAYS:
        out["status"] = "no_week"
        return out

    model = None
    if reference and reference.get("slope") and reference.get("limit") is not None:
        model = {"base": float(reference.get("base") or 0.0), "slope": float(reference["slope"]),
                 "limit": float(reference["limit"]), "days": reference.get("days"),
                 "rmse": float(reference.get("rmse_m3_per_day") or 0.0)}
        out["method"] = "reference"
        out["model_from"], out["model_until"] = reference.get("period_from"), reference.get("period_until")
    else:
        if control_activated is not None:
            before = [x for x in days if x[0] < control_activated]
            method = "before_control"
        else:
            before = [x for x in days if x[0] < week_start]
            method = "before_week"
        model = fit_gas_model(before, limit)
        if model is not None:
            out["method"] = method
            out["model_from"] = min(d for d, _, _ in before).isoformat()
            out["model_until"] = max(d for d, _, _ in before).isoformat()
    if model is None:
        out["status"] = "no_model"
        return out

    # coldest day the model saw (for "extrapolates to colder weather")
    lo, hi = out.get("model_from"), out.get("model_until")
    seen = [o for d, _g, o in days if lo and hi and lo <= d.isoformat() <= hi]
    model_outdoor_min = round(min(seen), 1) if seen else None
    result = _compare(week, model, model_outdoor_min, model_error_pct)
    fixed = model["base"] * result["days"]
    out.update(result)
    out.update(
        model={k: (round(v, 4) if isinstance(v, float) else v) for k, v in model.items()},
        expected_fixed_m3=round(fixed, 2),
        expected_heating_m3=round(result["expected_m3"] - fixed, 2),
        house_changes=house_changes_between(house_changes, out.get("model_until"), out["week_until"]),
    )
    return out


MIN_START_DAYS = 3


def starts_against_before(house_log: dict[str, dict[str, Any]], use_week: dict[str, Any]) -> dict[str, Any]:
    """Burner starts this week against the model period, per day and per degree day.

    Only days with a reliable count (stored by the integration) are used.
    Starts per degree day uses days with at least one degree day: on a day
    without heating, starts are hot water only and would distort the ratio.
    """
    if use_week.get("status") != "ok" or not use_week.get("model_from"):
        return {"status": "no_comparison"}
    limit = float(use_week["model"]["limit"])
    outdoor = {r["day"]: r["outdoor"] for r in use_week.get("rows", [])}

    def pick(first: str, last: str) -> list[tuple[int, float | None]]:
        out = []
        for iso, rec in house_log.items():
            if first <= iso <= last and rec.get("starts") is not None:
                out.append((int(rec["starts"]), rec.get("outdoor", outdoor.get(iso))))
        return out

    week = pick(use_week["week_from"], use_week["week_until"])
    before = pick(use_week["model_from"], use_week["model_until"])
    out: dict[str, Any] = {"status": "ok", "week_days": len(week), "before_days": len(before)}
    if len(week) < MIN_START_DAYS or len(before) < MIN_START_DAYS:
        out["status"] = "too_few_days"
        return out

    def per_dd(days: list[tuple[int, float | None]]) -> float | None:
        pts = [(s, max(0.0, limit - o)) for s, o in days if o is not None and limit - o >= 1.0]
        dd = sum(x for _, x in pts)
        return sum(s for s, _ in pts) / dd if dd >= 5 else None

    out.update(
        week_per_day=round(sum(s for s, _ in week) / len(week), 1),
        before_per_day=round(sum(s for s, _ in before) / len(before), 1),
        week_per_degree_day=(round(v, 2) if (v := per_dd(week)) is not None else None),
        before_per_degree_day=(round(v, 2) if (v := per_dd(before)) is not None else None),
    )
    if out["week_per_degree_day"] and out["before_per_degree_day"]:
        out["difference_pct"] = round(100.0 * (out["week_per_degree_day"] / out["before_per_degree_day"] - 1.0))
    return out
