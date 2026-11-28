"""Base entity classes and device info."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import HeatingOptimizerCoordinator
from .heating_core.engine import HomeResult
from .heating_core.thermal.profile import RoomThermalProfile


def home_device(entry_id: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry_id)},
        name="Heating Optimizer",
        manufacturer=MANUFACTURER,
        model="Home analysis",
        entry_type=DeviceEntryType.SERVICE,
    )


def room_device(entry_id: str, subentry_id: str, name: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_{subentry_id}")},
        name=f"Heating Optimizer {name}",
        manufacturer=MANUFACTURER,
        model="Room analysis",
        entry_type=DeviceEntryType.SERVICE,
        via_device=(DOMAIN, entry_id),
    )


class HomeEntity(CoordinatorEntity[HeatingOptimizerCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: HeatingOptimizerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = home_device(entry_id)

    @property
    def result(self) -> HomeResult | None:
        return self.coordinator.data


class RoomEntity(CoordinatorEntity[HeatingOptimizerCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: HeatingOptimizerCoordinator, subentry_id: str, name: str, key: str) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._subentry_id = subentry_id
        self._attr_unique_id = f"{entry_id}_{subentry_id}_{key}"
        self._attr_translation_key = f"room_{key}"
        self._attr_device_info = room_device(entry_id, subentry_id, name)

    @property
    def profile(self) -> RoomThermalProfile | None:
        data = self.coordinator.data
        if data is None:
            return None
        return next((r for r in data.rooms if r.room_id == self._subentry_id), None)
