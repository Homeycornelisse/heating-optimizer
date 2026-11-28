"""Data validation: never invent data, but detect and label problems."""

from .quality import (
    QualityReport,
    clean_temperature_series,
    counter_deltas,
    detect_flatline,
    detect_gaps,
    detect_steps,
    expected_rh_after_warming,
    normalize_unit,
    quality_score,
)

__all__ = [
    "QualityReport",
    "clean_temperature_series",
    "counter_deltas",
    "detect_flatline",
    "detect_gaps",
    "detect_steps",
    "expected_rh_after_warming",
    "normalize_unit",
    "quality_score",
]
