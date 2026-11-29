"""Binary sensors.

``heating_active`` and room ``heat_demand`` follow the configured entities in
real time (event driven, no polling). ``data_problem`` reflects the last
analysis.
"""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN, EntityCategory
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .adapters.ha_recorder import DEMAND_OFF, DEMAND_ON, HEATING_ACTIONS
from .const import SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry, HeatingOptimizerCoordinator
from .entity import HomeEntity, RoomEntity
from .heating_core.models.config import RoomConfig
from .heating_core.models.results import IssueSeverity

PARALLEL_UPDATES = 0
DATA_PROBLEM_THRESHOLD = 60.0


def demand_from_state(state: State | None, *, is_climate: bool) -> bool | None:
    """True/False when known, None when the source is unavailable."""
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    if is_climate:
        action = state.attributes.get("hvac_action")
        if action is None:
            return None
        return action in HEATING_ACTIONS
    try:
        return float(state.state) > 0
    except ValueError:
        word = state.state.lower()
        if word in DEMAND_ON:
            return True
        if word in DEMAND_OFF:
            return False
        return None  # text such as a Tado mode "HOME" is no heat demand


def room_demand_source(room: RoomConfig) -> tuple[str | None, bool]:
    if room.heat_demand:
        return room.heat_demand, False
    if room.climate:
        return room.climate, True
    return None, False


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeatingOptimizerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    rooms = entry.runtime_data.home.rooms
    async_add_entities([HeatingActiveSensor(coordinator, rooms), DataProblemSensor(coordinator)])
    for room in rooms:
        if entry.subentries.get(room.room_id) is None or entry.subentries[room.room_id].subentry_type != SUBENTRY_ROOM:
            continue
        if room_demand_source(room)[0] is None:
            continue
        async_add_entities([RoomHeatDemandSensor(coordinator, room)], config_subentry_id=room.room_id)


class HeatingActiveSensor(HomeEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: HeatingOptimizerCoordinator, rooms: list[RoomConfig]) -> None:
        super().__init__(coordinator, "heating_active")
        self._sources = [room_demand_source(r) for r in rooms if room_demand_source(r)[0]]

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        ids = [s[0] for s in self._sources if s[0]]
        if ids:
            self.async_on_remove(async_track_state_change_event(self.hass, ids, self._changed))

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return bool(self._sources)

    @property
    def is_on(self) -> bool | None:
        values = [demand_from_state(self.hass.states.get(e), is_climate=c) for e, c in self._sources if e]
        if any(v is True for v in values):
            return True
        if values and all(v is None for v in values):
            return None
        return False

    @property
    def extra_state_attributes(self):
        return {
            "rooms_heating": [
                e for e, c in self._sources if e and demand_from_state(self.hass.states.get(e), is_climate=c)
            ]
        }


class RoomHeatDemandSensor(RoomEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: HeatingOptimizerCoordinator, room: RoomConfig) -> None:
        super().__init__(coordinator, room.room_id, room.name, "heat_demand")
        self._source, self._is_climate = room_demand_source(room)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self._source:
            self.async_on_remove(
                async_track_state_change_event(self.hass, [self._source], self._changed)
            )

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return self._source is not None and demand_from_state(
            self.hass.states.get(self._source), is_climate=self._is_climate
        ) is not None

    @property
    def is_on(self) -> bool | None:
        if not self._source:
            return None
        return demand_from_state(self.hass.states.get(self._source), is_climate=self._is_climate)


class DataProblemSensor(HomeEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({"warnings"})

    def __init__(self, coordinator: HeatingOptimizerCoordinator) -> None:
        super().__init__(coordinator, "data_problem")

    @property
    def is_on(self) -> bool | None:
        r = self.result
        if r is None:
            return None
        warnings = [i for i in r.issues if i.severity != IssueSeverity.INFO]
        if r.data_quality is None:
            # No rooms configured: only meter-level warnings can be judged.
            return True if warnings else None
        return r.data_quality < DATA_PROBLEM_THRESHOLD or bool(warnings)

    @property
    def extra_state_attributes(self):
        r = self.result
        if r is None:
            return None
        return {
            "warnings": [i.as_dict() for i in r.issues if i.severity != IssueSeverity.INFO][:20],
            "data_quality": r.data_quality,
        }
