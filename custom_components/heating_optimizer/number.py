"""Adjustable control settings (restored after restart)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.number import NumberEntityDescription, NumberMode, RestoreNumber
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_PRESENCE, CONF_WINDOWS, SUBENTRY_ROOM
from .control import ControlState, RoomControl
from .coordinator import HeatingOptimizerConfigEntry
from .entity import HomeEntity, RoomEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class RoomNumberDescription(NumberEntityDescription):
    attr: str


@dataclass(frozen=True, kw_only=True)
class HomeNumberDescription(NumberEntityDescription):
    attr: str


ROOM_NUMBERS = (
    RoomNumberDescription(key="comfort_temperature", attr="comfort", native_min_value=12, native_max_value=24,
                          native_step=0.5, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    RoomNumberDescription(key="eco_temperature", attr="eco", native_min_value=10, native_max_value=21,
                          native_step=0.5, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    RoomNumberDescription(key="allowed_drop", attr="allowed_drop", native_min_value=0, native_max_value=2,
                          native_step=0.1, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    RoomNumberDescription(key="max_setback", attr="max_setback", native_min_value=0, native_max_value=6,
                          native_step=0.5, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    # hard lower bound of the safety limit
    RoomNumberDescription(key="limit_hard_min", attr="hard_min", native_min_value=5, native_max_value=18,
                          native_step=0.5, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
)
# Only for rooms with a presence sensor.
PRESENCE_NUMBERS = (
    RoomNumberDescription(key="presence_delay", attr="presence_delay_min", native_min_value=0, native_max_value=60,
                          native_step=1, native_unit_of_measurement=UnitOfTime.MINUTES),
    RoomNumberDescription(key="absence_delay", attr="absence_delay_min", native_min_value=5, native_max_value=480,
                          native_step=5, native_unit_of_measurement=UnitOfTime.MINUTES),
)
# Only for rooms with window or door sensors.
WINDOW_NUMBERS = (
    RoomNumberDescription(key="window_delay", attr="window_delay_min", native_min_value=0, native_max_value=60,
                          native_step=1, native_unit_of_measurement=UnitOfTime.MINUTES),
)
HOME_NUMBERS = (
    HomeNumberDescription(key="max_temperature", attr="max_temperature", native_min_value=16, native_max_value=25,
                          native_step=0.5, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    HomeNumberDescription(key="min_interval", attr="min_interval_min", native_min_value=5, native_max_value=120,
                          native_step=5, native_unit_of_measurement=UnitOfTime.MINUTES),
    HomeNumberDescription(key="max_changes_per_day", attr="max_changes_per_day", native_min_value=5,
                          native_max_value=500, native_step=5),
    HomeNumberDescription(key="max_offset", attr="max_offset", native_min_value=0, native_max_value=5,
                          native_step=0.5, native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    HomeNumberDescription(key="default_preheat", attr="default_preheat_min", native_min_value=0,
                          native_max_value=360, native_step=5, native_unit_of_measurement=UnitOfTime.MINUTES),
    # full takeover
    HomeNumberDescription(key="overlay_duration", attr="overlay_min", native_min_value=90,
                          native_max_value=720, native_step=15, native_unit_of_measurement=UnitOfTime.MINUTES),
    HomeNumberDescription(key="resume_after", attr="resume_after_min", native_min_value=15,
                          native_max_value=720, native_step=15, native_unit_of_measurement=UnitOfTime.MINUTES),
    HomeNumberDescription(key="write_budget", attr="write_budget", native_min_value=20,
                          native_max_value=20000, native_step=10),
    HomeNumberDescription(key="limit_drop_hour", attr="limit_drop_hour", native_min_value=0,
                          native_max_value=23, native_step=1, native_unit_of_measurement=UnitOfTime.HOURS),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    control = entry.runtime_data.control
    async_add_entities(HomeControlNumber(entry, d, lambda: control.state) for d in HOME_NUMBERS)
    for sub in entry.subentries.values():
        if sub.subentry_type == SUBENTRY_ROOM:
            room_id = sub.subentry_id
            async_add_entities(
                (
                    RoomControlNumber(entry, room_id, sub.title, d, lambda r=room_id: control.state.room(r))
                    for d in ROOM_NUMBERS
                    + (PRESENCE_NUMBERS if sub.data.get(CONF_PRESENCE) else ())
                    + (WINDOW_NUMBERS if sub.data.get(CONF_WINDOWS) else ())
                ),
                config_subentry_id=room_id,
            )


class _Base(RestoreNumber):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _target: Callable[[], RoomControl | ControlState]

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> float:
        return getattr(self._target(), self.entity_description.attr)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            setattr(self._target(), self.entity_description.attr, float(last.native_value))

    async def async_set_native_value(self, value: float) -> None:
        setattr(self._target(), self.entity_description.attr, float(value))
        self.async_write_ha_state()
        await self._control.async_evaluate()


class RoomControlNumber(RoomEntity, _Base):
    def __init__(self, entry, room_id, name, description: RoomNumberDescription, target) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, description.key)
        self.entity_description = description
        self._target = target
        self._control = entry.runtime_data.control


class HomeControlNumber(HomeEntity, _Base):
    def __init__(self, entry, description: HomeNumberDescription, target) -> None:
        super().__init__(entry.runtime_data.coordinator, description.key)
        self.entity_description = description
        self._target = target
        self._control = entry.runtime_data.control
