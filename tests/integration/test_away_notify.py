"""Away mode, notifications and the stored activation date. All data SYNTHETIC."""

from datetime import timedelta

from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.heating_optimizer.const import DOMAIN, SUBENTRY_ROOM

from .test_control import climate_attrs


async def setup(hass: HomeAssistant, options: dict):
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0))
    hass.states.async_set("schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()})
    hass.states.async_set("binary_sensor.bedroom_window", "off")
    hass.states.async_set("person.a", "home")
    hass.states.async_set("person.b", "not_home")
    calls = async_mock_service(hass, "climate", "set_temperature")
    notes = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        options=options,
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "bedroom", "climate_entity": "climate.bedroom", "schedule_entity": "schedule.bedroom",
                      "window_sensors": ["binary_sensor.bedroom_window"]},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, calls, notes


async def test_away_mode_after_delay(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ = await setup(hass, {"away_persons": ["person.a", "person.b"], "away_delay_minutes": 15})
    control = entry.runtime_data.control
    control.set_mode("active")
    await control.async_evaluate()
    assert calls == []  # already at 20 °C (comfort)

    hass.states.async_set("person.a", "not_home")
    await hass.async_block_till_done()
    assert control.state.room(next(iter(entry.subentries))).decision.reason == "comfort"  # delay not over

    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    sub = next(iter(entry.subentries))
    assert control.state.room(sub).decision.reason == "away"
    assert calls[-1].data["temperature"] == 16.0

    # thermostat follows the command
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0), context=calls[-1].context)
    await hass.async_block_till_done()
    # coming home acts at once, without waiting for the minimum interval
    hass.states.async_set("person.a", "home")
    await hass.async_block_till_done()
    assert control.state.room(sub).decision.reason == "comfort"
    assert calls[-1].data["temperature"] == 20.0


async def test_activation_date_is_stored(hass: HomeAssistant) -> None:
    entry, _, _ = await setup(hass, {})
    assert entry.runtime_data.store.activated is None
    entry.runtime_data.control.set_mode("shadow")
    assert entry.runtime_data.store.activated is None
    entry.runtime_data.control.set_mode("active")
    assert entry.runtime_data.store.activated == dt_util.now().date()


async def test_window_notification_once(hass: HomeAssistant, freezer) -> None:
    entry, _, notes = await setup(hass, {"notify_service": "mobile_app_phone", "notify_types": ["window"]})
    hass.config.language = "nl"
    control = entry.runtime_data.control
    hass.states.async_set("climate.bedroom", "heat", {**climate_attrs(20.0), "hvac_action": "heating"})
    hass.states.async_set("binary_sensor.bedroom_window", "on")
    await hass.async_block_till_done()
    assert notes == []
    freezer.tick(timedelta(minutes=31))
    await control.async_evaluate()
    await hass.async_block_till_done()
    assert len(notes) == 1
    assert "Raam open" in notes[0].data["title"]
    freezer.tick(timedelta(minutes=10))
    await control.async_evaluate()
    await hass.async_block_till_done()
    assert len(notes) == 1  # not repeated within 24 h


async def test_no_notifications_without_target_or_type(hass: HomeAssistant) -> None:
    entry, _, notes = await setup(hass, {"notify_types": ["window"]})
    sent = await entry.runtime_data.notifier.async_alert("window", "window:x", {"room": "X", "minutes": 40})
    assert sent is False and notes == []
