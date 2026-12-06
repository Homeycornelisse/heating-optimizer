"""Safety limit, ratchet and room modes of the full takeover. All data SYNTHETIC."""

from datetime import datetime, time, timedelta

import pytest

from custom_components.heating_optimizer.heating_core.control.takeover import (
    Ratchet,
    apply_limit,
    budget_allows,
    needs_write,
    option_for,
    safety_limit,
    timer_period,
)

DROP = time(4, 0)


# ------------------------------------------------------------------ safety limit


@pytest.mark.parametrize(
    ("t_safe", "step", "expected"),
    [
        (13.5, 0.5, 14.0),  # slaapkamer: 13.5 + 0.5 = 14.0, exactly on a step
        (13.8, 0.1, 14.3),  # woonkamer, step 0.1
        (13.8, 0.5, 14.5),  # rounded up, never down
        (12.8, 0.5, 13.5),  # gang
        (10.0, 0.5, 12.0),  # hard minimum
        (None, 0.5, 12.0),  # unknown: hard minimum
        (22.5, 0.5, 12.0),  # above 21 °C: heating does not solve it, not used
    ],
)
def test_safety_limit(t_safe, step, expected) -> None:
    assert safety_limit(t_safe, step) == expected


def test_safety_limit_hard_minimum_is_per_room() -> None:
    assert safety_limit(None, 0.5, hard_min=14.0) == 14.0
    assert safety_limit(13.5, 0.5, hard_min=13.0) == 14.0


# ------------------------------------------------------------------ ratchet


def at(h: int, m: int = 0, day: int = 6) -> datetime:
    return datetime(2026, 12, day, h, m)


def test_ratchet_rises_at_once() -> None:
    r = Ratchet()
    assert r.update(14.0, at(10), DROP, 0.5) == "raised"
    assert r.update(14.5, at(11), DROP, 0.5) == "raised"
    assert r.active == 14.5 and r.raised_at == at(11)


def test_ratchet_falls_only_at_the_fixed_moment() -> None:
    r = Ratchet()
    r.update(15.0, at(10), DROP, 0.5)
    assert r.update(14.0, at(12), DROP, 0.5) is None
    assert r.update(14.5, at(18), DROP, 0.5) is None
    assert r.active == 15.0 and r.proposal == 14.0  # lowest proposal of the day
    assert r.update(14.0, at(3, 59, day=7), DROP, 0.5) is None
    assert r.update(14.0, at(4, 0, day=7), DROP, 0.5) == "lowered"
    assert r.active == 14.0 and r.proposal is None
    # once a day: a later, lower value waits for the next day
    assert r.update(13.0, at(5, 0, day=7), DROP, 0.5) is None
    assert r.active == 14.0


def test_ratchet_does_not_drop_below_the_current_value() -> None:
    r = Ratchet()
    r.update(15.0, at(10), DROP, 0.5)
    r.update(13.0, at(14), DROP, 0.5)  # a dip in the afternoon
    assert r.update(14.0, at(4, 5, day=7), DROP, 0.5) == "lowered"
    assert r.active == 14.0  # not 13.0: that would be raised again at once


def test_ratchet_ignores_changes_smaller_than_one_step() -> None:
    r = Ratchet()
    r.update(14.3, at(10), DROP, 0.5)
    assert r.update(14.6, at(11), DROP, 0.5) is None
    assert r.update(14.0, at(4, 1, day=7), DROP, 0.5) is None
    assert r.active == 14.3


def test_ratchet_survives_a_restart() -> None:
    r = Ratchet()
    r.update(15.0, at(10), DROP, 0.5)
    r.update(14.0, at(12), DROP, 0.5)
    restored = Ratchet.from_dict(r.as_dict())
    assert restored == r
    # a restart with a lower computed value does not drop the limit
    assert restored.update(14.0, at(13), DROP, 0.5) is None and restored.active == 15.0


def test_ratchet_started_after_the_drop_moment_waits_for_tomorrow() -> None:
    r = Ratchet()
    r.update(15.0, at(10), DROP, 0.5)
    r.update(14.0, at(11), DROP, 0.5)
    assert r.active == 15.0


# ------------------------------------------------------------------ modes


@pytest.mark.parametrize(
    ("mode", "desired", "limit", "expected"),
    [
        ("auto", 20.0, 14.0, 20.0),  # comfort above the limit
        ("auto", 15.0, 14.0, 15.0),  # eco above the limit
        ("auto", 13.0, 14.0, 14.0),  # eco below the limit: the limit wins
        ("auto", None, 14.0, 14.0),  # no decision: at least the limit
        ("monitor", 20.0, 14.0, 14.0),  # monitor: only the limit
        ("monitor", None, 13.5, 13.5),
        ("off", 20.0, 14.0, None),  # off: switch off, the only mode below the limit
    ],
)
def test_apply_limit_in_every_mode(mode, desired, limit, expected) -> None:
    assert apply_limit(mode, desired, limit) == expected


def test_option_shown_for_a_room() -> None:
    assert option_for("auto", "comfort") == "comfort"
    assert option_for("auto", "preheat") == "comfort"
    assert option_for("auto", "eco") == "eco"
    assert option_for("auto", "window_open") == "eco"
    assert option_for("monitor", "comfort") == "monitor"
    assert option_for("off", None) == "off"


def test_budget() -> None:
    assert budget_allows(79, 100, limit_raise=False)
    assert not budget_allows(80, 100, limit_raise=False)
    assert budget_allows(500, 100, limit_raise=True)


def test_timer_period() -> None:
    assert timer_period(180) == "03:00:00"
    assert timer_period(90) == "01:30:00"


def test_needs_write() -> None:
    now = at(12)
    kw = dict(now=now, refresh_before_min=60, timer=True)
    assert needs_write(target=17.0, current_setpoint=15.0, overlay_on=True, overlay_until=now + timedelta(hours=2), **kw) == "target"
    assert needs_write(target=17.0, current_setpoint=17.0, overlay_on=False, overlay_until=None, **kw) == "no_overlay"
    assert needs_write(target=17.0, current_setpoint=17.0, overlay_on=True, overlay_until=now + timedelta(minutes=59), **kw) == "refresh"
    assert needs_write(target=17.0, current_setpoint=17.0, overlay_on=True, overlay_until=now + timedelta(minutes=61), **kw) is None
    # unknown expiry (e.g. an overlay of someone else): refresh to get our timer on it
    assert needs_write(target=17.0, current_setpoint=17.0, overlay_on=True, overlay_until=None, **kw) == "refresh"
    # plain thermostat without timers: only a different setpoint counts
    assert needs_write(target=17.0, current_setpoint=17.0, overlay_on=False, overlay_until=None,
                       now=now, refresh_before_min=60, timer=False) is None
