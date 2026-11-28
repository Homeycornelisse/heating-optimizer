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
