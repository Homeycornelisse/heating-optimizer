"""Detect heating (recovery) and free-cooling segments from recorded data.

Definitions (see docs/CALCULATIONS.md):

* **Heating segment** - the setpoint is raised to ``S`` while the room is at
  least ``min_lift`` below ``S``. It ends when the temperature reaches
  ``S - reach_margin`` (reached), when the setpoint changes again
  (interrupted) or after ``max_duration`` (not reached).
* **Cooling segment** - the setpoint is lowered (or the thermostat is switched
  off) to at least ``min_drop`` below the room temperature. It ends at the
  next setpoint change, when active heating is observed, or when the room
  gets within ``0.3 °C`` of the lowered setpoint (from then on the thermostat
  maintains the temperature and the cooling is no longer free).

Samples inside ``excluded`` ranges (flagged by validation) are dropped; a
segment that overlaps an excluded range is marked ``reliable = False``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from ..models.timeseries import TimeSeries
from .rc_model import RCFit, fit_cooling

Range = tuple[datetime, datetime]


def _overlaps(a: datetime, b: datetime, ranges: Sequence[Range]) -> bool:
    return any(x <= b and y >= a for x, y in ranges)


def _in_ranges(t: datetime, ranges: Sequence[Range]) -> bool:
    return any(x <= t <= y for x, y in ranges)


def _setpoint_changes(setpoint: TimeSeries) -> list[tuple[datetime, float | None]]:
    """Collapse the setpoint series to actual changes (None = off)."""
    out: list[tuple[datetime, float | None]] = []
    for s in setpoint.samples:
        v = float(s.value) if isinstance(s.value, (int, float)) else None
        if out and out[-1][1] == v:
            continue
        out.append((s.time, v))
    return out


@dataclass(slots=True)
class HeatingSegment:
    start: datetime
    end: datetime
    setpoint: float
    start_temp: float
    end_temp: float
    reached: bool
    interrupted: bool
    reliable: bool
    overshoot: float | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0

    @property
    def rate(self) -> float | None:
        """Average heating rate in °C/h."""
        if self.hours <= 0:
            return None
        return (self.end_temp - self.start_temp) / self.hours

    @property
    def lift(self) -> float:
        return self.setpoint - self.start_temp


@dataclass(slots=True)
class CoolingSegment:
    start: datetime
    end: datetime
    start_temp: float
    end_temp: float
    points: list[tuple[float, float]]  # (hours since start, temperature)
    reliable: bool
    outdoor_mean: float | None = None
    fit: RCFit | None = None
    notes: list[str] = field(default_factory=list)
    #: Time-weighted mean ventilation level during the segment, if known.
    ventilation_level: float | None = None

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0

    @property
    def rate(self) -> float | None:
        """Average cooling rate (°C/h, positive = cooling) over the first 3 hours."""
        if not self.points or self.hours <= 0:
            return None
        horizon = min(3.0, self.points[-1][0])
        if horizon <= 0:
            return None
        temp_at = self.points[0][1]
        for t_h, temp in self.points:
            if t_h <= horizon:
                temp_at = temp
        return (self.start_temp - temp_at) / horizon


def _active_at(active: TimeSeries | None, t: datetime) -> bool:
    if active is None:
        return False
    v = active.value_at(t)
    return v is True or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)


def find_heating_segments(
    temperature: TimeSeries,
    setpoint: TimeSeries,
    *,
    excluded: Sequence[Range] = (),
    min_lift: float = 1.0,
    reach_margin: float = 0.2,
    max_duration: timedelta = timedelta(hours=8),
    overshoot_window: timedelta = timedelta(hours=2),
) -> list[HeatingSegment]:
    temps = temperature.numeric()
    changes = _setpoint_changes(setpoint)
    segments: list[HeatingSegment] = []
    for idx, (t0, sp) in enumerate(changes):
        if sp is None:
            continue
        prev_sp = changes[idx - 1][1] if idx > 0 else None
        if prev_sp is not None and sp - prev_sp < 0.5:
            continue
        start_temp = temperature.value_at(t0)
        if not isinstance(start_temp, (int, float)) or sp - start_temp < min_lift:
            continue
        next_change = changes[idx + 1][0] if idx + 1 < len(changes) else None
        deadline = t0 + max_duration
        reached = interrupted = False
        end_t, end_temp = t0, float(start_temp)
        for t, v in temps:
            if t <= t0:
                continue
            if next_change is not None and t >= next_change:
                interrupted = True
                break
            if t > deadline:
                break
            end_t, end_temp = t, v
            if v >= sp - reach_margin:
                reached = True
                break
        if end_t == t0:
            continue
        seg = HeatingSegment(
            start=t0,
            end=end_t,
            setpoint=sp,
            start_temp=float(start_temp),
            end_temp=end_temp,
            reached=reached,
            interrupted=interrupted,
            reliable=not _overlaps(t0, end_t, excluded),
        )
        if not seg.reliable:
            seg.notes.append("overlaps_flagged_data")
        if reached:
            limit = end_t + overshoot_window
            if next_change is not None:
                limit = min(limit, next_change)
            peak = max((v for t, v in temps if end_t <= t <= limit), default=None)
            if peak is not None:
                seg.overshoot = max(0.0, peak - sp)
        segments.append(seg)
    return segments


def find_cooling_segments(
    temperature: TimeSeries,
    setpoint: TimeSeries,
    *,
    heating_active: TimeSeries | None = None,
    outdoor: TimeSeries | None = None,
    excluded: Sequence[Range] = (),
    min_drop: float = 1.0,
    min_duration: timedelta = timedelta(hours=2),
    min_points: int = 6,
) -> list[CoolingSegment]:
    temps = temperature.numeric()
    changes = _setpoint_changes(setpoint)
    segments: list[CoolingSegment] = []
    for idx, (t0, sp) in enumerate(changes):
        start_temp = temperature.value_at(t0)
        if not isinstance(start_temp, (int, float)):
            continue
        if sp is not None and start_temp - sp < min_drop:
            continue
        prev_sp = changes[idx - 1][1] if idx > 0 else None
        if idx > 0 and prev_sp is not None and sp is not None and prev_sp - sp < 0.5:
            continue
        next_change = changes[idx + 1][0] if idx + 1 < len(changes) else temperature.end
        if next_change is None:
            continue
        points: list[tuple[float, float]] = [(0.0, float(start_temp))]
        reliable = True
        end_t = t0
        for t, v in temps:
            if t <= t0:
                continue
            if t >= next_change:
                break
            if _in_ranges(t, excluded):
                reliable = False
                break
            if _active_at(heating_active, t):
                break
            if sp is not None and v <= sp + 0.3:
                break
            points.append(((t - t0).total_seconds() / 3600.0, v))
            end_t = t
        if end_t - t0 < min_duration or len(points) < min_points:
            continue
        seg = CoolingSegment(
            start=t0,
            end=end_t,
            start_temp=float(start_temp),
            end_temp=points[-1][1],
            points=points,
            reliable=reliable,
        )
        if not reliable:
            seg.notes.append("truncated_at_flagged_data")
        if outdoor is not None:
            vals = [v for t, v in outdoor.numeric() if t0 <= t <= end_t]
            if not vals:
                v0 = outdoor.value_at(t0)
                vals = [float(v0)] if isinstance(v0, (int, float)) else []
            seg.outdoor_mean = sum(vals) / len(vals) if vals else None
        if seg.start_temp - min(p[1] for p in points) >= 0.5:
            seg.fit = fit_cooling([p[0] for p in points], [p[1] for p in points])
            if seg.fit is not None and seg.outdoor_mean is not None and (
                seg.fit.at_bound or seg.fit.equilibrium < seg.outdoor_mean - 2.0
            ):
                # Free equilibrium not identifiable: fall back to outdoor temp.
                fallback = fit_cooling(
                    [p[0] for p in points],
                    [p[1] for p in points],
                    fixed_equilibrium=seg.outdoor_mean,
                )
                if fallback is not None:
                    seg.fit = fallback
                    seg.notes.append("equilibrium_fixed_to_outdoor")
        segments.append(seg)
    return segments
