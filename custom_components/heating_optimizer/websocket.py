"""WebSocket API for the Heating Optimizer sidebar panel.

Reads the analysis and control state; the only writes are resuming a paused
room and saving a room's own weekly schedule (admins only).
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import CONF_AREA, DOMAIN, SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry, entry_settings
from .heating_core.control.timewindow import normalize_week
from .recommendation_texts import localize


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_result)
    websocket_api.async_register_command(hass, ws_resume)
    websocket_api.async_register_command(hass, ws_set_schedule)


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
            "comfort": room.comfort,
            "eco": room.eco,
            "allowed_drop": room.allowed_drop,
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
                "sensor": rc.presence,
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
            "entities": {
                "enabled": eid(f"{room_id}_control_enabled"),
                "comfort": eid(f"{room_id}_comfort_temperature"),
                "eco": eid(f"{room_id}_eco_temperature"),
                "allowed_drop": eid(f"{room_id}_allowed_drop"),
                "compensate": eid(f"{room_id}_compensation"),
                "heat_on_presence": eid(f"{room_id}_heat_on_presence"),
                "eco_on_absence": eid(f"{room_id}_eco_on_absence"),
                "presence_delay": eid(f"{room_id}_presence_delay"),
                "absence_delay": eid(f"{room_id}_absence_delay"),
            },
        }
    return {
        "mode": st.mode,
        "away": control.away,
        "activated": control.store.activated.isoformat() if control.store and control.store.activated else None,
        "changes_today": st.changes_today,
        "max_changes_per_day": st.max_changes_per_day,
        "max_temperature": st.max_temperature,
        "min_interval_min": st.min_interval_min,
        "default_preheat_min": st.default_preheat_min,
        "max_offset": st.max_offset,
        "entities": {
            "mode": eid("control_mode"),
            "max_temperature": eid("max_temperature"),
            "min_interval_min": eid("min_interval"),
            "max_changes_per_day": eid("max_changes_per_day"),
            "default_preheat_min": eid("default_preheat"),
            "max_offset": eid("max_offset"),
        },
        "rooms": rooms,
        "log": list(st.log)[:30],
    }


def _platform(suffix: str) -> str:
    if suffix == "control_mode":
        return "select"
    if suffix.endswith(("control_enabled", "compensation", "heat_on_presence", "eco_on_absence")):
        return "switch"
    return "number"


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
    }
    profiles = {r["room_id"]: r for r in data["rooms"]}
    for room in payload["rooms"]:
        room["profile"] = profiles.get(room["room_id"])
    for rec in result.recommendations:
        item = localize(rec, lang)
        target = next((r for r in payload["rooms"] if r["name"] == rec.room), None)
        if target is not None:
            target["recommendations"].append(item)
        payload["recommendations"].append(item)
    return payload


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/result"})
@callback
def ws_result(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    entries = [
        e for e in hass.config_entries.async_loaded_entries(DOMAIN) if getattr(e, "runtime_data", None)
    ]
    connection.send_result(msg["id"], {"entries": [entry_payload(hass, e) for e in entries]})


def _name(hass: HomeAssistant, entity_id: str | None) -> str | None:
    if not entity_id:
        return None
    st = hass.states.get(entity_id)
    return st.name if st is not None else None
