"""The one-sentence comfort advice per room, in Dutch or English.

Short on purpose: one sentence with the temperature, one with why.
The numbers come from heating_core/analytics/comfort_advice.py.
"""

from __future__ import annotations

from typing import Any

_TEXTS = {
    "nl": {
        "ready": "Na {days} dagen meten: {temp} °C geeft in {room} de beste verhouding tussen comfort en stookkosten.",
        "free": "De ruimte haalt dit vrijwel vanzelf, met warmte uit de rest van het huis.",
        "cheap": "Een graad warmer kost hier minder dan € 1 per maand.",
        "minimum_cost": "Elke graad warmer kost ongeveer € {cost} per maand.",
        "minimum_step": "Kouder voelt de stap vanuit de woonkamer te groot.",
        "minimum": "Kouder is voor deze ruimte niet meer comfortabel.",
        "learning": "Nog aan het meten: advies over {left} dagen ({days} van {needed} dagen gemeten).",
        "too_few_heating_days": "Na {days} dagen zijn er nog te weinig koude dagen gemeten voor een betrouwbaar advies.",
        "nothing_measured": (
            "Na {days} dagen is nog niet vast te stellen wat deze ruimte vanzelf haalt of wat een graad kost. "
            "Het meten gaat door."
        ),
        "room_type_unknown": "Geen advies: uit de naam is niet op te maken waarvoor deze ruimte gebruikt wordt.",
    },
    "en": {
        "ready": "After {days} days of measuring: {temp} °C gives {room} the best balance of comfort and heating cost.",
        "free": "The room reaches this almost by itself, with heat from the rest of the house.",
        "cheap": "One degree warmer costs less than € 1 a month here.",
        "minimum_cost": "Each degree warmer costs about € {cost} a month.",
        "minimum_step": "Any cooler and the step from the living room feels too big.",
        "minimum": "Any cooler is no longer comfortable for this room.",
        "learning": "Still measuring: advice in {left} days ({days} of {needed} days measured).",
        "too_few_heating_days": "After {days} days there are still too few cold days for a reliable advice.",
        "nothing_measured": (
            "After {days} days it is not yet clear what this room reaches by itself or what a degree costs. "
            "Measuring continues."
        ),
        "room_type_unknown": "No advice: the name does not tell what this room is used for.",
    },
}


def _num(value: float, lang: str, decimals: int) -> str:
    text = f"{value:.{decimals}f}"
    if decimals and text.endswith("0" * decimals):
        text = text[: -(decimals + 1)]
    return text.replace(".", ",") if lang == "nl" else text


def advice_text(advice: dict[str, Any] | None, room: str, language: str | None) -> str | None:
    """The advice as text for ``room`` (``advice`` is ComfortAdvice.as_dict())."""
    if not advice:
        return None
    lang = "nl" if (language or "").startswith("nl") else "en"
    t = _TEXTS[lang]
    days = advice.get("days", 0)
    status = advice.get("status")
    if status == "learning":
        needed = advice.get("days_needed", 90)
        return t["learning"].format(left=max(0, needed - days), days=days, needed=needed)
    if status != "ready":
        return t.get(advice.get("reason") or "", t["nothing_measured"]).format(days=days)
    first = t["ready"].format(days=days, temp=_num(advice["advice"], lang, 1), room=room)
    reason = advice.get("reason")
    cost = advice.get("cost_per_degree_month")
    if reason in ("free", "cheap"):
        second = t[reason]
    elif cost is not None:
        second = t["minimum_cost"].format(cost=_num(cost, lang, 2))
    elif advice.get("room_type") == "circulation" and advice.get("details", {}).get("step_rule"):
        second = t["minimum_step"]
    else:
        second = t["minimum"]
    return f"{first} {second}"
