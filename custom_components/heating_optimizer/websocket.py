"""WebSocket API for the Heating Optimizer sidebar panel (read only)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import CONF_AREA, DOMAIN, SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry, entry_settings
from .recommendation_texts import localize


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_result)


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
