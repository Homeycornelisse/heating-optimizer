"""Rule-based advice.

Guidelines enforced here:

* No advice to change gas appliances or safety settings.
* Technical adjustments (hydronic balancing, boiler curves) always set
  ``requires_installer=True``.
* Savings are only expressed in EUR when the underlying energy is known.
  Room-level savings without a room energy measurement stay qualitative.
* The user's comfort limits are respected: no advice to go below them.

Texts are English keys + English fallback; the integration translates by
``code`` (see translations/*.json, section "recommendations").
"""

from __future__ import annotations

from dataclasses import dataclass

from ..models.results import Confidence, Provenance, Recommendation, Value
from ..thermal.profile import RoomThermalProfile


@dataclass(slots=True)
class ComfortLimits:
    min_comfort_temperature: float = 18.0
    max_overshoot: float = 1.0
    max_setpoint_shortfall: float = 0.5


def _no_saving(note: str) -> Value:
    return Value(None, "kWh", Provenance.ESTIMATED, Confidence.INSUFFICIENT, note=note)


def _no_money(note: str) -> Value:
    return Value(None, "EUR", Provenance.ESTIMATED, Confidence.INSUFFICIENT, note=note)


def room_recommendations(
    profile: RoomThermalProfile, limits: ComfortLimits | None = None
) -> list[Recommendation]:
    limits = limits or ComfortLimits()
    recs: list[Recommendation] = []

    # 1. Temperature sensor influenced by the heat source -----------------------
    steps = [
        i
        for i in profile.quality.issues
        if i.code in ("implausible_step", "implausible_heating_rate")
        and i.details.get("after", 0) > i.details.get("before", 0)
    ]
    at_heat_start = [
        i
        for i in steps
        if any(
            abs((seg.start - _parse(i.start)).total_seconds()) <= 3600 for seg in profile.heating_segments
        )
    ]
    if at_heat_start:
        humid_hint = any(i.details.get("humidity_inconsistent") for i in at_heat_start)
        recs.append(
            Recommendation(
                code="sensor_near_heat_source",
                room=profile.name,
                title="Temperature reading jumps when heating starts",
                problem=(
                    f"{len(at_heat_start)}× the measured temperature rose faster than physically "
                    "plausible for a room right after heating started."
                ),
                evidence={
                    "events": [
                        {"start": i.start, "end": i.end, **i.details} for i in at_heat_start[:5]
                    ],
                    "humidity_inconsistent": humid_hint,
                },
                possible_cause=(
                    "The sensor is mounted on or close to the radiator (e.g. a radiator "
                    "thermostat), so it measures the radiator rather than the room."
                    + (" Humidity did not drop as it would if the room air had warmed." if humid_hint else "")
                ),
                suggestion=(
                    "Use a separate room temperature sensor away from the radiator, or enable "
                    "an external sensor/offset in your thermostat app. Heating-rate analysis "
                    "skips these periods until then."
                ),
                energy_saving=_no_saving("Data quality advice"),
                financial_saving=_no_money("Data quality advice"),
                confidence=Confidence.HIGH if humid_hint else Confidence.MEDIUM,
                comfort_impact="none; thermostat may switch off too early, so comfort can improve",
                params={"count": len(at_heat_start), "humidity_inconsistent": humid_hint},
            )
        )

    # 2. Frozen value ----------------------------------------------------------
    flat = [i for i in profile.quality.issues + profile.long_term_issues if i.code == "flatline"]
    if flat:
        recs.append(
            Recommendation(
                code="sensor_flatline",
                room=profile.name,
                title="Temperature value did not change for a long time",
                problem=f"{len(flat)} period(s) with an exactly constant temperature value.",
                evidence={"periods": [{"start": i.start, "end": i.end, **i.details} for i in flat[:5]]},
                possible_cause="Sensor offline, battery empty, cloud connection lost or a cached value.",
                suggestion="Check the sensor and its integration. These periods are excluded from analysis.",
                energy_saving=_no_saving("Data quality advice"),
                financial_saving=_no_money("Data quality advice"),
                confidence=Confidence.HIGH,
                comfort_impact="none",
                params={"count": len(flat)},
            )
        )

    # 3. Overshoot -------------------------------------------------------------
    ov = profile.overshoot
    if ov.is_known and ov.value is not None and ov.value > limits.max_overshoot and ov.samples >= 2:
        recs.append(
            Recommendation(
                code="overshoot",
                room=profile.name,
                title="Room overshoots the setpoint after heating",
                problem=f"Median overshoot {ov.value:.1f} °C above setpoint after heat-up ({ov.samples} periods).",
                evidence={"overshoot": ov.as_dict()},
                possible_cause=(
                    "Radiator/valve too large for the room, heat stored in the system, or a slow "
                    "thermostat response."
                ),
                suggestion=(
                    "Check whether the thermostat uses a smart/learning control mode. Hydronic "
                    "balancing or lowering the flow temperature can help; have a certified "
                    "installer do this."
                ),
                energy_saving=_no_saving(
                    "No room energy measurement; rule of thumb: ~6 % less heating energy per °C lower average temperature"
                ),
                financial_saving=_no_money("Room energy not measured"),
                confidence=ov.confidence,
                comfort_impact="positive: less overheating",
                params={"overshoot": ov.value, "count": ov.samples},
                requires_installer=True,
            )
        )

    # 4. Setpoint not reached --------------------------------------------------
    not_reached = [s for s in profile.heating_segments if s.reliable and not s.reached and not s.interrupted]
    if len(not_reached) >= 2:
        recs.append(
            Recommendation(
                code="setpoint_not_reached",
                room=profile.name,
                title="Room does not reach its setpoint",
                problem=f"{len(not_reached)} heat-up periods did not reach the setpoint within 8 h.",
                evidence={
                    "periods": [
                        {"start": s.start.isoformat(), "setpoint": s.setpoint, "end_temp": s.end_temp}
                        for s in not_reached[:5]
                    ]
                },
                possible_cause=(
                    "Insufficient radiator capacity, air in the radiator, a sticking valve, poor "
                    "hydronic balance or a flow temperature that is too low."
                ),
                suggestion=(
                    "Bleed the radiator and check that the valve opens. Hydronic balancing or "
                    "flow-temperature changes should be done by a certified installer."
                ),
                energy_saving=_no_saving("Comfort issue"),
                financial_saving=_no_money("Comfort issue"),
                confidence=Confidence.MEDIUM,
                comfort_impact="positive",
                params={"count": len(not_reached)},
                requires_installer=True,
            )
        )

    # 5. Heating with open window ----------------------------------------------
    wh = profile.window_open_heating_minutes
    if wh.is_known and wh.value is not None and wh.value >= 30:
        recs.append(
            Recommendation(
                code="heating_window_open",
                room=profile.name,
                title="Heating while a window is open",
                problem=f"{wh.value:.0f} minutes of heat demand while a window/door was open.",
                evidence={"minutes": wh.value},
                possible_cause="Airing while the thermostat keeps requesting heat.",
                suggestion=(
                    "Enable open-window detection of your thermostat, or create an automation "
                    "that lowers the setpoint while the window is open. Short, intensive airing "
                    "loses less heat than a window left ajar."
                ),
                energy_saving=_no_saving("Room energy not measured"),
                financial_saving=_no_money("Room energy not measured"),
                confidence=Confidence.MEDIUM,
                comfort_impact="neutral",
                params={"minutes": round(wh.value)},
            )
        )

    # 6. Strong coupling to the rest of the house ------------------------------
    eq = profile.equilibrium_offset
    if eq.is_known and eq.value is not None and eq.value >= 8 and profile.cooling_segments:
        recs.append(
            Recommendation(
                code="heat_from_neighbours",
                room=profile.name,
                title="Room is kept warm by the rest of the house",
                problem=(
                    f"Without own heating the room levels off about {eq.value:.0f} °C above the "
                    "outdoor temperature."
                ),
                evidence={"equilibrium_offset": eq.as_dict(), "time_constant": profile.time_constant.as_dict()},
                possible_cause="Heat flows in from heated neighbouring rooms, an open door or internal gains.",
                suggestion=(
                    "Switching this room off saves less than its temperature drop suggests: part "
                    "of the heat comes from other rooms. Closing the door keeps heat where it is "
                    "used. Evaluate scenarios before changing schedules."
                ),
                energy_saving=_no_saving("Informational"),
                financial_saving=_no_money("Informational"),
                confidence=eq.confidence,
                comfort_impact="none",
                params={"offset": round(eq.value)},
            )
        )
    return recs


def _parse(s: str | None):
    from datetime import datetime

    return datetime.fromisoformat(s) if s else datetime.min
