"""Small persistent store: activation date, alert history and own weekly schedules."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

STORAGE_VERSION = 1


class HeatingStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
        self.data: dict[str, Any] = {"activated": None, "alerts": {}, "schedules": {}}

    async def async_load(self) -> None:
        loaded = await self._store.async_load()
        if isinstance(loaded, dict):
            self.data.update(loaded)
            self.data.setdefault("alerts", {})
            self.data.setdefault("schedules", {})

    def save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 5)

    @property
    def activated(self) -> date | None:
        value = self.data.get("activated")
        return date.fromisoformat(value) if value else None

    def set_activated(self, day: date) -> None:
        if self.data.get("activated") is None:
            self.data["activated"] = day.isoformat()
            self.save()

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
