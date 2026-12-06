"""Per-room button: resume automatic control now, after a manual change."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry
from .entity import RoomEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    for sub in entry.subentries.values():
        if sub.subentry_type == SUBENTRY_ROOM:
            async_add_entities([ResumeButton(entry, sub.subentry_id, sub.title)], config_subentry_id=sub.subentry_id)


class ResumeButton(RoomEntity, ButtonEntity):
    """End a pause after a manual change and take over at once."""

    def __init__(self, entry: HeatingOptimizerConfigEntry, room_id: str, name: str) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, "resume")
        self._control = entry.runtime_data.control
        self._room_id = room_id

    @property
    def available(self) -> bool:
        return True

    async def async_press(self) -> None:
        self._control.resume(self._room_id)
