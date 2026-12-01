"""Room setpoint decision.

The controller decides one thing per room: which setpoint the thermostat
should have *now*. It never touches boiler or safety settings.

Rules (in order):

1. Without a usable schedule or thermostat: do nothing.
1b. Summer: the floor, so the thermostat does not heat (it would not need
    to anyway, but a schedule could still ask for comfort on a cool evening).
2. Window open: the lower limit ("floor") so no heat is wasted.
2b. Everybody away: the floor too (away mode).
2c. Presence (optional, per room): inside a comfort block, a room that has
    been empty for a while drops to the floor ("absent"); outside a comfort
    block, a room that is occupied gets comfort temperature ("presence").
    Whether the room counts as occupied (with its delays) is decided by the
    caller, so the core stays free of timers.
3. Inside a comfort block: comfort temperature, but switch back to the floor
   early ("coasting") when the room can drift through the rest of the block
   losing at most ``allowed_drop`` degrees.
4. Outside a comfort block: the floor, but start heating early ("preheat") so
   the room reaches comfort temperature when the block starts.

The floor is the highest of the eco temperature and the lowest safe
temperature against mould, but never above the room's comfort temperature. Every setpoint is clamped to [floor, max] and
rounded to the thermostat's step.

External-sensor compensation: many thermostats measure next to the radiator
or behind a curtain. With a room sensor the control regulates on a
*reference* temperature (the integration uses the average of thermostat and
room sensor); the *command* sent to the thermostat adds the difference
between the thermostat's own reading and that reference:

    command = room target + (thermostat reading − reference)

so the thermostat closes its valve when the room, not the radiator, reaches
the target. The correction is limited to ±``max_offset``, the command stays
within the thermostat's own limits, and compensation is skipped when the room
sensor looks stale or a window is open.

Learned values are only used when they are known; otherwise configured
defaults apply and the decision says so (``learned`` = False).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

#: Extra margin on learned preheat times, by confidence.
SAFETY = {"high": 1.1, "medium": 1.25, "low": 1.5}
MAX_PREHEAT = timedelta(hours=6)
MAX_COAST = timedelta(hours=2)


@dataclass(slots=True)
class ControlInput:
    now: datetime
    schedule_on: bool | None  # None = schedule unavailable
    next_change: datetime | None  # schedule attribute next_event
    current_temperature: float | None
    current_setpoint: float | None
    comfort: float
    eco: float
    max_temperature: float = 22.0
    safe_floor: float | None = None  # lowest safe temperature (mould)
    window_open: bool = False
    away: bool = False
    summer: bool = False
    #: Eco never more than this below comfort (None = no limit). Smaller
    #: swings mean shorter boiler runs.
    max_setback: float | None = None
    #: Raise the target at most this far above the room temperature at a
    #: time (None = no limit). Used to warm up gently while a room with a
    #: radiator without thermostat head is already too warm.
    ramp_step: float | None = None
    # --- presence (per room, optional) ---
    occupied: bool | None = None  # None = no presence sensor or unavailable
    heat_on_presence: bool = False
    eco_on_absence: bool = False
    recovery_min_per_degree: float | None = None
    recovery_confidence: str | None = None
    cooling_rate: float | None = None  # °C/h, positive
    cooling_confidence: str | None = None
    allowed_drop: float = 0.5
    default_preheat: timedelta = timedelta(minutes=60)
    step: float = 0.5
    thermostat_available: bool = True
    # --- external-sensor compensation ---
    compensate: bool = False
    thermostat_temperature: float | None = None  # thermostat's own reading
    room_sensor_ok: bool = True  # False when the room sensor looks stale/frozen
    max_offset: float = 3.0
    thermostat_min: float = 5.0
    thermostat_max: float = 25.0
    # --- hysteresis (state kept by the caller) ---
    #: Start of the comfort block this room is already preheating for. Once
    #: preheating has started it keeps going until that block starts: the
    #: room warming up shortens the computed preheat time, and without this
    #: the decision would flip back to eco and to preheat again every few
    #: minutes (each flip is a short heat request and a boiler start).
    preheat_for: datetime | None = None
    #: End of the comfort block this room is already coasting through. Once
    #: coasting it stays coasting: a new cooling-rate estimate must not
    #: switch the heat back on for the last minutes of the block.
    coast_for: datetime | None = None


@dataclass(slots=True)
class Decision:
    setpoint: float | None  # room target; None = leave the thermostat alone
    reason: str
    floor: float | None = None
    preheat_minutes: float | None = None
    coast_minutes: float | None = None
    learned: bool = False
    details: dict[str, Any] = field(default_factory=dict)
    #: Value to send to the thermostat (= setpoint unless compensated).
    command: float | None = None
    offset: float | None = None
    compensation: str | None = None  # applied / off / no_reading / stale / window / clamped

    def as_dict(self) -> dict[str, Any]:
        return {
            "setpoint": self.setpoint,
            "command": self.command,
            "offset": None if self.offset is None else round(self.offset, 2),
            "compensation": self.compensation,
            "reason": self.reason,
            "floor": self.floor,
            "preheat_minutes": None if self.preheat_minutes is None else round(self.preheat_minutes),
            "coast_minutes": None if self.coast_minutes is None else round(self.coast_minutes),
            "learned": self.learned,
            "details": self.details,
        }


def _round_step(value: float, step: float) -> float:
    step = step if step and step > 0 else 0.5
    return round(round(value / step) * step, 2)


def preheat_minutes(inp: ControlInput) -> tuple[float, bool]:
    """Minutes needed to reach comfort from the current temperature."""
    if inp.current_temperature is None:
        return inp.default_preheat.total_seconds() / 60.0, False
    lift = inp.comfort - inp.current_temperature
    if lift <= 0:
        return 0.0, inp.recovery_min_per_degree is not None
    if inp.recovery_min_per_degree and inp.recovery_confidence in SAFETY:
        minutes = lift * inp.recovery_min_per_degree * SAFETY[inp.recovery_confidence]
        return min(minutes, MAX_PREHEAT.total_seconds() / 60.0), True
    return inp.default_preheat.total_seconds() / 60.0, False


def coast_minutes(inp: ControlInput) -> float | None:
    """Minutes the room can drift before losing ``allowed_drop`` degrees."""
    if (
        inp.cooling_rate is None
        or inp.cooling_rate <= 0.05
        or inp.cooling_confidence not in ("high", "medium")
        or inp.allowed_drop <= 0
    ):
        return None
    minutes = inp.allowed_drop / inp.cooling_rate * 60.0
    return min(minutes, MAX_COAST.total_seconds() / 60.0)


def decide(inp: ControlInput) -> Decision:
    return compensate(inp, _ramp(inp, _decide_room(inp)))


def _ramp(inp: ControlInput, d: Decision) -> Decision:
    """Warm up in small steps: the target at most ``ramp_step`` above the room.

    With a modulating (OpenTherm) boiler a small difference between room and
    target asks for cooler water, so a radiator without thermostat head
    elsewhere gives off less heat. Never below the floor; window/away/summer
    and lower targets are not affected.
    """
    if (
        inp.ramp_step is None
        or d.setpoint is None
        or inp.current_temperature is None
        or d.reason not in ("comfort", "preheat", "presence")
    ):
        return d
    cap = _round_step(inp.current_temperature + inp.ramp_step, inp.step)
    if d.floor is not None:
        cap = max(cap, d.floor)
    if d.setpoint > cap:
        d.details = {**d.details, "ramped_from": d.setpoint}
        d.setpoint = cap
    return d


def compensate(inp: ControlInput, d: Decision) -> Decision:
    """Translate the room target into the command for the thermostat."""
    if d.setpoint is None:
        return d
    d.command = d.setpoint
    if not inp.compensate:
        d.compensation = "off"
        return d
    if inp.thermostat_temperature is None or inp.current_temperature is None:
        d.compensation = "no_reading"
        return d
    if not inp.room_sensor_ok:
        d.compensation = "stale"
        return d
    if d.reason == "window_open":
        d.compensation = "window"
        return d
    raw = inp.thermostat_temperature - inp.current_temperature
    offset = max(-inp.max_offset, min(inp.max_offset, raw))
    command = d.setpoint + offset
    command = max(inp.thermostat_min, min(inp.thermostat_max, command))
    d.offset = offset
    d.command = _round_step(command, inp.step)
    d.compensation = "clamped" if abs(raw) > inp.max_offset else "applied"
    return d


#: In summer, a room this far below its comfort temperature during comfort
#: time is heated anyway.
SUMMER_COLD_MARGIN = 1.5


def _decide_room(inp: ControlInput) -> Decision:
    if not inp.thermostat_available:
        return Decision(None, "thermostat_unavailable")
    if inp.schedule_on is None:
        return Decision(None, "no_schedule")

    # The mould-safe temperature may lift eco, but never above the room's own
    # comfort temperature: the user's comfort setting is the upper bound of
    # what this room should get. Too humid air is then an advice (ventilate),
    # not a reason to heat a bedroom to 21 °C.
    floor = max(inp.eco, inp.safe_floor) if inp.safe_floor is not None else inp.eco
    if inp.max_setback is not None and inp.max_setback > 0:
        floor = max(floor, inp.comfort - inp.max_setback)
    # The house maximum caps what the control adds by itself (safety floor,
    # preheating, presence). A comfort temperature the user set for this
    # room is a deliberate choice and wins: a bathroom at 23 °C with a house
    # maximum of 21 °C gets 23 °C.
    cap = min(max(inp.max_temperature, inp.comfort), inp.thermostat_max)
    floor = min(floor, max(inp.comfort, inp.eco), cap)
    comfort = min(max(inp.comfort, floor), cap)

    def make(target: float, reason: str, **kw: Any) -> Decision:
        value = _round_step(min(max(target, floor), cap), inp.step)
        return Decision(value, reason, floor=_round_step(floor, inp.step), **kw)

    if inp.summer:
        # The season is a guess from the outdoor temperature; a room that is
        # clearly too cold during its comfort time still gets heat.
        if (
            inp.schedule_on
            and not inp.window_open
            and not inp.away
            and inp.current_temperature is not None
            and inp.current_temperature < comfort - SUMMER_COLD_MARGIN
        ):
            return make(comfort, "summer_cold")
        return make(floor, "summer")
    if inp.window_open:
        return make(floor, "window_open")
    if inp.away:
        return make(floor, "away")
    if inp.schedule_on and inp.eco_on_absence and inp.occupied is False:
        return make(floor, "absent")
    if not inp.schedule_on and inp.heat_on_presence and inp.occupied:
        return make(comfort, "presence")

    if inp.schedule_on:
        coast = coast_minutes(inp)
        if coast is not None and inp.next_change is not None:
            remaining = (inp.next_change - inp.now).total_seconds() / 60.0
            if 0 <= remaining <= coast:
                return make(floor, "coast", coast_minutes=coast, learned=True,
                            details={"minutes_left": round(remaining)})
        if _latched(inp.coast_for, inp):
            remaining = (inp.next_change - inp.now).total_seconds() / 60.0
            return make(floor, "coast", coast_minutes=coast, learned=coast is not None,
                        details={"minutes_left": round(remaining), "held": True})
        return make(comfort, "comfort", coast_minutes=coast, learned=coast is not None)

    minutes, learned = preheat_minutes(replace_comfort(inp, comfort))
    if inp.next_change is not None:
        until = (inp.next_change - inp.now).total_seconds() / 60.0
        if 0 <= until <= minutes:
            return make(comfort, "preheat", preheat_minutes=minutes, learned=learned,
                        details={"minutes_to_comfort": round(until)})
        if _latched(inp.preheat_for, inp):
            return make(comfort, "preheat", preheat_minutes=minutes, learned=learned,
                        details={"minutes_to_comfort": round(until), "held": True})
    return make(floor, "eco", preheat_minutes=minutes, learned=learned)


#: Two schedule moments closer than this are the same moment (a schedule
#: entity may report its next event with slightly different seconds).
_SAME_MOMENT = timedelta(minutes=1)


def _latched(moment: datetime | None, inp: ControlInput) -> bool:
    """True while the room keeps doing what it started for ``moment``.

    Only for the same schedule change that is still ahead: a changed
    schedule, or a block that has started, ends the hold.
    """
    if moment is None or inp.next_change is None:
        return False
    return abs(inp.next_change - moment) <= _SAME_MOMENT and inp.next_change >= inp.now


def replace_comfort(inp: ControlInput, comfort: float) -> ControlInput:
    if math.isclose(inp.comfort, comfort):
        return inp
    from dataclasses import replace

    return replace(inp, comfort=comfort)
