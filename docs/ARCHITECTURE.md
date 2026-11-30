# Architectuur

## Overzicht

```
Home Assistant                     Toekomst: Homey-app
──────────────                     ───────────────────
recorder (history + statistics)    Insights / capabilities
        │                                   │
adapters/ha_recorder.py            homey-adapter (fase 4)
        │   vertaalt naar standaardmodellen  │
        └───────────────┬───────────────────┘
                        ▼
              heating_core  (pure Python, geen HA-imports)
   models · validation · thermal · analytics · pricing · recommendations
                        │
                  engine.analyze_home()  →  HomeResult
                        │
coordinator.py → sensor.py / binary_sensor.py / diagnostics.py / export
```

## Mappen

```
heating-optimizer/
├── custom_components/heating_optimizer/   ← wat HACS installeert
│   ├── __init__.py          setup, services (refresh, export_report)
│   ├── manifest.json
│   ├── config_flow.py       woning-wizard, opties, ruimtes als subentries
│   ├── coordinator.py       periodieke analyse
│   ├── const.py
│   ├── entity.py            basisentiteiten, apparaten per woning/ruimte
│   ├── sensor.py
│   ├── binary_sensor.py
│   ├── diagnostics.py       geanonimiseerd
│   ├── recommendation_texts.py   NL/EN adviesteksten
│   ├── services.yaml · icons.json · strings.json · translations/
│   ├── adapters/ha_recorder.py   HA → standaardmodellen
│   └── heating_core/        onafhankelijke rekenkern
│       ├── models/          Sample, TimeSeries, Value, Recommendation, config
│       ├── validation/      datakwaliteit, eenheden, tellerresets
│       ├── thermal/         segmenten, RC-model, kamerprofiel
│       ├── analytics/       energiesignatuur woning, graaduren
│       ├── pricing/         kosten, rendement, COP, gassplitsing
│       ├── recommendations/ regels
│       ├── forecasting/     (fase 3, leeg)
│       ├── engine.py        orkestratie
│       └── report.py        JSON/CSV
├── frontend/dashboard_nl.yaml
├── tests/core/              rekenkern, zonder Home Assistant
├── tests/integration/       met pytest-homeassistant-custom-component
└── docs/
```

### Afwijking van de voorlopige structuur

De opdracht noemde `heating_core/` naast `custom_components/`. HACS
installeert alleen `custom_components/<domein>/`. Een map ernaast zou dus
niet worden meegeleverd. Daarom staat de kern **binnen** de integratiemap.
De kern importeert niets uit Home Assistant (afgedwongen door de
core-tests, die zonder HA draaien) en gebruikt alleen de standaardbibliotheek.
Daardoor zijn er ook geen `requirements` in `manifest.json`.

Als de kern later als los Python-pakket op PyPI komt (voor de Homey-brug),
kan de map ongewijzigd worden verplaatst. Alleen de imports in de adapter
veranderen.

## Ontwerpkeuzes

- **Model en regeling zijn gescheiden door een geschiktheidsniveau.** Een
  geleerd model is "informatief" of "regelwaardig" (`HeatingLimitFit.fitness`);
  alleen een regelwaardig model mag iets sturen, en geen veiligheidsfunctie
  hangt van een model af (`docs/CONTROL_SAFETY.md`, `docs/VALIDATION.md`).
- **Referentiemodellen zijn versies, geen variabelen.** Eén keer vastgelegd,
  nooit stilletjes bijgewerkt; vervangen alleen bewust, met reden, en het oude
  blijft bewaard.

**Ruimtes als config-subentries.** Elke ruimte is een subentry met een eigen
"Ruimte toevoegen"- en "Opnieuw configureren"-knop op de integratiepagina.
Entiteiten en het ruimte-apparaat horen bij die subentry en verdwijnen netjes
als je de ruimte verwijdert. Basis is een bestaand HA-gebied. De wizard stelt
entiteiten voor uit dat gebied (thermostaat, temperatuur, vocht, ramen,
aanwezigheid, vermogen en een warmtevraagpercentage op het thermostaat-
apparaat).

**Geen dubbele opslag.** De integratie bewaart geen meetdata. Elke analyse
leest uit de recorder:

- Gedetailleerde states: maximaal 10 dagen en nooit meer dan
  `purge_keep_days`.
- Langetermijnstatistieken (uurgemiddelden en uurverbruik): 90 dagen. Die
  aggregeert de recorder al.
- Eén query voor alle entiteiten zonder attributen, één voor climate-
  entiteiten met attributen, en één statistiekquery per type.

Grote attributen (adviezen, segmenten) staan in `_unrecorded_attributes`, zodat
ze de database niet laten groeien. Kamerprofielsensoren hebben
`state_class: measurement` voor de historische ontwikkeling. Kosten- en
gassensoren hebben geen state_class: hun bron (de meter) heeft al
statistieken.

**Eventloop.** Recorderqueries draaien in de recorder-executor
(`get_instance(hass).async_add_executor_job`). De analyse draait in de
algemene executor. Typisch: 0,4 s voor 5 ruimtes met 10 dagen 5-minutendata.

**Herstart.** De eerste analyse start 60 s nadat Home Assistant volledig is
opgestart (`async_at_started`), zodat de opstart niet wordt vertraagd. Tot
dan zijn waarden `unknown`. Omdat alles uit de recorder komt, is er geen
toestand die bij een herstart verloren gaat.

**Tijdzones.** Alle tijden in de kern zijn UTC. "Vandaag" en "deze maand"
worden bepaald met de tijdzone van Home Assistant, ook rond de overgang naar
zomer- en wintertijd (getest).

**Live versus periodiek.** `binary_sensor` voor verwarming actief en
warmtevraag volgen bronentiteiten direct via state-events. Analysesensoren
vernieuwen elk analyse-interval (standaard 30 min, instelbaar).

**Zijbalk-tab.** `panel.py` registreert via `panel_custom` een webcomponent
(`frontend/heating-optimizer-panel.js`) die de integratie zelf serveert. Geen
bouwstap en geen externe bibliotheken. De tab haalt de analyse op met het
WebSocket-commando `heating_optimizer/result` (`websocket.py`) en de
grafiekdata met de standaard history-API van Home Assistant. Hij kan alleen
de eigen `refresh`-service aanroepen.

**Lezen standaard, regelen alleen op verzoek.** Zolang de select
"Automatische regeling" op *uit* of *schaduw* staat (standaard: uit), roept
de integratie geen enkele service aan (getest). In de stand *actief* roept
`control.py` uitsluitend `climate.set_temperature` aan (eventueel met
`hvac_mode: heat`) voor ruimtes met een comfortschema en een ingeschakelde
ruimteschakelaar. De beslissing komt uit de pure functie
`heating_core.control.decide()`. Veiligheid: setpoint tussen ondergrens en
maximum, minimale tijd tussen wijzigingen per ruimte, daglimiet voor de hele
woning, pauze bij een handmatige wijziging (andere context en andere waarde
dan de laatste opdracht) tot het volgende schemamoment, en niets doen bij
een onbereikbare thermostaat of onbekend schema. Met een losse kamersensor stuurt
de regeling de thermostaat een gecompenseerde opdracht (kamerdoel plus het
meetverschil van de thermostaat, begrensd). Elke actie gaat naar het
logboek in de tab en naar het event `heating_optimizer_control_action`.
Instellingen zijn gewone entiteiten (select, switch, number) die hun waarde
herstellen na een herstart.

**Geen netwerk.** Geen cloud, geen telemetrie, geen externe requests. De
integratie heeft `iot_class: calculated`.

## Adaptercontract (voor een Homey-implementatie)

Een adapter levert per analyse:

| Model | Inhoud |
|---|---|
| `HomeConfig` | warmtebron, rendement, prijzen, meters, ruimtes |
| `RoomData` per ruimte | `TimeSeries` voor temperatuur, doeltemperatuur (`None` = uit), warmtevraag (bool), vocht, ramen (bool), buiten, uurgemiddelden, vermogen |
| `HomeData` | gasmeterstanden, uurverbruik gas, uren met warmtevraag, prijzen (vast of `TimeSeries`), comfortgrenzen |

Regels: tijdstempels zijn timezone-aware UTC; `None` betekent onbekend;
waarden in °C, kWh, m³ en W. `engine.analyze_home(HomeData)` geeft een
`HomeResult` terug met `as_dict()` voor serialisatie.

Een Homey-app is TypeScript. Twee routes: de kern porten (de rekenkern is
klein en volledig getest, dus de tests dienen als specificatie), of de kern
als lokale Python-dienst draaien. De keuze hoort bij fase 4.
