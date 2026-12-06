"""Full takeover of the room thermostats: room modes, safety limit, write rules.

Pure functions, no Home Assistant. The integration (``control.py``) feeds
them and carries out what they decide.

Room modes
==========

``auto``     comfort and eco by schedule, presence, window (shown as
             "comfort" or "eco"); the user can pick one of the two, which
             holds until the next schedule change.
``monitor``  only the safety limit ("Bewaken").
``off``      the thermostat off (frost protection) with an endless overlay;
             the only mode that may go below the safety limit.

Every mode except ``off`` writes ``max(desired, safety limit)``: no setting
can drop below the guard rail.

Safety limit ("veiligheidsgrens")
=================================

    limit = max(hard_min, ceil((T_safe + 0.5) / step) * step)

``T_safe`` is the room's lowest safe temperature against mould, ``step`` the
thermostat's ``target_temp_step``, ``hard_min`` a fixed lower bound (12 °C).
Not to be confused with the "stookgrens" (heating limit), the outdoor
temperature above which no heating is needed.

The ratchet: a higher limit is taken over at once, a lower one at most once a
day, at a fixed moment (default 04:00). Changes smaller than one step are
ignored.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any

ROOM_MODES = ("auto", "monitor", "off")
#: what the per-room select shows; comfort/eco both mean "auto"
ROOM_OPTIONS = ("comfort", "eco", "monitor", "off")

LIMIT_MARGIN = 0.5
DEFAULT_HARD_MIN = 12.0
#: a mould-safe estimate above this cannot be solved by heating (the air is
#: too humid); such an estimate is not used for the limit
SAFE_TEMP_USABLE_MAX = 21.0
#: reasons from the room decision that count as "comfort" for the select
COMFORT_REASONS = ("comfort", "preheat", "presence", "summer_cold", "hold_comfort")


def safety_limit(t_safe: float | None, step: float, hard_min: float = DEFAULT_HARD_MIN) -> float:
    """The safety limit for a room, rounded up to the thermostat's step."""
    step = step if step and step > 0 else 0.5
    if t_safe is None or t_safe > SAFE_TEMP_USABLE_MAX:
        return round(hard_min, 2)
    # round() first: 13.5 + 0.5 = 14.0 / 0.1 must not become 140.00000001 -> 141
    steps = math.ceil(round((t_safe + LIMIT_MARGIN) / step, 6))
    return round(max(hard_min, steps * step), 2)


@dataclass
class Ratchet:
    """Active safety limit of one room: rises at once, falls once a day."""

    active: float | None = None
    #: lowest lower proposal since the last drop moment
    proposal: float | None = None
    raised_at: datetime | None = None
    last_drop: date | None = None

    def update(self, value: float, now_local: datetime, drop_at: time, step: float) -> str | None:
        """Feed the newly computed limit. Returns "raised", "lowered" or None."""
        step = step if step and step > 0 else 0.5
        tol = step - 1e-6
        if self.active is None:
            self.active, self.raised_at = value, now_local
            self.last_drop = now_local.date() if now_local.time() >= drop_at else None
            return "raised"
        if value - self.active >= tol:
            self.active, self.raised_at, self.proposal = value, now_local, None
            return "raised"
        if self.active - value >= tol:
            self.proposal = value if self.proposal is None else min(self.proposal, value)
        if now_local.time() >= drop_at and self.last_drop != now_local.date():
            self.last_drop = now_local.date()
            proposal, self.proposal = self.proposal, None
            if proposal is not None:
                # Never below what is computed now: the lowest moment of the
                # day may be long gone, and dropping to it would only be
                # raised again at the next cycle (one wasted write each way).
                new = max(proposal, value)
                if self.active - new >= tol:
                    self.active = new
                    return "lowered"
        return None

    def as_dict(self) -> dict[str, Any]:
        return {
            "active": self.active,
            "proposal": self.proposal,
            "raised_at": self.raised_at.isoformat() if self.raised_at else None,
            "last_drop": self.last_drop.isoformat() if self.last_drop else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Ratchet:
        data = data or {}
        raised = data.get("raised_at")
        drop = data.get("last_drop")
        return cls(
            active=data.get("active"),
            proposal=data.get("proposal"),
            raised_at=datetime.fromisoformat(raised) if raised else None,
            last_drop=date.fromisoformat(drop) if drop else None,
        )


def apply_limit(mode: str, desired: float | None, limit: float) -> float | None:
    """What to write for a room mode: ``None`` means "switch off"."""
    if mode == "off":
        return None
    if mode == "monitor" or desired is None:
        return limit
    return max(desired, limit)


def option_for(mode: str, reason: str | None) -> str:
    """The option the per-room select shows."""
    if mode in ("monitor", "off"):
        return mode
    return "comfort" if reason in COMFORT_REASONS else "eco"


def budget_allows(writes_today: int, budget: int, *, limit_raise: bool, share: float = 0.8) -> bool:
    """Above ``share`` of the daily API budget only safety-limit raises go through."""
    if limit_raise:
        return True
    return budget <= 0 or writes_today < share * budget


def timer_period(minutes: float) -> str:
    """``HH:MM:SS`` for tado.set_climate_timer."""
    total = max(1, int(round(minutes)))
    return f"{total // 60:02d}:{total % 60:02d}:00"


def needs_write(
    *,
    target: float,
    current_setpoint: float | None,
    overlay_on: bool,
    overlay_until: datetime | None,
    now: datetime,
    refresh_before_min: float,
    timer: bool,
) -> str | None:
    """Why a write is needed now, or None.

    ``overlay_on``: the thermostat follows a setpoint of its own (tado: state
    "heat"), not its schedule. Without a timer (plain thermostats) only a
    different setpoint is a reason.
    """
    if current_setpoint is None or abs(current_setpoint - target) >= 0.05:
        return "target"
    if not timer:
        return None
    if not overlay_on:
        return "no_overlay"
    if overlay_until is None or (overlay_until - now).total_seconds() / 60.0 < refresh_before_min:
        return "refresh"
    return None
