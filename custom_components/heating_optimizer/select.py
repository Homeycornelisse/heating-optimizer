"""Control mode (off / shadow / active), season (auto / heating / summer) and
the mode of each room (comfort / eco / monitor / off); all survive restarts."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.restore_state import async_get as async_get_restore_data

from .const import CONTROL_MODES, DOMAIN, SEASON_MODES, SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry
from .entity import HomeEntity, RoomEntity
from .heating_core.control.takeover import ROOM_OPTIONS

PARALLEL_UPDATES = 0
_LOGGER = logging.getLogger(__name__)


async def _stored_state(hass: HomeAssistant, entity_id: str) -> str | None:
    """Last stored state of an entity that no longer exists (internal HA data).

    First the restore-state cache in memory (its attribute changed between
    HA versions), then the file Home Assistant writes it to.
    """
    data = async_get_restore_data(hass)
    states = getattr(data, "last_states", None)
    if isinstance(states, dict) and entity_id in states:
        return states[entity_id].state.state

    def read_file() -> str | None:
        path = Path(hass.config.path(".storage", "core.restore_state"))
        if not path.exists():
            return None
        for item in json.loads(path.read_text("utf-8")).get("data", []):
            st = item.get("state") or {}
            if st.get("entity_id") == entity_id:
                return st.get("state")
        return None

    return await hass.async_add_executor_job(read_file)


async def async_setup_entry(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([ControlModeSelect(entry), SeasonModeSelect(entry)])
    for sub in entry.subentries.values():
        if sub.subentry_type == SUBENTRY_ROOM:
            async_add_entities([RoomModeSelect(entry, sub.subentry_id, sub.title)], config_subentry_id=sub.subentry_id)


class ControlModeSelect(HomeEntity, SelectEntity, RestoreEntity):
    _attr_options = list(CONTROL_MODES)
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: HeatingOptimizerConfigEntry) -> None:
        super().__init__(entry.runtime_data.coordinator, "control_mode")
        self._control = entry.runtime_data.control

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        return self._control.state.mode

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in CONTROL_MODES:
            self._control.state.mode = last.state
        self.async_on_remove(self._control.add_listener(self.async_write_ha_state))

    async def async_select_option(self, option: str) -> None:
        previous = self._control.state.mode
        self._control.set_mode(option)
        self.async_write_ha_state()
        if previous == "active" and option != "active":
            # control stops: own tado timers run out (back to the tado
            # schedule); thermostats without timers go back at once
            await self._control.async_hand_back("control_off")
        await self._control.async_evaluate()


class SeasonModeSelect(HomeEntity, SelectEntity, RestoreEntity):
    """Automatic (from the outdoor temperature), always heating season, or summer."""

    _attr_options = list(SEASON_MODES)
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: HeatingOptimizerConfigEntry) -> None:
        super().__init__(entry.runtime_data.coordinator, "season_mode")
        self._control = entry.runtime_data.control

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        return self._control.state.season_mode

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        return {"active_season": self._control.season}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in SEASON_MODES:
            self._control.state.season_mode = last.state
            if last.attributes.get("active_season") in ("heating", "summer"):
                self._control.state.season_active = last.attributes["active_season"]
        self.async_on_remove(self._control.add_listener(self.async_write_ha_state))

    async def async_select_option(self, option: str) -> None:
        self._control.state.season_mode = option
        self.async_write_ha_state()
        await self._control.async_evaluate()


class RoomModeSelect(RoomEntity, SelectEntity, RestoreEntity):
    """Comfort / eco (automatic, by schedule) / monitor (safety limit only) / off.

    Replaces the former "automatic control" switch: on became automatic
    comfort/eco, off became monitor.
    """

    _attr_options = list(ROOM_OPTIONS)

    def __init__(self, entry: HeatingOptimizerConfigEntry, room_id: str, name: str) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, "room_mode")
        self._control = entry.runtime_data.control
        self._room_id = room_id
        self._entry_id = entry.entry_id

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        return self._control.state.room(self._room_id).option

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        room = self._control.state.room(self._room_id)
        return {
            "automatic": room.mode == "auto",
            "hold": room.hold,
            "hold_until": room.hold_until.isoformat() if room.hold_until else None,
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        room = self._control.state.room(self._room_id)
        last = await self.async_get_last_state()
        if last is not None and last.state in ROOM_OPTIONS:
            room.mode = "auto" if last.state in ("comfort", "eco") else last.state
        else:
            room.mode = await self._migrate_switch() or "monitor"
        self.async_on_remove(self._control.add_listener(self.async_write_ha_state))

    async def _migrate_switch(self) -> str | None:
        """Take over the old per-room switch: on -> automatic, off -> monitor.

        Never raises: a failed migration must not keep the select away (then
        nobody can choose a mode). Unknown old state -> automatic, the old
        switch's default.
        """
        reg = er.async_get(self.hass)
        old = reg.async_get_entity_id("switch", DOMAIN, f"{self._entry_id}_{self._room_id}_control_enabled")
        if old is None:
            return None
        try:
            state = await _stored_state(self.hass, old)
        except Exception:  # noqa: BLE001 - internal HA data, best effort
            _LOGGER.warning("Could not read the old state of %s; the room becomes automatic", old, exc_info=True)
            state = None
        reg.async_remove(old)
        return "monitor" if state == "off" else "auto"

    async def async_select_option(self, option: str) -> None:
        await self._control.async_set_room_option(self._room_id, option)
        self.async_write_ha_state()
