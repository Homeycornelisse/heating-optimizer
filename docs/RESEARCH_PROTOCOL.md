# Onderzoeksprotocol

Doel: in echte woningen vaststellen wat Heating Optimizer doet voor verbruik,
comfort en ketelgedrag, op een manier die een ander kan herhalen en
controleren. Dit protocol beschrijft hoe. Er zijn nog **geen**
praktijkresultaten; alle testdata in de repository is synthetisch en zo
gemarkeerd.

## 1. Woningen en installaties

Per deelnemende woning vastleggen (in de export staat het automatisch onder
`meta.setup`, zonder namen of entiteit-ID's):

| Kenmerk | Waarden |
|---|---|
| Woningtype | appartement, tussenwoning, hoekwoning, twee-onder-een-kap, vrijstaand |
| Bouwjaar en isolatie | bouwjaar; energielabel; opgegeven warmteverlies (W/K) en hoe dat bepaald is |
| Warmtebron | cv-ketel, warmtepomp, hybride (andere: alleen beschrijvend) |
| Afgifte | radiatoren, vloerverwarming, gemengd |
| Regeling | aantal ruimtes; zoneregeling (per ruimte een thermostaat) of één thermostaat |
| Metingen | gasmeter met statistiek, buitentemperatuur, warmtevraag per ruimte, kamersensoren, ketelstroom of brandersignaal, watermeter |
| Bijzonderheden | radiatoren zonder thermostaatkop, bypass, andere warmtebronnen (kachel, airco) |

Streven: per type minstens drie woningen, met cv-ketels en warmtepompen in
beide groepen. Met minder woningen zijn de uitkomsten casestudies, geen
algemene uitspraken.

## 2. Perioden

| Periode | Duur | Regeling | Doel |
|---|---|---|---|
| **Referentie** | minstens 4 weken in het stookseizoen, met warme en koude dagen | **uit**: de bewoner stookt zoals altijd | referentiemodel van de woning (stookgrens, basis, helling) |
| **Schaduw** | 2-4 weken | **schaduw**: analyseert en voorspelt, stuurt niets | controleren dat de voorspellingen en adviezen kloppen; datakwaliteit op orde |
| **Actief** | minstens 6 weken | **actief**, binnen de comfortgrenzen van de bewoner, na uitdrukkelijke toestemming | effect meten |

Regels:
- De referentie wordt automatisch vastgelegd (versie, ID, periode,
  parameters, validatie). Wordt hij vervangen (andere ketel, verbouwing),
  dan blijft de oude bewaard met de reden.
- Een **structurele verandering** (melding bij de stookgrens) tijdens de
  actieve periode betekent: geen besparingsconclusie over de periode eroverheen;
  de periode na de verandering opnieuw als referentie laten leren of apart
  rapporteren.
- Comfortgrenzen en schema's in de actieve periode zijn dezelfde als die de
  bewoner in de referentieperiode gebruikte, of de wijziging wordt
  vastgelegd.

## 3. Metingen en vergelijking

Per periode (uit `daily.csv`, `values.csv` en de JSON-export):

| Grootheid | Bron | Soort |
|---|---|---|
| Gasverbruik, verwarmingsdeel | gasmeter, basisverbruik eruit | gemeten / berekend |
| Elektriciteitsverbruik (warmtepomp, ketel) | P1/stroommeting | gemeten |
| Verwarmingskosten | verbruik × prijs | berekend |
| Verbruik per graaddag | daggemiddelde buitentemperatuur, graaddagen vanaf de stookgrens | berekend |
| Gemiddelde binnentemperatuur, comforturen, uren te koud | kamersensoren en thermostaten | gemeten |
| Afwijking van de ingestelde temperatuur | idem | berekend |
| Branderstarts, brandduur, uren met pendelen, direct of indirect | brandersignaal of ketelstroom | gemeten / afgeleid |
| Meetdekking en betrouwbaarheid van de stookscore | integratie | berekend |
| Geschatte besparing met marge | referentiemodel vs. werkelijk | geschat |

Vergelijking actief vs. referentie gebeurt **alleen** met het
referentiemodel (verwacht verbruik bij het werkelijke weer), niet met
kalenderperioden. Een besparing telt alleen als:
1. er geen structurele verandering in de periode zat;
2. de comforturen niet vaker te koud waren (≤ 5 % van de comforturen);
3. de besparing buiten de marge valt.

Anders wordt het resultaat gerapporteerd als "geen conclusie mogelijk", met
de reden.

## 4. Export en reproduceerbaarheid

Actie `heating_optimizer.export_report` (formaat `both`) schrijft naar
`config/heating_optimizer/`:

- `report-<tijd>.json` met `meta` (versie van de integratie, exporttijd,
  installatie, regelstand, activatiedatum, meetdekking, alle
  referentiemodellen met ID's) en alle waarden met hun herkomst;
- `report-<tijd>-daily.csv`: per dag gas, buitentemperatuur, graaddagen
  (met de basis), warmtevraaguren, uren waarin warmtevraag bekend was, en
  de dagsoort (A/B/C/D/H) die het stookgrensmodel gebruikte;
- `values.csv`, `segments.csv`, `data_issues.csv`, `recommendations.csv`.

Exporteer aan het einde van elke periode en bewaar de bestanden ongewijzigd.
Met dezelfde versie van de integratie en dezelfde `daily.csv` geeft de
rekenkern (`heating_core`, zonder Home Assistant te draaien) dezelfde
uitkomst.

## 5. Privacy en toestemming

- De export bevat geen namen, adressen of entiteit-ID's in `meta`; ruimtes
  heten in de waarden wel zoals de bewoner ze noemde. Anonimiseer die bij
  delen (zoals de diagnostiek van de integratie al doet).
- De actieve periode start alleen na uitdrukkelijke toestemming van de
  bewoner, die altijd met de hand kan ingrijpen of de regeling uitzetten
  (thermostaten gaan dan terug naar hun eigen schema).

## 6. Rapportage

Per woning: kenmerken, perioden met data, meetdekking en betrouwbaarheid,
referentiemodel(len), verbruik en comfort per periode, geschatte besparing
met marge of de reden waarom er geen conclusie is, ketelgedrag, en
bijzonderheden (structurele veranderingen, storingen). Over woningen heen
alleen beschrijvend zolang de aantallen klein zijn.

## 7. Aanvullingen uit de engineering audit

**Onderzoeksvragen** die de audit oplevert (`ENGINEERING_AUDIT.md`,
`OPEN_AUDIT_FINDINGS.md`):

1. Valideert de stookgrens binnen één stookseizoen, of blijft hij in de herfst
   `provisional` omdat de validatie op de laatste 25 % altijd extrapolatie naar
   kouder weer toetst? Vergelijk met blok-kruisvalidatie over weken.
2. HO-A-002: komt de verhouding gas / fysische referentie dichter bij 1 als
   de referentie wordt vergeleken met de helling van de energiesignatuur
   (gas tegen binnen − buiten) in plaats van met graaddagen boven de geleerde
   stookgrens? Per woning met een opgegeven warmteverlies.
3. Hoe vaak is een signaal van mogelijke verspilling (raam open tijdens
   warmtevraag, verwarmen zonder effect) bij navraag gewoon luchten of een
   bewuste keuze? Steekproef van 20 signalen per woning met de bewoner.
4. Dekking van de stookgrensband: hoe vaak ligt de stookgrens van een later,
   langer seizoen binnen de band van een eerder seizoen?

**Toestemming.** Geen praktijktest zonder schriftelijke toestemming van de
bewoner. De audit las alleen de eigen installatie van de eigenaar, alleen-
lezen, en publiceert geen ruwe verbruiksreeksen (openbare repository).

**Afbreken.** Elke melding van comfort- of vochtproblemen die met de regeling
samenhangt: regeling van die woning op "schaduw" en incident registreren
(`RELEASE_CHECKLIST.md` §3).
