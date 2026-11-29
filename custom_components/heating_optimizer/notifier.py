"""Notifications: only when something needs attention.

Each alert has a key (e.g. ``window:<room>``). An alert with the same key is
sent at most once per ``ALERT_REPEAT`` while the problem persists, and is
forgotten when the problem is resolved. A weekly summary is sent on Monday
morning. Nothing is sent when no notify target is configured.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import ALERT_REPEAT

_LOGGER = logging.getLogger(__name__)

TEXTS: dict[str, dict[str, tuple[str, str]]] = {
    "nl": {
        "sensor": ("Sensor geeft al lang dezelfde waarde", "{room}: {source} staat al {hours} uur op {value}. Controleer de batterij of de verbinding. Heating Optimizer gebruikt deze meting nu niet."),
        "mould": ("Kans op schimmel in {room}", "Het koudste oppervlak komt naar schatting {hours} uur per koude dag boven 80 % luchtvochtigheid. Ventileer meer of laat de ruimte minder ver afkoelen."),
        "window": ("Raam of deur open terwijl {room} verwarmt", "Een raam of deur staat al {minutes} minuten open en de verwarming staat aan."),
        "control": ("Automatische regeling: {reason}", "{room}: {reason}. Bekijk het logboek in Heating Optimizer."),
        "weekly": ("Heating Optimizer: je week", "{body}"),
        "airing": ("{room} is gelucht", "Het is nu {temp} °C (doel {target} °C). Je kunt {opening} weer dichtdoen."),
        "test": ("Heating Optimizer: testmelding", "Meldingen werken. Je krijgt alleen bericht als er iets aan de hand is."),
    },
    "en": {
        "sensor": ("Sensor reports the same value for a long time", "{room}: {source} has been {value} for {hours} hours. Check its battery or connection. Heating Optimizer ignores this reading for now."),
        "mould": ("Mould risk in {room}", "The coldest surface is estimated above 80 % humidity for {hours} hours per cold day. Ventilate more or let the room cool down less."),
        "window": ("Window or door open while {room} is heating", "A window or door has been open for {minutes} minutes while heating."),
        "control": ("Automatic control: {reason}", "{room}: {reason}. See the log in Heating Optimizer."),
        "weekly": ("Heating Optimizer: your week", "{body}"),
        "airing": ("{room} has been aired", "It is now {temp} °C (target {target} °C). You can close {opening} again."),
        "test": ("Heating Optimizer: test notification", "Notifications work. You only get a message when something needs attention."),
    },
}
REASONS = {
    "nl": {
        "daily_limit": "daglimiet aan wijzigingen bereikt",
        "error": "thermostaat kon niet worden ingesteld",
        "no_effect": "de radiator gaf 3 uur geen warmte terwijl erom werd gevraagd; de regeling vraagt 6 uur geen warmte meer voor deze ruimte, zodat de ketel niet voor niets draait. Controleer ventiel en ontluchting",
    },
    "en": {
        "daily_limit": "daily limit of changes reached",
        "error": "could not set the thermostat",
        "no_effect": "the radiator gave no heat for 3 hours while heat was asked; control asks no heat for this room for 6 hours, so the boiler does not run for nothing. Check the valve and bleed the radiator",
    },
}


class Notifier:
    def __init__(
        self,
        hass: HomeAssistant,
        store,
        *,
        entities: list[str] | None,
        service: str | None,
        types: list[str] | None,
    ) -> None:
        self.hass = hass
        self.store = store
        self.entities = list(entities or [])
        self.service = (service or "").strip().removeprefix("notify.") or None
        self._option_types = set(types or [])
        self._unsub = None

    @property
    def types(self) -> set[str]:
        """Chosen in the panel (stored), otherwise from the integration options."""
        stored = self.store.notify_types if self.store is not None else None
        return set(stored) if stored is not None else self._option_types

    @property
    def enabled(self) -> bool:
        return bool(self.entities or self.service)

    @property
    def lang(self) -> str:
        return "nl" if self.hass.config.language.startswith("nl") else "en"

    @callback
    def async_start(self, weekly_cb) -> None:
        if "weekly" in self.types and self.enabled:

            @callback
            def _tick(now: datetime) -> None:
                if dt_util.as_local(now).weekday() == 0:
                    self.hass.async_create_task(weekly_cb(), eager_start=True)

            self._unsub = async_track_time_change(self.hass, _tick, hour=9, minute=5, second=0)

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    @callback
    def resolve(self, key: str) -> None:
        if self.store is not None:
            self.store.clear_alert(key)

    async def async_alert(self, kind: str, key: str, params: dict[str, Any]) -> bool:
        if not self.enabled or (kind not in self.types and kind != "test"):
            return False
        now = dt_util.utcnow()
        last = self.store.last_alert(key) if self.store is not None else None
        if last is not None and now - last < ALERT_REPEAT:
            return False
        if "reason" in params:
            params = {**params, "reason": REASONS[self.lang].get(params["reason"], params["reason"])}
        title_t, body_t = TEXTS[self.lang][kind]
        try:
            title, body = title_t.format(**params), body_t.format(**params)
        except (KeyError, IndexError, ValueError):
            _LOGGER.debug("Missing parameter for %s notification", kind)
            return False
        await self.async_send(title, body)
        if self.store is not None:
            self.store.mark_alert(key, now)
        return True

    async def async_send(self, title: str, message: str) -> None:
        for entity_id in self.entities:
            try:
                await self.hass.services.async_call(
                    "notify", "send_message", {"entity_id": entity_id, "title": title, "message": message}, blocking=True
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Notification to %s failed: %s", entity_id, err)
        if self.service:
            try:
                await self.hass.services.async_call(
                    "notify", self.service, {"title": title, "message": message}, blocking=True
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Notification via notify.%s failed: %s", self.service, err)

    # ------------------------------------------------------------ analysis

    async def async_check_result(self, result) -> None:
        """Alerts derived from the latest analysis (sensor frozen, mould risk)."""
        if result is None or not self.enabled:
            return
        now = dt_util.utcnow()
        for room in result.rooms:
            frozen = [
                i
                for i in room.quality.issues
                if i.code == "flatline" and i.end and now - datetime.fromisoformat(i.end) < timedelta(hours=2)
            ]
            key = f"sensor:{room.room_id}"
            if frozen:
                i = frozen[0]
                hours = round((datetime.fromisoformat(i.end) - datetime.fromisoformat(i.start)).total_seconds() / 3600)
                await self.async_alert(
                    "sensor", key, {"room": room.name, "source": i.source, "hours": hours, "value": i.details.get("value")}
                )
            else:
                self.resolve(key)
        for room in result.rooms:
            key = f"mould:{room.room_id}"
            if any(r.code == "mould_risk_setback" and r.room == room.name for r in result.recommendations):
                hours = room.mould_risk_hours.value
                await self.async_alert("mould", key, {"room": room.name, "hours": f"{hours:g}" if hours is not None else "?"})
            else:
                self.resolve(key)

    def weekly_body(self, result, gas_week: float | None, price: float | None, savings) -> str:
        nl = self.lang == "nl"
        lines = []
        def num(v: float, digits: int) -> str:
            text = f"{v:.{digits}f}"
            return text.replace(".", ",") if nl else text

        if gas_week is not None:
            cost = f" (€ {num(gas_week * price, 2)})" if price else ""
            lines.append(
                f"Gas afgelopen 7 dagen: {num(gas_week, 1)} m³{cost}." if nl else f"Gas last 7 days: {num(gas_week, 1)} m³{cost}."
            )
        if savings is not None and savings.value is not None:
            lines.append(
                f"Gemeten besparing sinds de regeling aan staat: {savings.value:.0f} %."
                if nl
                else f"Measured saving since control was switched on: {savings.value:.0f} %."
            )
        recs = len(result.recommendations) if result else 0
        lines.append(f"{recs} advies(en) in Heating Optimizer." if nl else f"{recs} recommendation(s) in Heating Optimizer.")
        return " ".join(lines)
