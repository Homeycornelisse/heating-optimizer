# Naslag

Wat Heating Optimizer allemaal aanmaakt, hoe vaak hij bijwerkt, voorbeelden
voor je eigen automatiseringen, en wat hij (nog) niet kan.

## Hoe vaak wordt alles bijgewerkt?

| Wat | Hoe vaak |
|---|---|
| **Analyse** (opwarmsnelheid, gas, kosten, adviezen, score) | Elke 30 minuten (instelbaar, minimaal 5). De eerste analyse start één minuut nadat Home Assistant is opgestart. De analyse leest de geschiedenis uit de recorder: de laatste 10 dagen in detail, en uurstatistieken voor de langere termijn. |
| **Regeling** (thermostaten zetten) | Elke minuut, en meteen als een thermostaat, raam, deur, aanwezigheidssensor, persoon of schema verandert. |
| **Warmtevraag en "verwarming actief"** | Direct, ze volgen je thermostaten. |
| **Warm water leren** | Eens per uur, uit de uurstatistieken van de laatste 4 weken. |
| **Ketelkaart** | Bij het openen van het paneel, over de laatste 24 uur. |
| **Herstelmeldingen** (Reparaties) | Ontbrekende entiteiten na elke analyse; een andere automatisering op een thermostaat zodra die iets verandert. |

Zolang er nog geen analyse is, staan sensoren op "onbekend" en niet op 0:
een onbekende waarde is eerlijker dan een verzonnen getal.

## Alle entiteiten

Bij de integratie hoort één apparaat "Heating Optimizer" voor het hele huis,
en per ruimte een apparaat "Heating Optimizer <ruimte>". Entiteiten met
*(uit)* staan standaard uit; zet ze aan via het apparaat als je ze wilt
gebruiken. In het paneel zie je ze altijd.

### Hele huis

| Entiteit | Wat het is |
|---|---|
| Gas vandaag | Gemeten gasverbruik sinds middernacht (m³). |
| Verwarmingsgas vandaag (geschat) | Het deel van het gas dat naar verwarming ging, de rest is warm water en koken. |
| Verwarmingskosten vandaag / deze maand | In euro. |
| Totale gaskosten deze maand | Alles samen. |
| Kosten per kWh warmte | Wat één kWh warmte je kost met je huidige prijs en rendement. |
| Omslagpunt COP | Vanaf welke COP een warmtepomp goedkoper is dan je gasketel. |
| Warmteverliescoëfficiënt woning | Hoeveel watt het huis verliest per graad verschil met buiten (W/K). |
| Stookgrens | Buitentemperatuur waarboven jouw huis geen verwarming nodig heeft, geleerd uit gas en buitentemperatuur. Bepaalt wanneer het zomer is. |
| Geschatte stookkosten per seizoen | Voor een normaal stookseizoen. |
| Besparingspotentieel | Wat de adviezen samen naar schatting opleveren. |
| Gemeten besparing (% en geld) | Weer-gecorrigeerd verbruik sinds de regeling aan staat, vergeleken met daarvoor. |
| Datakwaliteit | Hoe compleet en betrouwbaar de metingen zijn (diagnose). |
| Meetdekking stookscore | Welk deel van de stookscore echt gemeten is (%); de betrouwbaarheid en wat ontbreekt staan in de attributen (diagnose). |
| Adviezen | Aantal open adviezen; de adviezen zelf staan in de attributen. |
| Laatste analyse | Tijdstip (diagnose). |
| Verwarming actief | Aan zodra een ruimte warmte vraagt. |
| Dataprobleem | Aan als een sensor vastloopt of ontbreekt (diagnose). |
| Automatische regeling | Uit, Schaduw of Actief. |
| Seizoen | Automatisch, stookseizoen of zomer. |
| Maximumtemperatuur, minimale tijd tussen wijzigingen, maximaal aantal wijzigingen per dag, standaard voorverwarmtijd, maximale sensorcompensatie | Instellingen van de regeling. |

### Per ruimte

| Entiteit | Wat het is |
|---|---|
| Regelaar | De doeltemperatuur die de regeling nu wil, met de reden als attribuut. |
| Warmtevraag | Aan als de thermostaat warmte vraagt. |
| Opwarmsnelheid / Afkoelsnelheid | Graden per uur, geleerd uit je eigen metingen. |
| Opwarmtijd | Hoe lang opwarmen van eco naar comfort duurt. |
| Hersteltijd per graad *(uit)* | Minuten per graad opwarmen. |
| Thermische tijdconstante *(uit)* | Hoe traag de ruimte reageert (uren). |
| Warmte uit rest van woning *(uit)* | Hoeveel graden de ruimte boven buiten blijft zonder eigen verwarming. |
| Temperatuurstabiliteit *(uit)* | Hoeveel de temperatuur schommelt. |
| Afwijking van doeltemperatuur | Gemiddeld verschil met wat gevraagd was. |
| Doorschieting | Hoeveel de ruimte boven het doel uitkomt. |
| Verwarmingsuren per dag | Hoe lang de ruimte warmte vraagt. |
| Warmteverliescoëfficiënt | Alleen met een energiemeting per ruimte (W/K). |
| Tijd met gezonde luchtvochtigheid | Deel van de tijd tussen 40 en 60 %. |
| Schimmelrisico op koude plekken | Uren per koude dag met risico. |
| Laagste veilige kamertemperatuur | Lager zakken geeft schimmelrisico. |
| Effect ventilatie op warmteverlies *(uit)* | Hoeveel sneller de ruimte afkoelt bij hoge ventilatie. |
| Datakwaliteit, Adviezen | Zoals bij het hele huis. |
| Automatische regeling, Compenseren met kamersensor, Verwarmen bij aanwezigheid, Lager bij afwezigheid | Schakelaars. |
| Comforttemperatuur, Ecotemperatuur, Toegestane daling, Maximaal omlaag, Aanwezig na, Afwezig na, Raam/deur open: verwarming lager na | Instellingen (alleen de relevante: aanwezigheid alleen met een aanwezigheidssensor, raam alleen met raamsensoren). |

### Acties

| Actie | Wat het doet |
|---|---|
| `heating_optimizer.refresh` | Analyse nu opnieuw draaien. |
| `heating_optimizer.export_report` | Rapport als JSON en/of CSV naar `config/heating_optimizer/`; geeft de bestandsnamen terug. |

### Event

Elke handeling van de regeling stuurt het event
`heating_optimizer_control_action` met `room`, `action` (bijvoorbeeld
`set`, `paused`, `protect`), `setpoint`, `reason` en `details`.

## Voorbeelden

**Melding als de regeling een ruimte pauzeert omdat iemand de thermostaat
aanpaste:**

```yaml
triggers:
  - trigger: event
    event_type: heating_optimizer_control_action
    event_data:
      action: paused
actions:
  - action: notify.mobile_app_telefoon
    data:
      message: >-
        {{ trigger.event.data.room }} is gepauzeerd
        ({{ trigger.event.data.reason }}).
```

**Regeling op schaduw zetten als je op vakantie gaat, en daarna weer
actief:**

```yaml
triggers:
  - trigger: state
    entity_id: input_boolean.vakantie
actions:
  - action: select.select_option
    target:
      entity_id: select.heating_optimizer_automatische_regeling
    data:
      option: "{{ 'shadow' if trigger.to_state.state == 'on' else 'active' }}"
```

**Badkamer tijdelijk warmer:** zet de comforttemperatuur met
`number.set_value` op `number.heating_optimizer_badkamer_comforttemperatuur`.
Laat de verwarming zelf met rust: Heating Optimizer bepaalt de thermostaat.

**Dashboardkaart met de belangrijkste waarden:**

```yaml
type: entities
entities:
  - sensor.heating_optimizer_verwarmingskosten_vandaag
  - sensor.heating_optimizer_gemeten_besparing
  - binary_sensor.heating_optimizer_verwarming_actief
  - select.heating_optimizer_automatische_regeling
```

De entiteitnamen hangen af van je taal en ruimtenamen; kijk ze na bij het
apparaat.

## Ketelpagina (0.18.0-beta.2)

Paneel → Instellingen → Ketel. Over de laatste 24 uur, dezelfde analyse als
het installatieonderdeel van de stookscore (`docs/CALCULATIONS.md` §12a-12d).

| Onderdeel | Betekenis |
|---|---|
| Ketel nu | brander aan (geschat), pomp met brander uit, of stand-by |
| Branderstarts (geschat) | gefilterde starts; daaronder het ruwe aantal drempelovergangen. Met een brandersignaal: *Branderstarts* (bevestigd) |
| Brandduur, mediane brandduur | totaal en mediaan; het gemiddelde staat er apart bij |
| Pomp actief | ketel actief en de tijd zonder brander |
| Warm water | waarschijnlijk + mogelijk (tijdens warmtevraag); *onbekend* zonder bruikbare watergegevens |
| Pendelen | geen / vermoedelijk / herhaald / te weinig gegevens / **geen oordeel: detectie onbetrouwbaar** |
| Betrouwbaarheid detectie | hoog / redelijk / laag / onvoldoende, met redenen; onzekere getallen zijn gemarkeerd |
| Mogelijke oorzaken | advies + schaduwschatting; verandert niets |
| Gas en kosten deze maand | totaal, verwarming (band), rest, tarief, methode |

Elke sectie heeft "Hoe is dit berekend?".

Instellingen van de ketel (websocket `heating_optimizer/boiler_save`):
`power_entity`, `burner_entity`, `run_threshold`, `run_off_threshold`,
`burner_threshold`, `burner_off_threshold`, `confirm_seconds`,
`bridge_seconds`, `water_entity`, `water_kind` (`auto`, `meter_m3`,
`meter_l`, `flow_l_min`, `flow_l_h`, `flow_m3_h`), `dhw_signal_entity`,
`min_input_kw`, `max_input_kw`, plus de bestaande velden. Opslaan rekent de
score opnieuw uit. `heating_optimizer/boiler` geeft naast de oude velden
`analysis`, `causes` en `gas`.

`heating_optimizer.refresh` vraagt een nieuwe analyse aan (incl. ketel) en laat
de warmwatergewoontes opnieuw leren. De dagwaarden ("vandaag") worden
daarnaast om 00:00:45 lokale tijd ververst.

## Bekende beperkingen

- **Eén baas per thermostaat.** Stuurt een andere automatisering dezelfde
  thermostaat (bijvoorbeeld "alles uit als ik wegga"), dan werken ze elkaar
  tegen. Heating Optimizer pauzeert de ruimte en meldt het onder
  Reparaties. Gebruik liever de afwezigheidsstand van Heating Optimizer.
- **Hij zet alleen doeltemperaturen.** Ketelinstellingen (stooklijn,
  maximale aanvoertemperatuur, warmwatertemperatuur) raakt hij nooit aan.
  Warm water schakelt hij alleen aan/uit als je dat instelt.
- **Geen aanvoertemperatuur via Tado.** De Tado-integratie geeft de
  aanvoertemperatuur van OpenTherm niet door; daarvoor is een losse sensor
  nodig.
- **Ruimtes die niet zijn toegevoegd** tellen niet mee in de splitsing van
  het gas: voeg alle verwarmde ruimtes toe.
- **Leren kost tijd.** Opwarmsnelheid en warmteverlies hebben een paar
  dagen met verwarmen en afkoelen nodig; warm water leren een week. Tot dan
  gebruikt hij voorzichtige standaardwaarden.
- **Een radiator zonder thermostaatkop** kan hij niet regelen, alleen
  meten en eromheen werken.
- **Eén huis per Home Assistant.**
- **De thermostaat zelf regelt het laatste stukje.** Heating Optimizer
  bepaalt het doel; hoe hard de radiator daarvoor open gaat, beslist de
  thermostaat (bij Tado het percentage "verwarmen").
