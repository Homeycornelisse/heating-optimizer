# Verbeterplan richting 1.0

Nulmeting op v0.17.5 (= v0.17.4 + mobiele invoer + marge in de verbruiksscore),
30 november 2026.

## Nulmeting

| Onderdeel | Stand |
|---|---|
| Code | ±10.300 regels Python (integratie + rekenkern), paneel ±3.000 regels JS |
| Tests | 219 geslaagd, dekking 95 % (5.063 statements, 228 niet geraakt) |
| Lint | ruff schoon |
| Typecontrole | mypy draait niet in CI; niet geïnstalleerd in de testomgeving |
| Rekenkern | `heating_core/` zonder Home Assistant-afhankelijkheden (afgedwongen door `tests/core/test_architecture.py`) |
| Opslag | `HeatingStore`, versie 1, geen migratiefunctie |
| Quality Scale | `quality_scale.yaml`: brons/zilver/goud zelf afgevinkt, platina open (strict typing) |

Elk punt hieronder is gecontroleerd in de huidige code.

## 1. Meetdekking en betrouwbaarheid van de stookscore (fase 1)

- **Huidig:** `analytics/score.py` `combine()`: onbekende onderdelen vallen
  weg, de rest wordt naar verhouding zwaarder. Eén gemeten onderdeel kan 100
  opleveren. Geen indicatie hoe volledig of hoe goed de meting is.
- **Probleem:** een hoge score met weinig gegevens oogt als bewezen
  efficiënt. Daarnaast: comfort-afwijking telt te warm én te koud
  (`abs`), terwijl te warm door meestoken al onder verspilling valt
  (dubbele bestraffing). Slecht comfort kan samengaan met "Je stookt slim".
- **Bestanden:** `heating_core/analytics/score.py`, `assessment.py`,
  `engine.py`, `websocket.py`, `sensor.py`, paneel, vertalingen.
- **Oplossing:** meetdekking = som van de oorspronkelijke gewichten van de
  beschikbare onderdelen. Per onderdeel een gegevenskwaliteit (0-1) uit wat
  er bekend is (aantal dagen, validatiefout, comforturen, direct of indirect
  gemeten). Betrouwbaarheid = gewogen kwaliteit × dekking, in klassen.
  Onder 40 % dekking geen totaalscore. Comfort-afwijking alleen nog te koud.
  Comfortonderdeel onder 50 → oordeel nooit "slim". Sensor "Meetdekking".
  Paneel: dekking, betrouwbaarheid, aanwezige en ontbrekende onderdelen met
  reden en wat nodig is.
- **Risico's:** gebruikers zien hun score verdwijnen bij weinig data; dat is
  bedoeld. Bestaande automatiseringen op de score-entiteit: die bestaat
  niet (score staat alleen in het paneel), dus geen breuk.
- **Tests:** zeven scenario's uit de opdracht, grenzen 40/70/90,
  dubbeltelling, comfort-gate.
- **Gereed als:** dekking en betrouwbaarheid zichtbaar in paneel en sensor;
  score ontbreekt onder 40 %; alle scenario's getest.

## 2. Automatische stookgrens (fase 1)

- **Huidig:** `analytics/heating_limit.py`: knik-regressie (kleinste
  kwadraten) over kandidaten 10-20 °C; dagen < 12 °C met gas op
  warme-dagenniveau worden uitgesloten; validatie op laatste 25 %.
- **Problemen:** (a) vaste 12 °C; (b) uitsluiting alleen op laag gas;
  (c) geen reden per uitgesloten dag; (d) de uitsluitingsregel gebruikt het
  warme-dagenniveau van de hele periode, ook in de validatie (informatie uit
  de testperiode lekt mee); (e) negatief basisverbruik wordt pas achteraf
  op 0 gezet; (f) gewone kleinste kwadraten zijn gevoelig voor uitschieters
  (feestdag, logees, storing).
- **Bestanden:** `heating_core/analytics/heating_limit.py`, `engine.py`,
  `adapters/ha_recorder.py` (warmtevraag per dag), tests.
- **Oplossing:** dagclassificatie A (geen verwarming nodig), B (koud, maar
  bewust niet verwarmd), C (andere warmtebron), D (onvoldoende gegevens),
  met als eerste bron de gemeten warmtevraag per dag; gas-niveau alleen als
  terugval. Koud = onder de eerste schatting van de knik − 2 °C, niet 12 °C.
  Uitsluiting begrensd op 25 % van de dagen. Elke uitgesloten dag met
  reden. Validatie past de uitsluitingsregel toe met parameters uit alleen
  de trainingsperiode. Basis ≥ 0 tijdens het fitten. Huber-gewogen
  regressie (enkele iteraties) als robuuste variant.
- **Risico's:** te weinig dagen na uitsluiting → model onbekend; dat is
  eerlijker dan een verkeerd model.
- **Tests:** late stookstart met warmtevraag-data, uitschieters, lekvrije
  validatie, basis ≥ 0, maximaal aandeel uitgesloten dagen.
- **Veilig gedrag:** stookgrens bepaalt alleen het seizoen; de
  comfortbewaking in de zomerstand (0.17.0) blijft. Controle in tests.

## 3. Pendeldetectie (fase 1)

- **Huidig:** `analytics/boiler.py` + `coordinator._add_boiler`: aandeel
  branderbeurten < 10 min in 24 uur, uit de stroommeting.
- **Probleem:** een korte beurt is niet automatisch pendelen (einde
  warmtevraag, warm water, modulatie onder de drempel). Indirecte meting
  is niet als zodanig zichtbaar. Criteria gelden ook voor andere
  warmtebronnen.
- **Oplossing:** per uur beoordelen: vermoedelijk pendelen = ≥ 3 korte
  beurten in een uur met warmtevraag en korte rusttijden; herhaald = in ≥ 3
  uren per dag. Beurten tijdens waterverbruik = warm water. Stroom boven
  pompdrempel zonder brander = pomp. Optionele directe branderstatus
  (binaire entiteit). Alleen voor cv-ketels. Indirect/direct zichtbaar.
  Installatie-onderdeel = aandeel warmtevraag-uren met pendelen.
- **Tests:** normale korte cycli, pendelen, herhaald, warm water, pomp,
  onvoldoende data, warmtepomp → niet van toepassing.

## 4. Onderbouwing van de stookscore (fase 1 documentatie, fase 2 verdieping)

Per formule vastleggen of het natuurkunde, statistiek, richtlijn, aanname of
eigen ontwerpkeuze is (`docs/CALCULATIONS.md`, nieuw hoofdstuk). Gewichten
blijven gelijk. Overlap verbruik ↔ installatie (pendelen verlaagt het
rendement en verhoogt dus ook het verbruik) wordt gedocumenteerd: het ene
meet de oorzaak, het andere het gevolg.

## 5. Besparingsberekening (fase 2)

- **Huidig:** `analytics/savings.py` (regressie vóór activatie) en
  `engine._reference_candidate` + `storage.reference` (bevroren model).
- **Probleem:** bevroren model bewaart niet alle velden uit de opdracht;
  geen historie van eerdere referenties; niet bewust opnieuw vast te
  stellen; besparing verwacht/gerealiseerd/voorspeld niet overal gescheiden.
- **Oplossing:** referentie-record met alle velden, lijst van eerdere
  referenties, actie "referentie opnieuw vaststellen", opslagversie 2 met
  migratie.

## 6. Veiligheid automatische regeling (fase 2)

Risicoanalyse per scenario (sensoren, thermostaat, herstart, conflicten,
API-limieten, zomer/winter, verwijderen) in `docs/CONTROL_SAFETY.md`, met
per scenario het huidige gedrag, een test die het vastlegt, en waar nodig
een correctie. Bekend al goed: opdrachten worden begrensd op min/max van de
thermostaat; mislukte aanroepen stoppen de lus niet; handmatige wijziging
pauzeert.

## 7. Praktijkonderzoek (fase 2)

`docs/RESEARCH_PROTOCOL.md`: referentie-, schaduw- en actieve periode,
meetgrootheden, export (bestaande `export_report` uitbreiden met
onderzoeksvelden). Synthetische testdata blijft gemarkeerd.

## 8. Quality Scale en HACS (fase 3)

`quality_scale.yaml` inhoudelijk herbeoordelen tegen de actuele officiële
regels, mypy in CI, opslagmigraties testen, checklist
`docs/RELEASE_CHECKLIST.md`. Geen aanvraag voor de standaard HACS-catalogus
zonder toestemming.

## 9. Versies

Fase 1: 0.18.0 (nieuwe functionaliteit, achterwaarts compatibel).
1.0.0 pas na de releasecriteria en voldoende praktijkvalidatie.
