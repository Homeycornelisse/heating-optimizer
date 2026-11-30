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
  (app, thermostaat, Home Assistant) pauzeert de ruimte tot het volgende
  schemamoment.
- De gewenste kamertemperatuur (`setpoint`) en de opdracht aan de
  thermostaat (`command`, met sensorcompensatie) zijn twee aparte getallen;
  de opdracht blijft altijd binnen het minimum en maximum van de thermostaat.

## Per foutscenario

| Scenario | Detectie | Terugval | Wat de gebruiker ziet | Hervatten | Tests |
|---|---|---|---|---|---|
| Temperatuursensor onbeschikbaar | geen waarde, of status `unavailable` | regelen op de thermostaat zelf; zonder thermostaatmeting: standaard voorverwarmtijd | in de ruimtekaart staat waarop geregeld wordt; melding "Dataprobleem" | zodra de sensor weer waarden geeft | `test_external_sensor_compensation`, `test_unknown_room_temperature_uses_default_preheat`, `test_no_compensation_when_stale_window_or_missing` |
| Sensor vastgelopen (zelfde waarde, lege batterij) | geen verandering langer dan de drempel; vlakke lijn in de analyse | sensor telt niet mee in het gemiddelde; compensatie uit | "sensor onbetrouwbaar", batterij-icoon, melding (als ingesteld) | zodra hij weer verandert | `test_average_of_all_heads_and_sensors`, `test_no_compensation_when_stale_window_or_missing` |
| Thermostaat onbeschikbaar (o.a. cloud/internet weg) | status `unavailable`/`unknown` | geen opdracht naar die ruimte; andere ruimtes gaan door | reden "thermostaat niet bereikbaar" | automatisch zodra hij terug is | `test_failed_command_does_not_stop_the_loop_and_unavailable_thermostat_recovers`, `test_does_nothing_without_schedule_or_thermostat` |
| Opdracht mislukt / API-limiet | uitzondering bij de service-aanroep | fout gelogd, volgende ruimte gaat door; geen herhaalstorm (minimale tijd tussen wijzigingen, daglimiet) | regel "fout" in het logboek, melding bij daglimiet | volgende ronde (elke minuut) | `test_failed_command_does_not_stop_the_loop_and_unavailable_thermostat_recovers`, `test_room_switch_off_and_daily_limit` |
| Home Assistant herstart | start van de integratie | 15 minuten geen opdrachten (behalve raam/weg/zomer) tot de eerste analyse er is; instellingen worden hersteld | niets bijzonders | na de eerste analyse | `test_no_commands_before_first_analysis`, `test_mode_and_settings_survive_restart` |
| Integratie herladen | herladen | als herstart; thermostaten blijven tot dan op hun laatste stand | niets bijzonders | direct | `test_setup_analysis_and_entities` (laden/ontladen) |
| Andere automatisering stuurt dezelfde thermostaat | wijziging met de context van een automatisering | ruimte pauzeert tot het volgende schemamoment | melding onder Reparaties met de naam van de automatisering; reden "aangepast door een andere automatisering" | volgend schemamoment, of na thuiskomst als het gebeurde terwijl iedereen weg was | `test_change_by_automation_is_named`, `test_thermostat_switched_off_while_away_resumes_when_home` |
| Handmatige wijziging | wijziging zonder context van de integratie | ruimte pauzeert tot het volgende schemamoment | reden "handmatige wijziging", knop hervatten | volgend schemamoment of hervatten | `test_manual_change_pauses_the_room` |
| Onjuiste aanwezigheid | sensor onbekend of twijfel | "weet niet" verandert niets; raam en afwezigheid gaan voor; met meerdere sensoren telt elke sensor die iemand ziet | aanwezigheidsicoon met vraagteken | vanzelf | `test_presence_not_sure_yet_changes_nothing`, `test_window_and_away_beat_presence`, `test_several_presence_sensors_any_one_keeps_the_room_occupied` |
| Onbetrouwbare weersgegevens | geen buitentemperatuur | seizoen blijft stookseizoen; geen zomerstand op aanname | "nog geen oordeel" bij het seizoen | zodra er weer gegevens zijn | `test_summer_season_keeps_heating_down` (deel: geen buitendata → stookseizoen) |
| Onbetrouwbaar model (stookgrens) | validatiefout > 25 %, band > 2 °C, recente structuurbreuk | vaste grens 14,5/16,5 °C voor de zomerstand | "Ter informatie: nog niet betrouwbaar genoeg …" | zodra het model regelwaardig is | `test_summer_switch_uses_the_learned_limit_only_when_fit_for_control`, `test_change_detected_on_the_right_day_and_not_fit_for_control` |
| Zomerstand terwijl een kamer te koud is | kamer > 1,5 °C onder comfort in comforttijd | toch verwarmen tot comfort | reden "zomer, maar de kamer is te koud" | vanzelf | `test_summer_still_heats_a_room_that_is_too_cold` |
| Omschakelen zomer ↔ stookseizoen | 72-uurs gemiddelde met hysterese | geen heen-en-weer schakelen door één warme dag | seizoen in het paneel | vanzelf | `test_season_hysteresis`, `test_season_band_follows_the_learned_limit` |
| Ontbrekend of kapot schema | schema-entiteit ontbreekt of is onbeschikbaar | terugval op de tijd-entiteiten; zonder iets: geen opdracht ("niet ingesteld") | melding in de ruimtekaart | zodra er een schema is | `test_broken_schedule_falls_back_to_times`, `test_does_nothing_without_schedule_or_thermostat` |
| Raam of deur open | contactsensor na de wachttijd | ruimte naar eco (vloer) | icoon en reden "raam of deur open" | direct bij sluiten | `test_window_or_door_delay`, `test_window_open_goes_to_floor` |
| Radiator zonder effect | 3 uur volle warmtevraag zonder 0,3 °C stijging | 6 uur geen warmte vragen voor die ruimte | melding, reden "radiator geeft geen warmte" | na 6 uur | `test_radiator_without_effect_is_protected` |
| Regeling uitzetten | modus van actief naar uit of schaduw | thermostaten met de modus "auto" terug naar hun eigen schema | logregel "terug naar eigen schema" | n.v.t. | `test_switching_control_off_gives_thermostats_back_to_their_schedule` |
| Integratie verwijderen | `async_remove_entry` | als regeling uitzetten (alleen als hij actief stuurde); een falende thermostaat stopt de rest niet | n.v.t. | n.v.t. | `test_removing_the_integration_hands_back_and_a_failing_thermostat_does_not_stop_it` |
| Thermostaat-opdracht buiten de grenzen | `min_temp`/`max_temp` van de thermostaat | opdracht begrensd; eigen comfort van een ruimte mag boven het huismaximum, nooit boven het thermostaatmaximum | niets | n.v.t. | `test_compensation_is_limited`, `test_comfort_never_above_thermostat_max_or_below_floor`, `test_room_comfort_above_house_maximum_wins` |
| Warm water | alleen `water_heater.set_operation_mode` naar uit en terug naar de eerdere stand | handmatig aan in het uit-venster wordt gerespecteerd; te weinig data of geen patroon: warm water aan | label "Warm water beschikbaar / uit" met reden | einde venster, of thuiskomst | `test_hot_water_schedule`, `test_smart_hot_water_and_linked_room`, `test_too_little_data_keeps_hot_water_on`, `test_no_pattern_means_keep_hot_water_on` |

## Bekende grenzen

- Een thermostaat zonder de modus "auto" houdt bij uitzetten of verwijderen
  zijn laatste stand; zet hem dan zelf terug op zijn eigen programma.
- Tijdens de 15 minuten na een herstart volgt de regeling geen schema; de
  thermostaten staan dan op hun laatste stand.
- API-limieten van cloudthermostaten (zoals Tado) worden niet uitgelezen;
  de regeling blijft er ruim onder door de minimale tijd tussen wijzigingen
  (standaard 15 minuten per ruimte) en de daglimiet (standaard 40).
- Warmwatertemperatuur, legionellaprogramma en ketelbeveiligingen worden
  nooit aangestuurd; daarvoor is de installatie (en de installateur) zelf
  verantwoordelijk.
