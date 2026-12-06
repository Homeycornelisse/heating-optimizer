# Veiligheid van de automatische regeling

Risicoanalyse van de automatische regeling (`control.py`,
`heating_core/control/controller.py`). Uitgangspunten:

- Heating Optimizer zet alleen **doeltemperaturen** van thermostaten (en,
  als je dat kiest, warm water aan/uit). Ketelinstellingen, warmwater-
  temperaturen, hygiëneprogramma's (legionella) en beveiligingen van ketel of
  thermostaat worden nooit aangestuurd.
- Bij twijfel liever verwarmen dan niet: een ontbrekend gegeven mag nooit
  leiden tot "verwarming uit".
- Geen enkele veiligheidsfunctie hangt af van een statistisch model. De
  geleerde stookgrens stuurt alleen de zomerstand, en alleen als het model
  regelwaardig is; ook dan blijft de comfortbewaking werken.
- Handmatige bediening blijft altijd mogelijk: een wijziging met de hand
  (app, thermostaat, Home Assistant) wordt 2 uur gerespecteerd (instelbaar),
  behalve als hij onder de veiligheidsgrens ligt.
- De optimizer is de enige schrijver. Op tado schrijft hij alleen overlays
  met een timer; het tado-schema (15 °C) is het vangnet als Home Assistant
  uitvalt. Zie "Volledige overname van tado" hieronder.
- De gewenste kamertemperatuur (`setpoint`) en de opdracht aan de
  thermostaat (`command`, met sensorcompensatie) zijn twee aparte getallen;
  de opdracht blijft altijd binnen het minimum en maximum van de thermostaat.

## Per foutscenario

| Scenario | Detectie | Terugval | Wat de gebruiker ziet | Hervatten | Tests |
|---|---|---|---|---|---|
| Temperatuursensor onbeschikbaar | geen waarde, of status `unavailable` | regelen op de thermostaat zelf; zonder thermostaatmeting: standaard voorverwarmtijd | in de ruimtekaart staat waarop geregeld wordt; melding "Dataprobleem" | zodra de sensor weer waarden geeft | `test_external_sensor_compensation`, `test_unknown_room_temperature_uses_default_preheat`, `test_no_compensation_when_stale_window_or_missing` |
| Sensor vastgelopen (zelfde waarde, lege batterij) | geen verandering langer dan de drempel; vlakke lijn in de analyse | sensor telt niet mee in het gemiddelde; compensatie uit | "sensor onbetrouwbaar", batterij-icoon, melding (als ingesteld) | zodra hij weer verandert | `test_average_of_all_heads_and_sensors`, `test_no_compensation_when_stale_window_or_missing` |
| Thermostaat onbeschikbaar (o.a. cloud/internet weg) | status `unavailable`/`unknown` | geen opdracht naar die ruimte; andere ruimtes gaan door | reden "thermostaat niet bereikbaar" | automatisch zodra hij terug is | `test_failed_command_does_not_stop_the_loop_and_unavailable_thermostat_recovers`, `test_does_nothing_without_schedule_or_thermostat` |
| Opdracht mislukt / API-limiet | uitzondering bij de service-aanroep; terugleescontrole na 10 minuten | fout gelogd, volgende ruimte gaat door; geen herhaalstorm (minimale tijd tussen wijzigingen, daglimiet per kamer, dagbudget); één nieuwe poging als de kraan de waarde niet overneemt | regel "fout" of "niet overgenomen", melding | volgende ronde (elke minuut) | `test_failed_command_does_not_stop_the_loop_and_unavailable_thermostat_recovers`, `test_room_mode_monitor_and_daily_limit`, `test_write_not_taken_over_is_retried_once_then_reported`, `test_budget_only_lets_limit_raises_through` |
| Home Assistant herstart | start van de integratie | 15 minuten geen opdrachten (behalve raam/weg/zomer) tot de eerste analyse er is; instellingen worden hersteld | niets bijzonders | na de eerste analyse | `test_no_commands_before_first_analysis`, `test_mode_and_settings_survive_restart` |
| Integratie herladen | herladen | als herstart; thermostaten blijven tot dan op hun laatste stand | niets bijzonders | direct | `test_setup_analysis_and_entities` (laden/ontladen) |
| Andere automatisering stuurt dezelfde thermostaat | wijziging met de context van een automatisering | ruimte pauzeert 2 uur; onder de veiligheidsgrens wordt de grens direct teruggezet | melding onder Reparaties met de naam van de automatisering; reden "aangepast door een andere automatisering" | volgend schemamoment, of na thuiskomst als het gebeurde terwijl iedereen weg was | `test_change_by_automation_is_named`, `test_thermostat_switched_off_while_away_resumes_when_home` |
| Handmatige wijziging | andere doelwaarde of stand dan de optimizer schreef, niet binnen 2 minuten na een eigen schrijfactie, niet het aflopen van de eigen timer | ruimte pauzeert 2 uur (instelbaar); onder de veiligheidsgrens wordt de grens direct teruggezet | logregel met oude en nieuwe waarde (ook in het HA-logboek), sensor "Hervat om", knop "Nu hervatten", melding als het onder de grens was | na 2 uur of met de knop | `test_manual_change_pauses_the_room`, `test_manual_change_is_respected_for_two_hours`, `test_manual_change_below_the_limit_is_restored_at_once`, `test_own_timer_running_out_is_not_a_manual_change` |
| Tweede schrijver (app, Homey, schema) | wijziging van buiten; tado-overlay die niet van de optimizer is | in Schaduw alleen gelogd; in Actief neemt de optimizer de kraan na de pauze over | logregel "gewijzigd van buiten" of "overlay van een ander systeem", melding in Actief | n.v.t. | `test_shadow_logs_changes_from_elsewhere_and_writes_the_csv` |
| Onjuiste aanwezigheid | sensor onbekend of twijfel | "weet niet" verandert niets; raam en afwezigheid gaan voor; met meerdere sensoren telt elke sensor die iemand ziet | aanwezigheidsicoon met vraagteken | vanzelf | `test_presence_not_sure_yet_changes_nothing`, `test_window_and_away_beat_presence`, `test_several_presence_sensors_any_one_keeps_the_room_occupied` |
| Onbetrouwbare weersgegevens | geen buitentemperatuur | seizoen blijft stookseizoen; geen zomerstand op aanname | "nog geen oordeel" bij het seizoen | zodra er weer gegevens zijn | `test_summer_season_keeps_heating_down` (deel: geen buitendata → stookseizoen) |
| Onbetrouwbaar model (stookgrens) | validatiefout > 25 %, band > 2 °C, recente structuurbreuk | vaste grens 14,5/16,5 °C voor de zomerstand | "Ter informatie: nog niet betrouwbaar genoeg …" | zodra het model regelwaardig is | `test_summer_switch_uses_the_learned_limit_only_when_fit_for_control`, `test_change_detected_on_the_right_day_and_not_fit_for_control` |
| Zomerstand terwijl een kamer te koud is | kamer > 1,5 °C onder comfort in comforttijd | toch verwarmen tot comfort | reden "zomer, maar de kamer is te koud" | vanzelf | `test_summer_still_heats_a_room_that_is_too_cold` |
| Omschakelen zomer ↔ stookseizoen | 72-uurs gemiddelde met hysterese | geen heen-en-weer schakelen door één warme dag | seizoen in het paneel | vanzelf | `test_season_hysteresis`, `test_season_band_follows_the_learned_limit` |
| Ontbrekend of kapot schema | schema-entiteit ontbreekt of is onbeschikbaar | terugval op de tijd-entiteiten; zonder comfortbron: alleen eco; schema onbeschikbaar: de veiligheidsgrens | melding in de ruimtekaart | zodra er een schema is | `test_broken_schedule_falls_back_to_times`, `test_does_nothing_without_schedule_or_thermostat` |
| Raam of deur open | contactsensor na de wachttijd | ruimte naar eco (vloer) | icoon en reden "raam of deur open" | direct bij sluiten | `test_window_or_door_delay`, `test_window_open_goes_to_floor` |
| Radiator zonder effect | 3 uur volle warmtevraag zonder 0,3 °C stijging | 6 uur geen warmte vragen voor die ruimte, **maar nooit onder de schimmelveilige temperatuur**; daaronder blijft warmte gevraagd, want de diagnose kan fout zijn (trage radiator bij vorst) (audit HO-A-040) | melding, reden "radiator geeft geen warmte" | na 6 uur | `test_radiator_without_effect_is_protected`, `test_radiator_without_effect_never_below_the_safe_floor` |
| Regeling uitzetten | modus van actief naar uit of schaduw | tado: niets schrijven, de timers lopen af en elke kamer valt binnen de overlayduur terug op het tado-schema; andere thermostaten met de modus "auto" direct terug naar hun eigen schema; kamers op Uit blijven uit | logregel "terug naar eigen schema" (alleen zonder timer) | n.v.t. | `test_switching_control_off_lets_tado_timers_run_out`, `test_plain_thermostat_has_no_timer_and_is_handed_back`, `test_switching_control_off_gives_thermostats_back_to_their_schedule` |
| Home Assistant valt uit (dodemansknop) | geen: daarom zit de bodem in de kraan | de laatste overlay loopt af (standaard 180 minuten), daarna het tado-schema | n.v.t. | bij herstart neemt de optimizer weer over | alleen live te testen, zie testplan in `docs/TADO_TAKEOVER.md` |
| Integratie verwijderen | `async_remove_entry` | als regeling uitzetten (alleen als hij actief stuurde); een falende thermostaat stopt de rest niet | n.v.t. | n.v.t. | `test_removing_the_integration_hands_back_and_a_failing_thermostat_does_not_stop_it` |
| Thermostaat-opdracht buiten de grenzen | `min_temp`/`max_temp` van de thermostaat | opdracht begrensd; eigen comfort van een ruimte mag boven het huismaximum, nooit boven het thermostaatmaximum | niets | n.v.t. | `test_compensation_is_limited`, `test_comfort_never_above_thermostat_max_or_below_floor`, `test_room_comfort_above_house_maximum_wins` |
| Warm water | **automatisch schakelen uitgeschakeld sinds 0.18.0-beta.1** (`DHW_CONTROL_ENABLED = False`, audit HO-A-041). Warm water dat de integratie eerder uitzette, gaat terug naar de vorige stand, ook als de regeling uit staat | n.v.t.: er wordt niets uitgezet | instellingen en geleerde gewoontes blijven zichtbaar, er wordt niets geschakeld | n.v.t. | `test_hot_water_is_never_switched_while_disabled_and_is_restored`; de logica zelf blijft getest met de vlag aan: `test_hot_water_schedule`, `test_smart_hot_water_and_linked_room`, `test_too_little_data_keeps_hot_water_on` |

## Bekende grenzen

- Een thermostaat zonder de modus "auto" houdt bij uitzetten of verwijderen
  zijn laatste stand; zet hem dan zelf terug op zijn eigen programma.
- Tijdens de 15 minuten na een herstart volgt de regeling geen schema; de
  thermostaten staan dan op hun laatste stand.
- API-limieten van cloudthermostaten (zoals Tado) worden niet uitgelezen.
  De optimizer telt zijn eigen schrijfacties (sensor "Schrijfacties
  vandaag") tegen een instelbaar dagbudget; boven 80 % schrijft hij alleen
  nog verhogingen van de veiligheidsgrens. Polls van Home Assistant zelf,
  de tado-app en Homeys tellen niet mee in die teller.
- tado laat in Home Assistant niet zien of een overlay een timer heeft of
  hoe lang hij nog loopt. De optimizer houdt zijn eigen timers daarom zelf
  bij (ook na een herstart); een overlay die hij niet kent, heet "van een
  ander systeem".
- Thermostaten die niet via de tado-integratie lopen (bijv. HomeKit
  Controller) krijgen een gewone doeltemperatuur zonder timer: daar is er
  geen terugval als Home Assistant uitvalt.
- Warmwatertemperatuur, legionellaprogramma en ketelbeveiligingen worden
  nooit aangestuurd; daarvoor is de installatie (en de installateur) zelf
  verantwoordelijk.

## Aanvullingen uit de engineering audit

**Lagen.** De regeling bestaat uit een voorspelbare basisregeling (comfort in
het comfortblok, eco erbuiten, raam/afwezig/zomer naar de ondergrens,
begrenzing op [ondergrens, maximum]) en een modelgestuurde laag
(voorverwarmen, uitlopen, sensorcompensatie, zomerstand op de geleerde
stookgrens). Valt een model weg of is het niet regelwaardig, dan blijft de
basisregeling werken met vaste standaardwaarden. Geen veiligheidsgrens hangt
af van een statistisch model; de schimmelveilige ondergrens komt uit het
vochtmodel en valt zonder dat model terug op eco.

**Warm water (HO-A-041, open).** Automatisch uitzetten van warm water (venster,
afwezigheid, slimme gewoontes) staat uit tot is vastgesteld:
1. een maximale aaneengesloten uitduur;
2. of de installatie een combiketel zonder voorraad is of een voorraadvat
   (bij een vat kan langdurige stilstand een legionellarisico geven; dat
   vraagt het oordeel van een installateur en de documentatie van de
   fabrikant, die in deze audit niet is geraadpleegd);
3. wat er gebeurt als de integratie wordt verwijderd of de regeling uit gaat
   terwijl warm water uit staat (nu: bij uitgeschakelde functie wordt het bij
   de volgende evaluatie hersteld).
Pas daarna mag `DHW_CONTROL_ENABLED` terug naar `True`, met tests voor alle
drie.

**Nog open:** repair-melding na herhaald mislukte opdrachten aan dezelfde
thermostaat (HO-A-043, deels: de lus stopt niet en een onbereikbare
thermostaat herstelt, maar de gebruiker krijgt geen melding na lange uitval).

## Ketelanalyse en pendeladvies (0.18.0-beta.2)

- De ketelanalyse (`boiler_analysis.py`, `burner.py`, `water.py`,
  `cycling_causes.py`, `boiler_data.py`) leest alleen. Ze roept geen service aan
  (getest: `test_20_analysis_never_switches_anything`).
- Een voorgestelde brandergrens wordt nooit automatisch opgeslagen: de knop
  vult alleen de editor, de gebruiker slaat zelf op. Het is een
  detectie-instelling, geen ketelinstelling.
- Het oorzakenmodel geeft advies en een schaduwschatting; de actieve regeling
  verandert niet omdat de indirecte meting veel starts telt.
- Geen fysieke ketelparameters, vermogensinstellingen, beveiligingen,
  hygiëneprogramma's of warmwatertemperaturen worden gewijzigd.
- **HO-A-041 blijft van kracht**: `DHW_CONTROL_ENABLED = False`; automatisch
  warm water schakelen blijft uit (getest in `test_20_*` en
  `test_hot_water_is_never_switched_while_disabled_and_is_restored`).

