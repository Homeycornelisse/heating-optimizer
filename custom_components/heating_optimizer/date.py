"""Dates for the gas comparison: "compare from" and "hot water off on the boiler since"."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HeatingOptimizerConfigEntry
from .entity import HomeEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([CompareFromDate(entry), DhwOffDate(entry)])


class _StoreDate(HomeEntity, DateEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: HeatingOptimizerConfigEntry, key: str) -> None:
        super().__init__(entry.runtime_data.coordinator, key)
        self._store = entry.runtime_data.store

    @property
    def available(self) -> bool:
        return True

    async def _changed(self) -> None:
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()


class CompareFromDate(_StoreDate):
    """Gas "since the last change" is compared with the model from this day.

    Set automatically to the first day the optimizer steers the thermostats
    itself (the full takeover); change it after any other change you want to
    judge.
    """

    def __init__(self, entry: HeatingOptimizerConfigEntry) -> None:
        super().__init__(entry, "compare_from")

    @property
    def native_value(self) -> date | None:
        return self._store.compare_from

    async def async_set_value(self, value: date) -> None:
        await self._store.async_set_compare_from(value)
        await self._changed()


class DhwOffDate(_StoreDate):
    """Hot water switched off on the boiler since this day (a change to the house).

    The gas model learned with hot water on, so gas saved by switching it off
    is not the control's doing; the comparison says so.
    """

    def __init__(self, entry: HeatingOptimizerConfigEntry) -> None:
        super().__init__(entry, "dhw_off_from")

    @property
    def native_value(self) -> date | None:
        return self._store.house_change("dhw_off")

    async def async_set_value(self, value: date) -> None:
        await self._store.async_set_house_change("dhw_off", value)
        await self._changed()
