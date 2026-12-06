"""Automatic room control: the optimizer is the only writer of the thermostats.

Runs the pure controller in ``heating_core.control`` every minute and on
relevant state changes. What it may do depends on the main switch:

* ``off``    - nothing; own tado timers run out, the tado schedule takes over.
* ``shadow`` - decide everything and log what it would write; never touches
  a device.
* ``active`` - write the thermostats.

Each room has a mode (``heating_core.control.takeover``): automatic comfort
and eco, monitor (only the safety limit) or off. Every mode except off writes
``max(desired, safety limit)``. On tado the optimizer writes overlays with a
timer and refreshes them well before they end: when Home Assistant stops, each
room falls back to the tado schedule (the safety net). Only "off" uses an
endless overlay. A setpoint change the optimizer did not make is respected
for a while (``resume_after``), unless it is below the safety limit.
"""

from __future__ import annotations

import asyncio
import csv
import io
import logging
import math
import os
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
    CONTROL_CSV,
    CONTROL_CSV_MAX_BYTES,
    CONTROL_TICK,
    DEFAULT_ABSENCE_DELAY,
    DEFAULT_ALLOWED_DROP,
    DEFAULT_COMFORT,
    DEFAULT_ECO,
    DEFAULT_HARD_MIN,
    DEFAULT_LIMIT_DROP_HOUR,
    DEFAULT_MAX_CHANGES_PER_DAY,
    DEFAULT_MAX_OFFSET,
    DEFAULT_MAX_TEMPERATURE,
    DEFAULT_MIN_INTERVAL_MIN,
    DEFAULT_OVERLAY_MIN,
    DEFAULT_PREHEAT_MIN,
    DEFAULT_PRESENCE_DELAY,
    DEFAULT_RESUME_AFTER_MIN,
    DEFAULT_WINDOW_DELAY,
    DEFAULT_WRITE_BUDGET,
    EVENT_CONTROL_ACTION,
    EXPORT_DIR,
    FOREIGN_OVERLAY_GRACE,
    LIMIT_BREACH_AFTER,
    NO_EFFECT_AFTER,
    NO_EFFECT_MIN_DEMAND,
    NO_EFFECT_PAUSE,
    OVERLAY_REFRESH_MIN,
    OWN_WRITE_GRACE,
    ROOM_SENSOR_STALE,
    STARTUP_HOLD,
    TAKEOVER_ALERT_REPEAT,
    VERIFY_AFTER,
    VERIFY_STALE_AFTER,
    WINDOW_ALERT_AFTER,
)
from .heating_core.analytics.assessment import season_from_outdoor
from .heating_core.control.controller import ControlInput, Decision, decide
from .heating_core.control.takeover import (
    Ratchet,
    apply_limit,
    budget_allows,
    needs_write,
    option_for,
    safety_limit,
    timer_period,
)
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
    #: auto (comfort/eco by schedule) / monitor (only the safety limit) / off
    mode: str = "monitor"
    #: the user picked comfort or eco: holds until the next schedule change
    hold: str | None = None
    hold_until: datetime | None = None
    hard_min: float = DEFAULT_HARD_MIN
    ratchet: Ratchet = field(default_factory=Ratchet)
    limit_computed: float | None = None  # this cycle, before the ratchet
    t_safe: float | None = None  # lowest safe temperature used for it
    #: own tado overlay ends at (None: unknown, or a thermostat without timers)
    overlay_until: datetime | None = None
    #: the thermostat is off because this room is on "off" (written once)
    off_written: bool = False
    #: last (hvac state, setpoint) seen, to notice changes from elsewhere
    seen: tuple[str, float | None] | None = None
    seen_context: str | None = None
    verify: dict[str, Any] | None = None
    force_write: bool = False
    below_limit_since: datetime | None = None
    foreign_overlay: bool = False
    changes_day: date | None = None
    changes_today: int = 0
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

    @property
    def enabled(self) -> bool:
        """Automatic comfort/eco (the former "automatic control" switch)."""
        return self.mode == "auto"

    @property
    def limit(self) -> float | None:
        return self.ratchet.active

    @property
    def option(self) -> str:
        return option_for(self.mode, self.decision.reason if self.decision else None)

    def persist(self) -> dict[str, Any]:
        return {
            "ratchet": self.ratchet.as_dict(),
            "last_command": self.last_command,
            "last_command_at": self.last_command_at.isoformat() if self.last_command_at else None,
            "overlay_until": self.overlay_until.isoformat() if self.overlay_until else None,
            "off_written": self.off_written,
            "paused_until": self.paused_until.isoformat() if self.paused_until else None,
            "pause_reason": self.pause_reason,
        }

    def restore(self, data: dict[str, Any]) -> None:
        def ts(key: str) -> datetime | None:
            value = data.get(key)
            return dt_util.parse_datetime(value) if value else None

        self.ratchet = Ratchet.from_dict(data.get("ratchet"))
        self.last_command = data.get("last_command")
        self.last_command_at = ts("last_command_at")
        self.overlay_until = ts("overlay_until")
        self.off_written = bool(data.get("off_written"))
        self.paused_until = ts("paused_until")
        self.pause_reason = data.get("pause_reason") if self.paused_until else None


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
    changes_today: int = 0  # all rooms; the limit applies per room
    #: own API writes today (the tado quota is shared with apps and Homeys)
    writes_day: date | None = None
    writes_today: int = 0
    write_budget: float = DEFAULT_WRITE_BUDGET
    overlay_min: float = DEFAULT_OVERLAY_MIN
    resume_after_min: float = DEFAULT_RESUME_AFTER_MIN
    limit_drop_hour: float = DEFAULT_LIMIT_DROP_HOUR
    log: deque = field(default_factory=lambda: deque(maxlen=200))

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


def _same(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return a is b
    return abs(a - b) < 0.05


def _fmt_sp(state: str, value: float | None, hass: HomeAssistant) -> str:
    if state == "off":
        return "uit" if hass.config.language.startswith("nl") else "off"
    return "?" if value is None else f"{_fmt1(value, hass)} °C"


def compensate_like(d: Decision, target: float, reason: str) -> Decision:
    """The same decision with another room target; the compensation offset is kept."""
    command = target + d.offset if d.offset is not None else target
    return replace(d, setpoint=target, command=round(command, 2), reason=reason)


def _awaiting(room: RoomControl, value: Any, climate, now: datetime) -> bool:
    """This value was just written: wait for the thermostat to report it.

    At least VERIFY_AFTER, and as long as Home Assistant has no reading taken
    after the write (tado reports every 5 to 30 minutes). Refreshing a timer
    before it ends is not held back by this.
    """
    if not _same(room.last_command, value) or room.last_command_at is None:
        return False
    if now - room.last_command_at < VERIFY_AFTER:
        return True
    return climate is not None and _reported(climate) <= room.last_command_at


def _reported(state) -> datetime:
    """When Home Assistant last received this state, also unchanged."""
    return getattr(state, "last_reported", None) or state.last_updated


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
        self._restore()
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
        for room_id, rc in self.rooms.items():
            if entity_id == rc.climate:
                # who changed it; the change itself is judged in async_evaluate
                self.state.room(room_id).seen_context = event.context.id
        self.hass.async_create_task(self.async_evaluate(), eager_start=True)

    # ------------------------------------------------------------- persistence

    def _restore(self) -> None:
        """Safety limits, own overlays and pauses survive a restart."""
        if self.store is None:
            return
        saved = self.store.data.get("takeover") or {}
        for room_id in self.rooms:
            if isinstance(saved.get(room_id), dict):
                self.state.room(room_id).restore(saved[room_id])
        writes = self.store.data.get("writes") or {}
        if writes.get("day"):
            self.state.writes_day = date.fromisoformat(writes["day"])
            self.state.writes_today = int(writes.get("count") or 0)

    def _persist(self) -> None:
        if self.store is None:
            return
        self.store.data["takeover"] = {rid: self.state.room(rid).persist() for rid in self.rooms}
        self.store.data["writes"] = {
            "day": self.state.writes_day.isoformat() if self.state.writes_day else None,
            "count": self.state.writes_today,
        }
        self.store.save()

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

    async def async_hand_back(self, reason: str, *, timers_too: bool = False) -> list[str]:
        """Give the thermostats back to their own program.

        Called when automatic control is switched off or the integration is
        removed. A tado room with an own overlay needs nothing when control
        stops: its timer runs out and the tado schedule takes over (that is
        the safety net); ``timers_too`` hands those back at once as well
        (removal). Other thermostats would keep the last temperature for
        good, so they go to "auto" (their own schedule) when they offer it.
        Rooms on "off" stay off. Never raises: a failing thermostat must not
        stop the others.
        """
        done: list[str] = []
        for room_id, rc in self.rooms.items():
            if self.state.room(room_id).mode == "off" or (self.uses_timer(rc) and not timers_too):
                continue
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
                room.last_command = room.overlay_until = None
                room.seen = None
                self._log(room_id, rc, "hand_back", None, reason, {"hvac_mode": "auto"})
            except Exception as err:  # noqa: BLE001 - one failing thermostat must not stop the rest
                _LOGGER.warning("Could not give %s back to its own schedule: %s", rc.climate, err)
        self._persist()
        return done

    # ------------------------------------------------------------- room modes

    @callback
    def uses_timer(self, rc: RoomConfig) -> bool:
        """tado thermostats get overlays with a timer (the fallback to the tado
        schedule); other thermostats only a setpoint, without that fallback."""
        if not rc.climate:
            return False
        entry = er.async_get(self.hass).async_get(rc.climate)
        return entry is not None and entry.platform == "tado"

    async def async_set_room_option(self, room_id: str, option: str) -> None:
        """The per-room select: comfort / eco / monitor / off."""
        room = self.state.room(room_id)
        rc = self.rooms.get(room_id)
        previous = room.mode
        if option in ("comfort", "eco"):
            room.mode = "auto"
            # holds until the next schedule change, then automatic again
            nxt = self._next_schedule_change(rc) if rc is not None else None
            room.hold, room.hold_until = option, nxt or dt_util.utcnow() + timedelta(hours=12)
        else:
            room.mode, room.hold, room.hold_until = option, None, None
        if option == "off" and previous != "off" and rc is not None and self.notifier is not None:
            self.hass.async_create_task(
                self.notifier.async_alert("room_off", f"room_off:{room_id}", {"room": rc.name}, repeat=TAKEOVER_ALERT_REPEAT),
                eager_start=True,
            )
        if rc is not None:
            self._log(room_id, rc, "mode", None, option, {"from": previous})
        # an explicit choice is not slowed down by the minimum interval
        room.paused_until = room.pause_reason = None
        await self.async_evaluate(urgent_room=room_id)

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
        if schedule_on is None and not self.has_comfort_source(rc):
            # no comfort time at all (e.g. an office on eco only): always eco
            schedule_on, next_change = False, None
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
        if self.state.writes_day != today:
            self.state.writes_day, self.state.writes_today = today, 0
            if self.notifier is not None:
                self.notifier.resolve("quota")
        inputs: dict[str, ControlInput] = {}
        for room_id, rc in self.rooms.items():
            room = self.state.room(room_id)
            if not rc.climate:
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
            and self.state.room(room_id).mode == "auto"
            and (inp := inputs.get(room_id)) is not None
            and inp.current_temperature is not None
            and (target := decide(inp).setpoint) is not None
            and inp.current_temperature - target > BYPASS_MARGIN
        ]
        need: list[str] = []
        dhw_rooms = set((self.store.boiler if self.store is not None else {}).get("dhw_rooms") or [])
        rows: list[dict[str, Any]] = []
        for room_id, rc in self.rooms.items():
            if room_id not in inputs:
                continue
            room = self.state.room(room_id)
            if room.changes_day != today:
                room.changes_day, room.changes_today = today, 0
            inp = inputs[room_id]
            if self.state.bypass_hot and not rc.uncontrolled_radiator:
                inp = replace(inp, ramp_step=BYPASS_RAMP_STEP)
            limit, raised = self._update_limit(room_id, rc, room, inp, now)
            decision = decide(inp)
            if room.mode == "auto":
                decision = self._no_effect_guard(room_id, rc, room, inp, decision, now)
            if room_id in dhw_rooms and room.mode == "auto" and self._needs_hot_water(inp, decision, now):
                need.append(rc.name)
            decision = self._room_mode(room, inp, decision, limit, now)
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
            climate = self.hass.states.get(rc.climate)
            self._observe(room_id, rc, room, climate, limit, now)
            self._check_window_alert(room_id, rc, inp)
            self._check_airing(room_id, rc, room, inp)
            self._check_limit(room_id, rc, room, inp, climate, limit, now)
            self._check_foreign_overlay(room_id, rc, room, climate, now)
            self._check_verify(room_id, rc, room, climate, now)
            if room.paused_until and (
                now >= room.paused_until or (room.pause_while_away and not self._away_condition())
            ):
                # Ended, or set while everybody was away and someone is home
                # again: a thermostat switched off by a "leaving home"
                # automation must not keep the room cold after coming home.
                room.paused_until = room.pause_reason = None
                room.pause_while_away = False
                room.override = room.hold_command = None
                self._log(room_id, rc, "resumed", None, "resume_after", {})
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
            if room.paused_until is not None and (
                held := self._held_decision(room, decision, limit, climate)
            ) is not None:
                room.decision = held  # shown: the hand-set value (or the open window)
            plan = self._plan(room_id, rc, room, decision, climate, limit, raised, urgent, now)
            rows.append(self._csv_row(rc, room, limit, plan, climate, now))
            if self.state.mode != "active" or plan is None:
                continue
            if not self.analysis_ready and not plan["limit_raise"] and decision.reason not in (
                "window_open", "away", "summer"
            ):
                # Just started: without the first analysis the learned values
                # (coasting, preheating, frozen sensors) are unknown, and room
                # sensors may still be unavailable. Acting now would undo a
                # good setting (e.g. raise a coasting room back to comfort).
                continue
            await self._execute(room_id, rc, room, climate, decision, plan, now)
        self.state.dhw_rooms_need = need
        if self.state.mode == "active" and self.store is not None and "compare_from" not in self.store.data:
            # "Since the last change" starts the first day the optimizer
            # steers the thermostats itself (changeable in the date entity).
            self.store.data["compare_from"] = today.isoformat()
            self.store.save()
        if self.state.mode != "off" and rows:
            await self._write_csv(rows)
        self._persist()
        await self._dhw_refresh_profile(now)
        await self._dhw_control()
        self._notify()

    # ------------------------------------------------------------- safety limit

    def _update_limit(
        self, room_id: str, rc: RoomConfig, room: RoomControl, inp: ControlInput, now: datetime
    ) -> tuple[float, bool]:
        """Compute this room's safety limit and feed the ratchet."""
        if room.ratchet.active is not None and self.entry.runtime_data.coordinator.data is None:
            # Just restarted, no analysis yet: the lowest safe temperature is
            # unknown, not low. Keep the stored limit (a restart just before
            # the drop moment must not lower it to the hard minimum).
            return room.ratchet.active, False
        profile = self._profile(room_id)
        safe = getattr(profile, "min_safe_temperature", None) if profile is not None else None
        room.t_safe = safe.value if safe is not None and safe.is_known else None
        room.limit_computed = safety_limit(room.t_safe, inp.step, room.hard_min)
        drop_hour = int(self.state.limit_drop_hour) % 24
        change = room.ratchet.update(
            room.limit_computed, dt_util.as_local(now),
            dt_util.parse_time(f"{drop_hour:02d}:00"), inp.step,
        )
        if change == "lowered":
            self._log(room_id, rc, "limit", room.ratchet.active, "limit_lowered", {"t_safe": room.t_safe})
        elif change == "raised" and room.seen is not None:
            self._log(room_id, rc, "limit", room.ratchet.active, "limit_raised", {"t_safe": room.t_safe})
        return room.ratchet.active, change == "raised"

    def _room_mode(self, room: RoomControl, inp: ControlInput, d: Decision, limit: float, now: datetime) -> Decision:
        """Apply the room mode and the safety limit to the decision."""
        if room.mode == "off":
            return Decision(None, "room_off", floor=limit, details={"limit": limit})
        if room.mode == "monitor":
            if not inp.thermostat_available:
                return Decision(None, "thermostat_unavailable", floor=limit)
            return Decision(limit, "monitor", floor=limit, command=limit, compensation="off", details={"limit": limit})
        if room.hold and room.hold_until and now >= room.hold_until:
            room.hold = room.hold_until = None  # the next schedule change: automatic again
        if (
            room.hold
            and d.setpoint is not None
            and d.reason not in ("window_open", "away", "summer", "no_effect")
            and option_for("auto", d.reason) != room.hold
        ):
            floor = d.floor if d.floor is not None else room.eco
            target = room.comfort if room.hold == "comfort" else floor
            d = compensate_like(d, target, f"hold_{room.hold}")
        if d.setpoint is None:
            if not inp.thermostat_available:
                return d
            # no usable schedule (e.g. unavailable): at least the safety limit
            return Decision(limit, d.reason, floor=limit, command=limit, compensation="off",
                            details={**d.details, "limit": limit})
        command = d.command if d.command is not None else d.setpoint
        target = apply_limit("auto", d.setpoint, limit)
        cmd = apply_limit("auto", command, limit)
        if target != d.setpoint or cmd != command:
            d = replace(d, setpoint=target, command=cmd, details={**d.details, "limit_applied": limit})
        return d

    # ------------------------------------------------------------- changes from elsewhere

    def _observe(
        self, room_id: str, rc: RoomConfig, room: RoomControl, climate, limit: float, now: datetime
    ) -> None:
        """Notice a setpoint or mode change the optimizer did not make.

        In "active" mode such a change is a manual intervention: respected for
        ``resume_after`` minutes, unless it is below the safety limit. In the
        other modes it is only logged, so a second writer (an app, a Homey, a
        tado schedule) shows up in the log either way.
        """
        if climate is None or climate.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        sp = _float(climate.attributes.get(ATTR_TEMPERATURE))
        current = (climate.state, sp)
        previous, room.seen = room.seen, current
        context, room.seen_context = room.seen_context, None
        if previous is None or (previous[0] == current[0] and _same(previous[1], current[1])):
            return
        if context is not None and context in self._contexts:
            return  # our own write
        timer = self.uses_timer(rc)
        if room.mode == "off" and room.off_written and climate.state == "off":
            return
        if climate.state != "off" and room.last_command is not None and _same(sp, room.last_command):
            return  # the thermostat (cloud) catching up with our own write
        if climate.state != "off" and sp is not None and any(
            _same(sp, value) and now - at <= ECHO_WINDOW for value, at in room.recent_commands
        ):
            return  # a late report of one of our own recent commands
        if room.last_command_at is not None and now - room.last_command_at < OWN_WRITE_GRACE:
            # too soon after our own write to judge: look again next cycle
            room.seen, room.seen_context = previous, context
            return
        if (
            timer
            and climate.state == "auto"
            and room.overlay_until is not None
            and now >= room.overlay_until - timedelta(minutes=1)
        ):
            return  # our own timer ran out: the tado schedule takes over, as designed
        details: dict[str, Any] = {
            "from": previous[1], "to": sp, "from_state": previous[0], "to_state": climate.state,
        }
        automation = None
        if context is not None:
            from .issues import async_report_conflict, automation_for_context

            automation = automation_for_context(self.hass, Context(id=context))
            if automation:
                details["automation"] = automation
                async_report_conflict(self.hass, automation, rc.climate, rc.name)
        steered = room.last_command is not None or room.off_written
        if self.state.mode != "active" or not steered or room.mode == "off":
            self._log(room_id, rc, "external_change", sp, "automation" if automation else "external", details)
            return
        below = climate.state == "off" or (sp is not None and sp < limit - 0.05)
        room.paused_until = now + timedelta(minutes=self.state.resume_after_min)
        room.pause_reason = "automation" if automation else "manual_change"
        room.override = None
        # a value set by hand is held (and restored after an open window);
        # a change by another automation or "off" is only left alone
        room.hold_command = None if automation or climate.state == "off" else sp
        room.pause_while_away = self._away_condition()
        room.verify = None
        details["until"] = room.paused_until.isoformat()
        if below:
            details["below_limit"] = limit
            if self.notifier is not None:
                self.hass.async_create_task(
                    self.notifier.async_alert(
                        "override_below_limit", f"override_below_limit:{room_id}",
                        {"room": rc.name, "value": _fmt_sp(climate.state, sp, self.hass),
                         "limit": _fmt1(limit, self.hass)},
                        repeat=TAKEOVER_ALERT_REPEAT,
                    ),
                    eager_start=True,
                )
        self._log(room_id, rc, "paused", sp, room.pause_reason, details)

    # ------------------------------------------------------------- watchdogs

    def _alert(self, kind: str, room_id: str, params: dict[str, Any]) -> None:
        if self.notifier is not None:
            self.hass.async_create_task(
                self.notifier.async_alert(kind, f"{kind}:{room_id}", params, repeat=TAKEOVER_ALERT_REPEAT),
                eager_start=True,
            )

    def _resolve(self, kind: str, room_id: str) -> None:
        if self.notifier is not None:
            self.notifier.resolve(f"{kind}:{room_id}")

    def _check_limit(
        self, room_id: str, rc: RoomConfig, room: RoomControl, inp: ControlInput, climate, limit: float, now: datetime
    ) -> None:
        """The room stays below its safety limit while the setpoint is above it:
        window open, boiler fault, low water pressure. Only an alarm."""
        t = inp.current_temperature
        sp = _float(climate.attributes.get(ATTR_TEMPERATURE)) if climate is not None else None
        if (
            room.mode == "off"
            or t is None
            or sp is None
            or climate.state == "off"
            or sp < limit - 0.05
            or t >= limit
        ):
            if room.below_limit_since is not None:
                room.below_limit_since = None
                self._resolve("limit_breached", room_id)
            return
        if room.below_limit_since is None:
            room.below_limit_since = now
            return
        if now - room.below_limit_since >= LIMIT_BREACH_AFTER:
            self._alert("limit_breached", room_id, {
                "room": rc.name, "temp": _fmt1(t, self.hass), "limit": _fmt1(limit, self.hass),
                "minutes": int((now - room.below_limit_since).total_seconds() // 60),
            })

    def _check_foreign_overlay(self, room_id: str, rc: RoomConfig, room: RoomControl, climate, now: datetime) -> None:
        """A tado room (not on "off") with an overlay that is not ours: another
        system steers it, or an endless MANUAL overlay was left behind."""
        if climate is None or not self.uses_timer(rc):
            return
        foreign = (
            room.mode != "off"
            and climate.state == "heat"
            and room.paused_until is None
            and (room.overlay_until is None or now > room.overlay_until + FOREIGN_OVERLAY_GRACE)
        )
        if not foreign:
            if room.foreign_overlay and (
                climate.state != "heat" or (room.overlay_until is not None and now <= room.overlay_until)
            ):
                room.foreign_overlay = False
                self._resolve("foreign_overlay", room_id)
            return
        if room.foreign_overlay:
            return
        room.foreign_overlay = True
        sp = _float(climate.attributes.get(ATTR_TEMPERATURE))
        self._log(room_id, rc, "foreign_overlay", sp, "foreign_overlay", {})
        # Notify only when it took the place of an own overlay: at the first
        # start every room still has the old endless overlays, which the
        # optimizer simply takes over (logged, not notified).
        if self.state.mode == "active" and room.overlay_until is not None:
            self._alert("foreign_overlay", room_id, {"room": rc.name, "value": _fmt_sp("heat", sp, self.hass)})

    def _check_verify(self, room_id: str, rc: RoomConfig, room: RoomControl, climate, now: datetime) -> None:
        """Read back after a write: one retry, then a notification.

        Only a reading taken after the write counts. tado reports to Home
        Assistant irregularly (every 5 to 30 minutes); judging an older
        reading would call a write that worked "not taken over".
        """
        v = room.verify
        if v is None or now - v["at"] < VERIFY_AFTER or climate is None:
            return
        if climate.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        if _reported(climate) <= v["at"]:
            waited = now - v["at"]
            if waited >= VERIFY_STALE_AFTER and not v.get("stale"):
                v["stale"] = True
                value = _fmt_sp("off" if v["target"] == "off" else "heat",
                                None if v["target"] == "off" else v["target"], self.hass)
                self._log(room_id, rc, "no_data", None, "no_data", {"minutes": int(waited.total_seconds() // 60)})
                self._alert("no_data", room_id, {"room": rc.name, "value": value,
                                                 "minutes": int(waited.total_seconds() // 60)})
            return
        if v.get("stale"):
            self._resolve("no_data", room_id)
        sp = _float(climate.attributes.get(ATTR_TEMPERATURE))
        if v["target"] == "off":
            ok = climate.state == "off"
        else:
            ok = climate.state != "off" and _same(sp, v["target"]) and (not v["timer"] or climate.state == "heat")
        if ok:
            room.verify = None
            self._resolve("write_failed", room_id)
            return
        if not v["retried"]:
            v["retried"], v["at"] = True, now
            room.force_write = True
            return
        room.verify = None
        self._log(room_id, rc, "write_failed", v["target"] if v["target"] != "off" else None, "write_failed",
                  {"seen": sp, "state": climate.state})
        self._alert("write_failed", room_id, {
            "room": rc.name, "value": _fmt_sp("off" if v["target"] == "off" else "heat",
                                              None if v["target"] == "off" else v["target"], self.hass),
        })

    # ------------------------------------------------------------- writing

    def _plan(
        self, room_id: str, rc: RoomConfig, room: RoomControl, d: Decision, climate,
        limit: float, raised: bool, urgent: bool, now: datetime,
    ) -> dict[str, Any] | None:
        """What the optimizer writes now (in shadow: would write), or None.

        No side effects: shadow mode logs the plan, active mode carries it out.
        ``blocked`` names a rule that holds the write back.
        """
        if climate is None or climate.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        timer = self.uses_timer(rc)
        sp = _float(climate.attributes.get(ATTR_TEMPERATURE))
        if room.mode == "off":
            if climate.state == "off" or room.off_written:
                return None
            return {"action": "off", "value": None, "why": "room_off", "limit_raise": False, "blocked": None,
                    "timer": timer}
        if d.setpoint is None:
            return None
        command = d.command if d.command is not None else d.setpoint
        below = climate.state == "off" or sp is None or sp < limit - 0.05
        if room.paused_until is not None:
            held = self._held_decision(room, d, limit, climate)
            if held is not None:
                # A hand-set value holds (never below the safety limit), but
                # an open window or door still turns the heating down; closed
                # again: the hand value. Re-sent only when the valve differs.
                value = held.command if held.command is not None else held.setpoint
                # A value from the panel is ours to keep fresh (timer); a value
                # set in the tado app is left as it is, only restored if the
                # valve no longer has it (after an open window).
                why = needs_write(
                    target=value, current_setpoint=sp, overlay_on=climate.state == "heat",
                    overlay_until=room.overlay_until, now=now, refresh_before_min=OVERLAY_REFRESH_MIN,
                    timer=timer and room.pause_reason == "override",
                ) if climate.state != "off" else "target"
                if why is None or _awaiting(room, value, climate, now):
                    return None
                return {"action": "set", "value": value, "why": why, "limit_raise": True, "blocked": None,
                        "timer": timer, "held": held}
            # a manual change is respected, unless it is below the safety limit
            if not below or _awaiting(room, limit, climate, now):
                return None
            return {"action": "set", "value": limit, "why": "restore_limit", "limit_raise": True, "blocked": None,
                    "timer": timer}
        if room.force_write:
            why = "retry"
        elif room.off_written and climate.state == "off":
            why = "from_off"
        elif climate.state == "off":
            why = "target"
        else:
            why = needs_write(
                target=command, current_setpoint=sp, overlay_on=climate.state == "heat",
                overlay_until=room.overlay_until, now=now, refresh_before_min=OVERLAY_REFRESH_MIN, timer=timer,
            )
        if (
            why in ("target", "no_overlay", "from_off")
            and room.last_command is not None
            and _awaiting(room, command, climate, now)
        ):
            return None  # just written: wait for the thermostat (cloud) to report it
        if why is None:
            room.last_command = command  # already right; remember for override detection
            room.last_target, room.last_reason = d.setpoint, d.reason
            return None
        # raising the thermostat to the safety limit (or a higher limit) is
        # never held back by the interval or the budget
        limit_raise = below and command <= limit + 0.05 or (raised and command <= limit + 0.05)
        plan = {"action": "set", "value": command, "why": why, "limit_raise": limit_raise, "blocked": None,
                "timer": timer}
        if why == "target" and climate.state != "off" and sp is not None and not limit_raise and (
            d.compensation in ("applied", "clamped")
            and room.last_target == d.setpoint
            and room.last_reason == d.reason
            and abs(sp - command) < COMPENSATION_DEADBAND
        ):
            return None  # only the compensation drifted a little: not worth an API call
        if why in ("target", "from_off") and not limit_raise and not urgent and room.last_command_at and (
            now - room.last_command_at < timedelta(minutes=self.state.min_interval_min)
        ):
            plan["blocked"] = "min_interval"
        elif why in ("target", "from_off") and not limit_raise and room.changes_today >= self.state.max_changes_per_day:
            plan["blocked"] = "daily_limit"
        elif not budget_allows(self.state.writes_today, int(self.state.write_budget), limit_raise=limit_raise):
            plan["blocked"] = "budget"
        return plan

    async def _execute(
        self, room_id: str, rc: RoomConfig, room: RoomControl, climate, d: Decision, plan: dict[str, Any], now: datetime
    ) -> None:
        d = plan.get("held") or d
        blocked = plan["blocked"]
        if blocked == "min_interval":
            return
        if blocked in ("daily_limit", "budget"):
            if room.pause_reason != blocked and room.paused_until is None:
                room.pause_reason = blocked
                self._log(room_id, rc, "skipped", plan["value"], blocked, {})
            if blocked == "budget" and self.notifier is not None:
                self.hass.async_create_task(
                    self.notifier.async_alert("quota", "quota", {
                        "count": self.state.writes_today, "budget": int(self.state.write_budget),
                    }, repeat=TAKEOVER_ALERT_REPEAT),
                    eager_start=True,
                )
            return
        if room.pause_reason in ("daily_limit", "budget") and room.paused_until is None:
            room.pause_reason = None
        room.force_write = False
        sp = _float(climate.attributes.get(ATTR_TEMPERATURE))
        if plan["action"] == "off":
            ok = await self._call(room_id, rc, "climate", "set_hvac_mode",
                                  {"entity_id": rc.climate, "hvac_mode": "off"}, None, "room_off")
            if ok:
                room.off_written, room.overlay_until = True, None
                room.last_command, room.last_command_at = None, now
                room.verify = {"target": "off", "at": now, "retried": False, "timer": plan["timer"]}
                self._log(room_id, rc, "set", None, "room_off", {"from": sp, "hvac_mode": "off"})
            return
        value = plan["value"]
        timer = plan["timer"]
        if timer and room.off_written and climate.state == "off":
            # from "off": remove the endless overlay first, then our timer
            await self._call(room_id, rc, "climate", "set_hvac_mode",
                             {"entity_id": rc.climate, "hvac_mode": "auto"}, value, plan["why"])
        if timer:
            service = ("tado", "set_climate_timer")
            data: dict[str, Any] = {
                "entity_id": rc.climate, ATTR_TEMPERATURE: value,
                "time_period": timer_period(self.state.overlay_min),
            }
        else:
            service = ("climate", "set_temperature")
            data = {"entity_id": rc.climate, ATTR_TEMPERATURE: value}
            if climate.state == "off" and "heat" in (climate.attributes.get("hvac_modes") or []):
                data["hvac_mode"] = "heat"
        room.last_command, room.last_command_at = value, now
        room.recent_commands.append((value, now))
        room.last_target, room.last_reason = d.setpoint, d.reason
        if plan["why"] in ("target", "from_off"):
            room.changes_today += 1
            self.state.changes_today += 1
        if not await self._call(room_id, rc, *service, data, value, plan["why"]):
            return
        room.off_written = False
        room.overlay_until = now + timedelta(minutes=self.state.overlay_min) if timer else None
        room.verify = {"target": value, "at": now, "retried": plan["why"] == "retry", "timer": timer}
        room.foreign_overlay = False
        if plan["why"] in ("refresh", "no_overlay"):
            _LOGGER.debug("%s: overlay %s °C refreshed (%s)", rc.name, value, plan["why"])
            return
        self._log(
            room_id, rc, "set", value, d.reason if plan["why"] != "restore_limit" else "restore_limit",
            {"from": sp, "room_target": d.setpoint, "offset": d.offset, "compensation": d.compensation,
             "why": plan["why"], **({"timer_min": self.state.overlay_min} if timer else {}), **d.details},
        )

    async def _call(
        self, room_id: str, rc: RoomConfig, domain: str, service: str, data: dict[str, Any], value, reason: str
    ) -> bool:
        context = Context()
        self._contexts.append(context.id)
        self.state.writes_today += 1
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True, context=context)
        except Exception as err:  # noqa: BLE001 - a failing thermostat must not stop the loop
            _LOGGER.warning("Could not set %s (%s.%s): %s", rc.climate, domain, service, err)
            self._log(room_id, rc, "error", value, reason, {"error": str(err), "service": f"{domain}.{service}"})
            return False
        return True

    # ------------------------------------------------------------- shadow log

    def _csv_row(self, rc: RoomConfig, room: RoomControl, limit: float, plan, climate, now: datetime) -> dict[str, Any]:
        would = None
        if plan is not None:
            would = "off" if plan["action"] == "off" else plan["value"]
        return {
            "time": dt_util.as_local(now).isoformat(timespec="seconds"),
            "room": rc.name,
            "mode": room.option,
            "reason": room.decision.reason if room.decision else None,
            "limit": limit,
            "t_safe": room.t_safe,
            "target": room.decision.command if room.decision else None,
            "would_write": would,
            "why": plan["why"] if plan else None,
            "blocked": plan["blocked"] if plan else None,
            "tado_state": climate.state if climate is not None else None,
            "tado_target": _float(climate.attributes.get(ATTR_TEMPERATURE)) if climate is not None else None,
            "paused": room.paused_until is not None,
            "control": self.state.mode,
        }

    async def _write_csv(self, rows: list[dict[str, Any]]) -> None:
        """Append one row per room and cycle to <config>/heating_optimizer/control_log.csv.

        The basis to compare, in shadow mode, what the optimizer would write
        with what tado really does. Rotates at 5 MB (one old file is kept).
        """
        path = self.hass.config.path(EXPORT_DIR, CONTROL_CSV)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
        for row in rows:
            writer.writerow(row)
        header = ",".join(rows[0])

        def _append() -> None:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if os.path.exists(path) and os.path.getsize(path) > CONTROL_CSV_MAX_BYTES:
                os.replace(path, path + ".1")
            new = not os.path.exists(path)
            with open(path, "a", encoding="utf-8", newline="") as fh:
                if new:
                    fh.write(header + "\r\n")
                fh.write(buf.getvalue())

        try:
            await self.hass.async_add_executor_job(_append)
        except OSError as err:
            _LOGGER.debug("Could not write the control log: %s", err)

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

    def _held_decision(self, room: RoomControl, decision: Decision, limit: float, climate) -> Decision | None:
        """What a room paused by a hand-set value should get now, or None.

        Only for values set by hand (panel or the thermostat's own app), not
        for a change by another automation. An open window or door (after its
        delay) wins; otherwise the hand-set value. Never below the safety
        limit; a thermostat switched off by hand is not switched on from here
        (the safety limit is restored separately).
        """
        if climate is None or climate.state == "off":
            return None
        if room.pause_reason == "override" and room.override is not None:
            if decision.reason == "window_open":
                return decision
            d = compensate_like(decision, room.override, "override") if decision.setpoint is not None else Decision(
                room.override, "override", command=room.override, compensation="off"
            )
        elif room.pause_reason == "manual_change" and room.hold_command is not None:
            if decision.reason == "window_open":
                return decision
            d = Decision(room.hold_command, "manual_change", command=room.hold_command, compensation="off")
        else:
            return None
        command = d.command if d.command is not None else d.setpoint
        if d.setpoint < limit or command < limit:
            d = replace(d, setpoint=max(d.setpoint, limit), command=max(command, limit),
                        details={**d.details, "limit_applied": limit})
        return d

    def resume(self, room_id: str) -> None:
        room = self.state.room(room_id)
        rc = self.rooms.get(room_id)
        if room.paused_until is not None and rc is not None:
            self._log(room_id, rc, "resumed", None, "resume_now", {})
        room.paused_until = room.pause_reason = None
        room.no_effect_until = room.full_since = None
        room.override = room.hold_command = None
        # The user asked for it: act at once, not after the minimum interval.
        self.hass.async_create_task(self.async_evaluate(urgent_room=room_id), eager_start=True)

    async def async_override(self, room_id: str, temperature: float) -> float:
        """The user sets a room temperature in the panel ("now warmer/cooler").

        With automatic control active, the room keeps this temperature until
        its next schedule change (4 h without a schedule) and then follows the
        program again; "resume" ends it earlier. It is written like every
        other value (on tado: an overlay with a timer, kept fresh) and never
        below the safety limit. With control off or in shadow mode the
        thermostat is simply set, as from its own app. The value is the room
        temperature: with a room sensor the command gets the usual
        correction. Returns the value set.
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
        if self.state.mode == "active" and room.mode != "off":
            if room.limit is not None:
                target = max(target, room.limit)
            room.paused_until = self._next_schedule_change(rc) or (now + timedelta(hours=4))
            room.pause_reason = "override"
            room.pause_while_away = False
            room.override, room.hold_command = target, None
            room.verify = None
            await self.async_evaluate(urgent_room=room_id)
            self._notify()
            return target
        # control off or shadow: set it once, as from the thermostat's own app
        room.override, room.hold_command = target, None
        timer = self.uses_timer(rc)
        if timer:
            service, data = ("tado", "set_climate_timer"), {
                "entity_id": rc.climate, ATTR_TEMPERATURE: target,
                "time_period": timer_period(self.state.overlay_min),
            }
        else:
            service, data = ("climate", "set_temperature"), {"entity_id": rc.climate, ATTR_TEMPERATURE: target}
            if climate.state == "off" and "heat" in (climate.attributes.get("hvac_modes") or []):
                data["hvac_mode"] = "heat"
        room.last_command, room.last_command_at = target, now
        room.recent_commands.append((target, now))
        room.changes_today += 1  # counted, never blocked: the user asked
        self.state.changes_today += 1
        if not await self._call(room_id, rc, *service, data, target, "override"):
            raise ValueError("write_failed")
        room.overlay_until = now + timedelta(minutes=self.state.overlay_min) if timer else None
        self._log(room_id, rc, "set", target, "override", {"room_target": target})
        self._notify()
        return target
