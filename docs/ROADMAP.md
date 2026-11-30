# Roadmap

Uitgangspunt: maximaal wooncomfort tegen minimale energiekosten, gebaseerd op
betrouwbare meetgegevens. Elke fase begint pas als de vorige betrouwbaar
werkt in een echte installatie.

## Fase 1: MVP (versie 0.1.0, deze release)

| Onderdeel | Status |
|---|---|
| HACS-installeerbare integratie | ✅ structuur en `hacs.json` (HACS-validatie nog niet online gedraaid) |
| Configuratiewizard woning + optionele bouwgegevens | ✅ |
| Ruimtes op basis van HA-gebieden, met entiteitsuggesties | ✅ subentries |
| Historische dataverzameling (recorder, 10 d states + 90 d statistieken) | ✅ |
| Opwarm- en afkoelanalyse, RC-model, tijdconstante | ✅ |
| Basis verwarmingskosten (gas, vast en dynamisch tarief) | ✅ |
| Datakwaliteitscontrole | ✅ |
| Sensoren en binaire sensoren | ✅ |
| Basisdashboard (ingebouwde kaarten) | ✅ `frontend/dashboard_nl.yaml` |
| Installatiedocumentatie | ✅ `docs/INSTALLATION.md` |
| Export CSV/JSON | ✅ (stond in fase 2, bewust vervroegd voor onderzoek) |

Bewust nog niet in fase 1: kosten voor elektrische verwarming per ruimte,
pendeldetectie, scenario's, aparte vensters 7/14/30/90 dagen per sensor.

## Fase 2: Installatieanalyse

- Analysevensters 7, 14, 30 en 90 dagen naast elkaar (nu: 10 dagen
  detail, 90 dagen voor de energiesignatuur).
- Kosten per ruimte bij elektrische verwarming (vermogen/energie-entiteit).
- Pendelgedrag en korte cycli. Alleen "bevestigd" bij een betrouwbare
  bron voor branderstatus of modulatie (OpenTherm/ESPHome), anders "mogelijk".
- Gelijktijdige warmtevraag, ongebruikte ruimtes (aanwezigheid),
  ongunstige schema's.
- Aanvoer-/retourtemperatuur: ΔT-analyse, condensatiegrens.
- Scenariovergelijking met graaduurcorrectie: continu, nachtverlaging,
  afwezigheid, per ruimte, vaste tijden, elektrisch bijverwarmen.
  Gemeten en voorspelde besparing gescheiden.
- Uitbreiding van de zijbalk-tab: modelfit over de afkoelcurve, cycli,
  scenario's, vensters 7/14/30/90 dagen.
- Repairs-meldingen in HA voor structurele dataproblemen.

## Fase 3: Voorspellende optimalisatie

- Weersverwachting (`weather.get_forecasts`) en voorspelde opwarmtijd met
  τ en Te (`time_to_reach` bestaat al).
- Dynamische energietarieven: verwarmen in goedkope uren, omslagpunt
  warmtepomp/airco versus ketel per uur.
- Voorstellen voor HA-automatiseringen (als tekst/blueprint, niet
  automatisch actief).

## Fase 4: Uitbreidingen

- ✅ Optionele automatische regeling met expliciete toestemming,
  comfortgrenzen en een duidelijke uitknop (versie 0.5.0).
- Uitbreiding regeling: aanwezigheid, dynamische tarieven, airco versus
  ketel, regeling op basis van weersverwachting.
- Homey-app (adaptercontract in `ARCHITECTURE.md`).
- Aanvullende warmtebronnen (stadsverwarming met warmtemeter, pelletkachel).

## Open punten voor de eigenaar

- GitHub-repository en `codeowners` invullen in `manifest.json` (nu leeg) en
  de documentatie-URL's controleren.
- Merkafbeeldingen (icoon) aanleveren voor HACS/brands.

## Richting 1.0 (verbeterplan)

Zie `docs/IMPROVEMENT_PLAN.md`. Fase 1 (betrouwbaarheid) en fase 2
(validatie en veiligheid) zijn gebouwd en samen met de engineering audit uitgebracht als 0.18.0-beta.1. Fase 3: Quality Scale en
HACS-vereisten inhoudelijk controleren, mypy in CI, codekwaliteit,
regressie- en migratietests, releasechecklist. Daarna praktijkonderzoek
volgens `docs/RESEARCH_PROTOCOL.md`; 1.0.0 pas als dat voldoende is
uitgevoerd.

Open, bewust nog niet gebouwd:
- dagindeling van de stookgrens ook op binnentemperaturen, schema's en
  vakantiestand (nu alleen warmtevraag);
- autocorrelatie in de marge van de besparing.
