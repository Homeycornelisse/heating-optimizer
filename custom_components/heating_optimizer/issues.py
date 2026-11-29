"""Repair issues: tell the user, in Home Assistant's Repairs, what needs fixing.

Two situations the integration cannot fix itself:

* **Missing entities.** A linked entity was renamed or removed (e.g. after
  replacing a thermostat). Readings from it are silently missing, so the
  user is told which ones and where they are used.
* **Another automation controls the same thermostat.** Two controllers on
  one thermostat fight each other: one switches it off, the other expects
  it on. The integration names the automation, so the user can decide which
  one is in charge.
"""

from __future__ import annotations

import re
from typing import Any

from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir

from .const import (
    CONF_AWAY_PERSONS,
    CONF_AWAY_SWITCH,
    CONF_ELECTRICITY_METER,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_GAS_METER,
    CONF_GAS_PRICE_ENTITY,
    CONF_NOTIFY_ENTITIES,
    CONF_OUTDOOR_TEMPERATURE,
    DOMAIN,
)

ISSUE_MISSING = "missing_entities"
ISSUE_BAD_DEMAND = "invalid_heat_demand"
_ENTITY_ID = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")

_SETTING_KEYS = (
    CONF_OUTDOOR_TEMPERATURE,
    CONF_GAS_METER,
    CONF_ELECTRICITY_METER,
    CONF_GAS_PRICE_ENTITY,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_AWAY_SWITCH,
)
_ROOM_FIELDS = (
    "climate",
    "temperature",
    "target_temperature",
    "heat_demand",
    "humidity",
    "valve_position",
    "presence",
    "power",
    "energy",
    "flow_temperature",
    "return_temperature",
    "ventilation",
    "schedule",
    "comfort_start",
    "comfort_end",
)
_ROOM_LISTS = ("windows", "extra_temperatures", "batteries")
_BOILER_KEYS = (
    "power_entity",
    "flow_entity",
    "return_entity",
    "water_entity",
    "dhw_entity",
    "dhw_off_start",
    "dhw_off_end",
)


def linked_entities(settings: dict[str, Any], rooms: list, boiler: dict[str, Any]) -> dict[str, str]:
    """Every linked entity id, with where it is used ("Kantoor", "Ketel", "Instellingen")."""
    out: dict[str, str] = {}

    def add(value: Any, where: str) -> None:
        if isinstance(value, str) and _ENTITY_ID.match(value) and value not in out:
            out[value] = where

    for key in _SETTING_KEYS:
        add(settings.get(key), "settings")
    for key in (CONF_AWAY_PERSONS, CONF_NOTIFY_ENTITIES):
        for value in settings.get(key) or []:
            add(value, "settings")
    for rc in rooms:
        for name in _ROOM_FIELDS:
            add(getattr(rc, name, None), rc.name)
        for name in _ROOM_LISTS:
            for value in getattr(rc, name, None) or []:
                add(value, rc.name)
    for key in _BOILER_KEYS:
        add(boiler.get(key), "boiler")
    return out


def missing_entities(hass: HomeAssistant, linked: dict[str, str]) -> dict[str, str]:
    """Linked entities that Home Assistant does not know at all.

    "Unavailable" is not missing: a device that is offline comes back by
    itself. An entity without a state and without a registry entry is gone
    (renamed or removed) and never comes back.
    """
    reg = er.async_get(hass)
    return {
        eid: where
        for eid, where in linked.items()
        if hass.states.get(eid) is None and reg.async_get(eid) is None
    }


@callback
def async_check_missing(hass: HomeAssistant, settings: dict[str, Any], rooms: list, boiler: dict[str, Any]) -> None:
    """Create, update or remove the "missing entities" repair issue."""
    missing = missing_entities(hass, linked_entities(settings, rooms, boiler))
    if not missing:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_MISSING)
        return
    lines = "\n".join(f"- `{eid}` ({where})" for eid, where in sorted(missing.items()))
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_MISSING,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_MISSING,
        translation_placeholders={"entities": lines, "count": str(len(missing))},
    )


def automation_for_context(hass: HomeAssistant, context: Context | None) -> str | None:
    """The automation that made a change, if any.

    An automation run writes its own state (``last_triggered``) with the
    context it then uses for its actions, so a matching context id points to
    the automation.
    """
    if context is None:
        return None
    for st in hass.states.async_all("automation"):
        if st.context is not None and st.context.id == context.id:
            return st.entity_id
    return None


@callback
def async_report_conflict(hass: HomeAssistant, automation: str, thermostat: str, room: str) -> None:
    """A repair issue naming the automation that also controls a thermostat."""
    auto_st = hass.states.get(automation)
    therm_st = hass.states.get(thermostat)
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"automation_conflict_{automation.split('.', 1)[1]}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="automation_conflict",
        translation_placeholders={
            "automation": auto_st.name if auto_st is not None else automation,
            "automation_id": automation,
            "thermostat": therm_st.name if therm_st is not None else thermostat,
            "room": room,
        },
    )


@callback
def async_check_heat_demand(hass: HomeAssistant, rooms: list) -> None:
    """A heat-demand entity must be a percentage or on/off, not text.

    Example: a Tado "mode" sensor (HOME/AWAY) picked by mistake. Read as a
    heat demand, "HOME" would mean "asking heat all day".
    """
    from .adapters.ha_recorder import DEMAND_OFF, DEMAND_ON

    bad: list[str] = []
    for rc in rooms:
        st = hass.states.get(rc.heat_demand) if rc.heat_demand else None
        if st is None or st.state in ("unavailable", "unknown"):
            continue
        try:
            float(st.state)
            continue
        except ValueError:
            pass
        if st.state.lower() not in DEMAND_ON | DEMAND_OFF:
            bad.append(f"- {rc.name}: `{rc.heat_demand}` = {st.state}")
    if not bad:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_BAD_DEMAND)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_BAD_DEMAND,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_BAD_DEMAND,
        translation_placeholders={"rooms": "\n".join(bad)},
    )
