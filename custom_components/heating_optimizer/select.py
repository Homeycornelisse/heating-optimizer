"""Control mode (off / shadow / active) and season (auto / heating / summer); both survive restarts."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONTROL_MODES, SEASON_MODES
from .coordinator import HeatingOptimizerConfigEntry
from .entity import HomeEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([ControlModeSelect(entry), SeasonModeSelect(entry)])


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
            # control stops: thermostats back to their own schedule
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
