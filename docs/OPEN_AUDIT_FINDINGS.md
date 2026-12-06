# Openstaande auditbevindingen

Stand: versie 0.18.0-beta.1 (audit samengevoegd met fase 1 en fase 2). Het
volledige register met de opgeloste bevindingen staat in
`ENGINEERING_AUDIT.md`. Dit document beschrijft wat **nog open** is, waarom
het ertoe doet, en wanneer het als opgelost geldt.

## HO-A-002 Fysische referentie vergeleken met een empirische graaddagbasis (hoog)

**Waar.** `heating_core/analytics/score.py` `use_comparison` (tak
`physics`), `heating_core/engine.py` (`daily_gas_and_degree_days` met de
geleerde stookgrens als basis).

**Probleem.** Met een opgegeven warmteverlies UA (W/K) is de referentie
`UA × 24 / 1000 / (9,769 × η)` m³ per graaddag. De week wordt gemeten als
verwarmingsgas gedeeld door graaddagen **boven de geleerde stookgrens**. Dat
is alleen consistent als die stookgrens precies de fysische
balanstemperatuur van het huis is: binnentemperatuur min (vrije warmte ÷ UA).

```
werkelijk:   Q = UA · (T_binnen − T_buiten) − vrije warmte = UA · (T_balans − T_buiten)
gerekend:    Q / graaddagen(T_stookgrens)
verhouding:  (T_balans − T_buiten) / (T_stookgrens − T_buiten)
```

Ligt de geleerde stookgrens lager dan de fysische balanstemperatuur, dan
ziet het huis er structureel "te duur" uit, ook als het precies verliest wat
het warmteverlies voorspelt. Voorbeeld bij 1 °C buiten: balans 16,5 °C en
stookgrens 13,5 °C geven 15,5 / 12,5 = 1,24, dus 24 % "meerverbruik" zonder
dat er iets mis is.

**Waarom de stookgrens lager kan liggen dan de balanstemperatuur.** Hij wordt
geleerd uit gedrag: verwarming die in de herfst laat aan gaat, nachtverlaging,
kamers die niet verwarmd worden, een zomer zonder stookdagen. De synthetische
proef `test_extrapolation_to_colder_weather_is_flagged_and_not_validated`
laat zien dat de knik omlaag schuift wanneer het verbruik per graaddag in
koudere weken stijgt.

**Bewijs uit de praktijk.** In de woning van de eigenaar mat de integratie uit
de gasmeter een warmteverlies van 84,1 W/K (70,7-97,6, energiesignatuur
tegen binnen − buiten), vrijwel gelijk aan de opgegeven 85 W/K. De
graaddagmethode gaf op hetzelfde moment +42 %. Eén woning bewijst niets
algemeens; het is wel een duidelijke tegenspraak die verklaard moet worden.

**Wat er nu gedaan is (mitigatie, geen oplossing).** Band uit de
stookgrensband, marge van de referentie, en het onderdeel telt alleen bij een
gevalideerde stookgrens. Zodra de stookgrens wél valideert, blijft de
systematische afwijking bestaan.

**Voorgestelde oplossing.** Vergelijk UA met de helling van de energiesignatuur
`Q_dag = a + b · (T_binnen − T_buiten)` (al aanwezig in `analytics/house.py`):
verhouding = b · 1000 / 24 / UA. Dan wordt de gemeten binnentemperatuur
gebruikt (een warmere woonkamer is geen meerverbruik meer) en speelt de
stookgrens geen rol. Voorwaarden: voldoende dagen met binnentemperaturen van
alle verwarmde ruimtes, en het rendement blijft een aanname.

**Klaar als.**
1. Referentietest met synthetische woning (bekende UA, vrije warmte,
   binnentemperatuur, gedrag met late start en nachtverlaging): verhouding
   binnen ±5 % van 1, onafhankelijk van de geleerde stookgrens.
2. Praktijkvalidatie in minstens drie woningen met een opgegeven
   warmteverlies (`RESEARCH_PROTOCOL.md` §7, vraag 2).
3. Beoordeling door een bouwfysicus.

## Overige open bevindingen

| ID | Ernst | Onderwerp | Stand in 0.18.0-beta.1 | Klaar als |
|---|---|---|---|---|
| HO-A-041 | Hoog | Warm water automatisch uit, zonder maximale duur of onderscheid combiketel/voorraadvat | **Gemitigeerd**: automatisch schakelen uitgeschakeld (`DHW_CONTROL_ENABLED = False`); eerder uitgezet warm water wordt hersteld | Maximale uitduur, installatietype vastgelegd, oordeel installateur, tests; dan pas weer aan |
| HO-A-005 | Gemiddeld | Stookgrensband te smal bij autocorrelatie en gedrag (dekking 46-79 % in proeven) | Open, beperking vastgelegd in een test | Blok-bootstrap of gecorrigeerde band; dekking ≥ 90 % in de proeven |
| HO-A-014 | Gemiddeld | Raam-open-minuten tellen vanaf minuut één, ook bij gewoon luchten binnen de wachttijd | Open | Alleen tellen na de ingestelde wachttijd |
| HO-A-024 | Gemiddeld | Herweging bij een ontbrekend onderdeel (comfortsensor weg: 60 → 53) | Deels: meetdekking maakt het zichtbaar | Ontbrekend onderdeel verandert de totaalscore niet ongemerkt |
| HO-A-026 | Gemiddeld | Gewichten en hellingen van de score zijn niet gekalibreerd | Open; benoemd als eigen methodiek | Kalibratie op praktijkdata of externe beoordeling |
| HO-A-031 | Gemiddeld | Brander uit één vermogensdrempel (pomp vs brander) | Deels: direct brandersignaal mogelijk (fase 1c) | Detectie gevalideerd per keteltype |
| HO-A-081 | Hoog | Indirecte branderdetectie per installatie afstellen | Deels: hysterese, gascheck, typeplaatje en voorstel in 0.18.0-beta.2; praktijkvalidatie met OpenTherm-vlamsignaal open |
| HO-A-043 | Gemiddeld | Geen melding na herhaald falende opdrachten of lang onbereikbare thermostaat | Deels: lus stopt niet, herstel getest (fase 2e) | Repair-melding met test |
| HO-A-050 | Gemiddeld | Onzekerheid gemeten besparing mist parameteronzekerheid en autocorrelatie | Deels: besparing tegen bevroren referentie met marge (fase 2d), marge niet opnieuw beoordeeld | Marge volgens een gedocumenteerde methode (bijv. ASHRAE G14-principe) met referentietest |
| HO-A-053 | Gemiddeld | Seizoensgas mengt basistemperaturen | Open | Eén basis of energiesignatuur |
| HO-A-055 | Gemiddeld | Rendement op onderwaarde ("107 %") zou ~11 % fout geven | Open | Invoerhulp en grens voor gas |
| HO-A-060 | Gemiddeld | Reproduceerbaarheid historische analyses | Deels: geversioneerde referenties en export met versiekop (fase 2c, 2g) | Core-versie en config-hash bij elke opgeslagen analyse |
| HO-A-062 | Laag | `DEGRADED`/`RELEARNING` niet gekoppeld | Deels: structuurbreuk en "opnieuw leren" bestaan (fase 2a) | Status volgt structuurbreuk |
| HO-A-003 | Gemiddeld | Uur- en daggemiddelde graaddagen naast elkaar | Deels | Eén definitie per vergelijking |
| HO-A-016 | Laag | Raam-open en geen-effect kunnen in één ruimte samenvallen | Deels (begrensd per ruimte) | Intervallen per ruimte samenvoegen |
| HO-A-022 | Gemiddeld | KPI-tegel en score gebruiken verschillende methoden | Deels (label) | Eén methode, of het verschil zichtbaar uitgelegd |
| HO-A-025 | Laag | Afronding per onderdeel | Open | — |
| HO-A-052 | Laag | Kosten nu zonder vrije warmte | Open (bovengrens) | Gelabeld als bovengrens in de UI |
| HO-A-054 | Laag | Calorische waarde op twee plaatsen | Open | Eén bron |
| HO-A-071 | Laag | CI-acties niet vastgepind | Open | Vastgepind op commit |
| HO-A-072 | ? | Beveiliging websocket/diagnostiek niet beoordeeld | Open | Beveiligingsreview |

Niet gecontroleerd in de audit (geen bevinding, wel risico): comfortonderdeel
in detail, kamerprofielen, vochtmodel (levert de schimmelveilige ondergrens!),
vertalingsbestanden, recorder-adapter, opslagmigraties, en de nieuwe code van
fase 1 en 2 voor zover de audit die niet raakte (dagsoorten, structuurbreuk,
besparingsoverzicht, onderzoeksexport).
