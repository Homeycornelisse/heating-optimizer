# Changelog

Alle noemenswaardige wijzigingen. Formaat: [Keep a Changelog](https://keepachangelog.com/nl/1.1.0/), versies volgens SemVer.

## [0.18.0-beta.17] - 2026-12-06

### Opgelost
- Terugleescontrole: oordeelt alleen nog op een meting van de thermostaat die
  ná de schrijfactie binnenkwam. tado meldt zich onregelmatig bij Home
  Assistant (soms pas na 30 minuten); een oudere meting gaf een onnodige
  tweede schrijfactie en daarna een valse melding "instellen mislukt". Ook
  de gewone regellus schrijft dezelfde waarde niet opnieuw zolang er geen
  nieuwe meting is (verversen van de timer gaat wel door).

### Toegevoegd
- Melding "geen gegevens van de thermostaat": een uur na een schrijfactie
  nog geen nieuwe meting (eenmalig per schrijfactie, cooldown 6 uur). Staat
  standaard aan, ook voor bestaande installaties.

## [0.18.0-beta.16] - 2026-12-06

### Gewijzigd
- Regeling: corrigeert de optimizer voor de eigen meting van de thermostaat,
  dan staat er één korte regel ("Thermostaat 19,6° · tado meet 0,4° lager dan
  gemiddeld 20,4°") in plaats van alle meters, het doel en de instelling.

## [0.18.0-beta.15] - 2026-12-06

### Opgelost
- Ruimtes in Bewaken: de veiligheidsgrens is een ondergrens, geen doel. Een
  kamer erboven heet nu "Boven de grens" (groen) in plaats van "Te warm";
  eronder "Onder de grens".

## [0.18.0-beta.14] - 2026-12-06

### Opgelost
- De stand per kamer (Comfort/Eco/Bewaken/Uit) verscheen niet onder Home
  Assistant 2026.12: het overnemen van de oude schakelaar gebruikte een
  interne HA-waarde die daar niet meer bestaat. Nu leest hij de opgeslagen
  stand uit het bestand van HA zelf, en een mislukte overname houdt de
  select nooit meer tegen (dan wordt de kamer automatisch).

## [0.18.0-beta.13] - 2026-12-06

### Verbruiksvergelijking

#### Toegevoegd
- "Sinds de laatste wijziging": gas vanaf een startdatum tegen hetzelfde
  model, het getal om op te sturen. Datum-entiteit "Verbruik vergelijken
  vanaf"; die zet zichzelf op de eerste dag dat de regeling op Actief staat.
- Datum-entiteit "Warm water op ketel uit sinds": een woningwijziging die
  het model niet kent. De vergelijking meldt hem, want wat dat bespaart komt
  niet van de regeling.
- Bij elk percentage de betrouwbaarheid: fout van het model op dagen die het
  niet kende, de onzekerheid in m³ en %, en dagen kouder dan alle dagen van
  het model (doorgetrokken).
- Uitsplitsing per dag onder de grafiek, de dag met het grootste verschil
  vetgedrukt.

#### Gewijzigd
- Weekkaart heet "Gas laatste 7 volle dagen (datum t/m datum)" en zegt dat
  het venster elke dag opschuift.
- "Normale schommeling" heet "Binnen de onzekerheid", en de band rekent nu
  ook met de fout op onbekende dagen (95 %, 1,96 × 1,25 × MAE × √n) als die
  groter is.
- De verdeling van het verschil heet "verdeling, geschat"; "Warm water" heet
  "Overig gas (koken en warm water)".


### Volledige overname van tado (zie `docs/TADO_TAKEOVER.md`)

#### Toegevoegd
- Stand per kamer (select): Comfort, Eco, Bewaken, Uit. Vervangt de
  schakelaar "Automatische regeling" (aan wordt automatisch, uit wordt
  Bewaken). Een nieuwe kamer start op Bewaken.
- Veiligheidsgrens per kamer: laagste veilige temperatuur + 0,5 °C, naar
  boven afgerond op de stap van de kraan, minimaal 12 °C (instelbaar per
  kamer). Stijgt direct, zakt hooguit één keer per dag (standaard 04:00).
  Elke stand behalve Uit schrijft minimaal deze grens. Sensor
  "Veiligheidsgrens" met het voorstel van vandaag.
- tado krijgt overlays met een timer (`tado.set_climate_timer`, standaard
  180 minuten) die ververst worden als er minder dan 60 minuten over is. Valt
  Home Assistant uit, dan valt elke kamer terug op het tado-schema.
- Handmatige ingreep: 2 uur respect (instelbaar), sensor "Hervat om", knop
  "Nu hervatten". Onder de veiligheidsgrens wordt de grens direct
  teruggezet.
- Wijzigingen van buiten en overlays van andere systemen komen in het
  logboek (ook het HA-logboek), ook in Schaduw.
- Terugleescontrole na elke schrijfactie, één nieuwe poging, daarna een
  melding.
- Dagbudget voor schrijfacties (sensor "Schrijfacties vandaag"); boven 80 %
  alleen nog verhogingen van de veiligheidsgrens.
- Meldingen: grens doorbroken, schrijven mislukt, quotum bijna op,
  handmatig onder de grens, kamer op Uit, overlay van een ander systeem
  (cooldown 6 uur per kamer en soort; standaard aan).
- `config/heating_optimizer/control_log.csv`: per kamer en per cyclus wat
  de optimizer (zou) schrijven naast de werkelijke tado-waarde; laatste
  regels ook in de diagnose-export.

#### Gewijzigd
- "Maximaal aantal wijzigingen per dag" geldt nu per kamer.
- Regeling uitzetten schrijft niets meer naar tado: de timers lopen af.
  Thermostaten zonder timer gaan zoals voorheen terug naar hun eigen schema.
- Een kamer zonder comfortbron krijgt eco in plaats van niets.

#### Opgelost
- Herladen van de integratie verloor opgeslagen gegevens die nog niet
  waren weggeschreven.

## [0.18.0-beta.12] - 2026-12-03

### Gewijzigd
- **Nieuw tabblad Regeling**: bovenaan de regeling (Uit/Schaduw/Actief) en
  het seizoen als duidelijke schakelaars, met de uitleg achter een (i). Per
  ruimte een kaart met een draaiknop (temperatuur nu, het doel als stip),
  het doel met − en +, het plan in één regel ("Comfort tot 01:00, dan 15°",
  "Vandaag geen comforttijd", "20° zodra er iemand is") en een strook van 24
  uur met de comforttijd van vandaag. Een ruimte die je uitzet, wordt één
  regel. Op tablet twee en op computer drie kaarten naast elkaar.
- Een ruimte op aanwezigheid waarvan alle aanwezigheidssensoren
  onbeschikbaar zijn, krijgt een waarschuwing op de kaart.
- **Nieuw tabblad Ruimtes**: bovenaan een rij knoppen om een ruimte te
  kiezen (met de temperatuur nu); vanuit het overzicht kom je direct bij de
  aangetikte ruimte. Per ruimte: naam, status en plan, de live tegels, de
  grafiek (24 uur, 48 uur, 7 dagen), vier tegels met wat de app geleerd heeft
  (hersteltijd, afkoelsnelheid, verwarmingsuren, afwijking van het doel), het
  comfortadvies als voortgangsbalk, de adviezen, en alle overige meetwaarden
  ingeklapt. Uitleg bij de grafiek achter een (i).
- **Nieuw tabblad Ketel** (de ketel stond eerst onder Instellingen): wat de
  ketel nu doet (brander, pomp of stand-by) met het oordeel over pendelen,
  een tijdlijn van de laatste 24 uur (brander en alleen pomp), tegels voor
  starts per graaddag, branderstarts, brandduur, mediane brandduur, warm
  water en stroom, en een ring met waar de brandertijd heen ging. De
  uitgebreide uitleg (betrouwbaarheid, pendelen, gas, aanvoertemperatuur)
  staat ingeklapt onder "Meer over de ketel". Bij een onbetrouwbare detectie
  zegt de kop dat eerlijk in plaats van twijfelachtige getallen te tonen.
- Instellingen toont voor de ketel alleen nog een korte kaart met knoppen
  naar het tabblad Ketel en de ketelgegevens.

### Opgelost
- De grafiek van een ruimte zonder grafiekdata gaf een scriptfout bij het
  openen.
- Na het laden van de keteldata werd het scherm niet ververst als je op het
  tabblad Ketel stond: het bleef op "Laden…" hangen.

## [0.18.0-beta.11] - 2026-12-03

Bevat ook 0.18.0-beta.10, dat niet apart is uitgebracht.

### Gewijzigd
- **Nieuw overzicht**: grafisch en met minder tekst. Bovenaan een statusregel
  (seizoen, buitentemperatuur, regeling, waarschuwingen). Daaronder "Gas deze
  week" als groot getal met een staafgrafiek per dag (gemeten tegen
  verwacht, dagen zonder regeling grijs), "Waar komt het verschil vandaan?"
  als balken, tegels voor ketelstarts en kosten, de vergelijking met
  vergelijkbare huishoudens als balken, en de ruimtes als kaarten (live).
  Uitleg zit achter een (i). De stookscore staat als compacte kaart
  eronder, met de uitleg ingeklapt. Op tablet en computer staan de kaarten in
  kolommen. Kleuren hebben een terugvalwaarde, zodat het ook zonder thema
  klopt.
- De ingeklapte tekst "Moet de verwarming uit om geld te besparen?" is van
  het overzicht verdwenen; de vergelijking met vergelijkbare huishoudens
  vervangt die.

## [0.18.0-beta.10] - 2026-12-03

### Opgelost
- **"De eerste analyse is nog niet klaar" na het opslaan van een ruimte.**
  Opslaan herlaadt de integratie, en daarbij ging de vorige analyse verloren
  tot de nieuwe klaar was. De laatste analyse blijft nu bewaard bij het
  herladen (niet bij een herstart van Home Assistant).
- Ketelstarts per dag worden op de achtergrond geteld, na de analyse. Eerder
  wachtte de analyse (en dus het paneel) op het inlezen van hele dagen
  ketelvermogen.

## [0.18.0-beta.9] - 2026-12-03

### Gewijzigd
- **De tegel "Gas deze week" vergelijkt eerlijk.** Niet meer gas per
  graaddag tegen een gemiddelde van alle eerdere dagen, maar dag voor dag
  tegen het gasmodel van je eigen huis van vóór de automatische regeling,
  bij hetzelfde weer. Warm water en koken staan apart, en er staat een
  marge bij: een verschil binnen de normale schommeling heet ook zo. Eerder
  leek een zachte week slechter dan hij was. `docs/CALCULATIONS.md` § 21.

### Toegevoegd
- **"Waar komt het verschil vandaan?"** in dezelfde tegel: per ruimte de
  uren warmtevraag per dag en de gemiddelde temperatuur ervoor en nu, het
  geschatte gas daarvan, warm water en koken, en wat niet toe te wijzen is.
  § 22.
- **Ketelstarts per graaddag**: starts per volledige dag worden opgeslagen
  (alleen bij een betrouwbare branderdetectie) en per graaddag en per dag
  vergeleken met de periode vóór de regeling. § 23.

## [0.18.0-beta.8] - 2026-12-03

### Toegevoegd
- **Vergelijkbare huishoudens** op de detailpagina: het verbruik van jouw
  woning in een normaal jaar (uit je eigen gasmodel, vanaf je eigen
  stookgrens) naast het CBS-gemiddelde van een profiel dat je zelf kiest
  (Configureren → Woning → Vergelijk met; tien profielen uit "De
  energierekening januari 2026"). Met bron, jaar, "voorlopig" en een
  waarschuwing zolang het gasmodel nog onzeker is. Berekening:
  `docs/CALCULATIONS.md` § 20.

### Gewijzigd
- De geruststellende zin op het overzicht vergelijkt met het CBS-getal van
  het gekozen profiel in plaats van een vast landelijk gemiddelde van
  1.100 m³ (dat blijft alleen zonder gekozen profiel).

## [0.18.0-beta.7] - 2026-12-03

Bevat ook alles van 0.18.0-beta.6 (bediening vanuit het paneel), dat niet
apart is uitgebracht.

### Opgelost
- **Datakwaliteit 0 % terwijl er gewoon data was.** Elke waarschuwing kostte
  10 punten, zonder grens: negen keer dezelfde sprong van een thermostaat die
  zijn eigen radiator meet, gaf 0 %. Nu telt elk soort probleem één keer. De
  periodes zelf blijven uitgesloten van de analyse.
- **"Ruimte wordt warm gehouden door de rest van de woning" bij een ruimte
  met een radiator zonder thermostaatkop.** Die ruimte wordt door die
  radiator verwarmd zodra de ketel brandt; het advies verschijnt daar niet
  meer.

## [0.18.0-beta.6] - 2026-12-03

### Toegevoegd
- **Verwarming bedienen vanuit het paneel**: op het tabblad Regeling heeft
  elke ruimte een − en + knop bij het doel (stappen van 0,5 °C). Na de laatste
  tik gaat één commando naar de thermostaat. Met automatische regeling actief
  houdt de ruimte die temperatuur vast tot het volgende moment in het schema
  (zonder schema 4 uur) en volgt dan weer het programma; "Hervatten" gaat
  eerder terug. Met een ruimtesensor krijgt de thermostaat de gebruikelijke
  correctie. Met de regeling uit of op schaduw wordt alleen de thermostaat
  gezet, zoals vanuit zijn eigen app.
- **Raam of deur open wint ook van een handmatige waarde.** Staat een raam
  of deur langer open dan de ingestelde tijd, dan gaat de verwarming omlaag,
  ook als de ruimte met de hand is ingesteld (in het paneel of in de app van
  de thermostaat). Weer dicht: terug naar de handmatige waarde, of naar het
  programma als die intussen is afgelopen. Een wijziging door een andere
  automatisering en een met de hand uitgezette thermostaat blijven ongemoeid.

### Gewijzigd
- "Hervatten" zet de ruimte meteen terug op het programma, ook als het
  laatste commando minder dan de minimale tijd tussen wijzigingen geleden was.
- Een handmatige waarde wordt niet opnieuw gestuurd zolang een
  (cloud)thermostaat hem nog niet heeft gemeld (10 minuten).

## [0.18.0-beta.5] - 2026-12-01

### Toegevoegd
- **Comfortadvies per ruimte**: na 90 dagen meten één zin per ruimte met de
  temperatuur die de beste verhouding tussen comfort en stookkosten geeft
  (de laagste die comfortabel is voor het soort ruimte, voor gang en overloop
  hooguit 3 °C kouder dan de woonkamer; hoger alleen als een graad minder dan
  € 1 per maand kost). Nieuwe sensor "Comfortadvies" per ruimte en een blok in
  het paneel. De integratie houdt daarvoor een dagboek per ruimte bij, omdat
  Home Assistant warmtevraag maar ~10 dagen bewaart; bij de eerste start
  worden die dagen meteen meegenomen. Berekening: `docs/CALCULATIONS.md` § 19.

### Opgelost
- **Regeling wisselde om de paar minuten tussen voorverwarmen en eco.** Een
  kamer die voorverwarmt, warmt op; de berekende voorverwarmtijd werd dan
  korter dan de tijd tot het comfortblok, de kamer ging terug naar eco,
  koelde af en begon opnieuw. Elke wissel was een korte warmtevraag en een
  extra start van de ketel. Voorverwarmen houdt nu vast tot het comfortblok
  begint (of het schema verandert); uitlopen aan het eind van een blok net
  zo. Geldt voor alle ruimtes.
- Een wissel tussen comfort, voorverwarmen, eco en uitlopen gaat meteen naar
  de thermostaat, maar hooguit één keer per minimale tijd tussen
  wijzigingen. Eerder sloeg elke wissel die tijd over. Raam open, afwezig,
  zomer en een radiator zonder effect blijven direct.
- Evaluaties lopen niet meer door elkaar. Elke sensorupdate startte er een,
  ook terwijl een vorige nog op een (cloud)thermostaat wachtte; zo konden
  twee tegenstrijdige setpoints in dezelfde seconde vertrekken en in de
  verkeerde volgorde aankomen.
- Een thermostaat die een eigen commando van de laatste 10 minuten te laat
  meldt, telt niet meer als handmatige wijziging (en pauzeert de ruimte
  niet meer).

## [0.18.0-beta.4] - 2026-11-30

### Toegevoegd
- Overzicht als dashboard: een keteltegel met wat de ketel nu doet (brander
  aan, pomp, stand-by), vermogen, aanvoer en retour (als die er zijn), starts
  in 24 uur en het pendeloordeel. Klikken opent de ketel. Zonder aanvoer- en
  retoursensor staat er "aanvoer/retour: niet gemeten".

### Gewijzigd
- Minder tekst in beeld: uitleg staat achter "Uitleg" of in inklapbare
  secties. Regeling: één statusregel (seizoen, buitentemperatuur, stookgrens),
  de rest onder "Uitleg". Ketelpagina: betrouwbaarheid, brandertijd, warm
  water, pendelen, gas en kosten en aanvoertemperatuur zijn inklapbaar, met
  de kern (statuslabel of getal) in de kop.
- "Moet de verwarming uit om geld te besparen?" is een inklapbare kaart in
  dezelfde stijl, zonder zijrand.
- Statuslabels ook in de ruimtekaarten van overzicht en regeling.
- Kamer boven het doel terwijl er niet verwarmd wordt: "Koelt af" (neutraal),
  niet meer "Te warm" in rood.
- Kortere teksten in de keteltegels ("Brander aan", "Pomp", "Herhaald").

### Opgelost
- Woorden werden midden in het woord afgebroken ("Luchtvochtighe id",
  "bran-der"); afbreken gebeurt nu alleen tussen woorden.

## [0.18.0-beta.3] - 2026-11-30

### Toegevoegd
- Ketelfoto: kiezen uit afbeeldingen die al in Home Assistant zijn geüpload,
  of direct uploaden vanuit de editor. Een geplakt pad als
  `/config/image/<id>/original` of `/config/www/x.jpg` wordt omgezet naar het
  adres waarop Home Assistant het serveert.

### Gewijzigd
- Rustiger, moderner ontwerp van ruimte- en keteltegels: neutrale tegels,
  kleur alleen op een statuslabel met één woord (groen goed, oranje let op,
  rood fout; verwarmen in rood). Stoplicht voor luchtvochtigheid (40-60 %
  gezond, 30-40/60-70 % let op, daarbuiten fout) en temperatuur ten opzichte
  van het doel ("warmt op" in plaats van rood zolang er verwarmd wordt).
  Ventilatie zonder klasseletter (A-D).

### Opgelost
- Lange teksten liepen buiten tegels (ketel, KPI, meetregels met zekerheid).
- Een foto uit Home Assistant's image upload werd geweigerd (alleen `/local/` toegestaan).

## [0.18.0-beta.2] - 2026-11-30

Ketelanalyse, warmwaterdetectie en pendelbeoordeling. Eerst betrouwbaar
vaststellen wat de installatie doet, dan pas conclusies.

### Toegevoegd
- Eén ketelanalyse voor ketelpagina en stookscore (`boiler_analysis.py`,
  `boiler_data.py`): zelfde venster, instellingen en gegevens ⇒ zelfde uitkomst.
- Indirecte branderdetectie met hysterese, bevestigingstijd, overbrugging van
  korte dips en onbekende tijd bij meetonderbrekingen; ruwe en gefilterde starts
  naast elkaar; aantallen genegeerde pieken en overbrugde dips.
- Betrouwbaarheid van de detectie (hoog/redelijk/laag/onvoldoende) met redenen:
  dekking, drempel in een vast vermogensniveau, schommelingen, vermogensniveaus,
  controle met de gasmeter uur voor uur, typeplaatje (minimale/maximale belasting).
- Voorgestelde brandergrens uit het vermogenshistogram (en de gasmeter); nooit
  automatisch toegepast.
- Classificatie van brandertijd: ruimteverwarming, warm water (waarschijnlijk),
  mogelijk warm water, warmhouden, niet toe te wijzen, onvoldoende gegevens.
- Centrale verwerking van watersensoren (meterstand m³/l, debiet l/min, l/u,
  m³/u; type kiezen als de eenheid onduidelijk is), met resets, dalingen,
  uitschieters en onregelmatige intervallen.
- Adviserend oorzakenmodel voor korte cycli met schaduwschatting; vergelijkt de
  gemiddelde belasting met het minimum van de brander.
- Ketelpagina: status, vermogen, stroom, starts, brandduur (mediaan en
  gemiddelde), pomp, warm water, pendelen, betrouwbaarheid, oorzaken, gas en
  kosten per categorie, "Hoe is dit berekend?"; NL en EN; mobiel getest.
- Gas- en kostenoverzicht van de maand (`gas_breakdown`), volledig herleidbaar.
- Verversen kort na lokale middernacht.

### Gewijzigd
- Installatieonderdeel van de stookscore alleen bij betrouwbare detectie; de
  betrouwbaarheid is de datakwaliteit. Anders: ontbreekt, reden
  `boiler_detection_unreliable`.
- Pendelen met een schuivend venster van 60 minuten (ook over een klokuurgrens),
  alleen over gemeten tijd; korte laatste beurt van een warmtevraag apart.
- Opslaan van ketelinstellingen rekent de score direct opnieuw uit; een andere
  watersensor laat de warmwatergewoontes direct opnieuw leren.

### Opgelost
- Debietsensor als meterstand gelezen in de stookscore en bij het leren van
  warmwatergewoontes (HO-A-080).
- Douchen tijdens warmtevraag telde als 0 minuten warm water (HO-A-082).
- Overlappende warmtevraag van meerdere ruimtes dubbel geteld (HO-A-083).
- "Gemiddelde brandduur" toonde de mediaan (HO-A-086).
- Meterstijging in het uur van de vorige stand geplaatst; verwarmingsgas
  vandaag te laag tot de uurstatistiek bijliep (HO-A-087).
- Totale gaskosten bij een prijsentiteit tegen de huidige in plaats van de
  uurprijs (HO-A-089).

### Ongewijzigd (veiligheid)
- Automatisch warm water schakelen blijft uit (HO-A-041). De analyse leest
  alleen; er worden geen ketel- of veiligheidsinstellingen gewijzigd.

## [0.18.0-beta.1] - 2026-11-30

Eerste bèta na de engineering audit. Bevat de audit (`docs/ENGINEERING_AUDIT.md`)
samen met fase 1 en fase 2 van het verbeterplan, die eerder intern als 0.18.0
en 0.19.0 genummerd waren maar nooit zijn uitgebracht. Niet productiegereed:
zie `docs/PRODUCTION_READINESS.md` en `docs/OPEN_AUDIT_FINDINGS.md`.

### Engineering audit

#### Gewijzigd
- **Warm water wordt niet meer automatisch geschakeld** (audit HO-A-041):
  zonder maximale uitduur en zonder onderscheid tussen combiketel en
  voorraadvat (legionella) is dat niet verantwoord. Warm water dat de
  integratie eerder uitzette, gaat terug naar de vorige stand. Instellingen
  en geleerde gewoontes blijven bewaard.
- Stookscore: zonder betrouwbaar (gevalideerd) verbruiksonderdeel geen
  totaalscore, maar het oordeel "Nog in de leerfase" (of "Te weinig gemeten"
  bij minder dan 40 % meetdekking); de andere onderdelen blijven zichtbaar
  met een deelscore.
- Verbruik: de vergelijking heeft een band uit de onzekerheid van de
  stookgrens en de referentie. Alleen het deel boven de ondergrens van die
  band plus de marge kost punten. De marge van modellen van het eigen huis
  volgt hun voorspelfout.
- Mogelijke verspilling (was: verspilling): signalen per ruimte in
  ruimte-uren, gedeeld door ruimte-uren met warmtevraag. Meestoken door een
  radiator zonder thermostaatkop telt niet meer als verspilling en staat er
  apart bij.
- Teksten: "Hier lekken warmte en geld weg" vervangen door "Duidelijke
  verbeterpunten gevonden"; de uitleg van graaddagen noemt de geleerde
  stookgrens; de KPI-tegel heet "Gas per graaddag" (inclusief warm water);
  de score heet een eigen beoordelingsmethode, geen norm.

#### Toegevoegd
- Modelstatus voor de stookgrens (verzamelen, leren, voorlopig, gevalideerd,
  ongeldig), afgeleid van de regelgeschiktheid.
- Validatie van de stookgrens met CV(RMSE), NMBE en een melding als de
  controle doortrekken naar kouder weer test.
- "Hoe is dit berekend?" bij de score.
- Onafhankelijke referentietests (`tests/reference`) en een browserscenario
  voor de leerfase.
- Documentatie: auditregister, normenregister, berekeningenregister,
  modelvalidatie, onzekerheidsmodel, scoremethodiek, risico's,
  productiegereedheid, releasechecklist en openstaande bevindingen.

#### Opgelost
- "Radiator zonder effect" kon een ruimte onder de schimmelveilige
  temperatuur zetten.

#### Bekend en open
- HO-A-002: de vergelijking met een opgegeven warmteverlies gebruikt
  graaddagen boven de geleerde stookgrens en kan daardoor structureel
  meerverbruik tonen. Voorlopig opgevangen met band en statuspoort; de
  oplossing staat in `docs/OPEN_AUDIT_FINDINGS.md`.

### Fase 2: validatie en veiligheid (intern 0.19.0, niet uitgebracht)

Fase 2 van het verbeterplan: validatie en veiligheid.

#### Toegevoegd
- **Structurele veranderingen** in gas per graaddag worden herkend, met
  datum, grootte en, waar meetbaar, de oorzaak (meer of minder uren
  warmtevraag). Een verandering telt nooit vanzelf als besparing of
  verspilling: het verbruiksonderdeel van de score en de besparingsclaim
  vervallen zolang de vergelijking eroverheen zou gaan.
- **Geschiktheid van het model**: "informatief" of "regelwaardig". Alleen een
  regelwaardig model stuurt de zomerstand; anders geldt de vaste grens.
- **Referentiemodellen met versiebeheer**: ID, aanmaakdatum, periode,
  parameters, kwaliteit, validatie, warmtevraag en comfort; oude modellen
  blijven bewaard met de reden van vervanging. Bewust een nieuwe referentie
  vastleggen kan in Details → Referentiemodel. Opslag wordt automatisch
  omgezet.
- **Besparing in vier delen**: werkelijk (gemeten), verwacht (berekend),
  geschatte besparing met marge, en voorspelde besparing; geen claim als
  ruimtes vaker te koud waren.
- **Thermostaten terug naar hun eigen schema** als je de regeling uitzet of
  de integratie verwijdert (anders bleef bijvoorbeeld Tado op de laatste
  handmatige stand staan).
- Onderzoeksexport: `daily.csv` per dag (gas, weer, graaddagen, warmtevraag,
  dagsoort) en in de JSON versie, installatie, regelstand, meetdekking en
  alle referentiemodellen.
- Browsertests van het paneel (desktop en mobiel) en een CI-taak daarvoor.
- Documenten: `CONTROL_SAFETY.md`, `VALIDATION.md`, `RESEARCH_PROTOCOL.md`.

#### Opgelost
- Keuzelijst "toevoegen" toonde een dubbel plusteken.

### Fase 1: betrouwbaarheid (intern 0.18.0, niet uitgebracht)

Fase 1 van het verbeterplan richting 1.0 (`docs/IMPROVEMENT_PLAN.md`):
betrouwbaarheid.

#### Toegevoegd
- **Meetdekking en betrouwbaarheid** naast de stookscore. Meetdekking: welk
  deel van de oorspronkelijke gewichten echt gemeten is. Betrouwbaarheid: hoe
  goed die metingen zijn. Onder 40 % meetdekking geen totaalscore meer; het
  paneel toont per onderdeel of het gemeten is, en anders waarom niet en wat
  er nodig is. Nieuwe sensor "Meetdekking stookscore".
- Stookgrens: elke dag krijgt een soort (geen verwarming nodig, bewust niet
  verwarmd, andere warmtebron, onvoldoende gegevens, normale stookdag) op
  basis van de gemeten warmtevraag; elke weggelaten dag met reden.
- Pendelen per uur beoordeeld in context: normale korte cycli, vermoedelijk
  pendelen, herhaald pendelen, warm water, pomp zonder brander, onvoldoende
  gegevens. Optioneel een direct brandersignaal bij de ketel. Alleen voor
  cv-ketels.

#### Gewijzigd
- Stookgrens: robuuste regressie (Huber), basisverbruik ≥ 0 tijdens het
  fitten, validatie zonder informatie uit de testperiode, hooguit 25 % van
  de dagen weggelaten. Dagen worden niet meer weggelaten alleen omdat het
  gasverbruik laag was.
- Stookscore: comfort telt alleen nog te koud (te warm is al verspilling, en
  werd dubbel bestraft). Is comfort onder 50, dan nooit "Je stookt slim".
  Installatie gebruikt de uren met pendelen in plaats van "alles korter dan
  10 minuten".
- `docs/CALCULATIONS.md`: per onderdeel of het natuurkunde, statistiek, een
  aanname of een ontwerpkeuze is, met bronnen.

## [0.17.5] - 2026-11-30

### Verbeterd
- Ruimte-instellingen en ketel op de telefoon: entiteiten kies je nu uit een
  gewone keuzelijst (opent de eigen kiezer van je telefoon) in plaats van een
  typveld met suggesties, dat op iPhone geen lijst liet zien. Meerdere
  sensoren voeg je toe met "+ Toevoegen".
- Stookscore, verbruik: alleen het deel boven de onzekerheid van de
  referentie kost punten. Een opgegeven warmteverlies (energielabel,
  berekening) is ongeveer ±15 % nauwkeurig; tot 15 % meer gas dan berekend
  is dus geen aftrek.

## [0.17.4] - 2026-11-30

### Gewijzigd
- Stookscore, verbruik: de "natuurkundige" vergelijking gebruikt alleen nog
  een warmteverlies dat je zelf opgeeft (energielabel, berekening). Een
  warmteverlies dat uit je eigen gasmeter is gemeten vergeleek het huis met
  zichzelf; dan wordt nu vergeleken met je eigen huis, en dat staat erbij.
- De score heeft een vierde onderdeel: **installatie** (15 %). Uit de
  stroommeting van de ketel: hoeveel branderbeurten in 24 uur korter dan
  10 minuten waren (pendelen). Weging nu verbruik 40 %, verspilling 20 %,
  comfort 25 %, installatie 15 %.

### Toegevoegd
- Meerdere aanwezigheidssensoren per ruimte. De ruimte telt als bezet zodra
  één van de sensoren iemand ziet, en pas als leeg als geen enkele sensor
  iemand heeft gezien gedurende de afwezigheidstijd. Zo gaat de verwarming
  niet uit omdat één sensor je even niet ziet (achter een kast, stil aan je
  bureau). Een bestaande enkele sensor blijft gewoon werken.

## [0.17.3] - 2026-11-30

### Opgelost
- Een comforttemperatuur die je voor een ruimte instelde boven de algemene
  maximumtemperatuur (bijvoorbeeld badkamer 23 °C, maximum 21 °C) werd
  stilletjes afgekapt. De eigen comforttemperatuur van een ruimte gaat nu
  voor; het maximum begrenst alleen wat de regeling zelf toevoegt
  (veiligheidsgrens, voorverwarmen, aanwezigheid).
- Verandert de reden van de regeling (bijvoorbeeld van eco naar comfort
  omdat een comforttijd net is ingesteld), dan wordt meteen geschakeld in
  plaats van te wachten op de minimale tijd tussen wijzigingen.
- Slim warm water zette het warme water uit zodra er geen vast moment
  geleerd was, bijvoorbeeld bij onregelmatig gebruik. "Geen patroon" is nu
  "warm water blijft aan", niet "nooit nodig".

### Toegevoegd
- In het overzicht staat nu of er warm water beschikbaar is, en zo niet,
  waarom (nachtstand, iedereen weg, rond deze tijd zelden gebruikt), of voor
  welke ruimte het klaarstaat.

## [0.17.2] - 2026-11-29

### Opgelost
- Verspilling kon boven 100 % uitkomen ("8,3 van 6,8 uur"): de uren werden
  gedeeld door de opgetelde verwarmingsuren per ruimte. Nu is de basis het
  aantal uren per dag dat er warmte werd gevraagd (de ketel draaide voor
  iemand), en elke vorm van verspilling is daar een deel van.
- "Warm door de radiator zonder thermostaatkop" telde ook uren waarin de
  ruimte gewoon langzaam afkoelde na de avond. Nu alleen uren waarin de
  ruimte niet afkoelt: dan krijgt hij ergens warmte vandaan.

## [0.17.1] - 2026-11-29

### Opgelost
- Een warmtevraag-entiteit die tekst geeft (bijvoorbeeld een Tado-modus
  "HOME") telde als "vraagt warmte". Daardoor leek een ruimte 24 uur per dag
  te stoken en werd een ruimte met een radiator zonder thermostaatkop
  onterecht als "meegestookt" geteld. Tekst wordt nu genegeerd (dan geldt de
  stookstand van de thermostaat zelf) en er komt een melding onder
  Reparaties.
- Het paneel kreeg de details van de stookgrens (weggelaten dagen,
  validatie) niet door; nu wel.
- Comfort zonder gemeten comforturen toonde "–%".

## [0.17.0] - 2026-11-29

### Verbeterd: stookgrens
- Koude dagen waarop de verwarming duidelijk uit stond (gas op
  warmwaterniveau) tellen niet mee: dat is gedrag, niet het huis.
- Bandbreedte: het paneel toont waar de stookgrens waarschijnlijk ligt
  (bijvoorbeeld 13,0-14,5 °C), niet alleen één getal.
- Validatie op onbekende dagen: leren op de eerste 75 % van de dagen,
  voorspellen op de laatste 25 %. Bij meer dan 35 % fout zegt het paneel dat
  het verbruik recent veranderd is of het model niet past.

### Verbeterd: stookscore
- Vaste referentie: het gasmodel van vóór de automatische regeling wordt één
  keer vastgelegd (alleen als het onbekende dagen goed voorspelt), zodat de
  vergelijking niet meeschuift met de besparing die de regeling zelf maakt.
- Comfort weegt zwaarder (verbruik 45 %, verspilling 25 %, comfort 30 %) en
  telt ook comforturen waarin een ruimte meer dan 1 °C te koud was. Minder
  gas door het koud te hebben levert geen betere score op.

### Toegevoegd
- Comfortbewaking in de zomerstand: een ruimte die tijdens zijn comforttijd
  meer dan 1,5 °C te koud is, wordt toch verwarmd.

## [0.16.0] - 2026-11-29

### Gewijzigd
- **De stookscore komt nu alleen uit metingen**, elk met een genoemde
  referentie: verbruik (50 %): verwarmingsgas per graaddag tegen wat je huis
  volgens zijn warmteverlies nodig heeft, of anders tegen je eigen eerdere
  weken; verspilling (30 %): gemeten uren raam open, radiator zonder effect
  en meestoken, als deel van alle verwarmingsuren; comfort (20 %): hoe ver
  ruimtes van hun ingestelde temperatuur zitten. Adviezen, regelstand en
  ruimtes zonder comforttijd staan erbij als uitleg, maar geven geen eigen
  strafpunten meer. Onderdelen zonder genoeg metingen staan als "nog aan het
  leren" vermeld.

## [0.15.0] - 2026-11-29

### Toegevoegd
- **Stookgrens van jouw huis**, geleerd uit gasverbruik per dag tegen de
  buitentemperatuur (sensor "Stookgrens", en in het paneel bij het seizoen).
  Zonder genoeg koude én warme dagen blijft hij onbekend en geldt de
  standaard.

### Gewijzigd
- De zomerstand schakelt rond de geleerde stookgrens (een graad erboven of
  eronder) in plaats van vast tussen 14,5 en 16,5 °C.
- Graaddagen voor "gas per graaddag" en de gemeten besparing tellen vanaf de
  geleerde stookgrens; warme dagen zonder stoken vertekenen de vergelijking
  niet meer.

## [0.14.0] - 2026-11-29

Kwaliteit: alle regels van niveau goud van de Home Assistant Integration
Quality Scale (zie `quality_scale.yaml`).

### Toegevoegd
- Herstelmeldingen (Instellingen → Reparaties):
  - een gekoppelde entiteit bestaat niet meer (hernoemd of verwijderd), met
    de lijst en waar hij gebruikt werd; verdwijnt vanzelf als het opgelost is;
  - een andere automatisering past een geregelde thermostaat aan: de
    melding noemt de automatisering en de ruimte. De ruimte pauzeert zoals
    bij een handmatige wijziging; in het paneel staat nu "aangepast door een
    andere automatisering" in plaats van "handmatige wijziging".
- `docs/REFERENCE.md`: alle entiteiten, acties en het event, hoe vaak alles
  bijwerkt, voorbeeldautomatiseringen en bekende beperkingen.

### Gewijzigd
- Vijf detailsensoren per ruimte staan bij nieuwe installaties standaard
  uit (hersteltijd per graad, tijdconstante, warmte uit rest van woning,
  stabiliteit, effect ventilatie). Bestaande entiteiten blijven zoals ze zijn;
  in het paneel zie je de waarden altijd.
- Fouten bij het lezen van de recorder en bij de analyse zijn vertaald.

## [0.13.2] - 2026-11-29

Kwaliteit: alle regels tot en met niveau zilver van de Home Assistant
Integration Quality Scale (zie `quality_scale.yaml`).

### Verbeterd
- Elk veld in het instelscherm heeft een korte uitleg (Nederlands en Engels).
  Bij de afwezig-schakelaar staat nu dat hij aan moet staan als iedereen weg
  is (een "thuismodus"-schakelaar werkt precies andersom).
- Lukt het opslaan van een rapport niet, dan is de foutmelding vertaald en
  noemt hij de map.
- Documentatie: alle instellingen met standaardwaarde en uitleg in
  `docs/INSTALLATION.md`.
- Tests: van 91 naar boven 95 % van de code; instelscherm 100 %, meldingen
  en websocket inclusief foutpaden.

## [0.13.1] - 2026-11-29

### Opgelost
- Zet een andere automatisering bij vertrek de thermostaten uit, dan zag de
  regeling dat als "met de hand aangepast" en bleef de ruimte tot 4 uur
  gepauzeerd, ook na thuiskomst. Een pauze die begint terwijl iedereen weg
  is, stopt nu zodra er iemand thuis is.

## [0.13.0] - 2026-11-29

### Toegevoegd
- Slim warm water: leert per weekdag en uur wanneer jullie warm water
  gebruiken (watermeter en ketelstroom, 4 weken). In stille uren houdt de
  ketel het water niet warm; de eerste week alleen leren.
- Warm water koppelen aan ruimtes: gaat bijvoorbeeld de badkamer op
  comfort, dan staat warm water een half uur vooraf aan, wat er ook geleerd
  is of welk "uit"-venster er ook loopt.
- Meestook-bescherming: is een ruimte met radiator zonder thermostaatkop
  meer dan 1 °C te warm, dan warmen de andere ruimtes op in stapjes van een
  halve graad. Zichtbaar op de Regeling-tab.
- Per ruimte "Maximaal omlaag": hoeveel graden onder comfort de ruimte mag
  zakken. Kleinere sprongen, rustiger stoken.
- Advies "Warm door de radiator zonder thermostaatkop" noemt nu welke
  ruimtes toen stookten, in uren.

## [0.12.7] - 2026-11-29

### Toegevoegd
- Ketelkaart: "Vermogen nu" (W) en "Stroom 24 uur" (kWh, met kosten volgens
  de ingestelde stroomprijs), uit de stroommeting van de tussenstekker.

## [0.12.6] - 2026-11-29

### Opgelost
- Met een watermeter-meterstand (m³) telde alle ketel-tijd tussen twee
  meterstanden als warm water (soms uren). Nu wordt elke toename geplaatst
  vlak voor de nieuwe meterstand, zo lang als dat volume bij een gewone kraan
  duurt (20 liter is ongeveer 3 minuten).

### Toegevoegd
- Ketelkaart: brandtijd zonder warmtevraag én zonder waterverbruik wordt
  apart genoemd: meestal het warmhouden van warm water (comfortstand).

## [0.12.5] - 2026-11-29

### Gewijzigd
- Batterijen per ruimte: automatisch tellen alleen nog de thermostaat en
  apparaten in het gebied van dezelfde integratie als die thermostaat mee
  (zoals Tado-radiatorkranen). Weerstations, knoppen en andere apparaten in
  dezelfde ruimte vallen weg. Zelf gekozen batterijen blijven meetellen.

## [0.12.4] - 2026-11-29

### Gewijzigd
- Nieuwe README in gewone taal.
- Ketelkaart: de eerste tegel heet nu "Ketel nu: draait / staat stil".
- De tabel met maximale aanvoertemperaturen heeft per regel een kruisje om
  een instelling te verwijderen, en zegt duidelijk dat het een logboek is:
  de temperatuur zelf stel je in de Tado-app of op de ketel in.

## [0.12.3] - 2026-11-29

### Gewijzigd
- Het label van de regeling en de melding zeggen nu "raam of deur open" in
  plaats van "raam open", want het kan ook een deur zijn.

## [0.12.2] - 2026-11-29

### Gewijzigd
- Batterij-icoon groen als de batterij in orde is, rood als hij bijna leeg is.
- Staat er een raam of deur open, dan pulseert er een rood icoon (deur of
  raam) naast de naam van de ruimte, in het overzicht, bij Ruimtes en bij
  Regeling. Het verschijnt en verdwijnt direct, zonder de pagina te
  verversen. Wie "minder beweging" heeft ingesteld, krijgt een stilstaand
  rood icoon.

## [0.12.1] - 2026-11-29

### Opgelost
- Test voor het eigen weekschema faalde op GitHub (nieuwere testomgeving):
  de test maakt nu eerst de integratie aan, dan de verbinding, en zet pas
  daarna de klok.
- De testomgeving staat vast op dezelfde versie als lokaal
  (`pytest-homeassistant-custom-component==0.13.316`).
- GitHub-acties bijgewerkt (checkout v5, setup-python v6) voor de Node
  20-waarschuwing.

## [0.12.0] - 2026-11-30

### Toegevoegd
- **Warm water** in de ketelsectie: kies de warmwater-entiteit (bijvoorbeeld
  Tado via OpenTherm) en een venster "uit vanaf / weer aan om" (een
  tijd-entiteit zoals bedtijd en opstaantijd, of een vaste tijd), en
  eventueel "ook uit als iedereen weg is". Werkt in de stand Actief. Daarna
  gaat het warme water terug naar de stand van daarvoor; handmatig aanzetten
  in het venster wordt gerespecteerd tot het venster voorbij is.
- **Watermeter**: ketel-tijd terwijl er water stroomt en geen ruimte warmte
  vraagt, telt als warm water ("Warm water vandaag: 28 minuten branden, 15%
  van de branduren"). Werkt met een meterstand of een debietsensor.
- **Maximale aanvoertemperatuur vergelijken**: noteer bij elke verandering
  (in de Tado-app of op de ketel) de nieuwe waarde. Per instelling toont de
  ketelkaart het gasverbruik per graaddag (minstens 3 stookdagen) en het
  verschil met de vorige instelling.

## [0.11.0] - 2026-11-30

### Toegevoegd
- **Ketel** in het tabblad Instellingen. Gegevens: merk, type, bouwjaar,
  laatste onderhoud (met datum voor het volgende onderhoud) en een eigen
  foto uit de map `www` (`/local/...`; geen afbeeldingen van internet).
- Uit een stroommeting (slimme stekker) of aan/uit-entiteit: of de ketel nu
  draait, branduren, starts en gemiddelde brandduur van de laatste 24 uur.
  Met een aparte "brander aan"-grens ziet hij pomp en brander apart.
- **Pendelen**: veel korte branderbeurten (minstens 6 starts, meer dan de
  helft korter dan 10 minuten, minstens 4 starts per branduur).
- **Ketel zonder warmtevraag**: minuten dat de ketel draaide terwijl geen
  ruimte warmte vroeg (meestal warm water).
- Met een retourtemperatuur: **condenseert de ketel?** (retour onder 55 °C).

## [0.10.0] - 2026-11-30

### Toegevoegd
- **Ruimtes beheren in het paneel** (tab Instellingen → Ruimtes). Toevoegen,
  bewerken en verwijderen op één plek, in een rustig venster: Ruimte
  (gebied, naam, thermostaat), Temperatuur, Comforttijd, Ramen en
  aanwezigheid, en de rest ingeklapt onder "Meer opties". Kies je bij een
  nieuwe ruimte een gebied, dan vult het venster de thermostaat, sensoren,
  ramen en aanwezigheid uit dat gebied alvast in. De integratie laadt na
  opslaan vanzelf opnieuw. Via Apparaten en diensten werkt het ook nog.
- WebSocket-commando's `rooms`, `room_suggest`, `room_save` en
  `room_delete` (alleen beheerders), met dezelfde controle als de
  configuratiewizard.

## [0.9.9] - 2026-11-30

### Toegevoegd
- **Gemiddelde van alle metingen in een ruimte.** De regeling middelt nu
  automatisch de thermostaat van de ruimte, andere thermostaten
  (radiatorkoppen) in hetzelfde gebied, de kamersensor en nieuwe "extra
  temperatuursensoren" (meerdere te kiezen bij de ruimte). Een sensor die
  vastzit of geen waarde geeft, valt weg. Uit: alleen de eigen thermostaat.
  Let op: Tado geeft per zone één temperatuur; losse Tado-kranen hebben
  geen eigen meting in Home Assistant.
- De uitlegregel op de kaart noemt elke meting ("Woonkamer 18,1° +
  Kop 2 19,1° + Netatmo 20,1° → gemiddeld 19,1° · doel 20,0°"); een
  vastgelopen sensor staat erbij met "(genegeerd)".

## [0.9.8] - 2026-11-30

### Gewijzigd
- **Regelen op het gemiddelde.** Zonder kamersensor regelt de integratie op
  de thermostaat. Met een kamersensor (en de schakelaar aan, standaard) op
  het gemiddelde van thermostaat en kamersensor. Twee sensoren die elk een
  beetje scheef hangen (een hoog aan de muur, een achter het gordijn) zitten
  samen meestal dichter bij wat je voelt. Schakelaar uit: alleen de
  thermostaat; de kamersensor is dan alleen ter info. Een onbetrouwbare
  kamersensor wordt nooit gebruikt.
- Elke ruimtekaart heeft één uitlegregel: waarop geregeld wordt
  ("Thermostaat 17,6° + kamersensor 19,2° → gemiddeld 18,4° · doel 18,0° ·
  thermostaat op 17,0°"). De grote temperatuur op de kaart is de waarde
  waarop geregeld wordt, en "Doel" is het doel van de ruimte (niet de
  gecorrigeerde waarde die naar de thermostaat gaat).

## [0.9.7] - 2026-11-30

### Opgelost
- Een verbeterpunt verbergen of een week snoozen verhoogde de stookscore.
  Verborgen punten tellen nu gewoon mee: een melding wegklikken verandert
  niets aan hoe je stookt. Onder "Waarom deze score?" staan ze met
  "(verborgen)" erachter.

## [0.9.6] - 2026-11-29

### Gewijzigd
- De tegel "Verbruik deze week" heet nu "Gas voor verwarming deze week" en
  zegt in gewone taal wat er aan de hand is ("55% meer dan normaal",
  "net als normaal"). Achter "Wat betekent dit?" staat een uitleg met
  voorbeeld van wat een graaddag is en waarom we zo vergelijken; de
  m³-per-graaddag-getallen staan alleen nog in die uitleg.
- De redenen bij de stookscore zeggen "meer gas dan normaal voor hetzelfde
  weer" in plaats van "per graaddag".

## [0.9.5] - 2026-11-29

### Toegevoegd
- **Melding "luchten klaar".** Zet je een raam of deur open, dan onthoudt de
  integratie het doel van dat moment (comfort in de comfortperiode, anders
  eco). Was de kamer warmer, dan krijg je een melding zodra hij daarop is
  afgekoeld ("Woonkamer is gelucht: 20,0 °C, je kunt de balkondeur weer
  dichtdoen"). Was hij al op temperatuur, dan na 1 graad afkoelen, nooit
  lager dan eco. Eén melding per keer openen.
- **Tabblad Instellingen** in het paneel: per soort melding aan of uit
  (sensor vastgelopen, schimmelrisico, raam open tijdens verwarmen,
  regeling, weekoverzicht, luchten klaar), naar wie meldingen gaan, een
  knop "Testmelding sturen", uitleg over luchten en een snelkoppeling naar
  de instellingen van de regeling. Keuzes in het paneel gaan voor op die in
  de integratie-opties en vragen geen herstart.

## [0.9.4] - 2026-11-29

### Toegevoegd
- **Wachttijd voor ramen en deuren**, per ruimte (standaard 2 minuten,
  instelbaar 0 tot 60). Pas als een raam of deur langer dan die tijd open
  staat, gaat de verwarming naar de ondergrens. Even een deur doorlopen
  verandert dus niets (en kost geen API-aanroep). Is alles weer dicht, dan
  gaat het programma meteen verder. In het venster van een ruimte staat een
  blok "Ramen en deuren" met de sensoren, open of dicht, en de wachttijd.
  De melding "raam staat al 30 minuten open" telt vanaf het echte openen.
- **Batterijen per ruimte.** Batterijen worden automatisch gevonden op de
  apparaten van de gekozen thermostaat en sensoren, en op apparaten of
  entiteiten in het gebied van de ruimte. Andere (bijvoorbeeld Tado-
  radiatorkranen, die een apart apparaat zonder gebied zijn) kies je bij de
  ruimte onder "Batterijen". Een rood batterij-icoon op de kaart en in het
  overzicht bij bijna leeg (melding "laag", of 20 % of minder), en een
  lijst in het venster onder Status.

## [0.9.3] - 2026-11-29

### Toegevoegd
- **Radiator geeft geen warmte.** Vraagt een thermostaat 3 uur of langer
  warmte terwijl de kamer minstens 0,5 °C onder het doel blijft en minder
  dan 0,3 °C warmer wordt, dan komt er geen warm water in de radiator
  (vastzittende ventielpen, lucht, dicht handwiel). De analyse meldt dat als
  verbeterpunt met wat je kunt controleren. De regeling beschermt ook live:
  na 3 uur vrijwel volle warmtevraag (≥ 90 %) zonder effect vraagt hij 6 uur
  geen warmte voor die ruimte, zodat de ketel niet voor niets draait. Je
  krijgt een melding en kunt het met "hervatten" direct opheffen.
- **Radiator zonder thermostaatkop** als instelling per ruimte (bijvoorbeeld
  de radiator die openstaat zodat de cv kan rondpompen). Voor zo'n ruimte
  telt de analyse de uren dat hij meer dan 1 °C te warm werd terwijl een
  andere ruimte warmte vroeg, en geeft vanaf gemiddeld 1 uur per dag een
  advies (half dichtdraaien, of een automatisch overstortventiel laten
  plaatsen).

## [0.9.2] - 2026-11-29

### Opgelost
- De "laagste veilige temperatuur" tegen schimmel kon de ecotemperatuur
  optillen tot boven de comforttemperatuur van de ruimte. Een slaapkamer
  met comfort 18 °C en vochtige lucht ging zo naar 21 °C (het maximum).
  Nu is de comforttemperatuur van de ruimte altijd de bovengrens, en telt
  de veilige temperatuur alleen mee als de schatting minstens middelmatig
  betrouwbaar is. Te vochtige lucht blijft een advies (meer ventileren).

## [0.9.1] - 2026-11-29

### Opgelost
- Direct na een herstart stuurde de regeling al opdrachten, voordat de eerste
  analyse klaar was en terwijl kamersensoren nog onbeschikbaar waren. Een
  ruimte die aan het uitlopen was (verwarming eerder terug voor bedtijd)
  kreeg daardoor weer de comforttemperatuur. Nu wacht de regeling op de
  eerste analyse (hooguit 15 minuten). Raam open, iedereen weg en zomer
  gaan wel direct door.

## [0.9.0] - 2026-11-29

### Toegevoegd
- **Stookoordeel.** Bovenaan het overzicht een score van 0 tot 100 met een
  oordeel: "Je stookt slim", "Redelijk, maar het kan slimmer" of "Hier lekken
  warmte en geld weg", plus de redenen erachter. De score begint op 100;
  alles wat energie of comfort kost gaat eraf (verwarmen met open raam,
  doorschieten, regeling uit, ruimtes zonder comforttijd, meer verbruik dan
  normaal). Sensorproblemen tellen niet mee.
- **Verbruik eerlijk vergeleken**: gas per graaddag deze week tegenover je
  eigen gemiddelde, zodat een koude week geen "slechte" week is.
- **Wat kost warmte nu**: je hele huis op 20 °C kost bij het huidige weer
  ongeveer € x per uur, en wat één graad lager per maand scheelt. Met een
  uitleg waarom helemaal uitzetten minder oplevert dan het lijkt.
- **Seizoen**: Automatisch (72-uursgemiddelde van de buitentemperatuur, met
  een marge tussen 14,5 en 16,5 °C), Stookseizoen of Zomer. In de zomer
  stuurt de regeling de ondergrens en is er geen stookoordeel.
- **Eén lijst "Wat kun je verbeteren"** in plaats van aandachtspunten en
  adviezen apart. Gesorteerd op impact; elk punt kun je een week verbergen
  of niet meer tonen, en weer terughalen.
- **Regeling: compacte kaarten** per ruimte met temperatuur, doel, status en
  de volgende wissel. Een tandwiel opent een venster met de tabbladen
  Temperaturen, Weekschema, Aanwezigheid en Status. De algemene
  instellingen en het logboek zitten achter het tandwiel bovenaan.
- Status "houdt warm (12 %)" als een thermostaat met een klein vermogen de
  temperatuur vasthoudt, in plaats van "verwarmt".

## [0.8.3] - 2026-11-29

### Opgelost
- Een dode kamersensor leek na elke herstart van Home Assistant weer "vers",
  omdat Home Assistant dan het moment van de laatste wijziging opnieuw zet.
  De regeling kijkt nu ook naar de analyse: zag die de waarde tot de laatste
  twee uur bevroren, dan gebruikt de regeling de thermostaat.

## [0.8.2] - 2026-11-29

### Opgelost
- Een vastgelopen kamersensor (bijvoorbeeld een lege batterij, al uren
  dezelfde waarde) werd nog wel als kamertemperatuur gebruikt. Bleef die op
  een hoge waarde hangen, dan dacht de regeling dat de kamer warm was en
  begon hij nooit met voorverwarmen. Nu gebruikt de regeling dan de meting
  van de thermostaat.

### Gewijzigd
- Tijd-entiteiten met hetzelfde begin en eind (bijvoorbeeld een automatisering
  die zo "vandaag geen comforttijd" aangeeft) staan in het paneel als
  "geen comforttijd" in plaats van "10:00–10:00".

## [0.8.1] - 2026-11-29

### Toegevoegd
- **Verwarmen op aanwezigheid, per ruimte.** Alleen voor ruimtes met een
  aanwezigheidssensor, en standaard uit. Twee schakelaars:
  "Verwarmen bij aanwezigheid" (buiten de comforttijd naar comfort als er
  iemand is; zonder schema verwarmt de ruimte dan alleen op aanwezigheid) en
  "Lager bij afwezigheid" (binnen de comforttijd naar de ondergrens als er
  een tijd niemand is). Twee tijden per ruimte: "Aanwezig na" (standaard 5
  min) en "Afwezig na" (standaard 30 min).
- Aanwezigheid werkt met gewone bewegingsmelders die steeds kort aan en uit
  gaan: aanwezig betekent beweging verspreid over minstens "Aanwezig na"
  minuten, dus iemand die alleen doorloopt start de verwarming niet. Afwezig
  betekent "Afwezig na" minuten geen beweging. Daartussen verandert er
  niets. Raam open en iedereen weg gaan altijd voor.
- In het paneel een blok "Aanwezigheid" per ruimte met de huidige toestand,
  wanneer de sensor het laatst iets zag, en bij een slaapkamer de
  waarschuwing dat een bewegingsmelder geen slapende mensen ziet.

### Opgelost
- Twee tests hingen af van het tijdstip waarop ze draaiden.

## [0.8.0] - 2026-11-29

### Toegevoegd
- **Eigen weekschema per ruimte**, gemaakt in het paneel (tab Regeling). Een
  Schema-helper in Home Assistant is niet meer nodig. Per dag maximaal zes
  blokken, blokken over middernacht mogen, met knoppen om maandag naar de
  werkdagen of de hele week te kopiëren. Een balk per dag laat de blokken
  zien. Het schema wordt in de integratie opgeslagen en blijft na een
  herstart bewaard. Na opslaan reageert de regeling meteen, zonder op de
  minimale tijd tussen wijzigingen te wachten.
- WebSocket-commando `heating_optimizer/set_schedule` (alleen beheerders).

### Gewijzigd
- Volgorde van de comfortbron: tijd-entiteiten, dan het eigen weekschema,
  dan een Schema-helper.
- Ruimtes zonder comforttijd tonen in het paneel direct de knop
  "Eigen weekschema maken" in plaats van een verwijzing naar de instellingen.

### Opgelost
- Sinds 0.7.2 toonde het paneel bij een ruimte met alleen tijd-entiteiten
  (zonder schema) de melding "kies een schema" in plaats van de regeling.

## [0.7.2] - 2026-11-28

### Gewijzigd
- **Terugval naar tijden.** Zijn bij een ruimte zowel tijd-entiteiten als een
  schema ingesteld, dan gaan de tijden voor. Geeft een bron geen bruikbaar
  antwoord (schema verwijderd of onbeschikbaar, tijd onleesbaar), dan wordt
  de andere gebruikt in plaats van te blijven wachten.
- **Duidelijker paneel.** Per ruimte staat welke comfortbron wordt gebruikt,
  met de tijden (bijvoorbeeld 01:00–09:30), of het nu comforttijd is en de
  volgende wissel. Een kapot schema of onleesbare tijd wordt met naam
  gemeld. Staat de regeling uit, dan zegt het paneel dat.
- Ruimte-apparaten worden aan het woning-apparaat gekoppeld zonder de
  verouderde `via_device` en `async_get_device`, zodat de waarschuwingen van
  Home Assistant (stoppen in 2027.8) verdwijnen.

### Opgelost
- "Laagste kamertemperatuur" telde ook de doeltemperatuur mee, waardoor de
  vorstbeveiliging van Tado (5 °C) als kamertemperatuur gold. Nu is het de
  laagste gemeten temperatuur (2e percentiel, één uitschieter telt niet).
- Een vermogenssensor die alleen 0 W meldt gaf een warmteverlies van 0 W/K.
  Een verwarming die (bijna) niet heeft gedraaid geeft nu "onbekend".
- Het paneel meldde "customElements … already been used" als de module twee
  keer werd geladen.

## [0.7.1] - 2026-11-28

### Toegevoegd
- Comforttijden uit **tijd-entiteiten** in plaats van een schema: per ruimte
  "Comfort vanaf" en "Comfort tot" (input_datetime, tekst zoals `01:00`, of
  een tijdstempel-sensor). Handig voor een slaapcoach die je bedtijd
  verschuift: de verwarming schuift mee, inclusief voorverwarmen. Tijden
  mogen over middernacht gaan.

### Opgelost
- Instelvakjes in de tab staan netjes uitgelijnd.

## [0.7.0] - 2026-11-28

### Toegevoegd
- **Afwezigheidsstand.** Opties → Afwezigheidsstand: personen (afwezig als
  niemand thuis is) en/of een afwezig-schakelaar, met een wachttijd
  (standaard 15 min). Is iedereen weg, dan gaan geregelde ruimtes naar hun
  ondergrens; bij thuiskomst direct terug naar het schema.
- **Meldingen.** Opties → Meldingen: meldingsentiteiten of een
  meldingsactie, en welke soorten: vastgelopen sensor, schimmelrisico, raam
  langer dan 30 minuten open tijdens verwarmen, regeling (daglimiet of fout)
  en een weekoverzicht op maandagochtend. Elke melding hoogstens eens per
  24 uur zolang het probleem blijft.
- **Gemeten besparing.** De datum waarop de regeling voor het eerst op
  Actief gaat, wordt bewaard. Daarna vergelijkt Heating Optimizer het
  dagelijkse gasverbruik met een voor het weer gecorrigeerde basis van
  daarvoor (graaddagen). Nieuwe sensoren *Gemeten besparing* (%) en
  *Gemeten besparing (geld)*, met bandbreedte.

### Gewijzigd
- **Rustiger tab** met vier tabbladen: *Overzicht* (één statusregel, vier
  kerngetallen, ruimtes, belangrijkste adviezen), *Ruimtes* (grafiek en
  waarden in groepen; onbekende waarden standaard verborgen), *Regeling*
  en *Details* (alle waarden, adviezen, datakwaliteit, begrippen).
- Vertrek en thuiskomst sturen direct bij, zonder minimale wachttijd.

## [0.6.0] - 2026-11-28

### Toegevoegd
- **Compensatie met kamersensor.** Heeft een ruimte een losse
  temperatuursensor, dan beslist de regeling op basis daarvan en stuurt de
  thermostaat `doel + (meting thermostaat − meting kamer)`. Zo sluit een
  radiatorknop die bij de radiator of achter een gordijn meet pas als de
  kamer echt warm is. Per ruimte aan/uit (standaard aan), maximaal ±3 °C
  (instelbaar). Geen compensatie bij open raam of als de kamersensor al
  6 uur dezelfde waarde geeft (bijvoorbeeld een lege batterij). Een nieuwe
  opdracht alleen bij ≥ 1 °C verschuiving of een andere beslissing, om
  cloud-API's zoals Tado te sparen.
- Tab: per ruimte wat er naar de thermostaat gaat en hoe groot de correctie
  is; schakelaar voor compensatie; instelling voor de maximale correctie.

## [0.5.0] - 2026-11-28

### Toegevoegd
- **Automatische regeling** (opt-in, standaard uit). Select *Automatische
  regeling*: uit, schaduw (alleen tonen) of actief. Per ruimte een
  comfortschema (Home Assistant Schema-helper), een schakelaar en instelbare
  comfort-, ecotemperatuur en toegestane daling. Woninginstellingen:
  maximumtemperatuur, minimale tijd tussen wijzigingen, daglimiet en
  standaard voorverwarmtijd. Alles herstelt na een herstart.
- Regelaar: voorverwarmen met geleerde hersteltijd (met veiligheidsmarge),
  uitlopen aan het eind van een comfortblok, raam open naar ondergrens,
  ondergrens = max(eco, schimmelgrens), nooit boven het maximum, pauze bij
  een handmatige wijziging tot het volgende schemamoment.
- Sensor *Regelaar* per ruimte met de beslissing en de reden.
- Tab: blok *Automatische regeling* met stand, instellingen, wijzigingen
  vandaag en logboek; per ruimte de beslissing, het schema, een schakelaar,
  instelvelden en "Hervat".
- Event `heating_optimizer_control_action` bij elke actie.

## [0.4.0] - 2026-11-28

### Toegevoegd
- **Luchtvochtigheid per ruimte.** Nieuwe sensoren: *Tijd met gezonde
  luchtvochtigheid* (40–60 %), *Schimmelrisico op koude plekken* (uren per
  koude dag dat het koudste oppervlak naar schatting ≥ 80 % vochtig is) en
  *Laagste veilige kamertemperatuur* (hoe ver je kunt verlagen zonder
  schimmelrisico). De oppervlaktetemperatuur wordt geschat uit binnen- en
  buitentemperatuur en het isolatieniveau van de woning.
- Adviezen: *Kans op schimmel op koude plekken*, *Vochtige lucht*,
  *Droge lucht*. Is de lucht zo vochtig dat de veilige temperatuur boven
  21 °C uitkomt, dan is het advies om de vochtigheid te verlagen, niet om
  harder te stoken.
- Tab: luchtvochtigheid en dauwpunt in de kop van elke ruimte, en in het
  ballonnetje van de grafiek.

### Gewijzigd
- Getallen in Nederlandse adviesteksten en toelichtingen met een komma.

## [0.3.0] - 2026-11-28

### Toegevoegd
- **Ventilatie per ruimte**: type (geen, natuurlijk A, mechanische toevoer B,
  mechanische afzuiging C, gebalanceerd met WTW D, mechanisch en natuurlijk)
  en optioneel een entiteit met de ventilatiestand (ventilator, keuzelijst,
  getal, schakelaar). Nieuwe sensor **Effect ventilatie op warmteverlies**:
  hoeveel sneller de ruimte afkoelt bij hoge dan bij lage ventilatie,
  gecorrigeerd voor de buitentemperatuur.
- Tab: per ruimte een duidelijke kop met **nu**, **ingesteld**, **status**
  (verwarmt / verwarmt niet) en ventilatie, live bijgewerkt.
- Tab: **interactieve grafiek** met 7 dagen historie, zoom 24 uur / 48 uur /
  7 dagen, verschuiven door te slepen, met schuifbalk of pijltjes, en een
  ballonnetje met tijd, kamer-, doel- en buitentemperatuur en
  verwarmingsstatus. Warmtevraag als balk onder de grafiek.

## [0.2.1] - 2026-11-28

### Gewijzigd
- De tab in de zijbalk heet nu **Heating Optimizer**.
- Betrouwbaarheid wordt getoond als "zekerheid" met één tot drie bolletjes,
  los van het label gemeten/berekend/geschat. Zo leest "geschat · laag"
  naast een bedrag niet meer als "lage kosten". Betere leesbaarheid van de
  labels, ook in het donkere thema.
- Adviezen zijn inklapbaar (standaard ingeklapt).
- Ruimtes staan boven de adviezen.

## [0.2.0] - 2026-11-28

### Toegevoegd
- Eigen tab **Verwarming** in de zijbalk van Home Assistant (uit te zetten in
  de opties). Toont overzicht, volledige adviezen (probleem, oorzaak,
  voorstel, comfort, betrouwbaarheid, onderliggende metingen), per ruimte
  alle waarden met uitleg in gewone taal en waarom iets onbekend is, een
  temperatuurgrafiek van 48 uur met opwarm- en afkoelperiodes,
  datakwaliteit en begrippenlijst. Nederlands en Engels, werkt op mobiel.
- WebSocket-commando `heating_optimizer/result` (alleen lezen) voor de tab.
- Optie **Bekend warmteverlies woning (W/K)**, bijvoorbeeld uit een
  energieadvies. Wordt gebruikt zolang de gemeten waarde ontbreekt en
  gemarkeerd als "opgegeven".

### Gewijzigd
- Temperatuurverschillen (stabiliteit, afwijking, doorschieting, warmte uit
  rest van woning) worden getoond in °C in plaats van K. Home Assistant kan
  eenmalig melden dat de eenheid van de statistieken is gewijzigd; kies dan
  "statistieken bijwerken".
- Korte onderbrekingen (< 30 min) van een sensor worden niet meer als
  datakwaliteitsmelding getoond.

## [0.1.2] - 2026-11-28

### Opgelost
- Een sprong van de radiatorsensor die in kleine stapjes binnenkwam (elk
  < 1 °C) werd niet herkend en verscheen als opwarmsnelheid van ±7 °C/u,
  met bijbehorende opwarmtijd en doorschieting. Sprongen worden nu over een
  venster van 60 minuten gezocht. Als vangnet geldt elke opwarmperiode
  sneller dan 4 °C/u als onbetrouwbaar (`implausible_heating_rate`).
- Warmtevraag toonde "Normaal/Heet"; nu "Actief/Niet actief".

## [0.1.1] - 2026-11-28

### Opgelost
- Zonder geconfigureerde ruimtes (of zonder bekende warmtevraag) toonden
  verwarmingsgas en verwarmingskosten 0 met betrouwbaarheid "medium". Nu is
  dat "onbekend". Gas in uren met onbekende warmtevraag verbreedt de
  bandbreedte en verlaagt de betrouwbaarheid.
- Datakwaliteit toonde 0 % en Dataprobleem stond aan zonder ruimtes. Nu is
  datakwaliteit "onbekend" en staat er een melding `no_rooms`.
- Aantal adviezen wordt als geheel getal getoond.

## [0.1.0] - 2026-11-28

### Toegevoegd
- Eerste MVP (fase 1), alleen-lezen en adviserend.
- Configuratiewizard voor de woning met suggesties uit het Energie-dashboard;
  optionele bouwgegevens; opties voor comfortgrenzen en analyse-interval.
- Ruimtes als config-subentries op basis van HA-gebieden, met
  entiteitsuggesties en herconfiguratie.
- Rekenkern `heating_core` zonder HA-afhankelijkheid: datavalidatie
  (eenheden, gaten, bevroren waarden, onwaarschijnlijke sprongen met
  vochtcontrole, tellerresets), opwarm- en afkoelsegmenten, 1R1C-model,
  energiesignatuur van de woning, kostenmodel (gas, elektrisch,
  warmtepomp/airco, dynamische tarieven, omslagpunt-COP), gassplitsing
  verwarming/overig, regelgebaseerde adviezen.
- Sensoren per woning en per ruimte met herkomst, betrouwbaarheid en
  bandbreedte als attributen. Live binaire sensoren voor warmtevraag.
- Services `refresh` en `export_report` (JSON + CSV).
- Geanonimiseerde diagnostiek.
- Nederlandse en Engelse vertalingen.
- Basisdashboard met ingebouwde kaarten.
- 56 automatische tests (50 rekenkern, 6 integratie met recorder). Alle
  testdata is synthetisch.
