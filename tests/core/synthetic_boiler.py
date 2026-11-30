"""Synthetic boiler traces with a known truth (ALL DATA SYNTHETIC).

The traces imitate what a smart plug in front of a modulating combi boiler
reports, shaped after the owner's practice case (docs/ENGINEERING_AUDIT.md,
section 3b), but generated, not copied:

* standby ~2 W;
* pump only: a steady band of 54-60 W that moves in small steps (pump
  speed) and wobbles by a few tenths of a watt;
* burner: the fan adds 10-30 W on top of the pump: 68-90 W, with a short
  peak at ignition.

Because the trace is built from a list of states, the true burner periods
are known exactly; tests compare the detection with that truth, not with
the output of the code under test.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

T0 = datetime(2026, 11, 29, 0, 0, tzinfo=UTC)

STANDBY, PUMP, BURNER, GAP = "standby", "pump", "burner", "gap"


def trace(
    states: list[tuple[float, str]],
    *,
    start: datetime = T0,
    step: timedelta = timedelta(seconds=15),
    seed: int = 1,
    pump_level: float = 57.0,
    jitter: timedelta | None = None,
) -> tuple[list[tuple[datetime, float | None]], list[tuple[datetime, datetime]], datetime]:
    """(samples, true burner periods, end) for ``states``: (minutes, state).

    ``jitter``: random extra spacing between samples (irregular intervals).
    A ``gap`` state yields ``None`` (unavailable) once at its start.
    """
    rng = random.Random(seed)
    samples: list[tuple[datetime, float | None]] = []
    truth: list[tuple[datetime, datetime]] = []
    t = start
    level = pump_level
    for minutes, state in states:
        seg_end = t + timedelta(minutes=minutes)
        if state == BURNER:
            truth.append((t, seg_end))
        if state == GAP:
            samples.append((t, None))
            t = seg_end
            continue
        first = True
        while t < seg_end:
            if state == STANDBY:
                v = round(2.0 + rng.choice((0.0, 0.1)), 1)
            elif state == PUMP:
                if rng.random() < 0.05:  # pump speed step
                    level = min(60.0, max(54.0, level + rng.choice((-2.0, -1.0, 1.0, 2.0))))
                v = round(level + rng.uniform(-0.4, 0.4), 1)
            else:
                v = round((86.0 if first else 72.0) + rng.uniform(-3.0, 3.0), 1)
            samples.append((t, v))
            first = False
            extra = timedelta(seconds=rng.uniform(0, jitter.total_seconds())) if jitter else timedelta()
            t += step + extra
        t = seg_end
    return samples, truth, t


def gas_readings(
    burner: list[tuple[datetime, datetime]],
    start: datetime,
    end: datetime,
    *,
    rate_m3_h: float = 1.5,
    every: timedelta = timedelta(minutes=5),
    delay: timedelta = timedelta(minutes=4, seconds=40),
    first: float = 4261.656,
) -> list[tuple[datetime, float]]:
    """Cumulative gas meter readings: gas = burner time × rate, reported ``delay`` late."""
    out = [(start, first)]
    value = first
    t = start
    while t + every <= end:
        a, b = t, t + every
        burn = sum(max(0.0, (min(e, b) - max(s, a)).total_seconds()) for s, e in burner) / 3600
        value = round(value + burn * rate_m3_h, 3)
        out.append((b + delay if b + delay < end else b, value))
        t = b
    return out


def cycling_day(cycles: int = 100, burn_min: float = 2.0, pause_min: float = 5.0) -> list[tuple[float, str]]:
    """Heat demand most of the day: pump runs, burner fires briefly every few minutes."""
    states: list[tuple[float, str]] = [(30, STANDBY)]
    for _ in range(cycles):
        states += [(burn_min, BURNER), (pause_min, PUMP)]
    states += [(5, PUMP), (30, STANDBY)]
    return states
