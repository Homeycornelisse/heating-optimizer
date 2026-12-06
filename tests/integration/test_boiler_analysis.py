"""The one boiler analysis inside Home Assistant (ALL DATA SYNTHETIC).

Scenario numbers refer to docs/VALIDATION.md, "Boiler analysis (0.18.0-beta.2)".
"""

from datetime import timedelta

from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.heating_optimizer.const import DOMAIN, SUBENTRY_ROOM


async def _entry(hass: HomeAssistant, heat_source: str = "gas_boiler") -> MockConfigEntry:
    hass.states.async_set("climate.living", "heat", {"temperature": 20.0, "current_temperature": 19.0,
                                                    "hvac_modes": ["off", "heat"]})
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": heat_source, "electricity_price": 0.30},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "living", "climate_entity": "climate.living",
                      "heat_demand_entity": "sensor.living_demand"},
                subentry_type=SUBENTRY_ROOM, title="Living", unique_id="living",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _cycling_history(hass: HomeAssistant, freezer, hours: int, *, burner_w: str = "75",
                           pump_w: str = "57") -> None:
    """``hours`` of heat demand with a 3-minute burn every 10 minutes, pump running in between."""
    real_now = dt_util.utcnow()
    freezer.move_to(real_now - timedelta(hours=hours, minutes=5))
    hass.states.async_set("sensor.cv", "2", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.living_demand", "40", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    for _ in range(hours * 6):
        freezer.tick(timedelta(minutes=3))
        hass.states.async_set("sensor.cv", pump_w, {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=4))
        hass.states.async_set("sensor.cv", burner_w, {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=3))
        hass.states.async_set("sensor.cv", pump_w, {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
    freezer.move_to(real_now)
    await async_wait_recording_done(hass)


async def test_17_boiler_page_and_score_give_the_same_result(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Same window, settings and data: the page and the installation part of the score agree."""
    entry = await _entry(hass)
    await _cycling_history(hass, freezer, 13)
    store = entry.runtime_data.store
    await store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 66, "run_threshold": 20})
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    si = coordinator.data.score_inputs

    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "heating_optimizer/boiler"})
    msg = await client.receive_json()
    assert msg["success"], msg
    a = msg["result"]["analysis"]
    assert a["starts"]["estimated"] == si.boiler_starts == 78
    assert a["burner"]["median_minutes"] == si.boiler_median_minutes == 3.0
    assert a["cycling"]["status"] == si.cycling_status
    assert a["cycling"]["share"] == si.cycling_share
    assert a["reliability"]["level"] == si.boiler_reliability
    assert a["estimated"] is True and a["method"] == "indirect"
    # median and mean are reported under their own names
    assert a["burner"]["mean_minutes"] == 3.0
    # 13 h of 3-min burns with 7-min pauses during heat demand: no water, so not hot water
    assert a["dhw"]["status"] == "unknown" and a["dhw"]["minutes"] is None
    assert msg["result"]["burner"]["starts"] == 78


async def test_18_unreliable_detection_is_not_scored(hass: HomeAssistant, freezer) -> None:
    """Burner threshold 56 W inside a pump band wobbling 55/57 W: no installation score, with the reason."""
    entry = await _entry(hass)
    await _cycling_history(hass, freezer, 13, burner_w="57", pump_w="55")
    await entry.runtime_data.store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 56})
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    si = coordinator.data.score_inputs
    assert si.boiler_reliability in ("low", "insufficient")
    assert si.cycling_status == "unreliable" and si.cycling_share is None
    assert si.missing["installation"] == "boiler_detection_unreliable"
    assert "installation" not in (si.quality or {})


async def test_15_changing_the_water_sensor_recalculates(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """A meter (m³) is replaced by a flow sensor (l/min): the analysis reads the new sensor as a flow at once."""
    entry = await _entry(hass)
    real_now = dt_util.utcnow()
    freezer.move_to(real_now - timedelta(hours=3))
    hass.states.async_set("sensor.cv", "2", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.living_demand", "0")
    hass.states.async_set("sensor.meter", "100.000", {"unit_of_measurement": "m³", "state_class": "total_increasing"})
    hass.states.async_set("sensor.flow", "0", {"unit_of_measurement": "L/min", "state_class": "measurement"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(hours=1))
    hass.states.async_set("sensor.cv", "75", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.flow", "8", {"unit_of_measurement": "L/min", "state_class": "measurement"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=6))
    hass.states.async_set("sensor.cv", "2", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.flow", "0", {"unit_of_measurement": "L/min", "state_class": "measurement"})
    hass.states.async_set("sensor.meter", "100.048", {"unit_of_measurement": "m³", "state_class": "total_increasing"})
    await hass.async_block_till_done()
    freezer.move_to(real_now)
    await async_wait_recording_done(hass)

    client = await hass_ws_client(hass)
    store = entry.runtime_data.store
    await store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 66, "water_entity": "sensor.meter"})
    await client.send_json({"id": 1, "type": "heating_optimizer/boiler"})
    a = (await client.receive_json())["result"]["analysis"]
    assert a["water"]["kind"] == "meter_m3" and a["water"]["estimated_timing"] is True
    assert a["water"]["liters"] == 48.0
    assert a["dhw"]["minutes"] == 6.0  # 48 l at 6 l/min placed before the reading: 8 min, 6 of them in the burn

    await client.send_json({"id": 2, "type": "heating_optimizer/boiler_save",
                            "boiler": {"power_entity": "sensor.cv", "burner_threshold": 66,
                                       "water_entity": "sensor.flow"}})
    assert (await client.receive_json())["success"]
    await client.send_json({"id": 3, "type": "heating_optimizer/boiler"})
    a = (await client.receive_json())["result"]["analysis"]
    assert a["water"]["kind"] == "flow_l_min" and a["water"]["estimated_timing"] is False
    assert a["water"]["liters"] == 48.0 and a["dhw"]["minutes"] == 6.0 and a["water_kind_source"] == "unit"


async def test_15b_hot_water_habits_are_relearned_when_the_water_sensor_changes(hass: HomeAssistant) -> None:
    from unittest.mock import AsyncMock, patch

    entry = await _entry(hass)
    control = entry.runtime_data.control
    store = control.store
    now = dt_util.utcnow()
    with patch.object(type(control), "_dhw_learn", new=AsyncMock(return_value=None)) as learn:
        await store.async_set_boiler({"water_entity": "sensor.meter", "dhw_smart": True})
        await control._dhw_refresh_profile(now)
        await control._dhw_refresh_profile(now + timedelta(minutes=5))  # within the hour: not again
        assert learn.await_count == 1
        await store.async_set_boiler({"water_entity": "sensor.flow", "dhw_smart": True})
        await control._dhw_refresh_profile(now + timedelta(minutes=6))  # new sensor: relearn at once
        assert learn.await_count == 2


async def test_20_analysis_never_switches_anything(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Running the analysis (page, score, refresh) calls no service: no thermostat, no water heater."""
    from custom_components.heating_optimizer import control as control_mod

    assert control_mod.DHW_CONTROL_ENABLED is False  # audit HO-A-041 stays in force
    entry = await _entry(hass)
    climate_calls = async_mock_service(hass, "climate", "set_temperature")
    dhw_calls = async_mock_service(hass, "water_heater", "set_operation_mode")
    await _cycling_history(hass, freezer, 2)
    hass.states.async_set("water_heater.dhw", "auto", {"operation_list": ["auto", "off"]})
    await entry.runtime_data.store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 66,
                                                     "dhw_entity": "water_heater.dhw", "dhw_off_start": "00:00",
                                                     "dhw_off_end": "23:59"})
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "heating_optimizer/boiler"})
    assert (await client.receive_json())["success"]
    await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)
    await hass.async_block_till_done()
    assert climate_calls == [] and dhw_calls == []


async def test_19_heat_pump_installation_part_not_applicable(hass: HomeAssistant, freezer) -> None:
    entry = await _entry(hass, "heat_pump")
    await _cycling_history(hass, freezer, 2)
    await entry.runtime_data.store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 66})
    await entry.runtime_data.coordinator.async_refresh()
    assert entry.runtime_data.coordinator.data.score_inputs.missing["installation"] == "not_gas_boiler"


async def test_boiler_save_recalculates_the_score(hass: HomeAssistant, hass_ws_client) -> None:
    from unittest.mock import patch

    entry = await _entry(hass)
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    client = await hass_ws_client(hass)
    with patch.object(coordinator, "async_request_refresh") as refresh:
        await client.send_json({"id": 1, "type": "heating_optimizer/boiler_save",
                                "boiler": {"power_entity": "sensor.cv", "burner_threshold": 66,
                                           "burner_off_threshold": 62, "confirm_seconds": 20, "bridge_seconds": 90,
                                           "water_kind": "flow_l_min", "dhw_signal_entity": "binary_sensor.dhw"}})
        msg = await client.receive_json()
        await hass.async_block_till_done()
    assert msg["success"], msg
    saved = msg["result"]["boiler"]
    assert saved["burner_off_threshold"] == 62 and saved["water_kind"] == "flow_l_min"
    refresh.assert_called_once()
    await client.send_json({"id": 2, "type": "heating_optimizer/boiler_save", "boiler": {"water_kind": "litres"}})
    assert not (await client.receive_json())["success"]


async def test_16_today_sensors_refresh_just_after_local_midnight(hass: HomeAssistant, freezer) -> None:
    """At 00:00:45 local time the analysis runs again, so 'gas today' restarts without waiting for the scan interval."""
    from unittest.mock import patch

    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to("2026-11-29 22:59:00+00:00")  # 23:59 in Amsterdam
    entry = await _entry(hass)
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    with patch.object(coordinator, "async_refresh") as refresh:
        freezer.move_to("2026-11-29 23:00:45+00:00")  # 00:00:45 local
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    refresh.assert_called()


async def test_daily_starts_are_stored_once_per_complete_day(hass: HomeAssistant, freezer) -> None:
    """Starts per complete local day for "starts per degree day"; a doubtful detection gives no number."""
    entry = await _entry(hass)
    await _cycling_history(hass, freezer, 50)  # covers all of yesterday
    store = entry.runtime_data.store
    await store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 66, "run_threshold": 20})
    coordinator = entry.runtime_data.coordinator
    await coordinator._add_daily_starts(max_days=20)
    yesterday = (dt_util.now().date() - timedelta(days=1)).isoformat()
    day = store.house_days[yesterday]
    assert day["starts_reliability"] in ("high", "medium")
    assert day["starts"] == 6 * 24  # a 3-minute burn every 10 minutes, all day
    # days before the history: no data, checked once and left without a number
    older = (dt_util.now().date() - timedelta(days=5)).isoformat()
    assert store.house_days[older]["starts"] is None
    # nothing is analysed again on the next run
    before = dict(store.house_days)
    await coordinator._add_daily_starts(max_days=20)
    assert store.house_days == before


async def test_daily_starts_of_a_doubtful_detection_are_not_counted(hass: HomeAssistant, freezer) -> None:
    entry = await _entry(hass)
    await _cycling_history(hass, freezer, 50, burner_w="57", pump_w="55")
    store = entry.runtime_data.store
    await store.async_set_boiler({"power_entity": "sensor.cv", "burner_threshold": 56})
    await entry.runtime_data.coordinator._add_daily_starts(max_days=20)
    yesterday = (dt_util.now().date() - timedelta(days=1)).isoformat()
    assert store.house_days[yesterday]["starts"] is None
