"""End-to-end: recorder history -> analysis -> entities, diagnostics, export.

All data in this file is SYNTHETIC.
"""

import json
import math
from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.heating_optimizer.const import (
    CONF_AREA,
    CONF_CLIMATE,
    CONF_GAS_METER,
    CONF_GAS_PRICE,
    CONF_HEAT_SOURCE,
    CONF_OUTDOOR_TEMPERATURE,
    DOMAIN,
    SUBENTRY_ROOM,
)
from custom_components.heating_optimizer.diagnostics import async_get_config_entry_diagnostics


def make_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HEAT_SOURCE: "gas_boiler",
            CONF_GAS_PRICE: 1.25,
            CONF_GAS_METER: "sensor.gas_meter",
            CONF_OUTDOOR_TEMPERATURE: "sensor.outdoor",
        },
        subentries_data=[
            ConfigSubentryData(
                data={CONF_AREA: "bedroom", CONF_CLIMATE: "climate.bedroom"},
                subentry_type=SUBENTRY_ROOM,
                title="Bedroom",
                unique_id="bedroom",
            )
        ],
    )


async def record_synthetic_history(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Off at 15:00 (cooling, tau 5 h towards 12 °C), heat to 18 °C at 01:00.

    The clock is fixed so the 14 hours always span local midnight (the
    gas-today value needs a reading before midnight), whatever time it is.
    """
    freezer.move_to("2026-12-01 16:00:00+00:00")  # 08:00 in the test time zone (US/Pacific)
    start = dt_util.utcnow() - timedelta(hours=14)
    freezer.move_to(start)
    temp = 18.4
    gas = 1000.0
    for step in range(14 * 6 + 1):
        now = start + timedelta(minutes=10 * step)
        freezer.move_to(now)
        hours = step / 6
        heating = hours >= 10
        if not heating:
            temp = 12.0 + (18.4 - 12.0) * math.exp(-hours / 5.0)
            attrs = {"current_temperature": round(temp, 1), "temperature": 5, "hvac_action": "off", "current_humidity": 40}
            state = "off"
        else:
            temp = min(18.2, temp + 1.2 / 6)
            attrs = {
                "current_temperature": round(temp, 1),
                "temperature": 18,
                "hvac_action": "heating" if temp < 18 else "idle",
                "current_humidity": 40,
            }
            state = "heat"
            gas += 0.03
        gas += 0.005
        hass.states.async_set("climate.bedroom", state, attrs)
        hass.states.async_set("sensor.outdoor", round(1.0 - hours * 0.1, 2), {"unit_of_measurement": "°C", "device_class": "temperature"})
        hass.states.async_set(
            "sensor.gas_meter", round(gas, 3), {"unit_of_measurement": "m³", "device_class": "gas", "state_class": "total_increasing"}
        )
        await hass.async_block_till_done()
    await async_wait_recording_done(hass)


async def test_setup_analysis_and_entities(hass: HomeAssistant, freezer: FrozenDateTimeFactory, tmp_path) -> None:
    await record_synthetic_history(hass, freezer)
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success, coordinator.last_exception
    result = coordinator.data
    assert result is not None

    room = result.rooms[0]
    assert len(room.cooling_segments) == 1
    seg = room.cooling_segments[0]
    assert seg.fit is not None
    assert 3.5 < seg.fit.tau_h < 7.0
    assert room.heating_rate.value is not None

    ent_reg = er.async_get(hass)
    entities = er.async_entries_for_config_entry(ent_reg, entry.entry_id)
    ids = {e.unique_id: e.entity_id for e in entities}
    sub_id = next(iter(entry.subentries))
    rate_entity = ids[f"{entry.entry_id}_{sub_id}_cooling_rate"]
    state = hass.states.get(rate_entity)
    assert state is not None and state.state not in ("unknown", "unavailable")
    assert state.attributes["provenance"] == "calculated"
    gas_entity = ids[f"{entry.entry_id}_gas_today"]
    assert hass.states.get(gas_entity).attributes["provenance"] == "measured"
    # never invent a W/K value without metered heat input
    heat_loss = hass.states.get(ids[f"{entry.entry_id}_house_heat_loss"])
    assert heat_loss.state == "unknown"
    demand = hass.states.get(ids[f"{entry.entry_id}_{sub_id}_heat_demand"])
    assert demand.state in ("on", "off")

    # comfort advice: still learning, with a short text; the daily log is stored
    advice = hass.states.get(ids[f"{entry.entry_id}_{sub_id}_comfort_advice"])
    assert advice.state == "unknown" and advice.attributes["status"] in ("learning", "no_type")
    assert advice.attributes["text"]
    store = entry.runtime_data.store
    assert set(store.room_days) == {sub_id}

    # entities attached to the room subentry
    room_entities = [e for e in entities if e.config_subentry_id == sub_id]
    assert len(room_entities) >= 10

    # diagnostics are anonymised
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diag)
    assert "climate.bedroom" not in text and "Bedroom" not in text
    assert "climate_1" in text and "room_1" in text

    # export service writes files and returns their paths
    hass.config.config_dir = str(tmp_path)
    response = await hass.services.async_call(DOMAIN, "export_report", {"format": "both"}, blocking=True, return_response=True)
    assert len(response["files"]) == 6  # json + 5 csv (values, segments, issues, advice, daily)
    assert (tmp_path / "heating_optimizer").exists()
    report = json.loads(next(p for p in (tmp_path / "heating_optimizer").iterdir() if p.suffix == ".json").read_text())
    meta = report["meta"]
    # what a researcher needs to reproduce the export, without names or entity ids
    assert meta["integration_version"] and meta["setup"]["heat_source"] == "gas_boiler" and meta["setup"]["rooms"] == 1
    assert "coverage" in meta and "references" in meta and "Bedroom" not in json.dumps(meta)
    assert "daily_research" in report

    # read-only guarantee: the integration registered no services that act on devices
    assert set(hass.services.async_services_for_domain(DOMAIN)) == {"refresh", "export_report"}

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_without_history_shows_unknown_not_zero(hass: HomeAssistant) -> None:
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    result = coordinator.data
    assert result is not None
    assert result.rooms[0].heating_rate.value is None
    assert result.gas_today.value is None
    codes = {i.code for i in result.issues}
    assert "no_history" in codes


async def test_reload_keeps_the_last_analysis_until_the_new_one(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Saving a room reloads the entry: the panel must not fall back to "first analysis not ready"."""
    await record_synthetic_history(hass, freezer)
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.coordinator.async_refresh()
    old = entry.runtime_data.coordinator.data
    assert old is not None

    assert await hass.config_entries.async_reload(entry.entry_id)
    # straight after the reload, before any new analysis ran
    assert entry.runtime_data.coordinator.data is old
    await hass.async_block_till_done()
