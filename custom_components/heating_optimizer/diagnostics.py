"""Anonymised diagnostics.

Entity IDs, area IDs and room names are replaced by stable placeholders
(``sensor_1``, ``room_1``). Timestamps and numeric results stay, because they
are needed to debug the analysis. Prices are kept (not personal), building
information is reduced to whether it was filled in.
"""

from __future__ import annotations

import json
import re
from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_AREA, CONF_CONSTRUCTION_YEAR, CONF_HOUSE_TYPE, CONTROL_CSV, EXPORT_DIR
from .coordinator import HeatingOptimizerConfigEntry, entry_settings

ENTITY_RE = re.compile(r"\b([a-z_]+)\.([a-z0-9_]+)\b")
DOMAINS = {
    "sensor",
    "binary_sensor",
    "climate",
    "number",
    "input_number",
    "valve",
    "weather",
}


class Anonymizer:
    def __init__(self) -> None:
        self._map: dict[str, str] = {}
        self._counts: dict[str, int] = {}

    def token(self, kind: str, original: str) -> str:
        if original not in self._map:
            self._counts[kind] = self._counts.get(kind, 0) + 1
            self._map[original] = f"{kind}_{self._counts[kind]}"
        return self._map[original]

    def text(self, value: str) -> str:
        for original, token in sorted(self._map.items(), key=lambda kv: -len(kv[0])):
            value = value.replace(original, token)

        def repl(m: re.Match[str]) -> str:
            if m.group(1) not in DOMAINS:
                return m.group(0)
            return self.token(m.group(1), m.group(0))

        return ENTITY_RE.sub(repl, value)

    def walk(self, obj: Any) -> Any:
        if isinstance(obj, dict):
            return {self.walk(k) if isinstance(k, str) else k: self.walk(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.walk(v) for v in obj]
        if isinstance(obj, str):
            return self.text(obj)
        return obj


def _csv_tail(path: str, lines: int = 2000) -> list[str]:
    try:
        with open(path, encoding="utf-8") as fh:
            rows = fh.read().splitlines()
    except OSError:
        return []
    return rows[:1] + rows[1:][-lines:]


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: HeatingOptimizerConfigEntry
) -> dict[str, Any]:
    anon = Anonymizer()
    for i, sub in enumerate(entry.subentries.values(), start=1):
        anon._map[sub.title] = f"room_{i}"
        if sub.data.get(CONF_AREA):
            anon._map[str(sub.data[CONF_AREA])] = f"area_{i}"
    settings = dict(entry_settings(entry))
    for key in (CONF_HOUSE_TYPE, CONF_CONSTRUCTION_YEAR):
        if key in settings:
            settings[key] = "set"
    coordinator = entry.runtime_data.coordinator
    result = coordinator.data.as_dict() if coordinator.data is not None else None
    control = entry.runtime_data.control
    payload = {
        "settings": settings,
        "rooms": [dict(sub.data) for sub in entry.subentries.values()],
        "last_update_success": coordinator.last_update_success,
        "result": result,
        "control": {
            "mode": control.state.mode,
            "writes_today": control.state.writes_today,
            "write_budget": control.state.write_budget,
            "rooms": {
                sub.title: {**control.state.room(sub.subentry_id).persist(),
                            "mode": control.state.room(sub.subentry_id).option}
                for sub in entry.subentries.values()
            },
            "log": list(control.state.log),
            # what the optimizer would write next to what tado did (last rows)
            "control_log_csv": await hass.async_add_executor_job(_csv_tail, hass.config.path(EXPORT_DIR, CONTROL_CSV)),
        },
    }
    # round-trip through JSON so every value is serialisable before anonymising
    return anon.walk(json.loads(json.dumps(payload, default=str)))
