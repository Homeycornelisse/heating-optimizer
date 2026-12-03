"""Automatic room control (opt-in).

Runs the pure controller in ``heating_core.control`` every minute and on
relevant state changes. What it may do depends on the mode:

* ``off``    - nothing.
* ``shadow`` - decide and show the decision; never touches a device.
* ``active`` - set the room thermostat's target temperature (climate
  ``set_temperature``), nothing else.

Safety rules: only rooms with a schedule and a thermostat, only when the
room switch is on, setpoints clamped between the safe floor and the maximum,
a minimum interval between changes per room and a daily cap for the whole
home (cloud thermostats such as Tado have API limits). A manual change of the
setpoint pauses that room until the next schedule change.
"""

from __future__ import annotations

import asyncio
import logging
import math
from collections import deque
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.const import ATTR_TEMPERATURE, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import (
    AIRING_FRESH_AIR_DROP,
    COMPENSATION_DEADBAND,
    CONTROL_TICK,
    DEFAULT_ABSENCE_DELAY,
    DEFAULT_ALLOWED_DROP,
    DEFAULT_COMFORT,
    DEFAULT_ECO,
    DEFAULT_MAX_CHANGES_PER_DAY,
    DEFAULT_MAX_OFFSET,
    DEFAULT_MAX_TEMPERATURE,
    DEFAULT_MIN_INTERVAL_MIN,
    DEFAULT_PREHEAT_MIN,
    DEFAULT_PRESENCE_DELAY,
    DEFAULT_WINDOW_DELAY,
    EVENT_CONTROL_ACTION,
    NO_EFFECT_AFTER,
    NO_EFFECT_MIN_DEMAND,
    NO_EFFECT_PAUSE,
    ROOM_SENSOR_STALE,
    STARTUP_HOLD,
    WINDOW_ALERT_AFTER,
)
from .heating_core.analytics.assessment import season_from_outdoor
from .heating_core.control.controller import ControlInput, Decision, compensate, decide
from .heating_core.control.timewindow import comfort_window, parse_time_of_day, weekly_state
from .heating_core.models.config import RoomConfig

_LOGGER = logging.getLogger(__name__)

#: a room with a radiator without thermostat head this far above its target
#: counts as "too warm"; other rooms then warm up in steps of BYPASS_RAMP_STEP
BYPASS_MARGIN = 1.0
BYPASS_RAMP_STEP = 0.5
#: hot water must be ready this long before a linked room's comfort time
DHW_ROOM_LEAD = timedelta(minutes=30)
DHW_LEARN_PERIOD = timedelta(days=28)

BINARY_ON = {"on", "open"}

#: Audit HO-A-041: automatic switching of hot water stays disabled until a
#: maximum off-time and the kind of installation (combi boiler versus a
#: storage tank, where long standstill is a legionella risk) are settled with
#: an installer. Hot water this integration switched off earlier is switched
#: back to its previous mode. The status, learning and settings stay
#: available; nothing is switched. Tests enable it to keep the logic covered.
DHW_CONTROL_ENABLED = False

#: Reasons of the normal daily rhythm; changes between them are rate limited.
EVERYDAY_REASONS = frozenset({"comfort", "preheat", "eco", "coast"})
#: A thermostat reporting one of our own commands this late is still an echo.
ECHO_WINDOW = timedelta(minutes=10)


@dataclass
class RoomControl:
    enabled: bool = True
    comfort: float = DEFAULT_COMFORT
    eco: float = DEFAULT_ECO
    allowed_drop: float = DEFAULT_ALLOWED_DROP
    #: eco at most this far below comfort (0 = no limit): smaller swings
    max_setback: float = 0.0
    compensate: bool = True
    decision: Decision | None = None
    last_target: float | None = None
    last_reason: str | None = None
    last_command: float | None = None
    last_command_at: datetime | None = None
    #: commands sent recently (value, time): a cloud thermostat may report an
    #: older one of these late, which is not a manual change
    recent_commands: deque = field(default_factory=lambda: deque(maxlen=6))
    #: when the reason last changed between the everyday reasons (comfort,
    #: preheat, eco, coast): such a change acts at once only once per
    #: minimum interval, so a decision on the edge cannot flip back and forth
    reason_changed_at: datetime | None = None
    #: hysteresis for the controller (see ControlInput.preheat_for/coast_for)
    preheat_for: datetime | None = None
    coast_for: datetime | None = None
    paused_until: datetime | None = None
    pause_reason: str | None = None
    #: room temperature the user chose in the panel (pause_reason "override")
    override: float | None = None
    #: thermostat value set by hand elsewhere (pause_reason "manual_change"),
    #: restored after an open window or door
    hold_command: float | None = None
    #: the pause started while nobody was home (e.g. an "away" automation
    #: switched the thermostat off): it ends as soon as someone is home
    pause_while_away: bool = False
    # presence (needs a presence sensor on the room)
    window_delay_min: float = DEFAULT_WINDOW_DELAY
    window_open_since: datetime | None = None  # a window/door is open (maybe not long enough yet)
    airing: dict[str, Any] | None = None  # current airing session (window/door open)
    reading: dict[str, Any] | None = None  # thermostat / room sensor / what is regulated on
    heat_on_presence: bool = False
    eco_on_absence: bool = False
    presence_delay_min: float = DEFAULT_PRESENCE_DELAY
    absence_delay_min: float = DEFAULT_ABSENCE_DELAY
    occupied: bool | None = None  # last answer of occupied(), for the panel
    # radiator gives no heat: full heat request without the room warming
    full_since: datetime | None = None
    full_start_temp: float | None = None
    no_effect_until: datetime | None = None
    first_seen: datetime | None = None  # start of the current stay
    last_seen: datetime | None = None  # last moment the sensor was "on"


@dataclass
class ControlState:
    mode: str = "off"
    season_mode: str = "auto"  # auto / heating / summer
    season_active: str | None = None  # last automatic answer, for hysteresis
    max_temperature: float = DEFAULT_MAX_TEMPERATURE
    min_interval_min: float = DEFAULT_MIN_INTERVAL_MIN
    max_changes_per_day: float = DEFAULT_MAX_CHANGES_PER_DAY
    default_preheat_min: float = DEFAULT_PREHEAT_MIN
    max_offset: float = DEFAULT_MAX_OFFSET
    rooms: dict[str, RoomControl] = field(default_factory=dict)
    #: names of rooms with a radiator without thermostat head that are too
    #: warm right now; other rooms then warm up in small steps
    bypass_hot: list[str] = field(default_factory=list)
    #: rooms whose comfort time needs hot water now or soon
    dhw_rooms_need: list[str] = field(default_factory=list)
    changes_day: date | None = None
    changes_today: int = 0
    log: deque = field(default_factory=lambda: deque(maxlen=50))

    def room(self, room_id: str) -> RoomControl:
        return self.rooms.setdefault(room_id, RoomControl())


def _frozen_in_analysis(profile, entity_id: str, now: datetime) -> bool:
    """True when the latest analysis found this sensor stuck on one value until now.

    ``last_changed`` alone is not enough: Home Assistant resets it at every
    restart, so a dead sensor looks fresh again for hours. The analysis looks
    at the recorded values themselves.
    """
    quality = getattr(profile, "quality", None)
    for issue in getattr(quality, "issues", None) or []:
        if issue.code != "flatline" or issue.source != entity_id or not issue.end:
            continue
        end = issue.end if isinstance(issue.end, datetime) else dt_util.parse_datetime(str(issue.end))
        if end is not None and now - end < timedelta(hours=2):
            return True
    return False


def _fmt1(value: float, hass: HomeAssistant) -> str:
    text = f"{value:.1f}"
    return text.replace(".", ",") if hass.config.language.startswith("nl") else text


def _float(value: Any) -> float | None:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


class ControlManager:
    """Owns the control loop for one config entry."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry,
        rooms: list[RoomConfig],
        state: ControlState,
        *,
        away_persons: list[str] | None = None,
        away_switch: str | None = None,
        away_delay: timedelta = timedelta(minutes=15),
        store=None,
        notifier=None,
    ) -> None:
        self.hass = hass
        self.entry = entry
        self.rooms = {r.room_id: r for r in rooms}
        self.state = state
        self.away_persons = list(away_persons or [])
        self.away_switch = away_switch
        self.away_delay = away_delay
        self.store = store
        self.notifier = notifier
        self._away_since: datetime | None = None
        self._started_at = dt_util.utcnow()
        self._dhw_profile = None
        self._dhw_profile_at: datetime | None = None
        self._window_since: dict[str, datetime] = {}
        self._contexts: deque[str] = deque(maxlen=100)
        #: one evaluation at a time: every sensor update starts one, and an
        #: evaluation waits on (cloud) thermostats; overlapping runs sent
        #: contradicting commands that arrived in the wrong order
        self._eval_lock = asyncio.Lock()
        self._eval_again = False
        self._listeners: list = []
        self._entity_listeners: list = []

    # ------------------------------------------------------------- lifecycle

    @callback
    def async_start(self) -> None:
        self._listeners.append(async_track_time_interval(self.hass, self._tick, CONTROL_TICK))
        watch: list[str] = []
        for rc in self.rooms.values():
            watch += [e for e in (rc.climate, rc.schedule, rc.comfort_start, rc.comfort_end) if e]
            watch += rc.presence
            watch += rc.windows
        watch += self.away_persons + ([self.away_switch] if self.away_switch else [])
        if watch:
            self._listeners.append(async_track_state_change_event(self.hass, watch, self._state_changed))

    @callback
    def async_stop(self) -> None:
        while self._listeners:
            self._listeners.pop()()

    def add_listener(self, cb) -> callable:
        self._entity_listeners.append(cb)

        def remove() -> None:
            if cb in self._entity_listeners:
                self._entity_listeners.remove(cb)

        return remove

    @callback
    def _notify(self) -> None:
        for cb in list(self._entity_listeners):
            cb()

    # ------------------------------------------------------------- events

    @callback
    def _tick(self, _now: datetime) -> None:
        self.hass.async_create_task(self.async_evaluate(), eager_start=True)

    @callback
    def _state_changed(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        new, old = event.data["new_state"], event.data["old_state"]
        for room_id, rc in self.rooms.items():
            if entity_id == rc.climate and new is not None and old is not None:
                self._detect_override(room_id, rc, event)
        self.hass.async_create_task(self.async_evaluate(), eager_start=True)

    @callback
    def _detect_override(self, room_id: str, rc: RoomConfig, event: Event[EventStateChangedData]) -> None:
        new, old = event.data["new_state"], event.data["old_state"]
        room = self.state.room(room_id)
        if self.state.mode != "active" or not room.enabled or room.last_command is None:
            return
        new_sp = _float(new.attributes.get(ATTR_TEMPERATURE))
        old_sp = _float(old.attributes.get(ATTR_TEMPERATURE))
        if new_sp is None or new_sp == old_sp:
            return
        if event.context.id in self._contexts or (new.context and new.context.id in self._contexts):
            return
        if abs(new_sp - room.last_command) < 0.05:
            return
        now = dt_util.utcnow()
        if any(abs(new_sp - value) < 0.05 and now - at <= ECHO_WINDOW for value, at in room.recent_commands):
            return  # a late report of one of our own recent commands
        # Someone changed the setpoint by hand (HA, app or the device itself),
        # or another automation did.
        from .issues import async_report_conflict, automation_for_context

        automation = automation_for_context(self.hass, event.context)
        until = self._next_schedule_change(rc) or (dt_util.utcnow() + timedelta(hours=4))
        room.paused_until = until
        room.pause_reason = "automation" if automation else "manual_change"
        room.override = None
        room.hold_command = None if automation else new_sp
        room.pause_while_away = self._away_condition()
        details: dict[str, Any] = {"setpoint": new_sp, "until": until.isoformat()}
        if automation:
            details["automation"] = automation
            async_report_conflict(self.hass, automation, rc.climate, rc.name)
        self._log(room_id, rc, "paused", None, room.pause_reason, details)

    # ------------------------------------------------------------- away mode

    def _away_condition(self) -> bool:
        """True when the configured presence says nobody is home."""
        if self.away_switch:
            st = self.hass.states.get(self.away_switch)
            if st is not None and st.state == "on":
                return True
        if self.away_persons:
            states = [self.hass.states.get(p) for p in self.away_persons]
            known = [s for s in states if s is not None and s.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)]
            # Only "away" when every person is known and none is home.
            if known and len(known) == len(self.away_persons) and all(s.state != "home" for s in known):
                return True
        return False

    @property
    def away(self) -> bool:
        if not self._away_condition():
            self._away_since = None
            return False
        now = dt_util.utcnow()
        if self._away_since is None:
            self._away_since = now
        return now - self._away_since >= self.away_delay

    @callback
    def set_mode(self, mode: str) -> None:
        self.state.mode = mode
        if mode == "active" and self.store is not None:
            self.store.set_activated(dt_util.now().date())

    async def async_hand_back(self, reason: str) -> list[str]:
        """Give the thermostats back to their own program.

        Called when automatic control is switched off or the integration is
        removed. Without it a thermostat would keep the last temperature the
        control set (with Tado: a manual overlay that never ends). A
        thermostat that offers the mode "auto" (its own schedule) is set to
        it; others are left as they are. Never raises: a failing thermostat
        must not stop the others.
        """
        done: list[str] = []
        for room_id, rc in self.rooms.items():
            st = self.hass.states.get(rc.climate) if rc.climate else None
            if st is None or "auto" not in (st.attributes.get("hvac_modes") or []) or st.state == "auto":
                continue
            context = Context()
            self._contexts.append(context.id)
            try:
                await self.hass.services.async_call(
                    "climate", "set_hvac_mode", {"entity_id": rc.climate, "hvac_mode": "auto"},
                    blocking=True, context=context,
                )
                done.append(rc.climate)
                room = self.state.room(room_id)
                room.last_command = None
                self._log(room_id, rc, "hand_back", None, reason, {"hvac_mode": "auto"})
            except Exception as err:  # noqa: BLE001 - one failing thermostat must not stop the rest
                _LOGGER.warning("Could not give %s back to its own schedule: %s", rc.climate, err)
        return done

    # ------------------------------------------------------------- evaluation

    def comfort_state(self, rc: RoomConfig) -> tuple[bool | None, datetime | None, str | None]:
        """(comfort now, next change, source) from time entities or a schedule.

        Order: time entities (the most specific choice, for example a sleep
        coach that moves the bedtime every day), then the room's own weekly
        schedule made in the panel, then a Home Assistant schedule helper. A
        source that gives no usable answer does not block the next one.
        """
        info = self.comfort_info(rc)
        return info["on"], info["next"], info["source"]

    def comfort_info(self, rc: RoomConfig) -> dict[str, Any]:
        """Comfort state plus the details the panel shows, per source."""
        info: dict[str, Any] = {"on": None, "next": None, "source": None, "start": None, "end": None, "problems": []}
        if rc.comfort_start and rc.comfort_end:
            start = parse_time_of_day(getattr(self.hass.states.get(rc.comfort_start), "state", None))
            end = parse_time_of_day(getattr(self.hass.states.get(rc.comfort_end), "state", None))
            if start is not None and end is not None:
                on, nxt = comfort_window(dt_util.now(), start, end)
                info.update(
                    on=on,
                    next=dt_util.as_utc(nxt),
                    source="times",
                    start=start.strftime("%H:%M"),
                    end=end.strftime("%H:%M"),
                )
                return info
            info["problems"].append("times_unreadable")
        week = self.own_schedule(rc.room_id)
        if week is not None:
            on, nxt = weekly_state(dt_util.now(), week)
            info.update(on=on, next=dt_util.as_utc(nxt) if nxt else None, source="own")
            return info
        if rc.schedule:
            sched = self.hass.states.get(rc.schedule)
            if sched is not None and sched.state in ("on", "off"):
                info.update(on=sched.state == "on", next=self._schedule_next_event(sched), source="schedule")
                return info
            info["problems"].append("schedule_missing" if sched is None else "schedule_unavailable")
        if rc.presence and self.state.room(rc.room_id).heat_on_presence:
            # Only presence: never comfort by the clock, comfort when occupied.
            info.update(on=False, next=None, source="presence")
            return info
        if info["problems"]:
            info["source"] = "times" if "times_unreadable" in info["problems"] else "schedule"
        return info

    def has_comfort_source(self, rc: RoomConfig) -> bool:
        return bool(
            rc.schedule
            or (rc.comfort_start and rc.comfort_end)
            or self.own_schedule(rc.room_id) is not None
            or (rc.presence and self.state.room(rc.room_id).heat_on_presence)
        )

    def occupied(self, rc: RoomConfig, room: RoomControl, now: datetime) -> bool | None:
        """Is the room in use? True, False, or None (no sensor, or not sure yet).

        Motion sensors switch on for a minute or two at each movement, also
        when someone sits still on the sofa. So a stay is not "sensor on for
        five minutes" but "detections spread over at least ``presence_delay``
        minutes": someone walking through once does not start the heating,
        someone who stays does. The stay ends when there has been no detection
        for ``absence_delay`` minutes. In between the answer is None, so
        neither rule acts.
        """
        if not rc.presence:
            return None
        # Several sensors in one room: someone is there when any of them sees
        # them. A sensor that does not see you (behind a cupboard, sitting
        # still at the desk) does not make the room empty.
        states = [st for e in rc.presence if (st := self.hass.states.get(e)) is not None and st.state in ("on", "off")]
        if not states:
            return None
        on = [st for st in states if st.state == "on"]
        absence = timedelta(minutes=room.absence_delay_min)
        if on:
            if room.last_seen is None or now - room.last_seen >= absence:
                # a new stay (after a restart: from when a sensor switched on)
                room.first_seen = min(st.last_changed for st in on) if room.last_seen is None else now
            room.last_seen = now
        elif room.last_seen is None:
            room.last_seen = max(st.last_changed for st in states)  # after a restart: last detection
        if now - room.last_seen >= absence:
            room.first_seen = None
            return False
        if room.first_seen is not None and room.last_seen - room.first_seen >= timedelta(
            minutes=room.presence_delay_min
        ):
            return True
        return None

    def own_schedule(self, room_id: str) -> list[list[list[str]]] | None:
        return self.store.schedule(room_id) if self.store is not None else None

    async def async_set_own_schedule(self, room_id: str, week: list[list[list[str]]] | None) -> None:
        """Save (or remove, with None) a room's own weekly schedule and act on it."""
        if self.store is None:
            raise RuntimeError("No store")
        await self.store.async_set_schedule(room_id, week)
        await self.async_evaluate(urgent_room=room_id)

    def _next_schedule_change(self, rc: RoomConfig) -> datetime | None:
        return self.comfort_info(rc)["next"]

    @staticmethod
    def _schedule_next_event(st) -> datetime | None:
        nxt = st.attributes.get("next_event")
        if isinstance(nxt, datetime):
            return nxt
        if isinstance(nxt, str):
            return dt_util.parse_datetime(nxt)
        return None

    def build_input(self, room_id: str, rc: RoomConfig, profile) -> ControlInput:
        room = self.state.room(room_id)
        now = dt_util.utcnow()
        schedule_on, next_change, _source = self.comfort_state(rc)
        climate = self.hass.states.get(rc.climate) if rc.climate else None
        available = climate is not None and climate.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
        thermostat_temp = _float(climate.attributes.get("current_temperature")) if climate else None

        def trusted(entity_id: str, check_analysis: bool) -> float | None:
            st = self.hass.states.get(entity_id)
            value = _float(st.state) if st is not None else None
            if value is None or now - st.last_changed >= ROOM_SENSOR_STALE:
                return None  # stuck on one value (e.g. empty battery) or no value
            if check_analysis and _frozen_in_analysis(profile, entity_id, now):
                return None
            return value

        # Everything that measures this room: the thermostat, other
        # thermostats (radiator heads) in the same area, and the room sensors.
        parts: list[dict[str, Any]] = []
        if thermostat_temp is not None:
            parts.append({"entity_id": rc.climate, "kind": "thermostat", "value": thermostat_temp})
        for other in self._area_climates(rc):
            st = self.hass.states.get(other)
            v = _float(st.attributes.get("current_temperature")) if st is not None else None
            if v is not None:
                parts.append({"entity_id": other, "kind": "thermostat", "value": v})
        sensors = ([rc.temperature] if rc.temperature else []) + list(rc.extra_temperatures)
        has_room_sensor = False
        for i, sensor in enumerate(sensors):
            st = self.hass.states.get(sensor)
            raw = _float(st.state) if st is not None else None
            has_room_sensor = has_room_sensor or raw is not None
            value = trusted(sensor, check_analysis=i == 0 and sensor == rc.temperature)
            parts.append({"entity_id": sensor, "kind": "sensor", "value": raw, "trusted": value is not None})
        # What the control regulates on:
        # - no trusted room sensor and only one thermostat: the thermostat;
        # - otherwise, with "average" on: the mean of all trusted readings;
        # - "average" off: the thermostat only (the rest is for information).
        usable = [p["value"] for p in parts if p["kind"] == "thermostat" or p.get("trusted")]
        if room.compensate and len(usable) > 1:
            temp, basis = round(sum(usable) / len(usable), 2), "average"
        elif thermostat_temp is not None:
            temp, basis = thermostat_temp, "thermostat"
        else:
            trusted_sensors = [p["value"] for p in parts if p.get("trusted")]
            temp = round(sum(trusted_sensors) / len(trusted_sensors), 2) if trusted_sensors else None
            basis = "room"
        # Room sensors configured but none usable (all stuck): not ok.
        room_sensor_ok = not sensors or any(p.get("trusted") for p in parts if p["kind"] == "sensor")
        for p in parts:
            p["name"] = (st.name if (st := self.hass.states.get(p["entity_id"])) is not None else p["entity_id"])
        room.reading = {
            "thermostat": thermostat_temp,
            "room": next((p["value"] for p in parts if p["kind"] == "sensor"), None),
            "room_ok": room_sensor_ok,
            "reference": temp,
            "basis": basis,
            "parts": parts,
        }
        # A window or door counts as open once one has been open for
        # ``window_delay`` minutes: walking through a door does not switch the
        # heating down. When everything is closed again, the program resumes
        # at once.
        open_since = [
            s.last_changed for w in rc.windows if (s := self.hass.states.get(w)) is not None and s.state in BINARY_ON
        ]
        room.window_open_since = min(open_since) if open_since else None
        window_open = room.window_open_since is not None and now - room.window_open_since >= timedelta(
            minutes=room.window_delay_min
        )

        def val(name: str):
            v = getattr(profile, name, None) if profile is not None else None
            return v

        occupied = room.occupied = self.occupied(rc, room, now)
        rec = val("recovery_minutes_per_degree")
        cool = val("cooling_rate")
        safe = val("min_safe_temperature")
        return ControlInput(
            now=now,
            schedule_on=schedule_on,
            next_change=next_change,
            current_temperature=temp,
            current_setpoint=_float(climate.attributes.get(ATTR_TEMPERATURE)) if climate else None,
            comfort=room.comfort,
            eco=room.eco,
            max_temperature=self.state.max_temperature,
            # Only a reasonably certain estimate may lift the eco temperature.
            safe_floor=safe.value
            if safe is not None
            and safe.is_known
            and safe.value <= 21.0
            and safe.confidence.value in ("medium", "high")
            else None,
            window_open=window_open,
            away=self.away,
            occupied=occupied,
            summer=self.season == "summer",
            heat_on_presence=room.heat_on_presence,
            eco_on_absence=room.eco_on_absence,
            recovery_min_per_degree=rec.value if rec is not None and rec.is_known else None,
            recovery_confidence=rec.confidence.value if rec is not None and rec.is_known else None,
            cooling_rate=cool.value if cool is not None and cool.is_known else None,
            cooling_confidence=cool.confidence.value if cool is not None and cool.is_known else None,
            allowed_drop=room.allowed_drop,
            max_setback=room.max_setback or None,
            default_preheat=timedelta(minutes=self.state.default_preheat_min),
            step=_float(climate.attributes.get("target_temp_step")) or 0.5 if climate else 0.5,
            thermostat_available=available,
            compensate=room.compensate and has_room_sensor,
            thermostat_temperature=thermostat_temp,
            room_sensor_ok=room_sensor_ok,
            max_offset=self.state.max_offset,
            thermostat_min=(_float(climate.attributes.get("min_temp")) or 5.0) if climate else 5.0,
            thermostat_max=(_float(climate.attributes.get("max_temp")) or 25.0) if climate else 25.0,
            preheat_for=room.preheat_for,
            coast_for=room.coast_for,
        )

    def _profile(self, room_id: str):
        data = self.entry.runtime_data.coordinator.data
        if data is None:
            return None
        return next((p for p in data.rooms if p.room_id == room_id), None)

    @property
    def analysis_ready(self) -> bool:
        """True once the first analysis is in, or 15 minutes after the start.

        The time limit makes sure a failing analysis never blocks control.
        """
        if self.entry.runtime_data.coordinator.data is not None:
            return True
        return dt_util.utcnow() - self._started_at >= STARTUP_HOLD

    @property
    def season(self) -> str:
        """The season the control acts on: 'heating' or 'summer'."""
        if self.state.season_mode in ("heating", "summer"):
            return self.state.season_mode
        data = self.entry.runtime_data.coordinator.data
        mean = getattr(getattr(data, "outdoor_mean_72h", None), "value", None)
        limit = getattr(data, "heating_limit", None)
        details = getattr(data, "heating_limit_details", None) or {}
        # Only a model that predicts new days well may move the summer switch;
        # otherwise the fixed, predictable 14.5-16.5 °C band is used. Comfort
        # protection in summer applies either way.
        learned = (
            limit.value
            if limit is not None and limit.is_known and details.get("fitness") == "control"
            else None
        )
        self.state.season_active = season_from_outdoor(mean, self.state.season_active, learned)
        return self.state.season_active

    async def async_evaluate(self, urgent_room: str | None = None) -> None:
        """Decide for every room. ``urgent_room`` skips the minimum interval
        for that room, for an explicit user action such as a schedule edit.

        Runs one at a time. A request while one is running is not queued
        once per sensor update: it makes the running one go round once more,
        with the newest states.
        """
        if self._eval_lock.locked() and urgent_room is None:
            self._eval_again = True
            return
        async with self._eval_lock:
            while True:
                self._eval_again = False
                await self._evaluate(urgent_room)
                urgent_room = None
                if not self._eval_again:
                    break

    async def _evaluate(self, urgent_room: str | None) -> None:
        now = dt_util.utcnow()
        today = dt_util.as_local(now).date()
        if self.state.changes_day != today:
            self.state.changes_day, self.state.changes_today = today, 0
        inputs: dict[str, ControlInput] = {}
        for room_id, rc in self.rooms.items():
            room = self.state.room(room_id)
            if not rc.climate or not self.has_comfort_source(rc):
                room.decision = Decision(None, "not_configured")
                continue
            inputs[room_id] = self.build_input(room_id, rc, self._profile(room_id))
        # Meestook-bescherming: a room with a radiator without thermostat
        # head gets hot water whenever any room asks heat. While it is more
        # than 1 °C above its own target, the other rooms warm up in steps of
        # half a degree: a small difference makes an OpenTherm boiler send
        # cooler water, so that radiator gives off less.
        self.state.bypass_hot = [
            rc.name
            for room_id, rc in self.rooms.items()
            if rc.uncontrolled_radiator
            and (inp := inputs.get(room_id)) is not None
            and inp.current_temperature is not None
            and (target := decide(inp).setpoint) is not None
            and inp.current_temperature - target > BYPASS_MARGIN
        ]
        need: list[str] = []
        dhw_rooms = set((self.store.boiler if self.store is not None else {}).get("dhw_rooms") or [])
        for room_id, rc in self.rooms.items():
            if room_id not in inputs:
                continue
            room = self.state.room(room_id)
            inp = inputs[room_id]
            if self.state.bypass_hot and not rc.uncontrolled_radiator:
                inp = replace(inp, ramp_step=BYPASS_RAMP_STEP)
            decision = self._no_effect_guard(room_id, rc, room, inp, decide(inp), now)
            if room_id in dhw_rooms and self._needs_hot_water(inp, decision, now):
                need.append(rc.name)
            previous = room.decision.reason if room.decision else None
            room.decision = decision
            # Hysteresis state for the next decision: what the room started
            # for. Anything else (window, away, a pause, ...) ends it.
            room.preheat_for = (
                (room.preheat_for if decision.details.get("held") else inp.next_change)
                if decision.reason == "preheat"
                else None
            )
            room.coast_for = (
                (room.coast_for if decision.details.get("held") else inp.next_change)
                if decision.reason == "coast"
                else None
            )
            soft_change = previous is not None and decision.reason != previous and {
                decision.reason, previous
            } <= EVERYDAY_REASONS
            if soft_change:
                recently = room.reason_changed_at is not None and now - room.reason_changed_at < timedelta(
                    minutes=self.state.min_interval_min
                )
                room.reason_changed_at = now
            else:
                recently = False
            self._check_window_alert(room_id, rc, inp)
            self._check_airing(room_id, rc, room, inp)
            if room.paused_until and (
                now >= room.paused_until or (room.pause_while_away and not self._away_condition())
            ):
                # Ended, or set while everybody was away and someone is home
                # again: a thermostat switched off by a "leaving home"
                # automation must not keep the room cold after coming home.
                room.paused_until = room.pause_reason = None
                room.pause_while_away = False
                room.override = room.hold_command = None
            if self.state.mode != "active" or not room.enabled or decision.setpoint is None:
                continue
            if not self.analysis_ready and decision.reason not in ("window_open", "away", "summer"):
                # Just started: without the first analysis the learned values
                # (coasting, preheating, frozen sensors) are unknown, and room
                # sensors may still be unavailable. Acting now would undo a
                # good setting (e.g. raise a coasting room back to comfort).
                continue
            if room.paused_until:
                held = self._held_decision(inp, room, decision)
                climate = self.hass.states.get(rc.climate)
                if climate is not None and climate.state == "off":
                    held = None  # switched off by hand: never switched back on from here
                if held is not None:
                    # A hand-set value holds, but an open window or door still
                    # turns the heating down; closed again: the hand value.
                    room.decision = held
                    command = held.command if held.command is not None else held.setpoint
                    just_sent = (
                        room.last_command is not None
                        and room.last_command_at is not None
                        and abs(room.last_command - command) < 0.05
                        and now - room.last_command_at < ECHO_WINDOW
                    )
                    if not just_sent:  # a cloud thermostat reports late: do not repeat it meanwhile
                        await self._apply(room_id, rc, room, inp, held, True)
                continue
            # Window opened/closed or everybody left/came home: act at once.
            # Also when the reason changes (e.g. eco -> comfort because a
            # comfort time was just set): that is a new decision, not a
            # small correction the minimum interval is meant to slow down.
            # An everyday change (eco -> comfort at the start of a block) acts
            # at once, but only once per minimum interval: a second change
            # within it (comfort -> eco -> comfort) waits like any other.
            urgent = room_id == urgent_room or (
                previous is not None and decision.reason != previous and not recently
            ) or bool(
                {"window_open", "away", "presence", "absent", "summer", "summer_cold", "no_effect"} & {decision.reason, previous}
            )
            await self._apply(room_id, rc, room, inp, decision, urgent)
        self.state.dhw_rooms_need = need
        await self._dhw_refresh_profile(now)
        await self._dhw_control()
        self._notify()

    @staticmethod
    def _needs_hot_water(inp: ControlInput, d: Decision, now: datetime) -> bool:
        """A room linked to hot water is (about to be) in its comfort time."""
        if d.reason in ("comfort", "preheat", "presence", "coast"):
            return True
        if inp.schedule_on is False and inp.next_change is not None:
            return timedelta(0) <= inp.next_change - now <= DHW_ROOM_LEAD
        return False

    # ------------------------------------------------------------- hot water

    def _dhw_time(self, value: str | None):
        if not value:
            return None
        if "." in value:  # an entity holding a time (e.g. the sleep coach's bedtime)
            return parse_time_of_day(getattr(self.hass.states.get(value), "state", None))
        return parse_time_of_day(value)

    def dhw_status(self) -> dict[str, Any]:
        """Should hot water be off now, and why (for the panel)."""
        cfg = self.store.boiler if self.store is not None else {}
        start, end = self._dhw_time(cfg.get("dhw_off_start")), self._dhw_time(cfg.get("dhw_off_end"))
        in_window = None
        next_change = None
        if start is not None and end is not None and start != end:
            in_window, nxt = comfort_window(dt_util.now(), start, end)
            next_change = dt_util.as_utc(nxt).isoformat()
        away = bool(cfg.get("dhw_away_off")) and self.away
        data = self.store.data if self.store is not None else {}
        smart = bool(cfg.get("dhw_smart"))
        profile = self._dhw_profile
        learned = profile.needed(dt_util.now()) if smart and profile is not None else None
        # Smart: off when the learned habits say nobody uses hot water this
        # hour or the next. Too little data (None): leave it on.
        idle = smart and learned is False
        room_need = list(self.state.dhw_rooms_need)
        return {
            "off_window": [start.strftime("%H:%M"), end.strftime("%H:%M")] if start and end else None,
            "in_window": in_window,
            "away": away,
            "smart": smart,
            "learned_need": learned,
            "learned_days": profile.days if profile is not None else 0,
            "learned_hours": profile.hours() if profile is not None else None,
            "room_need": room_need,
            "idle": idle,
            "want_off": (bool(in_window) or away or idle) and not room_need,
            "switched_off": data.get("dhw_prev") is not None,
            "override": bool(data.get("dhw_override")),
            "next_change": next_change,
            "active": self.state.mode == "active",
            # automatic switching disabled (audit HO-A-041): never "want off"
            "disabled": not DHW_CONTROL_ENABLED,
        } if DHW_CONTROL_ENABLED else {
            "off_window": [start.strftime("%H:%M"), end.strftime("%H:%M")] if start and end else None,
            "in_window": in_window, "away": away, "smart": smart, "learned_need": learned,
            "learned_days": profile.days if profile is not None else 0,
            "learned_hours": profile.hours() if profile is not None else None,
            "room_need": room_need, "idle": False, "want_off": False,
            "switched_off": data.get("dhw_prev") is not None, "override": False,
            "next_change": None, "active": self.state.mode == "active", "disabled": True,
        }

    async def _dhw_restore(self) -> None:
        """Hot water switched off by this integration goes back to its previous mode.

        Whatever the control mode: with automatic hot water disabled nothing
        may stay off because of an earlier decision. When the water heater is
        unavailable it is tried again at the next evaluation.
        """
        data = self.store.data
        prev = data.get("dhw_prev")
        if prev is None:
            return
        entity = self.store.boiler.get("dhw_entity")
        st = self.hass.states.get(entity) if entity else None
        if entity and (st is None or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN)):
            return
        if st is not None and st.state == "off":
            await self._set_dhw(entity, prev, "dhw_on")
        data["dhw_prev"] = None
        data["dhw_override"] = False
        self.store.save()

    async def _dhw_control(self) -> None:
        """Switch hot water off in the chosen window (and when away), and back.

        Only in "active" mode. The mode before switching off is remembered and
        restored afterwards. If someone switches hot water on during the
        window, that is respected until the window ends.
        """
        if self.store is not None and not DHW_CONTROL_ENABLED:
            await self._dhw_restore()
            return
        if self.store is None or self.state.mode != "active":
            return
        cfg = self.store.boiler
        entity = cfg.get("dhw_entity")
        st = self.hass.states.get(entity) if entity else None
        if st is None or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        status = self.dhw_status()
        data = self.store.data
        prev = data.get("dhw_prev")
        if status["want_off"]:
            if data.get("dhw_override"):
                return
            if prev is None and st.state != "off":
                data["dhw_prev"] = st.state
                await self._set_dhw(entity, "off", "dhw_off")
            elif prev is not None and st.state != "off":
                data["dhw_override"] = True  # switched on by hand during the window
                self.store.save()
            return
        data["dhw_override"] = False
        if prev is not None:
            data["dhw_prev"] = None
            if st.state == "off":
                await self._set_dhw(entity, prev, "dhw_on")
        self.store.save()

    async def _dhw_refresh_profile(self, now: datetime) -> None:
        """Relearn the hot water habits once an hour (smart hot water only)."""
        cfg = self.store.boiler if self.store is not None else {}
        if not cfg.get("dhw_smart") or not cfg.get("water_entity"):
            self._dhw_profile = None
            return
        # A different water sensor (or type) means a different history:
        # relearn at once instead of waiting an hour (audit HO-A-088).
        key = (cfg.get("water_entity"), cfg.get("water_kind"), cfg.get("power_entity"))
        if key != getattr(self, "_dhw_profile_key", None):
            self._dhw_profile_key = key
            self._dhw_profile_at = None
        if self._dhw_profile_at is not None and now - self._dhw_profile_at < timedelta(hours=1):
            return
        self._dhw_profile_at = now
        try:
            self._dhw_profile = await self._dhw_learn(cfg, now)
        except Exception as err:  # noqa: BLE001 - learning must never stop control
            _LOGGER.debug("Could not learn hot water habits: %s", err)

    async def _dhw_learn(self, cfg: dict[str, Any], now: datetime):
        from homeassistant.components.recorder import get_instance, statistics

        from .boiler_data import water_kind
        from .heating_core.analytics.boiler import hot_water_profile
        from .heating_core.analytics.water import hourly_liters

        water, power = cfg["water_entity"], cfg.get("power_entity")
        ids = {water} | ({power} if power else set())
        start = now - DHW_LEARN_PERIOD
        stats = await get_instance(self.hass).async_add_executor_job(
            statistics.statistics_during_period, self.hass, start, now, ids, "hour", None, {"change", "mean"}
        )
        # one reading of the water sensor for every analysis: a meter has an
        # hourly change, a flow sensor an hourly mean rate (audit HO-A-080)
        kind, _source = water_kind(self.hass, water, cfg.get("water_kind"))
        watts = {r["start"]: r.get("mean") for r in stats.get(power, [])} if power else {}

        def as_dt(v):
            return dt_util.utc_from_timestamp(v) if isinstance(v, (int, float)) else v

        raw = [(r["start"], r.get("change"), r.get("mean")) for r in stats.get(water, [])]
        rows = [
            (dt_util.as_local(as_dt(t)), liters, watts.get(t))
            for t, liters in hourly_liters(raw, kind)
        ]
        return hot_water_profile(rows)

    async def _set_dhw(self, entity: str, mode: str, reason: str) -> None:
        try:
            await self.hass.services.async_call(
                "water_heater", "set_operation_mode", {"entity_id": entity, "operation_mode": mode}, blocking=True
            )
            self.store.save()
            self.state.log.appendleft({
                "time": dt_util.utcnow().isoformat(), "room_id": None, "room": "Warm water",
                "action": "set_dhw", "setpoint": None, "reason": reason, "details": {"mode": mode},
            })
        except Exception as err:  # noqa: BLE001 - a failing water heater must not stop room control
            _LOGGER.warning("Could not set hot water to %s: %s", mode, err)

    async def _apply(
        self, room_id: str, rc: RoomConfig, room: RoomControl, inp: ControlInput, d: Decision, urgent: bool
    ) -> None:
        climate = self.hass.states.get(rc.climate)
        if climate is None:
            return
        is_off = climate.state == "off"
        current = inp.current_setpoint
        command = d.command if d.command is not None else d.setpoint
        if not is_off and current is not None and abs(current - command) < 0.05:
            room.last_command = command  # already right; remember for override detection
            room.last_target, room.last_reason = d.setpoint, d.reason
            return
        if (
            not is_off
            and current is not None
            and d.compensation in ("applied", "clamped")
            and room.last_target == d.setpoint
            and room.last_reason == d.reason
            and abs(current - command) < COMPENSATION_DEADBAND
        ):
            return  # only the compensation drifted a little: not worth an API call
        now = dt_util.utcnow()
        if (
            room.last_command_at
            and not urgent
            and now - room.last_command_at < timedelta(minutes=self.state.min_interval_min)
        ):
            return
        if self.state.changes_today >= self.state.max_changes_per_day:
            if room.pause_reason != "daily_limit":
                room.pause_reason = "daily_limit"
                self._log(room_id, rc, "skipped", d.setpoint, "daily_limit", {})
            return
        data: dict[str, Any] = {"entity_id": rc.climate, ATTR_TEMPERATURE: command}
        modes = climate.attributes.get("hvac_modes") or []
        if is_off and "heat" in modes:
            data["hvac_mode"] = "heat"
        context = Context()
        self._contexts.append(context.id)
        room.last_command, room.last_command_at = command, now
        room.recent_commands.append((command, now))
        room.last_target, room.last_reason = d.setpoint, d.reason
        self.state.changes_today += 1
        try:
            await self.hass.services.async_call("climate", "set_temperature", data, blocking=True, context=context)
        except Exception as err:  # noqa: BLE001 - a failing thermostat must not stop the loop
            _LOGGER.warning("Could not set %s to %s: %s", rc.climate, d.setpoint, err)
            self._log(room_id, rc, "error", command, d.reason, {"error": str(err)})
            return
        self._log(
            room_id,
            rc,
            "set",
            command,
            d.reason,
            {"from": current, "room_target": d.setpoint, "offset": d.offset, "compensation": d.compensation, **d.details},
        )

    def _check_window_alert(self, room_id: str, rc: RoomConfig, inp: ControlInput) -> None:
        climate = self.hass.states.get(rc.climate) if rc.climate else None
        heating = climate is not None and climate.attributes.get("hvac_action") in ("heating", "preheating")
        if not inp.window_open:
            self._window_since.pop(room_id, None)
            if self.notifier is not None:
                self.notifier.resolve(f"window:{room_id}")
            return
        # count from the moment the window really opened, not from the end of the delay
        since = self._window_since.setdefault(
            room_id, self.state.room(room_id).window_open_since or dt_util.utcnow()
        )
        if heating and dt_util.utcnow() - since >= WINDOW_ALERT_AFTER and self.notifier is not None:
            minutes = int((dt_util.utcnow() - since).total_seconds() // 60)
            self.hass.async_create_task(
                self.notifier.async_alert("window", f"window:{room_id}", {"room": rc.name, "minutes": minutes}),
                eager_start=True,
            )

    def _check_airing(self, room_id: str, rc: RoomConfig, room: RoomControl, inp: ControlInput) -> None:
        """Tell the user when an opened window or door may be closed again.

        At opening the target is the temperature the room should have now:
        comfort inside a comfort period, eco outside it. A room that was
        warmer than that (a 23 °C living room with the balcony door open) is
        aired when it has cooled to the target. A room that was already at or
        below it (airing for fresh air) is aired after a 1 °C drop, but never
        below eco. One message per opening; closing ends the session.
        """
        t = inp.current_temperature
        if room.window_open_since is None:
            if room.airing is not None and self.notifier is not None:
                self.notifier.resolve(room.airing["key"])
            room.airing = None
            return
        if t is None:
            return
        if room.airing is None or room.airing["since"] != room.window_open_since.isoformat():
            target = room.comfort if inp.schedule_on else room.eco
            threshold = target if t > target + 0.3 else max(room.eco, t - AIRING_FRESH_AIR_DROP)
            room.airing = {
                "since": room.window_open_since.isoformat(),
                "start_temp": t,
                "target": round(threshold, 1),
                "done": False,
                "key": f"airing:{room_id}:{int(room.window_open_since.timestamp())}",
            }
            return
        if room.airing["done"] or t > room.airing["target"]:
            return
        room.airing["done"] = True
        if self.notifier is None:
            return
        opening = ", ".join(
            (st.name if (st := self.hass.states.get(w)) is not None else w)
            for w in rc.windows
            if (st := self.hass.states.get(w)) is not None and st.state in BINARY_ON
        ) or ("het raam" if self.hass.config.language.startswith("nl") else "the window")
        self.hass.async_create_task(
            self.notifier.async_alert(
                "airing",
                room.airing["key"],
                {"room": rc.name, "temp": _fmt1(t, self.hass), "target": _fmt1(room.airing["target"], self.hass),
                 "opening": opening},
            ),
            eager_start=True,
        )

    def _log(self, room_id: str, rc: RoomConfig, action: str, setpoint, reason: str, details: dict) -> None:
        entry = {
            "time": dt_util.utcnow().isoformat(),
            "room_id": room_id,
            "room": rc.name,
            "action": action,
            "setpoint": setpoint,
            "reason": reason,
            "details": details,
        }
        self.state.log.appendleft(entry)
        self.hass.bus.async_fire(EVENT_CONTROL_ACTION, entry)
        alert = action == "error" or (action == "skipped" and reason == "daily_limit") or (
            action == "protect" and reason == "no_effect"
        )
        if alert and self.notifier is not None:
            self.hass.async_create_task(
                self.notifier.async_alert("control", f"control:{reason}", {"room": rc.name, "reason": reason}),
                eager_start=True,
            )
        _LOGGER.info("%s %s %s (%s)", rc.name, action, setpoint, reason)

    @callback
    def _area_climates(self, rc: RoomConfig) -> list[str]:
        """Other thermostats (e.g. separate radiator heads) in the room's area."""
        if not rc.area_id:
            return []
        ent_reg = er.async_get(self.hass)
        dev_reg = dr.async_get(self.hass)
        found: list[str] = []
        entries = list(er.async_entries_for_area(ent_reg, rc.area_id))
        for device in dr.async_entries_for_area(dev_reg, rc.area_id):
            entries += [e for e in er.async_entries_for_device(ent_reg, device.id) if e.area_id is None]
        for e in entries:
            if e.domain == "climate" and e.entity_id != rc.climate and not e.disabled_by and e.entity_id not in found:
                found.append(e.entity_id)
        return found

    def _heat_request_full(self, rc: RoomConfig) -> bool:
        """Is the thermostat asking (nearly) full heat right now?"""
        st = self.hass.states.get(rc.heat_demand) if rc.heat_demand else None
        if st is not None and st.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            value = _float(st.state)
            if value is not None:
                return value >= NO_EFFECT_MIN_DEMAND
            return st.state == "on"
        climate = self.hass.states.get(rc.climate) if rc.climate else None
        return climate is not None and climate.attributes.get("hvac_action") == "heating"

    def _no_effect_guard(
        self, room_id: str, rc: RoomConfig, room: RoomControl, inp: ControlInput, d: Decision, now: datetime
    ) -> Decision:
        """Stop asking heat for a room whose radiator gives none.

        Three hours of (nearly) full heat request while the room stays at
        least 0.5 °C below the target and warms less than 0.3 °C: no hot water
        reaches the radiator. The boiler then runs for nothing (and warms
        rooms with an open radiator). For six hours the thermostat gets a
        target just below the room temperature, then the control tries again.
        Open window, away and summer go first; "resume" ends it at once.
        """
        t = inp.current_temperature
        if room.no_effect_until is not None:
            if now >= room.no_effect_until:
                room.no_effect_until = room.full_since = None
            elif d.setpoint is not None and t is not None and d.reason not in ("window_open", "away", "summer"):
                # Never below the lowest safe temperature against damp and
                # mould (audit HO-A-040): the diagnosis "no effect" can be
                # wrong (a radiator that is only slow in hard frost), and
                # then the room must not be left to cool past that limit.
                safe = inp.safe_floor if inp.safe_floor is not None else inp.thermostat_min
                target = max(inp.thermostat_min, safe, math.floor((t - 1.0) / inp.step) * inp.step)
                if target >= t:
                    return d  # at or below the safe limit: keep asking heat
                return Decision(
                    round(target, 2), "no_effect", floor=d.floor, command=round(target, 2),
                    compensation="off", details={"until": room.no_effect_until.isoformat()},
                )
            return d
        wants_heat = d.setpoint is not None and t is not None and d.setpoint - t >= 0.5
        if not wants_heat or not self._heat_request_full(rc):
            room.full_since = room.full_start_temp = None
            return d
        if room.full_since is None:
            room.full_since, room.full_start_temp = now, t
            return d
        if t - (room.full_start_temp or t) >= 0.3:
            room.full_since, room.full_start_temp = now, t  # it does warm up: start counting again
            return d
        if now - room.full_since >= NO_EFFECT_AFTER:
            room.no_effect_until = now + NO_EFFECT_PAUSE
            self._log(room_id, rc, "protect", None, "no_effect", {
                "hours": round((now - room.full_since).total_seconds() / 3600, 1),
                "start_temp": room.full_start_temp, "temp": t, "until": room.no_effect_until.isoformat(),
            })
            return self._no_effect_guard(room_id, rc, room, inp, d, now)
        return d

    @staticmethod
    def _held_decision(inp: ControlInput, room: RoomControl, decision: Decision) -> Decision | None:
        """What a room paused by a hand-set value should get now, or None to leave it.

        Only for values set by hand (panel or the thermostat's own app), not
        for a change by another automation. An open window or door (after its
        delay) wins; otherwise the hand-set value, re-sent if something else
        (such as the window) changed the thermostat.
        """
        if room.pause_reason == "override" and room.override is not None:
            if decision.reason == "window_open":
                return decision
            return compensate(inp, Decision(room.override, "override"))
        if room.pause_reason == "manual_change" and room.hold_command is not None:
            if decision.reason == "window_open":
                return decision
            d = Decision(room.hold_command, "manual_change", command=room.hold_command, compensation="off")
            return d
        return None

    def resume(self, room_id: str) -> None:
        room = self.state.room(room_id)
        room.paused_until = room.pause_reason = None
        room.no_effect_until = room.full_since = None
        room.override = room.hold_command = None
        # The user asked for it: act at once, not after the minimum interval.
        self.hass.async_create_task(self.async_evaluate(urgent_room=room_id), eager_start=True)

    async def async_override(self, room_id: str, temperature: float) -> float:
        """The user sets a room temperature in the panel ("now warmer/cooler").

        With automatic control active, the room keeps this temperature until
        its next schedule change (4 h without a schedule) and then follows the
        program again; "resume" ends it earlier. With control off or in
        shadow mode the thermostat is simply set, as from its own app.
        The value is the room temperature: with a room sensor the command
        to the thermostat gets the usual correction. Returns the value set.
        """
        rc = self.rooms[room_id]
        room = self.state.room(room_id)
        climate = self.hass.states.get(rc.climate) if rc.climate else None
        if climate is None or climate.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            raise ValueError("thermostat_unavailable")
        step = _float(climate.attributes.get("target_temp_step")) or 0.5
        lo = _float(climate.attributes.get("min_temp")) or 5.0
        hi = _float(climate.attributes.get("max_temp")) or 25.0
        target = round(round(min(max(temperature, lo), hi) / step) * step, 2)
        now = dt_util.utcnow()
        active = self.state.mode == "active" and room.enabled
        command = target
        if active:
            room.paused_until = self._next_schedule_change(rc) or (now + timedelta(hours=4))
            room.pause_reason = "override"
            room.pause_while_away = False
            d = compensate(self.build_input(room_id, rc, self._profile(room_id)), Decision(target, "override"))
            command = d.command if d.command is not None else target
        room.override, room.hold_command = target, None
        data: dict[str, Any] = {"entity_id": rc.climate, ATTR_TEMPERATURE: command}
        if climate.state == "off" and "heat" in (climate.attributes.get("hvac_modes") or []):
            data["hvac_mode"] = "heat"
        context = Context()
        self._contexts.append(context.id)
        room.last_command, room.last_command_at = command, now
        room.recent_commands.append((command, now))
        self.state.changes_today += 1  # counted, never blocked: the user asked
        await self.hass.services.async_call("climate", "set_temperature", data, blocking=True, context=context)
        self._log(room_id, rc, "set", command, "override", {"room_target": target,
                  "until": room.paused_until.isoformat() if active and room.paused_until else None})
        self._notify()
        return target
