# Heating Optimizer: projectomschrijving

Opensource custom integration voor Home Assistant, uitgebracht door
Homey Cornelisse (homeycornelisse.nl).

**Doel.** Huishoudens helpen hun woning zo zuinig en goedkoop mogelijk te
verwarmen zonder onnodig comfortverlies. De integratie leert de thermische
eigenschappen van elke ruimte kennen uit bestaande meetdata en geeft
onderbouwde adviezen.

**Kernprincipe.** Maximaal wooncomfort tegen minimale energiekosten,
gebaseerd op betrouwbare meetgegevens. Dat betekent in de praktijk:
liever "onbekend" dan een verzonnen getal.

## Uitgangspunten

| Uitgangspunt | Invulling in versie 1 |
|---|---|
| Merkonafhankelijk | Alleen standaard HA-entiteiten (`climate`, sensor device classes). Geen fabrikantspecifieke code |
| Volledig lokaal | Geen netwerkverkeer; `iot_class: calculated` |
| Geen AI/LLM | Regelgebaseerd en deterministisch |
| HACS | `hacs.json`, één integratie per repository |
| UI-configuratie | Config flow, opties, ruimtes als subentries |
| NL en EN | Vertalingen en adviesteksten in beide talen |
| Privacy | Geen telemetrie, geanonimiseerde diagnostiek |
| Modulair | Rekenkern zonder HA-afhankelijkheid, adapterlaag |
| Homey-ready | Adaptercontract beschreven in `ARCHITECTURE.md` |
| Lezen en adviseren, regelen alleen op verzoek | Standaard geen service-aanroepen. De automatische regeling (fase 4, versie 0.5.0) is opt-in, staat standaard uit en past alleen de doeltemperatuur aan |

## Ondersteunde installaties

Elke installatie die een `climate`-entiteit of een temperatuursensor per
ruimte heeft: Tado, OpenTherm-thermostaten, ESPHome, generieke thermostaten,
airco's met verwarmingsfunctie, elektrische verwarming. Kosten op basis van
een P1-/slimme gasmeter met langetermijnstatistieken. Warmtebrontypes:
cv-ketel, warmtepomp, hybride, airco, convector, infrarood, elektrische
vloerverwarming, stadsverwarming.

## Praktijkvoorbeeld: slaapkamer met radiatorthermostaat

De integratie is ontwikkeld met een Tado-installatie als praktijkvoorbeeld.
De repository bevat **geen** meetdata uit die installatie. De tests gebruiken
een synthetisch scenario (`tests/core/synthetic.py`, `trv_bias_scenario`) dat
de patronen nabootst die je in zo'n installatie tegenkomt:

1. **Schema.** Verwarming 's middags uit, 's nachts weer aan naar 18 °C.
2. **Afkoeling met warmte uit de rest van de woning.** De kamer koelt snel
   af maar stabiliseert ver boven de buitentemperatuur. De motor rapporteert
   dat als "warmte uit rest van woning".
3. **Sensor op de radiator.** Bij de start van de verwarming springt de
   gemeten temperatuur enkele graden in een half uur, terwijl de
   luchtvochtigheid nauwelijks daalt. De motor herkent dat en publiceert die
   opwarmsnelheid niet.
4. **Bevroren waarden** van een sensor die dagenlang exact hetzelfde
   rapporteert, worden uitgesloten.

## Werkwijze en verantwoording

Zie `ROADMAP.md` voor wat werkt en wat ontbreekt, `CALCULATIONS.md` voor
alle formules en aannames.
