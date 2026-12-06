"""Heating Optimizer - local heating analysis and optional control for Home Assistant.

By default it only reads data and gives advice. The opt-in automatic control
(select "Automatic control", default off) can set room thermostat setpoints;
it never changes boiler or safety settings.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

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
from homeassistant.helpers.event import async_call_later, async_track_time_change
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

#: The last analysis of an entry that is being reloaded (e.g. after saving a
#: room). The new coordinator starts with it, so the panel and sensors keep
#: showing the analysis instead of "first analysis not ready" until the new
#: one is done. Not kept across a restart of Home Assistant.
_LAST_RESULT: dict[str, Any] = {}

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATE,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.NUMBER,
]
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
        """Recalculate now: the analysis (incl. the boiler part of the score) and the hot water habits.

        The coordinator's debouncer runs a first request at once. The learned
        hot water habits are relearned from the recorder at the next control
        cycle, so a new water sensor is used at once (audit HO-A-088).
        """
        for entry in _select(call):
            control = entry.runtime_data.control
            if control is not None and hasattr(control, "_dhw_profile_at"):
                control._dhw_profile_at = None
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
            from homeassistant.loader import async_get_integration

            version = (await async_get_integration(hass, DOMAIN)).version
            stamp = dt_util.now().strftime("%Y%m%d-%H%M%S")
            folder = hass.config.path(EXPORT_DIR)
            files: dict[str, str] = {}
            if fmt in ("json", "both"):
                files[f"report-{stamp}.json"] = to_json(
                    result,
                    extra=_research_header(entry, version),
                )
            if fmt in ("csv", "both"):
                for name, text in to_csv(result).items():
                    files[f"report-{stamp}-{name}"] = text
            try:
                written.extend(await hass.async_add_executor_job(_write_files, folder, files))
            except OSError as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="export_failed",
                    translation_placeholders={"folder": folder, "error": str(err)},
                ) from err
        return {"files": written}

    hass.services.async_register(DOMAIN, SERVICE_REFRESH, _refresh, schema=vol.Schema({vol.Optional("config_entry_id"): cv.string}))
    hass.services.async_register(
        DOMAIN, SERVICE_EXPORT, _export, schema=EXPORT_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    return True


def _research_header(entry: HeatingOptimizerConfigEntry, version: str | None) -> dict[str, Any]:
    """What a researcher needs to reproduce and check an export, without
    personal data (no entity ids, names or places)."""
    from .heating_core.analytics.score import coverage

    rt = entry.runtime_data
    control, store, home = rt.control, rt.store, rt.home
    result = rt.coordinator.data
    return {
        "integration": DOMAIN,
        "integration_version": str(version) if version else None,
        "exported_at": dt_util.now().isoformat(),
        "data": "measured",  # synthetic test data is never exported through this action
        "note": "Values are measured, calculated or estimated as labelled per value; savings are estimates, not proven causes.",
        "setup": {
            "heat_source": home.heat_source.type.value,
            "efficiency": home.heat_source.efficiency,
            "known_heat_loss_w_per_k": home.known_heat_loss,
            "rooms": len(home.rooms),
            "house_type": home.building.house_type,
            "construction_year": home.building.construction_year,
        },
        "control": {
            "mode": control.state.mode if control else None,
            "activated": store.activated.isoformat() if store and store.activated else None,
            "season_mode": control.state.season_mode if control else None,
        },
        "coverage": coverage(getattr(result, "score_inputs", None)),
        "references": list(store.references) if store else [],
    }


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
    if (last := _LAST_RESULT.pop(entry.entry_id, None)) is not None:
        coordinator.data = last
    from datetime import timedelta

    from .const import (
        CONF_AWAY_DELAY,
        CONF_AWAY_PERSONS,
        CONF_AWAY_SWITCH,
        CONF_NOTIFY_ENTITIES,
        CONF_NOTIFY_SERVICE,
        CONF_NOTIFY_TYPES,
        DEFAULT_AWAY_DELAY,
        NOTIFY_TYPES,
    )
    from .control import ControlManager, ControlState
    from .notifier import Notifier
    from .storage import HeatingStore

    settings = entry_settings(entry)
    store = HeatingStore(hass, entry.entry_id)
    await store.async_load()
    from .const import TAKEOVER_NOTIFY_TYPES

    # The takeover notifications are on by default, also for existing installs
    # (whose chosen kinds predate them). Each kind is switched on once: a kind
    # the user switched off afterwards stays off.
    seen = store.data.get("takeover_notify_seen")
    if seen is None:
        seen = [k for k in TAKEOVER_NOTIFY_TYPES if k != "no_data"] if store.data.get("takeover_notify_added") else []
    new = [k for k in TAKEOVER_NOTIFY_TYPES if k not in seen]
    if new:
        chosen = store.notify_types
        if chosen is None:
            chosen = list(settings.get(CONF_NOTIFY_TYPES, list(NOTIFY_TYPES)))
        store.data["notify_types"] = sorted(set(chosen) | set(new))
        store.data["takeover_notify_added"] = True
        store.data["takeover_notify_seen"] = list(TAKEOVER_NOTIFY_TYPES)
        store.save()
    coordinator.store = store
    notifier = Notifier(
        hass,
        store,
        entities=settings.get(CONF_NOTIFY_ENTITIES),
        service=settings.get(CONF_NOTIFY_SERVICE),
        types=settings.get(CONF_NOTIFY_TYPES, list(NOTIFY_TYPES)),
    )
    control = ControlManager(
        hass,
        entry,
        home.rooms,
        ControlState(),
        away_persons=settings.get(CONF_AWAY_PERSONS),
        away_switch=settings.get(CONF_AWAY_SWITCH),
        away_delay=timedelta(minutes=float(settings.get(CONF_AWAY_DELAY, DEFAULT_AWAY_DELAY))),
        store=store,
        notifier=notifier,
    )
    entry.runtime_data = RuntimeData(coordinator=coordinator, home=home, control=control)
    entry.runtime_data.notifier = notifier
    entry.runtime_data.store = store
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Entities have restored mode/settings by now; start the control loop.
    control.async_start()
    entry.async_on_unload(control.async_stop)

    @callback
    def _after_analysis() -> None:
        from .issues import async_check_heat_demand, async_check_missing

        hass.async_create_task(notifier.async_check_result(coordinator.data), eager_start=True)
        async_check_missing(hass, settings, home.rooms, store.boiler)
        async_check_heat_demand(hass, home.rooms)

    entry.async_on_unload(coordinator.async_add_listener(_after_analysis))

    async def _weekly() -> None:
        gas = await _gas_last_week(hass, home.gas_meter)
        body = notifier.weekly_body(
            coordinator.data, gas, home.gas_price,
            coordinator.data.measured_savings_percent if coordinator.data else None,
        )
        await notifier.async_alert("weekly", f"weekly:{dt_util.now().date().isoformat()}", {"body": body})

    notifier.async_start(_weekly)
    entry.async_on_unload(notifier.async_stop)
    _assign_room_areas(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_async_reload))

    if entry_settings(entry).get(CONF_SHOW_PANEL, True):
        from .panel import async_register_panel

        try:
            await async_register_panel(hass, "Heating Optimizer")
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

    # "Today" sensors (gas today, heating gas today) restart at local
    # midnight. Without this they kept yesterday's value until the next
    # scheduled update (up to the scan interval) after midnight: a delayed
    # update, not a wrong calculation (audit HO-A-087). Refresh just after
    # local midnight; the time is local, so DST changes are followed.
    @callback
    def _midnight(_now: datetime) -> None:
        if coordinator.data is not None:
            entry.async_create_background_task(hass, coordinator.async_refresh(), f"{DOMAIN}_midnight_refresh")

    entry.async_on_unload(async_track_time_change(hass, _midnight, hour=0, minute=0, second=45))
    return True


async def _gas_last_week(hass: HomeAssistant, gas_meter: str | None) -> float | None:
    if not gas_meter:
        return None
    from datetime import timedelta

    from homeassistant.components.recorder import get_instance, statistics

    end = dt_util.utcnow()
    rows = await get_instance(hass).async_add_executor_job(
        statistics.statistics_during_period,
        hass, end - timedelta(days=7), end, {gas_meter}, "hour", {"volume": "m³"}, {"change"},
    )
    values = [r.get("change") for r in rows.get(gas_meter, []) if r.get("change") is not None]
    return round(sum(v for v in values if v >= 0), 2) if values else None


@callback
def _assign_room_areas(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> None:
    """Link room devices to the home device and put them in their area.

    The area is only set if the user has not chosen one. Devices are found by
    walking this entry's devices, so no deprecated lookup or ``via_device``
    tuple is needed.
    """
    dev_reg = dr.async_get(hass)
    by_identifier: dict[str, dr.DeviceEntry] = {}
    for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
        for domain, ident in device.identifiers:
            if domain == DOMAIN:
                by_identifier[ident] = device
    home = by_identifier.get(entry.entry_id)
    for sub in entry.subentries.values():
        device = by_identifier.get(f"{entry.entry_id}_{sub.subentry_id}")
        if device is None:
            continue
        changes: dict[str, Any] = {}
        area_id = sub.data.get(CONF_AREA)
        if area_id and device.area_id is None:
            changes["area_id"] = area_id
        if home is not None and device.via_device_id != home.id:
            changes["via_device_id"] = home.id
        if changes:
            dev_reg.async_update_device(device.id, **changes)


async def _async_reload(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_entry(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> None:
    """The integration is deleted: give the thermostats back to their own schedule
    if automatic control was steering them."""
    _LAST_RESULT.pop(entry.entry_id, None)
    control = getattr(getattr(entry, "runtime_data", None), "control", None)
    if control is not None and control.state.mode == "active":
        await control.async_hand_back("removed", timers_too=True)


async def async_unload_entry(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> bool:
    from .panel import async_remove_panel

    async_remove_panel(hass)
    store = getattr(getattr(entry, "runtime_data", None), "store", None)
    if store is not None:
        await store.async_flush()
    runtime = getattr(entry, "runtime_data", None)
    coordinator = getattr(runtime, "coordinator", None)
    if coordinator is not None and coordinator.data is not None:
        _LAST_RESULT[entry.entry_id] = coordinator.data
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
