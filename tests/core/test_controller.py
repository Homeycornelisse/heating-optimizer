"""Room controller decisions. All inputs SYNTHETIC."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from heating_core.control.controller import ControlInput, decide

NOW = datetime(2026, 12, 1, 18, 0, tzinfo=UTC)


def base(**kw):
    inp = ControlInput(
        now=NOW,
        schedule_on=False,
        next_change=NOW + timedelta(hours=4),
        current_temperature=15.0,
        current_setpoint=16.0,
        comfort=19.0,
        eco=16.0,
    )
    return replace(inp, **kw)


def test_eco_outside_comfort_block():
    d = decide(base())
    assert d.setpoint == 16.0 and d.reason == "eco"
    assert d.preheat_minutes == 60 and d.learned is False  # default preheat without learned data


def test_preheat_with_default_when_nothing_learned():
    d = decide(base(next_change=NOW + timedelta(minutes=45)))
    assert d.setpoint == 19.0 and d.reason == "preheat" and d.learned is False


def test_preheat_uses_learned_recovery_with_safety_margin():
    # 4 °C lift * 30 min/°C * 1.25 (medium) = 150 min
    inp = base(recovery_min_per_degree=30, recovery_confidence="medium")
    assert decide(replace(inp, next_change=NOW + timedelta(minutes=160))).reason == "eco"
    d = decide(replace(inp, next_change=NOW + timedelta(minutes=140)))
    assert d.reason == "preheat" and d.learned is True
    assert d.preheat_minutes == pytest.approx(150)


def test_preheat_is_capped():
    d = decide(base(recovery_min_per_degree=200, recovery_confidence="low", current_temperature=10))
    assert d.preheat_minutes == 360


def test_comfort_inside_block_and_coasting_at_the_end():
    inp = base(schedule_on=True, cooling_rate=0.5, cooling_confidence="medium", allowed_drop=0.5)
    # 0.5 °C at 0.5 °C/h = 60 min of coasting
    assert decide(replace(inp, next_change=NOW + timedelta(minutes=90))).setpoint == 19.0
    d = decide(replace(inp, next_change=NOW + timedelta(minutes=50)))
    assert d.reason == "coast" and d.setpoint == 16.0 and d.coast_minutes == pytest.approx(60)


def test_no_coasting_with_low_confidence():
    inp = base(schedule_on=True, cooling_rate=0.5, cooling_confidence="low", next_change=NOW + timedelta(minutes=10))
    assert decide(inp).reason == "comfort"


def test_window_open_goes_to_floor():
    assert decide(base(schedule_on=True, window_open=True)).setpoint == 16.0


def test_safe_floor_raises_eco_but_never_above_comfort_or_max():
    d = decide(base(safe_floor=17.3))
    assert d.setpoint == 17.5 and d.floor == 17.5  # rounded to the 0.5 step
    # a very high estimate never heats beyond the room's own comfort temperature
    d = decide(base(safe_floor=25.0, max_temperature=22.0, schedule_on=True))
    assert d.setpoint == 19.0


def test_comfort_never_above_thermostat_max_or_below_floor():
    # the room's own comfort may exceed the house maximum, never the thermostat's own maximum
    assert decide(base(schedule_on=True, comfort=30.0)).setpoint == 25.0
    assert decide(base(schedule_on=True, comfort=12.0)).setpoint == 16.0


def test_does_nothing_without_schedule_or_thermostat():
    assert decide(base(schedule_on=None)).setpoint is None
    assert decide(base(thermostat_available=False)).setpoint is None


def test_unknown_room_temperature_uses_default_preheat():
    d = decide(base(current_temperature=None, next_change=NOW + timedelta(minutes=50)))
    assert d.reason == "preheat" and d.learned is False


# ---------------------------------------------------------------- compensation


def comp(**kw):
    return base(**{"compensate": True, "schedule_on": True, "comfort": 18.0, **kw})


def test_compensation_radiator_sensor_reads_high_while_heating():
    # Room 16.5 °C (room sensor), thermostat behind the curtain says 19 °C.
    d = decide(comp(current_temperature=16.5, thermostat_temperature=19.0))
    assert d.setpoint == 18.0  # room target unchanged
    assert d.command == 20.5 and d.offset == 2.5 and d.compensation == "applied"


def test_compensation_thermostat_reads_low_when_off():
    # Heating off: cold air from the window, thermostat 16.1, room 19.2 -> send lower
    d = decide(comp(schedule_on=False, current_temperature=19.2, thermostat_temperature=16.1))
    assert d.setpoint == 16.0  # eco
    assert d.command == 13.0  # 16 + (16.1 - 19.2) = 12.9 -> 13.0


def test_compensation_is_limited():
    d = decide(comp(current_temperature=14.0, thermostat_temperature=22.0, max_offset=3.0))
    assert d.command == 21.0 and d.compensation == "clamped"
    d = decide(comp(current_temperature=17.0, thermostat_temperature=19.0, thermostat_max=19.5))
    assert d.command == 19.5


def test_no_compensation_when_stale_window_or_missing():
    assert decide(comp(current_temperature=16.0, thermostat_temperature=19.0, room_sensor_ok=False)).command == 18.0
    d = decide(comp(current_temperature=16.0, thermostat_temperature=19.0, window_open=True))
    assert d.command == d.setpoint == 16.0 and d.compensation == "window"
    assert decide(comp(current_temperature=16.0, thermostat_temperature=None)).compensation == "no_reading"
    assert decide(base(schedule_on=True)).compensation == "off"


def test_away_goes_to_floor_but_window_rule_first():
    assert decide(base(schedule_on=True, away=True)).reason == "away"
    assert decide(base(schedule_on=True, away=True)).setpoint == 16.0
    assert decide(base(schedule_on=True, away=True, window_open=True)).reason == "window_open"


# ------------------------------------------------------------------ presence (SYNTHETIC)


def test_presence_rules_only_when_switched_on():
    # switched off: presence changes nothing
    assert decide(base(occupied=True)).reason == "eco"
    assert decide(base(schedule_on=True, occupied=False)).reason == "comfort"
    # outside comfort time, someone there -> comfort
    d = decide(base(occupied=True, heat_on_presence=True))
    assert d.reason == "presence" and d.setpoint == 19.0
    # inside comfort time, nobody for a while -> floor
    d = decide(base(schedule_on=True, occupied=False, eco_on_absence=True))
    assert d.reason == "absent" and d.setpoint == 16.0


def test_presence_not_sure_yet_changes_nothing():
    assert decide(base(occupied=None, heat_on_presence=True)).reason == "eco"
    assert decide(base(schedule_on=True, occupied=None, eco_on_absence=True)).reason == "comfort"


def test_window_and_away_beat_presence():
    assert decide(base(occupied=True, heat_on_presence=True, window_open=True)).reason == "window_open"
    assert decide(base(occupied=True, heat_on_presence=True, away=True)).reason == "away"


def test_mould_floor_never_above_the_rooms_comfort():
    """Bedroom comfort 18, eco 15, mould-safe estimate 20.9: stays at 18 (SYNTHETIC)."""
    d = decide(base(schedule_on=True, comfort=18.0, eco=15.0, safe_floor=20.9, max_temperature=21.0))
    assert d.reason == "comfort" and d.setpoint == 18.0 and d.floor == 18.0
    d = decide(base(comfort=18.0, eco=15.0, safe_floor=16.5))
    assert d.reason == "eco" and d.setpoint == 16.5  # still lifts eco below comfort


def test_max_setback_and_ramp():
    # eco 15 but never more than 2 below comfort 19 -> 17
    d = decide(base(comfort=19.0, eco=15.0, max_setback=2.0))
    assert d.reason == "eco" and d.setpoint == 17.0
    # ramp: room at 15, comfort 19 -> 15.5, but never below the floor (eco 16)
    d = decide(base(schedule_on=True, current_temperature=15.0, comfort=19.0, ramp_step=0.5))
    assert d.reason == "comfort" and d.setpoint == 16.0 and d.details["ramped_from"] == 19.0
    # ramp never below the floor, and not for windows
    d = decide(base(schedule_on=True, current_temperature=12.0, comfort=19.0, eco=16.0, ramp_step=0.5))
    assert d.setpoint == 16.0
    d = decide(base(schedule_on=True, window_open=True, ramp_step=0.5))
    assert d.reason == "window_open"


def test_summer_still_heats_a_room_that_is_too_cold():
    d = decide(base(schedule_on=True, summer=True, current_temperature=17.0, comfort=20.0, eco=16.0))
    assert d.reason == "summer_cold" and d.setpoint == 20.0
    d = decide(base(schedule_on=True, summer=True, current_temperature=19.0, comfort=20.0, eco=16.0))
    assert d.reason == "summer"
    d = decide(base(schedule_on=False, summer=True, current_temperature=15.0, comfort=20.0, eco=16.0))
    assert d.reason == "summer"  # outside comfort time: eco is enough


def test_room_comfort_above_house_maximum_wins():
    d = decide(base(schedule_on=True, comfort=23.0, eco=16.0, max_temperature=21.0, current_temperature=18.0))
    assert d.reason == "comfort" and d.setpoint == 23.0
    # the house maximum still caps what the control adds by itself
    d = decide(base(schedule_on=True, comfort=20.0, eco=16.0, max_temperature=21.0, safe_floor=22.5))
    assert d.setpoint <= 21.0


# --- hysteresis: a decision on the edge must not flip back and forth ---------


def test_preheat_keeps_going_once_started_although_the_room_warmed_up():
    # 30 min/°C * 1.25: at 15 °C (4 °C lift) 150 min needed, at 17 °C 75 min.
    block = NOW + timedelta(minutes=140)
    inp = base(recovery_min_per_degree=30, recovery_confidence="medium", next_change=block)
    assert decide(inp).reason == "preheat"
    warmer = replace(inp, current_temperature=17.0)
    assert decide(warmer).reason == "eco"  # without memory it would stop again
    d = decide(replace(warmer, preheat_for=block))
    assert d.reason == "preheat" and d.setpoint == 19.0 and d.details["held"] is True


def test_preheat_hold_ends_when_the_schedule_changes_or_the_block_starts():
    block = NOW + timedelta(minutes=140)
    inp = base(recovery_min_per_degree=30, recovery_confidence="medium", current_temperature=17.0,
               preheat_for=block)
    # The schedule moved the block two hours later: a new decision.
    assert decide(replace(inp, next_change=block + timedelta(hours=2))).reason == "eco"
    # A next event reported a few seconds differently is still the same block.
    assert decide(replace(inp, next_change=block + timedelta(seconds=20))).reason == "preheat"
    # Window open still wins over the hold.
    assert decide(replace(inp, next_change=block, window_open=True)).reason == "window_open"


def test_coasting_keeps_going_once_started():
    end = NOW + timedelta(minutes=50)
    inp = base(schedule_on=True, next_change=end, cooling_rate=0.5, cooling_confidence="high", allowed_drop=0.5)
    assert decide(inp).reason == "coast"  # 0.5 / 0.5 * 60 = 60 min >= 50
    faster = replace(inp, cooling_rate=1.0)  # new estimate: 30 min only
    assert decide(faster).reason == "comfort"
    d = decide(replace(faster, coast_for=end))
    assert d.reason == "coast" and d.setpoint == 16.0


def test_simulated_morning_preheat_does_not_flip():
    """A room that warms while preheating and cools on eco, every 5 minutes.

    The room warms faster (20 min/°C) than the learned estimate with its
    safety margin (33 min/°C), as rooms do. Without memory the decision then
    went back to eco after a few minutes and to preheat again (a boiler start
    every few minutes). The caller keeps ``preheat_for`` as the integration
    does, and between the first preheat and the block it stays preheat.
    """
    block = NOW + timedelta(minutes=120)
    temp, preheat_for, reasons = 16.0, None, []
    for step in range(24):
        now = NOW + timedelta(minutes=5 * step)
        d = decide(base(now=now, next_change=block, current_temperature=temp,
                        recovery_min_per_degree=30, recovery_confidence="high", preheat_for=preheat_for))
        reasons.append(d.reason)
        if d.reason == "preheat":
            preheat_for = preheat_for if d.details.get("held") else block
            temp += 0.25
        else:
            preheat_for = None
            temp -= 0.05
    first = reasons.index("preheat")
    assert all(r == "preheat" for r in reasons[first:])
    assert reasons[:first] == ["eco"] * first
