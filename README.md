# Heating Optimizer

*Door [Homey Cornelisse](https://homeycornelisse.nl). English summary below.*

Een lokale, merkonafhankelijke Home Assistant-integratie die leert hoe jouw
woning opwarmt en afkoelt, wat verwarmen echt kost en waar je kunt besparen
zonder comfort in te leveren. Versie 1 **leest alleen en adviseert**: hij
verandert nooit iets aan je thermostaat of ketel.

> Liever "onbekend" dan een verzonnen getal. Elke waarde vermeldt of hij
> **gemeten**, **berekend** of **geschat** is, met een betrouwbaarheid en
> waar mogelijk een bandbreedte.

## Wat het doet (fase 1)

- **Per ruimte**: opwarmsnelheid, afkoelsnelheid, opwarmtijd, hersteltijd per
  graad, thermische tijdconstante (RC-model), hoeveel warmte uit de rest van
  de woning komt, temperatuurstabiliteit, doorschieting, verwarmingsuren.
- **Woning**: gasverbruik vandaag, geschat verwarmingsgas (gesplitst van warm
  water en koken), verwarmingskosten vandaag en deze maand, kosten per kWh
  warmte, omslagpunt-COP voor warmtepomp of airco, warmteverlies in W/K
  (alleen als de data het onderbouwt), seizoensschatting.
- **Datakwaliteit**: herkent ontbrekende data, bevroren waarden,
  onmogelijke temperatuursprongen (bijvoorbeeld een sensor op de radiator),
  tellerresets en eenheidsverschillen.
- **Adviezen** met probleem, onderbouwing, oorzaak, voorstel, betrouwbaarheid
  en comfortimpact. Technische inregeling altijd via een erkende installateur.
- **Eigen tab "Verwarming" in de zijbalk** met alle adviezen, uitleg per
  waarde, een temperatuurgrafiek per ruimte en de datakwaliteit.
- **Export** naar JSON en CSV voor eigen onderzoek.

Werkt met Tado, OpenTherm, ESPHome, generieke thermostaten, airco's,
elektrische verwarming en P1-meters, via standaard HA-entiteiten.

## Installatie

Zie [docs/INSTALLATION.md](docs/INSTALLATION.md). Kort: voeg deze repository
toe als aangepaste HACS-repository, installeer, herstart, voeg de integratie
toe en klik per ruimte op **Ruimte toevoegen**.

## Documentatie

| Document | Inhoud |
|---|---|
| [PROJECT.md](docs/PROJECT.md) | Doel, uitgangspunten, bevindingen testinstallatie |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Opbouw, ontwerpkeuzes, adaptercontract (Homey) |
| [DATA_MODEL.md](docs/DATA_MODEL.md) | Modellen en exportformaat |
| [CALCULATIONS.md](docs/CALCULATIONS.md) | Alle formules en aannames |
| [ROADMAP.md](docs/ROADMAP.md) | Fases, status, open punten |
| [CHANGELOG.md](CHANGELOG.md) | Wijzigingen |

## Privacy

Geen cloud, geen telemetrie, geen externe verbindingen. Alle data blijft in
je eigen Home Assistant. Diagnostiek is geanonimiseerd.

## Ontwikkelen

```bash
pytest tests/core                        # rekenkern, geen Home Assistant nodig
pip install -r requirements_test.txt
pytest                                   # alles, incl. integratietests
```

---

## English

Heating Optimizer is a local, vendor-neutral, **read-only** Home Assistant
integration. It learns per-room heating and cooling behaviour (rates, RC time
constant, heat from neighbouring rooms), estimates heating cost from your gas
meter (split from hot water and cooking), detects data problems such as
sensors mounted on radiators, and gives rule-based advice. Every value is
labelled measured, calculated or estimated, with a confidence and, where
possible, a range. Missing data is never invented. Configure it in the UI;
rooms are added per Home Assistant area. Dutch and English translations are
included. See the `docs/` folder (Dutch) for details.

License: MIT.
