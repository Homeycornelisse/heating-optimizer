"""Advice only: which control decisions may contribute to short burner cycles.

This model looks, never acts. It answers one question: do burner starts
come from *how the rooms ask for heat* (something room control can change)
or do they happen *while heat is asked anyway* (the boiler switching itself
on and off: too much minimum power for the heat the house takes, flow
temperature, anti-cycling time; a matter for a qualified installer)?

Per burner start it notes:

* **within demand**: heat was already asked for more than 10 minutes, by
  the same rooms: the start is the boiler's own on/off, not a new request;
* **at a demand start**: a room (or the installation) just started asking
  heat;
* **after a setpoint change**: a thermostat target went up in the 10
  minutes before (by Heating Optimizer, a schedule, an app or an automation);
* **single room**: only one room asked heat at that moment.

A **shadow estimate** shows what one alternative strategy would do to the
number of heat *requests* (not burner starts): bridging pauses of less than
15 minutes between two heat requests of the installation. Whether that
lowers burner starts, and what it does to comfort, gas, heat-up time and
overheating, is not known from this data and is reported as unknown. The
active control is never changed by this module.

Only reliable burner detection is used; otherwise the result is
``insufficient``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from . import intervals as iv

WITHIN_DEMAND = timedelta(minutes=10)
AFTER_CHANGE = timedelta(minutes=10)
SHORT_DEMAND_GAP = timedelta(minutes=15)
MIN_STARTS = 5
#: Changes of one room's target per day above which they are "frequent".
FREQUENT_CHANGES_PER_ROOM_DAY = 12


@dataclass(frozen=True, slots=True)
class SetpointChange:
    time: datetime
    room: str
    old: float | None
    new: float | None
    by_optimizer: bool | None = None  # None: unknown who changed it


def cycling_causes(
    burner: list[iv.Period],
    *,
    start: datetime,
    end: datetime,
    room_demand: dict[str, list[iv.Period]] | None,
    setpoints: list[SetpointChange] | None = None,
    reliable: bool = True,
    load: dict[str, Any] | None = None,
) -> dict[str, Any]:
    starts = sorted(s for s, _ in burner if start <= s < end)
    if not reliable:
        return {"status": "insufficient", "reason": "detection_unreliable"}
    if len(starts) < MIN_STARTS:
        return {"status": "insufficient", "reason": "too_few_starts", "starts": len(starts)}
    if not room_demand:
        return {"status": "insufficient", "reason": "no_heat_demand_data", "starts": len(starts)}
    rooms = {r: iv.merge(p) for r, p in room_demand.items()}
    inst = iv.merge(p for ps in rooms.values() for p in ps)

    def active_rooms(t: datetime) -> list[str]:
        return [r for r, ps in rooms.items() if any(s <= t < e for s, e in ps)]

    within = at_demand_start = single = no_demand = after_change = after_change_opt = 0
    increases = [c for c in (setpoints or []) if c.new is not None and (c.old is None or c.new > c.old)]
    for t in starts:
        act = active_rooms(t)
        if not act:
            no_demand += 1
        else:
            # demand of the installation running for a while already
            cur = next(((s, e) for s, e in inst if s <= t < e), None)
            if cur is not None and t - cur[0] >= WITHIN_DEMAND and all(
                any(s <= t - WITHIN_DEMAND and t < e for s, e in rooms[r]) for r in act
            ):
                within += 1
            else:
                at_demand_start += 1
            if len(act) == 1:
                single += 1
        hits = [c for c in increases if timedelta() <= t - c.time <= AFTER_CHANGE]
        if hits:
            after_change += 1
            if any(c.by_optimizer for c in hits):
                after_change_opt += 1
    n = len(starts)
    room_starts = sum(len(ps) for ps in rooms.values())
    short_gaps = sum(1 for a, b in zip(inst, inst[1:], strict=False) if b[0] - a[1] < SHORT_DEMAND_GAP)
    days = max(1.0, (end - start).total_seconds() / 86400)
    changes = setpoints or []
    per_room: dict[str, int] = {}
    for c in changes:
        per_room[c.room] = per_room.get(c.room, 0) + 1
    by_opt = sum(1 for c in changes if c.by_optimizer)
    by_other = sum(1 for c in changes if c.by_optimizer is False)

    def share(x: int) -> float:
        return round(x / n, 3)

    contributors: list[dict[str, Any]] = []
    if share(within) >= 0.6:
        contributors.append({"code": "boiler_cycles_within_demand", "share": share(within), "party": "installer"})
    if share(after_change) >= 0.3:
        contributors.append({"code": "setpoint_changes", "share": share(after_change),
                             "by_optimizer": after_change_opt, "party": "control"})
    if share(single) >= 0.5 and short_gaps >= 5:
        contributors.append({"code": "staggered_room_demand", "share": share(single), "short_gaps": short_gaps,
                             "party": "control"})
    if load and load.get("below_minimum"):
        # the house asks less heat than the burner's lowest setting: on/off is unavoidable
        contributors.insert(0, {"code": "load_below_minimum", "avg_kw": load["avg_input_kw"],
                                "min_kw": load["min_input_kw"], "party": "installer"})
    frequent = {r: c for r, c in per_room.items() if c / days > FREQUENT_CHANGES_PER_ROOM_DAY}
    if frequent:
        contributors.append({"code": "frequent_setpoint_changes", "rooms": frequent, "party": "control"})
    return {
        "status": "ok",
        "starts": n,
        "within_demand": within,
        "at_demand_start": at_demand_start,
        "without_demand": no_demand,
        "single_room": single,
        "after_setpoint_increase": after_change,
        "after_setpoint_increase_by_optimizer": after_change_opt,
        "room_demand_starts": room_starts,
        "installation_demand_starts": len(inst),
        "setpoint_changes": {"total": len(changes), "by_optimizer": by_opt, "by_others": by_other,
                             "per_room": per_room},
        "contributors": contributors,
        "shadow": {
            "strategy": "bridge_short_demand_gaps",
            "gap_minutes": int(SHORT_DEMAND_GAP.total_seconds() // 60),
            "demand_starts_now": len(inst),
            "demand_starts_shadow": len(inst) - short_gaps,
            # not estimated from this data; listed so nobody reads them as "no effect"
            "unknown_effects": ["burner_starts", "temperature_stability", "comfort", "gas", "heat_up_time",
                                "overheating"],
        },
    }
