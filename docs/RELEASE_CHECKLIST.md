# Releasechecklist en incidentprocedure

Een nieuwe release wordt pas gepubliceerd na expliciete toestemming van de
eigenaar.

## 1. Voor elke release

- [ ] `ruff check custom_components tests` schoon
- [ ] `pytest` volledig geslaagd, inclusief `tests/reference`
- [ ] Geen referentietest aangepast zonder uitleg waarom de referentie fout was
- [ ] Dekking niet gedaald
- [ ] `CHANGELOG.md` bijgewerkt; gedragswijzigingen in score of regeling apart benoemd
- [ ] Versie in `manifest.json` verhoogd
- [ ] Nieuwe of gewijzigde berekening in `CALCULATION_REGISTER.md` en `CALCULATIONS.md`
- [ ] Nieuwe dashboardtekst in NL en EN, taal past bij de bewijskracht (`SCORING_METHODOLOGY.md` §6)
- [ ] Auditregister: nieuwe bevindingen geregistreerd, opgeloste gesloten met test
- [ ] Opslagformaat gewijzigd? Migratie getest vanaf de vorige release
- [ ] Dashboard met de hand bekeken in licht en donker, telefoonbreedte (tot browsertests bestaan)
- [ ] Hassfest en HACS-validatie in CI groen

## 2. Extra voor 1.0

Alle voorwaarden in `PRODUCTION_READINESS.md`.

## 3. Foutmeldingen en incidenten

**Melden.** GitHub-issue met: versie, wat getoond werd, wat verwacht werd,
diagnostiekbestand (pas na controle op persoonsgegevens). Nooit ruwe
verbruiksreeksen in een openbaar issue.

**Classificeren** (binnen 2 werkdagen):

| Klasse | Voorbeeld | Reactie |
|---|---|---|
| Veiligheid | Regeling zet ruimte onder veilige temperatuur, warm water blijft uit | Direct: advies "regeling op schaduw", hotfix, melding in release notes |
| Rekenfout | Verkeerde eenheid, verkeerde referentie | Auditregister-ID, referentietest die de fout laat zien, correctie |
| Misleidende tekst | Stellige claim zonder bewijs | Tekstcorrectie in volgende release |
| Overig | UI, wensen | Normale planning |

**Corrigeren.** Eerst een test die faalt op de fout, dan de correctie. Bij
een rekenfout die eerdere resultaten raakte: in de changelog vermelden welke
waarden fout waren en vanaf welke versie.

**Terugkijken.** Na elke veiligheids- of rekenfout: oorzaak, waarom tests
het niet vonden, welke test nu toegevoegd is.
