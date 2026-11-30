# Engineering audit Heating Optimizer

Audit van 30 november 2026, uitgevoerd op branch `claude/heating-optimizer-audit-pwjtmm`
vanaf commit `1862f95` (versie 0.17.5). Dit document is het faserapport en het
auditregister. Uitwerking per onderwerp staat in de andere documenten in `docs/`.

> **Samengevoegd in 0.18.0-beta.1.** De audit is uitgevoerd op 0.17.5 en
> daarna samengevoegd met de ontwikkelbranches `fase-1-betrouwbaarheid` en
> `fase-2-validatie-veiligheid`, die niet in de nulmeting zaten. Een aantal
> bevindingen was daar al (deels) opgelost; de statussen hieronder zijn
> bijgewerkt. Openstaande punten: `OPEN_AUDIT_FINDINGS.md`. Fase 1 en 2
> hebben eigen documenten (`IMPROVEMENT_PLAN.md`, `VALIDATION.md`).

**Status van deze audit:** fase A (inventarisatie) en fase B (natuurkundige en
statistische audit) zijn uitgevoerd voor de rekenkern. Fase C (correcties) is
uitgevoerd voor alle kritieke bevindingen en een deel van de hoge. Fase D is
gedeeltelijk (regeling: één correctie, beveiliging: alleen geïnventariseerd).
Fase E (praktijkonderzoek, onafhankelijke deskundigen) is niet gestart en kan
ook niet door deze audit worden ingevuld. **Heating Optimizer is niet
productiegereed** in de zin van `PRODUCTION_READINESS.md`.

## 1. Uitgangssituatie (nulmeting)

- Werkboom schoon op 0.17.5; er stond geen onafgerond werk van "fase 2" open
  in de repository. De nulmeting is daarom 0.17.5 zelf.
- Testsuite op 0.17.5: **219 geslaagd**, 0 gefaald (Python 3.13,
  `pytest-homeassistant-custom-component==0.13.316`). Regeldekking 95 %.
- `ruff check`: geen bevindingen.
- Na de audit (op 0.17.5): 230 tests geslaagd, dekking 95 %, ruff schoon.
- Na samenvoegen met fase 1 en 2 (0.18.0-beta.1): **265 Python-tests
  geslaagd** en alle browsertests van het dashboard (Playwright, desktop en
  mobiel, inclusief een nieuw leerfase-scenario), ruff schoon.
- De bestaande tests controleerden vooral of de code doet wat de code
  bedoelt. Ze bevatten geen onafhankelijk bepaalde verwachte uitkomsten
  voor de score, de verspilling of de stookgrens onder realistische ruis.

## 2. Mate van controle per onderdeel

| Onderdeel | Status |
|---|---|
| Stookgrens (knikpuntregressie, band, validatie) | **Gecontroleerd**: code, statistiek, synthetische Monte-Carlo, echte data eigenaar |
| Graaddagen | **Gecontroleerd** (handberekening, definitieverschillen) |
| Stookscore, verbruiksonderdeel | **Gecontroleerd** en gecorrigeerd |
| Stookscore, verspilling | **Gecontroleerd** en gecorrigeerd |
| Stookscore, comfort | Voorlopig beoordeeld (formules en drempels gelezen, niet gevalideerd) |
| Stookscore, installatie | Gecontroleerd en gecorrigeerd (warmwaterbeurten) |
| Energiesignatuur woning (UA) | Voorlopig beoordeeld |
| Gemeten besparing | Voorlopig beoordeeld (bevindingen HO-A-050/051 open) |
| Kosten, omslagpunt-COP, gasverdeling | Voorlopig beoordeeld |
| Kamerprofielen (opwarm/afkoel, τ, RC) | Niet gecontroleerd buiten wat de score raakt |
| Vochtanalyse, schimmelrisico | Niet gecontroleerd |
| Adviesregels | Voorlopig beoordeeld (taal en bewijskracht van de score-redenen) |
| Automatische regeling | Voorlopig beoordeeld, één hoog risico opgelost, overige in `CONTROL_SAFETY.md` |
| Warm water (DHW) regeling | Voorlopig beoordeeld, risico open |
| Dashboard | Teksten score/verbruik gecontroleerd; overige teksten niet; **niet in een browser getest** |
| Vertalingen `strings.json`/`translations` | Niet gecontroleerd |
| Database, recorder-adapter, migraties | Niet gecontroleerd |
| Beveiliging (websocket-invoer, diagnostiek, afhankelijkheden) | Niet gecontroleerd |
| HA Quality Scale / HACS | Niet opnieuw beoordeeld (zie `quality_scale.yaml`, zelfbeoordeling) |

## 3. Praktijkvoorbeeld van de eigenaar

Volledig uitgewerkt in `MODEL_VALIDATION.md` §4. Samengevat:

- De **0,23 m³ per graaddag** is een natuurkundige referentie uit het door de
  gebruiker opgegeven warmteverlies van 85 W/K: 85 × 24 / 1000 / (9,769 × 0,90) =
  0,2320 m³/K·dag. Het rendement 0,90 is de standaardwaarde, niet gemeten.
- De **0,33 m³ per graaddag** is gas voor verwarming (hot-water-basislast van
  ~0,20 m³/dag eraf) over de laatste 7 dagen, gedeeld door graaddagen **boven
  de geleerde stookgrens van 13,5 °C**. 0,33/0,232 = 1,42: het "meerverbruik
  van 42 %". Met de afgeronde getallen kom je op 43 %; de 42 % komt van de
  onafgeronde waarden. Correct.
- De **voorspelfout van 58 %** is de gemiddelde absolute fout (MAE) van het
  gasmodel van de stookgrens op de laatste 25 % van de dagen, als % van hun
  gemiddelde verbruik. Het is geen fout van de stookscore zelf, maar van het
  model waarop het verbruiksonderdeel rust. Herrekend op de echte data
  (alleen-lezen opgehaald): 57,5 %, met een **NMBE van ook 57,5 %**: de fout is
  volledig systematisch. Het model is geleerd op dagen van augustus tot begin
  november waarin nauwelijks gestookt werd, en moest doortrekken naar een koude
  eind-november. Dat is extrapolatie, geen ruis.
- De stookgrens bepaalt de graaddagen, en daarmee rechtstreeks de 0,33. Binnen
  de eigen band (12,5-15 °C) loopt de verhouding van ongeveer +19 % tot +44 %
  (berekend op daggemiddelden). Daarbovenop is de referentie zelf onzeker
  (opgegeven warmteverlies, aangenomen rendement).
- Sterkste aanwijzing dat de conclusie niet klopt: de integratie meet zelf uit
  je gasmeter een warmteverliescoëfficiënt van **84,1 W/K (70,7-97,6)**,
  vrijwel gelijk aan de opgegeven 85 W/K. De woning verliest dus ongeveer wat
  ze volgens het opgegeven warmteverlies hoort te verliezen. Het "meerverbruik"
  zit grotendeels in de methode: een fysische UA-helling vergeleken met
  graaddagen boven een empirische (en door gedrag omlaag getrokken) stookgrens
  (HO-A-001, HO-A-002).
- De **17,5 verwarmingsuren per dag** zijn klokuren waarin minstens één ruimte
  minstens één moment warmte vroeg. De vijf ruimtes samen vroegen in die periode
  ongeveer 7,2 ruimte-uren per dag warmte. De **4,5 verspilde uren** waren
  ruimte-uren (en grotendeels "meestookuren" van de badkamer met radiator zonder
  thermostaatkop), gedeeld door huis-klokuren: twee verschillende eenheden
  (HO-A-012, HO-A-013).
- **De negatieve conclusie "Hier lekken warmte en geld weg" was niet
  gerechtvaardigd.** Na de correcties toont de integratie bij deze data geen
  totaalscore maar "Nog in de leerfase", met het verbruik (herrekend op
  daggemiddelden: +38 %, waarschijnlijk +23 % tot +57 %, voorlopig) en de overige onderdelen los zichtbaar.
- Er is niets aangepast om de score van de eigenaar hoger te maken. De score
  verdwijnt omdat het model onder de score de validatie niet haalt; met een
  gevalideerd model en dezelfde metingen zou een aftrek blijven staan voor het
  deel van het meerverbruik dat buiten de band valt.

## 3b. Praktijkvoorbeeld ketel (0.18.0-beta.2)

Intergas Kombi Kompakt HRE 36/30 (2012, G25), slimme stekker, Tado per ruimte,
grenzen 20 W / 55 W. Gemeld: 96 starts, 2,6 branduur, ~1 min, warm water 0 min.
Alleen-lezen bekeken (29 november, 10 000 vermogensmetingen, 166 gasstanden):

- Standby ~2 W, **pomp 54-60 W** (in stapjes), **ventilator + pomp 68-90 W**.
  Tijdens de lange 55-60 W-blokken loopt vrijwel geen gas (16:29→16:34: 0,005
  m³); tijdens > 65 W 1,2-1,5 m³/u. Het lage niveau is pomp, niet brander.
- **Bevestigd: de 55 W-grens ligt in de pompband.** Gefilterd 37 "starts", 14,6
  "branderuur" ⇒ 0,43 m³/u, onder het minimum van deze brander (8,0 kW
  bovenwaarde ≈ 0,82 m³/u). Het getal 96 is geen betrouwbare telling.
- Met de voorgestelde grens 66 W (dal in het histogram): **120 starts, mediaan
  2,1 min, 4,1 branderuur**, uur-voor-uur in lijn met het gas (fout 8 %, 1,52
  m³/u ≈ 15 kW). Het huis vroeg gemiddeld ~2,5 kW, het minimum van de brander is
  8 kW: de ketel *moet* aan/uit. **Echt pendelen is dus aannemelijk**, door
  ketelminimum versus warmtevraag, niet door de ruimteregeling. Te beoordelen
  door een erkend installateur; Heating Optimizer wijzigt geen ketelinstellingen.
- **Bevestigd: warm water 0 min** kwam door de aftrek van warmtevraag (HO-A-082)
  en, in de score, door de debietsensor als meterstand (HO-A-080).
- **Vermoed, niet bewezen**: dat de vele regelwijzigingen (max. 40 per dag)
  bijdragen; het oorzakenmodel toont dit pas met een betrouwbare detectie.
- **Kosten**: € 78,71 stookkosten past bij 70,3 m³ / € 89,00 totaal (≈ 88 %
  verwarming); geen rekenfout aangetoond. Tado (€ 33,37) is een andere schatting.

## 4. Auditregister

Ernst: K = kritiek, H = hoog, G = gemiddeld, L = laag, I = informatief.
Status: **opgelost**, **deels** (verbeterd, restrisico), **open**.

| ID | Functionaliteit | Bestand / functie | Probleem | Ernst | Gevolg | Onderbouwing | Oplossing / wijziging | Test | Restrisico | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| HO-A-001 | Score, verbruik | `analytics/score.py` `use_ratio` | Verhouding tegen fysische referentie hing volledig af van een niet-gevalideerde stookgrens (band 12,5-15 °C ⇒ +19 tot +44 %), zonder dat die onzekerheid doorwerkte | K | Stellige negatieve score op een onbetrouwbaar model | Handberekening, `test_physics_band_follows_the_heating_limit_band`, echte data | `use_comparison`: band uit stookgrensband, tolerantie referentie, status; punten alleen boven ondergrens + tolerantie; niet gescoord als stookgrens niet gevalideerd | `tests/reference`, `test_provisional_use_is_shown_with_band_but_carries_no_verdict` | Band onderschat bij autocorrelatie (HO-A-005) | opgelost |
| HO-A-002 | Score, verbruik | `score.py`, `engine.py` | Methodisch inconsistent: fysische UA-helling (per K binnen-buiten) vergeleken met graaddagen boven een empirische balanstemperatuur. Gemeten energiesignatuur (84 W/K) en opgegeven UA (85 W/K) zijn het eens, de graaddagmethode zegt +42 % | H | Structureel te hoog "meerverbruik" wanneer de geleerde stookgrens lager ligt dan de fysische balanstemperatuur | Praktijkdata, `test_extrapolation_..._not_validated` (knik schuift omlaag) | Voorstel: fysische referentie vergelijken met de helling van de energiesignatuur (Q tegen T_in − T_out) in plaats van met graaddagen boven de stookgrens | n.v.t. | Volledig | open |
| HO-A-003 | Graaddagen | `engine.daily_gas_and_degree_days`, `heating_limit` | Score gebruikt graaddagen uit uurwaarden, de stookgrensfit daggemiddelden; uur-graaddagen ≥ daggemiddelde-graaddagen | G | Kleine systematische verschuiving | `test_degree_days_by_hand` | Band wordt consistent op daggemiddelden berekend en geschaald | ja | Centraal getal blijft gemengd | deels |
| HO-A-004 | Stookgrens, validatie | `heating_limit._validate` | Datalekkage: filter "verwarming duidelijk uit" werd op alle dagen, inclusief de testdagen, bepaald | H | Te gunstige validatie | Code | Filter alleen uit trainingsdagen; testdagen met trainingsniveau | bestaande + referentie | geen | opgelost (ook in fase 1b) |
| HO-A-005 | Stookgrens, band | `learn_heating_limit` | Profiellikelihood-band veronderstelt onafhankelijke dagfouten; dekking van de "95 %"-band gemeten 66-88 % bij autocorrelatie of laat aanzetten | G | Schijnprecisie van de stookgrens | Monte-Carlo, `test_band_is_too_narrow_with_correlated_errors_known_limitation` | Gedocumenteerd; voorstel: blok-bootstrap | ja (pint de beperking) | Ja | open |
| HO-A-006 | Stookgrens, doorwerking | `engine.analyze_home` | 58 % voorspelfout verlaagde alleen het betrouwbaarheidslabel; alle afhankelijke berekeningen gebruikten de waarde ongewijzigd | H | Onzekerheid verdween stroomafwaarts | Code | Levenscyclus `ModelStatus`; score-onderdeel volgt status | ja | Fase 2a: zomerstand valt bij een niet-regelwaardig model terug op de vaste band | opgelost |
| HO-A-007 | Stookgrens, foutmaat | `_validate` | Eigen foutmaat (MAE/gemiddelde), geen bias-maat, geen melding van extrapolatie | G | Gebruiker kan 58 % niet duiden | ASHRAE G14 gebruikt CV(RMSE) en NMBE | CV(RMSE), NMBE en extrapolatievlag toegevoegd en getoond | ja | Geen normcriteria voor dagdata | opgelost |
| HO-A-008 | Stookgrens, weergave | panel | Stookgrens op 0,5 °C getoond terwijl band 2,5 K breed is | L | Schijnprecisie | Statistiek | Band en status in "Hoe is dit berekend?" | handmatig | Hoofdregel toont nog het getal eerst | deels |
| HO-A-010 | Score, verbruik | `USE_TOLERANCE` | Vaste 5 % tolerantie voor eigen-huismodellen, ongeacht hun voorspelfout | H | Kleine weekschommelingen kosten punten | Code | Tolerantie = max(5 %, fout/√7) | ja | √7 is optimistisch bij autocorrelatie | opgelost |
| HO-A-011 | Score, verbruik | `use_ratio` own_history | Geen validatiepoort op het eigen-geschiedenismodel | H | Score op een slecht model | Code | Status-poort | ja | geen | opgelost |
| HO-A-012 | Verspilling | `engine._score_inputs` | Teller in ruimte-uren, noemer in huis-klokuren (uurafronding: 7,2 ruimte-uren werden 17,5 "uren") | K | Percentage zonder fysische betekenis | Praktijkdata | Teller en noemer beide ruimte-uren; per ruimte begrensd op eigen warmtevraag | `test_waste_signs_are_room_hours_over_room_demand_hours` | Overlap raam/geen-effect binnen één ruimte | opgelost |
| HO-A-013 | Verspilling | idem | Warmte van een radiator zonder thermostaatkop (bypass) telde als verspilling | H | Gedistribueerde warmte die in huis blijft telde als verlies | Natuurkunde | Apart getoond, telt niet als verspilling | ja | Werkelijke extra verliezen onbekend | opgelost |
| HO-A-014 | Verspilling | `thermal/profile.py` | Raam-open-minuten tellen vanaf minuut één, ook binnen de ingestelde wachttijd en bij normaal luchten | G | Gezond luchten telt als verspilling | Code | Voorstel: alleen na wachttijd tellen | nee | ja | open |
| HO-A-015 | Verspilling, taal | panel | "verspild" voor signalen zonder energiemeting | H | Misleidende conclusie | Opdracht §12 | "Mogelijke verspilling", "signalen, geen gemeten verloren energie" | n.v.t. | geen | opgelost |
| HO-A-016 | Verspilling | `_score_inputs` | Raam-open en geen-effect in dezelfde ruimte en hetzelfde uur kunnen dubbel tellen | L | Lichte overschatting | Code | Begrenzing per ruimte | ja | klein | deels |
| HO-A-020 | Score, totaal | `assessment.assess` | Totaalscore en oordeel ook als het verbruiksonderdeel op een voorlopig model rust | K | "Hier lekken warmte en geld weg" zonder bewijs | Opdracht §9, §13 | Geen totaalscore zonder gevalideerd verbruiksonderdeel; oordeel "leerfase"; deelscores blijven zichtbaar | ja | geen | opgelost |
| HO-A-021 | Oordeelstekst | panel | "Hier lekken warmte en geld weg" | H | Stellige claim | Opdracht §14 | "Duidelijke verbeterpunten gevonden"; leerfase-tekst | n.v.t. | geen | opgelost |
| HO-A-022 | KPI-tegel | panel, `assessment.gas_per_degree_day` | Tegel "Gas voor verwarming" toont al het gas per graaddag (incl. warm water), een tweede methode naast de score (0,35 vs 0,33) | G | Twee getallen voor "hetzelfde" | Code | Label "Gas per graaddag"; verschil in `SCORING_METHODOLOGY.md` | n.v.t. | Twee methoden blijven naast elkaar | deels |
| HO-A-023 | Uitleg | panel `kpiUseExplain` | Uitleg noemde 18 °C als basis terwijl de geleerde stookgrens gebruikt wordt | G | Onjuiste uitleg | Code | Tekst toont geleerde stookgrens | n.v.t. | geen | opgelost |
| HO-A-024 | Score, weging | `score.combine` | Ontbrekend onderdeel ⇒ andere onderdelen herwogen: zonder comfortsensor daalt dezelfde situatie van 60 naar 53 | G | Sensoruitval verandert de score | Gevoeligheidsanalyse | Voorstel: ontbrekend onderdeel neutraal i.p.v. herwegen, of score per onderdeel | nee | ja | open |
| HO-A-025 | Score, afronding | `combine` | Afronding per onderdeel; som kan ±1 afwijken | L | Cosmetisch | Code | Gedocumenteerd | bestaand | klein | open |
| HO-A-026 | Score, kalibratie | `part_scores` | Hellingen (150, 300, 40, 250, 100) en gewichten zijn ontwerpkeuzes zonder empirische kalibratie | G | Score niet vergelijkbaar tussen woningen | Opdracht §11 | Benoemd als eigen methodiek in UI en docs | n.v.t. | ja | open |
| HO-A-030 | Score, installatie | `coordinator._add_boiler` | Warmwater-tapbeurten telden als korte branderbeurten (pendelen) | H | Onterechte aftrek | Code | Alleen beurten in uren met warmtevraag; zonder warmtevraag niet gescoord | integratietests | Vervangen door de per-uurbeoordeling van fase 1c (warm water apart); auditwijziging niet overgenomen | opgelost |
| HO-A-031 | Ketelanalyse | `boiler.running_periods` | Brander afgeleid uit één vermogensdrempel; pomp-alleen vs brander niet te onderscheiden | G | Onjuiste beurtentelling | Code | Voorstel: OpenTherm/modulatie als bron | 0.18.0-beta.2: zie HO-A-081 | ja, praktijkvalidatie | deels |
| HO-A-040 | Regeling | `control._no_effect_guard` | "Radiator zonder effect" kon een ruimte voor 6 uur onder de schimmelveilige temperatuur zetten | H | Comfort/vochtrisico bij verkeerde diagnose (trage radiator bij vorst) | Code | Nooit onder `safe_floor`; eronder blijft warmte gevraagd | `test_radiator_without_effect_never_below_the_safe_floor` | geen | opgelost |
| HO-A-041 | Warm water | `control._dhw_control` | Warm water kan door de regeling onbeperkt lang uit (afwezigheid); geen maximale duur, geen onderscheid combiketel / voorraadvat | H | Bij voorraadvat: legionellarisico na lange stilstand | Algemene installatiepraktijk; normtekst niet geraadpleegd | 0.18.0-beta.1: automatisch schakelen uitgeschakeld, eerder uitgezet warm water hersteld | `test_hot_water_is_never_switched_while_disabled_and_is_restored` | Functie tijdelijk niet beschikbaar | gemitigeerd, open |
| HO-A-042 | Regeling | `controller.SAFETY` | Voorverwarmen/uitlopen gebruiken geleerde waarden met veiligheidsmarge per betrouwbaarheid | I | n.v.t. | Code | Geen | bestaand | | geen actie |
| HO-A-043 | Regeling | `control._apply` | Mislukte commando's worden gelogd, niet herhaald en niet geëscaleerd na herhaald falen | G | Ruimte blijft op oud setpoint zonder duidelijke melding | Code | Fase 2e: lus stopt niet, onbereikbare thermostaat herstelt; melding ontbreekt | fase-2-tests | ja | deels |
| HO-A-080 | Water | `coordinator._add_boiler`, `control._dhw_learn` | Debietsensor (l/min) als meterstand gelezen: 0 → 8,5 l/min werd 8 500 l; gewoontes leerden niets van een debietsensor (geen uurverschil) | H | Stookscore en ketelpagina oneens; warm water onbetrouwbaar | Code, praktijk | Eén waterverwerking (`water.py`), type uit eenheid of keuze gebruiker | `test_10_*`, `test_15_*` | Sensor zonder eenheid vraagt keuze | opgelost |
| HO-A-081 | Ketelanalyse | `boiler.running_periods` | Brandergrens 55 W lag in de pompband (54-60 W): elke wiebel een "start" (praktijk: 76 ruwe overgangen, 13,7 "branderuur", gas 0,43 m³/u, onder het minimum van de brander) | H | 96 starts van ~1 min gerapporteerd; onterecht pendeloordeel mogelijk | Praktijkdata (alleen-lezen), gasmeter, typeplaatje | Hysterese, bevestiging, overbrugging, niveau-analyse, gascheck, typeplaatje, betrouwbaarheid; voorstel 66 W (niet toegepast) | `test_1_*`, `test_practice_case_*`, `test_rating_plate_*` | Detectie blijft indirect; drempel per installatie | deels |
| HO-A-082 | Warm water | `boiler.analyze_boiler` | Overlappende warmtevraag afgetrokken van warmwatertijd: douchen tijdens warmtevraag = 0 min | H | "0 minuten warm water" terwijl gedoucht is | Code, praktijk | Klassen: waarschijnlijk / mogelijk / ... ; onbekend ≠ 0 | `test_7_*` | Mogelijk ≠ zeker | opgelost |
| HO-A-083 | Tijd | `coordinator`, `websocket` | Warmtevraag van ruimtes aan elkaar geplakt; `_overlap` telde overlap dubbel (−60 min "zonder vraag" mogelijk) | G | Negatieve duur, dubbele tijd | Code | `intervals.py`; overlap één keer | `test_12_*` | geen | opgelost |
| HO-A-084 | Ketelanalyse | `websocket.ws_boiler`, `coordinator._add_boiler` | Twee rekenpaden (andere drempel, andere waterverwerking) voor pagina en score | G | Twee antwoorden voor één dag | Code | Eén analyse (`boiler_analysis.py`, `boiler_data.py`) | `test_17_*` | geen | opgelost |
| HO-A-085 | Score | `coordinator._add_boiler` | Pendelen gescoord met vaste kwaliteit 0,6, ook bij onbetrouwbare detectie | H | Stellige aftrek zonder bewijs | Code | Alleen bij betrouwbaarheid hoog/redelijk; kwaliteit = betrouwbaarheid | `test_18_*` | geen | opgelost |
| HO-A-086 | Weergave | panel `bMedian` | "Gemiddelde brandduur" toonde de mediaan | L | Verkeerde uitleg | Code | Mediaan en gemiddelde apart benoemd | browsertest | geen | opgelost |
| HO-A-087 | Gas vandaag | `engine.analyze_home` | Meterstijging in het uur van de vorige stand geplaatst (soms gisteren); dagwaarde na middernacht tot 30 min oud | G | Verwarmingsgas vandaag te laag tot de uurstatistiek bijliep | Code | Toekenning aan uur van binnenkomst; refresh 00:00:45 lokaal | `test_16_*` | geen | opgelost |
| HO-A-088 | Herberekening | `control._dhw_refresh_profile`, `ws_boiler_save` | Wissel van watersensor pas na een uur gebruikt; score pas na volgende update | L | Verouderde resultaten | Code | Herleren bij wissel; refresh na opslaan | `test_15b_*`, `test_boiler_save_*` | geen | opgelost |
| HO-A-089 | Kosten | `engine.gas_cost_month` | Bij een prijsentiteit: stookkosten per uur geprijsd, totaal tegen de huidige prijs | G | Rest (totaal − stookkosten) klopte niet | Code | Totaal ook per uur | `test_dynamic_tariff_*` | geen | opgelost |
| HO-A-050 | Gemeten besparing | `savings.measured_savings` | Band 1,96·s·√n negeert parameteronzekerheid en autocorrelatie | G | Te smalle band | ASHRAE G14 kent een formule voor besparingsonzekerheid met deze termen (secundaire bron) | Fase 2d: besparing tegen bevroren referentie met marge; marge niet opnieuw beoordeeld | fase-2-tests | ja | deels |
| HO-A-051 | Gemeten besparing | `engine._measured_savings` | Baseline wordt elke analyse opnieuw berekend met de actuele stookgrens als graaddagbasis | G | Historische besparing niet reproduceerbaar | Code | Fase 2c/2d: geversioneerde, bevroren referentie | fase-2-tests | | opgelost |
| HO-A-052 | Kosten nu | `assessment.heat_cost_now` | UA·(20 − T_buiten) zonder vrije warmte | L | Overschatting, als bovengrens bedoeld | Code | Gedocumenteerd | bestaand | | open |
| HO-A-053 | Seizoensgas | `annual_heating_gas` | UA × 2900 graaddagen (basis 18) mengt basistemperaturen met de geleerde stookgrens | G | Indicatie kan 20-40 % afwijken | Handberekening | Voorstel: zelfde basis of energiesignatuur | nee | ja | open |
| HO-A-054 | Eenheden | `score.GAS_KWH_PER_M3`, `engine` | Calorische waarde hard gecodeerd naast `cfg.gas_kwh_per_m3` | L | Inconsistent als de instelling wijzigt | Code | Voorstel: één bron | nee | klein | open |
| HO-A-055 | Rendement | `config_flow` | Rendement is op bovenwaarde (0,90), een opgegeven "107 %" (onderwaarde) zou ~11 % te veel warmte geven | G | Fout in fysische referentie | `test_gas_energy_content_...` | Voorstel: invoerhulp en grens ≤ 1,0 voor gas | nee | ja | open |
| HO-A-060 | Reproduceerbaarheid | storage | Geen model-/configversie bij resultaten | G | Historische analyses niet reproduceerbaar | Opdracht §18 | Fase 2c/2g: referentieversies, export met versiekop; analyses zelf niet geversioneerd | fase-2-tests | ja | deels |
| HO-A-062 | Levenscyclus | `models/status.py` | `DEGRADED`/`RELEARNING` gedefinieerd maar niet geïmplementeerd (geen geschiedenis van fits) | L | Verslechtering pas zichtbaar als validatie faalt | Code | Fase 2a: structuurbreuk en opnieuw leren; niet aan status gekoppeld | fase-2-tests | ja | deels |
| HO-A-070 | Tests | `tests/` | Geen browsertests van het dashboard | G | UI-fouten onopgemerkt | Opdracht §17 | Fase 2f + leerfase-scenario audit | `tests/frontend/panel.test.cjs` | Alleen synthetische data | opgelost |
| HO-A-071 | CI | `.github/workflows/validate.yml` | `hassfest@master`, `hacs/action@main` niet vastgepind | L | Supply-chain-risico | Algemene praktijk | Voorstel: vastpinnen op commit | nee | klein | open |
| HO-A-072 | Beveiliging | `websocket.py`, `diagnostics.py` | Niet gecontroleerd in deze audit | ? | onbekend | n.v.t. | Volgende fase | nee | onbekend | open |

## 5. Gebruikte bronnen

Zie `STANDARDS_REGISTER.md`. Geen normtekst is in deze audit volledig
geraadpleegd. Conformiteit met welke norm dan ook wordt **niet** geclaimd.

## 6. Onderdelen die externe expertise vereisen

Bouwfysicus (energiesignatuur versus graaddagmethode, HO-A-002), statisticus
(band en autocorrelatie HO-A-005, besparingsonzekerheid HO-A-050),
installateur (warm water en legionella HO-A-041, branderdetectie HO-A-031),
beveiligingsreview (HO-A-072).

## 7. Volgende stap

Beslis over HO-A-002: dat is de bevinding met de grootste invloed op wat
gebruikers te zien krijgen zodra hun stookgrens wél valideert.
