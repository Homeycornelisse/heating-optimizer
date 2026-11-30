"""Export analysis results to JSON and CSV (research report)."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from .engine import HomeResult


def to_json(result: HomeResult, *, extra: dict[str, Any] | None = None) -> str:
    data = result.as_dict()
    if extra:
        data["meta"] = extra
    return json.dumps(data, indent=2, ensure_ascii=False, default=str)


def to_csv(result: HomeResult) -> dict[str, str]:
    """Return several CSV tables keyed by file name."""
    files: dict[str, str] = {}

    def table(rows: list[dict[str, Any]], fields: list[str]) -> str:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
        return buf.getvalue()

    value_fields = ["scope", "metric", "value", "unit", "provenance", "confidence", "low", "high", "samples", "note"]
    rows: list[dict[str, Any]] = []
    home = result.as_dict()
    for key, val in home["values"].items():
        rows.append({"scope": "home", "metric": key, **val})
    for room in home["rooms"]:
        for key, val in room["values"].items():
            rows.append({"scope": room["name"], "metric": key, **val})
    files["values.csv"] = table(rows, value_fields)

    seg_fields = ["room", "kind", "start", "end", "setpoint", "start_temp", "end_temp", "rate", "reached", "reliable", "overshoot", "tau_h", "equilibrium", "r_squared", "outdoor_mean", "ventilation_level", "notes"]
    seg_rows: list[dict[str, Any]] = []
    for room in home["rooms"]:
        for s in room["heating_segments"]:
            seg_rows.append({"room": room["name"], "kind": "heating", **s, "notes": ";".join(s["notes"])})
        for s in room["cooling_segments"]:
            seg_rows.append({"room": room["name"], "kind": "cooling", **s, "notes": ";".join(s["notes"])})
    files["segments.csv"] = table(seg_rows, seg_fields)

    issue_fields = ["scope", "code", "source", "severity", "message", "start", "end"]
    issue_rows = [{"scope": "home", **i} for i in home["issues"]]
    for room in home["rooms"]:
        issue_rows.extend({"scope": room["name"], **i} for i in room["issues"])
    files["data_issues.csv"] = table(issue_rows, issue_fields)

    rec_fields = ["room", "code", "title", "problem", "possible_cause", "suggestion", "confidence", "comfort_impact", "requires_installer"]
    files["recommendations.csv"] = table(home["recommendations"], rec_fields)

    daily_fields = ["date", "gas_m3", "outdoor_mean_c", "degree_days", "degree_day_base_c", "demand_hours",
                    "demand_known_hours", "day_kind"]
    files["daily.csv"] = table(getattr(result, "daily_research", []) or [], daily_fields)
    return files
