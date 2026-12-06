"""WebSocket API for the Heating Optimizer sidebar panel.

Reads the analysis and control state; the only writes are resuming a paused
room, saving a room's own weekly schedule, choosing notifications, sending a
test notification (admins only) and hiding or snoozing advice, and adding, changing or removing rooms (admins only).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import BATTERY_LOW_PERCENT, CONF_AREA, DOMAIN, NOTIFY_TYPES, SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry, entry_settings
from .heating_core.analytics.assessment import REFERENCE_HOUSEHOLD_GAS, Finding, assess
from .heating_core.control.timewindow import normalize_week
from .recommendation_texts import localize


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_result)
    websocket_api.async_register_command(hass, ws_resume)
    websocket_api.async_register_command(hass, ws_override)
    websocket_api.async_register_command(hass, ws_set_schedule)
    websocket_api.async_register_command(hass, ws_dismiss)
    websocket_api.async_register_command(hass, ws_set_notify)
    websocket_api.async_register_command(hass, ws_test_notify)
    websocket_api.async_register_command(hass, ws_rooms)
    websocket_api.async_register_command(hass, ws_room_suggest)
    websocket_api.async_register_command(hass, ws_room_save)
    websocket_api.async_register_command(hass, ws_room_delete)
    websocket_api.async_register_command(hass, ws_boiler)
    websocket_api.async_register_command(hass, ws_boiler_save)
    websocket_api.async_register_command(hass, ws_reference_reset)


def _dhw_payload(hass: HomeAssistant, control) -> dict[str, Any] | None:
    """Hot water now: on or off, and why (for the overview)."""
    cfg = control.store.boiler if control.store is not None else {}
    entity = cfg.get("dhw_entity")
    if not entity:
        return None
    st = hass.states.get(entity)
    return {"state": st.state if st is not None else None, **control.dhw_status()}


def _control_payload(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> dict[str, Any] | None:
    control = entry.runtime_data.control
    if control is None:
        return None
    reg = er.async_get(hass)

    def eid(suffix: str) -> str | None:
        return reg.async_get_entity_id(_platform(suffix), DOMAIN, f"{entry.entry_id}_{suffix}")

    st = control.state
    rooms: dict[str, Any] = {}
    for room_id, rc in control.rooms.items():
        room = st.room(room_id)
        ci = control.comfort_info(rc)
        on, nxt, source = ci["on"], ci["next"], ci["source"]
        rooms[room_id] = {
            "enabled": room.enabled,
            "room_mode": room.option,
            "automatic": room.mode == "auto",
            "hold": room.hold,
            "safety_limit": room.limit,
            "safety_limit_computed": room.limit_computed,
            "lowest_safe_temperature": room.t_safe,
            "timer": control.uses_timer(rc),
            "overlay_until": room.overlay_until.isoformat() if room.overlay_until else None,
            "foreign_overlay": room.foreign_overlay,
            "changes_today": room.changes_today,
            "comfort": room.comfort,
            "eco": room.eco,
            "allowed_drop": room.allowed_drop,
            "max_setback": room.max_setback,
            "uncontrolled_radiator": rc.uncontrolled_radiator,
            "compensate": room.compensate,
            "room_sensor": rc.temperature,
            "schedule": rc.schedule,
            "schedule_name": _name(hass, rc.schedule),
            "schedule_source": source,
            "comfort_start_entity": rc.comfort_start,
            "comfort_end_entity": rc.comfort_end,
            "comfort_times": [ci["start"], ci["end"]] if ci["start"] else None,
            "comfort_problems": ci["problems"],
            "own_schedule": control.own_schedule(room_id),
            "presence": {
                "sensors": list(rc.presence),
                "heat_on_presence": room.heat_on_presence,
                "eco_on_absence": room.eco_on_absence,
                "presence_delay": room.presence_delay_min,
                "absence_delay": room.absence_delay_min,
                "occupied": room.occupied,
                "last_seen": room.last_seen.isoformat() if room.last_seen else None,
            }
            if rc.presence
            else None,
            "schedule_state": None if on is None else ("on" if on else "off"),
            "schedule_next": nxt.isoformat() if nxt else None,
            "decision": room.decision.as_dict() if room.decision else None,
            "paused_until": room.paused_until.isoformat() if room.paused_until else None,
            "pause_reason": room.pause_reason,
            "override": room.override,
            "no_effect_until": room.no_effect_until.isoformat() if room.no_effect_until else None,
            "windows": [
                {"entity_id": w, "name": _name(hass, w) or w, "open": getattr(hass.states.get(w), "state", None) == "on"}
                for w in rc.windows
            ],
            "window_delay": room.window_delay_min,
            "reading": room.reading,
            "window_open_since": room.window_open_since.isoformat() if room.window_open_since else None,
            "entities": {
                "enabled": eid(f"{room_id}_room_mode"),
                "room_mode": eid(f"{room_id}_room_mode"),
                "safety_limit": eid(f"{room_id}_safety_limit"),
                "resume_at": eid(f"{room_id}_resume_at"),
                "comfort": eid(f"{room_id}_comfort_temperature"),
                "eco": eid(f"{room_id}_eco_temperature"),
                "allowed_drop": eid(f"{room_id}_allowed_drop"),
                "max_setback": eid(f"{room_id}_max_setback"),
                "compensate": eid(f"{room_id}_compensation"),
                "heat_on_presence": eid(f"{room_id}_heat_on_presence"),
                "eco_on_absence": eid(f"{room_id}_eco_on_absence"),
                "presence_delay": eid(f"{room_id}_presence_delay"),
                "absence_delay": eid(f"{room_id}_absence_delay"),
                "window_delay": eid(f"{room_id}_window_delay"),
            },
        }
    return {
        "mode": st.mode,
        "away": control.away,
        "bypass_hot": list(st.bypass_hot),
        "dhw": _dhw_payload(hass, control),
        "activated": control.store.activated.isoformat() if control.store and control.store.activated else None,
        "changes_today": st.changes_today,
        "writes_today": st.writes_today,
        "write_budget": st.write_budget,
        "overlay_min": st.overlay_min,
        "resume_after_min": st.resume_after_min,
        "max_changes_per_day": st.max_changes_per_day,
        "max_temperature": st.max_temperature,
        "min_interval_min": st.min_interval_min,
        "default_preheat_min": st.default_preheat_min,
        "max_offset": st.max_offset,
        "entities": {
            "mode": eid("control_mode"),
            "season_mode": eid("season_mode"),
            "max_temperature": eid("max_temperature"),
            "min_interval_min": eid("min_interval"),
            "max_changes_per_day": eid("max_changes_per_day"),
            "default_preheat_min": eid("default_preheat"),
            "max_offset": eid("max_offset"),
            "overlay_duration": eid("overlay_duration"),
            "resume_after": eid("resume_after"),
            "write_budget": eid("write_budget"),
            "limit_drop_hour": eid("limit_drop_hour"),
            "writes_today": eid("writes_today"),
        },
        "rooms": rooms,
        "log": list(st.log)[:30],
    }


def _platform(suffix: str) -> str:
    if suffix in ("control_mode", "season_mode") or suffix.endswith("room_mode"):
        return "select"
    if suffix.endswith(("safety_limit", "resume_at", "writes_today")):
        return "sensor"
    if suffix.endswith(("compensation", "heat_on_presence", "eco_on_absence")):
        return "switch"
    return "number"


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/override",
        vol.Required("room_id"): str,
        vol.Required("temperature"): vol.All(vol.Coerce(float), vol.Range(min=5, max=30)),
    }
)
@websocket_api.async_response
async def ws_override(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Set a room temperature by hand from the panel (held until the next schedule change)."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        control = getattr(getattr(entry, "runtime_data", None), "control", None)
        if control is not None and msg["room_id"] in control.rooms:
            try:
                value = await control.async_override(msg["room_id"], msg["temperature"])
            except ValueError as err:
                connection.send_error(msg["id"], str(err), "Thermostat unavailable")
                return
            except Exception as err:  # noqa: BLE001 - report a failing thermostat to the panel
                connection.send_error(msg["id"], "set_failed", str(err))
                return
            connection.send_result(msg["id"], {"temperature": value})
            return
    connection.send_error(msg["id"], "not_found", "Unknown room")


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/resume", vol.Required("room_id"): str}
)
@callback
def ws_resume(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        control = getattr(getattr(entry, "runtime_data", None), "control", None)
        if control is not None and msg["room_id"] in control.rooms:
            control.resume(msg["room_id"])
            connection.send_result(msg["id"], {"resumed": True})
            return
    connection.send_error(msg["id"], "not_found", "Unknown room")


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_schedule",
        vol.Required("room_id"): str,
        # None removes the room's own schedule
        vol.Required("week"): vol.Any(None, list),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_schedule(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        week = None if msg["week"] is None else normalize_week(msg["week"])
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        control = getattr(getattr(entry, "runtime_data", None), "control", None)
        if control is not None and msg["room_id"] in control.rooms:
            await control.async_set_own_schedule(msg["room_id"], week)
            connection.send_result(msg["id"], {"week": week})
            return
    connection.send_error(msg["id"], "not_found", "Unknown room")


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/dismiss",
        vol.Required("key"): vol.All(str, vol.Length(min=3, max=200)),
        # days: hide for that many days; null with forever=false: show again
        vol.Optional("days"): vol.Any(None, vol.All(int, vol.Range(min=1, max=365))),
        vol.Optional("forever", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_dismiss(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    days = msg.get("days")
    until = dt_util.utcnow() + timedelta(days=days) if days else None
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        control = getattr(getattr(entry, "runtime_data", None), "control", None)
        if control is not None and control.store is not None:
            await control.store.async_dismiss(msg["key"], until, forever=msg["forever"])
            connection.send_result(msg["id"], {"key": msg["key"]})
            return
    connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")


def _notifier(hass: HomeAssistant):
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        notifier = getattr(getattr(entry, "runtime_data", None), "notifier", None)
        if notifier is not None:
            return notifier
    return None


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/set_notify", vol.Required("types"): [vol.In(NOTIFY_TYPES)]}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_notify(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    notifier = _notifier(hass)
    if notifier is None or notifier.store is None:
        connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")
        return
    await notifier.store.async_set_notify_types(sorted(set(msg["types"])))
    connection.send_result(msg["id"], {"types": sorted(notifier.types)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/test_notify"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_test_notify(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    notifier = _notifier(hass)
    if notifier is None or not notifier.enabled:
        connection.send_error(msg["id"], "no_target", "No notification target configured")
        return
    await notifier.async_alert("test", f"test:{dt_util.utcnow().timestamp()}", {})
    connection.send_result(msg["id"], {"sent": True})


def entry_payload(hass: HomeAssistant, entry: HeatingOptimizerConfigEntry) -> dict[str, Any]:
    coordinator = entry.runtime_data.coordinator
    home = entry.runtime_data.home
    result = coordinator.data
    lang = hass.config.language
    settings = entry_settings(entry)
    rooms_cfg = {r.room_id: r for r in home.rooms}
    payload: dict[str, Any] = {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "currency": hass.config.currency,
        "language": lang,
        "last_update_success": coordinator.last_update_success,
        "update_interval_min": (
            coordinator.update_interval.total_seconds() / 60 if coordinator.update_interval else None
        ),
        "settings": {
            "heat_source": settings.get("heat_source"),
            "efficiency": settings.get("efficiency"),
            "gas_price": settings.get("gas_price"),
            "electricity_price": settings.get("electricity_price"),
            "outdoor_temperature": home.outdoor_temperature,
            "gas_meter": home.gas_meter,
            "known_heat_loss": home.known_heat_loss,
        },
        "result": None,
        "notify": _notify_payload(entry),
        "control": _control_payload(hass, entry),
        "rooms": [],
        "recommendations": [],
    }
    for sub in entry.subentries.values():
        if sub.subentry_type != SUBENTRY_ROOM:
            continue
        rc = rooms_cfg.get(sub.subentry_id)
        payload["rooms"].append(
            {
                "room_id": sub.subentry_id,
                "name": sub.title,
                "area_id": sub.data.get(CONF_AREA),
                "sources": {
                    "climate": rc.climate if rc else None,
                    "temperature": rc.temperature if rc else None,
                    "heat_demand": rc.heat_demand if rc else None,
                    "humidity": rc.humidity if rc else None,
                    "ventilation": rc.ventilation if rc else None,
                },
                "ventilation_type": rc.ventilation_type if rc else None,
                "batteries": _batteries(hass, rc, sub.data.get(CONF_AREA)) if rc else [],
                "profile": None,
                "recommendations": [],
            }
        )
    if result is None:
        return payload
    data = result.as_dict()
    payload["result"] = {
        "generated_at": data["generated_at"],
        "data_quality": data["data_quality"],
        "values": data["values"],
        "issues": data["issues"],
        "heat_cost_now": data["heat_cost_now"],
        "score_inputs": data.get("score_inputs"),
        "references": list(store.references) if (store := entry.runtime_data.store) is not None else [],
        "reference_from": store.data.get("reference_from") if store is not None else None,
        "heating_limit_details": data.get("heating_limit_details"),
        "savings_breakdown": data.get("savings_breakdown"),
        "benchmark": data.get("benchmark"),
        "use_week": data.get("use_week"),
        "difference": data.get("difference"),
    }
    profiles = {r["room_id"]: r for r in data["rooms"]}
    from .comfort_texts import advice_text

    for room in payload["rooms"]:
        room["profile"] = profiles.get(room["room_id"])
        advice = room["profile"].get("comfort_advice") if room["profile"] else None
        room["comfort_text"] = advice_text(advice, room["name"], hass.config.language)
    store = entry.runtime_data.control.store if entry.runtime_data.control else None
    now = dt_util.utcnow()
    findings: list[Finding] = []
    for rec in result.recommendations:
        item = localize(rec, lang)
        target = next((r for r in payload["rooms"] if r["name"] == rec.room), None)
        item["room_id"] = target["room_id"] if target else None
        key = f"{rec.code}:{item['room_id'] or '-'}"
        dismissed = bool(store and store.is_dismissed(key, now))
        finding = Finding(key, rec.code, rec.room, dismissed)
        findings.append(finding)
        item.update(
            key=key,
            kind=finding.kind,
            weight=finding.weight,
            dismissed=dismissed,
            dismissed_until=store.dismissed_until(key) if dismissed and store else None,
        )
        if target is not None:
            target["recommendations"].append(item)
        payload["recommendations"].append(item)
    # biggest impact first; dismissed ones last
    payload["recommendations"].sort(key=lambda r: (r["dismissed"], -r["weight"]))
    payload["assessment"] = _assessment(entry, result, findings)
    return payload


def _assessment(entry: HeatingOptimizerConfigEntry, result, findings: list[Finding]) -> dict[str, Any]:
    control = entry.runtime_data.control
    rooms = list(control.rooms.values()) if control else []
    without = sum(1 for rc in rooms if rc.climate and not control.has_comfort_source(rc))
    season = control.season if control else "heating"
    a = assess(
        findings,
        control_mode=control.state.mode if control else None,
        rooms_total=len(rooms),
        rooms_without_comfort=without,
        season=season,
        inputs=getattr(result, "score_inputs", None),
    )
    return {
        **a.as_dict(),
        "season": season,
        "season_mode": control.state.season_mode if control else "auto",
        "reference_household_gas": REFERENCE_HOUSEHOLD_GAS,
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/result"})
@callback
def ws_result(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    entries = [
        e for e in hass.config_entries.async_loaded_entries(DOMAIN) if getattr(e, "runtime_data", None)
    ]
    connection.send_result(msg["id"], {"entries": [entry_payload(hass, e) for e in entries]})


def _notify_payload(entry: HeatingOptimizerConfigEntry) -> dict[str, Any]:
    n = getattr(entry.runtime_data, "notifier", None)
    if n is None:
        return {"enabled": False, "targets": [], "types": [], "all_types": list(NOTIFY_TYPES)}
    return {
        "enabled": n.enabled,
        "targets": [*n.entities, *([f"notify.{n.service}"] if n.service else [])],
        "types": sorted(n.types),
        "all_types": list(NOTIFY_TYPES),
    }


def _batteries(hass: HomeAssistant, rc, area_id: str | None) -> list[dict[str, Any]]:
    """Battery entities of the room's heating equipment, with level and a low flag.

    Only heating equipment counts: the room's thermostat(s), and devices in
    the room's area that belong to the same integration as a thermostat
    (e.g. Tado radiator valves, which are separate devices without a climate
    entity). A weather station or a button in the same room is left out.
    Batteries the user picked for the room are always included.
    """
    reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)

    def device_area(e) -> str | None:
        if e.area_id:
            return e.area_id
        dev = dev_reg.async_get(e.device_id) if e.device_id else None
        return dev.area_id if dev else None

    climates = [e for e in reg.entities.values() if e.domain == "climate" and not e.disabled_by and (
        e.entity_id == rc.climate or (area_id is not None and device_area(e) == area_id)
    )]
    heating_devices = {e.device_id for e in climates if e.device_id}
    heating_entries = {e.config_entry_id for e in climates if e.config_entry_id}
    candidates: list[str] = list(rc.batteries)
    for e in reg.entities.values():
        if e.domain not in ("sensor", "binary_sensor") or e.disabled_by or not e.device_id:
            continue
        same_device = e.device_id in heating_devices
        heating_kin = (
            area_id is not None and device_area(e) == area_id and e.config_entry_id in heating_entries
        )
        if (same_device or heating_kin) and e.entity_id not in candidates:
            candidates.append(e.entity_id)
    out: list[dict[str, Any]] = []
    for eid_ in candidates:
        st = hass.states.get(eid_)
        if st is None or st.attributes.get("device_class") != "battery":
            continue
        level = None
        if eid_.startswith("binary_sensor."):
            low = st.state == "on"
        else:
            try:
                level = round(float(st.state))
            except ValueError:
                level = None
            low = level is not None and level <= BATTERY_LOW_PERCENT
        out.append({"entity_id": eid_, "name": st.name, "level": level, "low": low,
                    "unavailable": st.state in ("unavailable", "unknown")})
    out.sort(key=lambda b: (not b["low"], b["level"] if b["level"] is not None else 101))
    return out


def _name(hass: HomeAssistant, entity_id: str | None) -> str | None:
    if not entity_id:
        return None
    st = hass.states.get(entity_id)
    return st.name if st is not None else None


# ------------------------------------------------------------------ room setup


def _entry(hass: HomeAssistant):
    return next(iter(hass.config_entries.async_loaded_entries(DOMAIN)), None)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/rooms"})
@websocket_api.require_admin
@callback
def ws_rooms(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Rooms with their stored settings, and the areas to choose from."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")
        return
    rooms = [
        {"room_id": sub.subentry_id, "name": sub.title, "data": dict(sub.data)}
        for sub in entry.subentries.values()
        if sub.subentry_type == SUBENTRY_ROOM
    ]
    areas = sorted(
        ({"area_id": a.id, "name": a.name} for a in ar.async_get(hass).async_list_areas()),
        key=lambda a: a["name"].lower(),
    )
    connection.send_result(msg["id"], {"rooms": rooms, "areas": areas})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/room_suggest", vol.Required("area_id"): str})
@websocket_api.require_admin
@callback
def ws_room_suggest(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    from .config_flow import suggest_room_entities

    connection.send_result(msg["id"], suggest_room_entities(hass, msg["area_id"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/room_save",
        vol.Optional("room_id"): str,
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=60)),
        vol.Required("area_id"): str,
        vol.Required("data"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_room_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add a room (no room_id) or change one. The integration reloads by itself."""
    from types import MappingProxyType

    from homeassistant.config_entries import ConfigSubentry

    from .config_flow import ROOM_ENTITIES_SCHEMA, _clean

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")
        return
    if ar.async_get(hass).async_get_area(msg["area_id"]) is None:
        connection.send_error(msg["id"], "invalid_area", "Unknown area")
        return
    try:
        fields = ROOM_ENTITIES_SCHEMA(_clean(msg["data"]))
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    data = {CONF_AREA: msg["area_id"], **_clean(dict(fields))}
    if not (data.get("climate_entity") or data.get("temperature_sensor")):
        connection.send_error(msg["id"], "need_temperature", "Choose a thermostat or a temperature sensor")
        return
    others = [
        s for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_ROOM and s.subentry_id != msg.get("room_id")
    ]
    if any(s.data.get(CONF_AREA) == msg["area_id"] for s in others):
        connection.send_error(msg["id"], "area_already_configured", "This area already has a room")
        return
    if msg.get("room_id"):
        sub = entry.subentries.get(msg["room_id"])
        if sub is None:
            connection.send_error(msg["id"], "not_found", "Unknown room")
            return
        hass.config_entries.async_update_subentry(
            entry, sub, data=data, title=msg["name"], unique_id=msg["area_id"]
        )
        room_id = sub.subentry_id
    else:
        sub = ConfigSubentry(
            data=MappingProxyType(data), subentry_type=SUBENTRY_ROOM, title=msg["name"], unique_id=msg["area_id"]
        )
        hass.config_entries.async_add_subentry(entry, sub)
        room_id = sub.subentry_id
    connection.send_result(msg["id"], {"room_id": room_id})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/room_delete", vol.Required("room_id"): str})
@websocket_api.require_admin
@callback
def ws_room_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    entry = _entry(hass)
    if entry is None or msg["room_id"] not in entry.subentries:
        connection.send_error(msg["id"], "not_found", "Unknown room")
        return
    hass.config_entries.async_remove_subentry(entry, msg["room_id"])
    connection.send_result(msg["id"], {"removed": True})


# ------------------------------------------------------------------ boiler

_ENTITY = vol.Any(None, "", vol.Match(r"^[a-z_]+\.[a-z0-9_]+$"))
BOILER_SCHEMA = vol.Schema(
    {
        vol.Optional("brand"): vol.All(str, vol.Length(max=60)),
        vol.Optional("model"): vol.All(str, vol.Length(max=80)),
        vol.Optional("year"): vol.Any(None, vol.All(int, vol.Range(min=1970, max=2100))),
        vol.Optional("last_service"): vol.Any(None, "", vol.Match(r"^\d{4}-\d{2}-\d{2}$")),
        # a picture in Home Assistant's www folder (/local/...) or one uploaded
        # with Home Assistant's image upload (/api/image/serve/<id>/<size>)
        vol.Optional("photo"): vol.Any(None, "", vol.Match(r"^/local/[^\s<>\"']+$"),
                                       vol.Match(r"^/api/image/serve/[A-Za-z0-9]+/(original|256x256|512x512)$")),
        vol.Optional("power_entity"): _ENTITY,
        vol.Optional("run_threshold"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=5000))),
        vol.Optional("burner_threshold"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=5000))),
        # hysteresis: off below these (default: 3 W under the on-threshold)
        vol.Optional("burner_off_threshold"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=5000))),
        vol.Optional("run_off_threshold"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=5000))),
        # a new state must hold this long; shorter off-dips between burns are bridged
        vol.Optional("confirm_seconds"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=600))),
        vol.Optional("bridge_seconds"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=900))),
        # what the water sensor measures when its unit does not say it
        vol.Optional("water_kind"): vol.Any(None, vol.In(
            ["auto", "meter_m3", "meter_l", "flow_l_min", "flow_l_h", "flow_m3_h"])),
        # a direct "hot water active" signal (e.g. OpenTherm DHW), better than water flow
        vol.Optional("dhw_signal_entity"): _ENTITY,
        # rating plate (gross value, kW): minimum heating input and maximum input
        vol.Optional("min_input_kw"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0.5, max=200))),
        vol.Optional("max_input_kw"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0.5, max=200))),
        vol.Optional("flow_entity"): _ENTITY,
        vol.Optional("return_entity"): _ENTITY,
        vol.Optional("water_entity"): _ENTITY,
        vol.Optional("dhw_entity"): _ENTITY,
        # a direct burner on/off signal (e.g. OpenTherm flame), better than power
        vol.Optional("burner_entity"): _ENTITY,
        # hot water off between these times: an entity holding a time, or "HH:MM"
        vol.Optional("dhw_off_start"): vol.Any(None, "", _ENTITY, vol.Match(r"^\d{1,2}:\d{2}$")),
        vol.Optional("dhw_off_end"): vol.Any(None, "", _ENTITY, vol.Match(r"^\d{1,2}:\d{2}$")),
        vol.Optional("dhw_away_off"): bool,
        # learn when hot water is used and keep it warm only then
        vol.Optional("dhw_smart"): bool,
        # rooms (ids) whose comfort time needs hot water, e.g. the bathroom
        vol.Optional("dhw_rooms"): [vol.All(str, vol.Length(max=64))],
        vol.Optional("max_flow_history"): [
            vol.Schema({vol.Required("date"): vol.Match(r"^\d{4}-\d{2}-\d{2}$"),
                        vol.Required("value"): vol.All(vol.Coerce(float), vol.Range(min=25, max=90))})
        ],
    },
    extra=vol.REMOVE_EXTRA,
)


def normalize_photo(value: str) -> str:
    """Turn what a user may paste for an uploaded image into the address Home Assistant serves it at.

    Home Assistant keeps uploaded images in ``/config/image/<id>/`` and
    serves them at ``/api/image/serve/<id>/<size>``; that folder is not
    reachable as ``/local``. ``www/x.jpg`` becomes ``/local/x.jpg``.
    """
    import re

    v = value.strip()
    if v.startswith("http://") or v.startswith("https://"):
        m = re.search(r"(/api/image/serve/[A-Za-z0-9]+/[A-Za-z0-9x]+)$", v) or re.search(r"(/local/\S+)$", v)
        return m.group(1) if m else v
    m = re.match(r"^/?(?:config/)?image/([A-Za-z0-9]+)(?:/.*)?$", v)
    if m:
        return f"/api/image/serve/{m.group(1)}/512x512"
    m = re.match(r"^/?(?:config/)?www/(.+)$", v)
    if m:
        return f"/local/{m.group(1)}"
    return v


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/boiler_save", vol.Required("boiler"): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_boiler_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    entry = _entry(hass)
    store = getattr(getattr(entry, "runtime_data", None), "store", None) if entry else None
    if store is None:
        connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")
        return
    raw = dict(msg["boiler"])
    if isinstance(raw.get("photo"), str):
        raw["photo"] = normalize_photo(raw["photo"])
    try:
        boiler = BOILER_SCHEMA(raw)
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    await store.async_set_boiler({k: v for k, v in boiler.items() if v not in (None, "", [])})
    # A new sensor or threshold changes the analysis of the past 24 h too:
    # recalculate the score now instead of at the next scheduled update.
    coordinator = getattr(entry.runtime_data, "coordinator", None)
    if coordinator is not None and coordinator.data is not None:
        entry.async_create_background_task(hass, coordinator.async_request_refresh(), f"{DOMAIN}_boiler_saved")
    connection.send_result(msg["id"], {"boiler": store.boiler})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/boiler"})
@websocket_api.async_response
async def ws_boiler(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Boiler details and what it did in the last 24 hours.

    ``analysis`` is the one boiler analysis (``boiler_data``), the same the
    heating score uses. ``day`` and ``burner`` are kept for older panels:
    boiler activity and burner runs from that same analysis.
    """
    from .boiler_data import async_boiler_analysis, async_cycling_causes
    from .heating_core.analytics import intervals as iv
    from .heating_core.analytics.boiler import analyze_boiler, condensing

    entry = _entry(hass)
    store = getattr(getattr(entry, "runtime_data", None), "store", None) if entry else None
    if store is None:
        connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")
        return
    boiler = store.boiler
    out: dict[str, Any] = {"boiler": boiler, "now": None, "day": None, "burner": None,
                           "flow": None, "return": None, "condensing": None, "analysis": None}

    def value(eid: str | None) -> float | None:
        st = hass.states.get(eid) if eid else None
        try:
            return float(st.state) if st is not None else None
        except ValueError:
            return None

    out["flow"], out["return"] = value(boiler.get("flow_entity")), value(boiler.get("return_entity"))
    out["condensing"] = condensing(out["return"])
    power = boiler.get("power_entity")
    if power:
        run_t = float(boiler.get("run_threshold") or 20.0)
        p_now = value(power)
        st_now = hass.states.get(power)
        out["now"] = (st_now.state == "on") if st_now is not None and p_now is None else (
            p_now is not None and p_now > run_t
        )
        out["power_now"] = p_now
        burn_t = boiler.get("burner_threshold")
        out["burner_now"] = (p_now > float(burn_t)) if p_now is not None and burn_t else None
    price = entry_settings(entry).get("electricity_price")
    home = entry.runtime_data.home
    analysis = await async_boiler_analysis(
        hass, home, boiler, electricity_price=price if isinstance(price, (int, float)) else None
    )
    if analysis is not None:
        a = analysis.as_dict()
        out["analysis"] = a
        out["kwh_24h"], out["cost_24h"] = a["kwh"], a["cost"]
        det = analysis.detection
        demand = analysis.demand_installation
        water = analysis.water.periods if analysis.water is not None and analysis.water.known else None
        if det.method == "indirect":
            out["day"] = analyze_boiler(iv.merge(det.active), demand, water).as_dict()
        if det.burner_known:
            out["burner"] = analyze_boiler(det.burner, demand, water).as_dict()
        try:
            out["causes"] = await async_cycling_causes(hass, home, analysis, entry.runtime_data.control)
        except Exception:  # noqa: BLE001 - advice is optional
            out["causes"] = None
    result = getattr(entry.runtime_data.coordinator, "data", None)
    out["gas"] = getattr(result, "gas_breakdown", None)
    dhw = boiler.get("dhw_entity")
    if dhw:
        st = hass.states.get(dhw)
        control = entry.runtime_data.control
        out["dhw"] = {
            "state": st.state if st else None,
            "temperature": st.attributes.get("temperature") if st else None,
            "schedule": control.dhw_status() if control else None,
        }
    history_ = boiler.get("max_flow_history") or []
    if history_:
        from datetime import date as _date

        from .heating_core.analytics.boiler import compare_settings

        rows = getattr(result, "daily_rows", []) or []
        out["max_flow"] = compare_settings(
            rows, [(_date.fromisoformat(h["date"]), float(h["value"])) for h in history_]
        )
    connection.send_result(msg["id"], out)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/reference_reset",
        vol.Required("reason"): vol.All(str, vol.Length(min=3, max=200)),
        vol.Optional("learn_from"): vol.Match(r"^\d{4}-\d{2}-\d{2}$"),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_reference_reset(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Retire the active reference model (kept in the history) and learn a new one."""
    from datetime import date as _date

    entry = _entry(hass)
    store = getattr(getattr(entry, "runtime_data", None), "store", None) if entry else None
    if store is None:
        connection.send_error(msg["id"], "not_found", "No Heating Optimizer entry")
        return
    now = dt_util.utcnow()
    learn_from = _date.fromisoformat(msg["learn_from"]) if msg.get("learn_from") else dt_util.as_local(now).date()
    old = await store.async_retire_reference(msg["reason"], now, learn_from)
    connection.send_result(msg["id"], {"retired": old["id"] if old else None, "learn_from": learn_from.isoformat()})
