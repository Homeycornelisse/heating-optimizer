"""Small persistent store: activation date, alert history and own weekly schedules."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

STORAGE_VERSION = 1
#: 2: reference models kept as a versioned list instead of one record.
STORAGE_MINOR_VERSION = 2


def migrate_data(old_minor: int, data: dict[str, Any]) -> dict[str, Any]:
    """Bring stored data up to the current minor version (pure, testable)."""
    data = dict(data)
    if old_minor < 2:
        refs: list[dict[str, Any]] = []
        old = data.pop("reference", None)
        if isinstance(old, dict) and old.get("slope"):
            refs.append({
                **old,
                "id": uuid.uuid4().hex[:12],
                "created_at": None,  # unknown: saved before versioning existed
                "period_from": old.get("from"),
                "period_until": old.get("until"),
                "active": True,
                "replaced_at": None,
                "replaced_reason": None,
                "migrated": True,
            })
        data["references"] = refs
    return data


class _Store(Store[dict[str, Any]]):
    async def _async_migrate_func(self, old_major_version, old_minor_version, old_data):
        return migrate_data(old_minor_version, old_data)


class HeatingStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = _Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}", minor_version=STORAGE_MINOR_VERSION
        )
        self.data: dict[str, Any] = {"activated": None, "alerts": {}, "schedules": {}, "dismissed": {}, "notify_types": None, "boiler": {}}

    async def async_load(self) -> None:
        loaded = await self._store.async_load()
        if isinstance(loaded, dict):
            self.data.update(loaded)
            self.data.setdefault("alerts", {})
            self.data.setdefault("schedules", {})
            self.data.setdefault("dismissed", {})
        self.data.setdefault("references", [])

    def save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 5)

    async def async_flush(self) -> None:
        """Write now: a reload must not lose a delayed save (e.g. safety limits)."""
        await self._store.async_save(self.data)

    @property
    def activated(self) -> date | None:
        value = self.data.get("activated")
        return date.fromisoformat(value) if value else None

    def set_activated(self, day: date) -> None:
        if self.data.get("activated") is None:
            self.data["activated"] = day.isoformat()
            self.save()

    # ------------------------------------------------------------ reference models

    @property
    def references(self) -> list[dict[str, Any]]:
        """Every reference model ever used, oldest first; at most one active."""
        return self.data.setdefault("references", [])

    @property
    def reference(self) -> dict[str, Any] | None:
        """The active reference model (frozen once learned), or None."""
        return next((r for r in self.references if r.get("active")), None)

    @property
    def reference_from(self) -> date | None:
        """After a deliberate reset: learn the next reference from this day on."""
        value = self.data.get("reference_from")
        return date.fromisoformat(value) if value else None

    def set_reference(self, candidate: dict[str, Any], now: datetime) -> dict[str, Any]:
        """Freeze ``candidate`` as the new active reference model."""
        for r in self.references:
            r["active"] = False
        record = {
            **candidate,
            "id": uuid.uuid4().hex[:12],
            "created_at": now.isoformat(),
            "active": True,
            "replaced_at": None,
            "replaced_reason": None,
        }
        self.references.append(record)
        self.data["reference_from"] = None
        self.save()
        return record

    async def async_retire_reference(self, reason: str, now: datetime, learn_from: date) -> dict[str, Any] | None:
        """Stop using the active reference (kept in the history) and learn a
        new one from ``learn_from`` on."""
        current = self.reference
        if current is not None:
            current["active"] = False
            current["replaced_at"] = now.isoformat()
            current["replaced_reason"] = reason
        self.data["reference_from"] = learn_from.isoformat()
        await self._store.async_save(self.data)
        return current

    def last_alert(self, key: str) -> datetime | None:
        value = self.data["alerts"].get(key)
        return datetime.fromisoformat(value) if value else None

    def mark_alert(self, key: str, when: datetime) -> None:
        self.data["alerts"][key] = when.isoformat()
        self.save()

    def clear_alert(self, key: str) -> None:
        if self.data["alerts"].pop(key, None) is not None:
            self.save()

    def schedule(self, room_id: str) -> list[list[list[str]]] | None:
        """The room's own weekly schedule, or None if it has none."""
        return self.data["schedules"].get(room_id)

    async def async_set_schedule(self, room_id: str, week: list[list[list[str]]] | None) -> None:
        """Store at once (not delayed): a reload right after would otherwise lose it."""
        if week is None:
            self.data["schedules"].pop(room_id, None)
        else:
            self.data["schedules"][room_id] = week
        await self._store.async_save(self.data)

    # ------------------------------------------------------------ dismissed advice

    def is_dismissed(self, key: str, now: datetime) -> bool:
        """Hidden for good ("forever") or snoozed until a moment in the future."""
        value = self.data["dismissed"].get(key)
        if value is None:
            return False
        if value == "forever":
            return True
        try:
            return datetime.fromisoformat(value) > now
        except ValueError:
            return False

    def dismissed_until(self, key: str) -> str | None:
        return self.data["dismissed"].get(key)

    async def async_dismiss(self, key: str, until: datetime | None, forever: bool = False) -> None:
        """Hide advice ``key`` until ``until`` (or for good); with neither, show it again."""
        if forever:
            self.data["dismissed"][key] = "forever"
        elif until is not None:
            self.data["dismissed"][key] = until.isoformat()
        else:
            self.data["dismissed"].pop(key, None)
        await self._store.async_save(self.data)

    # ------------------------------------------------------------ notification choice

    @property
    def notify_types(self) -> list[str] | None:
        """Notification kinds chosen in the panel; None = use the integration options."""
        return self.data.get("notify_types")

    async def async_set_notify_types(self, types: list[str]) -> None:
        self.data["notify_types"] = list(types)
        await self._store.async_save(self.data)

    # ------------------------------------------------------------ boiler

    @property
    def boiler(self) -> dict[str, Any]:
        return dict(self.data.get("boiler") or {})

    async def async_set_boiler(self, boiler: dict[str, Any]) -> None:
        self.data["boiler"] = dict(boiler)
        await self._store.async_save(self.data)
