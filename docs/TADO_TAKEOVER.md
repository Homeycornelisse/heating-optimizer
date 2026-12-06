# Volledige overname van tado

Spec van 6 december 2026. Heating Optimizer wordt de enige regelaar van de
verwarming; tado voert alleen uit. Aanleiding: drie systemen stuurden
tegelijk dezelfde kranen (de HA-optimizer, de Homey-app op Homey LAB en het
tado-schema), met kamers die vastzaten op 15 °C, blokken van 30 minuten op
18 °C in de slaapkamer en 78 ketelstarts per dag.

## Architectuur

Elke kraan heeft twee lagen. Onderaan het tado-schema als vangnet (eenmalig
door de gebruiker op 15 °C constant gezet; de optimizer verandert het nooit).
Daarboven een overlay met timer die de optimizer steeds ververst. Stopt de
optimizer, dan lopen de timers af en valt elke kamer binnen de overlayduur
(standaard 180 minuten) terug op het schema.

| Onderdeel | Waar |
|---|---|
| Veiligheidsgrens, ratel, standkeuze, budget (puur, getest) | `heating_core/control/takeover.py`, `tests/core/test_takeover.py` |
| Regellus, schrijven, ingrepen, bewaking, CSV | `control.py`, `tests/integration/test_takeover.py` |
| Stand per kamer (vervangt de schakelaar "Automatische regeling") | `select.py` (`RoomModeSelect`) |
| Sensoren veiligheidsgrens, hervat om, schrijfacties vandaag | `sensor.py` |
| Knop "Nu hervatten" | `button.py` |
| Instellingen | `number.py`: overlayduur, hervatten na, dagbudget, uur waarop de grens mag zakken, harde ondergrens per kamer |
| Meldingen | `notifier.py` (6 nieuwe soorten, cooldown 6 uur per kamer en soort) |
| HA-logboek | `logbook.py` |

## Standen

| Stand | Schrijft | Als HA uitvalt |
|---|---|---|
| Comfort / Eco (automatisch) | `max(gewenst, grens)` met timer | terug naar tado-schema |
| Bewaken | de grens, met timer | idem |
| Uit | eenmalig `off` (overlay zonder einde) | blijft uit |

Comfort en Eco zijn samen "automatisch": het schema, aanwezigheid en ramen
bepalen welke van de twee actief is, en de select toont dat. Kies je zelf
Comfort of Eco terwijl het schema iets anders zegt, dan geldt die keuze tot
het volgende schemamoment. Een nieuwe kamer start op Bewaken. Bij de update
wordt de oude schakelaar overgenomen: aan wordt automatisch, uit wordt
Bewaken.

## Schrijven naar tado

De geïnstalleerde HA-versie (gecontroleerd op 6 december) heeft geen
overlay-type in `climate.set_temperature`; de optimizer gebruikt daarom
`tado.set_climate_timer` met `time_period`. Andere thermostaten krijgen
`climate.set_temperature` zonder timer en dus zonder terugval.

tado toont in HA niet of een overlay een timer heeft of hoe lang hij nog
loopt (`state: heat` = overlay, `auto` = schema). De optimizer houdt zijn
eigen timers zelf bij en bewaart ze over herstarts heen. Een kamer in `heat`
zonder lopende eigen timer heet "overlay van een ander systeem".

## Afwijkingen van de spec, met reden

- **Ratel zakt naar `max(laagste voorstel, huidige waarde)`**, niet naar het
  laagste voorstel van de dag. Zakken naar een dip van gisteren die al voorbij
  is, wordt bij de volgende cyclus meteen weer verhoogd: twee schrijfacties
  voor niets.
- **Raam open, iedereen weg en een expliciete keuze van de gebruiker**
  breken de minimale tijd tussen wijzigingen nog steeds, zoals in de oude
  regeling (spec regel 2: "blijft werken zoals nu"). Alleen gewone
  correcties wachten.
- **Een wijziging binnen 2 minuten na een eigen schrijfactie** wordt niet
  weggegooid maar een cyclus later opnieuw beoordeeld.
- **Terugleescontrole na 10 minuten** (ongeveer twee pollcycli van de
  tado-integratie). Is dat te kort, dan geeft het valse meldingen; verhogen
  in `const.py` (`VERIFY_AFTER`).
- **Dagbudget standaard 500**: de open vraag over Auto-Assist is nog niet
  beantwoord. Met verversen elke 2 uur kost één kamer 12 schrijfacties per
  dag; vijf kamers dus zo'n 60 plus wijzigingen. Zonder Auto-Assist (100 per
  dag, gedeeld met de polls van HA zelf) past dat niet: dan is lokaal
  schrijven nodig.
- **Lokaal schrijven via HomeKit** is nog niet instelbaar per kamer. Een
  kamer werkt lokaal als je zijn HomeKit-climate als thermostaat kiest, maar
  dan zonder timer-terugval. Wacht op de open vraag of de knoppen V3+ zijn.
- **Schatting boven 21 °C** voor de laagste veilige temperatuur wordt niet
  gebruikt (dan de harde ondergrens), zoals in de bestaande regeling: de lucht
  is dan te vochtig om het met stoken op te lossen.

## Live testplan (voordat Actief aan mag)

1. Zet de hoofdschakelaar op Schaduw en laat 3 dagen lopen.
   `config/heating_optimizer/control_log.csv` krijgt per kamer en per minuut:
   stand, grens, wat de optimizer zou schrijven, de werkelijke tado-waarde en
   of hij geschreven had. De laatste 2000 regels staan ook in de
   diagnose-export.
2. Controleer het logboek op "gewijzigd van buiten" en "overlay van een ander
   systeem". Met Homey LAB op Schaduw horen daar na het opruimen van de
   MANUAL-overlays van 4 december geen regels meer te verschijnen.
3. Dodemansknop: zet in Actief de hoofdschakelaar op Uit (of stop HA) en
   controleer dat elke kamer binnen 180 minuten terugvalt op 15 °C.
4. Uit: zet één kamer op Uit (melding, kraan uit), daarna op Bewaken (binnen
   één minuut een overlay met timer op de grens).
5. Draai een kraan met de hand: 2 uur respect, regel in het logboek, daarna
   hervat. Draai hem onder de grens: direct teruggezet en een melding.
6. Houd "Schrijfacties vandaag" in de gaten tegen het budget.

Acceptatie na 7 dagen Actief: geen kamer onder zijn veiligheidsgrens
(behalve op Uit), geen MANUAL-overlay buiten kamers op Uit, minder dan 78
ketelstarts per dag.

## Nog niet gebouwd

Het deel "Verbruiksvergelijking" van de spec (labels van het weekvenster,
uitsplitsing per dag, "verdeling, geschat", hernoemen van warm water, meting
"sinds laatste wijziging", betrouwbaarheid bij elk percentage, datum warm
water uit als woningwijziging) is een apart onderdeel en volgt los.
