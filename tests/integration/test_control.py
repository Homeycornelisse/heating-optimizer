"""Automatic control against a simulated thermostat. All data SYNTHETIC."""

from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.heating_optimizer.const import DOMAIN, SUBENTRY_ROOM


def climate_attrs(setpoint, current=16.0):
    return {
        "temperature": setpoint,
        "current_temperature": current,
        "hvac_modes": ["off", "heat", "auto"],
        "hvac_action": "idle",
        "target_temp_step": 0.5,
    }


def age_last_write(control, room_id: str, minutes: float = 3) -> None:
    """A change right after an own write is not judged yet: move our write back."""
    room = control.state.room(room_id)
    if room.last_command_at is not None:
        room.last_command_at -= timedelta(minutes=minutes)


async def setup(hass: HomeAssistant):
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0))
    hass.states.async_set(
        "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()}
    )
    hass.states.async_set("binary_sensor.bedroom_window", "off", {"device_class": "window"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={
                    "area_id": "bedroom",
                    "climate_entity": "climate.bedroom",
                    "schedule_entity": "schedule.bedroom",
                    "window_sensors": ["binary_sensor.bedroom_window"],
                },
                subentry_type=SUBENTRY_ROOM,
                title="Bedroom",
                unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ids = {e.unique_id: e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    sub = next(iter(entry.subentries))
    return entry, calls, ids, sub


async def test_off_and_shadow_never_touch_the_thermostat(hass: HomeAssistant) -> None:
    entry, calls, ids, sub = await setup(hass)
    control = entry.runtime_data.control
    assert control.state.mode == "off"
    await control.async_evaluate()
    assert calls == []

    mode = ids[f"{entry.entry_id}_control_mode"]
    await hass.services.async_call("select", "select_option", {"entity_id": mode, "option": "shadow"}, blocking=True)
    await hass.async_block_till_done()
    assert calls == []
    target = hass.states.get(ids[f"{entry.entry_id}_{sub}_control_target"])
    assert float(target.state) == 20.0  # default comfort temperature, schedule is on
    assert target.attributes["reason"] == "comfort"


async def test_active_mode_sets_setpoint_and_respects_limits(hass: HomeAssistant) -> None:
    entry, calls, ids, sub = await setup(hass)
    control = entry.runtime_data.control
    await hass.services.async_call(
        "select", "select_option", {"entity_id": ids[f"{entry.entry_id}_control_mode"], "option": "active"}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert calls[0].data == {"entity_id": "climate.bedroom", "temperature": 20.0}
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0), context=calls[0].context)
    await hass.async_block_till_done()

    # A new comfort temperature within the minimum interval waits.
    await hass.services.async_call(
        "number", "set_value", {"entity_id": ids[f"{entry.entry_id}_{sub}_comfort_temperature"], "value": 21}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(calls) == 1

    # Opening a window acts at once with a delay of 0 (eco = 16 °C), despite the interval.
    control.state.room(sub).window_delay_min = 0
    hass.states.async_set("binary_sensor.bedroom_window", "on", {"device_class": "window"})
    await hass.async_block_till_done()
    assert len(calls) == 2 and calls[1].data["temperature"] == 16.0
    assert control.state.log[0]["reason"] == "window_open"


async def test_manual_change_pauses_the_room(hass: HomeAssistant) -> None:
    entry, calls, ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    await control.async_evaluate()
    assert len(calls) == 1
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0), context=calls[0].context)
    await hass.async_block_till_done()

    # Someone sets 22 °C in the app, more than 2 minutes after our own write.
    age_last_write(control, sub)
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(22.0), context=Context())
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.pause_reason == "manual_change" and room.paused_until is not None
    control.state.room(sub).last_command_at = None  # no interval in the way
    await control.async_evaluate()
    assert len(calls) == 1  # paused: no new command

    control.resume(sub)
    await hass.async_block_till_done()
    assert len(calls) == 2 and calls[1].data["temperature"] == 20.0


async def test_room_mode_monitor_and_daily_limit(hass: HomeAssistant) -> None:
    entry, calls, ids, sub = await setup(hass)
    control = entry.runtime_data.control
    select = ids[f"{entry.entry_id}_{sub}_room_mode"]
    await control.async_evaluate()
    assert hass.states.get(select).state == "comfort"  # automatic, schedule is on
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "monitor"}, blocking=True)
    control.state.mode = "active"
    await control.async_evaluate()
    # monitor: only the safety limit (unknown lowest safe temperature: the 12 °C minimum)
    assert calls[-1].data == {"entity_id": "climate.bedroom", "temperature": 12.0}
    assert control.state.room(sub).decision.reason == "monitor"
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(12.0), context=calls[-1].context)

    control.state.max_changes_per_day = 0
    # back to automatic: evaluates at once, but the daily limit holds the change back
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "comfort"}, blocking=True)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert control.state.room(sub).pause_reason == "daily_limit"


async def test_thermostat_off_is_switched_to_heat(hass: HomeAssistant) -> None:
    entry, calls, ids, sub = await setup(hass)
    hass.states.async_set("climate.bedroom", "off", climate_attrs(5.0))
    control = entry.runtime_data.control
    control.state.mode = "active"
    await control.async_evaluate()
    assert calls[-1].data == {"entity_id": "climate.bedroom", "temperature": 20.0, "hvac_mode": "heat"}


async def test_mode_and_settings_survive_restart(hass: HomeAssistant) -> None:
    from homeassistant.core import State
    from pytest_homeassistant_custom_component.common import mock_restore_cache_with_extra_data

    mock_restore_cache_with_extra_data(
        hass,
        [
            (State("select.heating_optimizer_automatic_control", "active"), {}),
            (
                State("number.heating_optimizer_bedroom_comfort_temperature", "18.5"),
                {"native_value": 18.5, "native_unit_of_measurement": "°C", "native_min_value": 12,
                 "native_max_value": 24, "native_step": 0.5},
            )
        ],
    )
    entry, calls, ids, sub = await setup(hass)
    assert ids[f"{entry.entry_id}_control_mode"] == "select.heating_optimizer_automatic_control"
    control = entry.runtime_data.control
    assert control.state.mode == "active"
    assert control.state.room(sub).comfort == 18.5
    await control.async_evaluate()
    assert calls[-1].data["temperature"] == 18.5


async def test_external_sensor_compensation(hass: HomeAssistant, freezer) -> None:
    """Thermostat behind the curtain reads 19 °C, room sensor 16.5 °C (SYNTHETIC)."""
    hass.states.async_set("sensor.bedroom_room", "16.5", {"unit_of_measurement": "°C", "device_class": "temperature"})
    hass.states.async_set("climate.bedroom", "heat", {**climate_attrs(16.0, current=19.0), "min_temp": 5, "max_temp": 25})
    hass.states.async_set(
        "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=12)).isoformat()}
    )
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "bedroom", "climate_entity": "climate.bedroom",
                      "temperature_sensor": "sensor.bedroom_room", "schedule_entity": "schedule.bedroom"},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    sub = next(iter(entry.subentries))
    control.state.room(sub).comfort = 18.0
    control.state.mode = "active"
    await control.async_evaluate()
    # regulated on the average (19 + 16.5) / 2 = 17.75; target 18 + (19 - 17.75)
    # = 19.25, rounded to the thermostat's 0.5 step: 19.0 sent
    assert calls[-1].data["temperature"] == 19.0
    d = control.state.room(sub).decision
    assert d.setpoint == 18.0 and d.compensation == "applied" and d.offset == 1.25
    reading = control.state.room(sub).reading
    assert reading["basis"] == "average" and reading["reference"] == 17.75
    hass.states.async_set(
        "climate.bedroom", "heat", {**climate_attrs(19.0, current=19.3), "min_temp": 5, "max_temp": 25},
        context=calls[-1].context,
    )
    await hass.async_block_till_done()

    # Small drift of the thermostat reading: no new API call (deadband), even after the interval.
    control.state.room(sub).last_command_at = None
    hass.states.async_set("climate.bedroom", "heat", {**climate_attrs(19.0, current=19.6), "min_temp": 5, "max_temp": 25})
    await hass.async_block_till_done()
    assert len(calls) == 1

    # Room sensor frozen for 7 hours (e.g. empty battery): no compensation any more.
    freezer.tick(timedelta(hours=7))
    hass.states.async_set(
        "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=5)).isoformat()}
    )
    control.state.room(sub).last_command_at = None
    await control.async_evaluate()
    d = control.state.room(sub).decision
    assert d.compensation == "stale" and d.command == 18.0
    assert calls[-1].data["temperature"] == 18.0
    # ...and the frozen 16.5 °C is not used as room temperature: the thermostat's 19.6 is
    inp = control.build_input(sub, control.rooms[sub], None)
    assert inp.current_temperature == 19.6 and not inp.room_sensor_ok

    # After a restart last_changed is fresh again, but the analysis still saw
    # the value frozen until just now: keep treating the sensor as dead.
    from types import SimpleNamespace

    from custom_components.heating_optimizer.heating_core.models.results import DataIssue, IssueSeverity

    hass.states.async_set("sensor.bedroom_room", "16.6", {"unit_of_measurement": "°C", "device_class": "temperature"})
    hass.states.async_set("sensor.bedroom_room", "16.5", {"unit_of_measurement": "°C", "device_class": "temperature"})
    assert control.build_input(sub, control.rooms[sub], None).room_sensor_ok
    flat = DataIssue("flatline", "sensor.bedroom_room", IssueSeverity.WARNING, "stuck",
                     start=(dt_util.utcnow() - timedelta(days=60)).isoformat(),
                     end=(dt_util.utcnow() - timedelta(minutes=20)).isoformat())
    profile = SimpleNamespace(quality=SimpleNamespace(issues=[flat]))
    inp = control.build_input(sub, control.rooms[sub], profile)
    assert not inp.room_sensor_ok and inp.current_temperature == 19.6

    # Switching compensation off is honoured too.
    control.state.room(sub).compensate = False
    await control.async_evaluate()
    assert control.state.room(sub).decision.compensation == "off"
    # ...and then the thermostat's own reading is what is regulated on
    assert control.state.room(sub).reading["basis"] == "thermostat"


async def test_comfort_from_time_entities(hass: HomeAssistant, freezer) -> None:
    """Bedtime/wake-up times from a sleep coach instead of a schedule (SYNTHETIC)."""
    freezer.move_to("2026-12-01 21:00:00+00:00")  # 22:00 in Amsterdam
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0))
    hass.states.async_set("input_text.slaap_bedtijd", "23:00")
    hass.states.async_set("input_datetime.slaap_opstaan", "07:30:00", {"has_date": False, "has_time": True})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "bedroom", "climate_entity": "climate.bedroom",
                      "comfort_start_entity": "input_text.slaap_bedtijd",
                      "comfort_end_entity": "input_datetime.slaap_opstaan"},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    sub = next(iter(entry.subentries))
    control.set_mode("active")
    await control.async_evaluate()
    d = control.state.room(sub).decision
    # 22:00, bedtime 23:00, default preheat 60 min -> start heating now
    assert d.reason == "preheat" and calls[-1].data["temperature"] == 20.0

    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0), context=calls[-1].context)
    await hass.async_block_till_done()

    # the sleep coach moves bedtime to 01:00: back to eco until preheat time
    hass.states.async_set("input_text.slaap_bedtijd", "01:00")
    control.state.room(sub).last_command_at = None
    await hass.async_block_till_done()
    assert control.state.room(sub).decision.reason == "eco"
    assert calls[-1].data["temperature"] == 16.0


async def test_broken_schedule_falls_back_to_times(hass: HomeAssistant, freezer) -> None:
    """A deleted schedule must not block working time entities (SYNTHETIC)."""
    freezer.move_to("2026-12-01 21:00:00+00:00")  # 22:00 in Amsterdam
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0))
    hass.states.async_set("input_text.slaap_bedtijd", "23:00")
    hass.states.async_set("input_text.slaap_opstaan", "07:30")
    async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "bedroom", "climate_entity": "climate.bedroom",
                      "schedule_entity": "schedule.does_not_exist",
                      "comfort_start_entity": "input_text.slaap_bedtijd",
                      "comfort_end_entity": "input_text.slaap_opstaan"},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    sub = next(iter(entry.subentries))
    rc = control.rooms[sub]
    info = control.comfort_info(rc)
    assert info["source"] == "times" and (info["start"], info["end"]) == ("23:00", "07:30")
    assert info["on"] is False

    # times unreadable and schedule missing: no comfort time, both problems named
    hass.states.async_set("input_text.slaap_bedtijd", "later")
    info = control.comfort_info(rc)
    assert info["on"] is None and info["problems"] == ["times_unreadable", "schedule_missing"]

    # schedule comes back: it is used while the times stay unreadable
    hass.states.async_set("schedule.does_not_exist", "on")
    info = control.comfort_info(rc)
    assert info["source"] == "schedule" and info["on"] is True


async def test_room_device_is_linked_to_home_device(hass: HomeAssistant) -> None:
    """Room devices hang under the home device without the deprecated via_device tuple."""
    from homeassistant.helpers import device_registry as dr

    entry, _calls, _ids, sub = await setup(hass)
    dev_reg = dr.async_get(hass)
    devices = {
        ident: d
        for d in dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
        for _dom, ident in d.identifiers
    }
    home = devices[entry.entry_id]
    room = devices[f"{entry.entry_id}_{sub}"]
    assert room.via_device_id == home.id


async def test_own_weekly_schedule_via_websocket(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """A schedule made in the panel drives the room, no helper needed (SYNTHETIC)."""
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0))
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "bedroom", "climate_entity": "climate.bedroom"},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)  # set up first, then connect, then move the clock
    freezer.move_to("2026-11-30 05:45:00+00:00")  # Monday 06:45 in Amsterdam
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    control = entry.runtime_data.control
    sub = next(iter(entry.subentries))
    control.set_mode("active")
    await control.async_evaluate()
    # no comfort source yet: eco only (every room keeps at least its safety limit)
    assert control.state.room(sub).decision.reason == "eco"

    week = [[["06:30", "8:30"], ["17:00", "22:30"]]] * 5 + [[], [["22:00", "07:00"]]]
    await client.send_json({"id": 1, "type": "heating_optimizer/set_schedule", "room_id": sub, "week": week})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["week"][0] == [["06:30", "08:30"], ["17:00", "22:30"]]
    d = control.state.room(sub).decision
    assert d.reason == "comfort" and calls[-1].data["temperature"] == 20.0

    await client.send_json({"id": 2, "type": "heating_optimizer/result"})
    msg = await client.receive_json()
    room = msg["result"]["entries"][0]["control"]["rooms"][sub]
    assert room["schedule_source"] == "own" and room["own_schedule"][6] == [["22:00", "07:00"]]

    # invalid input is refused and changes nothing
    await client.send_json({"id": 3, "type": "heating_optimizer/set_schedule", "room_id": sub, "week": [[]]})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "invalid_format"

    # survives a reload
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.control.own_schedule(sub)[0][0] == ["06:30", "08:30"]

    # removing it: back to eco only
    await client.send_json({"id": 4, "type": "heating_optimizer/set_schedule", "room_id": sub, "week": None})
    msg = await client.receive_json()
    assert msg["success"]
    assert entry.runtime_data.control.state.room(sub).decision.reason == "eco"


async def test_presence_per_room(hass: HomeAssistant, freezer) -> None:
    """Motion sensor: walking through does nothing, staying heats, leaving stops (SYNTHETIC)."""
    freezer.move_to("2026-11-30 11:00:00+00:00")  # Monday 12:00, outside comfort time
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    hass.states.async_set("climate.living", "heat", climate_attrs(16.0))
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0))
    hass.states.async_set("binary_sensor.living_motion", "off", {"device_class": "motion"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "living", "climate_entity": "climate.living",
                      "presence_sensor": "binary_sensor.living_motion"},
                subentry_type=SUBENTRY_ROOM, title="Living", unique_id="living",
            ),
            ConfigSubentryData(
                data={"area_id": "bedroom", "climate_entity": "climate.bedroom"},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            ),
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    living = next(s for s, v in entry.subentries.items() if v.title == "Living")
    bedroom = next(s for s, v in entry.subentries.items() if v.title == "Bedroom")
    uids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    # settings only exist for the room with a presence sensor
    assert f"{entry.entry_id}_{living}_heat_on_presence" in uids
    assert f"{entry.entry_id}_{living}_absence_delay" in uids
    assert f"{entry.entry_id}_{bedroom}_heat_on_presence" not in uids

    room = control.state.room(living)
    room.heat_on_presence = True
    room.absence_delay_min = 20
    control.set_mode("active")
    await control.async_evaluate()
    assert room.decision.reason == "eco"  # presence-only room, nobody there

    async def motion(state: str, minutes: float) -> None:
        hass.states.async_set("binary_sensor.living_motion", state, {"device_class": "motion"})
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=minutes))
        await control.async_evaluate()

    # someone walks through: one detection of 90 s, then nothing
    await motion("on", 1.5)
    await motion("off", 4)
    assert room.decision.reason == "eco"
    await motion("off", 30)  # stay ended

    # someone sits on the sofa: the PIR flaps on and off for minutes
    for _ in range(4):
        await motion("on", 1.5)
        await motion("off", 1)
    assert room.occupied is True and room.decision.reason == "presence"
    assert calls[-1].data == {"entity_id": "climate.living", "temperature": 20.0}
    hass.states.async_set("climate.living", "heat", climate_attrs(20.0), context=calls[-1].context)
    await hass.async_block_till_done()

    # short quiet spells keep the heating on, 20 min without motion ends it
    await motion("off", 10)
    assert room.decision.reason == "presence"
    await motion("off", 11)
    assert room.occupied is False and room.decision.reason == "eco"
    assert calls[-1].data["temperature"] == 16.0


async def test_summer_season_keeps_heating_down(hass: HomeAssistant) -> None:
    """Season: summer sends the floor even inside a comfort block (SYNTHETIC)."""
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.set_mode("active")
    await control.async_evaluate()
    assert control.state.room(sub).decision.reason == "comfort"
    assert control.season == "heating"  # no outdoor data: never assume summer

    # warm enough (19.5 °C, comfort 20): summer keeps the heating down
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0, current=19.5), context=calls[-1].context)
    await hass.async_block_till_done()
    ids = {e.unique_id: e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    await hass.services.async_call(
        "select", "select_option", {"entity_id": ids[f"{entry.entry_id}_season_mode"], "option": "summer"}, blocking=True
    )
    d = control.state.room(sub).decision
    assert d.reason == "summer" and calls[-1].data["temperature"] == 16.0
    assert hass.states.get(ids[f"{entry.entry_id}_season_mode"]).attributes["active_season"] == "summer"


@pytest.mark.startup_hold
async def test_no_commands_before_first_analysis(hass: HomeAssistant, freezer) -> None:
    """Right after a restart nothing is sent until the analysis is in (max 15 min)."""
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.set_mode("active")
    await control.async_evaluate()
    assert control.state.room(sub).decision.reason == "comfort"
    assert calls == []
    freezer.tick(timedelta(minutes=16))
    hass.states.async_set(
        "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()}
    )
    await control.async_evaluate()
    assert calls[-1].data["temperature"] == 20.0


async def test_radiator_without_effect_is_protected(hass: HomeAssistant, freezer) -> None:
    """3 h of 100 % heat request without warming: stop asking heat for 6 h (SYNTHETIC)."""
    hass.states.async_set("sensor.office_demand", "100", {"unit_of_measurement": "%"})
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    rc = control.rooms[sub]
    rc.heat_demand = "sensor.office_demand"
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0, current=15.4))
    control.set_mode("active")

    async def tick(minutes: float) -> None:
        freezer.tick(timedelta(minutes=minutes))
        hass.states.async_set(
            "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=8)).isoformat()}
        )
        await control.async_evaluate()

    await tick(0)
    for _ in range(18):  # 3 hours, room does not warm
        await tick(10)
    room = control.state.room(sub)
    assert room.decision.reason == "no_effect" and room.no_effect_until is not None
    assert calls[-1].data["temperature"] == 14.0  # just below the room temperature
    assert any(entry_["action"] == "protect" for entry_ in control.state.log)

    control.resume(sub)  # the user fixed the radiator
    await hass.async_block_till_done()
    assert room.no_effect_until is None


async def test_window_or_door_delay(hass: HomeAssistant, freezer) -> None:
    """A door opened briefly changes nothing; open longer: eco; closed: program resumes (SYNTHETIC)."""
    entry, calls, ids, sub = await setup(hass)
    control = entry.runtime_data.control
    assert f"{entry.entry_id}_{sub}_window_delay" in {
        e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }
    control.set_mode("active")
    await control.async_evaluate()
    assert calls[-1].data["temperature"] == 20.0
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0), context=calls[-1].context)
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.window_delay_min == 2

    async def step(minutes: float) -> None:
        freezer.tick(timedelta(minutes=minutes))
        hass.states.async_set(
            "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=5)).isoformat()}
        )
        await control.async_evaluate()

    # walking through: open 1 minute, then closed -> nothing sent
    hass.states.async_set("binary_sensor.bedroom_window", "on", {"device_class": "window"})
    await step(1)
    assert room.decision.reason == "comfort" and room.window_open_since is not None
    hass.states.async_set("binary_sensor.bedroom_window", "off", {"device_class": "window"})
    await step(1)
    assert len(calls) == 1

    # airing: open for longer than the delay -> heating down to eco
    hass.states.async_set("binary_sensor.bedroom_window", "on", {"device_class": "window"})
    await step(3)
    assert room.decision.reason == "window_open" and calls[-1].data["temperature"] == 16.0
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0), context=calls[-1].context)
    await hass.async_block_till_done()

    # closed again: the program resumes at once
    hass.states.async_set("binary_sensor.bedroom_window", "off", {"device_class": "window"})
    await hass.async_block_till_done()
    assert room.decision.reason == "comfort" and calls[-1].data["temperature"] == 20.0


async def test_room_batteries(hass: HomeAssistant) -> None:
    """Only heating batteries: the thermostat's integration in the room's area, plus picked ones (SYNTHETIC)."""
    from homeassistant.helpers import area_registry as ar
    from homeassistant.helpers import device_registry as dr

    from custom_components.heating_optimizer.websocket import entry_payload

    area = ar.async_get(hass).async_create("Bedroom")
    tado = MockConfigEntry(domain="tado_like")
    tado.add_to_hass(hass)
    weather = MockConfigEntry(domain="weather_like")
    weather.add_to_hass(hass)
    dev_reg, ent_reg = dr.async_get(hass), er.async_get(hass)

    def device(entry, ident):
        d = dev_reg.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(entry.domain, ident)})
        dev_reg.async_update_device(d.id, area_id=area.id)
        return d

    zone, valve, station = device(tado, "zone"), device(tado, "valve"), device(weather, "station")
    ent_reg.async_get_or_create("climate", "tado_like", "zone", suggested_object_id="bedroom",
                                config_entry=tado, device_id=zone.id)
    ent_reg.async_get_or_create("binary_sensor", "tado_like", "valve_bat", suggested_object_id="valve_battery",
                                config_entry=tado, device_id=valve.id)
    ent_reg.async_get_or_create("sensor", "weather_like", "station_bat", suggested_object_id="station_battery",
                                config_entry=weather, device_id=station.id)
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(18.0))
    hass.states.async_set("binary_sensor.valve_battery", "on", {"device_class": "battery", "friendly_name": "Valve"})
    hass.states.async_set("sensor.station_battery", "1", {"device_class": "battery", "unit_of_measurement": "%"})
    hass.states.async_set("sensor.picked_battery", "64", {"device_class": "battery", "unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": area.id, "climate_entity": "climate.bedroom",
                      "battery_entities": ["sensor.picked_battery"]},
                subentry_type=SUBENTRY_ROOM, title="Bedroom", unique_id="bedroom",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    bats = entry_payload(hass, entry)["rooms"][0]["batteries"]
    by_id = {b["entity_id"]: b for b in bats}
    # the weather station in the same room is not heating equipment
    assert set(by_id) == {"binary_sensor.valve_battery", "sensor.picked_battery"}
    assert by_id["binary_sensor.valve_battery"]["low"] and not by_id["sensor.picked_battery"]["low"]
    assert bats[0]["entity_id"] == "binary_sensor.valve_battery"  # low ones first


async def test_average_of_all_heads_and_sensors(hass: HomeAssistant, freezer) -> None:
    """Two radiator heads in the area + two room sensors, one stuck: average of the trusted ones (SYNTHETIC)."""
    from homeassistant.helpers import area_registry as ar

    area = ar.async_get(hass).async_create("Living")
    ent_reg = er.async_get(hass)
    head2 = ent_reg.async_get_or_create("climate", "test", "head2", suggested_object_id="living_head_2")
    ent_reg.async_update_entity(head2.entity_id, area_id=area.id)
    hass.states.async_set("climate.living", "heat", climate_attrs(20.0, current=18.0))
    hass.states.async_set("climate.living_head_2", "heat", climate_attrs(20.0, current=19.0))
    hass.states.async_set("sensor.living_a", "20.0")
    hass.states.async_set("sensor.living_b", "25.0")
    async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": area.id, "climate_entity": "climate.living",
                      "temperature_sensor": "sensor.living_a",
                      "extra_temperature_sensors": ["sensor.living_b"]},
                subentry_type=SUBENTRY_ROOM, title="Living", unique_id="living",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    sub = next(iter(entry.subentries))
    rc = control.rooms[sub]
    assert control._area_climates(rc) == ["climate.living_head_2"]

    inp = control.build_input(sub, rc, None)
    # (18 + 19 + 20 + 25) / 4
    assert inp.current_temperature == 20.5
    assert control.state.room(sub).reading["basis"] == "average"

    # sensor b stuck for 7 hours: left out; the others keep their fresh values
    freezer.tick(timedelta(hours=7))
    for eid, attrs in (("climate.living", climate_attrs(20.0, current=18.1)),
                       ("climate.living_head_2", climate_attrs(20.0, current=19.1))):
        hass.states.async_set(eid, "heat", attrs)
    hass.states.async_set("sensor.living_a", "20.1")
    inp = control.build_input(sub, rc, None)
    assert inp.current_temperature == round((18.1 + 19.1 + 20.1) / 3, 2)
    parts = {p["entity_id"]: p for p in control.state.room(sub).reading["parts"]}
    assert parts["sensor.living_b"]["trusted"] is False and inp.room_sensor_ok

    # average off: only the room's own thermostat
    control.state.room(sub).compensate = False
    assert control.build_input(sub, rc, None).current_temperature == 18.1


@pytest.fixture
def dhw_enabled(monkeypatch):
    """Automatic hot water is disabled by default (audit HO-A-041); these tests keep its logic covered."""
    monkeypatch.setattr("custom_components.heating_optimizer.control.DHW_CONTROL_ENABLED", True)


async def test_hot_water_is_never_switched_while_disabled_and_is_restored(hass: HomeAssistant, freezer) -> None:
    """Audit HO-A-041: by default nothing is switched; hot water left off earlier comes back (SYNTHETIC)."""
    freezer.move_to("2026-12-01 22:30:00+00:00")  # 23:30 in Amsterdam: inside the off window
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    entry, _calls, _ids, _sub = await setup(hass)
    control = entry.runtime_data.control
    hass.states.async_set("water_heater.dhw", "auto", {"operation_list": ["auto", "heat", "off"]})
    modes = async_mock_service(hass, "water_heater", "set_operation_mode")
    await control.store.async_set_boiler(
        {"dhw_entity": "water_heater.dhw", "dhw_off_start": "23:00", "dhw_off_end": "07:00", "dhw_away_off": True}
    )
    control.set_mode("active")
    await control.async_evaluate()
    assert modes == [] and control.dhw_status()["disabled"] and not control.dhw_status()["want_off"]
    # left off by an earlier version: switched back, even with control off
    control.store.data["dhw_prev"] = "auto"
    hass.states.async_set("water_heater.dhw", "off", {"operation_list": ["auto", "heat", "off"]})
    control.set_mode("off")
    await control.async_evaluate()
    assert modes[-1].data == {"entity_id": "water_heater.dhw", "operation_mode": "auto"}
    assert control.store.data["dhw_prev"] is None


@pytest.mark.usefixtures("dhw_enabled")
async def test_hot_water_schedule(hass: HomeAssistant, freezer) -> None:
    """Hot water off from bedtime to wake-up, back to the previous mode after (SYNTHETIC)."""
    freezer.move_to("2026-12-01 22:30:00+00:00")  # 23:30 in Amsterdam
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    entry, _calls, _ids, _sub = await setup(hass)
    control = entry.runtime_data.control
    hass.states.async_set("water_heater.dhw", "auto", {"operation_list": ["auto", "heat", "off"]})
    hass.states.async_set("input_datetime.bed", "23:00:00")
    modes = async_mock_service(hass, "water_heater", "set_operation_mode")
    await control.store.async_set_boiler(
        {"dhw_entity": "water_heater.dhw", "dhw_off_start": "input_datetime.bed", "dhw_off_end": "07:00"}
    )
    control.set_mode("active")
    await control.async_evaluate()
    assert modes[-1].data == {"entity_id": "water_heater.dhw", "operation_mode": "off"}
    assert control.dhw_status()["want_off"] and control.store.data["dhw_prev"] == "auto"
    hass.states.async_set("water_heater.dhw", "off")

    # switched on by hand during the night: respected
    hass.states.async_set("water_heater.dhw", "heat")
    await control.async_evaluate()
    assert len(modes) == 1 and control.dhw_status()["override"]

    # morning: back to what it was before (auto), override cleared
    hass.states.async_set("water_heater.dhw", "off")
    freezer.move_to("2026-12-02 06:05:00+00:00")  # 07:05
    await control.async_evaluate()
    assert modes[-1].data["operation_mode"] == "auto"
    assert control.store.data["dhw_prev"] is None and not control.dhw_status()["override"]


@pytest.mark.usefixtures("dhw_enabled")
async def test_smart_hot_water_and_linked_room(hass: HomeAssistant, freezer) -> None:
    """Learned habits switch hot water off in quiet hours; a linked room in comfort keeps it on (SYNTHETIC)."""
    from unittest.mock import patch

    from custom_components.heating_optimizer.heating_core.analytics.boiler import HotWaterProfile

    freezer.move_to("2026-12-01 13:00:00+00:00")  # Tuesday 14:00 in Amsterdam
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    entry, _calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    hass.states.async_set("water_heater.dhw", "auto", {"operation_list": ["auto", "heat", "off"]})
    hass.states.async_set("sensor.water", "1.0", {"unit_of_measurement": "m³"})
    modes = async_mock_service(hass, "water_heater", "set_operation_mode")
    profile = HotWaterProfile(days=14, share={(1, 7): 1.0})  # only Tuesday 07:00
    await control.store.async_set_boiler(
        {"dhw_entity": "water_heater.dhw", "water_entity": "sensor.water", "dhw_smart": True}
    )
    control.set_mode("active")
    # the bedroom is in comfort (schedule on): not linked yet -> learned habits decide
    with patch.object(type(control), "_dhw_learn", return_value=profile):
        await control.async_evaluate()
    st = control.dhw_status()
    assert st["learned_need"] is False and st["want_off"] and st["learned_hours"][1] == [7]
    assert modes[-1].data["operation_mode"] == "off"
    hass.states.async_set("water_heater.dhw", "off")

    # link the bedroom: it is in comfort, so hot water must be available
    await control.store.async_set_boiler(
        {"dhw_entity": "water_heater.dhw", "water_entity": "sensor.water", "dhw_smart": True, "dhw_rooms": [sub]}
    )
    await control.async_evaluate()
    st = control.dhw_status()
    assert st["room_need"] == ["Bedroom"] and not st["want_off"]
    assert modes[-1].data["operation_mode"] == "auto"


@pytest.mark.usefixtures("dhw_enabled")
async def test_too_little_data_keeps_hot_water_on(hass: HomeAssistant) -> None:
    from unittest.mock import patch

    from custom_components.heating_optimizer.heating_core.analytics.boiler import HotWaterProfile

    entry, _calls, _ids, _sub = await setup(hass)
    control = entry.runtime_data.control
    hass.states.async_set("water_heater.dhw", "auto", {"operation_list": ["auto", "heat", "off"]})
    modes = async_mock_service(hass, "water_heater", "set_operation_mode")
    await control.store.async_set_boiler(
        {"dhw_entity": "water_heater.dhw", "water_entity": "sensor.water", "dhw_smart": True}
    )
    control.set_mode("active")
    with patch.object(type(control), "_dhw_learn", return_value=HotWaterProfile(days=3)):
        await control.async_evaluate()
    assert control.dhw_status()["learned_need"] is None and not control.dhw_status()["want_off"]
    assert modes == []


async def test_bypass_room_too_warm_is_reported(hass: HomeAssistant) -> None:
    """A room with a radiator without thermostat head, 3 °C above its target (SYNTHETIC)."""
    from dataclasses import replace

    entry, _calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.rooms[sub] = replace(control.rooms[sub], uncontrolled_radiator=True)
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0, current=23.0))
    control.state.room(sub).comfort = 20.0
    control.state.room(sub).compensate = False
    await control.async_evaluate()
    assert control.state.bypass_hot == ["Bedroom"]
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0, current=20.5))
    await control.async_evaluate()
    assert control.state.bypass_hot == []


async def test_thermostat_switched_off_while_away_resumes_when_home(hass: HomeAssistant) -> None:
    """A 'leaving home' automation turns the thermostat off; coming home must bring it back (SYNTHETIC)."""
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    hass.states.async_set("person.me", "home")
    control.away_persons = ["person.me"]
    control.state.mode = "active"
    await control.async_evaluate()
    assert len(calls) == 1
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0), context=calls[0].context)
    await hass.async_block_till_done()

    # leaving: another automation switches the thermostat off
    age_last_write(control, sub)
    hass.states.async_set("person.me", "not_home")
    off = {**climate_attrs(5.0), "hvac_action": "off"}
    hass.states.async_set("climate.bedroom", "off", off, context=Context())
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.pause_reason == "manual_change" and room.pause_while_away

    # home again: the pause ends and the room gets its temperature back
    hass.states.async_set("person.me", "home")
    room.last_command_at = None
    await control.async_evaluate()
    assert room.paused_until is None
    assert calls[-1].data["temperature"] == 20.0


@pytest.mark.usefixtures("dhw_enabled")
async def test_hot_water_learning_from_recorder_statistics(hass: HomeAssistant) -> None:
    """Hourly statistics (m³ and W) become a weekday/hour profile; failures never stop control (SYNTHETIC)."""
    from datetime import datetime
    from unittest.mock import patch

    await hass.config.async_set_time_zone("UTC")
    entry, _calls, _ids, _sub = await setup(hass)
    control = entry.runtime_data.control
    hass.states.async_set("sensor.water", "12.0", {"unit_of_measurement": "m³"})
    start = datetime(2026, 11, 2, 7, tzinfo=dt_util.UTC)  # a Monday 07:00
    water_rows, power_rows = [], []
    for day in range(14):
        for hour in range(24):
            t = (start + timedelta(days=day, hours=hour - 7)).timestamp()
            shower = hour == 7
            water_rows.append({"start": t, "change": 0.04 if shower else 0.0})
            power_rows.append({"start": t, "mean": 60.0 if shower else 2.0})
    stats = {"sensor.water": water_rows, "sensor.cv": power_rows}
    cfg = {"water_entity": "sensor.water", "power_entity": "sensor.cv", "dhw_smart": True}
    with patch("homeassistant.components.recorder.statistics.statistics_during_period", return_value=stats):
        profile = await control._dhw_learn(cfg, dt_util.utcnow())
    assert profile.days == 14 and profile.share[(0, 7)] == 1.0

    await control.store.async_set_boiler(cfg)
    with patch.object(type(control), "_dhw_learn", side_effect=RuntimeError("recorder busy")):
        await control._dhw_refresh_profile(dt_util.utcnow())  # logged, not raised
    assert control._dhw_profile is None


async def test_several_presence_sensors_any_one_keeps_the_room_occupied(hass: HomeAssistant, freezer) -> None:
    """Desk sensor sees you, door sensor does not: the room stays occupied (SYNTHETIC)."""
    freezer.move_to("2026-11-30 11:00:00+00:00")
    hass.states.async_set("climate.office", "heat", climate_attrs(16.0))
    hass.states.async_set("binary_sensor.office_desk", "off", {"device_class": "occupancy"})
    hass.states.async_set("binary_sensor.office_door", "off", {"device_class": "motion"})
    async_mock_service(hass, "climate", "set_temperature")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "office", "climate_entity": "climate.office",
                      "presence_sensor": ["binary_sensor.office_desk", "binary_sensor.office_door"]},
                subentry_type=SUBENTRY_ROOM, title="Office", unique_id="office",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    sub = next(iter(entry.subentries))
    rc, room = control.rooms[sub], control.state.room(sub)
    assert rc.presence == ["binary_sensor.office_desk", "binary_sensor.office_door"]
    room.presence_delay_min, room.absence_delay_min = 5, 30

    hass.states.async_set("binary_sensor.office_door", "on")
    control.occupied(rc, room, dt_util.utcnow())
    freezer.tick(timedelta(minutes=6))
    hass.states.async_set("binary_sensor.office_door", "off")  # door sensor loses you
    hass.states.async_set("binary_sensor.office_desk", "on")  # desk sensor sees you
    assert control.occupied(rc, room, dt_util.utcnow()) is True
    # the next 40 minutes the desk sensor keeps seeing you (control checks every minute)
    for _ in range(40):
        freezer.tick(timedelta(minutes=1))
        assert control.occupied(rc, room, dt_util.utcnow()) is True
    # both off for longer than the absence delay: empty
    hass.states.async_set("binary_sensor.office_desk", "off")
    control.occupied(rc, room, dt_util.utcnow())
    freezer.tick(timedelta(minutes=31))
    assert control.occupied(rc, room, dt_util.utcnow()) is False


async def test_summer_switch_uses_the_learned_limit_only_when_fit_for_control(hass: HomeAssistant) -> None:
    from types import SimpleNamespace

    from custom_components.heating_optimizer.heating_core.models.results import Value

    entry, _calls, _ids, _sub = await setup(hass)
    control = entry.runtime_data.control
    coordinator = entry.runtime_data.coordinator
    limit = Value(13.0, "°C", "calculated", "medium")
    # 3-day mean 15 °C: summer with a trusted limit of 13 (13 + 1), heating with the fixed band (below 15.5 middle)
    coordinator.data = SimpleNamespace(outdoor_mean_72h=Value(15.0, "°C", "calculated", "high"), heating_limit=limit,
                                       heating_limit_details={"fitness": "control"})
    control.state.season_active = None
    assert control.season == "summer"
    coordinator.data.heating_limit_details = {"fitness": "informative"}
    control.state.season_active = None
    assert control.season == "heating"


# ------------------------------------------------------------------ safety and fallback (SYNTHETIC)


async def test_switching_control_off_gives_thermostats_back_to_their_schedule(hass: HomeAssistant) -> None:
    entry, calls, ids, sub = await setup(hass)
    modes = async_mock_service(hass, "climate", "set_hvac_mode")
    control = entry.runtime_data.control
    select = ids[f"{entry.entry_id}_control_mode"]
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "active"}, blocking=True)
    assert calls  # it steered the thermostat
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "off"}, blocking=True)
    assert modes[-1].data == {"entity_id": "climate.bedroom", "hvac_mode": "auto"}
    assert control.state.log[0]["action"] == "hand_back" and control.state.log[0]["reason"] == "control_off"
    # from shadow to off: it never steered, so it does not touch the thermostat
    n = len(modes)
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "shadow"}, blocking=True)
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "off"}, blocking=True)
    assert len(modes) == n


async def test_removing_the_integration_hands_back_and_a_failing_thermostat_does_not_stop_it(hass: HomeAssistant) -> None:
    from homeassistant.core import ServiceCall

    entry, _calls, _ids, _sub = await setup(hass)
    control = entry.runtime_data.control
    control.set_mode("active")

    def broken(call: ServiceCall) -> None:
        raise RuntimeError("cloud unreachable")

    hass.services.async_register("climate", "set_hvac_mode", broken)
    assert await control.async_hand_back("removed") == []  # logged, not raised
    assert await hass.config_entries.async_remove(entry.entry_id)


async def test_failed_command_does_not_stop_the_loop_and_unavailable_thermostat_recovers(hass: HomeAssistant) -> None:
    from homeassistant.core import ServiceCall

    entry, _calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"

    def broken(call: ServiceCall) -> None:
        raise RuntimeError("API limit reached")

    hass.services.async_register("climate", "set_temperature", broken)
    await control.async_evaluate()  # must not raise
    assert control.state.log[0]["action"] == "error"
    # the thermostat drops out (cloud down): no command, no crash
    calls = async_mock_service(hass, "climate", "set_temperature")
    hass.states.async_set("climate.bedroom", "unavailable", {})
    control.state.room(sub).last_command_at = None
    await control.async_evaluate()
    assert control.state.room(sub).decision.reason == "thermostat_unavailable" and calls == []
    # back online: control resumes on its own
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0))
    await control.async_evaluate()
    assert calls and control.state.room(sub).decision.reason == "comfort"


async def test_radiator_without_effect_never_below_the_safe_floor(hass: HomeAssistant, freezer) -> None:
    """Audit HO-A-040: the no-effect pause respects the mould-safe temperature (SYNTHETIC)."""
    from dataclasses import replace as _replace

    hass.states.async_set("sensor.office_demand", "100", {"unit_of_measurement": "%"})
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.rooms[sub].heat_demand = "sensor.office_demand"
    original = control.build_input
    control.build_input = lambda *a, **k: _replace(original(*a, **k), safe_floor=15.0)
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0, current=15.4))
    control.set_mode("active")

    async def tick(minutes: float) -> None:
        freezer.tick(timedelta(minutes=minutes))
        hass.states.async_set(
            "schedule.bedroom", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=8)).isoformat()}
        )
        await control.async_evaluate()

    await tick(0)
    for _ in range(18):
        await tick(10)
    room = control.state.room(sub)
    assert room.decision.reason == "no_effect"
    assert calls[-1].data["temperature"] == 15.0  # not 14.0: the safe floor wins
    # colder than the safe floor: keep asking heat, the diagnosis may be wrong
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(20.0, current=14.8))
    await tick(10)
    assert room.decision.reason != "no_effect"

async def follow(hass: HomeAssistant, calls, current: float = 16.0) -> None:
    """The simulated thermostat takes over the last command, as a real one does."""
    if calls:
        hass.states.async_set(
            "climate.bedroom", "heat", climate_attrs(calls[-1].data["temperature"], current), context=calls[-1].context
        )
        await hass.async_block_till_done()


async def test_everyday_reason_flip_waits_for_the_minimum_interval(hass: HomeAssistant, freezer) -> None:
    """eco -> preheat -> eco within the minimum interval: only the first acts at once.

    Each change used to be 'urgent' and skipped the interval, so a decision on
    the edge sent a new setpoint every few minutes (a boiler start each time).
    """
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))  # past the start-up hold
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(16.0, current=15.0))

    async def evaluate() -> None:
        await control.async_evaluate()
        await follow(hass, calls, current=15.0)

    def schedule(minutes: int) -> None:
        hass.states.async_set(
            "schedule.bedroom", "off", {"next_event": (dt_util.utcnow() + timedelta(minutes=minutes)).isoformat()}
        )

    schedule(240)
    await evaluate()
    room = control.state.room(sub)
    assert room.decision.reason == "eco"
    sent = len(calls)
    freezer.tick(timedelta(minutes=20))
    schedule(30)  # block moved closer: preheat, the first change acts at once
    await evaluate()
    assert room.decision.reason == "preheat" and len(calls) == sent + 1
    freezer.tick(timedelta(minutes=3))
    schedule(240)  # and away again three minutes later: waits
    await evaluate()
    assert room.decision.reason == "eco" and len(calls) == sent + 1
    freezer.tick(timedelta(minutes=13))
    schedule(240)
    await evaluate()
    assert len(calls) == sent + 2 and calls[-1].data["temperature"] == room.decision.command


async def test_window_still_acts_at_once_after_an_everyday_change(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    sent = len(calls)
    hass.states.async_set("binary_sensor.bedroom_window", "on", {"device_class": "window"})
    freezer.tick(timedelta(minutes=3))
    await control.async_evaluate()
    assert control.state.room(sub).decision.reason == "window_open" and len(calls) == sent + 1


async def test_evaluations_never_overlap(hass: HomeAssistant, freezer) -> None:
    """A slow (cloud) thermostat: a change during a command waits for it.

    Before, every sensor update started its own run; a run that started
    while a command was on its way sent a second, different command along
    with it, and the thermostat could apply them in the wrong order.
    """
    import asyncio

    entry, _calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    running, overlaps, seen = 0, 0, []

    async def slow(call):
        nonlocal running, overlaps
        running += 1
        overlaps += running > 1
        seen.append(call.data["temperature"])
        if len(seen) == 1:
            # While this command is on its way, a window opens (long enough).
            hass.states.async_set("binary_sensor.bedroom_window", "on", {"device_class": "window"})
            freezer.tick(timedelta(minutes=5))
            hass.async_create_task(control.async_evaluate())
        for _ in range(50):  # the loop clock is frozen: yield instead of sleeping
            await asyncio.sleep(0)
        hass.states.async_set("climate.bedroom", "heat", climate_attrs(call.data["temperature"]), context=call.context)
        running -= 1

    hass.services.async_register("climate", "set_temperature", slow)
    # The thermostat is at neither target, so both decisions need a command.
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(18.0))
    await hass.async_block_till_done()
    await control.async_evaluate()
    await hass.async_block_till_done()
    assert overlaps == 0
    assert seen == [20.0, 16.0] and control.state.room(sub).decision.reason == "window_open"


async def test_late_report_of_an_own_command_is_not_a_manual_change(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    assert calls[-1].data["temperature"] == 20.0
    room = control.state.room(sub)
    room.recent_commands.append((17.0, dt_util.utcnow()))  # an earlier command of ours, still in flight
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(17.0), context=Context())
    await hass.async_block_till_done()
    assert room.pause_reason is None and room.paused_until is None


async def test_set_by_hand_in_the_panel_holds_until_the_next_schedule_change(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    sent = len(calls)

    value = await control.async_override(sub, 21.3)
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert value == 21.5 and calls[-1].data["temperature"] == 21.5 and len(calls) == sent + 1
    assert room.pause_reason == "override" and room.override == 21.5
    nxt = control.comfort_info(control.rooms[sub])["next"]
    assert room.paused_until == nxt  # until the next schedule change
    await follow(hass, calls)
    assert room.pause_reason == "override"  # our own command is no manual change

    # the program does not undo it while it holds
    freezer.tick(timedelta(minutes=30))
    await control.async_evaluate()
    assert calls[-1].data["temperature"] == 21.5

    # "resume" goes back to the program at once, without waiting for the minimum interval
    await control.async_override(sub, 21.0)
    await follow(hass, calls)
    assert calls[-1].data["temperature"] == 21.0
    control.resume(sub)
    await hass.async_block_till_done()
    assert room.override is None and room.paused_until is None
    assert calls[-1].data["temperature"] == 20.0


async def test_set_by_hand_with_control_off_just_sets_the_thermostat(hass: HomeAssistant) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    assert control.state.mode == "off"
    await control.async_override(sub, 18.0)
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert calls[-1].data["temperature"] == 18.0 and room.paused_until is None


async def test_override_via_websocket(hass: HomeAssistant, hass_ws_client) -> None:
    entry, calls, _ids, sub = await setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "heating_optimizer/override", "room_id": sub, "temperature": 19})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["temperature"] == 19.0 and calls[-1].data["temperature"] == 19.0
    hass.states.async_set("climate.bedroom", "unavailable", {})
    await client.send_json({"id": 2, "type": "heating_optimizer/override", "room_id": sub, "temperature": 19})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "thermostat_unavailable"
    await client.send_json({"id": 3, "type": "heating_optimizer/override", "room_id": "nope", "temperature": 19})
    assert (await client.receive_json())["error"]["code"] == "not_found"


async def _window(hass, control, freezer, state: str, minutes: float) -> None:
    hass.states.async_set("binary_sensor.bedroom_window", state, {"device_class": "window"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=minutes))
    await control.async_evaluate()
    await hass.async_block_till_done()


async def test_open_window_turns_a_hand_set_value_down_and_closing_restores_it(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    await control.async_override(sub, 21.0)
    await follow(hass, calls)
    room = control.state.room(sub)

    # a door open shorter than the delay changes nothing
    await _window(hass, control, freezer, "on", 1)
    assert calls[-1].data["temperature"] == 21.0
    # open longer than the delay: heating down, the hand value is kept for later
    await _window(hass, control, freezer, "on", 2)
    assert calls[-1].data["temperature"] == 16.0 and room.decision.reason == "window_open"
    assert room.pause_reason == "override" and room.override == 21.0
    await follow(hass, calls)
    # closed: back to the hand value at once
    await _window(hass, control, freezer, "off", 0)
    assert calls[-1].data["temperature"] == 21.0 and room.pause_reason == "override"


async def test_window_closed_after_the_hand_value_ended_goes_back_to_the_program(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    await control.async_override(sub, 22.0)
    await follow(hass, calls)
    room = control.state.room(sub)
    await _window(hass, control, freezer, "on", 3)
    assert calls[-1].data["temperature"] == 16.0
    await follow(hass, calls)
    # the hold ends while the window is open (next schedule change passed)
    room.paused_until = dt_util.utcnow() - timedelta(minutes=1)
    await _window(hass, control, freezer, "off", 0)
    assert room.paused_until is None and room.override is None
    assert calls[-1].data["temperature"] == 20.0 and room.decision.reason == "comfort"


async def test_value_set_in_the_thermostat_app_is_restored_after_an_open_door(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    freezer.tick(timedelta(minutes=3))  # not right after our own write
    hass.states.async_set("climate.bedroom", "heat", climate_attrs(22.0), context=Context())  # Tado app
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.pause_reason == "manual_change" and room.hold_command == 22.0
    sent = len(calls)
    await control.async_evaluate()
    assert len(calls) == sent  # already at the hand value: nothing sent
    await _window(hass, control, freezer, "on", 3)
    assert calls[-1].data["temperature"] == 16.0
    await follow(hass, calls)
    await _window(hass, control, freezer, "off", 0)
    assert calls[-1].data["temperature"] == 22.0 and room.pause_reason == "manual_change"


async def test_hand_held_thermostat_switched_off_gets_its_safety_limit(hass: HomeAssistant, freezer) -> None:
    """Switched off by hand is below the safety limit: only the room mode "off" may do that."""
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    await control.async_override(sub, 21.0)
    await follow(hass, calls)
    sent = len(calls)
    freezer.tick(timedelta(minutes=3))
    hass.states.async_set("climate.bedroom", "off", climate_attrs(21.0))
    await _window(hass, control, freezer, "on", 3)
    await _window(hass, control, freezer, "off", 0)
    assert len(calls) == sent + 1
    assert calls[-1].data == {"entity_id": "climate.bedroom", "temperature": 12.0, "hvac_mode": "heat"}


async def test_hand_value_is_not_repeated_while_a_cloud_thermostat_reports_late(hass: HomeAssistant, freezer) -> None:
    entry, calls, _ids, sub = await setup(hass)
    control = entry.runtime_data.control
    control.state.mode = "active"
    freezer.tick(timedelta(minutes=16))
    await control.async_evaluate()
    await follow(hass, calls)
    await control.async_override(sub, 21.0)
    sent = len(calls)
    for _ in range(5):  # sensor updates while the thermostat still shows the old value
        freezer.tick(timedelta(minutes=1))
        await control.async_evaluate()
    assert len(calls) == sent
