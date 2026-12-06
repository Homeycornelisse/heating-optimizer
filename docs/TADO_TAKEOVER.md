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
- **Terugleescontrole**: minstens 10 minuten na de schrijfactie, en alleen
  op een meting die daarna binnenkwam (`last_reported` van de climate).
  tado meldt zich op 6 december om de 5 tot 30 minuten. Komt er een uur
  lang geen nieuwe meting, dan volgt de melding "geen gegevens"
  (`VERIFY_STALE_AFTER` in `const.py`).
- **Dagbudget standaard 500**: het account heeft Auto-Assist (20.000 per
  dag), dus dat past ruim. Met verversen elke 2 uur kost één kamer 12 schrijfacties per
  dag; vijf kamers dus zo'n 60 plus wijzigingen. Zonder Auto-Assist (100 per
  dag, gedeeld met de polls van HA zelf) past dat niet: dan is lokaal
  schrijven nodig.
- **Lokaal schrijven via HomeKit** is nog niet instelbaar per kamer. Een
  kamer werkt lokaal als je zijn HomeKit-climate als thermostaat kiest, maar
  dan zonder timer-terugval. Wacht op de open vraag of de knoppen V3+ zijn.
- **Schatting boven 21 °C** voor de laagste veilige temperatuur wordt niet
  gebruikt (dan de harde ondergrens), zoals in de bestaande regeling: de lucht
  is dan te vochtig om het met stoken op te lossen.

## Live testplan

Schaduw is in dit huis geen optie: met de optimizer op Schaduw staat alles op
het tado-vangnet van 15 °C. Daarom direct naar Actief; het CSV-log en het
logboek lopen in Actief net zo goed.

1. Update, zet Slaapkamer (en eventueel Gang) op Comfort of Eco: kamers
   waarvan de oude schakelaar uit stond, komen op Bewaken en krijgen dan
   alleen hun veiligheidsgrens.
2. Controleer na een uur `config/heating_optimizer/control_log.csv` (laatste
   2000 regels ook in de diagnose-export): per kamer stand, grens, wat de
   optimizer schrijft en de werkelijke tado-waarde. Bestaande
   MANUAL-overlays worden bij de eerste cyclus stil overgenomen.
3. Controleer het logboek op "gewijzigd van buiten" en "overlay van een ander
   systeem": met Homey LAB uit horen daar geen regels te verschijnen.
4. Dodemansknop: zet de hoofdschakelaar op Uit (of stop HA) en controleer
   dat elke kamer binnen 180 minuten terugvalt op 15 °C.
5. Uit: zet één kamer op Uit (melding, kraan uit), daarna op Bewaken (binnen
   één minuut een overlay met timer op de grens).
6. Draai een kraan met de hand: 2 uur respect, regel in het logboek, daarna
   hervat. Draai hem onder de grens: direct teruggezet en een melding.
7. Houd "Schrijfacties vandaag" in de gaten tegen het budget (500; met
   Auto-Assist ruim voldoende).

Acceptatie na 7 dagen Actief: geen kamer onder zijn veiligheidsgrens
(behalve op Uit), geen MANUAL-overlay buiten kamers op Uit, minder dan 78
ketelstarts per dag.

## Verbruiksvergelijking

Rekenwerk in `heating_core/analytics/use_week.py` (`week_against_model`,
`since_against_model`, `uncertainty_m3`), getest in
`tests/core/test_use_week.py`.

- **Venster**: de laatste 7 volle dagen, schuivend. De kaart noemt de data.
- **Sinds de laatste wijziging**: alle dagen vanaf "Verbruik vergelijken
  vanaf" (standaard de eerste dag op Actief) tegen hetzelfde model. Dit is
  het getal om op te sturen; een schuivende week mengt dagen voor en na een
  wijziging.
- **Onzekerheid**: de grootste van de spreiding op de leerdagen en de fout
  op onbekende dagen (`validation_error_pct`, bij jou 44,7 %). Met
  σ ≈ 1,25 × MAE is de 95 %-band van n dagen `1,96 × 1,25 × MAE × √n`.
  Bij 44,7 % en 3 m³ per dag is dat over 7 dagen ±9 m³ (±41 %), over 30
  dagen ±18 m³ (±20 %): pas na een paar weken zegt een verschil iets.
- **Woningwijziging**: "Warm water op ketel uit sinds" wordt bij elke
  vergelijking gemeld die later eindigt dan het model. Het model kent die
  wijziging niet; de besparing ervan telt mee maar is niet van de regeling.
- **Verdeling, geschat**: geen meter meet gas per ruimte; de verdeling
  volgt de uren warmtevraag.
