"""Top-level analysis entry point used by every platform adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, tzinfo
from typing import Any

from . import CORE_VERSION
from .analytics.house import HouseHeatLoss, estimate_house_heat_loss, season_estimate
from .models.config import HeatSourceType, HomeConfig
from .models.results import Confidence, DataIssue, IssueSeverity, Provenance, Recommendation, Value
from .models.timeseries import TimeSeries
from .pricing.energy import (
    GasSplit,
    breakeven_cop,
    cost_of_intervals,
    heat_cost_per_kwh,
    split_gas_heating,
)
from .recommendations.rules import ComfortLimits, room_recommendations, uncontrolled_overheating
from .thermal.profile import RoomData, RoomThermalProfile, analyze_room
from .validation.quality import counter_deltas


@dataclass(slots=True)
class HomeData:
    config: HomeConfig
    now: datetime
    tz: tzinfo
    rooms: list[RoomData] = field(default_factory=list)
    #: Raw gas meter readings covering at least today (cumulative, m³).
    gas_meter: TimeSeries | None = None
    #: Hourly gas use (hour start UTC, m³) from long-term statistics.
    gas_hourly: list[tuple[datetime, float]] = field(default_factory=list)
    #: Hour starts (UTC) in which any configured room requested heat.
    heating_hours: set[datetime] = field(default_factory=set)
    #: Hours for which heat demand is known at all (to judge coverage).
    demand_known_hours: set[datetime] = field(default_factory=set)
    #: Hourly outdoor mean (statistics).
    outdoor_hourly: TimeSeries | None = None
    gas_price: float | TimeSeries | None = None
    electricity_price: float | TimeSeries | None = None
    comfort: ComfortLimits = field(default_factory=ComfortLimits)
    season_degree_days: float = 2900.0
    issues: list[DataIssue] = field(default_factory=list)
    #: Local date on which automatic control was first switched to active.
    control_activated: date | None = None
    #: Frozen gas model from before automatic control (limit, base, slope), if learned.
    reference: dict[str, Any] | None = None
    #: After a deliberate reset: learn the next reference from this day on.
    reference_from: date | None = None
    #: "Since the last change": compare gas against the model from this day.
    compare_from: date | None = None
    #: Recorded changes to the house (e.g. hot water switched off on the
    #: boiler): [{"date": iso, "kind": str}]. Savings from them are not the
    #: control's.
    house_changes: list[dict[str, Any]] = field(default_factory=list)
    #: Daily log kept by the integration (see analytics/comfort_advice.py):
    #: per room {iso day: record}, and per day the house's heating gas.
    room_days: dict[str, dict[str, dict[str, float]]] = field(default_factory=dict)
    house_days: dict[str, dict[str, float]] = field(default_factory=dict)
    #: Comfort temperature of the main room (living room), for the step rule.
    main_comfort: float | None = None


@dataclass(slots=True)
class HomeResult:
    generated_at: datetime
    rooms: list[RoomThermalProfile]
    recommendations: list[Recommendation]
    gas_today: Value
    heating_gas_today: Value
    heating_cost_today: Value
    heating_cost_month: Value
    gas_cost_month: Value
    heat_cost_per_kwh: Value
    breakeven_cop: Value
    house_heat_loss: Value
    season_cost: Value
    savings_potential: Value
    data_quality: float | None
    issues: list[DataIssue]
    any_heat_demand: bool | None = None
    measured_savings_percent: Value = field(default_factory=lambda: Value.unknown("%", "Not calculated"))
    measured_savings_gas: Value = field(default_factory=lambda: Value.unknown("m³", "Not calculated"))
    measured_savings_cost: Value = field(default_factory=lambda: Value.unknown("EUR", "Not calculated"))
    outdoor_mean_72h: Value = field(default_factory=lambda: Value.unknown("°C", "Not calculated"))
    outdoor_now: Value = field(default_factory=lambda: Value.unknown("°C", "Not calculated"))
    gas_per_dd_week: Value = field(default_factory=lambda: Value.unknown("m³/DD", "Not calculated"))
    gas_per_dd_baseline: Value = field(default_factory=lambda: Value.unknown("m³/DD", "Not calculated"))
    annual_heating_gas: Value = field(default_factory=lambda: Value.unknown("m³", "Not calculated"))
    #: What a warm house (20 °C) costs right now: per_hour, per_day, per_degree_month, kw.
    heat_cost_now: dict[str, float | None] = field(default_factory=dict)
    #: (local day, gas m³, degree days) of complete past days, for comparisons.
    #: Degree days use this house's learned heating limit when it is known.
    daily_rows: list[tuple[date, float, float]] = field(default_factory=list)
    #: Outdoor temperature above which this house needs no heating, learned.
    heating_limit: Value = field(default_factory=lambda: Value.unknown("°C", "Not calculated"))
    #: Measurements behind the heating score (see analytics/score.py).
    score_inputs: Any = None
    #: Gas model learned from the days before automatic control, to be frozen
    #: as the reference (None when it cannot be learned yet).
    reference_candidate: dict[str, Any] | None = None
    #: How the heating limit was learned: band, left-out days, validation.
    heating_limit_details: dict[str, Any] = field(default_factory=dict)
    #: Measured vs expected use since the reference, estimated saving with a
    #: margin, and the predicted (future) saving. See analytics/savings.py.
    savings_breakdown: dict[str, Any] | None = None
    #: One row per complete day, for research exports: gas, weather, heat
    #: demand and how the day was used by the heating-limit model.
    daily_research: list[dict[str, Any]] = field(default_factory=list)
    #: Where this week's difference comes from; see analytics/difference.py.
    difference: dict[str, Any] = field(default_factory=dict)
    #: This week's gas against the home's own gas model; see analytics/use_week.py.
    use_week: dict[str, Any] = field(default_factory=dict)
    #: Gas since ``HomeData.compare_from`` against the same model.
    use_since: dict[str, Any] = field(default_factory=dict)
    #: This home in a normal year next to similar households (CBS); see analytics/benchmark.py.
    benchmark: dict[str, Any] = field(default_factory=dict)
    #: Complete days found in this run, for the integration's daily log.
    new_room_days: dict[str, dict[str, dict[str, float]]] = field(default_factory=dict)
    new_house_days: dict[str, dict[str, float]] = field(default_factory=dict)
    #: This month's gas, traceable: measured total, estimated heating part,
    #: the rest (hot water, cooking, unassigned), price and method.
    gas_breakdown: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "core_version": CORE_VERSION,
            "generated_at": self.generated_at.isoformat(),
            "data_quality": self.data_quality,
            "values": {
                k: getattr(self, k).as_dict()
                for k in (
                    "gas_today",
                    "heating_gas_today",
                    "heating_cost_today",
                    "heating_cost_month",
                    "gas_cost_month",
                    "heat_cost_per_kwh",
                    "breakeven_cop",
                    "house_heat_loss",
                    "season_cost",
                    "savings_potential",
                    "measured_savings_percent",
                    "measured_savings_gas",
                    "measured_savings_cost",
                    "outdoor_mean_72h",
                    "outdoor_now",
                    "gas_per_dd_week",
                    "gas_per_dd_baseline",
                    "annual_heating_gas",
                    "heating_limit",
                )
            },
            "heat_cost_now": self.heat_cost_now,
            "score_inputs": self.score_inputs.as_dict() if self.score_inputs is not None else None,
            "heating_limit_details": self.heating_limit_details,
            "savings_breakdown": self.savings_breakdown,
            "daily_research": self.daily_research,
            "benchmark": self.benchmark,
            "use_week": self.use_week,
            "use_since": self.use_since,
            "difference": self.difference,
            "gas_breakdown": self.gas_breakdown,
            "issues": [i.as_dict() for i in self.issues],
            "rooms": [r.as_dict() for r in self.rooms],
            "recommendations": [r.as_dict() for r in self.recommendations],
        }


def local_day_start(now: datetime, tz: tzinfo) -> datetime:
    local = now.astimezone(tz)
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    # Re-localise to get the correct offset on DST-change days.
    start = datetime(start.year, start.month, start.day, tzinfo=tz)
    return start.astimezone(UTC)


def local_month_start(now: datetime, tz: tzinfo) -> datetime:
    local = now.astimezone(tz)
    return datetime(local.year, local.month, 1, tzinfo=tz).astimezone(UTC)


def heating_hours_from_series(
    series: list[TimeSeries], start: datetime, end: datetime
) -> tuple[set[datetime], set[datetime]]:
    """Hour starts with any heat request, and hours where demand is known at all."""
    active: set[datetime] = set()
    known: set[datetime] = set()
    for ts in series:
        for s, dur in ts.durations(end=end):
            a, b = max(s.time, start), min(s.time + dur, end)
            if b <= a:
                continue
            v = s.value
            on = v is True or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)
            valid = isinstance(v, (bool, int, float))
            hour = a.replace(minute=0, second=0, microsecond=0)
            while hour < b:
                if valid:
                    known.add(hour)
                    if on:
                        active.add(hour)
                hour += timedelta(hours=1)
    return active, known


def _price_now(price: float | TimeSeries | None, now: datetime) -> float | None:
    if isinstance(price, TimeSeries):
        v = price.value_at(now)
        return float(v) if isinstance(v, (int, float)) else None
    return price


def _gas_today(data: HomeData, day_start: datetime) -> tuple[Value, list[tuple[datetime, datetime, float]]]:
    if data.gas_meter is None:
        return Value.unknown("m³", "No gas meter configured"), []
    window = data.gas_meter.window(day_start - timedelta(days=1), data.now)
    # Use the last reading at/before midnight as the reference.
    before = [s for s in window.samples if s.time <= day_start and isinstance(s.value, (int, float))]
    after = [s for s in window.samples if s.time > day_start]
    if not before:
        return Value.unknown("m³", "No meter reading at or before midnight"), []
    series = TimeSeries(window.name, window.unit, [before[-1], *after])
    deltas, issues = counter_deltas(series)
    data.issues.extend(issues)
    total = sum(d[2] for d in deltas)
    return Value(round(total, 3), "m³", Provenance.MEASURED, Confidence.HIGH), deltas


def analyze_home(data: HomeData) -> HomeResult:
    cfg = data.config
    issues = data.issues
    profiles = [analyze_room(r) for r in data.rooms]
    recs: list[Recommendation] = []
    for p, room in zip(profiles, data.rooms, strict=True):
        recs.extend(room_recommendations(p, data.comfort, uncontrolled_radiator=room.uncontrolled_radiator))
    for room in data.rooms:
        rec = uncontrolled_overheating(room, data.heating_hours, others=data.rooms)
        if rec is not None:
            recs.append(rec)

    day_start = local_day_start(data.now, data.tz)
    month_start = local_month_start(data.now, data.tz)
    gas_price_now = _price_now(data.gas_price, data.now)
    el_price_now = _price_now(data.electricity_price, data.now)

    gas_today, today_deltas = _gas_today(data, day_start)

    # -- split gas into heating / other ---------------------------------------
    hourly_today = [(t, v) for t, v in data.gas_hourly if t >= day_start]
    covered_hours = {t for t, _ in hourly_today}
    # Add the not-yet-aggregated part of today from raw readings.
    for _a, b, amount in today_deltas:
        # A meter reports use *after* it happened: the rise belongs to the
        # hour that ends with the new reading, not to the hour of the
        # previous reading (which may be yesterday evening). Audit HO-A-087.
        hour = (b - timedelta(microseconds=1)).replace(minute=0, second=0, microsecond=0)
        if hour not in covered_hours and hour >= day_start:
            hourly_today.append((hour, amount))
    merged: dict[datetime, float] = {}
    for t, v in hourly_today:
        merged[t] = merged.get(t, 0.0) + v
    hourly_today = sorted(merged.items())

    baseline_pool = [
        v for t, v in data.gas_hourly if t in data.demand_known_hours and t not in data.heating_hours
    ]
    split_today: GasSplit = split_gas_heating(
        hourly_today, data.heating_hours, baseline_hours=baseline_pool or None,
        known_hours=data.demand_known_hours,
    )
    hourly_month = [(t, v) for t, v in data.gas_hourly if t >= month_start]
    covered_month = {t for t, _ in hourly_month}
    hourly_month.extend((t, v) for t, v in hourly_today if t not in covered_month)
    split_month = split_gas_heating(
        hourly_month, data.heating_hours, baseline_hours=baseline_pool or None,
        known_hours=data.demand_known_hours,
    )
    month_hours = {t for t, _ in hourly_month}
    if month_hours and len(month_hours & data.demand_known_hours) < 0.8 * len(month_hours):
        split_month.heating.confidence = Confidence.LOW
        split_month.heating.note = (split_month.heating.note or "") + "; heat demand unknown for part of the month"

    def money(v: Value, price: float | None, label: str) -> Value:
        if v.value is None or price is None:
            return Value.unknown("EUR", f"{label}: missing energy or price")
        return Value(
            round(v.value * price, 2),
            "EUR",
            Provenance.CALCULATED if v.provenance == Provenance.MEASURED else v.provenance,
            v.confidence,
            low=round(v.low * price, 2) if v.low is not None else None,
            high=round(v.high * price, 2) if v.high is not None else None,
            note=v.note,
        )

    gas_source = cfg.heat_source.type in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID)
    if gas_source:
        if isinstance(data.gas_price, TimeSeries):
            heating_cost_today = _dynamic_cost(split_today, hourly_today, data.gas_price)
            heating_cost_month = _dynamic_cost(split_month, hourly_month, data.gas_price)
        else:
            heating_cost_today = money(split_today.heating, gas_price_now, "Heating cost")
            heating_cost_month = money(split_month.heating, gas_price_now, "Heating cost")
        gas_cost_month = (
            _dynamic_total(hourly_month, data.gas_price)
            if isinstance(data.gas_price, TimeSeries) and hourly_month
            else Value(
                round(split_month.total * gas_price_now, 2),
                "EUR",
                Provenance.CALCULATED,
                Confidence.HIGH if hourly_month else Confidence.INSUFFICIENT,
                note="All gas use incl. hot water and cooking",
            )
            if gas_price_now is not None and hourly_month
            else Value.unknown("EUR", "Missing gas statistics or price")
        )
        gas_breakdown = _gas_breakdown(
            split_month, hourly_month, data, month_start, gas_price_now, gas_cost_month, heating_cost_month
        )
        heating_gas_today = split_today.heating
    else:
        heating_gas_today = Value.unknown("m³", "Heat source is not gas-fired")
        heating_cost_today = Value.unknown("EUR", "Electric heating cost needs room power sensors (phase 2)")
        heating_cost_month = Value.unknown("EUR", "Electric heating cost needs room power sensors (phase 2)")
        gas_cost_month = Value.unknown("EUR", "Heat source is not gas-fired")
        gas_breakdown = None

    hc = heat_cost_per_kwh(
        cfg.heat_source,
        gas_price=gas_price_now,
        electricity_price=el_price_now,
        gas_kwh_per_m3=cfg.gas_kwh_per_m3,
    )
    heat_cost = (
        Value(round(hc, 4), "EUR/kWh", Provenance.CALCULATED, Confidence.MEDIUM, note="Per kWh useful heat; uses configured efficiency")
        if hc is not None
        else Value.unknown("EUR/kWh", "Missing price")
    )
    if gas_price_now and el_price_now:
        bcop = breakeven_cop(
            gas_price=gas_price_now,
            electricity_price=el_price_now,
            boiler_efficiency=cfg.heat_source.effective_efficiency if gas_source else 0.9,
            gas_kwh_per_m3=cfg.gas_kwh_per_m3,
        )
        breakeven = Value(
            round(bcop, 2),
            None,
            Provenance.CALCULATED,
            Confidence.MEDIUM,
            note="Heat pump/airco COP above which electric heating is cheaper than the boiler",
        )
    else:
        breakeven = Value.unknown(None, "Needs gas and electricity price")

    # -- house heat loss (energy signature) ------------------------------------
    loss = _house_loss(data, profiles)
    known = cfg.known_heat_loss
    if known and known > 0:
        if loss.ua.is_known and loss.ua.value is not None:
            loss.ua.note = (loss.ua.note or "") + f"; user-provided value: {known:g} W/K"
        else:
            loss = HouseHeatLoss(
                Value(
                    round(known, 1),
                    "W/K",
                    Provenance.CONFIGURED,
                    Confidence.MEDIUM,
                    note="Provided by the user; replaced by the measured value once enough data exists",
                ),
                None,
                None,
                0,
                None,
            )
    season = season_estimate(loss, season_degree_days=data.season_degree_days, heat_cost_per_kwh=hc)

    known_savings = [r.financial_saving.value for r in recs if r.financial_saving.value is not None]
    savings = (
        Value(round(sum(known_savings), 2), "EUR/year", Provenance.ESTIMATED, Confidence.LOW)
        if known_savings
        else Value.unknown("EUR/year", "No recommendation with a quantified saving yet")
    )

    room_scores = [p.data_quality for p in profiles]
    if not data.rooms:
        issues.append(
            DataIssue(
                "no_rooms",
                "configuration",
                IssueSeverity.INFO,
                "No rooms configured yet: room analysis and the heating gas split are unavailable",
            )
        )
    quality = round(sum(room_scores) / len(room_scores), 1) if room_scores else None
    penalty = sum(10 for i in issues if i.severity == IssueSeverity.WARNING)
    if quality is not None:
        quality = max(0.0, quality - penalty)

    any_demand: bool | None = None
    demand_series = [r.heating_active for r in data.rooms if r.heating_active is not None]
    if demand_series:
        any_demand = any(
            (v := ts.value_at(data.now)) is True
            or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)
            for ts in demand_series
        )

    from .analytics.heating_limit import learn_heating_limit

    raw_days = _daily_gas_and_outdoor(data)
    day_context = _day_context(data)
    limit_fit = learn_heating_limit([(d, g, sum(o) / len(o)) for d, g, o in raw_days], day_context)
    dd_base = limit_fit.limit.value if limit_fit.limit.is_known else DD_BASE
    daily_rows = daily_gas_and_degree_days(data, dd_base)
    sav_pct, sav_gas, sav_cost = _measured_savings(data, gas_price_now, daily_rows)

    from .analytics.assessment import (
        annual_heating_gas,
        gas_per_degree_day,
        heat_cost_now,
        outdoor_mean,
    )

    outdoor_pairs = list(data.outdoor_hourly.numeric()) if data.outdoor_hourly is not None else []
    out_mean = outdoor_mean(outdoor_pairs, data.now)
    recent = [v for t, v in outdoor_pairs if data.now - t <= timedelta(hours=3)]
    out_now = (
        Value(round(recent[-1], 1), "°C", Provenance.MEASURED, Confidence.HIGH)
        if recent
        else Value.unknown("°C", "No outdoor value in the last 3 hours")
    )
    dd_week, dd_baseline = gas_per_degree_day(daily_rows, data.now.astimezone(data.tz).date())
    annual = (
        annual_heating_gas(
            loss.ua.value, data.season_degree_days, cfg.heat_source.effective_efficiency, 9.769
        )
        if gas_source
        else Value.unknown("m³", "Only for gas heating")
    )
    cost_now = heat_cost_now(loss.ua.value, out_now.value, hc)
    score_inputs = _score_inputs(
        data, profiles, recs, daily_rows, raw_days, limit_fit,
        # Physics only with a heat loss from outside the gas meter (energy
        # label, calculation). A value measured from the same gas use would
        # compare the house with itself and call it physics.
        ua=cfg.known_heat_loss if gas_source and cfg.known_heat_loss else None,
        efficiency=cfg.heat_source.effective_efficiency,
    )

    breakdown = _savings_breakdown(data, raw_days, limit_fit, score_inputs, savings)
    if breakdown is not None and breakdown.get("saved_m3") is not None:
        sav_pct, sav_gas, sav_cost = _savings_values(breakdown, gas_price_now)

    result = HomeResult(
        outdoor_mean_72h=out_mean,
        outdoor_now=out_now,
        gas_per_dd_week=dd_week,
        gas_per_dd_baseline=dd_baseline,
        heating_limit=limit_fit.limit,
        reference_candidate=_reference_candidate(data, raw_days),
        savings_breakdown=breakdown,
        daily_research=_daily_research(raw_days, day_context, limit_fit),
        heating_limit_details=limit_fit.as_dict(),
        score_inputs=score_inputs,
        annual_heating_gas=annual,
        heat_cost_now=cost_now,
        daily_rows=daily_rows,
        measured_savings_percent=sav_pct,
        measured_savings_gas=sav_gas,
        measured_savings_cost=sav_cost,
        generated_at=data.now,
        rooms=profiles,
        recommendations=recs,
        gas_today=gas_today,
        heating_gas_today=heating_gas_today,
        heating_cost_today=heating_cost_today,
        heating_cost_month=heating_cost_month,
        gas_cost_month=gas_cost_month,
        heat_cost_per_kwh=heat_cost,
        breakeven_cop=breakeven,
        house_heat_loss=loss.ua,
        season_cost=season,
        savings_potential=savings,
        data_quality=quality,
        issues=issues,
        any_heat_demand=any_demand,
        gas_breakdown=gas_breakdown,
    )
    result.new_room_days, result.new_house_days, rooms_log, house_log, _per_room_hour = _comfort_advice(
        data, profiles, gas_price_now, baseline_pool
    )
    result.benchmark = _benchmark(data, limit_fit) if gas_source else {"status": "not_gas"}
    if gas_source:
        from .analytics.use_week import since_against_model, week_against_model

        gas_days = [(d, g, sum(o) / len(o)) for d, g, o in raw_days]
        today = data.now.astimezone(data.tz).date()
        error = (data.reference or {}).get("validation_error_pct") or getattr(limit_fit, "validation_error_pct", None)
        result.use_week = week_against_model(
            gas_days,
            today,
            reference=data.reference,
            control_activated=data.control_activated,
            limit=limit_fit.limit.value if limit_fit.limit.is_known else DD_BASE,
            model_error_pct=error,
            house_changes=data.house_changes,
        )
        result.use_since = since_against_model(gas_days, data.compare_from, today, result.use_week, data.house_changes)
        from .analytics.difference import explain_difference

        result.difference = explain_difference(
            result.use_week, rooms_log, house_log, {r.room_id: r.name for r in data.rooms}
        )
        from .analytics.use_week import starts_against_before

        # outdoor mean per day for the starts of days before the week
        out_by_day = {d.isoformat(): round(sum(o) / len(o), 2) for d, _g, o in raw_days}
        house_with_outdoor = {
            iso: {**rec, "outdoor": out_by_day[iso]} for iso, rec in house_log.items() if iso in out_by_day
        }
        result.use_week["starts"] = starts_against_before(house_with_outdoor, result.use_week)
    else:
        result.use_week = {"status": "not_gas"}
        result.use_since = {"status": "not_gas"}
    return result


def _daily_research(raw_days, context, limit_fit) -> list[dict[str, Any]]:
    limit = limit_fit.limit.value if limit_fit.limit.is_known else DD_BASE
    kinds = getattr(limit_fit, "day_kinds", {}) or {}
    rows = []
    for d, g, outs in raw_days:
        mean = sum(outs) / len(outs)
        ctx = context.get(d)
        rows.append({
            "date": d.isoformat(),
            "gas_m3": round(g, 3),
            "outdoor_mean_c": round(mean, 2),
            "degree_days": round(max(0.0, limit - mean), 2),
            "degree_day_base_c": limit,
            "demand_hours": ctx.demand_hours if ctx else None,
            "demand_known_hours": ctx.known_hours if ctx else None,
            "day_kind": kinds.get(d),
        })
    return rows


def _savings_values(b: dict[str, Any], gas_price: float | None) -> tuple[Value, Value, Value]:
    """The saving sensors from the reference comparison: an estimate with a
    margin, or unknown (with the reason) when it must not be read as a saving."""
    if not b["valid"]:
        note = {
            "structural_change": f"Use changed for good on {b.get('structural_change')}: not counted as a saving",
            "comfort_lower": "Rooms were too cold more often: a lower use is not counted as a saving",
        }.get(b["note"], "Not valid")
        return Value.unknown("%", note), Value.unknown("m³", note), Value.unknown("EUR", note)
    note = f"Reference {b['reference_id']} vs. {b['days']} days since {b['since']}; estimate, not a proven cause"
    if b["note"] == "within_margin":
        note += "; the difference is within the margin"
    conf = Confidence.MEDIUM if b["days"] >= 28 else Confidence.LOW
    gas = Value(b["saved_m3"], "m³", Provenance.ESTIMATED, conf, low=b["saved_low"], high=b["saved_high"],
                samples=b["days"], note=note)
    pct = Value(b["saved_pct"], "%", Provenance.ESTIMATED, conf, samples=b["days"], note=note)
    cost = (
        Value(round(b["saved_m3"] * gas_price, 2), "EUR", Provenance.ESTIMATED, conf,
              low=round(b["saved_low"] * gas_price, 2) if b["saved_low"] is not None else None,
              high=round(b["saved_high"] * gas_price, 2) if b["saved_high"] is not None else None,
              samples=b["days"], note=note)
        if gas_price is not None else Value.unknown("EUR", "Missing price")
    )
    return pct, gas, cost


def _savings_breakdown(data: HomeData, raw_days, limit_fit, score_inputs, predicted) -> dict[str, Any] | None:
    """The four kinds of numbers, kept apart: measured use, expected use (the
    reference model), estimated realised saving (with a margin), and the
    predicted future saving (the advice)."""
    from .analytics.savings import savings_breakdown

    ref = data.reference
    if not ref:
        return None
    until = ref.get("period_until") or ref.get("until")
    since = date.fromisoformat(until) + timedelta(days=1) if until else None
    if data.control_activated is not None and (since is None or data.control_activated > since):
        since = data.control_activated
    if since is None:
        return None
    change = getattr(limit_fit, "change", None)
    out = savings_breakdown(
        [(d, g, sum(o) / len(o)) for d, g, o in raw_days], ref, since=since,
        comfort_cold_share=getattr(score_inputs, "comfort_cold_share", None),
        change_on=change.on if change is not None else None,
    )
    out["predicted"] = predicted.as_dict() if predicted is not None else None
    return out


def _day_context(data: HomeData):
    """Per local day: hours with heat demand, and hours in which demand was known."""
    from .analytics.heating_limit import DayContext

    out: dict[date, DayContext] = {}
    for h in data.demand_known_hours:
        ctx = out.setdefault(h.astimezone(data.tz).date(), DayContext(0.0, 0.0))
        ctx.known_hours += 1
        if h in data.heating_hours:
            ctx.demand_hours += 1
    return out


def _reference_candidate(data: HomeData, raw_days) -> dict[str, Any] | None:
    """The house's gas model from before automatic control was switched on.

    Frozen once learned, so the reference does not move along with the
    savings the control itself makes.
    """
    from .analytics.heating_limit import learn_heating_limit

    if data.reference_from is not None:
        # a deliberate new reference: the days since then (control may have
        # been active; that is recorded with the model)
        period = [(d, g, sum(o) / len(o)) for d, g, o in raw_days if d >= data.reference_from]
        control_during = data.control_activated is not None
    elif data.control_activated is not None:
        period = [(d, g, sum(o) / len(o)) for d, g, o in raw_days if d < data.control_activated]
        control_during = False
    else:
        return None
    before = period
    context = _day_context(data)
    fit = learn_heating_limit(before, context)
    if not fit.limit.is_known or not fit.m3_per_degree_day:
        return None
    if fit.validation_error_pct is None or fit.validation_error_pct > 35:
        # Only freeze a model that predicts days it has not seen: otherwise
        # use was still changing (heating switched on late, rooms added) and
        # a frozen reference would be wrong for good.
        return None
    demand = [c.demand_hours for d, _, _ in before if (c := context.get(d)) is not None and c.known_hours >= 20]
    return {
        "limit": fit.limit.value,
        "limit_low": fit.limit.low,
        "limit_high": fit.limit.high,
        "base": fit.base_m3_per_day,
        "slope": fit.m3_per_degree_day,
        "r_squared": fit.r_squared,
        "rmse_m3_per_day": fit.rmse,
        "days": fit.days,
        "excluded_days": fit.excluded_days,
        "from": min(d for d, _, _ in before).isoformat(),
        "until": max(d for d, _, _ in before).isoformat(),
        "period_from": min(d for d, _, _ in before).isoformat(),
        "period_until": max(d for d, _, _ in before).isoformat(),
        "validation_error_pct": fit.validation_error_pct,
        "confidence": fit.limit.confidence.value,
        "heating_behaviour": {
            "control_active_during_period": control_during,
            "demand_hours_per_day": round(sum(demand) / len(demand), 1) if demand else None,
        },
        "comfort": {
            "min_comfort_temperature": data.comfort.min_comfort_temperature,
        },
    }


def _score_inputs(data, profiles, recs, daily_rows, raw_days, limit_fit, *, ua, efficiency):
    """Measurements for the heating score: use, waste and comfort."""
    from .analytics.score import ScoreInputs, use_comparison

    out = ScoreInputs()
    today = data.now.astimezone(data.tz).date()
    lim = getattr(limit_fit, "limit", None)
    cmp = use_comparison(
        daily_rows, today, ua=ua, efficiency=efficiency, base_load=limit_fit.base_m3_per_day,
        raw_days=[(d, g, sum(o) / len(o)) for d, g, o in raw_days], reference=data.reference,
        limit=(lim.low, lim.value, lim.high) if lim is not None and lim.is_known and lim.low is not None else None,
        limit_status=getattr(limit_fit, "status", None), efficiency_configured=bool(data.config.heat_source.efficiency),
    )
    ratio, ref, week, expected = cmp.ratio, cmp.kind, cmp.week, cmp.expected
    change = getattr(limit_fit, "change", None)
    ref_until = (data.reference or {}).get("until") if ref == "reference" else None
    changed_since_reference = change is not None and ref != "physics" and (
        ref == "own_history" or (ref_until is not None and change.on.isoformat() > ref_until)
    )
    if ratio is not None and changed_since_reference:
        # Gas use changed for good after the period the comparison is based
        # on (schedules, rooms, installation...). Comparing across that
        # change would call it a saving or waste; it is neither by itself.
        out.use_week, out.use_expected = week, expected
        out.set_missing("use", "structural_change")
    elif ratio is not None:
        out.use_ratio, out.use_reference = round(ratio, 3), ref
        out.use_low, out.use_high = round(cmp.low, 3), round(cmp.high, 3)
        out.use_tolerance, out.use_base_temperature = cmp.tolerance, cmp.base_temperature
        out.use_status, out.use_status_reason = cmp.status.value, cmp.reason
        out.set_quality("use", _use_quality(ref, limit_fit, daily_rows, today))
        if cmp.status != "validated":
            # Shown with its band, but not scored: the model under it is not
            # validated (audit HO-A-001/006).
            out.set_missing("use", "model_provisional")
    elif not daily_rows:
        out.set_missing("use", "no_gas_or_outdoor")
    elif week is None:
        out.set_missing("use", "too_few_heating_days")
    else:
        out.set_missing("use", "no_reference")
    out.use_week, out.use_expected = week, expected

    # Signs of possible waste, in room-hours (audit HO-A-012/013): per room,
    # time it asked for heat with a window or door open, and heat requests
    # that did not warm it, capped at that room's own demand; against the
    # room-hours with a heat request. Both sides count rooms, so two rooms
    # heating at once count twice on both sides. Signs, not measured lost
    # energy. Heat from a radiator without thermostat head stays in the house
    # and is shown separately, not counted as waste.
    if data.rooms:
        demand_h = signs_h = 0.0
        any_known = False
        for room, p in zip(data.rooms, profiles, strict=False):
            days = max(1.0, (room.window_end - room.window_start).total_seconds() / 86400.0)
            if not p.heating_hours_per_day.is_known or p.heating_hours_per_day.value is None:
                continue
            any_known = True
            demand_h += p.heating_hours_per_day.value
            room_signs = 0.0
            if p.window_open_heating_minutes.value is not None:
                room_signs += p.window_open_heating_minutes.value / 60.0 / days
            room_signs += sum(float(i.get("hours") or 0.0) for i in p.ineffective_heating) / days
            signs_h += min(room_signs, p.heating_hours_per_day.value)
        ws = min(r.window_start for r in data.rooms)
        we = max(r.window_end for r in data.rooms)
        known = sum(1 for h in data.demand_known_hours if ws <= h < we)
        if any_known and demand_h >= 0.5:
            out.heat_hours_per_day = round(demand_h, 1)
            out.waste_hours_per_day = round(signs_h, 1)
            out.waste_share = round(min(1.0, signs_h / demand_h), 3)
            # quality: share of the window in which heat demand was known
            out.set_quality("waste", known / max(1.0, (we - ws).total_seconds() / 3600.0))
        else:
            out.set_missing("waste", "no_heat_demand" if not known else "no_heating_hours")
    else:
        out.set_missing("waste", "no_rooms")
    bypass = sum(float(r.evidence.get("hours_per_day") or 0.0) for r in recs if r.code == "uncontrolled_overheating")
    out.bypass_hours_per_day = round(bypass, 1) if bypass else None

    # Only too cold counts here: too warm because of another radiator is
    # shown as bypass heat, and too warm by choice is the occupant's choice.
    devs = [max(0.0, -p.setpoint_deviation.value) for p in profiles if p.setpoint_deviation.is_known]
    if devs:
        out.comfort_deviation = round(sum(devs) / len(devs), 2)

    # Comfort hours: the room was set to at least the minimum comfort
    # temperature; too cold: more than 1 °C below what was set.
    comfort_h = cold_h = 0
    min_comfort = data.comfort.min_comfort_temperature
    for room in data.rooms:
        if room.setpoint is None or room.temperature is None:
            continue
        t = room.window_start
        prev_sp: float | None = None
        warmup_until = t
        while t < room.window_end:
            sp, temp = room.setpoint.value_at(t), room.temperature.value_at(t)
            if isinstance(sp, (int, float)) and prev_sp is not None and sp > prev_sp + 0.5:
                # the setpoint just went up (preheating starts): the first
                # two hours are warming up, not "too cold"
                warmup_until = t + timedelta(hours=2)
            if isinstance(sp, (int, float)):
                prev_sp = sp
            if (
                t >= warmup_until
                and isinstance(sp, (int, float))
                and isinstance(temp, (int, float))
                and sp >= min_comfort
            ):
                comfort_h += 1
                if temp < sp - 1.0:
                    cold_h += 1
            t += timedelta(hours=1)
    if comfort_h >= 24:
        out.comfort_hours = comfort_h
        out.comfort_cold_share = round(cold_h / comfort_h, 3)
    if out.comfort_deviation is not None or out.comfort_cold_share is not None:
        # a week of comfort hours (all rooms together) is full quality
        out.set_quality("comfort", (out.comfort_hours or 24) / 168.0)
    else:
        out.set_missing("comfort", "too_few_comfort_hours")
    out.set_missing("installation", "no_boiler_power")  # replaced when boiler data is added
    return out


def _use_quality(ref, limit_fit, daily_rows, today) -> float:
    """Data quality of the use part: kind of reference, days, validation."""
    from .analytics.score import USE_REFERENCE_QUALITY

    q = USE_REFERENCE_QUALITY.get(ref or "", 0.5)
    week = [r for r in daily_rows if r[0] >= today - timedelta(days=7) and r[2] >= 1.0]
    q *= min(1.0, len(week) / 7.0)
    err = getattr(limit_fit, "validation_error_pct", None)
    if ref != "physics" and err is not None and err > 35:
        q *= 0.6  # the house's own model does not predict new days well
    return q


#: Base temperature of degree days when the house's own heating limit is not known yet.
DD_BASE = 18.0


def daily_gas_and_degree_days(data: HomeData, base: float = DD_BASE) -> list[tuple[date, float, float]]:
    """(local day, gas m³, heating degree days above ``base``) for complete past days."""
    from .analytics.savings import degree_days

    return [(day, gas, degree_days(outs, base)) for day, gas, outs in _daily_gas_and_outdoor(data)]


def _daily_gas_and_outdoor(data: HomeData) -> list[tuple[date, float, list[float]]]:
    """(local day, gas m³, hourly outdoor means) for complete past days."""
    gas_by_day: dict[date, list[float]] = {}
    for t, v in data.gas_hourly:
        gas_by_day.setdefault(t.astimezone(data.tz).date(), []).append(v)
    out_by_day: dict[date, list[float]] = {}
    if data.outdoor_hourly is not None:
        for t, v in data.outdoor_hourly.numeric():
            out_by_day.setdefault(t.astimezone(data.tz).date(), []).append(v)
    today = data.now.astimezone(data.tz).date()
    rows = []
    for day, gas in sorted(gas_by_day.items()):
        outs = out_by_day.get(day, [])
        if day >= today or len(gas) < 23 or len(outs) < 20:
            continue
        rows.append((day, sum(gas), outs))
    return rows


def _measured_savings(
    data: HomeData, gas_price: float | None, daily_rows: list[tuple[date, float, float]]
) -> tuple[Value, Value, Value]:
    from .analytics.savings import measured_savings

    if data.control_activated is None:
        note = "Automatic control has not been switched to active yet"
        return Value.unknown("%", note), Value.unknown("m³", note), Value.unknown("EUR", note)
    if not data.gas_hourly or data.outdoor_hourly is None:
        note = "Needs gas meter statistics and an outdoor sensor"
        return Value.unknown("%", note), Value.unknown("m³", note), Value.unknown("EUR", note)
    res = measured_savings(daily_rows, data.control_activated)
    cost = Value.unknown("EUR", res.gas.note or "Missing price")
    if res.gas.value is not None and gas_price is not None:
        g = res.gas
        cost = Value(
            round(g.value * gas_price, 2), "EUR", g.provenance, g.confidence,
            low=round(g.low * gas_price, 2) if g.low is not None else None,
            high=round(g.high * gas_price, 2) if g.high is not None else None,
            samples=g.samples, note=g.note,
        )
    return res.percent, res.gas, cost


def _dynamic_cost(
    split: GasSplit, hourly: list[tuple[datetime, float]], price: TimeSeries
) -> Value:
    """Heating cost with an hourly varying tariff.

    The heating share of each hour is not known individually, so the heating
    fraction of the period is applied to the period's actual (hourly priced)
    gas cost.
    """
    if split.heating.value is None or split.total <= 0:
        return Value.unknown("EUR", "Missing gas data")
    total_cost, missing = cost_of_intervals(
        [(t, t + timedelta(hours=1), v) for t, v in hourly], price
    )
    if total_cost is None:
        return Value.unknown("EUR", "Missing price data")
    frac = split.heating.value / split.total
    conf = Confidence.LOW if missing else split.heating.confidence
    low = split.heating.low / split.total * total_cost if split.heating.low is not None else None
    high = split.heating.high / split.total * total_cost if split.heating.high is not None else None
    return Value(
        round(frac * total_cost, 2),
        "EUR",
        Provenance.ESTIMATED,
        conf,
        low=round(low, 2) if low is not None else None,
        high=round(high, 2) if high is not None else None,
        note=f"Dynamic tariff; {missing} hours without price" if missing else "Dynamic tariff",
    )


def _house_loss(data: HomeData, profiles: list[RoomThermalProfile]) -> HouseHeatLoss:
    cfg = data.config
    if cfg.heat_source.type not in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID) or not data.gas_hourly:
        return estimate_house_heat_loss([])
    if data.outdoor_hourly is None:
        return estimate_house_heat_loss([])
    eff = cfg.heat_source.effective_efficiency
    # daily (local) aggregation
    gas_by_day: dict[date, list[tuple[datetime, float]]] = {}
    for t, v in data.gas_hourly:
        gas_by_day.setdefault(t.astimezone(data.tz).date(), []).append((t, v))
    out_by_day: dict[date, list[float]] = {}
    for t, v in data.outdoor_hourly.numeric():
        out_by_day.setdefault(t.astimezone(data.tz).date(), []).append(v)
    indoor_by_day: dict[date, list[float]] = {}
    for room in data.rooms:
        if room.hourly_temperature is None:
            continue
        for t, v in room.hourly_temperature.numeric():
            indoor_by_day.setdefault(t.astimezone(data.tz).date(), []).append(v)
    baseline_pool = [
        v for t, v in data.gas_hourly if t in data.demand_known_hours and t not in data.heating_hours
    ]
    today = data.now.astimezone(data.tz).date()
    daily: list[tuple[date, float, float]] = []
    for day, hours in gas_by_day.items():
        if day >= today or len(hours) < 23:
            continue
        if len(out_by_day.get(day, [])) < 20 or len(indoor_by_day.get(day, [])) < 20:
            continue
        split = split_gas_heating(
            hours,
            data.heating_hours,
            baseline_hours=baseline_pool or None,
            known_hours=data.demand_known_hours,
        )
        if split.heating.value is None:
            continue
        q = split.heating.value * cfg.gas_kwh_per_m3 * eff
        dt = sum(indoor_by_day[day]) / len(indoor_by_day[day]) - sum(out_by_day[day]) / len(out_by_day[day])
        daily.append((day, q, dt))
    result = estimate_house_heat_loss(daily)
    if result.ua.is_known:
        result.ua.note = (result.ua.note or "") + (
            "; indoor = mean of configured rooms; uses configured boiler efficiency"
        )
    return result


def _comfort_advice(data: HomeData, profiles, gas_price_now, baseline_pool):
    """Daily log records of this run, and the comfort advice per room.

    The records of complete days in the recorder window are returned for the
    integration to store; the advice uses the stored log merged with them.
    """
    from .analytics import comfort_advice as ca
    from .models.config import HeatSourceType
    from .validation.quality import clean_temperature_series

    tz = data.tz
    today = data.now.astimezone(tz).date()
    day_start = local_day_start(data.now, tz)
    outdoor_by_day: dict[date, float] = {}
    if data.outdoor_hourly is not None:
        by_day: dict[date, list[float]] = {}
        for t, v in data.outdoor_hourly.numeric():
            by_day.setdefault(t.astimezone(tz).date(), []).append(v)
        outdoor_by_day = {d: sum(v) / len(v) for d, v in by_day.items() if len(v) >= 20}

    new_rooms: dict[str, dict[str, dict[str, float]]] = {}
    for room in data.rooms:
        clean, report = clean_temperature_series(
            room.temperature,
            window_start=room.window_start,
            window_end=room.window_end,
            max_rate_per_hour=room.max_plausible_rate,
            humidity=room.humidity,
        )
        days = ca.local_days(room.window_start, min(room.window_end, day_start), tz)
        new_rooms[room.room_id] = ca.daily_room_records(
            clean, room.heating_active, outdoor_by_day, days, excluded=report.is_excluded
        )

    gas_fired = data.config.heat_source.type in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID)
    new_house: dict[str, dict[str, float]] = {}
    if gas_fired:
        hours_by_day: dict[date, list[tuple[datetime, float]]] = {}
        for t, v in data.gas_hourly:
            hours_by_day.setdefault(t.astimezone(tz).date(), []).append((t, v))
        for day, hours in hours_by_day.items():
            if day >= today or len(hours) < 23:
                continue
            if sum(1 for t, _ in hours if t in data.demand_known_hours) < 23:
                continue  # heat demand not known all day: no split
            split = split_gas_heating(
                hours, data.heating_hours, baseline_hours=baseline_pool or None, known_hours=data.demand_known_hours
            )
            if split.heating.value is not None:
                total = sum(v for _, v in hours)
                new_house[day.isoformat()] = {
                    "gas": round(split.heating.value, 3),
                    "other": round(max(0.0, total - split.heating.value), 3),  # hot water, cooking
                }

    rooms_log = {
        rid: ca.merge_records(data.room_days.get(rid, {}), recs, today) for rid, recs in new_rooms.items()
    }
    house_log = ca.merge_records(data.house_days, new_house, today)
    per_hour = ca.gas_per_room_hour(rooms_log, house_log) if gas_fired else None
    for p in profiles:
        p.comfort_advice = ca.comfort_advice(
            rooms_log.get(p.room_id, {}),
            ca.room_type_for(p.name),
            main_comfort=data.main_comfort,
            gas_m3_per_room_hour=per_hour,
            gas_price=gas_price_now,
        )
    return new_rooms, new_house, rooms_log, house_log, per_hour


def _dynamic_total(hourly: list[tuple[datetime, float]], price: TimeSeries) -> Value:
    """All gas of the period priced per hour with a varying tariff."""
    total_cost, missing = cost_of_intervals([(t, t + timedelta(hours=1), v) for t, v in hourly], price)
    if total_cost is None:
        return Value.unknown("EUR", "Missing price data")
    return Value(
        round(total_cost, 2), "EUR", Provenance.CALCULATED, Confidence.LOW if missing else Confidence.HIGH,
        note="All gas use incl. hot water and cooking; dynamic tariff"
        + (f"; {missing} hours without price" if missing else ""),
    )


def _gas_breakdown(
    split: GasSplit,
    hourly: list[tuple[datetime, float]],
    data: HomeData,
    month_start: datetime,
    price_now: float | None,
    total_cost: Value,
    heating_cost: Value,
) -> dict[str, Any]:
    """This month's gas split, every number traceable (docs/CALCULATIONS.md "Gas and cost breakdown").

    * total: the gas meter's hourly statistics since local midnight on the
      1st (plus today's not yet aggregated readings);
    * heating: per hour with heat demand, gas above the median of hours
      without demand (``split_gas_heating``), with its band;
    * other: total minus heating: hot water, cooking and anything not
      assigned. Hot water and cooking cannot be told apart with one gas
      meter, so no separate hot-water gas is given (``dhw_m3`` None);
    * cost: total and heating at the tariff used; other = total − heating.
      Burner time is *not* turned into gas: that would need the burner's
      gas rate, which differs between heating and hot water.
    """
    local = month_start.astimezone(data.tz)
    hours = max(1, int((data.now - month_start).total_seconds() // 3600))
    known = len({t for t, _ in hourly} & data.demand_known_hours)
    h = split.heating
    other = round(split.total - h.value, 3) if h.value is not None else None
    if isinstance(data.gas_price, TimeSeries):
        price = {"value": price_now, "source": "entity_hourly"}
    elif price_now is not None:
        price = {"value": price_now, "source": "fixed" if data.config.gas_price_entity is None else "entity_now"}
    else:
        price = {"value": None, "source": None}
    other_cost = (
        round(total_cost.value - heating_cost.value, 2)
        if total_cost.value is not None and heating_cost.value is not None else None
    )
    return {
        "period": {"start": local.isoformat(), "end": data.now.astimezone(data.tz).isoformat(),
                   "timezone": str(data.tz)},
        "hours_in_period": hours,
        "hours_with_gas_data": len(hourly),
        "demand_known_share": round(known / len(hourly), 3) if hourly else None,
        "total_m3": round(split.total, 3) if hourly else None,
        "heating_m3": h.as_dict(),
        "dhw_m3": None,
        "dhw_reason": "not_separable_from_cooking",
        "other_m3": other,
        "baseline_m3_per_hour": round(split.baseline_per_hour, 4) if split.baseline_per_hour is not None else None,
        "heating_hours": split.heating_hours,
        "other_hours": split.other_hours,
        "price": price,
        "cost": {"total": total_cost.as_dict(), "heating": heating_cost.as_dict(), "other": other_cost},
        "method": "baseline_split",
    }



def _benchmark(data: HomeData, limit_fit) -> dict[str, Any]:
    """This home in a normal year next to the CBS average of the chosen profile."""
    from .analytics.benchmark import compare_with_households

    now_model = (
        {"base": limit_fit.base_m3_per_day, "slope": limit_fit.m3_per_degree_day, "limit": limit_fit.limit.value}
        if limit_fit.limit.is_known and limit_fit.m3_per_degree_day
        else None
    )
    ref = data.reference or {}
    before_model = (
        {"base": ref.get("base"), "slope": ref.get("slope"), "limit": ref.get("limit")}
        if ref.get("slope") is not None
        else None
    )
    out = compare_with_households(
        data.config.building.comparison_profile,
        now_model=now_model,
        before_model=before_model,
        season_degree_days_18=data.season_degree_days,
        confidence=limit_fit.limit.confidence.value if limit_fit.limit.is_known else None,
    )
    if now_model:
        out["model_days"] = limit_fit.days
        out["validation_error_pct"] = limit_fit.validation_error_pct
    return out
