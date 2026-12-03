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
    profile: RoomThermalProfile, limits: ComfortLimits | None = None, *, uncontrolled_radiator: bool = False
) -> list[Recommendation]:
    """Advice for one room. ``uncontrolled_radiator``: the room has a radiator
    without thermostat head, which heats it whenever the boiler runs; its
    "temperature without own heating" is then not heat from other rooms."""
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
    if eq.is_known and eq.value is not None and eq.value >= 8 and profile.cooling_segments and not uncontrolled_radiator:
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
    recs.extend(_humidity_recommendations(profile))

    # Heat requested for hours, but the room does not warm up -----------------
    if profile.ineffective_heating:
        worst = max(profile.ineffective_heating, key=lambda p: p["hours"])
        recs.append(
            Recommendation(
                code="heating_no_effect",
                room=profile.name,
                title="Radiator gives no heat",
                problem=(
                    f"The thermostat asked for heat for {worst['hours']} hours, but the room stayed at "
                    f"{worst['start_temp']}-{worst['max_temp']} °C while {worst['setpoint']} °C was asked."
                ),
                evidence={"periods": profile.ineffective_heating[:5]},
                possible_cause=(
                    "No hot water reaches the radiator: a stuck valve pin under the thermostat head, "
                    "air in the radiator, or a closed hand or lockshield valve. Meanwhile the boiler runs "
                    "for nothing and warms rooms with a radiator without thermostat head."
                ),
                suggestion=(
                    "Feel whether the radiator gets warm while heat is asked. If not: take the thermostat "
                    "head off and check that the pin underneath moves in and out freely, bleed the "
                    "radiator, and check that the hand valve is open."
                ),
                comfort_impact="Positive: the room becomes warm, and other rooms no longer overheat.",
                confidence=Confidence.HIGH if len(profile.ineffective_heating) > 1 else Confidence.MEDIUM,
                requires_installer=False,
                energy_saving=_no_saving("Boiler running without effect; amount unknown per room"),
                financial_saving=_no_money("Not measured per room"),
                params={
                    "hours": worst["hours"],
                    "start_temp": worst["start_temp"],
                    "max_temp": worst["max_temp"],
                    "setpoint": worst["setpoint"],
                },
            )
        )
    return recs


def _humidity_recommendations(profile: RoomThermalProfile) -> list[Recommendation]:
    recs: list[Recommendation] = []
    info = profile.humidity_info
    comfort = profile.humidity_comfort
    if not comfort.is_known:
        return recs
    below = info.get("below_share") or 0
    above = info.get("above_share") or 0
    median = info.get("median_rh")

    mould = profile.mould_risk_hours
    safe = profile.min_safe_temperature
    lowest = info.get("lowest_room_temperature")
    too_cold = (
        safe.is_known and safe.value is not None and lowest is not None and lowest < safe.value - 0.5
    )
    risky = mould.is_known and mould.value is not None and mould.value >= 1.0
    # A "safe" temperature above normal comfort means the air is simply too
    # humid: the advice is then to lower humidity, not to heat more.
    safe_is_practical = safe.is_known and safe.value is not None and safe.value <= 21.0
    if risky or too_cold:
        recs.append(
            Recommendation(
                code="mould_risk_setback",
                room=profile.name,
                title="Risk of mould on cold surfaces",
                problem=(
                    f"The coldest surface is estimated at ≥80 % humidity for about "
                    f"{mould.value if mould.value is not None else 0:.1f} h per cold day; the room went down to "
                    f"{lowest if lowest is not None else '?'} °C."
                ),
                evidence={
                    "mould_risk_hours": mould.as_dict(),
                    "min_safe_temperature": safe.as_dict(),
                    "lowest_room_temperature": lowest,
                    "median_rh": median,
                    "surface_factor": info.get("surface_factor"),
                },
                possible_cause=(
                    "When a room cools down the moisture stays in the air, so humidity rises, "
                    "especially against cold window frames and outer-wall corners."
                ),
                suggestion=(
                    f"Do not let this room cool below about {safe.value:.0f} °C, or ventilate more "
                    "while it is cooler (keep a grille open, run the extractor). Dry laundry elsewhere."
                    if safe_is_practical
                    else "Lower the humidity: ventilate more, especially while the room is cooler, "
                    "and keep humidity below 60 %."
                ),
                energy_saving=_no_saving("Health advice; a higher minimum costs a little energy"),
                financial_saving=_no_money("Health advice"),
                confidence=Confidence.LOW if mould.confidence == Confidence.LOW else Confidence.MEDIUM,
                comfort_impact="positive: healthier indoor air; prevents mould",
                params={
                    "hours": mould.value if mould.value is not None else 0,
                    "lowest": lowest,
                    "safe": round(safe.value) if safe_is_practical and safe.value is not None else None,
                },
            )
        )
    if above >= 30:
        recs.append(
            Recommendation(
                code="humidity_high",
                room=profile.name,
                title="Humid air",
                problem=f"Humidity was above 60 % for {above:.0f} % of the time (median {median} %).",
                evidence={"above_share": above, "median_rh": median},
                possible_cause="Too little ventilation, showering or cooking without extraction, laundry drying indoors.",
                suggestion=(
                    "Ventilate more (grilles open, extractor on a higher setting after showering or "
                    "cooking) and dry laundry outside or in a tumble dryer. Have a ventilation system "
                    "that does not keep up checked by an installer."
                ),
                energy_saving=_no_saving("Health advice"),
                financial_saving=_no_money("Health advice"),
                confidence=comfort.confidence,
                comfort_impact="positive: less stuffy, fewer dust mites, less mould risk",
                params={"share": round(above), "median": median},
            )
        )
    elif below >= 50:
        recs.append(
            Recommendation(
                code="humidity_low",
                room=profile.name,
                title="Dry air",
                problem=f"Humidity was below 40 % for {below:.0f} % of the time (median {median} %).",
                evidence={"below_share": below, "median_rh": median},
                possible_cause=(
                    "Cold outdoor air holds little moisture; heated indoors it becomes dry. "
                    "Heavy ventilation makes this worse."
                ),
                suggestion=(
                    "Do not ventilate more than needed (a lower ventilation setting when nobody is "
                    "in the room). Plants help a little. Only consider a humidifier if the air is "
                    "very dry for long periods, and keep it clean."
                ),
                energy_saving=_no_saving("Comfort advice"),
                financial_saving=_no_money("Comfort advice"),
                confidence=comfort.confidence,
                comfort_impact="positive: fewer dry eyes and throat; dry air feels slightly cooler",
                params={"share": round(below), "median": median},
            )
        )
    return recs


def _parse(s: str | None):
    from datetime import datetime

    return datetime.fromisoformat(s) if s else datetime.min


def _asks_heat(room, at) -> bool:
    if room.heating_active is None:
        return False
    v = room.heating_active.value_at(at)
    return v is True or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)


def uncontrolled_overheating(
    data, any_demand_hours: set, comfort_margin: float = 1.0, others: list | None = None
) -> Recommendation | None:
    """A room with a radiator without thermostat head that overheats because
    other rooms ask for heat.

    Counted per hour in which some room asked for heat but this room did
    not, this room was more than ``comfort_margin`` above its own setpoint,
    and it did not cool down during that hour (it got heat from somewhere). Reported from one hour per day on average. With ``others``
    (the other rooms) it also counts, per room, in how many of those hours
    that room asked for heat: who heats this room.
    """
    from datetime import timedelta

    if not getattr(data, "uncontrolled_radiator", False) or data.setpoint is None:
        return None
    days = max(1.0, (data.window_end - data.window_start).total_seconds() / 86400.0)
    hours = 0
    by_room: dict[str, int] = {}
    for hour in any_demand_hours:
        if not (data.window_start <= hour < data.window_end):
            continue
        mid = hour + timedelta(minutes=30)
        if _asks_heat(data, mid):
            continue
        t = data.temperature.value_at(mid)
        sp = data.setpoint.value_at(mid)
        t0 = data.temperature.value_at(hour)
        t1 = data.temperature.value_at(hour + timedelta(hours=1))
        # Only when the room is not cooling down: a warm room that slowly
        # cools after the evening is not being heated by the other radiator.
        warming = isinstance(t0, (int, float)) and isinstance(t1, (int, float)) and t1 - t0 >= 0
        if (
            warming
            and isinstance(t, (int, float))
            and isinstance(sp, (int, float))
            and t - sp > comfort_margin
        ):
            hours += 1
            for other in others or []:
                if other is not data and _asks_heat(other, mid):
                    by_room[other.name] = by_room.get(other.name, 0) + 1
    per_day = round(hours / days, 1)
    if per_day < 1.0:
        return None
    culprits = sorted(by_room.items(), key=lambda kv: -kv[1])
    who = ", ".join(f"{name} {n}" for name, n in culprits[:3]) or None
    return Recommendation(
        code="uncontrolled_overheating",
        room=data.name,
        title="Warm because of the radiator without thermostat head",
        problem=(
            f"For {per_day} hours a day this room was more than 1 °C warmer than set, while it asked "
            "for no heat itself but another room did."
        ),
        evidence={"hours_per_day": per_day, "hours": hours, "by_room": dict(culprits)},
        possible_cause=(
            "The radiator without thermostat head gets hot water whenever the boiler runs for any room."
        ),
        suggestion=(
            "Close that radiator half with its lockshield valve, so water can still flow. Better: have "
            "an installer fit an automatic bypass valve at the boiler."
        ),
        comfort_impact="Positive: this room no longer overheats.",
        confidence=Confidence.MEDIUM,
        requires_installer=True,
        energy_saving=_no_saving("Not measured per room"),
        financial_saving=_no_money("Not measured per room"),
        params={"hours": per_day, "who": who},
    )
