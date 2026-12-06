"""Control actions in the Home Assistant logbook.

Every change to a thermostat that the optimizer did not make shows up here
with room, old and new value, so a second writer (an app, a Homey, a
forgotten automation) is easy to find.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import Event, HomeAssistant, callback

from .const import DOMAIN, EVENT_CONTROL_ACTION

NL = {
    "set": "zette {room} op {setpoint} °C ({reason})",
    "external_change": "{room}: van buiten gewijzigd van {from} naar {to}",
    "paused": "{room}: handmatige ingreep ({from} naar {to}), hervat om {until}",
    "foreign_overlay": "{room}: overlay die niet van de optimizer komt ({setpoint} °C)",
    "write_failed": "{room}: {setpoint} °C niet overgenomen",
    "limit": "{room}: veiligheidsgrens {setpoint} °C ({reason})",
    "mode": "{room}: stand {reason}",
    "resumed": "{room}: hervat",
}
EN = {
    "set": "set {room} to {setpoint} °C ({reason})",
    "external_change": "{room}: changed from elsewhere from {from} to {to}",
    "paused": "{room}: manual change ({from} to {to}), resumes at {until}",
    "foreign_overlay": "{room}: overlay not made by the optimizer ({setpoint} °C)",
    "write_failed": "{room}: {setpoint} °C not taken over",
    "limit": "{room}: safety limit {setpoint} °C ({reason})",
    "mode": "{room}: mode {reason}",
    "resumed": "{room}: resumed",
}


def _value(state: Any, value: Any) -> str:
    if state == "off":
        return "off"
    return "?" if value is None else f"{value} °C"


@callback
def async_describe_events(
    hass: HomeAssistant, async_describe_event: Callable[[str, str, Callable[[Event], dict[str, str]]], None]
) -> None:
    texts = NL if hass.config.language.startswith("nl") else EN

    @callback
    def describe(event: Event) -> dict[str, str]:
        d = event.data
        details = d.get("details") or {}
        params = {
            "room": d.get("room"),
            "setpoint": d.get("setpoint"),
            "reason": d.get("reason"),
            "from": _value(details.get("from_state"), details.get("from")),
            "to": _value(details.get("to_state"), details.get("to")),
            "until": (details.get("until") or "")[11:16],
        }
        template = texts.get(d.get("action"), "{room}: {reason}")
        try:
            message = template.format(**params)
        except (KeyError, ValueError):
            message = f"{d.get('room')}: {d.get('action')} {d.get('reason')}"
        return {"name": "Heating Optimizer", "message": message}

    async_describe_event(DOMAIN, EVENT_CONTROL_ACTION, describe)
