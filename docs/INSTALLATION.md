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
