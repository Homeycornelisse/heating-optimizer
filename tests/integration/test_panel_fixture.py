"""Builds the SYNTHETIC panel fixture used by the browser tests (tests/frontend).

Run with UPDATE_PANEL_FIXTURE=1 to rewrite tests/frontend/fixtures/result.json;
otherwise it only checks that the payload still has what the panel reads.
"""

import json
import os
from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from .test_setup import make_entry, record_synthetic_history

FIXTURE = Path(__file__).resolve().parents[1] / "frontend" / "fixtures" / "result.json"


async def test_panel_payload_fixture(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    from custom_components.heating_optimizer.websocket import entry_payload

    await record_synthetic_history(hass, freezer)
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    # the same payload the websocket command sends (the clock jumps in this test,
    # which a websocket login would not survive)
    payload = json.loads(json.dumps({"entries": [entry_payload(hass, entry)]}, default=str))
    e = payload["entries"][0]
    for key in ("assessment", "control", "rooms", "recommendations", "result"):
        assert key in e
    assert "coverage" in e["assessment"]
    for key in ("score_inputs", "heating_limit_details", "references", "savings_breakdown"):
        assert key in e["result"]
    text = json.dumps(payload, indent=1, sort_keys=True)
    if os.environ.get("UPDATE_PANEL_FIXTURE"):
        FIXTURE.write_text(text + "\n")
