"""Result models: every number carries its provenance and confidence."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class Provenance(StrEnum):
    """Where a value comes from.

    MEASURED   - read directly from a meter or sensor.
    CALCULATED - derived deterministically from measured values.
    ESTIMATED  - depends on a model, an assumption or a rule of thumb.
    CONFIGURED - entered by the user (e.g. from an energy-label report).
    """

    MEASURED = "measured"
    CALCULATED = "calculated"
    ESTIMATED = "estimated"
    CONFIGURED = "configured"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INSUFFICIENT = "insufficient"


@dataclass(slots=True)
class Value:
    """A number with unit, provenance, confidence and an optional band."""

    value: float | None
    unit: str | None
    provenance: Provenance
    confidence: Confidence
    low: float | None = None
    high: float | None = None
    samples: int = 0
    note: str | None = None

    @classmethod
    def unknown(cls, unit: str | None, note: str) -> Value:
        return cls(None, unit, Provenance.CALCULATED, Confidence.INSUFFICIENT, note=note)

    @property
    def is_known(self) -> bool:
        return self.value is not None and self.confidence != Confidence.INSUFFICIENT

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["provenance"] = self.provenance.value
        data["confidence"] = self.confidence.value
        return data


class IssueSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(slots=True)
class DataIssue:
    """A data quality finding. ``code`` is a stable, translatable key."""

    code: str
    source: str
    severity: IssueSeverity
    message: str
    start: str | None = None
    end: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(slots=True)
class Recommendation:
    """Rule-based advice. All fields required by the project brief are explicit."""

    code: str
    room: str | None
    title: str
    problem: str
    evidence: dict[str, Any]
    possible_cause: str
    suggestion: str
    energy_saving: Value
    financial_saving: Value
    confidence: Confidence
    comfort_impact: str
    requires_installer: bool = False
    #: Numbers used in the texts, so platforms can render localised strings.
    params: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "room": self.room,
            "title": self.title,
            "problem": self.problem,
            "evidence": self.evidence,
            "possible_cause": self.possible_cause,
            "suggestion": self.suggestion,
            "energy_saving": self.energy_saving.as_dict(),
            "financial_saving": self.financial_saving.as_dict(),
            "confidence": self.confidence.value,
            "comfort_impact": self.comfort_impact,
            "requires_installer": self.requires_installer,
            "params": self.params,
        }
