"""The one boiler analysis used by the boiler page *and* the heating score.

Before 0.18.0-beta.2 the boiler page (``websocket.py``) and the score
(``coordinator.py``) each fetched data and computed runs in their own way,
with different water handling and different thresholds; the same day could
give two answers (audit HO-A-084). Now both call :func:`analyze`, with the
same inputs, so the same window gives the same result.

What it does, in order:

1. **Detect** burner and pump activity (``burner.py``): from a direct burner
   signal (confirmed) or from the electrical power (estimated).
2. **Measure** heat demand: per room, then merged for the installation
   (``intervals.py``), and the water use (``water.py``).
3. **Classify** every minute of burner time into exactly one class:
   space heating, hot water (likely), hot water possible (water flowed
   while a room also asked heat: a combi boiler then often interrupts
   heating for the tap, but cold water also flows), keep-warm (short burns
   without demand or water), or unassigned. The classes add up to the
   burner time, so nothing is counted twice or negative.
4. **Check** the detection: coverage, power levels, the threshold position,
   and the hour-by-hour agreement with the gas meter. This gives the
   *reliability* (high / medium / low / insufficient).
5. **Judge** short cycling only on reliable detection (``assess_cycling``).

The analysis observes; it never changes anything on the boiler.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from . import intervals as iv
from .boiler import CycleReport, assess_cycling, energy_kwh, running_periods
from .burner import (
    Detection,
    DetectionParams,
    GasCheck,
    PowerLevels,
    best_threshold_by_gas,
    detect_power,
    detect_signal,
    gas_consistency,
    power_levels,
)
from .water import WaterKind, WaterUsage, water_usage

#: A burn without heat demand or water use up to this long is keep-warm
#: (comfort mode of a combi boiler); longer is unassigned.
KEEP_WARM_MAX = timedelta(minutes=10)
#: Reliability levels and the score (0-1) at which they start.
RELIABILITY_LEVELS = (("high", 0.75), ("medium", 0.5), ("low", 0.3))
#: Share of the active time near the burner threshold above which the
#: threshold is taken to lie inside a steady power level.
NEAR_THRESHOLD_MAX = 0.15


@dataclass(slots=True)
class BoilerInputs:
    start: datetime
    end: datetime
    params: DetectionParams = field(default_factory=DetectionParams)
    power: list[tuple[datetime, Any]] | None = None
    burner_signal: list[tuple[datetime, Any]] | None = None
    dhw_signal: list[tuple[datetime, Any]] | None = None
    #: per room: samples of its heat demand (% or on/off)
    demand: dict[str, list[tuple[datetime, Any]]] | None = None
    water: list[tuple[datetime, Any]] | None = None
    water_kind: WaterKind = WaterKind.UNKNOWN
    water_kind_source: str = "unclear"
    gas: list[tuple[datetime, Any]] | None = None
    applicable: bool = True
    sensors: dict[str, Any] = field(default_factory=dict)
    electricity_price: float | None = None
    #: From the rating plate (gross calorific value, "bovenwaarde"): the
    #: burner's minimum input for heating and its maximum input (hot water
    #: is usually the highest). Optional; they bound the possible gas rate.
    min_input_kw: float | None = None
    max_input_kw: float | None = None
    gas_kwh_per_m3: float = 9.769

    @property
    def rate_range(self) -> tuple[float, float] | None:
        """Possible gas rate (m³/h), with 15 % margin below and 10 % above (meter delay, gas quality)."""
        if not self.min_input_kw or not self.max_input_kw or not self.gas_kwh_per_m3:
            return None
        return (self.min_input_kw / self.gas_kwh_per_m3 * 0.85, self.max_input_kw / self.gas_kwh_per_m3 * 1.1)


@dataclass(slots=True)
class BoilerAnalysis:
    inputs: BoilerInputs
    detection: Detection
    levels: PowerLevels | None
    gas_check: GasCheck | None
    water: WaterUsage | None
    cycle: CycleReport
    classes: dict[str, float]
    basis: str  # burner / activity / none
    dhw_status: str  # measured / estimated / possible_only / unknown
    dhw_reason: str | None
    demand_installation: list[iv.Period] | None
    room_hours: float | None
    reliability: str
    reliability_score: float
    reliability_reasons: list[str]
    suggestion: dict[str, Any] | None
    kwh: float | None
    load: dict[str, Any] | None = None

    # ---------------------------------------------------------------- derived

    @property
    def burner_runs(self) -> list[iv.Period]:
        return self.detection.burner

    def _durations(self) -> list[float]:
        return [(e - s).total_seconds() / 60 for s, e in self.detection.burner]

    def as_dict(self) -> dict[str, Any]:
        det, inp = self.detection, self.inputs
        d = self._durations()
        rests = [
            (b[0] - a[1]).total_seconds() / 60
            for a, b in zip(det.burner, det.burner[1:], strict=False) if b[0] > a[1]
        ]
        pump_total = iv.total(det.active) if det.method == "indirect" else None
        hours = (inp.end - inp.start).total_seconds() / 3600
        direct = det.method == "direct"
        return {
            "period": {"start": inp.start.isoformat(), "end": inp.end.isoformat(), "hours": round(hours, 2)},
            "applicable": inp.applicable,
            "sensors": inp.sensors,
            "method": det.method,
            "estimated": det.method == "indirect",
            "basis": self.basis,
            "coverage": {
                "power": round(det.coverage, 3) if det.method != "none" else None,
                "measured_hours": round(det.measured.total_seconds() / 3600, 2) if det.method != "none" else None,
                "water": self.water.as_dict()["coverage"] if self.water is not None else None,
                "demand_rooms": len(inp.demand or {}),
            },
            "detection": {
                "params": det.params.as_dict() if det.params else None,
                "raw_crossings": det.raw_crossings,
                "rejected_blips": det.rejected_blips,
                "bridged_dips": det.bridged_dips,
                "near_threshold_share": det.near_threshold_share,
                "fluctuating": det.fluctuating,
            },
            "starts": {
                "raw": det.raw_crossings if det.burner_known else None,
                "estimated": det.starts if det.burner_known and not direct else None,
                "confirmed": det.starts if direct else None,
                "activity": len(det.active) if det.method == "indirect" else None,
            },
            "burner": {
                "hours": round(sum(d) / 60, 2) if det.burner_known else None,
                "median_minutes": round(statistics.median(d), 1) if d else None,
                "mean_minutes": round(statistics.mean(d), 1) if d else None,
                "short_runs": sum(1 for x in d if x < 10) if det.burner_known else None,
                "median_rest_minutes": round(statistics.median(rests), 1) if rests else None,
            },
            "pump": {
                "active_hours": round(pump_total.total_seconds() / 3600, 2) if pump_total is not None else None,
                "pump_only_hours": round(iv.total(det.pump_only).total_seconds() / 3600, 2)
                if det.burner_known and det.method == "indirect" else None,
            },
            "demand": {
                "clock_hours": round(hours, 2),
                "installation_hours": round(iv.total(self.demand_installation).total_seconds() / 3600, 2)
                if self.demand_installation is not None else None,
                "room_hours": round(self.room_hours, 2) if self.room_hours is not None else None,
            },
            "activity": {k: round(v, 1) for k, v in self.classes.items()},
            # For the panel's 24-hour timeline: periods as minutes from the
            # window start (burner, and pump running without burner).
            "timeline": {
                "burner": [[round((ps - inp.start).total_seconds() / 60, 1), round((pe - inp.start).total_seconds() / 60, 1)]
                           for ps, pe in det.burner[:2000]] if det.burner_known else None,
                "pump_only": [[round((ps - inp.start).total_seconds() / 60, 1), round((pe - inp.start).total_seconds() / 60, 1)]
                              for ps, pe in det.pump_only[:2000]] if det.burner_known else None,
            },
            "dhw": {"status": self.dhw_status, "reason": self.dhw_reason,
                    "minutes": self.classes.get("dhw_likely"), "possible_minutes": self.classes.get("dhw_possible")},
            "water": self.water.as_dict() if self.water is not None else None,
            "water_kind_source": inp.water_kind_source,
            "levels": self.levels.as_dict() if self.levels is not None else None,
            "gas_check": self.gas_check.as_dict() if self.gas_check is not None else None,
            "suggestion": self.suggestion,
            "cycling": self.cycle.as_dict(),
            "reliability": {"level": self.reliability, "score": round(self.reliability_score, 2),
                            "reasons": self.reliability_reasons},
            "kwh": self.kwh,
            "load": self.load,
            "rating": {"min_input_kw": inp.min_input_kw, "max_input_kw": inp.max_input_kw,
                       "gas_kwh_per_m3": inp.gas_kwh_per_m3,
                       "rate_range_m3_h": [round(x, 2) for x in inp.rate_range] if inp.rate_range else None},
            "cost": round(self.kwh * inp.electricity_price, 2)
            if self.kwh is not None and inp.electricity_price is not None else None,
        }


def _demand_periods(samples: list[tuple[datetime, Any]], start: datetime, end: datetime) -> tuple[list, timedelta]:
    """(demand periods, time with a valid demand value) for one room."""
    known = timedelta()
    pts = sorted(samples)
    for (t, v), nxt in zip(pts, [*pts[1:], (end, None)], strict=False):
        a, b = max(t, start), min(nxt[0], end)
        if b > a and isinstance(v, (int, float)):  # bool is an int too
            known += b - a
    return iv.clip(running_periods(pts, 0.0, end), start, end), known


def _reliability(det: Detection, levels: PowerLevels | None, gas: GasCheck | None) -> tuple[str, float, list[str]]:
    reasons: list[str] = []
    if det.method == "none":
        return "insufficient", 0.0, ["no_boiler_data"]
    if det.coverage < 0.5:
        return "insufficient", 0.0, ["low_coverage"]
    if det.method == "direct":
        score = 0.9
        reasons.append("direct_signal")
    elif not det.burner_known:
        score = 0.35
        reasons.append("no_burner_threshold")
    else:
        score = 0.6
        if det.near_threshold_share is not None and det.near_threshold_share > NEAR_THRESHOLD_MAX:
            score = min(score, 0.3)
            reasons.append("threshold_in_steady_band")
        if det.fluctuating:
            score -= 0.1
            reasons.append("fluctuating_power")
        if levels is not None and levels.levels and not levels.separable:
            score = min(score, 0.45)
            reasons.append("levels_not_separable")
        if gas is not None:
            if gas.verdict == "consistent" and "threshold_in_steady_band" in reasons:
                # When pump time and burner time rise and fall together, gas
                # fits either: it cannot confirm a threshold inside the pump band.
                reasons.append("gas_not_decisive")
            elif gas.verdict == "consistent":
                score = min(0.8, score + 0.2)
                reasons.append("gas_confirms")
            elif gas.verdict == "doubtful":
                score = min(score, 0.45)
                reasons.append("gas_doubtful")
            elif gas.verdict == "inconsistent":
                score = min(score, 0.25)
                reasons.append("rate_below_minimum" if gas.rate_out_of_range == "below"
                               else "rate_above_maximum" if gas.rate_out_of_range == "above" else "gas_contradicts")
    if det.coverage < 0.9:
        score -= 0.1
        reasons.append("partial_coverage")
    score = max(0.0, min(1.0, score))
    level = next((name for name, lim in RELIABILITY_LEVELS if score >= lim), "insufficient")
    return level, score, reasons


def analyze(inp: BoilerInputs) -> BoilerAnalysis:
    start, end = inp.start, inp.end
    # 1. detection
    levels = None
    if inp.burner_signal:
        det = detect_signal(inp.burner_signal, start, end)
        if det.coverage < 0.5 and inp.power:
            det = detect_power(inp.power, inp.params, start, end)  # signal mostly missing: fall back
    elif inp.power:
        det = detect_power(inp.power, inp.params, start, end)
    else:
        det = _no_detection(start, end)
    if inp.power:
        levels = power_levels(inp.power, start, end)
    gas_check = (
        gas_consistency(det.burner, inp.gas, start, end, inp.rate_range) if inp.gas and det.burner_known else None
    )

    # 2. demand and water
    demand_inst: list[iv.Period] | None = None
    room_hours: float | None = None
    if inp.demand:
        per_room = {}
        known_any = False
        for rid, samples in inp.demand.items():
            periods, known = _demand_periods(samples, start, end)
            per_room[rid] = periods
            known_any = known_any or known > timedelta()
        if known_any:
            demand_inst = iv.merge(p for ps in per_room.values() for p in ps)
            room_hours = sum(iv.total(ps).total_seconds() for ps in per_room.values()) / 3600
    water = water_usage(inp.water, inp.water_kind, start, end) if inp.water is not None else None
    if water is not None and inp.water_kind == WaterKind.UNKNOWN:
        water.issues["unknown_kind"] = 1

    # 3. classes of burner (or activity) time
    if det.burner_known:
        basis, base = "burner", det.burner
    elif det.active:
        basis, base = "activity", det.active
    else:
        basis, base = ("none" if det.method == "none" else "burner"), []
    classes: dict[str, float] = {}
    m = lambda ps: iv.minutes(iv.total(ps))  # noqa: E731
    dhw_status, dhw_reason = "unknown", None
    dhw_sig_ok = False
    if inp.dhw_signal:
        sig = detect_signal(inp.dhw_signal, start, end)
        dhw_sig_ok = sig.coverage >= 0.5
    if dhw_sig_ok:
        dhw_p = sig.burner
        classes["dhw_likely"] = m(iv.intersect(base, dhw_p))
        rest = iv.subtract(base, dhw_p)
        dhw_status = "measured"
        classes["dhw_possible"] = 0.0
    elif water is not None and water.known:
        w = water.periods
        if water.covered < water.window:
            # burner time without any water reading: cannot be classified
            classes["insufficient_data"] = m(iv.subtract(base, water.covered_periods))
            base = iv.intersect(base, water.covered_periods)
            dhw_reason = "partial_water_data"
        with_w = iv.intersect(base, w)
        if demand_inst is not None:
            classes["dhw_likely"] = m(iv.subtract(with_w, demand_inst))
            classes["dhw_possible"] = m(iv.intersect(with_w, demand_inst))
            dhw_status = "estimated"
        else:
            classes["dhw_likely"] = 0.0
            classes["dhw_possible"] = m(with_w)
            dhw_status, dhw_reason = "possible_only", "no_heat_demand_data"
        if water.estimated_timing:
            dhw_reason = dhw_reason or "meter_timing_estimated"
        rest = iv.subtract(base, w)
    else:
        dhw_reason = "no_water_sensor" if inp.water is None else (
            "water_kind_unknown" if inp.water_kind == WaterKind.UNKNOWN else "too_little_water_data")
        rest = list(base)
    if demand_inst is not None:
        classes["space_heating"] = m(iv.intersect(rest, demand_inst))
        idle = iv.subtract(rest, demand_inst)
        if dhw_status in ("measured", "estimated"):
            # whole short burns without demand and without water/dhw: keep-warm
            short = [r for r in base if r[1] - r[0] <= KEEP_WARM_MAX and iv.total(iv.intersect([r], idle)) == r[1] - r[0]]
            classes["keep_warm"] = m(short)
            classes["unassigned"] = m(iv.subtract(idle, short))
        else:
            classes["unassigned"] = m(idle)
    else:
        classes["unassigned"] = m(rest)
    if det.burner_known and det.method == "indirect":
        classes["pump_only"] = m(det.pump_only)
    classes["unknown"] = m(det.unknown)

    # 4. reliability
    level, score, reasons = _reliability(det, levels, gas_check)
    if not inp.applicable:
        reasons = ["not_gas_boiler", *reasons]
    suggestion = None
    if det.method == "indirect" and levels is not None and levels.separable:
        cur = inp.params.burner_on
        sug = levels.suggested_burner
        gas_best = None
        if inp.gas and sug is not None:
            cands = [sug + d for d in (-4, -2, 0, 2, 4)]
            gb = best_threshold_by_gas(inp.power or [], inp.gas, start, end, cands, inp.params, inp.rate_range)
            gas_best = {"w": gb[0], "nrmse": gb[1]} if gb else None
        if cur is None or (sug is not None and abs(cur - sug) >= 4):
            suggestion = {"burner_threshold": sug, "pump_threshold": levels.suggested_pump, "gas_best": gas_best,
                          "current": cur}

    # 5. short cycling, only on reliable detection
    cycle = assess_cycling(
        det.burner if det.burner_known else [], start=start, end=end, method=det.method,
        demand=demand_inst, water=water.periods if water is not None and water.known else None,
        pump=det.active if det.method == "indirect" and det.burner_known else None,
        applicable=inp.applicable, unknown=det.unknown,
        reliable=det.burner_known and level in ("high", "medium"),
    )
    if det.method == "none":
        cycle = CycleReport("insufficient", "none")
    kwh = energy_kwh(inp.power, end) if inp.power else None
    load = _load(inp, gas_check, demand_inst)
    return BoilerAnalysis(
        inp, det, levels, gas_check, water, cycle, classes, basis, dhw_status, dhw_reason,
        demand_inst, room_hours, level, score, reasons, suggestion, kwh, load,
    )


def _no_detection(start: datetime, end: datetime) -> Detection:
    d = Detection("none", start, end)
    d.unknown = [(start, end)]
    return d


def _load(inp: BoilerInputs, gas: GasCheck | None, demand: list[iv.Period] | None) -> dict[str, Any] | None:
    """Average gas input while heat was asked, against the burner's minimum input.

    gas (m³, all hours the check used) × kWh/m³ / installation hours with
    heat demand. It includes hot water gas, so it overestimates the heating
    load a little. Below the minimum input the boiler *cannot* burn
    continuously: it must switch on and off (a property of boiler and
    house, for an installer to judge, not of room control).
    """
    if gas is None or gas.gas_m3 is None or not demand or not inp.min_input_kw:
        return None
    hours = iv.total(demand).total_seconds() / 3600
    if hours < 1:
        return None
    avg = gas.gas_m3 * inp.gas_kwh_per_m3 / hours
    return {"avg_input_kw": round(avg, 2), "min_input_kw": inp.min_input_kw, "ratio": round(avg / inp.min_input_kw, 2),
            "demand_hours": round(hours, 1), "below_minimum": avg < inp.min_input_kw}

