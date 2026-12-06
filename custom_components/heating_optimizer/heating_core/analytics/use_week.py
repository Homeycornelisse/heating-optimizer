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

The week (last 7 complete days) is compared day by day with that model.
Fixed use and heating are reported separately, because "more gas" from
being at home more (hot water) is a different story than warmer rooms.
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


def week_against_model(
    days: list[tuple[date, float, float]],
    today: date,
    *,
    reference: dict[str, Any] | None = None,
    control_activated: date | None = None,
    limit: float = 18.0,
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

    rows = []
    for d, g, o in sorted(week):
        dd = degree_days(o, model["limit"])
        rows.append({"day": d.isoformat(), "outdoor": round(o, 1), "degree_days": round(dd, 1),
                     "gas": round(g, 3), "expected": round(model["base"] + model["slope"] * dd, 3)})
    measured = sum(r["gas"] for r in rows)
    expected = sum(r["expected"] for r in rows)
    fixed = model["base"] * len(rows)
    # Margin: the model's own day-to-day error over these days (95 %,
    # days taken as independent). A difference inside it is ordinary spread.
    margin = 1.96 * model.get("rmse", 0.0) * len(rows) ** 0.5
    diff = measured - expected
    out.update(
        margin_m3=round(margin, 2),
        within_margin=abs(diff) <= margin,
        days=len(rows),
        model={k: (round(v, 4) if isinstance(v, float) else v) for k, v in model.items()},
        measured_m3=round(measured, 2),
        expected_m3=round(expected, 2),
        difference_m3=round(measured - expected, 2),
        difference_pct=round(100.0 * (measured / expected - 1.0)) if expected > 0 else None,
        expected_fixed_m3=round(fixed, 2),
        expected_heating_m3=round(expected - fixed, 2),
        rows=rows,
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
