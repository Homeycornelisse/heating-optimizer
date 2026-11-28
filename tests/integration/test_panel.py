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
