# Heating Optimizer

*Door [Homey Cornelisse](https://homeycornelisse.nl). English summary below.*

**Een slimme coach voor je verwarming in Home Assistant.** Heating Optimizer
leert hoe jouw huis opwarmt en afkoelt, verwarmt elke kamer alleen als dat
nodig is, en vertelt je in gewone taal of je slim stookt en wat het kost.
Alles lokaal: geen cloud, geen abonnement.

> Zie het als een ervaren chauffeur voor je cv. Niet vol gas en dan remmen,
> maar vooruitkijken: op tijd beginnen met verwarmen, iets eerder stoppen
> omdat de kamer nog even warm blijft, en niet stoken als het raam openstaat.

## Wat doet het?

**Het leert je huis kennen.** Uit de metingen die Home Assistant al bewaart:
hoe snel elke kamer opwarmt en afkoelt, hoeveel warmte je huis verliest en
waar warmte vandaan komt. Is er te weinig data, dan zegt hij dat eerlijk;
hij verzint geen getallen.

**Het regelt per kamer.** Per kamer kies je wanneer het warm moet zijn: een
weekschema in de app zelf, tijden uit een andere entiteit, of op
aanwezigheid. Daarbuiten gaat de kamer naar een zuinige temperatuur.
Voorverwarmen en uitlopen gaan vanzelf. Met meerdere sensoren in een kamer
regelt hij op het gemiddelde.

**Het let op wat er gebeurt.**
- Raam of deur een paar minuten open: verwarming omlaag, daarna weer verder.
  Met een melding als de kamer genoeg gelucht is.
- Iedereen weg, of zomer: niet stoken.
- Een radiator die uren warmte vraagt maar geen warmte geeft: hij stopt met
  vragen, zodat de ketel niet voor niets draait, en waarschuwt je.
- Batterij bijna leeg, sensor vastgelopen: je ziet het meteen.

**Het legt uit en adviseert.**
- Een score: "Je stookt slim", "Kan slimmer" of "Hier lekt geld weg", met de
  redenen erbij.
- Wat warmte nu kost, bijvoorbeeld "je hele huis op 20 °C kost nu ongeveer
  15 cent per uur", en wat één graad lager scheelt.
- Je gasverbruik eerlijk vergeleken: gecorrigeerd voor hoe koud het was.
- Eén lijst met verbeterpunten, op volgorde van wat het oplevert.

**Het kijkt naar je ketel** (optioneel). Met een slimme stekker, watermeter
of OpenTherm: branduren, pendelen, hoeveel tijd naar warm water gaat, en
meten wat een lagere aanvoertemperatuur oplevert. Hij leert ook wanneer je
warm water gebruikt. **Automatisch uitzetten van warm water staat sinds
0.18.0-beta.1 uit** (audit HO-A-041): eerst moet vastliggen hoe lang het
maximaal uit mag en of jouw installatie een voorraadvat heeft (legionella).

Ketel- en veiligheidsinstellingen raakt hij nooit aan. Hij zet alleen de
doeltemperatuur van je thermostaten.

**Bèta.** 0.18.0-beta.1 is niet productiegereed. De stookscore is een eigen
beoordelingsmethode, geen norm; zolang de modellen niet gevalideerd zijn,
geeft hij geen totaalscore. Openstaande punten: `docs/OPEN_AUDIT_FINDINGS.md`.

## Werkt met

Tado, OpenTherm, ESPHome, Zigbee-radiatorkranen, generieke thermostaten,
airco's, elektrische verwarming en P1-meters: alles wat in Home Assistant
een thermostaat of sensor is.

## Aan de slag

1. Installeer via HACS (aangepaste repository) en herstart Home Assistant.
2. Voeg de integratie toe: Instellingen → Apparaten en diensten → Heating
   Optimizer.
3. Open de tab **Heating Optimizer** in de zijbalk → **Instellingen** →
   **Ruimtes** → **Ruimte toevoegen**. Kies een gebied; thermostaat en
   sensoren worden vanzelf ingevuld.
4. Maak per kamer een weekschema (Regeling → tandwiel).
5. Zet de regeling op **Schaduw** om eerst te zien wat hij zou doen, of
   meteen op **Actief**.

Meer uitleg: [docs/INSTALLATION.md](docs/INSTALLATION.md).

## Eerlijk over getallen

Elke waarde vermeldt of hij **gemeten**, **berekend** of **geschat** is, met
een betrouwbaarheid. Liever "onbekend" dan een verzonnen getal. Alle formules
staan in [docs/CALCULATIONS.md](docs/CALCULATIONS.md).

## Documentatie

| Document | Inhoud |
|---|---|
| [INSTALLATION.md](docs/INSTALLATION.md) | Installeren en instellen |
| [REFERENCE.md](docs/REFERENCE.md) | Alle entiteiten, voorbeelden, bijwerken en bekende beperkingen |
| [CALCULATIONS.md](docs/CALCULATIONS.md) | Alle berekeningen en aannames |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Opbouw en ontwerpkeuzes |
| [DATA_MODEL.md](docs/DATA_MODEL.md) | Modellen en exportformaat |
| [ROADMAP.md](docs/ROADMAP.md) | Plannen |
| [CHANGELOG.md](CHANGELOG.md) | Wijzigingen per versie |

## Privacy

Geen cloud, geen telemetrie, geen externe verbindingen. Alle data blijft in
je eigen Home Assistant.

## Ontwikkelen

```bash
pip install -r requirements_test.txt
pytest tests/core      # rekenkern, zonder Home Assistant
pytest                 # alles, inclusief integratietests
```

---

## English

**A smart coach for your heating in Home Assistant.** Heating Optimizer
learns how your home heats up and cools down, heats each room only when
needed, and tells you in plain language whether you heat smartly and what it
costs. Fully local: no cloud, no subscription.

It controls room thermostats from a weekly schedule, time entities or
presence; preheats and coasts automatically; turns heating down when a
window or door is open, when everybody is away and in summer; stops asking
heat from a radiator that gives none; and shows low batteries and stuck
sensors. The dashboard gives a heating score with reasons, the cost of heat
right now, weather-corrected gas use and one list of improvements.
Optionally it watches the boiler (burner hours, short cycling, hot water
share, hot water schedule, flow temperature comparison). Every value is
labelled measured, calculated or estimated; missing data is never invented.
Dutch and English are included; details in `docs/` (Dutch).

License: MIT.
