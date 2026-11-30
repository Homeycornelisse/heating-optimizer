"""The heating limit of this house, learned from its own gas use.

Every house has an outdoor temperature above which it keeps itself warm with
sun, people and appliances: the heating limit (stookgrens). Tables use about
16-18 °C, but a well insulated apartment may need no heating from 13 °C, and
an old draughty house still heats at 17 °C.

Gas per day plotted against the mean outdoor temperature shows it: below the
limit use rises in a straight line as it gets colder, above it use is flat
(hot water and cooking only). This is a change-point model (segmented
regression with one break point)::

    gas = base + slope · max(0, limit − T_out)        base ≥ 0, slope > 0

For each candidate limit (10-20 °C in steps of 0.5) ``base`` and ``slope``
are fitted; the candidate with the smallest loss wins. The fit is robust:
a few iterations of Huber-weighted least squares, so one odd day (guests,
a party, a broken meter reading) does not move the knee. ``base`` is kept
at zero or above *during* the fit, not clipped afterwards.

Days are first sorted into four kinds, so behaviour is not mistaken for
physics:

* **A** - warm enough: no heating needed (these form the flat part).
* **B** - cold, but the thermostats asked for no heat all day: heating was
  off by choice (not switched on yet, away). Left out.
* **C** - cold, the thermostats asked for heat, but gas stayed at hot-water
  level: heat came from somewhere else (heat pump, stove, the neighbours)
  or the gas meter missed it. Left out.
* **D** - cold, and heat demand is unknown that day: kept, because a low
  gas reading alone is not proof that heating was off.
* **H** - cold and heated: a normal heating day.

Only facts about the day itself decide B and C (the measured heat demand),
never how well the day fits the model; at most a quarter of the days may be
left out. Every left-out day is listed with its reason.

The knee can only be seen with days on both sides of it, so the result stays
unknown until there are enough warm and cold days. A band shows every limit
that fits almost as well, and the model is checked on days it has not seen
(learned on the first 75 %, tested on the last 25 %, with the day sorting
of the test days based only on the training days).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from ..models.results import Confidence, Provenance, Value
from ..models.status import ModelStatus

CANDIDATES = [10.0 + 0.5 * i for i in range(21)]  # 10.0 .. 20.0 °C
MIN_DAYS = 14
MIN_EACH_SIDE = 3
MIN_R2 = 0.6
DEFAULT_LIMIT = 15.5  # midpoint of the fixed 14.5-16.5 band used without data
#: A day counts as cold this far below the (first estimate of the) limit.
COLD_MARGIN = 2.0
#: Heat demand counts as known for a day with at least this many hours known.
MIN_KNOWN_HOURS = 20
#: At most this share of the days may be left out.
MAX_EXCLUDED_SHARE = 0.25
#: "Hot-water level": warm days (no heating) set it; a day at or below
#: median × 1.5 + 0.05 m³ used no gas for heating.
WARM_FROM = 16.0
HUBER_K = 1.345
HUBER_ITERATIONS = 4
#: Structural change: each side needs this many heating days and degree days.
CHANGE_MIN_DAYS = 7
CHANGE_MIN_DD = 10.0
#: A change counts when gas per degree day differs at least this much ...
CHANGE_MIN_RATIO = 0.25
#: ... and two slopes explain the days clearly better than one (F statistic).
CHANGE_MIN_F = 15.0
#: Days after a change needed before the model can be relearned on them.
RELEARN_MIN_DAYS = 21
#: A model good enough to steer the heating (not just to inform):
CONTROL_MAX_VALIDATION_PCT = 25.0
CONTROL_MAX_BAND = 2.0
CONTROL_QUIET_DAYS = 21


@dataclass(slots=True)
class DayContext:
    """What is known about a day besides gas and outdoor temperature."""

    demand_hours: float | None = None  # hours in which any room asked for heat
    known_hours: float | None = None  # hours in which heat demand was known at all


@dataclass(slots=True)
class StructuralChange:
    """A lasting change in gas use per degree day (not noise, not weather).

    ``kind``: "heating_hours" when the hours with heat demand per day changed
    in the same direction (schedules, more rooms heated, heating switched on
    in steps); otherwise "unexplained" (insulation, the installation, another
    heat source, set temperatures, or a meter problem). It is reported, never
    counted as a saving or as waste by itself.
    """

    on: date
    before: float  # heating gas per degree day before
    after: float
    change_pct: float
    f_stat: float
    kind: str
    demand_hours_before: float | None = None
    demand_hours_after: float | None = None
    days_after: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "on": self.on.isoformat(), "before": self.before, "after": self.after,
            "change_pct": self.change_pct, "f_stat": self.f_stat, "kind": self.kind,
            "demand_hours_before": self.demand_hours_before, "demand_hours_after": self.demand_hours_after,
            "days_after": self.days_after,
        }


def detect_change(
    days: Sequence[tuple[date, float, float]],
    limit: float,
    base: float,
    context: Mapping[date, DayContext] | None = None,
) -> StructuralChange | None:
    """The most likely date on which gas per degree day changed for good.

    For every split date with enough heating days on both sides, the days
    are fitted with one slope and with two slopes (before/after), with the
    same limit and base. The split that reduces the squared error most wins
    if the improvement is clear (F ≥ 15) and the slopes differ by at least
    25 %. Only heating days (≥ 1 degree day) take part; warm days say nothing
    about heating behaviour.
    """
    pts = sorted((d, g - base, max(0.0, limit - t)) for d, g, t in days if limit - t >= 1.0)
    n = len(pts)
    if n < 2 * CHANGE_MIN_DAYS:
        return None

    def slope(seg):
        sxx = sum(x * x for _, _, x in seg)
        return sum(y * x for _, y, x in seg) / sxx if sxx else 0.0

    def sse(seg, b):
        return sum((y - b * x) ** 2 for _, y, x in seg)

    one = sse(pts, slope(pts))
    best = None
    for k in range(CHANGE_MIN_DAYS, n - CHANGE_MIN_DAYS + 1):
        a, b = pts[:k], pts[k:]
        if sum(x for *_, x in a) < CHANGE_MIN_DD or sum(x for *_, x in b) < CHANGE_MIN_DD:
            continue
        sa, sb = slope(a), slope(b)
        two = sse(a, sa) + sse(b, sb)
        if two <= 0:
            continue
        f = (one - two) / (two / (n - 2))
        if best is None or f > best[0]:
            best = (f, k, sa, sb)
    if best is None:
        return None
    f, k, sa, sb = best
    if sa <= 0 or f < CHANGE_MIN_F or abs(sb - sa) / sa < CHANGE_MIN_RATIO:
        return None
    on = pts[k][0]

    def demand(seg_days):
        vals = [c.demand_hours for d in seg_days if (c := (context or {}).get(d)) is not None
                and c.known_hours is not None and c.known_hours >= MIN_KNOWN_HOURS and c.demand_hours is not None]
        return round(sum(vals) / len(vals), 1) if len(vals) >= CHANGE_MIN_DAYS // 2 else None

    hb = demand([d for d, _, _ in pts[:k]])
    ha = demand([d for d, _, _ in pts[k:]])
    kind = "unexplained"
    if hb is not None and ha is not None and hb > 0:
        same_direction = (ha - hb) * (sb - sa) > 0
        if same_direction and abs(ha - hb) / hb >= CHANGE_MIN_RATIO:
            kind = "heating_hours"
    days_after = sum(1 for d, _, _ in days if d >= on)
    return StructuralChange(on, round(sa, 3), round(sb, 3), round(100 * (sb - sa) / sa), round(f, 1), kind,
                            hb, ha, days_after)


@dataclass(slots=True)
class HeatingLimitFit:
    limit: Value
    base_m3_per_day: float | None = None
    m3_per_degree_day: float | None = None
    r_squared: float | None = None
    days: int = 0
    excluded_days: int = 0
    #: out-of-sample check: model fitted on the first 75 % of the days,
    #: error on predicting the last 25 % (m³ per day, and % of their use)
    validation_mae: float | None = None
    validation_error_pct: float | None = None
    #: days per kind (A/B/C/D) and every left-out day with its reason
    kinds: dict[str, int] = field(default_factory=dict)
    excluded: list[dict[str, Any]] = field(default_factory=list)
    #: a lasting change in gas use per degree day, if found
    change: StructuralChange | None = None
    #: typical error of the model on the days it was learned on (m³ per day)
    rmse: float | None = None
    #: kind of every day (A/B/C/D/H), for the research export
    day_kinds: dict[date, str] = field(default_factory=dict)
    #: the same out-of-sample check in the metrics ASHRAE Guideline 14 uses
    #: (CV(RMSE), NMBE: % of the mean of the unseen days), and whether the
    #: unseen days were colder than every training day (extrapolation)
    validation_cv_rmse_pct: float | None = None
    validation_nmbe_pct: float | None = None
    validation_extrapolates: bool | None = None
    #: why the limit is unknown, for the life-cycle status
    unknown_kind: str | None = None

    @property
    def status(self) -> ModelStatus:
        """Life-cycle stage (models/status.py), derived from ``fitness``.

        Only ``validated`` may carry a judgement (audit HO-A-006).
        """
        if not self.limit.is_known:
            if self.unknown_kind == "invalid":
                return ModelStatus.INVALID
            if self.days == 0:
                return ModelStatus.INSUFFICIENT_DATA
            if self.days < MIN_DAYS:
                return ModelStatus.COLLECTING
            return ModelStatus.LEARNING
        return ModelStatus.VALIDATED if self.fitness == "control" else ModelStatus.PROVISIONAL

    @property
    def status_reason(self) -> str | None:
        if self.status != ModelStatus.PROVISIONAL:
            return None
        v = self.validation_error_pct
        band = (self.limit.high or 0) - (self.limit.low or 0)
        if v is None:
            return "not yet validated on unseen days"
        if v > CONTROL_MAX_VALIDATION_PCT:
            return f"prediction error on unseen days {v} %"
        if band > CONTROL_MAX_BAND:
            return f"band {self.limit.low:g}-{self.limit.high:g} °C wider than {CONTROL_MAX_BAND:g} K"
        if self.change is not None and self.change.days_after < CONTROL_QUIET_DAYS:
            return "recent structural change in gas use"
        return "too few days on either side of the limit"

    @property
    def fitness(self) -> str:
        """What the model is good enough for.

        ``control``: it may steer the heating (here: when summer starts).
        ``informative``: shown as an estimate, but the control uses the fixed
        defaults. ``none``: not known. A model is only fit for control when it
        predicts days it has not seen within 25 %, its band is at most 2 °C,
        and gas use has not changed structurally in the last 21 days.
        """
        if not self.limit.is_known:
            return "none"
        v = self.validation_error_pct
        band = (self.limit.high or 0) - (self.limit.low or 0)
        recent_change = self.change is not None and self.change.days_after < CONTROL_QUIET_DAYS
        if (
            v is not None and v <= CONTROL_MAX_VALIDATION_PCT and band <= CONTROL_MAX_BAND
            and not recent_change and self.limit.confidence != Confidence.LOW
        ):
            return "control"
        return "informative"

    @property
    def relearn(self) -> bool:
        """A structural change with enough days after it: learn a new model."""
        return self.change is not None and self.change.days_after >= RELEARN_MIN_DAYS

    def as_dict(self) -> dict:
        return {
            "limit": self.limit.as_dict(),
            "base_m3_per_day": self.base_m3_per_day,
            "m3_per_degree_day": self.m3_per_degree_day,
            "r_squared": self.r_squared,
            "days": self.days,
            "excluded_days": self.excluded_days,
            "validation_mae": self.validation_mae,
            "validation_error_pct": self.validation_error_pct,
            "kinds": self.kinds,
            "excluded": self.excluded,
            "change": self.change.as_dict() if self.change else None,
            "fitness": self.fitness,
            "status": self.status.value,
            "status_reason": self.status_reason,
            "validation_cv_rmse_pct": self.validation_cv_rmse_pct,
            "validation_nmbe_pct": self.validation_nmbe_pct,
            "validation_extrapolates": self.validation_extrapolates,
            "relearn": self.relearn,
            "rmse": self.rmse,
        }


# ------------------------------------------------------------------ fitting


def _wls(xs: list[float], ys: list[float], ws: list[float]) -> tuple[float, float]:
    """Weighted least squares for y = base + slope·x with base ≥ 0."""
    sw = sum(ws)
    mx = sum(w * x for w, x in zip(ws, xs, strict=True)) / sw
    my = sum(w * y for w, y in zip(ws, ys, strict=True)) / sw
    sxx = sum(w * (x - mx) ** 2 for w, x in zip(ws, xs, strict=True))
    if sxx == 0:
        raise ZeroDivisionError
    slope = sum(w * (x - mx) * (y - my) for w, x, y in zip(ws, xs, ys, strict=True)) / sxx
    base = my - slope * mx
    if base < 0:
        # A negative base load is physically impossible: fit through zero.
        sxx0 = sum(w * x * x for w, x in zip(ws, xs, strict=True))
        slope = sum(w * x * y for w, x, y in zip(ws, xs, ys, strict=True)) / sxx0
        base = 0.0
    return base, slope


def _fit(points: Sequence[tuple[float, float]], limit: float) -> tuple[float, float, float] | None:
    """(base, slope, loss) of gas = base + slope·max(0, limit − T), Huber-robust."""
    xs = [max(0.0, limit - t) for t, _ in points]
    ys = [g for _, g in points]
    ws = [1.0] * len(xs)
    try:
        base, slope = _wls(xs, ys, ws)
        for _ in range(HUBER_ITERATIONS):
            res = [y - base - slope * x for x, y in zip(xs, ys, strict=True)]
            mad = sorted(abs(r) for r in res)[len(res) // 2]
            scale = mad / 0.6745 if mad > 0 else 0.0
            if scale == 0:
                break
            k = HUBER_K * scale
            ws = [1.0 if abs(r) <= k else k / abs(r) for r in res]
            base, slope = _wls(xs, ys, ws)
    except ZeroDivisionError:
        return None
    res = [y - base - slope * x for x, y in zip(xs, ys, strict=True)]
    mad = sorted(abs(r) for r in res)[len(res) // 2]
    k = HUBER_K * (mad / 0.6745) if mad > 0 else math.inf
    loss = sum(r * r / 2 if abs(r) <= k else k * (abs(r) - k / 2) for r in res)
    return base, slope, loss


def _grid(points: Sequence[tuple[float, float]]) -> list[tuple[float, float, float, float]]:
    """(limit, base, slope, loss) for every candidate limit that can be fitted."""
    out = []
    for limit in CANDIDATES:
        fit = _fit(points, limit)
        if fit is not None:
            out.append((limit, *fit))
    return out


def _robust_r2(points, limit, base, slope) -> float:
    """R² with the Huber weights of the fit: how well the model explains the
    bulk of the days, without a few odd days dominating it."""
    res = [g - base - slope * max(0.0, limit - t) for t, g in points]
    mad = sorted(abs(r) for r in res)[len(res) // 2]
    k = HUBER_K * mad / 0.6745 if mad > 0 else math.inf
    ws = [1.0 if abs(r) <= k else k / abs(r) for r in res]
    sw = sum(ws)
    my = sum(w * g for w, (_, g) in zip(ws, points, strict=True)) / sw
    sst = sum(w * (g - my) ** 2 for w, (_, g) in zip(ws, points, strict=True))
    sse = sum(w * r * r for w, r in zip(ws, res, strict=True))
    return 1 - sse / sst if sst > 0 else 0.0


def _sse(points, limit, base, slope) -> float:
    return sum((g - base - slope * max(0.0, limit - t)) ** 2 for t, g in points)


# ------------------------------------------------------------------ day kinds


def _hot_water_level(days: Sequence[tuple[date, float, float]]) -> float | None:
    warm = sorted(g for _, g, t in days if t >= WARM_FROM)
    if len(warm) < MIN_EACH_SIDE:
        return None
    return warm[len(warm) // 2] * 1.5 + 0.05


def classify(
    days: Sequence[tuple[date, float, float]],
    context: Mapping[date, DayContext] | None,
    cold_below: float,
    hot_water: float | None,
) -> dict[date, tuple[str, str | None]]:
    """Kind (A/B/C/D) of each day, and why it is left out (or None)."""
    out: dict[date, tuple[str, str | None]] = {}
    for d, g, t in days:
        if t >= cold_below:
            out[d] = ("A", None)
            continue
        ctx = (context or {}).get(d)
        known = ctx is not None and ctx.known_hours is not None and ctx.known_hours >= MIN_KNOWN_HOURS
        if not known:
            out[d] = ("D", None)
        elif not ctx.demand_hours:
            out[d] = ("B", "no_heat_demand_while_cold")
        elif hot_water is not None and g <= hot_water:
            out[d] = ("C", "heat_demand_without_gas")
        else:
            out[d] = ("H", None)  # a normal heating day
    return out


def _select(days, context, hot_water):
    """Days to fit on, the day kinds, and the left-out days with reasons."""
    points = [(t, g) for _, g, t in days]
    grid = _grid(points)
    first = min(grid, key=lambda x: x[3])[0] if grid else DEFAULT_LIMIT
    kinds = classify(days, context, first - COLD_MARGIN, hot_water)
    out_days = [d for d in days if kinds[d[0]][1] is not None]
    if len(out_days) > MAX_EXCLUDED_SHARE * len(days):
        # Too many days look like behaviour: then the picture is unclear,
        # and nothing is left out (better a visible poor fit than a
        # flattering one built on dropped days).
        return list(days), kinds, [], True
    excluded = [{"date": d.isoformat(), "kind": kinds[d][0], "reason": kinds[d][1]} for d, _, _ in out_days]
    keep = [x for x in days if kinds[x[0]][1] is None]
    return keep, kinds, excluded, False


# ------------------------------------------------------------------ validation


def _validate(days, context) -> tuple[float, float, float, float, bool] | None:
    """Fit on the first 75 % of the days, predict the last 25 %.

    The day sorting of the test days uses only what was learned from the
    training days (its first limit and hot-water level): nothing from the
    test period leaks into the model.
    """
    ordered = sorted(days)
    cut = int(len(ordered) * 0.75)
    train, test = ordered[:cut], ordered[cut:]
    if len(train) < MIN_DAYS or len(test) < 7:
        return None
    hot_water = _hot_water_level(train)
    keep, _, _, _ = _select(train, context, hot_water)
    grid = _grid([(t, g) for _, g, t in keep])
    if not grid:
        return None
    limit, base, slope, _ = min(grid, key=lambda x: x[3])
    test_kinds = classify(test, context, limit - COLD_MARGIN, hot_water)
    test_keep = [(t, g) for d, g, t in test if test_kinds[d][1] is None]
    if not test_keep:
        return None
    resid = [g - (base + slope * max(0.0, limit - t)) for t, g in test_keep]
    mae = sum(abs(r) for r in resid) / len(resid)
    mean = sum(g for _, g in test_keep) / len(test_keep)
    if mean <= 0:
        return round(mae, 3), 0.0, 0.0, 0.0, False
    rmse = math.sqrt(sum(r * r for r in resid) / len(resid))
    # (MAE %, CV(RMSE) %, NMBE %): NMBE close to MAE % means every error has
    # the same sign, a bias rather than noise (audit HO-A-007).
    extrapolates = min(t for t, _ in test_keep) < min(t for _, g, t in keep) - 2.0
    return (
        round(mae, 3), round(100 * mae / mean, 1), round(100 * rmse / mean, 1),
        round(100 * sum(resid) / len(resid) / mean, 1), extrapolates,
    )


# ------------------------------------------------------------------ learning


def learn_heating_limit(
    days: Sequence[tuple[date, float, float]], context: Mapping[date, DayContext] | None = None
) -> HeatingLimitFit:
    """Learn the heating limit from (day, gas m³, mean outdoor °C) of complete days.

    ``context``: per day the measured heat demand, used to tell behaviour
    (heating off by choice, other heat source) from the house.
    """
    days = [d for d in days if d[1] >= 0]
    n = len(days)
    if n < MIN_DAYS:
        return HeatingLimitFit(Value.unknown("°C", f"Needs {MIN_DAYS} complete days with gas and outdoor data"), days=n)
    hot_water = _hot_water_level(days)
    keep, kinds, excluded, unclear = _select(days, context, hot_water)
    counts: dict[str, int] = {}
    for kind, _ in kinds.values():
        counts[kind] = counts.get(kind, 0) + 1
    points = [(t, g) for _, g, t in keep]
    n = len(points)
    grid = _grid(points)
    if not grid:
        return HeatingLimitFit(Value.unknown("°C", "Outdoor temperature varied too little"), days=n, kinds=counts)
    limit, base, slope, loss = min(grid, key=lambda x: x[3])
    r2 = _robust_r2(points, limit, base, slope)
    warm = sum(1 for t, _ in points if t >= limit)
    cold = sum(1 for t, _ in points if t < limit - COLD_MARGIN)

    def unknown(note: str, kind: str | None = None) -> HeatingLimitFit:
        return HeatingLimitFit(Value.unknown("°C", note), days=n, excluded_days=len(excluded), kinds=counts,
                               excluded=excluded, unknown_kind=kind)

    if slope <= 0:
        return unknown("Gas use does not rise when it gets colder", "invalid")
    if warm < MIN_EACH_SIDE or cold < MIN_EACH_SIDE or limit in (CANDIDATES[0], CANDIDATES[-1]):
        return unknown("Needs warm days without heating as well as cold days to see where heating starts")
    if r2 < MIN_R2:
        return unknown(f"Gas use follows the outdoor temperature too loosely (R² {r2:.2f})")
    # Band: every candidate limit that fits almost as well (profile
    # likelihood, about 95 %: n·ln(SSE/SSEmin) ≤ 3.84, on squared errors).
    sses = [(lim, _sse(points, lim, b, s)) for lim, b, s, _ in grid]
    best = min(x[1] for x in sses)
    near = [lim for lim, e in sses if e <= best * math.exp(3.84 / n)] if best > 0 else [limit]
    low, high = min(near + [limit]), max(near + [limit])
    validation = _validate(days, context)
    conf = Confidence.MEDIUM if n >= 30 and warm >= 5 and cold >= 5 and r2 >= 0.75 else Confidence.LOW
    if validation is not None and validation[1] > 35:
        conf = Confidence.LOW
    if high - low > 3 or unclear:
        conf = Confidence.LOW
    note = f"Change point of gas use against outdoor temperature over {n} days (robust R²={r2:.2f})"
    if excluded:
        note += f"; {len(excluded)} days left out (heating off by choice or another heat source)"
    if unclear:
        note += "; many cold days without heating: behaviour unclear, no days left out"
    if counts.get("D"):
        note += f"; {counts['D']} cold days without heat-demand data kept"
    if validation is not None:
        note += f"; predicting the last 25 % of the days: off by {validation[1]} % on average"
    change = detect_change(keep, limit, base, context)
    if change is not None:
        note += f"; gas per degree day changed by {change.change_pct:+d} % from {change.on.isoformat()}"
    value = Value(limit, "°C", Provenance.CALCULATED, conf, low=low, high=high, samples=n, note=note)
    rmse = math.sqrt(_sse(points, limit, base, slope) / max(1, n - 3))
    return HeatingLimitFit(
        value, round(max(0.0, base), 3), round(slope, 3), round(r2, 3), n, len(excluded),
        validation[0] if validation else None, validation[1] if validation else None,
        counts, excluded, change, round(rmse, 3), {d: k for d, (k, _) in kinds.items()},
        validation[2] if validation else None, validation[3] if validation else None,
        validation[4] if validation else None,
    )
