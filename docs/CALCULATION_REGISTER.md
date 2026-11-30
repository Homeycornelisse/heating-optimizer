# Berekeningenregister

Inventaris van alle berekeningen in `heating_core` die een getal opleveren dat
de gebruiker ziet of dat een beslissing stuurt. Details van formules staan in
`CALCULATIONS.md`; hier staan de velden die de audit vraagt. Kolom **Gecontroleerd**:
G = onafhankelijk gecontroleerd (handberekening of referentietest),
V = voorlopig beoordeeld (code gelezen), N = niet gecontroleerd.

Eenheden: vermogen W/kW, energie kWh (thermisch tenzij "el"), warmteverlies
W/K, temperatuur °C, temperatuurverschil K, graaddagen K·dag, gas m³ (bovenwaarde).

## R-01 Stookgrens

| Veld | Inhoud |
|---|---|
| Bestand / functie | `analytics/heating_limit.py` `learn_heating_limit` |
| Doel | Buitentemperatuur waaronder het huis verwarming vraagt |
| Invoer | Per complete dag: gas (m³), daggemiddelde buitentemperatuur (°C) |
| Formule | `gas = basis + helling · max(0, grens − T)`, kleinste kwadraten per kandidaat 10-20 °C in 0,5 K |
| Herkomst | Change-point / energiesignatuurmethode, algemeen gebruikt in M&V (o.a. het principe in ASHRAE G14); eigen implementatie |
| Aannames | Lineair onder de knik; constant gedrag; dagfouten onafhankelijk (voor de band) |
| Geldigheid | Binnen het bereik van geziene buitentemperaturen |
| Datakwaliteit | ≥ 14 dagen, ≥ 3 aan elke kant, R² ≥ 0,6 |
| Nauwkeurigheid | Band via profiellikelihood; werkelijke dekking 66-95 % (zie MODEL_VALIDATION) |
| Uitvoer | Grens (°C) + band, basis (m³/dag), helling (m³/K·dag), validatie (MAE %, CV(RMSE), NMBE, extrapolatie), status |
| Afhankelijken | Graaddagen (R-02), seizoen (R-12), score-verbruik (R-05), gemeten besparing (R-08) |
| Ontbrekende data | `unknown` met reden en status `collecting`/`learning` |
| Gecontroleerd | **G** |

## R-02 Graaddagen

| Veld | Inhoud |
|---|---|
| Bestand | `analytics/savings.py` `degree_days`; daggemiddelde-variant in `score._week_per_dd` |
| Formule | Σ_uur max(0, basis − T_uur) / 24 (K·dag); variant: max(0, basis − T_dag) |
| Basis | Geleerde stookgrens; 18 °C zolang onbekend |
| Aannames | Warmtevraag evenredig met (basis − T_buiten) |
| Beperking | Twee definities naast elkaar (HO-A-003); bij de stookgrensband verschuift de basis |
| Ontbrekend | Dag met < 20 uurwaarden of < 23 gasuren wordt overgeslagen |
| Gecontroleerd | **G** (`test_degree_days_by_hand`) |

## R-03 Gas per graaddag (KPI-tegel)

| Veld | Inhoud |
|---|---|
| Bestand | `analytics/assessment.py` `gas_per_degree_day` |
| Formule | Σ gas / Σ graaddagen, dagen ≥ 1 K·dag; week (≥ 4 dagen, ≥ 10 K·dag) vs eerder (≥ 10 dagen) |
| Let op | **Al het gas**, inclusief warm water; verschilt van R-05 (HO-A-022) |
| Gecontroleerd | V |

## R-04 Fysische referentie gas per graaddag

| Veld | Inhoud |
|---|---|
| Bestand | `analytics/score.py` `use_comparison` |
| Formule | `UA [W/K] × 24 h / 1000 / (9,769 kWh/m³ × η)` → m³/K·dag |
| Voorbeeld | 85 W/K, η 0,90 → 0,2320 |
| Aannames | UA opgegeven (±15 % aanname), η op bovenwaarde; **graaddagbasis = fysische balanstemperatuur** (niet houdbaar, HO-A-002) |
| Gecontroleerd | **G** (`test_heat_loss_to_gas_per_degree_day_by_hand`) |

## R-05 Stookscore, verbruik

| Veld | Inhoud |
|---|---|
| Bestand | `score.use_comparison`, `score.part_scores` |
| Invoer | Dagrijen, basislast, stookgrens + band + status, UA of referentiemodel |
| Formule | verhouding = week(m³/K·dag, zonder basislast) / referentie; band uit stookgrensband; marge; deelscore = 100 − 150·max(0, ondergrens − 1 − marge) |
| Uitvoer | verhouding, band, marge, status, deelscore |
| Ontbrekend | Niet gescoord; status met reden |
| Gecontroleerd | **G** |

## R-06 Stookscore, mogelijke verspilling

| Veld | Inhoud |
|---|---|
| Bestand | `engine._score_inputs` |
| Formule | Σ_ruimte min(raam-open-uren + geen-effect-uren, eigen vraaguren) / Σ_ruimte vraaguren |
| Eenheid | ruimte-uur / ruimte-uur |
| Aannames | Signaal, geen energie; zie HO-A-014, HO-A-016 |
| Gecontroleerd | **G** (eenheden), definities V |

## R-07 Stookscore, comfort en installatie

Comfort: gemiddelde |afwijking setpoint| en aandeel comforturen > 1 K te koud
(`engine._score_inputs`) — V. Installatie: branderbeurten < 10 min in uren
met warmtevraag (`coordinator._add_boiler`, `boiler.analyze_boiler`) — V.

## R-08 Gemeten besparing

| Veld | Inhoud |
|---|---|
| Bestand | `analytics/savings.py` `measured_savings` |
| Formule | baseline `gas = a + b·DD` (dagen vóór activatie, DD > 2); besparing = Σ voorspeld − Σ gemeten; band 1,96·s·√n |
| Herkomst | Principe IPMVP optie C / ASHRAE G14 (niet conform) |
| Beperkingen | HO-A-050 (band te smal), HO-A-051 (baseline niet bevroren) |
| Gecontroleerd | V |

## R-09 Warmteverliescoëfficiënt woning (energiesignatuur)

`analytics/house.py` `estimate_house_heat_loss`: `Q_dag = a + b·ΔT`, UA = b·1000/24
(W/K), band 1,96·SE. Q = verwarmingsgas × 9,769 × η. ΔT = gemiddelde
binnen (alle ruimtes) − buiten. Beperking: rendement aangenomen, binnen
= ongewogen gemiddelde ruimtes. V. Wordt voorgesteld als betere
vergelijkingsbasis voor R-04 (HO-A-002).

## R-10 Kosten

`pricing/energy.py`: warmteprijs = gasprijs / (9,769·η) €/kWh; omslagpunt-COP =
elektriciteitsprijs / warmteprijs gas; gasverdeling verwarming/overig per uur.
`assessment.heat_cost_now`: UA·(20 − T)·prijs (bovengrens, HO-A-052). V.

## R-11 Seizoensgas en seizoenskosten

`assessment.annual_heating_gas`, `house.season_estimate`: UA × 24 × DD_seizoen /
(9,769·η). Mengt basistemperaturen (HO-A-053). V.

## R-12 Seizoen

`assessment.season_from_outdoor`: 72-uursgemiddelde, hysterese grens ± 1 K. V.
Gebruikt ook een voorlopige stookgrens; gevolg beperkt door hysterese en
"summer_cold"-uitzondering in de regeling.

## R-13 Kamerprofiel (opwarmen, afkoelen, τ, RC, stabiliteit)

`thermal/*`. N (alleen gelezen voor zover de regeling en score ze gebruiken).

## R-14 Vocht en schimmelrisico

`analytics/humidity.py`. N. Levert `safe_floor` voor de regeling, dus
veiligheidsrelevant: controle in een volgende fase nodig.

## R-15 Ketel, warm water

`analytics/boiler.py`: beurten, korte beurten, condensatie (retour < 55 °C,
vuistregel), warmwaterprofiel. V.

## Afhankelijkheden (vereenvoudigd)

```
gas uur + buiten uur ─► dagrijen ─► R-01 stookgrens ─┬─► R-02 graaddagen ─► R-03, R-05, R-08
                                                    ├─► R-12 seizoen ─► regeling
                                                    └─► basislast ─► R-05
opgegeven UA ─► R-04 ─► R-05
warmtevraag per ruimte ─► R-06, R-07 installatie, gasverdeling R-10, R-09
R-05 + R-06 + R-07 ─► stookscore ─► oordeel
```
