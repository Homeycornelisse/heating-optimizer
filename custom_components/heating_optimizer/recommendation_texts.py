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
        "heating_no_effect": {
            "title": "Radiator geeft geen warmte",
            "problem": "De thermostaat vroeg {hours} uur lang warmte, maar de kamer bleef op {start_temp}-{max_temp} °C terwijl {setpoint} °C was gevraagd.",
            "cause": "Er komt geen warm water in de radiator: een vastzittende ventielpen onder de thermostaatkop, lucht in de radiator, of een dichtgedraaid handwiel of voetventiel. Ondertussen draait de ketel voor niets en warmen ruimtes met een radiator zonder thermostaatkop mee.",
            "suggestion": "Voel of de radiator warm wordt als er warmte wordt gevraagd. Zo niet: haal de thermostaatkop eraf en kijk of de pen eronder vrij in en uit beweegt, ontlucht de radiator en controleer of het handwiel open staat.",
            "comfort": "Positief: de kamer wordt warm, en andere ruimtes worden niet meer te warm.",
        },
        "uncontrolled_overheating": {
            "title": "Warm door de radiator zonder thermostaatkop",
            "problem": "{hours} uur per dag was het hier meer dan 1 °C warmer dan ingesteld, terwijl deze ruimte zelf geen warmte vroeg maar een andere ruimte wel. Wie stookte er toen (uren): {who}.",
            "problem_alt": "{hours} uur per dag was het hier meer dan 1 °C warmer dan ingesteld, terwijl deze ruimte zelf geen warmte vroeg maar een andere ruimte wel.",
            "cause": "De radiator zonder thermostaatkop krijgt warm water zodra de ketel voor welke ruimte dan ook brandt. Hij is er vaak zodat de cv kan rondpompen.",
            "suggestion": "Draai die radiator half dicht met het voetventiel, zodat er nog wel water doorheen kan. Beter: laat een installateur een automatisch overstortventiel (bypass) bij de ketel plaatsen; dan kan op die radiator ook een thermostaatkop.",
            "comfort": "Positief: deze ruimte wordt niet meer te warm.",
        },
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
        "mould_risk_setback": {
            "title": "Kans op schimmel op koude plekken",
            "problem": "Het koudste oppervlak (raamkozijn, hoek van een buitenmuur) komt naar schatting {hours} uur per koude dag boven 80 % luchtvochtigheid, of de kamer koelt verder af dan veilig is (laagste gemeten: {lowest} °C).",
            "problem_alt": "Het koudste oppervlak (raamkozijn, hoek van een buitenmuur) komt naar schatting {hours} uur per koude dag boven 80 % luchtvochtigheid.",
            "cause": "Als een kamer afkoelt, blijft het vocht in de lucht. Daardoor stijgt de luchtvochtigheid, vooral tegen koude ramen en buitenmuren.",
            "suggestion": "Laat deze ruimte niet verder afkoelen dan ongeveer {safe} °C, of ventileer meer zolang het koeler is (rooster open, afzuiging aan). Droog geen was in deze ruimte.",
            "suggestion_alt": "Ventileer meer zolang de ruimte koeler is (rooster open, afzuiging aan) en houd de luchtvochtigheid onder 60 %. Droog geen was in deze ruimte.",
            "comfort": "Positief: gezondere lucht en geen schimmel. Een hogere minimumtemperatuur kost wel iets meer energie.",
        },
        "humidity_high": {
            "title": "Vochtige lucht",
            "problem": "De luchtvochtigheid lag {share} % van de tijd boven 60 % (mediaan {median} %).",
            "cause": "Te weinig ventilatie, douchen of koken zonder afzuiging, of was drogen binnen.",
            "suggestion": "Ventileer meer: roosters open, afzuiging hoger na douchen of koken. Droog de was buiten of in een droger. Houdt een ventilatiesysteem het niet bij, laat het dan controleren door een installateur.",
            "comfort": "Positief: minder benauwd, minder huisstofmijt en minder kans op schimmel.",
        },
        "humidity_low": {
            "title": "Droge lucht",
            "problem": "De luchtvochtigheid lag {share} % van de tijd onder 40 % (mediaan {median} %).",
            "cause": "Koude buitenlucht bevat weinig vocht; binnen opgewarmd wordt die droog. Veel ventileren versterkt dat.",
            "suggestion": "Ventileer niet meer dan nodig, bijvoorbeeld een lagere stand als er niemand is. Planten helpen een beetje. Overweeg alleen een luchtbevochtiger als de lucht lang erg droog is, en houd die schoon.",
            "comfort": "Positief: minder droge ogen en keel. Droge lucht voelt ook iets kouder aan.",
        },
        "heat_from_neighbours": {
            "title": "Ruimte wordt warm gehouden door de rest van de woning",
            "problem": "Zonder eigen verwarming blijft de ruimte ongeveer {offset} °C warmer dan buiten.",
            "cause": "Warmte stroomt binnen uit verwarmde aangrenzende ruimtes, via een open deur of door interne warmtebronnen.",
            "suggestion": "Deze ruimte uitzetten bespaart minder dan de temperatuurdaling doet vermoeden: een deel van de warmte komt uit andere ruimtes. Een gesloten deur houdt warmte waar je hem gebruikt. Vergelijk scenario's voordat je schema's aanpast.",
            "comfort": "Geen.",
        },
    },
    "en": {
        "heating_no_effect": {
            "title": "Radiator gives no heat",
            "problem": "The thermostat asked for heat for {hours} hours, but the room stayed at {start_temp}-{max_temp} °C while {setpoint} °C was asked.",
            "cause": "No hot water reaches the radiator: a stuck valve pin under the thermostat head, air in the radiator, or a closed hand or lockshield valve. Meanwhile the boiler runs for nothing and warms rooms with a radiator without thermostat head.",
            "suggestion": "Feel whether the radiator gets warm while heat is asked. If not: take the thermostat head off and check that the pin underneath moves freely, bleed the radiator, and check that the hand valve is open.",
            "comfort": "Positive: the room becomes warm, and other rooms no longer overheat.",
        },
        "uncontrolled_overheating": {
            "title": "Warm because of the radiator without thermostat head",
            "problem": "For {hours} hours a day this room was more than 1 °C warmer than set, while it asked for no heat itself but another room did. Who was heating then (hours): {who}.",
            "problem_alt": "For {hours} hours a day this room was more than 1 °C warmer than set, while it asked for no heat itself but another room did.",
            "cause": "The radiator without thermostat head gets hot water whenever the boiler runs for any room. It is often there so the heating water can circulate.",
            "suggestion": "Close that radiator half with its lockshield valve, so water can still flow. Better: have an installer fit an automatic bypass valve at the boiler; then this radiator can get a thermostat head too.",
            "comfort": "Positive: this room no longer overheats.",
        },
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
    def num(v: Any) -> Any:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return v
        v = round(float(v), 1)
        text = str(int(v)) if v.is_integer() else f"{v:.1f}"
        return text.replace(".", ",") if lang == "nl" else text

    params = {k: num(v) for k, v in rec.params.items() if v is not None}

    def fmt(key: str, fallback: str) -> str:
        # Try the main template, then an alternative without optional numbers.
        for candidate in (key, f"{key}_alt"):
            template = texts.get(candidate)
            if not template:
                continue
            try:
                return template.format(**params)
            except (KeyError, IndexError, ValueError):
                continue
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
