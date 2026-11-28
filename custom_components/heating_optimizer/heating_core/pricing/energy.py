"""Energy and cost calculations.

Three quantities are kept strictly apart:

* **Final energy** - what the meter registers (m³ gas, kWh electricity).
* **Useful heat** - heat delivered to the home (kWh_th) = final energy × η
  (combustion/resistance) or × COP (heat pump).
* **Cost** - final energy × tariff.

A thermostat demand percentage is *never* converted into energy here.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from ..models.config import HeatSourceConfig, HeatSourceType
from ..models.results import Confidence, Provenance, Value
from ..models.timeseries import TimeSeries

ELECTRIC_TYPES = {
    HeatSourceType.ELECTRIC_CONVECTOR,
    HeatSourceType.INFRARED,
    HeatSourceType.ELECTRIC_FLOOR,
    HeatSourceType.HEAT_PUMP,
    HeatSourceType.AIRCO,
}


def heat_cost_per_kwh(
    source: HeatSourceConfig,
    *,
    gas_price: float | None,
    electricity_price: float | None,
    gas_kwh_per_m3: float = 9.769,
) -> float | None:
    """Cost of one kWh of *useful heat* for a heat source (EUR/kWh_th)."""
    eff = source.effective_efficiency
    if eff <= 0:
        return None
    if source.type in ELECTRIC_TYPES:
        if electricity_price is None:
            return None
        return electricity_price / eff
    if source.type in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID):
        if gas_price is None:
            return None
        return gas_price / (gas_kwh_per_m3 * eff)
    return None


def breakeven_cop(
    *,
    gas_price: float,
    electricity_price: float,
    boiler_efficiency: float = 0.90,
    gas_kwh_per_m3: float = 9.769,
) -> float:
    """COP above which a heat pump/airco produces heat cheaper than the boiler.

    Heat from gas costs ``p_gas / (h × η)``; from a heat pump ``p_el / COP``.
    Equal when ``COP = p_el × h × η / p_gas``.
    """
    return electricity_price * gas_kwh_per_m3 * boiler_efficiency / gas_price


def cost_of_intervals(
    intervals: Iterable[tuple[datetime, datetime, float]],
    price: float | TimeSeries | None,
) -> tuple[float | None, int]:
    """Cost of consumption intervals with a fixed or dynamic tariff.

    For a dynamic tariff the price valid at the *start* of each interval is
    used (hourly or finer intervals keep this error small). Returns
    ``(cost, intervals_without_price)``.
    """
    if price is None:
        return None, 0
    total = 0.0
    missing = 0
    for start, _end, amount in intervals:
        if isinstance(price, TimeSeries):
            p = price.value_at(start)
            if not isinstance(p, (int, float)):
                missing += 1
                continue
        else:
            p = price
        total += amount * p
    return total, missing


@dataclass(slots=True)
class GasSplit:
    heating: Value  # m³
    other: Value  # m³ (hot water, cooking)
    total: float
    baseline_per_hour: float | None
    heating_hours: int
    other_hours: int


def split_gas_heating(
    hourly_gas: Sequence[tuple[datetime, float]],
    heating_hours: set[datetime],
    *,
    baseline_hours: Sequence[float] | None = None,
    known_hours: set[datetime] | None = None,
) -> GasSplit:
    """Estimate which part of the gas use was for space heating.

    Method (documented in CALCULATIONS.md, section "Gas split"):

    1. Hours without any heat request from any configured room are counted as
       *non-heating* (hot water, cooking).
    2. The median gas use in non-heating hours is the baseline for other use.
       (Optionally a longer history of non-heating hours is passed in
       ``baseline_hours``.)
    3. Heating gas = Σ over heating hours of max(0, gas - baseline).

    The band ranges from "all gas in heating hours is heating" (high) to
    "baseline counted twice" (low). With few non-heating hours the confidence
    is low. Hours with heat demand in rooms that are *not* configured are a
    known source of error: it is mentioned in the note.

    ``known_hours`` lists the hours for which heat demand is actually known.
    Gas in other hours cannot be classified: without any known hour the
    result is unknown (never "0 m³ heating"), otherwise that gas widens the
    band and lowers the confidence.
    """
    if known_hours is not None:
        unknown_gas = sum(v for t, v in hourly_gas if t not in known_hours)
        known_gas = [(t, v) for t, v in hourly_gas if t in known_hours]
        if hourly_gas and not known_gas:
            note = "Heat demand unknown: add rooms with a thermostat or heat-demand entity"
            return GasSplit(
                Value.unknown("m³", note),
                Value.unknown("m³", note),
                sum(v for _, v in hourly_gas),
                None,
                0,
                0,
            )
        if unknown_gas > 0:
            part = split_gas_heating(known_gas, heating_hours, baseline_hours=baseline_hours)
            h = part.heating
            if h.value is not None:
                h.high = round((h.high if h.high is not None else h.value) + unknown_gas, 3)
                h.low = h.low if h.low is not None else h.value
                h.confidence = Confidence.LOW
                h.provenance = Provenance.ESTIMATED
                h.note = (h.note + "; " if h.note else "") + (
                    f"{unknown_gas:.3f} m³ in hours with unknown heat demand not classified"
                )
            part.total = sum(v for _, v in hourly_gas)
            part.other = Value(
                round(part.total - (h.value or 0.0), 3), "m³", Provenance.ESTIMATED, Confidence.LOW
            )
            return part
    total = sum(v for _, v in hourly_gas)
    other_vals = [v for t, v in hourly_gas if t not in heating_hours]
    pool = list(baseline_hours) if baseline_hours else other_vals
    heat_vals = [v for t, v in hourly_gas if t in heating_hours]
    if not hourly_gas:
        return GasSplit(
            Value.unknown("m³", "No hourly gas data"),
            Value.unknown("m³", "No hourly gas data"),
            0.0,
            None,
            0,
            0,
        )
    if not heat_vals:
        return GasSplit(
            Value(0.0, "m³", Provenance.CALCULATED, Confidence.MEDIUM, note="No heat requests"),
            Value(round(total, 3), "m³", Provenance.MEASURED, Confidence.HIGH),
            total,
            None,
            0,
            len(other_vals),
        )
    if len(pool) < 6:
        heat_all = sum(heat_vals)
        return GasSplit(
            Value(
                round(heat_all, 3),
                "m³",
                Provenance.ESTIMATED,
                Confidence.LOW,
                low=0.0,
                high=round(heat_all, 3),
                note="Too few hours without heat demand to estimate hot-water/cooking baseline",
            ),
            Value(round(total - heat_all, 3), "m³", Provenance.ESTIMATED, Confidence.LOW),
            total,
            None,
            len(heat_vals),
            len(other_vals),
        )
    baseline = statistics.median(pool)
    heating = sum(max(0.0, v - baseline) for v in heat_vals)
    high = sum(heat_vals)
    low = sum(max(0.0, v - 2 * baseline) for v in heat_vals)
    conf = Confidence.MEDIUM if len(pool) >= 48 else Confidence.LOW
    return GasSplit(
        Value(
            round(heating, 3),
            "m³",
            Provenance.ESTIMATED,
            conf,
            low=round(low, 3),
            high=round(high, 3),
            samples=len(heat_vals),
            note="Gas in hours with heat demand minus median non-heating use",
        ),
        Value(round(total - heating, 3), "m³", Provenance.ESTIMATED, conf),
        total,
        baseline,
        len(heat_vals),
        len(other_vals),
    )
