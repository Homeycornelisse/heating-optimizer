"""Config flow: home settings, building info and rooms (as config subentries)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .const import (
    CONF_AREA,
    CONF_AWAY_DELAY,
    CONF_AWAY_PERSONS,
    CONF_AWAY_SWITCH,
    CONF_BATTERIES,
    CONF_CLIMATE,
    CONF_COMFORT_END,
    CONF_COMFORT_START,
    CONF_COMPARISON_PROFILE,
    CONF_CONSTRUCTION_YEAR,
    CONF_EFFICIENCY,
    CONF_ELECTRICITY_METER,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_ENERGY,
    CONF_EXTRA_TEMPERATURES,
    CONF_FLOW_TEMP,
    CONF_GAS_METER,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_HEAT_DEMAND,
    CONF_HEAT_SOURCE,
    CONF_HEATING_SYSTEM,
    CONF_HOUSE_TYPE,
    CONF_HUMIDITY,
    CONF_INSULATION,
    CONF_KNOWN_HEAT_LOSS,
    CONF_MAX_OVERSHOOT,
    CONF_MIN_COMFORT,
    CONF_NOTIFY_ENTITIES,
    CONF_NOTIFY_SERVICE,
    CONF_NOTIFY_TYPES,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_POWER,
    CONF_PRESENCE,
    CONF_RETURN_TEMP,
    CONF_SCAN_INTERVAL,
    CONF_SCHEDULE,
    CONF_SEASON_DEGREE_DAYS,
    CONF_SHOW_PANEL,
    CONF_TARGET,
    CONF_TEMPERATURE,
    CONF_UNCONTROLLED_RADIATOR,
    CONF_VALVE,
    CONF_VENTILATION,
    CONF_VENTILATION_TYPE,
    CONF_WINDOWS,
    DEFAULT_AWAY_DELAY,
    DEFAULT_MAX_OVERSHOOT,
    DEFAULT_MIN_COMFORT,
    DEFAULT_SCAN_INTERVAL_MIN,
    DEFAULT_SEASON_DEGREE_DAYS,
    DOMAIN,
    HEAT_SOURCES,
    HEATING_SYSTEMS,
    HOUSE_TYPES,
    INSULATION_LEVELS,
    NOTIFY_TYPES,
    ROOM_ENTITY_KEYS,
    SUBENTRY_ROOM,
    VENTILATION_TYPES,
)
from .heating_core.analytics.benchmark import COMPARISON_PROFILES

_LOGGER = logging.getLogger(__name__)


def _ent(domain: str | list[str], device_class: str | list[str] | None = None, multiple: bool = False):
    cfg: dict[str, Any] = {"domain": domain, "multiple": multiple}
    if device_class:
        cfg["device_class"] = device_class
    return selector.EntitySelector(selector.EntitySelectorConfig(**cfg))


def _num(min_v: float, max_v: float, step: float | str, unit: str | None = None):
    cfg: dict[str, Any] = {"min": min_v, "max": max_v, "step": step, "mode": selector.NumberSelectorMode.BOX}
    if unit:
        cfg["unit_of_measurement"] = unit
    return selector.NumberSelector(selector.NumberSelectorConfig(**cfg))


def _select(options: tuple[str, ...], key: str):
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=list(options), translation_key=key, mode=selector.SelectSelectorMode.DROPDOWN
        )
    )


HOME_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HEAT_SOURCE, default="gas_boiler"): _select(HEAT_SOURCES, "heat_source"),
        vol.Optional(CONF_EFFICIENCY): _num(0.1, 100.0, "any"),
        vol.Optional(CONF_GAS_PRICE): _num(0, 10, "any", "EUR/m³"),
        vol.Optional(CONF_ELECTRICITY_PRICE): _num(0, 5, "any", "EUR/kWh"),
        vol.Optional(CONF_GAS_PRICE_ENTITY): _ent(["sensor", "input_number", "number"]),
        vol.Optional(CONF_ELECTRICITY_PRICE_ENTITY): _ent(["sensor", "input_number", "number"]),
        vol.Optional(CONF_OUTDOOR_TEMPERATURE): _ent("sensor", "temperature"),
        vol.Optional(CONF_GAS_METER): _ent("sensor", "gas"),
        vol.Optional(CONF_ELECTRICITY_METER): _ent("sensor", "energy"),
    }
)

BUILDING_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_HOUSE_TYPE): _select(HOUSE_TYPES, "house_type"),
        vol.Optional(CONF_CONSTRUCTION_YEAR): _num(1500, 2100, 1),
        vol.Optional(CONF_INSULATION): _select(INSULATION_LEVELS, "insulation"),
        vol.Optional(CONF_HEATING_SYSTEM): _select(HEATING_SYSTEMS, "heating_system"),
        vol.Optional(CONF_COMPARISON_PROFILE): _select(COMPARISON_PROFILES, "comparison_profile"),
    }
)

ANALYSIS_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_MIN_COMFORT, default=DEFAULT_MIN_COMFORT): _num(10, 25, 0.5, "°C"),
        vol.Optional(CONF_MAX_OVERSHOOT, default=DEFAULT_MAX_OVERSHOOT): _num(0.2, 5, 0.1, "°C"),
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL_MIN): _num(5, 360, 5, "min"),
        vol.Optional(CONF_SEASON_DEGREE_DAYS, default=DEFAULT_SEASON_DEGREE_DAYS): _num(0, 6000, 10),
        vol.Optional(CONF_KNOWN_HEAT_LOSS): _num(10, 2000, "any", "W/K"),
        vol.Optional(CONF_SHOW_PANEL, default=True): selector.BooleanSelector(),
    }
)

PRESENCE_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_AWAY_PERSONS): _ent(["person", "device_tracker", "group"], multiple=True),
        vol.Optional(CONF_AWAY_SWITCH): _ent(["input_boolean", "binary_sensor", "switch"]),
        vol.Optional(CONF_AWAY_DELAY, default=DEFAULT_AWAY_DELAY): _num(0, 240, 5, "min"),
    }
)

NOTIFY_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_NOTIFY_ENTITIES): _ent("notify", multiple=True),
        vol.Optional(CONF_NOTIFY_SERVICE): selector.TextSelector(),
        vol.Optional(CONF_NOTIFY_TYPES, default=list(NOTIFY_TYPES)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(NOTIFY_TYPES), multiple=True, translation_key="notify_types",
                mode=selector.SelectSelectorMode.LIST,
            )
        ),
    }
)

ROOM_ENTITIES_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_CLIMATE): _ent("climate"),
        vol.Optional(CONF_SCHEDULE): _ent("schedule"),
        vol.Optional(CONF_COMFORT_START): _ent(["input_datetime", "input_text", "text", "sensor"]),
        vol.Optional(CONF_COMFORT_END): _ent(["input_datetime", "input_text", "text", "sensor"]),
        vol.Optional(CONF_TEMPERATURE): _ent("sensor", "temperature"),
        vol.Optional(CONF_EXTRA_TEMPERATURES): _ent("sensor", "temperature", multiple=True),
        vol.Optional(CONF_TARGET): _ent(["number", "input_number", "sensor"]),
        vol.Optional(CONF_HEAT_DEMAND): _ent(["sensor", "binary_sensor"]),
        vol.Optional(CONF_HUMIDITY): _ent("sensor", "humidity"),
        vol.Optional(CONF_VALVE): _ent(["sensor", "number", "valve"]),
        vol.Optional(CONF_WINDOWS): _ent("binary_sensor", ["window", "door", "opening"], multiple=True),
        vol.Optional(CONF_BATTERIES): selector.EntitySelector(
            selector.EntitySelectorConfig(
                filter=[
                    selector.EntityFilterSelectorConfig(domain="sensor", device_class="battery"),
                    selector.EntityFilterSelectorConfig(domain="binary_sensor", device_class="battery"),
                ],
                multiple=True,
            )
        ),
        vol.Optional(CONF_PRESENCE): _ent("binary_sensor", ["occupancy", "presence", "motion"], multiple=True),
        vol.Optional(CONF_POWER): _ent("sensor", "power"),
        vol.Optional(CONF_ENERGY): _ent("sensor", "energy"),
        vol.Optional(CONF_FLOW_TEMP): _ent("sensor", "temperature"),
        vol.Optional(CONF_RETURN_TEMP): _ent("sensor", "temperature"),
        vol.Optional(CONF_UNCONTROLLED_RADIATOR): selector.BooleanSelector(),
        vol.Optional(CONF_VENTILATION_TYPE): _select(VENTILATION_TYPES, "ventilation_type"),
        vol.Optional(CONF_VENTILATION): _ent(
            ["fan", "input_select", "select", "sensor", "number", "input_number", "switch", "binary_sensor"]
        ),
    }
)


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in data.items() if v not in (None, "", [])}


async def energy_dashboard_suggestions(hass: HomeAssistant) -> dict[str, Any]:
    """Read gas/grid settings from the Energy dashboard, if configured (read only)."""
    out: dict[str, Any] = {}
    if "energy" not in hass.config.components:
        return out
    try:
        from homeassistant.components.energy.data import async_get_manager

        prefs = (await async_get_manager(hass)).data
    except Exception:  # noqa: BLE001 - suggestions are optional
        _LOGGER.debug("Energy dashboard preferences not available", exc_info=True)
        return out
    if not prefs:
        return out
    for source in prefs.get("energy_sources", []):
        if source.get("type") == "gas":
            if source.get("stat_energy_from", "").startswith("sensor."):
                out[CONF_GAS_METER] = source["stat_energy_from"]
            if source.get("number_energy_price") is not None:
                out[CONF_GAS_PRICE] = source["number_energy_price"]
            if source.get("entity_energy_price"):
                out[CONF_GAS_PRICE_ENTITY] = source["entity_energy_price"]
        elif source.get("type") == "grid":
            flow = source.get("stat_energy_from") or (
                (source.get("flow_from") or [{}])[0].get("stat_energy_from")
            )
            if flow and flow.startswith("sensor."):
                out[CONF_ELECTRICITY_METER] = flow
            price = source.get("number_energy_price")
            if price is None and source.get("flow_from"):
                price = source["flow_from"][0].get("number_energy_price")
            if price is not None:
                out[CONF_ELECTRICITY_PRICE] = price
            if source.get("entity_energy_price"):
                out[CONF_ELECTRICITY_PRICE_ENTITY] = source["entity_energy_price"]
    return out


class HeatingOptimizerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up one home."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HeatingOptimizerOptionsFlow:
        return HeatingOptimizerOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_ROOM: RoomSubentryFlow}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        # One home only: "single_config_entry" in manifest.json makes Home
        # Assistant abort a second flow before it gets here.
        if user_input is not None:
            self._data.update(_clean(user_input))
            return await self.async_step_building()
        schema = self.add_suggested_values_to_schema(
            HOME_SCHEMA, await energy_dashboard_suggestions(self.hass)
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_building(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(_clean(user_input))
            return self.async_create_entry(title="Heating Optimizer", data=self._data)
        return self.async_show_form(step_id="building", data_schema=BUILDING_SCHEMA)


class HeatingOptimizerOptionsFlow(OptionsFlow):
    """Change home, building and analysis settings. Rooms are subentries.

    The entry's update listener reloads the entry after options *and* room
    (subentry) changes, so OptionsFlowWithReload is not used.
    """

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            self._data = {**current, **_clean(user_input)}
            for key in HOME_SCHEMA.schema:
                if str(key) not in user_input and not isinstance(key, vol.Required):
                    self._data.pop(str(key), None)
            return await self.async_step_building()
        return self.async_show_form(
            step_id="init", data_schema=self.add_suggested_values_to_schema(HOME_SCHEMA, current)
        )

    async def async_step_building(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            for key in BUILDING_SCHEMA.schema:
                self._data.pop(str(key), None)
            self._data.update(_clean(user_input))
            return await self.async_step_analysis()
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="building", data_schema=self.add_suggested_values_to_schema(BUILDING_SCHEMA, current)
        )

    async def async_step_analysis(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(_clean(user_input))
            return await self.async_step_presence()
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="analysis", data_schema=self.add_suggested_values_to_schema(ANALYSIS_SCHEMA, current)
        )


    async def async_step_presence(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            for key in PRESENCE_SCHEMA.schema:
                self._data.pop(str(key), None)
            self._data.update(_clean(user_input))
            return await self.async_step_notify()
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="presence", data_schema=self.add_suggested_values_to_schema(PRESENCE_SCHEMA, current)
        )

    async def async_step_notify(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            for key in NOTIFY_SCHEMA.schema:
                self._data.pop(str(key), None)
            data = _clean(user_input)
            if CONF_NOTIFY_SERVICE in data:
                data[CONF_NOTIFY_SERVICE] = data[CONF_NOTIFY_SERVICE].strip().removeprefix("notify.")
            data.setdefault(CONF_NOTIFY_TYPES, [])
            self._data.update(data)
            return self.async_create_entry(data=self._data)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="notify", data_schema=self.add_suggested_values_to_schema(NOTIFY_SCHEMA, current)
        )


def suggest_room_entities(hass: HomeAssistant, area_id: str) -> dict[str, Any]:
    """Guess sensible entities for a room from its Home Assistant area."""
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    entries = list(er.async_entries_for_area(ent_reg, area_id))
    for device in dr.async_entries_for_area(dev_reg, area_id):
        for entry in er.async_entries_for_device(ent_reg, device.id):
            if entry.area_id in (None, area_id) and entry not in entries:
                entries.append(entry)
    out: dict[str, Any] = {}
    windows: list[str] = []
    climate_devices: set[str] = set()
    for entry in entries:
        if entry.disabled_by is not None:
            continue
        if entry.domain == "climate" and CONF_CLIMATE not in out:
            out[CONF_CLIMATE] = entry.entity_id
            if entry.device_id:
                climate_devices.add(entry.device_id)
    for entry in entries:
        if entry.disabled_by is not None:
            continue
        state = hass.states.get(entry.entity_id)
        device_class = entry.device_class or entry.original_device_class or (
            state.attributes.get("device_class") if state else None
        )
        unit = state.attributes.get("unit_of_measurement") if state else None
        eid = entry.entity_id
        if entry.domain == "sensor":
            if device_class == "temperature" and CONF_TEMPERATURE not in out:
                out[CONF_TEMPERATURE] = eid
            elif device_class == "humidity" and CONF_HUMIDITY not in out:
                out[CONF_HUMIDITY] = eid
            elif device_class == "power" and CONF_POWER not in out:
                out[CONF_POWER] = eid
            elif (
                unit == "%"
                and device_class is None
                and entry.device_id in climate_devices
                and CONF_HEAT_DEMAND not in out
            ):
                # e.g. Tado "heating" demand percentage on the thermostat device
                out[CONF_HEAT_DEMAND] = eid
        elif entry.domain == "binary_sensor":
            if device_class in ("window", "door", "opening"):
                windows.append(eid)
            elif device_class in ("occupancy", "presence", "motion"):
                out.setdefault(CONF_PRESENCE, []).append(eid)
    if windows:
        out[CONF_WINDOWS] = windows
    return out


class RoomSubentryFlow(ConfigSubentryFlow):
    """Add or reconfigure a room."""

    def __init__(self) -> None:
        self._room: dict[str, Any] = {}
        self._title: str | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            area_id = user_input[CONF_AREA]
            entry = self._get_entry()
            if any(s.data.get(CONF_AREA) == area_id for s in entry.subentries.values()):
                errors[CONF_AREA] = "area_already_configured"
            else:
                area = ar.async_get(self.hass).async_get_area(area_id)
                self._title = user_input.get("name") or (area.name if area else area_id)
                self._room = {CONF_AREA: area_id}
                return await self.async_step_entities()
        schema = vol.Schema(
            {
                vol.Required(CONF_AREA): selector.AreaSelector(),
                vol.Optional("name"): selector.TextSelector(),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_entities(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**self._room, **_clean(user_input)}
            if not (data.get(CONF_CLIMATE) or data.get(CONF_TEMPERATURE)):
                errors["base"] = "need_temperature"
            else:
                return self.async_create_entry(
                    title=self._title or "Room", data=data, unique_id=data[CONF_AREA]
                )
        suggestions = suggest_room_entities(self.hass, self._room[CONF_AREA])
        return self.async_show_form(
            step_id="entities",
            data_schema=self.add_suggested_values_to_schema(ROOM_ENTITIES_SCHEMA, user_input or suggestions),
            errors=errors,
            description_placeholders={"room": self._title or ""},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {CONF_AREA: subentry.data.get(CONF_AREA), **_clean(user_input)}
            if not (data.get(CONF_CLIMATE) or data.get(CONF_TEMPERATURE)):
                errors["base"] = "need_temperature"
            else:
                return self.async_update_and_abort(self._get_entry(), subentry, data=data)
        current = {k: v for k, v in subentry.data.items() if k in ROOM_ENTITY_KEYS}
        if isinstance(current.get(CONF_PRESENCE), str):
            current[CONF_PRESENCE] = [current[CONF_PRESENCE]]
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(ROOM_ENTITIES_SCHEMA, user_input or current),
            errors=errors,
            description_placeholders={"room": subentry.title},
        )
