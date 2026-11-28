# Changelog

Alle noemenswaardige wijzigingen. Formaat: [Keep a Changelog](https://keepachangelog.com/nl/1.1.0/), versies volgens SemVer.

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
