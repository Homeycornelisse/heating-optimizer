"""Websocket commands: error paths and the less common boiler inputs (SYNTHETIC)."""

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.heating_optimizer.const import DOMAIN

from .test_control import setup


async def _call(client, n, payload):
    await client.send_json({"id": n, **payload})
    return await client.receive_json()


async def test_commands_without_entry(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_ws_client(hass)
    cmds = [
        {"type": "heating_optimizer/resume", "room_id": "x"},
        {"type": "heating_optimizer/dismiss", "key": "abc"},
        {"type": "heating_optimizer/set_notify", "types": ["window"]},
        {"type": "heating_optimizer/test_notify"},
        {"type": "heating_optimizer/rooms"},
        {"type": "heating_optimizer/room_save", "name": "X", "area_id": "x", "data": {}},
        {"type": "heating_optimizer/room_delete", "room_id": "x"},
        {"type": "heating_optimizer/boiler"},
        {"type": "heating_optimizer/boiler_save", "boiler": {}},
    ]
    for i, cmd in enumerate(cmds, start=1):
        msg = await _call(client, i, cmd)
        assert not msg["success"], cmd
        assert msg["error"]["code"] in ("not_found", "no_target"), msg


async def test_room_commands_errors(hass: HomeAssistant, hass_ws_client) -> None:
    entry, _calls, _ids, sub = await setup(hass)
    office = ar.async_get(hass).async_create("Office")
    client = await hass_ws_client(hass)
    msg = await _call(client, 1, {"type": "heating_optimizer/resume", "room_id": sub})
    assert msg["result"] == {"resumed": True}
    msg = await _call(client, 2, {"type": "heating_optimizer/resume", "room_id": "nope"})
    assert msg["error"]["code"] == "not_found"
    msg = await _call(client, 3, {"type": "heating_optimizer/set_schedule", "room_id": "nope", "week": None})
    assert not msg["success"]
    base = {"type": "heating_optimizer/room_save", "name": "Office"}
    msg = await _call(client, 4, {**base, "area_id": "no_such_area", "data": {}})
    assert msg["error"]["code"] == "invalid_area"
    msg = await _call(client, 5, {**base, "area_id": office.id, "data": {"climate_entity": "not an entity"}})
    assert msg["error"]["code"] == "invalid_format"
    msg = await _call(client, 6, {**base, "area_id": office.id, "data": {}})
    assert msg["error"]["code"] == "need_temperature"
    msg = await _call(client, 7, {**base, "area_id": "bedroom" if ar.async_get(hass).async_get_area("bedroom") else office.id,
                                  "room_id": "nope", "data": {"temperature_sensor": "sensor.t"}})
    assert not msg["success"]
    msg = await _call(client, 8, {"type": "heating_optimizer/room_delete", "room_id": "nope"})
    assert msg["error"]["code"] == "not_found"
    msg = await _call(client, 9, {"type": "heating_optimizer/room_suggest", "area_id": office.id})
    assert msg["success"] and msg["result"] == {}
    # test notification without any target
    msg = await _call(client, 10, {"type": "heating_optimizer/test_notify"})
    assert msg["error"]["code"] == "no_target"


async def test_boiler_with_meter_water_dhw_and_burner(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    real_now = dt_util.utcnow()
    entry, _calls, _ids, _sub = await setup(hass)
    freezer.move_to(real_now - timedelta(hours=2))
    hass.states.async_set("sensor.cv_power", "2")
    hass.states.async_set("binary_sensor.demand", "off")
    hass.states.async_set("sensor.water", "100", {"state_class": "total_increasing", "unit_of_measurement": "L"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=30))
    hass.states.async_set("sensor.cv_power", "80")
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=6))
    hass.states.async_set("sensor.water", "130", {"state_class": "total_increasing", "unit_of_measurement": "L"})
    hass.states.async_set("sensor.cv_power", "2")
    await hass.async_block_till_done()
    freezer.move_to(real_now)
    hass.states.async_set("sensor.cv_flow", "bad")
    hass.states.async_set("water_heater.dhw", "auto", {"temperature": 55})
    await async_wait_recording_done(hass)

    client = await hass_ws_client(hass)
    msg = await _call(client, 1, {"type": "heating_optimizer/boiler_save", "boiler": {
        "power_entity": "sensor.cv_power", "burner_threshold": 60, "water_entity": "sensor.water",
        "flow_entity": "sensor.cv_flow", "dhw_entity": "water_heater.dhw",
        "max_flow_history": [{"date": "2026-11-01", "value": 60}]}})
    assert msg["success"], msg
    msg = await _call(client, 2, {"type": "heating_optimizer/boiler_save", "boiler": {"year": "old"}})
    assert msg["error"]["code"] == "invalid_format"
    msg = await _call(client, 3, {"type": "heating_optimizer/boiler"})
    res = msg["result"]
    assert res["flow"] is None  # "bad" is not a number
    assert res["day"]["starts"] == 1 and res["burner"]["starts"] == 1
    assert res["day"]["hot_water_minutes"] == 5  # 30 L ≈ 5 min, while the boiler ran
    assert res["dhw"]["state"] == "auto" and res["dhw"]["temperature"] == 55
    assert res["max_flow"][0]["value"] == 60.0



async def test_hot_water_with_a_burner_signal_only(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """No smart plug, only a burner on/off signal: hot water still counted (SYNTHETIC)."""
    real_now = dt_util.utcnow()
    await setup(hass)
    freezer.move_to(real_now - timedelta(hours=2))
    hass.states.async_set("binary_sensor.flame", "off")
    hass.states.async_set("sensor.water", "100", {"state_class": "total_increasing", "unit_of_measurement": "L"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=30))
    hass.states.async_set("binary_sensor.flame", "on")
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=6))
    hass.states.async_set("sensor.water", "130", {"state_class": "total_increasing", "unit_of_measurement": "L"})
    hass.states.async_set("binary_sensor.flame", "off")
    await hass.async_block_till_done()
    freezer.move_to(real_now)
    hass.states.async_set("sensor.energy_total", "1234", {"state_class": "total_increasing", "unit_of_measurement": "kWh"})
    await async_wait_recording_done(hass)

    client = await hass_ws_client(hass)
    msg = await _call(client, 1, {"type": "heating_optimizer/boiler_save", "boiler": {
        "burner_entity": "binary_sensor.flame", "water_entity": "sensor.water"}})
    assert msg["success"], msg
    res = (await _call(client, 2, {"type": "heating_optimizer/boiler"}))["result"]
    assert res["day"]["starts"] == 1 and res["day"]["hot_water_minutes"] == 5
    assert "water_problem" not in res

    # an energy meter chosen as "water meter" is reported, not silently used
    await _call(client, 3, {"type": "heating_optimizer/boiler_save", "boiler": {
        "burner_entity": "binary_sensor.flame", "water_entity": "sensor.energy_total"}})
    res = (await _call(client, 4, {"type": "heating_optimizer/boiler"}))["result"]
    assert res["water_problem"] == "unit" and res["day"]["hot_water_minutes"] is None

    # a water meter without any boiler signal: told what is missing
    await _call(client, 5, {"type": "heating_optimizer/boiler_save", "boiler": {"water_entity": "sensor.water"}})
    res = (await _call(client, 6, {"type": "heating_optimizer/boiler"}))["result"]
    assert res["water_problem"] == "no_boiler_signal" and res["day"] is None

async def test_batteries_of_heating_devices(hass: HomeAssistant, hass_ws_client) -> None:
    entry, _calls, _ids, sub = await setup(hass)
    dev_reg, ent_reg = dr.async_get(hass), er.async_get(hass)
    other = MockConfigEntry(domain="tado")
    other.add_to_hass(hass)
    area = ar.async_get(hass).async_get_or_create("Bedroom")
    assert area.id == "bedroom"
    dev = dev_reg.async_get_or_create(config_entry_id=other.entry_id, identifiers={("tado", "head")})
    dev_reg.async_update_device(dev.id, area_id=area.id)
    ent_reg.async_get_or_create("climate", "tado", "c", device_id=dev.id, config_entry=other,
                                suggested_object_id="bedroom")
    b1 = ent_reg.async_get_or_create("sensor", "tado", "b1", device_id=dev.id, config_entry=other)
    b2 = ent_reg.async_get_or_create("binary_sensor", "tado", "b2", device_id=dev.id, config_entry=other)
    b3 = ent_reg.async_get_or_create("sensor", "tado", "b3", device_id=dev.id, config_entry=other)
    hass.states.async_set(b1.entity_id, "15", {"device_class": "battery"})
    hass.states.async_set(b2.entity_id, "on", {"device_class": "battery"})
    hass.states.async_set(b3.entity_id, "unavailable", {"device_class": "battery"})
    client = await hass_ws_client(hass)
    msg = await _call(client, 1, {"type": "heating_optimizer/result"})
    room = next(r for r in msg["result"]["entries"][0]["rooms"] if r["room_id"] == sub)
    bats = {b["entity_id"]: b for b in room["batteries"]}
    assert bats[b1.entity_id]["low"] and bats[b1.entity_id]["level"] == 15
    assert bats[b2.entity_id]["low"]
    assert bats[b3.entity_id]["unavailable"] and bats[b3.entity_id]["level"] is None
