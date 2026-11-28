"""Per-room switches: control on/off, compensation, presence rules."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_PRESENCE, SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry
from .entity import RoomEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    for sub in entry.subentries.values():
        if sub.subentry_type == SUBENTRY_ROOM:
            async_add_entities(
                [
                    RoomControlSwitch(entry, sub.subentry_id, sub.title, "control_enabled", "enabled"),
                    RoomControlSwitch(entry, sub.subentry_id, sub.title, "compensation", "compensate"),
                ]
                + (
                    [
                        RoomControlSwitch(entry, sub.subentry_id, sub.title, "heat_on_presence", "heat_on_presence"),
                        RoomControlSwitch(entry, sub.subentry_id, sub.title, "eco_on_absence", "eco_on_absence"),
                    ]
                    if sub.data.get(CONF_PRESENCE)
                    else []
                ),
                config_subentry_id=sub.subentry_id,
            )


class RoomControlSwitch(RoomEntity, SwitchEntity, RestoreEntity):
    """Room control on/off, or external-sensor compensation on/off."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: HeatingOptimizerConfigEntry, room_id: str, name: str, key: str, attr: str) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, key)
        self._control = entry.runtime_data.control
        self._room_id = room_id
        self._field = attr

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        return getattr(self._control.state.room(self._room_id), self._field)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in ("on", "off"):
            setattr(self._control.state.room(self._room_id), self._field, last.state == "on")

    async def async_turn_on(self, **kwargs: Any) -> None:
        setattr(self._control.state.room(self._room_id), self._field, True)
        self.async_write_ha_state()
        await self._control.async_evaluate()

    async def async_turn_off(self, **kwargs: Any) -> None:
        setattr(self._control.state.room(self._room_id), self._field, False)
        self.async_write_ha_state()
        await self._control.async_evaluate()
