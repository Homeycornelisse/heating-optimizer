"""Sidebar panel and its WebSocket API. All data SYNTHETIC."""

import json
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.core import HomeAssistant

from custom_components.heating_optimizer.const import PANEL_URL

from .test_setup import make_entry, record_synthetic_history

OUT = Path(__file__).resolve().parents[1] / "panel_payload.json"


async def test_panel_and_websocket(hass: HomeAssistant, hass_ws_client, hass_admin_user, freezer) -> None:
    hass.config.language = "nl"
    await record_synthetic_history(hass, freezer)
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    panels = hass.data[frontend.DATA_PANELS]
    assert PANEL_URL in panels
    assert panels[PANEL_URL].sidebar_title == "Heating Optimizer"

    # a fresh token: the fixture's token was made before the clock was moved
    refresh = await hass.auth.async_create_refresh_token(hass_admin_user, "https://example.test/")
    client = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))
    await client.send_json({"id": 1, "type": "heating_optimizer/result"})
    msg = await client.receive_json()
    assert msg["success"], msg
    entry_data = msg["result"]["entries"][0]
    assert entry_data["result"]["values"]["gas_today"]["provenance"] == "measured"
    room = entry_data["rooms"][0]
    assert room["name"] == "Bedroom"
    assert room["sources"]["climate"] == "climate.bedroom"
    assert room["profile"]["values"]["cooling_rate"]["value"] is not None
    assert isinstance(entry_data["recommendations"], list)
    assert entry_data["control"]["mode"] == "off"
    assert entry_data["control"]["entities"]["mode"].startswith("select.")
    a = entry_data["assessment"]
    assert a["season"] in ("heating", "summer") and a["season_mode"] == "auto"
    assert a["verdict"] in ("good", "fair", "poor", "summer", "unknown")
    # control off costs points and is named as a reason
    if a["score"] is not None:
        assert any(r["code"] == "control_off" for r in a["reasons"])
    assert "heat_cost_now" in entry_data["result"]
    for rec in entry_data["recommendations"]:
        assert rec["key"].startswith(rec["code"] + ":") and rec["dismissed"] is False

    # hide advice for a week, then show it again
    key = entry_data["recommendations"][0]["key"] if entry_data["recommendations"] else "overshoot:-"
    await client.send_json({"id": 2, "type": "heating_optimizer/dismiss", "key": key, "days": 7})
    assert (await client.receive_json())["success"]
    store = entry.runtime_data.control.store
    assert store.is_dismissed(key, __import__("homeassistant.util.dt", fromlist=["x"]).utcnow())
    await client.send_json({"id": 3, "type": "heating_optimizer/dismiss", "key": key})
    assert (await client.receive_json())["success"]
    assert store.dismissed_until(key) is None
    if __import__("os").environ.get("WRITE_PANEL_PAYLOAD"):
        OUT.write_text(json.dumps(msg["result"], indent=1))

    # static file is served
    js = Path(__file__).resolve().parents[2] / "custom_components/heating_optimizer/frontend/heating-optimizer-panel.js"
    assert js.exists()

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert PANEL_URL not in hass.data[frontend.DATA_PANELS]


async def test_panel_can_be_disabled(hass: HomeAssistant) -> None:
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"show_panel": False})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert PANEL_URL not in hass.data.get(frontend.DATA_PANELS, {})


async def test_rooms_managed_from_the_panel(hass: HomeAssistant, hass_ws_client) -> None:
    """Add, change and remove a room via the panel's WebSocket commands (SYNTHETIC)."""
    from homeassistant.helpers import area_registry as ar

    area = ar.async_get(hass).async_create("Office")
    hass.states.async_set("climate.office", "heat", {"current_temperature": 18.0, "temperature": 19.0})
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)

    await client.send_json({"id": 1, "type": "heating_optimizer/rooms"})
    msg = await client.receive_json()
    assert msg["success"] and any(a["area_id"] == area.id for a in msg["result"]["areas"])
    before = len(msg["result"]["rooms"])

    # neither thermostat nor temperature sensor: refused
    await client.send_json({"id": 2, "type": "heating_optimizer/room_save", "name": "Office",
                            "area_id": area.id, "data": {}})
    assert (await client.receive_json())["error"]["code"] == "need_temperature"

    await client.send_json({"id": 3, "type": "heating_optimizer/room_save", "name": "Office",
                            "area_id": area.id, "data": {"climate_entity": "climate.office", "window_sensors": []}})
    msg = await client.receive_json()
    assert msg["success"], msg
    room_id = msg["result"]["room_id"]
    await hass.async_block_till_done()
    assert entry.subentries[room_id].data["climate_entity"] == "climate.office"
    assert "window_sensors" not in entry.subentries[room_id].data  # empty values are not stored

    # the same area twice: refused
    await client.send_json({"id": 4, "type": "heating_optimizer/room_save", "name": "Office 2",
                            "area_id": area.id, "data": {"climate_entity": "climate.office"}})
    assert (await client.receive_json())["error"]["code"] == "area_already_configured"

    # change: new name and an extra setting
    await client.send_json({"id": 5, "type": "heating_optimizer/room_save", "room_id": room_id, "name": "Kantoor",
                            "area_id": area.id,
                            "data": {"climate_entity": "climate.office", "uncontrolled_radiator": True}})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert entry.subentries[room_id].title == "Kantoor"
    assert entry.subentries[room_id].data["uncontrolled_radiator"] is True

    await client.send_json({"id": 6, "type": "heating_optimizer/room_delete", "room_id": room_id})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    await client.send_json({"id": 7, "type": "heating_optimizer/rooms"})
    assert len((await client.receive_json())["result"]["rooms"]) == before


async def test_boiler_section(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Boiler details are stored; runs and short cycles come from the plug's power (SYNTHETIC)."""
    from datetime import timedelta

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

    real_now = dt_util.utcnow()
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # 3 hours ago: standby, then 6 short burner runs of 5 minutes
    freezer.move_to(real_now - timedelta(hours=3))
    hass.states.async_set("sensor.cv_power", "2", {"unit_of_measurement": "W"})
    await hass.async_block_till_done()
    for _ in range(6):
        freezer.tick(timedelta(minutes=10))
        hass.states.async_set("sensor.cv_power", "80", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=5))
        hass.states.async_set("sensor.cv_power", "2", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
    freezer.move_to(real_now)
    hass.states.async_set("sensor.cv_return", "61.0")
    await async_wait_recording_done(hass)

    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "heating_optimizer/boiler_save", "boiler": {
        "brand": "Intergas", "model": "Kombi Kompact HRE 36/30", "year": 2016,
        "photo": "/local/ketel.jpg", "power_entity": "sensor.cv_power", "return_entity": "sensor.cv_return"}})
    msg = await client.receive_json()
    assert msg["success"], msg
    # a photo from the internet is refused (the integration stays local)
    await client.send_json({"id": 2, "type": "heating_optimizer/boiler_save",
                            "boiler": {"photo": "https://example.com/x.jpg"}})
    assert not (await client.receive_json())["success"]

    await client.send_json({"id": 3, "type": "heating_optimizer/boiler"})
    msg = await client.receive_json()
    assert msg["success"], msg
    res = msg["result"]
    assert res["boiler"]["brand"] == "Intergas" and res["now"] is False
    assert res["day"]["starts"] == 6 and res["day"]["short_runs"] == 6
    assert res["day"]["short_cycling"] is True
    assert res["condensing"] is False  # return 61 °C
    assert res["power_now"] == 2.0 and res["kwh_24h"] > 0


def test_photo_paths_users_paste_are_normalised() -> None:
    """Home Assistant's image upload keeps files in /config/image/<id>/ and serves them at /api/image/serve/."""
    from custom_components.heating_optimizer.websocket import BOILER_SCHEMA, normalize_photo

    assert normalize_photo("/config/image/abc123/original") == "/api/image/serve/abc123/512x512"
    assert normalize_photo("image/abc123/512x512") == "/api/image/serve/abc123/512x512"
    assert normalize_photo("http://ha.local:8123/api/image/serve/abc123/original") == "/api/image/serve/abc123/original"
    assert normalize_photo("/config/www/ketel.jpg") == "/local/ketel.jpg"
    assert normalize_photo("https://example.com/x.jpg") == "https://example.com/x.jpg"  # stays refused
    assert BOILER_SCHEMA({"photo": "/api/image/serve/abc123/512x512"})["photo"] == "/api/image/serve/abc123/512x512"
    for bad in ("https://example.com/x.jpg", "/api/image/serve/abc/1000x1000", "/api/image/serve/../x/original"):
        try:
            BOILER_SCHEMA({"photo": bad})
        except Exception:  # noqa: BLE001 - vol.Invalid
            continue
        raise AssertionError(bad)

