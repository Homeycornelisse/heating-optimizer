# Modelvalidatie

## 1. Principe

Een model is pas bruikbaar voor een oordeel als het dagen voorspelt die het
niet gezien heeft, binnen het bereik waarin het geleerd is. Een hoge R² op de
leerdagen bewijst dat niet. De testsuite van vóór de audit controleerde
vooral de implementatie tegen zichzelf; daarom zijn in `tests/reference/`
tests toegevoegd waarvan de verwachte uitkomst buiten de implementatie is
bepaald (handberekening of synthetische data met bekende waarheid).

## 2. Validatie van de stookgrens in de software

- Chronologische splitsing 75/25. Geen informatie uit de testdagen in het
  model (HO-A-004 opgelost).
- Maten op de testdagen: MAE als % van het gemiddelde ("voorspelfout"),
  CV(RMSE) en NMBE (zoals ASHRAE G14 ze definieert), extrapolatievlag.
- Status `validated` bij fout ≤ 25 %, band ≤ 2 K, betrouwbaarheid middel.
  Deze grenzen zijn eigen keuzes. ASHRAE G14 geeft volgens secundaire
  bronnen criteria voor maand- en uurdata, niet voor dagdata.

Beperking: één splitsing aan het eind van de reeks test in de herfst altijd
extrapolatie naar kouder weer. Dat is bewust streng, maar betekent ook dat
een model in oktober-november bijna nooit valideert. Een alternatief (blok-
kruisvalidatie over het hele bereik) staat als onderzoeksvraag in
`RESEARCH_PROTOCOL.md`.

## 3. Synthetische proeven (Monte Carlo)

Opzet: 110 dagen van midden augustus tot eind november, waarvan de laatste
90 gebruikt; ware stookgrens 15,5 °C, basis 0,2 m³/dag, helling 0,232
m³/K·dag (85 W/K bij η 0,90), dagruis σ 0,15 m³. 200 seizoenen per variant.
Uitgevoerd op 30 november 2026 met de gecorrigeerde code.

| Variant | Stookgrens gevonden | Dekking "95 %"-band | Gem. stookgrens | Status validated | Gem. verhouding t.o.v. fysische referentie | Onterechte aftrek |
|---|---|---|---|---|---|---|
| Onafhankelijke ruis | 200/200 | 94 % | 15,49 | 200 | 1,00 | 0 |
| AR(1)-ruis ρ = 0,7 | 200/200 | 79 % | 15,50 | 200 | 1,01 | 0 |
| Onafhankelijk + verwarming 18 dagen te laat aan | 200/200 | 67 % | 15,41 | 0 (alle provisional) | 1,03 | 0 |
| AR(1) + te laat aan | 198/200 | 46 % | 15,13 | 1 | 1,05 | 1 (0,5 %) |

Herberekend op 0.18.0-beta.1 (Huber-fit en dagsoorten uit fase 1, statuspoort
uit de audit), **zonder** warmtevraaggegevens per dag: dan worden koude dagen
zonder stoken als soort D bewaard in plaats van uitgesloten, en markeert het
model het gedrag als onduidelijk. Met warmtevraaggegevens worden zulke dagen
als B uitgesloten; dat is in deze proef niet nagebootst. Eerdere cijfers op
0.17.5 staan in de geschiedenis van dit bestand.

Conclusies:
1. Zonder gedragseffecten is de schatting zuiver en de band correct.
2. Autocorrelatie en gedrag maken de band te smal (HO-A-005) en trekken de
   stookgrens omlaag; daardoor stijgt de verhouding tegen een fysische
   referentie terwijl het huis precies doet wat het moet (HO-A-002).
3. De statuspoort plus de band houdt onterechte aftrek onder 1 %. Vóór de
   audit zou elke afwijking boven 15 % punten gekost hebben, ongeacht
   validatie.
4. Bij late start is de band het slechtst (46-67 % dekking). De statuspoort
   vangt dat nu op doordat zulke modellen niet valideren.

Vastgelegd in `test_change_point_is_recovered_and_its_band_covers_the_truth`,
`test_band_is_too_narrow_with_correlated_errors_known_limitation`,
`test_a_correct_house_is_rarely_penalised`.

## 4. Praktijkscenario: woning van de eigenaar

Gegevens: dagelijkse gasmeterstanden (`sensor.gas_meter_gas`) en daggemiddelde
buitentemperatuur van 12 augustus tot 29 november 2026, alleen-lezen
opgehaald uit de recorderstatistiek van de eigen Home Assistant. **De ruwe
reeks staat niet in de repository** (openbare repository; dagelijks gasverbruik
verraadt aanwezigheid). Alleen geaggregeerde uitkomsten staan hier.

Dashboard van de eigenaar (0.17.5) tegenover herberekening:

| Grootheid | Dashboard | Herberekend (daggemiddelden) | Toelichting |
|---|---|---|---|
| Stookgrens | 13,5 °C (12,5-15) | 13,0 °C (11,5-14,5) | Integratie gebruikt uurstatistiek en een iets ander venster |
| Leerdagen / uitgesloten | 82 / 5 | 75 / 9 | idem |
| Voorspelfout (MAE %) | 57,7 % | 57,5 % | Reproduceert |
| CV(RMSE) | — | 67,2 % | nieuw |
| NMBE | — | 57,5 % | Alle fouten hetzelfde teken: systematisch te laag voorspeld |
| Extrapolatie | — | ja | Testdagen kouder dan alle leerdagen |
| Helling fit | — | 0,284 m³/K·dag | ≈ 104 W/K bij η 0,90 |
| Week m³/K·dag (zonder basislast) | 0,33 | 0,32 | |
| Referentie | 0,23 | 0,232 | 85 W/K opgegeven, η 0,90 standaard |
| Verhouding | 1,42 | 1,38 (band 1,23-1,57) | Band uit stookgrensband |
| Gemeten UA (energiesignatuur) | 84,1 W/K (70,7-97,6), R² 0,66 | — | Vrijwel gelijk aan opgegeven 85 W/K |

Antwoorden op de tien vragen uit de opdracht:

1. **Herkomst van iedere waarde.** Stookscore 47 = 100 − verloren punten per
   onderdeel (verbruik ≈16, verspilling ≈16, comfort + installatie samen ≈21;
   de exacte verdeling van de laatste twee was niet uit de entiteiten af te
   leiden). Gas/graaddag 0,33: R-05. Benodigd 0,23: R-04. 42 %: 0,33/0,232 − 1.
   26 % verspilde uren en 4,5/17,5 uur: R-06 oude definitie. Deze week 0,35 en
   historisch 0,31: R-03 (al het gas, inclusief warm water). Stookgrens,
   band, 82 dagen, 5 uitgesloten, 58 %: R-01.
2. **Bronnen en perioden.** Gas: uurstatistiek ~90 dagen; buiten: uurstatistiek;
   warmtevraag: statushistorie ~10 dagen; score-week: laatste 7 complete dagen.
3. **Afhankelijkheden.** Zie `CALCULATION_REGISTER.md`. De stookgrens zit onder
   de graaddagen van zowel de score als de KPI-tegel.
4. **0,23.** 85 × 24 / 1000 / (9,769 × 0,90) = 0,2320 m³/K·dag.
5. **Afronding.** 0,33/0,23 = 1,435 met afgeronde waarden; 42 % komt van de
   onafgeronde week en verwachting. 4,5/17,5 = 25,7 % → 26 %. Consistent.
6. **Foutmaat 58 %.** MAE op de laatste 25 % van de dagen als % van hun
   gemiddelde verbruik (geen ASHRAE-maat). Het is de fout van het gasmodel,
   niet van de score.
7. **Gevolg voor de score.** Groot: het verbruiksonderdeel (40 %) rust op dat
   model via de graaddagbasis. Vóór de audit had de 58 % geen enkel effect op
   de score.
8. **Verwarmingsuren als verspilling.** Nee. 17,5 waren klokuren met enige
   warmtevraag (een uur telt als er één minuut vraag was); de ruimtes samen
   vroegen ~7,2 ruimte-uren. De 4,5 uur bestond uit ruimte-uren, waaronder
   meestookuren van een radiator zonder thermostaatkop, die geen gemeten
   verlies zijn.
9. **Negatieve conclusie gerechtvaardigd?** Nee. Het model is niet
   gevalideerd, de band is breed, de referentie is onzeker en de gemeten
   energiesignatuur bevestigt het opgegeven warmteverlies.
10. **Methoden door elkaar?** Ja: R-03 (al het gas, uurgraaddagen) naast R-05
    (zonder basislast), en R-04 (fysische UA) gecombineerd met een empirische
    graaddagbasis (HO-A-002). Bovendien waren verspillingsuren en
    verwarmingsuren in verschillende eenheden.

Herberekend op 0.18.0-beta.1 zonder warmtevraag-context (die zit niet in de
opgehaalde dagstatistiek): stookgrens 12,0 °C (11,0-13,0), voorspelfout 66 %,
CV(RMSE) 75 %, NMBE 66 %, extrapolatie ja, status voorlopig; verhouding 1,49
(band 1,37-1,64). De integratie zelf gebruikt wel de warmtevraag per dag en
kan dus iets anders uitkomen; de conclusie (voorlopig, geen oordeel) is
dezelfde.

Na de correcties (op 0.17.5) gaf de software op deze data: oordeel "Nog in de leerfase",
geen totaalscore, verbruik +38 % (waarschijnlijk +23 tot +57 %) met status
voorlopig en reden "stookgrens niet gevalideerd".

**Wat dit scenario níet bewijst.** Dat het verbruik in orde is. De laatste
dagen (28-29 november: 5,4 en 6,6 m³ bij -0,4 en 3,2 °C) liggen ruim boven
het model; dat kan een hogere comforttemperatuur, meer verwarmde ruimtes, een
gedragsverandering of een echt probleem zijn. Een graad hoger binnen kost bij
dit huis ongeveer 85 × 24 / 1000 / (9,769 × 0,9) = 0,23 m³ per dag, bij ~10
graaddagen per dag dus ~10 % op de verhouding. De oorzaak kan met deze
gegevens niet worden vastgesteld.

## 5. Nog niet gevalideerd

Comfortonderdeel, kamerprofielen (τ, opwarmsnelheid), vochtmodel, gemeten
besparing, gasverdeling verwarming/overig, branderdetectie. Zie
`RESEARCH_PROTOCOL.md` voor de opzet.
