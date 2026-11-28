"""Time series primitives.

All timestamps are timezone-aware ``datetime`` objects in UTC. Adapters are
responsible for converting platform timestamps. Local-time logic (for example
"today") receives an explicit ``tzinfo``.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta


@dataclass(frozen=True, slots=True)
class Sample:
    """One recorded value. ``value`` is ``None`` when the source was unavailable."""

    time: datetime
    value: float | str | None

    def __post_init__(self) -> None:
        if self.time.tzinfo is None:
            raise ValueError("Sample.time must be timezone-aware")


@dataclass(slots=True)
class TimeSeries:
    """Step-wise time series (a value holds until the next sample).

    This matches how Home Assistant records states: a state is valid until it
    changes.
    """

    name: str
    unit: str | None = None
    samples: list[Sample] = field(default_factory=list)

    @classmethod
    def from_pairs(
        cls, name: str, pairs: Iterable[tuple[datetime, float | str | None]], unit: str | None = None
    ) -> TimeSeries:
        series = cls(name=name, unit=unit, samples=[Sample(t, v) for t, v in pairs])
        series.sort()
        return series

    def sort(self) -> None:
        self.samples.sort(key=lambda s: s.time)

    def __len__(self) -> int:
        return len(self.samples)

    def __iter__(self) -> Iterator[Sample]:
        return iter(self.samples)

    @property
    def start(self) -> datetime | None:
        return self.samples[0].time if self.samples else None

    @property
    def end(self) -> datetime | None:
        return self.samples[-1].time if self.samples else None

    def numeric(self) -> list[tuple[datetime, float]]:
        """Return only samples with a numeric value."""
        out: list[tuple[datetime, float]] = []
        for s in self.samples:
            if isinstance(s.value, (int, float)) and not isinstance(s.value, bool):
                out.append((s.time, float(s.value)))
        return out

    def value_at(self, when: datetime) -> float | str | None:
        """Step-wise lookup: value of the last sample at or before ``when``."""
        idx = bisect_right(self.samples, when, key=lambda s: s.time) - 1
        if idx < 0:
            return None
        return self.samples[idx].value

    def window(self, start: datetime, end: datetime) -> TimeSeries:
        return TimeSeries(
            name=self.name,
            unit=self.unit,
            samples=[s for s in self.samples if start <= s.time <= end],
        )

    def durations(self, end: datetime | None = None) -> Iterator[tuple[Sample, timedelta]]:
        """Yield each sample with how long it was valid (step-wise)."""
        for i, s in enumerate(self.samples):
            if i + 1 < len(self.samples):
                nxt = self.samples[i + 1].time
            elif end is not None:
                nxt = end
            else:
                return
            if nxt > s.time:
                yield s, nxt - s.time


def utc(dt: datetime) -> datetime:
    """Return ``dt`` converted to UTC (naive input is rejected)."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime")
    return dt.astimezone(UTC)
