"""Actions (services): errors are clear and translated (SYNTHETIC)."""

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.heating_optimizer.const import CONF_HEAT_SOURCE, DOMAIN


async def _entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "gas_boiler"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_actions_without_loaded_entry(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)
    assert err.value.translation_key == "no_loaded_entry"


async def test_refresh_and_unknown_entry(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    with patch.object(entry.runtime_data.coordinator, "async_request_refresh") as refresh:
        await hass.services.async_call(DOMAIN, "refresh", {"config_entry_id": entry.entry_id}, blocking=True)
    refresh.assert_called_once()
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "refresh", {"config_entry_id": "nope"}, blocking=True)


async def test_export_before_first_analysis(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    entry.runtime_data.coordinator.data = None
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(DOMAIN, "export_report", {}, blocking=True, return_response=True)
    assert err.value.translation_key == "no_analysis_yet"


async def test_export_write_error_is_translated(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert entry.runtime_data.coordinator.data is not None
    with (
        patch("custom_components.heating_optimizer._write_files", side_effect=OSError("disk full")),
        pytest.raises(HomeAssistantError) as err,
    ):
        await hass.services.async_call(DOMAIN, "export_report", {"format": "json"}, blocking=True, return_response=True)
    assert err.value.translation_key == "export_failed"
    assert err.value.translation_placeholders["error"] == "disk full"


async def test_analysis_failures_make_entities_unavailable(hass: HomeAssistant) -> None:
    """A recorder or analysis error marks the update failed instead of crashing (SYNTHETIC)."""
    entry = await _entry(hass)
    coordinator = entry.runtime_data.coordinator
    with patch("custom_components.heating_optimizer.coordinator.async_collect", side_effect=RuntimeError("db")):
        await coordinator.async_refresh()
    assert coordinator.last_update_success is False
    with patch("custom_components.heating_optimizer.coordinator.analyze_home", side_effect=ValueError("bad")):
        await coordinator.async_refresh()
    assert coordinator.last_update_success is False
    await coordinator.async_refresh()
    assert coordinator.last_update_success is True


def test_heat_source_and_efficiency_settings() -> None:
    from custom_components.heating_optimizer.coordinator import build_home_config

    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "something_else", "efficiency": 92})
    home = build_home_config(entry)
    assert home.heat_source.type.value == "other"
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "gas_boiler", "efficiency": 92})
    assert build_home_config(entry).heat_source.efficiency == 0.92


async def test_reference_is_stored_once_and_passed_back(hass: HomeAssistant) -> None:
    from custom_components.heating_optimizer.heating_core.engine import analyze_home

    entry = await _entry(hass)
    coordinator = entry.runtime_data.coordinator
    store = entry.runtime_data.store
    seen = []

    def fake(data):
        seen.append(data.reference)
        result = analyze_home(data)
        result.reference_candidate = {"limit": 14.0, "base": 0.2, "slope": 0.3, "n": len(seen)}
        return result

    with patch("custom_components.heating_optimizer.coordinator.analyze_home", side_effect=fake):
        await coordinator.async_refresh()
        await coordinator.async_refresh()
    assert seen[0] is None and seen[1]["slope"] == 0.3
    assert store.reference["n"] == 1  # frozen: the second candidate did not replace it


async def test_boiler_starts_reach_the_score(hass: HomeAssistant, freezer) -> None:
    """Six short burner runs in the last hours end up in the installation part (SYNTHETIC)."""
    from datetime import timedelta

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

    real_now = dt_util.utcnow()
    entry = await _entry(hass)
    freezer.move_to(real_now - timedelta(hours=3))
    hass.states.async_set("sensor.cv", "2")
    await hass.async_block_till_done()
    for _ in range(8):
        freezer.tick(timedelta(minutes=10))
        hass.states.async_set("sensor.cv", "80")
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=2))
        hass.states.async_set("sensor.cv", "2")
        await hass.async_block_till_done()
    freezer.move_to(real_now)
    await async_wait_recording_done(hass)
    await entry.runtime_data.store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 60})
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    si = coordinator.data.score_inputs
    assert si.boiler_starts == 8 and si.boiler_short_share == 1.0 and si.boiler_median_minutes == 2.0
    # only 3 hours of boiler data: too little to judge short cycling (needs 12 h), so no part
    assert si.cycling_method == "indirect" and si.cycling_status == "insufficient"
    assert si.missing["installation"] == "too_little_boiler_data"


async def test_coverage_sensor(hass: HomeAssistant) -> None:
    from homeassistant.helpers import entity_registry as er

    entry = await _entry(hass)
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    eid = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_score_coverage")
    st = hass.states.get(eid)
    # an empty home: nothing measured yet, and the note says what is missing
    assert st.state == "0" and "missing: use, waste, comfort, installation" in st.attributes["note"]



async def test_installation_not_judged_for_a_heat_pump(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "heat_pump"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.store.async_set_boiler({"power_entity": "sensor.cv"})
    await entry.runtime_data.coordinator.async_refresh()
    assert entry.runtime_data.coordinator.data.score_inputs.missing["installation"] == "not_gas_boiler"
