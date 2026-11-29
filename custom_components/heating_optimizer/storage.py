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
        self.data: dict[str, Any] = {"activated": None, "alerts": {}, "schedules": {}, "dismissed": {}, "notify_types": None, "boiler": {}}

    async def async_load(self) -> None:
        loaded = await self._store.async_load()
        if isinstance(loaded, dict):
            self.data.update(loaded)
            self.data.setdefault("alerts", {})
            self.data.setdefault("schedules", {})
            self.data.setdefault("dismissed", {})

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

    @property
    def reference(self) -> dict[str, Any] | None:
        """The gas model of the house before automatic control, frozen once learned."""
        return self.data.get("reference")

    def set_reference(self, ref: dict[str, Any] | None) -> None:
        self.data["reference"] = ref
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
