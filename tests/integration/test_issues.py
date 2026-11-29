"""Repair issues: missing entities and another automation on the same thermostat (SYNTHETIC)."""

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.heating_optimizer.const import DOMAIN
from custom_components.heating_optimizer.heating_core.models.config import RoomConfig
from custom_components.heating_optimizer.issues import (
    ISSUE_MISSING,
    async_check_missing,
    automation_for_context,
    linked_entities,
)

from .test_control import climate_attrs, setup


def test_linked_entities_collects_everything() -> None:
    rooms = [RoomConfig(room_id="r", name="Kantoor", climate="climate.k", windows=["binary_sensor.w"],
                        comfort_start="input_datetime.bed")]
    out = linked_entities(
        {"outdoor_temperature": "sensor.out", "away_persons": ["person.a"], "notify_entities": ["notify.p"],
         "gas_price": 1.2},
        rooms,
        {"power_entity": "sensor.cv", "dhw_off_end": "07:00"},
    )
    assert out == {
        "sensor.out": "settings", "person.a": "settings", "notify.p": "settings",
        "climate.k": "Kantoor", "binary_sensor.w": "Kantoor", "input_datetime.bed": "Kantoor",
        "sensor.cv": "boiler",
    }


async def test_missing_entities_issue_comes_and_goes(hass: HomeAssistant) -> None:
    rooms = [RoomConfig(room_id="r", name="Kantoor", climate="climate.k", temperature="sensor.gone")]
    hass.states.async_set("climate.k", "heat")
    hass.states.async_set("sensor.offline", "unavailable")  # offline is not missing
    settings = {"outdoor_temperature": "sensor.offline"}
    async_check_missing(hass, settings, rooms, {})
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING)
    assert issue is not None and issue.translation_placeholders["count"] == "1"
    assert "sensor.gone" in issue.translation_placeholders["entities"]
    hass.states.async_set("sensor.gone", "20")
    async_check_missing(hass, settings, rooms, {})
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING) is None


async def test_change_by_automation_is_named(hass: HomeAssistant) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    await control.async_evaluate()
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0), context=calls[0].context)
    await hass.async_block_till_done()

    run = Context()
    hass.states.async_set("automation.leaving", "on", {"friendly_name": "Leaving home"}, context=run)
    assert automation_for_context(hass, run) == "automation.leaving"
    assert automation_for_context(hass, Context()) is None and automation_for_context(hass, None) is None
    hass.states.async_set("climate.bedroom", "off", climate_attrs(5.0), context=run)
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.pause_reason == "automation"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "automation_conflict_leaving")
    assert issue is not None
    assert issue.translation_placeholders["automation"] == "Leaving home"
    assert issue.translation_placeholders["room"] == "Bedroom"
    assert control.state.log[0]["details"]["automation"] == "automation.leaving"
