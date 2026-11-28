# Changelog

Alle noemenswaardige wijzigingen. Formaat: [Keep a Changelog](https://keepachangelog.com/nl/1.1.0/), versies volgens SemVer.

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
