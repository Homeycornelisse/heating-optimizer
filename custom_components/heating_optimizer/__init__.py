"""Heating Optimizer - local, read-only heating analysis for Home Assistant.

Version 1 only reads data and gives advice. It never changes thermostats,
boilers or any other device.
"""

from __future__ import annotations

import logging
from datetime import datetime

import voluptuous as vol
from homeassistant.const import Platform
from homeassistant.core import (
    CoreState,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from . import websocket
from .const import (
    CONF_AREA,
    CONF_SHOW_PANEL,
    DOMAIN,
    EXPORT_DIR,
    SERVICE_EXPORT,
    SERVICE_REFRESH,
    STARTUP_DELAY,
)
from .coordinator import (
    HeatingOptimizerConfigEntry,
    HeatingOptimizerCoordinator,
    RuntimeData,
    build_home_config,
    entry_settings,
)
from .heating_core.report import to_csv, to_json

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

EXPORT_SCHEMA = vol.Schema(
    {
        vol.Optional("config_entry_id"): cv.string,
        vol.Optional("format", default="both"): vol.In(["json", "csv", "both"]),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register services and the panel's WebSocket command once."""
    websocket.async_register(hass)

    def _entries() -> list[HeatingOptimizerConfigEntry]:
        return [
            e for e in hass.config_entries.async_loaded_entries(DOMAIN) if getattr(e, "runtime_data", None)
        ]

    def _select(call: ServiceCall) -> list[HeatingOptimizerConfigEntry]:
        entries = _entries()
        wanted = call.data.get("config_entry_id")
        if wanted:
            entries = [e for e in entries if e.entry_id == wanted]
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_loaded_entry"
            )
        return entries

    async def _refresh(call: ServiceCall) -> None:
        for entry in _select(call):
            await entry.runtime_data.coordinator.async_request_refresh()

    async def _export(call: ServiceCall) -> ServiceResponse:
        fmt = call.data.get("format", "both")
        written: list[str] = []
        for entry in _select(call):
            result = entry.runtime_data.coordinator.data
            if result is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="no_analysis_yet"
                )
            stamp = dt_util.now().strftime("%Y%m%d-%H%M%S")
            folder = hass.config.path(EXPORT_DIR)
            files: dict[str, str] = {}
            if fmt in ("json", "both"):
                files[f"report-{stamp}.json"] = to_json(
                    result,
                    extra={
                        "integration": DOMAIN,
                        "entry_title": entry.title,
                        "exported_at": dt_util.now().isoformat(),
                        "note": "Values are measured, calculated or estimated as labelled per value.",
                    },
                )
            if fmt in ("csv", "both"):
                for name, text in to_csv(result).items():
                    files[f"report-{stamp}-{name}"] = text
            try:
                written.extend(await hass.async_add_executor_job(_write_files, folder, files))
            except OSError as err:
                raise HomeAssistantError(f"Could not write report: {err}") from err
        return {"files": written}

    hass.services.async_register(DOMAIN, SERVICE_REFRESH, _refresh, schema=vol.Schema({vol.Optional("config_entry_id"): cv.string}))
    hass.services.async_register(
        DOMAIN, SERVICE_EXPORT, _export, schema=EXPORT_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    return True


def _write_files(folder: str, files: dict[str, str]) -> list[str]:
    import os

    os.makedirs(folder, exist_ok=True)
    out = []
    for name, text in files.items():
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        out.append(path)
    return out


async def async_setup_entry(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> bool:
    home = build_home_config(entry)
    coordinator = HeatingOptimizerCoordinator(hass, entry, home)
    entry.runtime_data = RuntimeData(coordinator=coordinator, home=home)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _assign_room_areas(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_async_reload))

    if entry_settings(entry).get(CONF_SHOW_PANEL, True):
        from .panel import async_register_panel

        title = "Verwarming" if hass.config.language.startswith("nl") else "Heating"
        try:
            await async_register_panel(hass, title)
        except Exception:  # noqa: BLE001 - the panel is optional, sensors still work
            _LOGGER.exception("Could not register the Heating Optimizer panel")

    # Do not query the recorder while Home Assistant is still starting up:
    # run the first (heavy) analysis a minute after startup has finished.
    # When the entry is added or reloaded at runtime, start almost at once.
    delay = STARTUP_DELAY.total_seconds() if hass.state is not CoreState.running else 2.0

    @callback
    def _schedule_first(_hass: HomeAssistant) -> None:
        @callback
        def _run(_now: datetime) -> None:
            entry.async_create_background_task(
                hass, coordinator.async_refresh(), f"{DOMAIN}_first_refresh"
            )

        entry.async_on_unload(async_call_later(hass, delay, _run))

    entry.async_on_unload(async_at_started(hass, _schedule_first))
    return True


@callback
def _assign_room_areas(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> None:
    """Put each room device in its Home Assistant area (only if not set by the user)."""
    dev_reg = dr.async_get(hass)
    for sub in entry.subentries.values():
        area_id = sub.data.get(CONF_AREA)
        device = dev_reg.async_get_device(identifiers={(DOMAIN, f"{entry.entry_id}_{sub.subentry_id}")})
        if device is not None and area_id and device.area_id is None:
            dev_reg.async_update_device(device.id, area_id=area_id)


async def _async_reload(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> bool:
    from .panel import async_remove_panel

    async_remove_panel(hass)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
