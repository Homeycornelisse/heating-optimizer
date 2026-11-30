# Productiegereedheid

**Oordeel op 30 november 2026: niet productiegereed (versie 1.0 niet toegestaan).**

## Acceptatiecriteria 1.0 en stand van zaken

| Criterium | Stand |
|---|---|
| Alle kritieke en hoge bevindingen opgelost | **Nee.** Kritiek: allemaal opgelost (HO-A-001, -012, -020). Hoog open: HO-A-002, -041; deels: -006, -030 |
| Alle relevante berekeningen onafhankelijk gecontroleerd | **Nee.** Gecontroleerd: stookgrens, graaddagen, score-verbruik, verspilling (eenheden), referentieformule. Niet: comfort, kamerprofielen, vocht, besparing, kosten |
| Formules en eenheden aantoonbaar correct binnen toepassingsgebied | Deels (zie `CALCULATION_REGISTER.md`) |
| Normen traceerbaar | Register aanwezig; geen normtekst geraadpleegd |
| Eigen ontwerpkeuzes gedocumenteerd | Ja voor score en stookgrens |
| Onzekerheden werken door | Deels: score-verbruik ja; besparing, kosten, KPI-tegel nee |
| Onbetrouwbare modellen geen stellige conclusies | Ja voor de stookscore; adviesregels niet volledig nagelopen |
| Stookscore onderbouwd en transparant | Transparant ja; onderbouwd (kalibratie) nee |
| Terugvalstrategieën betrouwbaar | Basisregeling ja; foutinjectietests ontbreken |
| Testsuite slaagt | Ja, 230/230 |
| Gebruikersinterface getest | **Nee**, geen browsertests |
| Praktijkvalidatie meerdere woningen/installaties | **Nee**, één woning (eigenaar) |
| Onafhankelijke vakinhoudelijke beoordeling | **Nee** |
| Beperkingen openbaar gedocumenteerd | Ja, in `docs/` |
| Geen onbewezen claims | Score- en verspillingsteksten gecorrigeerd; README en overige teksten nog niet nagelopen |

## Professioneel en zakelijk gebruik

- **Reproduceerbaarheid**: ontbreekt. Nodig: per analyse de core-versie,
  configuratie-hash, modelparameters en status opslaan; bevroren
  referentiemodellen met versie; historische analyses herberekenbaar met de
  versie waarmee ze gemaakt zijn (HO-A-060).
- **Schaal en belasting**: analyse leest ~90 dagen uurstatistiek en ~10 dagen
  statushistorie per run, in een executor. Niet gemeten voor grote
  installaties (tientallen ruimtes, jaren historie). Belastingstest nodig.
- **Logging en diagnostiek**: logboek regeling aanwezig; diagnostiek niet
  beoordeeld op privacy (R-09).
- **Updates en compatibiliteit**: opslag zonder schema-migratietests.
- **Grenzen**: Heating Optimizer is geen gecertificeerd meetinstrument, geen
  energielabel- of NTA 8800-berekening, geen vervanging van een
  installatiekeuring, en geen M&V volgens IPMVP. Een installateur kan het
  gebruiken als signaal, niet als bewijs.

## Openstaande releasevoorwaarden (in volgorde)

1. HO-A-002 beslissen en implementeren (referentie op energiesignatuur).
2. HO-A-041 warm water: max. uitduur + installatietype, met installateur.
3. HO-A-024 herweging bij sensoruitval.
4. Onzekerheid in gemeten besparing (HO-A-050/051).
5. Reproduceerbaarheid (HO-A-060).
6. Browsertests dashboard, foutinjectietests regeling.
7. Praktijkvalidatie volgens `RESEARCH_PROTOCOL.md`, met toestemming.
8. Onafhankelijke review (bouwfysica, statistiek, beveiliging).
