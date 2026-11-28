"""Localised recommendation texts (keyed by the core's stable ``code``).

The core keeps English fallbacks. Home Assistant translation files cannot hold
long dynamic texts for entity attributes, so the texts live here. Missing
languages fall back to English, then to the core's own text.
"""

from __future__ import annotations

from typing import Any

from .heating_core.models.results import Recommendation

TEXTS: dict[str, dict[str, dict[str, str]]] = {
    "nl": {
        "sensor_near_heat_source": {
            "title": "Temperatuurmeting springt omhoog zodra de verwarming start",
            "problem": "{count}× steeg de gemeten temperatuur sneller dan fysiek mogelijk is voor een kamer, direct na de start van de verwarming.",
            "cause": "De sensor zit op of vlak bij de radiator (bijvoorbeeld een radiatorthermostaat) en meet daardoor de radiator in plaats van de kamer.",
            "suggestion": "Gebruik een losse kamertemperatuursensor op afstand van de radiator, of stel een externe sensor of offset in via de app van je thermostaat. De analyse van de opwarmsnelheid slaat deze periodes over.",
            "comfort": "Geen. De thermostaat schakelt mogelijk te vroeg af, dus het comfort kan zelfs verbeteren.",
        },
        "sensor_flatline": {
            "title": "Temperatuurwaarde veranderde lange tijd niet",
            "problem": "{count} periode(s) met een exact gelijkblijvende temperatuur.",
            "cause": "Sensor offline, lege batterij, verbroken cloudverbinding of een opgeslagen oude waarde.",
            "suggestion": "Controleer de sensor en de bijbehorende integratie. Deze periodes worden uitgesloten van de analyse.",
            "comfort": "Geen.",
        },
        "overshoot": {
            "title": "Ruimte schiet door boven de doeltemperatuur",
            "problem": "Na het opwarmen komt de temperatuur gemiddeld {overshoot} °C boven de doeltemperatuur uit ({count} periodes).",
            "cause": "Radiator of klep te ruim voor de ruimte, nawarmte in het systeem of een trage thermostaatreactie.",
            "suggestion": "Controleer of de thermostaat een slimme of lerende regeling gebruikt. Waterzijdig inregelen of een lagere aanvoertemperatuur kan helpen. Laat dit uitvoeren door een erkende installateur.",
            "comfort": "Positief: minder oververhitting.",
        },
        "setpoint_not_reached": {
            "title": "Ruimte haalt de doeltemperatuur niet",
            "problem": "{count} opwarmperiodes haalden de doeltemperatuur niet binnen 8 uur.",
            "cause": "Te weinig radiatorvermogen, lucht in de radiator, een vastzittende klep, een slecht ingeregeld systeem of een te lage aanvoertemperatuur.",
            "suggestion": "Ontlucht de radiator en controleer of de klep opent. Waterzijdig inregelen of het aanpassen van de aanvoertemperatuur laat je doen door een erkende installateur.",
            "comfort": "Positief.",
        },
        "heating_window_open": {
            "title": "Verwarmen terwijl een raam openstaat",
            "problem": "{minutes} minuten warmtevraag terwijl een raam of deur openstond.",
            "cause": "Ventileren terwijl de thermostaat warmte blijft vragen.",
            "suggestion": "Zet de open-raamdetectie van je thermostaat aan, of maak een automatisering die de doeltemperatuur verlaagt zolang het raam open is. Kort en krachtig luchten verliest minder warmte dan een raam op een kier.",
            "comfort": "Neutraal.",
        },
        "heat_from_neighbours": {
            "title": "Ruimte wordt warm gehouden door de rest van de woning",
            "problem": "Zonder eigen verwarming stabiliseert de ruimte rond {offset} K boven de buitentemperatuur.",
            "cause": "Warmte stroomt binnen uit verwarmde aangrenzende ruimtes, via een open deur of door interne warmtebronnen.",
            "suggestion": "Deze ruimte uitzetten bespaart minder dan de temperatuurdaling doet vermoeden: een deel van de warmte komt uit andere ruimtes. Een gesloten deur houdt warmte waar je hem gebruikt. Vergelijk scenario's voordat je schema's aanpast.",
            "comfort": "Geen.",
        },
    },
    "en": {
        "sensor_near_heat_source": {
            "title": "Temperature reading jumps when heating starts",
            "problem": "{count}× the measured temperature rose faster than physically plausible for a room right after heating started.",
            "cause": "The sensor is mounted on or close to the radiator (e.g. a radiator thermostat), so it measures the radiator rather than the room.",
            "suggestion": "Use a separate room temperature sensor away from the radiator, or set an external sensor/offset in your thermostat app. Heating-rate analysis skips these periods.",
            "comfort": "None; the thermostat may switch off too early, so comfort can improve.",
        },
    },
}


def localize(rec: Recommendation, language: str) -> dict[str, Any]:
    lang = language.split("-")[0].lower()
    texts = TEXTS.get(lang, {}).get(rec.code) or TEXTS["en"].get(rec.code) or {}
    params = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in rec.params.items()}

    def fmt(key: str, fallback: str) -> str:
        template = texts.get(key)
        if not template:
            return fallback
        try:
            return template.format(**params)
        except (KeyError, IndexError, ValueError):
            return fallback

    return {
        "code": rec.code,
        "room": rec.room,
        "title": fmt("title", rec.title),
        "problem": fmt("problem", rec.problem),
        "cause": fmt("cause", rec.possible_cause),
        "suggestion": fmt("suggestion", rec.suggestion),
        "comfort_impact": fmt("comfort", rec.comfort_impact),
        "confidence": rec.confidence.value,
        "requires_installer": rec.requires_installer,
        "energy_saving": rec.energy_saving.as_dict(),
        "financial_saving": rec.financial_saving.as_dict(),
        "evidence": rec.evidence,
    }
