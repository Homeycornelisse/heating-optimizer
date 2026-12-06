# Installatie

Automatisch getest met Home Assistant 2026.2.3.

## Via HACS (aangepaste repository)

1. HACS → ⋮ → **Aangepaste repositories**.
2. Voeg de GitHub-URL van deze repository toe, type **Integratie**.
3. Zoek **Heating Optimizer** en klik **Downloaden**.
4. Herstart Home Assistant.

## Handmatig

Kopieer `custom_components/heating_optimizer/` naar
`<config>/custom_components/heating_optimizer/` en herstart Home Assistant.

## Instellen

1. **Instellingen → Apparaten en diensten → Integratie toevoegen →
   Heating Optimizer.**
2. **Installatie.** Kies de warmtebron. Gasprijs, stroomprijs, gasmeter en
   stroommeter worden ingevuld vanuit het Energie-dashboard als dat is
   ingesteld. Kies een buitentemperatuursensor.
   - De gasmeter moet langetermijnstatistieken hebben (`state_class:
     total_increasing`), zoals de gassensor van een P1-meter.
   - Rendement mag leeg: standaard 0,90 voor een HR-ketel. Voor een
     warmtepomp vul je de SCOP in.
3. **Woning (optioneel).** Woningtype, bouwjaar, isolatie, afgiftesysteem.
4. **Ruimtes.** Klik op de integratiepagina op **Ruimte toevoegen**. Kies een
   gebied. De wizard stelt entiteiten uit dat gebied voor. Controleer ze:
   - **Thermostaat** of **temperatuursensor** is verplicht.
   - Een **losse kamersensor** is beter dan de sensor in een radiatorknop
     (zie het praktijkvoorbeeld in `PROJECT.md`).
   - **Warmtevraag**, bijvoorbeeld Tado's `sensor.<ruimte>_verwarmen`. Die
     wordt alleen als "ja/nee" gebruikt.
   Herhaal dit voor *alle* verwarmde ruimtes: alleen dan klopt de splitsing
   tussen verwarmingsgas en overig gas.
5. **Opties** (tandwiel): comfortgrenzen, analyse-interval (standaard
   30 min), graaddagen per seizoen.

De eerste analyse start één minuut na het opstarten van Home Assistant. Tot
dan staan sensoren op "onbekend".

## Tab "Verwarming" in de zijbalk

Na installatie verschijnt **Verwarming** in de zijbalk van Home Assistant.
Daar vind je alle adviezen voluit, per ruimte de waarden met uitleg (klik op
een waarde), een temperatuurgrafiek van de laatste 48 uur en alle
datameldingen. Uitzetten kan bij Opties → "Toon 'Verwarming' in de zijbalk".

Liever een eigen dashboard? `frontend/dashboard_nl.yaml` gebruikt alleen
ingebouwde kaarten. Let op: controleer de entity-ID's, Home Assistant kan er
de naam van het gebied voor zetten.

## Automatische regeling

1. Open de tab **Heating Optimizer** → Regeling en kies bij een ruimte
   "Eigen weekschema maken". Teken de blokken waarin de ruimte warm moet
   zijn (bijvoorbeeld slaapkamer 21:30–07:00) en sla op.
2. Wil je dat de verwarming meeschuift met iets anders, kies dan bij de
   ruimte (Heating Optimizer → ruimte → opnieuw configureren) twee
   tijd-entiteiten ("Comfort vanaf" en "Comfort tot"), bijvoorbeeld bedtijd
   en opstaantijd van een slaapcoach. Een bestaande Schema-helper kan daar
   ook. Volgorde: tijd-entiteiten, dan het eigen weekschema, dan een
   Schema-helper. Geeft een bron geen antwoord, dan geldt de volgende. In
   het paneel staat bij elke ruimte welke bron wordt gebruikt.
3. Stel in de tab **Heating Optimizer** per ruimte de comfort- en
   ecotemperatuur in.
4. Zet de regeling op **Schaduw** om te zien wat hij zou doen, of meteen op
   **Actief**.

Goed om te weten:
- Verander je zelf de temperatuur (app, knop, Home Assistant), dan pauzeert
  die ruimte tot het volgende schemamoment. "Hervat" in de tab heft de
  pauze direct op.
- Tado: zet het standaard overlay-type op *handmatig*, anders neemt Tado's
  eigen schema het bij het volgende tijdblok terug. Tado beperkt het aantal
  API-opdrachten per dag; houd "Maximaal aantal wijzigingen per dag" ruim
  daaronder.
- Heeft een ruimte een losse kamersensor, dan compenseert de regeling de
  meting van de thermostaat (handig bij een radiatorknop achter een gordijn
  of bij het raam). In de tab zie je per ruimte wat er naar de thermostaat
  gaat.
- Zolang de opwarmsnelheid van een ruimte onbekend is, gebruikt de regeling
  de standaard voorverwarmtijd. Een losse kamersensor (niet op de radiator)
  maakt het voorverwarmen veel nauwkeuriger.

## Alle instellingen

Alles is achteraf te wijzigen: de woning- en analyse-instellingen via het
tandwiel bij de integratie, ruimtes via **Instellingen → Ruimtes** in het
paneel, en de regeling via **Regeling → tandwiel** in het paneel (of de
bijbehorende entiteiten).

### Installatie (stap 1, en Opties)

| Instelling | Standaard | Wat het doet |
|---|---|---|
| Warmtebron | gasketel | Bepaalt hoe gas of stroom wordt omgerekend naar warmte en kosten. |
| Rendement of (S)COP | 0,90 (HR-ketel) | Alleen invullen als je het weet; als percentage mag ook (92). |
| Gasprijs / stroomprijs | uit Energie-dashboard | Vaste prijs inclusief belasting. |
| Entiteit gasprijs / stroomprijs | leeg | Voor een dynamisch tarief; gaat vóór de vaste prijs. |
| Buitentemperatuursensor | leeg | Nodig voor graaddagen, seizoen en warmteverlies. |
| Gasmeter / elektriciteitsmeter | uit Energie-dashboard | Totaalstand met langetermijnstatistiek. |

### Woning (optioneel)

Woningtype, bouwjaar, isolatie en afgiftesysteem. Alleen gebruikt voor
schattingen zolang er weinig meetdata is. Bij vloerverwarming begint
voorverwarmen eerder.

### Analyse en comfortgrenzen

| Instelling | Standaard | Wat het doet |
|---|---|---|
| Minimale comforttemperatuur | 18 °C | Onder deze temperatuur in comforttijd telt een ruimte als te koud. |
| Acceptabele doorschieting | 1 °C | Zoveel boven de ingestelde temperatuur telt nog niet als te warm. |
| Analyse-interval | 30 min (min. 5) | Hoe vaak de analyse draait. De regeling kijkt elke minuut. |
| Graaddagen per stookseizoen | 2900 | Voor de schatting van het jaarverbruik. |
| Bekend warmteverlies | leeg | W/K uit een energielabel of berekening; anders wordt het gemeten. |
| Toon in de zijbalk | aan | Het paneel "Heating Optimizer". |

### Afwezigheidsstand

| Instelling | Standaard | Wat het doet |
|---|---|---|
| Personen | leeg | Is niemand van hen thuis, dan gaat het huis na de wachttijd op afwezig: geregelde ruimtes naar eco. |
| Afwezig-schakelaar | leeg | Een schakelaar die **aan** staat als iedereen weg is. Geen "thuismodus"-schakelaar kiezen: die werkt precies andersom. |
| Wachttijd | 15 min | Voorkomt dat een gps-sprong of een rondje om het huis de verwarming omlaag zet. |

### Meldingen

Meldingsentiteiten (bijvoorbeeld je telefoon) of een oudere meldingsactie,
en welke soorten: sensor vastgelopen, schimmelrisico, raam of deur open,
regeling, weekoverzicht, gelucht. De soorten zijn ook in het paneel te
kiezen.

### Per ruimte (entiteiten)

| Instelling | Wat het doet |
|---|---|
| Thermostaat | Wordt geregeld. Thermostaat of temperatuursensor is verplicht. |
| Temperatuursensor en extra sensoren | Losse kamersensoren; de regeling neemt het gemiddelde van alle betrouwbare metingen. |
| Weekschema / comfort vanaf–tot | Wanneer het warm moet zijn: een eigen weekschema (in het paneel), een `schedule`, of twee tijd-entiteiten. |
| Warmtevraag, ventielstand | Laat zien of en hoe hard de radiator vraagt. |
| Raam- en deursensoren | Na de raamwachttijd gaat de verwarming omlaag. |
| Aanwezigheidssensoren | Voor verwarmen op aanwezigheid. Meerdere mogelijk: bezet zodra één sensor iemand ziet, leeg als geen enkele sensor iemand ziet gedurende de afwezigheidstijd. |
| Luchtvochtigheid, ventilatie | Voor schimmel- en ventilatieadvies. |
| Vermogen, energie, aanvoer/retour | Voor elektrische verwarming of extra ketelinzicht. |
| Batterijen | Extra batterij-entiteiten om te bewaken (die van de thermostaat worden vanzelf gevonden). |
| Radiator zonder thermostaatkop | Aanzetten als er in deze ruimte een radiator zonder kop hangt; dan meet hij hoeveel die meestookt en warmen andere ruimtes rustiger op als deze te warm is. |

### Per ruimte (regeling)

| Instelling | Standaard | Wat het doet |
|---|---|---|
| Regeling aan | aan | Deze ruimte laten regelen. |
| Comfort / eco | 20 / 16 °C | Temperatuur in en buiten comforttijd. |
| Toegestane daling | 0,5 °C | Hoeveel de ruimte aan het eind van comforttijd mag zakken als hij eerder stopt (uitlopen). |
| Maximaal omlaag | 0 (geen grens) | Hoeveel graden onder comfort de ruimte buiten comforttijd mag zakken. |
| Compenseren met kamersensor | aan | Regelt op het gemiddelde in plaats van alleen op de thermostaat. |
| Raamwachttijd | 2 min | Zo lang moet een raam of deur open zijn voordat de verwarming omlaag gaat. |
| Verwarmen bij aanwezigheid, eco bij afwezigheid | uit | Aanwezigheid per ruimte. |
| Wachttijd aanwezig / afwezig | 5 / 30 min | Hoe lang iemand er moet zijn (of weg moet zijn) voordat het telt. |

### Regeling (hele huis)

| Instelling | Standaard | Wat het doet |
|---|---|---|
| Modus | uit | Uit, Schaduw (alleen laten zien wat hij zou doen) of Actief. |
| Seizoen | automatisch | Automatisch op buitentemperatuur, of vast op stookseizoen of zomer. |
| Maximumtemperatuur | 22 °C | Hoger zet hij nooit een thermostaat. |
| Minimale tijd tussen wijzigingen | 15 min | Voorkomt heen-en-weer schakelen. |
| Maximaal aantal wijzigingen per dag | 40 | Beschermt batterijen van radiatorkranen. |
| Maximale compensatie | 3 °C | Hoeveel de thermostaat hoger of lager gezet mag worden dan het doel, om een afwijkende thermostaatmeting te compenseren. |
| Standaard voorverwarmtijd | 60 min | Tot hij de opwarmsnelheid van een ruimte heeft geleerd. |

### Ketel en warm water (paneel → Instellingen → Ketel)

Merk, model, bouwjaar, onderhoudsdatum en foto (`/local/...`); stroommeting
van de ketel met de grenzen "draait" en "brander"; aanvoer-, retour- en
watermeter; de warmwater-entiteit met een "uit"-venster, uit bij
afwezigheid, slim warm water (leert wanneer je het gebruikt) en ruimtes die
warm water nodig hebben als ze op comfort gaan.

#### Branderdetectie instellen (0.18.0-beta.2)

1. Kies de stroommeting van de ketel (slimme stekker).
2. Laat "Draait boven" op 20 W, tenzij je standby hoger ligt.
3. Kijk na een dag onder *Betrouwbaarheid detectie* naar de **gevonden
   vermogensniveaus** (bijvoorbeeld ~3 W, ~57 W, ~73 W). Het middelste is
   meestal de pomp, het hoogste pomp + ventilator (brander). Zet de
   brandergrens **in het dal ertussen** (hier 66 W), niet op het pompniveau.
   Met de knop *Neem over in instellingen* wordt het voorstel ingevuld; opslaan
   doe je zelf.
4. Vul van het **typeplaatje** de minimale CV-belasting en de maximale
   belasting in (bovenwaarde, kW; bijvoorbeeld 8,0 en 36,3). Met een gasmeter
   controleert de integratie dan of de branderuren fysiek kunnen.
5. Watersensor: meterstand (m³ of liter) of debiet (l/min, l/u, m³/u). Heeft de
   sensor geen eenheid, kies dan het type.
6. Foto: kies *Foto uploaden* of een afbeelding die je al in Home Assistant
   hebt geüpload. Een pad uit de map `www` mag ook (`/local/ketel.jpg`).
   Afbeeldingen uit image upload staan in `/config/image/` en zijn niet via
   `/local/` bereikbaar; het paneel gebruikt daarom `/api/image/serve/…`.
7. Heb je een direct brandersignaal (OpenTherm-vlam) of warmwatersignaal, kies
   dat: dat is altijd beter dan het vermogen.

Hysterese, bevestigingstijd en korte onderbreking hoef je normaal niet aan te
passen (leeg = 3 W lager, 30 s, 60 s).

## Afwezigheid en meldingen

Opties (tandwiel bij de integratie) bevatten twee extra stappen:

- **Afwezigheidsstand**: kies personen en/of een schakelaar die aan staat als
  je weg bent, en een wachttijd. Werkt alleen met de automatische regeling.
- **Meldingen**: kies een meldingsentiteit of vul een meldingsactie in
  (bijvoorbeeld `mobile_app_iphone_van_ruud`) en welke meldingen je wilt.

## Ventilatie

Bij een ruimte (opnieuw configureren) kies je het type ventilatie en
optioneel een entiteit die de stand laat zien, bijvoorbeeld een
`input_select` met standen of een `fan` met percentage. Met die entiteit
meet Heating Optimizer hoeveel sneller de ruimte afkoelt bij hoge
ventilatie. Daarvoor zijn afkoelperiodes met zowel lage als hoge stand nodig.

## Luchtvochtigheid

Kies per ruimte een luchtvochtigheidssensor, of laat het veld leeg als de
thermostaat zelf vocht meet (Tado doet dat). Vul in de woninginstellingen het
isolatieniveau in: dat bepaalt hoe koud de koudste plekken naar schatting
worden en daarmee het schimmelrisico.

## Warmteverlies zelf invullen

Opties → "Bekend warmteverlies woning (W/K)". Bijvoorbeeld uit een
energieadviesrapport. Zodra er genoeg data is om het te meten (minstens 10
dagen, alle verwarmde ruimtes toegevoegd met een temperatuursensor die
statistieken bijhoudt), gaat de gemeten waarde voor.

## Services

| Service | Doel |
|---|---|
| `heating_optimizer.refresh` | Analyse nu opnieuw uitvoeren |
| `heating_optimizer.export_report` | JSON/CSV naar `<config>/heating_optimizer/` schrijven. Geeft de bestandspaden terug |

## Problemen oplossen

- **Alles "onbekend".** Wacht op de eerste analyse, of roep `refresh` aan.
  Bekijk het attribuut `note` van de sensor: daar staat waarom een waarde
  ontbreekt.
- **Geen verwarmingskosten.** Controleer of de gasmeter statistieken heeft
  (Ontwikkelhulpmiddelen → Statistieken).
- **Dataprobleem staat aan.** Attribuut `warnings` van
  `binary_sensor.heating_optimizer_dataprobleem` toont de oorzaak.
- **Diagnostiek.** Apparaat Heating Optimizer → **Diagnostiek downloaden**.
  Entity-ID's en ruimtenamen zijn daarin vervangen door placeholders.

## Verwijderen

Verwijder de integratie via Apparaten en diensten. Er blijft geen data
achter behalve geëxporteerde rapporten in `<config>/heating_optimizer/`.
