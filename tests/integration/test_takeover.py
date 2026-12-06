"""Full takeover of tado: timers, room modes, safety limit, manual changes. All data SYNTHETIC."""

import os
from datetime import timedelta
from types import SimpleNamespace

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
    mock_restore_cache,
)

from custom_components.heating_optimizer.const import CONTROL_CSV, DOMAIN, EXPORT_DIR, SUBENTRY_ROOM


def attrs(setpoint, current=16.0, step=0.5):
    return {
        "temperature": setpoint,
        "current_temperature": current,
        "hvac_modes": ["off", "auto", "heat"],
        "hvac_action": "idle",
        "target_temp_step": step,
        "min_temp": 5,
        "max_temp": 25,
    }


async def setup(hass: HomeAssistant, *, tado: bool = True, options: dict | None = None):
    """One room (Slaapkamer) on a tado valve that follows its schedule (15 °C)."""
    if tado:
        er.async_get(hass).async_get_or_create("climate", "tado", "valve-1", suggested_object_id="slaapkamer")
    hass.states.async_set("climate.slaapkamer", "auto", attrs(15.0))
    hass.states.async_set(
        "schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()}
    )
    timers = async_mock_service(hass, "tado", "set_climate_timer")
    temps = async_mock_service(hass, "climate", "set_temperature")
    modes = async_mock_service(hass, "climate", "set_hvac_mode")
    notes = async_mock_service(hass, "notify", "phone")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        options={"notify_service": "phone", **(options or {})},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "slaapkamer", "climate_entity": "climate.slaapkamer", "schedule_entity": "schedule.slaapkamer"},
                subentry_type=SUBENTRY_ROOM,
                title="Slaapkamer",
                unique_id="slaapkamer",
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ids = {e.unique_id: e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    sub = next(iter(entry.subentries))
    control = entry.runtime_data.control
    calls = SimpleNamespace(timers=timers, temps=temps, modes=modes, notes=notes)
    return entry, control, ids, sub, calls


def with_safe_temperature(control, value: float) -> None:
    """The analysis found this lowest safe room temperature (mould)."""
    safe = SimpleNamespace(value=value, is_known=True, confidence=SimpleNamespace(value="medium"))
    profile = SimpleNamespace(min_safe_temperature=safe, quality=None)
    control._profile = lambda room_id: profile
    coordinator = control.entry.runtime_data.coordinator
    if coordinator.data is None:
        coordinator.data = SimpleNamespace(rooms=[])  # "an analysis is in"


def tado_reports(hass, state: str, setpoint, context=None, current=16.0) -> None:
    hass.states.async_set("climate.slaapkamer", state, attrs(setpoint, current), context=context)


# ------------------------------------------------------------------ writing with a timer


async def test_tado_gets_an_overlay_with_a_timer_and_it_is_refreshed(hass: HomeAssistant, freezer) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 13.5)  # limit 14.0
    control.set_mode("active")
    await control.async_evaluate()
    # comfort 20 °C with a timer of 180 minutes, never an endless overlay
    assert calls.timers[-1].data == {"entity_id": "climate.slaapkamer", "temperature": 20.0, "time_period": "03:00:00"}
    assert calls.temps == []
    room = control.state.room(sub)
    assert room.limit == 14.0 and room.overlay_until is not None
    tado_reports(hass, "heat", 20.0)
    await hass.async_block_till_done()

    # still more than 60 minutes left and the right value: nothing is written
    freezer.tick(timedelta(minutes=100))
    hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()})
    await control.async_evaluate()
    assert len(calls.timers) == 1
    # less than 60 minutes left: refreshed with the same value
    freezer.tick(timedelta(minutes=25))
    hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()})
    await control.async_evaluate()
    assert len(calls.timers) == 2 and calls.timers[-1].data["temperature"] == 20.0
    assert control.state.writes_today == 2
    assert hass.states.get(ids[f"{entry.entry_id}_writes_today"]).state == "2"
    assert not any(e["action"] == "paused" for e in control.state.log)


async def test_own_timer_running_out_is_not_a_manual_change(hass: HomeAssistant, freezer) -> None:
    entry, control, _ids, sub, calls = await setup(hass)
    control.set_mode("active")
    await control.async_evaluate()
    tado_reports(hass, "heat", 20.0)
    await hass.async_block_till_done()
    # HA was busy: our timer ran out, tado falls back to its schedule
    freezer.tick(timedelta(minutes=181))
    hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=3)).isoformat()})
    tado_reports(hass, "auto", 15.0)
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.paused_until is None
    assert calls.timers[-1].data["temperature"] == 20.0 and len(calls.timers) == 2


async def test_switching_control_off_lets_tado_timers_run_out(hass: HomeAssistant) -> None:
    """Dead man's switch: no hand-back is needed, the timer returns the room to the tado schedule."""
    entry, control, ids, _sub, calls = await setup(hass)
    select = ids[f"{entry.entry_id}_control_mode"]
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "active"}, blocking=True)
    assert calls.timers
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "off"}, blocking=True)
    assert calls.modes == []  # nothing is written; the timer ends by itself


# ------------------------------------------------------------------ room modes


async def test_eco_below_the_limit_writes_the_limit(hass: HomeAssistant) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 15.0)  # limit 15.5
    room = control.state.room(sub)
    room.eco = 15.0
    hass.states.async_set("schedule.slaapkamer", "off", {"next_event": (dt_util.utcnow() + timedelta(hours=10)).isoformat()})
    control.set_mode("active")
    await control.async_evaluate()
    assert calls.timers[-1].data["temperature"] == 15.5
    assert hass.states.get(ids[f"{entry.entry_id}_{sub}_safety_limit"]).state == "15.5"
    assert hass.states.get(ids[f"{entry.entry_id}_{sub}_room_mode"]).state == "eco"


async def test_room_off_and_back_to_monitor(hass: HomeAssistant) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    select = ids[f"{entry.entry_id}_{sub}_room_mode"]
    control.set_mode("active")
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "off"}, blocking=True)
    await hass.async_block_till_done()
    # off: once, with the thermostat's own (endless) overlay, and a confirmation
    assert calls.modes[-1].data == {"entity_id": "climate.slaapkamer", "hvac_mode": "off"}
    assert any("Uit" in n.data["title"] or "off" in n.data["title"] for n in calls.notes)
    tado_reports(hass, "off", None)
    await hass.async_block_till_done()
    n = len(calls.modes)
    await control.async_evaluate()
    assert len(calls.modes) == n  # not written again

    # back to monitor: the endless overlay goes first, then a timer, in one cycle
    timers = len(calls.timers)
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "monitor"}, blocking=True)
    await hass.async_block_till_done()
    assert calls.modes[-1].data["hvac_mode"] == "auto"
    assert len(calls.timers) == timers + 1
    assert calls.timers[-1].data["temperature"] == 12.0 and calls.timers[-1].data["time_period"] == "03:00:00"


@pytest.mark.default_room_mode
async def test_a_new_room_starts_on_monitor(hass: HomeAssistant) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    assert control.state.room(sub).mode == "monitor"
    control.set_mode("active")
    await control.async_evaluate()
    assert calls.timers[-1].data["temperature"] == 12.0


@pytest.mark.default_room_mode
@pytest.mark.parametrize(("old", "expected"), [("on", "auto"), ("off", "monitor")])
async def test_the_old_room_switch_is_migrated(hass: HomeAssistant, old: str, expected: str) -> None:
    reg = er.async_get(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "slaapkamer", "climate_entity": "climate.slaapkamer"},
                subentry_type=SUBENTRY_ROOM, title="Slaapkamer", unique_id="slaapkamer",
            )
        ],
    )
    entry.add_to_hass(hass)
    sub = next(iter(entry.subentries))
    old_switch = reg.async_get_or_create(
        "switch", DOMAIN, f"{entry.entry_id}_{sub}_control_enabled", suggested_object_id="slaapkamer_automatische_regeling"
    )
    mock_restore_cache(hass, [State(old_switch.entity_id, old)])
    hass.states.async_set("climate.slaapkamer", "auto", attrs(15.0))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.control.state.room(sub).mode == expected
    assert reg.async_get(old_switch.entity_id) is None


@pytest.mark.default_room_mode
@pytest.mark.parametrize(("file", "expected"), [("off", "monitor"), ("on", "auto"), ("broken", "auto")])
async def test_switch_migration_without_the_restore_cache_attribute(
    hass: HomeAssistant, monkeypatch, file: str, expected: str
) -> None:
    """HA 2026.12 has no ``RestoreStateData.last_states``: read the stored file, never crash."""
    import json as _json
    from pathlib import Path

    from custom_components.heating_optimizer import select as select_mod

    monkeypatch.setattr(select_mod, "async_get_restore_data", lambda hass: SimpleNamespace())
    reg = er.async_get(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"heat_source": "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={"area_id": "slaapkamer", "climate_entity": "climate.slaapkamer"},
                subentry_type=SUBENTRY_ROOM, title="Slaapkamer", unique_id="slaapkamer",
            )
        ],
    )
    entry.add_to_hass(hass)
    sub = next(iter(entry.subentries))
    old_switch = reg.async_get_or_create(
        "switch", DOMAIN, f"{entry.entry_id}_{sub}_control_enabled", suggested_object_id="slaapkamer_automatische_regeling"
    )
    path = Path(hass.config.path(".storage", "core.restore_state"))

    def write() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "{not json" if file == "broken" else _json.dumps(
            {"version": 1, "data": [{"state": {"entity_id": old_switch.entity_id, "state": file}, "last_seen": "x"}]}
        )
        path.write_text(text, "utf-8")

    await hass.async_add_executor_job(write)
    hass.states.async_set("climate.slaapkamer", "auto", attrs(15.0))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.control.state.room(sub).mode == expected
    assert reg.async_get(old_switch.entity_id) is None
    # the select exists and takes a choice
    select_id = next(
        e.entity_id for e in er.async_entries_for_config_entry(reg, entry.entry_id) if e.unique_id.endswith("room_mode")
    )
    await hass.services.async_call("select", "select_option", {"entity_id": select_id, "option": "comfort"}, blocking=True)
    assert hass.states.get(select_id).state == "comfort"
    await hass.async_add_executor_job(path.unlink)


# ------------------------------------------------------------------ safety limit


async def test_safety_limit_ratchet_survives_a_restart(hass: HomeAssistant) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 14.6)  # 15.1 -> 15.5
    await control.async_evaluate()
    assert control.state.room(sub).limit == 15.5
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    with_safe_temperature(control, 13.0)  # would be 13.5: a drop waits for 04:00
    await control.async_evaluate()
    room = control.state.room(sub)
    assert room.limit == 15.5 and room.ratchet.proposal == 13.5
    limit = hass.states.get(ids[f"{entry.entry_id}_{sub}_safety_limit"])
    assert limit.attributes["proposal_today"] == 13.5


async def test_limit_raise_ignores_the_minimum_interval(hass: HomeAssistant) -> None:
    entry, control, _ids, sub, calls = await setup(hass)
    room = control.state.room(sub)
    control.state.mode = "active"
    await control.async_set_room_option(sub, "monitor")
    assert calls.timers[-1].data["temperature"] == 12.0
    tado_reports(hass, "heat", 12.0)
    await hass.async_block_till_done()
    room.last_command_at -= timedelta(minutes=11)  # within the 15 minute interval, past the read-back
    with_safe_temperature(control, 13.5)
    await control.async_evaluate()
    assert calls.timers[-1].data["temperature"] == 14.0


# ------------------------------------------------------------------ manual changes


async def test_manual_change_is_respected_for_two_hours(hass: HomeAssistant, freezer) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    control.set_mode("active")
    await control.async_evaluate()
    tado_reports(hass, "heat", 20.0)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=5))
    hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=6)).isoformat()})
    n = len(calls.timers)
    # someone turns the valve to 18 °C in the tado app
    tado_reports(hass, "heat", 18.0, context=Context())
    await hass.async_block_till_done()
    room = control.state.room(sub)
    assert room.pause_reason == "manual_change"
    entry_log = next(e for e in control.state.log if e["action"] == "paused")
    assert entry_log["details"]["from"] == 20.0 and entry_log["details"]["to"] == 18.0
    resume = hass.states.get(ids[f"{entry.entry_id}_{sub}_resume_at"])
    assert abs((dt_util.parse_datetime(resume.state) - dt_util.utcnow()) - timedelta(minutes=120)) < timedelta(seconds=1)
    freezer.tick(timedelta(minutes=119))
    hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=6)).isoformat()})
    await control.async_evaluate()
    assert len(calls.timers) == n  # still respected
    freezer.tick(timedelta(minutes=2))
    hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=6)).isoformat()})
    await control.async_evaluate()
    assert room.paused_until is None and calls.timers[-1].data["temperature"] == 20.0
    assert any(e["action"] == "resumed" for e in control.state.log)


async def test_manual_change_below_the_limit_is_restored_at_once(hass: HomeAssistant, freezer) -> None:
    entry, control, ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 13.5)  # limit 14.0
    control.set_mode("active")
    await control.async_evaluate()
    tado_reports(hass, "heat", 20.0)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=5))
    tado_reports(hass, "heat", 12.0, context=Context())
    await hass.async_block_till_done()
    assert calls.timers[-1].data["temperature"] == 14.0
    assert control.state.room(sub).paused_until is not None
    assert any("veiligheidsgrens" in n.data["title"] or "safety limit" in n.data["title"] for n in calls.notes)
    # the resume button ends the pause at once
    await hass.services.async_call("button", "press", {"entity_id": ids[f"{entry.entry_id}_{sub}_resume"]}, blocking=True)
    await hass.async_block_till_done()
    assert control.state.room(sub).paused_until is None
    assert calls.timers[-1].data["temperature"] == 20.0


async def test_shadow_logs_changes_from_elsewhere_and_writes_the_csv(hass: HomeAssistant) -> None:
    entry, control, _ids, sub, calls = await setup(hass)
    control.set_mode("shadow")
    await control.async_evaluate()
    # another system puts the bedroom on 18 °C (the blocks of 1-5 December)
    tado_reports(hass, "heat", 18.0, context=Context())
    await hass.async_block_till_done()
    assert calls.timers == [] and calls.modes == []
    change = next(e for e in control.state.log if e["action"] == "external_change")
    assert change["details"]["from"] == 15.0 and change["details"]["to"] == 18.0
    assert any(e["action"] == "foreign_overlay" for e in control.state.log)
    path = hass.config.path(EXPORT_DIR, CONTROL_CSV)
    await hass.async_block_till_done()
    from pathlib import Path

    text = await hass.async_add_executor_job(Path(path).read_text, "utf-8")
    header, *rows = text.splitlines()
    assert header.startswith("time,room,mode,reason,limit") and rows
    assert "Slaapkamer" in rows[-1] and ",20.0," in rows[-1]  # what it would write
    await hass.async_add_executor_job(os.remove, path)


# ------------------------------------------------------------------ budget and read-back


async def test_budget_only_lets_limit_raises_through(hass: HomeAssistant) -> None:
    entry, control, _ids, sub, calls = await setup(hass)
    control.state.write_budget = 10
    control.state.writes_today = 8
    control.state.writes_day = dt_util.now().date()
    control.set_mode("active")
    await control.async_evaluate()
    assert calls.timers == []
    assert control.state.log[0]["reason"] == "budget"
    assert any("quotum" in n.data["title"] or "quota" in n.data["title"] for n in calls.notes)
    # a room below its safety limit still gets it
    await control.async_set_room_option(sub, "monitor")
    tado_reports(hass, "heat", 10.0)
    await hass.async_block_till_done()
    await control.async_evaluate()
    assert calls.timers and calls.timers[-1].data["temperature"] == 12.0


async def test_write_not_taken_over_is_retried_once_then_reported(hass: HomeAssistant, freezer) -> None:
    entry, control, _ids, sub, calls = await setup(hass)
    control.set_mode("active")
    await control.async_evaluate()
    assert len(calls.timers) == 1

    async def later(minutes: float) -> None:
        freezer.tick(timedelta(minutes=minutes))
        hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=6)).isoformat()})
        tado_reports(hass, "auto", 15.0)  # a fresh poll: tado still on its schedule
        await control.async_evaluate()

    await later(11)  # check, then one retry
    await later(1)
    assert len(calls.timers) == 2
    await later(11)
    await later(1)
    assert any(e["action"] == "write_failed" for e in control.state.log)
    assert any("mislukt" in n.data["title"] or "failed" in n.data["title"] for n in calls.notes)


async def test_read_back_waits_for_a_reading_after_the_write(hass: HomeAssistant, freezer) -> None:
    """tado reports irregularly (5 to 30 minutes): an older reading is no verdict."""
    entry, control, _ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 13.5)
    control.set_mode("active")
    await control.async_evaluate()
    assert len(calls.timers) == 1

    async def later(minutes: float, poll: str | None = None) -> None:
        freezer.tick(timedelta(minutes=minutes))
        hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=6)).isoformat()})
        if poll == "taken":
            tado_reports(hass, "heat", 20.0)
        await control.async_evaluate()

    await later(25)  # no poll since the write: still the old reading, no retry
    assert len(calls.timers) == 1 and control.state.room(sub).verify is not None
    await later(5, poll="taken")  # the poll comes: taken over
    assert control.state.room(sub).verify is None
    assert not any(e["action"] in ("write_failed", "no_data") for e in control.state.log)
    assert calls.notes == []


async def test_an_hour_without_a_reading_is_reported_once(hass: HomeAssistant, freezer) -> None:
    entry, control, _ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 13.5)
    control.set_mode("active")
    await control.async_evaluate()
    for _ in range(14):  # 70 minutes, tado silent
        freezer.tick(timedelta(minutes=5))
        hass.states.async_set("schedule.slaapkamer", "on", {"next_event": (dt_util.utcnow() + timedelta(hours=6)).isoformat()})
        await control.async_evaluate()
    await hass.async_block_till_done()
    assert [e["action"] for e in control.state.log].count("no_data") == 1
    assert len([n for n in calls.notes if "gegevens" in n.data["title"] or "data" in n.data["title"]]) == 1
    assert not any(e["action"] == "write_failed" for e in control.state.log)
    assert len(calls.timers) == 1  # no blind retries


async def test_plain_thermostat_has_no_timer_and_is_handed_back(hass: HomeAssistant) -> None:
    entry, control, ids, _sub, calls = await setup(hass, tado=False)
    select = ids[f"{entry.entry_id}_control_mode"]
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "active"}, blocking=True)
    assert calls.timers == [] and calls.temps[-1].data["temperature"] == 20.0
    hass.states.async_set("climate.slaapkamer", "heat", attrs(20.0), context=calls.temps[-1].context)
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "off"}, blocking=True)
    assert calls.modes[-1].data == {"entity_id": "climate.slaapkamer", "hvac_mode": "auto"}


async def test_room_below_its_limit_for_30_minutes_is_reported(hass: HomeAssistant, freezer) -> None:
    """Only an alarm (open window, boiler fault): the valve already asks for more."""
    entry, control, _ids, sub, calls = await setup(hass)
    with_safe_temperature(control, 13.5)  # limit 14.0
    await control.async_set_room_option(sub, "monitor")
    control.set_mode("active")
    tado_reports(hass, "heat", 14.0, current=13.2)
    await hass.async_block_till_done()
    for _ in range(4):
        freezer.tick(timedelta(minutes=10))
        await control.async_evaluate()
    await hass.async_block_till_done()
    assert any("onder de veiligheidsgrens" in n.data["title"] or "below its safety limit" in n.data["title"]
               for n in calls.notes)
    # warm again: resolved, a next breach is reported again
    tado_reports(hass, "heat", 14.0, current=14.5)
    await control.async_evaluate()
    assert control.state.room(sub).below_limit_since is None


async def test_no_analysis_yet_keeps_the_stored_limit(hass: HomeAssistant, freezer) -> None:
    entry, control, _ids, sub, _calls = await setup(hass)
    room = control.state.room(sub)
    room.ratchet.update(15.5, dt_util.as_local(dt_util.utcnow()), dt_util.parse_time("04:00"), 0.5)
    entry.runtime_data.coordinator.data = None
    freezer.move_to("2026-12-07 03:01:00+00:00")  # 04:01 in Amsterdam: the drop moment
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    await control.async_evaluate()
    assert room.limit == 15.5


# ------------------------------------------------------------------ gas comparison dates


async def test_compare_from_starts_the_first_day_control_is_active(hass: HomeAssistant) -> None:
    entry, control, ids, _sub, _calls = await setup(hass)
    store = entry.runtime_data.store
    control.set_mode("shadow")
    await control.async_evaluate()
    assert store.compare_from is None  # shadow is no change to the house
    control.set_mode("active")
    await control.async_evaluate()
    today = dt_util.now().date()
    assert store.compare_from == today
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(ids[f"{entry.entry_id}_compare_from"]).state == today.isoformat()

    # a date set by hand is kept, also when control goes active again
    await hass.services.async_call(
        "date", "set_value", {"entity_id": ids[f"{entry.entry_id}_compare_from"], "date": "2026-11-20"}, blocking=True
    )
    await control.async_evaluate()
    assert store.compare_from.isoformat() == "2026-11-20"

    # hot water switched off on the boiler: recorded as a change to the house
    await hass.services.async_call(
        "date", "set_value", {"entity_id": ids[f"{entry.entry_id}_dhw_off_from"], "date": "2026-11-28"}, blocking=True
    )
    assert store.house_changes == [{"kind": "dhw_off", "date": "2026-11-28"}]
    assert hass.states.get(ids[f"{entry.entry_id}_dhw_off_from"]).state == "2026-11-28"


async def test_new_notification_kind_is_switched_on_once(hass: HomeAssistant, hass_storage) -> None:
    """An install that already had the takeover kinds gets "no_data" too; a kind switched off stays off."""
    from custom_components.heating_optimizer.storage import STORAGE_MINOR_VERSION, STORAGE_VERSION

    entry = MockConfigEntry(domain=DOMAIN, data={"heat_source": "gas_boiler"}, options={"notify_service": "phone"})
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": STORAGE_VERSION, "minor_version": STORAGE_MINOR_VERSION, "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {"notify_types": ["sensor", "write_failed"], "takeover_notify_added": True},
    }
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.store.notify_types == ["no_data", "sensor", "write_failed"]
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert "quota" not in entry.runtime_data.store.notify_types
