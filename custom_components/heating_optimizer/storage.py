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
        self.data.setdefault("room_days", {})
        self.data.setdefault("house_days", {})

    def save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 5)

    async def async_flush(self) -> None:
        """Write now: a reload must not lose a delayed save (e.g. safety limits)."""
        await self._store.async_save(self.data)

    # ------------------------------------------------- comparison and house changes

    @property
    def compare_from(self) -> date | None:
        """Start of "since the last change" in the gas comparison."""
        value = self.data.get("compare_from")
        return date.fromisoformat(value) if value else None

    async def async_set_compare_from(self, day: date | None) -> None:
        self.data["compare_from"] = day.isoformat() if day else None
        await self._store.async_save(self.data)

    @property
    def house_changes(self) -> list[dict[str, Any]]:
        """Changes to the house the gas model does not know (e.g. hot water off on the boiler)."""
        return list(self.data.get("house_changes") or [])

    def house_change(self, kind: str) -> date | None:
        found = next((c for c in self.house_changes if c.get("kind") == kind), None)
        return date.fromisoformat(found["date"]) if found else None

    async def async_set_house_change(self, kind: str, day: date | None) -> None:
        changes = [c for c in self.house_changes if c.get("kind") != kind]
        if day is not None:
            changes.append({"date": day.isoformat(), "kind": kind})
        self.data["house_changes"] = sorted(changes, key=lambda c: c["date"])
        await self._store.async_save(self.data)

    # ------------------------------------------------- daily log (comfort advice)

    @property
    def room_days(self) -> dict[str, dict[str, dict[str, float]]]:
        return self.data.get("room_days") or {}

    @property
    def house_days(self) -> dict[str, dict[str, float]]:
        return self.data.get("house_days") or {}

    def add_house_days(self, house: dict[str, dict], today: date) -> bool:
        """Add fields to the house's daily log (e.g. boiler starts); rooms are left alone."""
        from .heating_core.analytics.comfort_advice import merge_records

        old = self.house_days
        new = merge_records(old, house, today)
        if new == old:
            return False
        self.data["house_days"] = new
        self.save()
        return True

    def add_days(self, rooms: dict[str, dict[str, dict]], house: dict[str, dict], today: date) -> bool:
        """Add complete days to the log; stored days are never overwritten.

        Rooms that no longer exist are dropped. Returns True when something changed.
        """
        from .heating_core.analytics.comfort_advice import merge_records

        old_rooms, old_house = self.room_days, self.house_days
        new_rooms = {rid: merge_records(old_rooms.get(rid, {}), recs, today) for rid, recs in rooms.items()}
        new_house = merge_records(old_house, house, today)
        if new_rooms == old_rooms and new_house == old_house:
            return False
        self.data["room_days"], self.data["house_days"] = new_rooms, new_house
        self.save()
        return True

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
