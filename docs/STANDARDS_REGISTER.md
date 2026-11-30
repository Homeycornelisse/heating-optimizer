# Normen- en bronnenregister

Doel: per norm of richtlijn vastleggen of en hoe die van toepassing is. Dit is
een onderzoeksregister, **geen conformiteitsverklaring**. In deze audit is van
**geen enkele norm de volledige normtekst geraadpleegd**. Waar een editie
"online bevestigd" heet, is dat gecontroleerd via openbare bronnen op 30
november 2026; de rest komt uit algemene vakkennis en moet nog tegen de
officiële uitgave worden gecontroleerd.

Heating Optimizer claimt met geen enkele norm conformiteit.

| Norm / richtlijn | Editie | Bevestigd | Toepassingsgebied | Relevant voor | Benodigde invoer | Toepasbaarheid nu | Afwijkingen / beperkingen |
|---|---|---|---|---|---|---|---|
| NEN-EN 12831-1 | 2017 (verwacht) | Nee | Ontwerpwarmteverlies en -vermogen per ruimte bij ontwerpbuitentemperatuur | Onderscheid ontwerpwarmteverlies versus gemeten warmteverlies | Bouwkundige gegevens per ruimte (U-waarden, oppervlakken, ventilatie) | **Niet toegepast.** Integratie heeft geen bouwkundige invoer | Een opgegeven UA (W/K) kan uit zo'n berekening komen; dat is een ontwerpwaarde bij ontwerpcondities, geen gemiddeld werkelijk verlies |
| NEN-EN ISO 52016-1 | 2017 (verwacht) | Nee | Energiebehoefte en binnentemperatuur, uur- en maandmethode | Referentie voor thermisch gedrag | Volledige gebouwbeschrijving | Niet toegepast | Het RC-model per ruimte is een eenvoudig grijs-doosmodel, geen 52016-implementatie |
| NEN-EN ISO 52010-1 | 2017 (verwacht) | Nee | Omrekening klimaatgegevens (zon op vlakken e.d.) | Zoninstraling als warmtewinst | Klimaatdata | Niet toegepast | Zon wordt niet gemodelleerd; zit impliciet in de stookgrens |
| NTA 8800 | 2024, van kracht per 1 juli 2024; consultatie voor een 2026-versie loopt | Ja (versie 2024); status 2026 onduidelijk | Bepalingsmethode energieprestatie gebouwen in Nederland (energielabel, BENG) | Bron van een "opgegeven warmteverlies" en van labelverwachtingen | Bouwkundige opname | **Niet toegepast en niet te vervangen** | Een labelberekening geeft genormeerd gebruik, geen werkelijk verbruik; het verschil (vaak "performance gap") is bekend maar hier niet gekwantificeerd |
| ASHRAE Guideline 14 | 2014 (secundaire bronnen); nieuwere editie niet bevestigd | Deels | Meten van energiebesparing, kalibratie van baselinemodellen | Validatiemaat stookgrensmodel, onzekerheid gemeten besparing | Meterdata, onafhankelijke variabelen | **Deels gebruikt**: CV(RMSE) en NMBE als maat toegevoegd | Criteria in secundaire bronnen: maand CV(RMSE) ≤ 15 %, NMBE ±5 %; uur ≤ 30 %, ±10 %. Voor **dagdata** geen criterium gevonden; Heating Optimizer gebruikt eigen grenzen en claimt geen G14-conformiteit. Besparingsonzekerheid volgt G14 nog niet (HO-A-050) |
| IPMVP Core Concepts | 2022 (EVO) | Ja | Raamwerk meten en verifiëren van besparingen (opties A-D) | Gemeten besparing na inschakelen regeling | Baselineperiode, rapportageperiode, aanpassingen | **Conceptueel gevolgd** (weer-genormaliseerde baseline, ongeveer optie C), niet conform | Geen M&V-plan, geen niet-routinematige aanpassingen, baseline niet bevroren (HO-A-051) |
| ISO 50001 | 2018 (verwacht) | Nee | Energiemanagementsysteem in organisaties | Zakelijk gebruik | Organisatieprocessen | Niet van toepassing op de software zelf | Software kan hooguit gegevens leveren voor een EnMS |
| ISO 50006 | 2023 (tweede editie) | Ja | Energieprestatie-indicatoren (EnPI) en energiebaselines (EnB) | Gas per graaddag als EnPI; bevroren referentie als EnB | Relevante variabelen, statische factoren | **Conceptueel gevolgd** | Normtekst niet geraadpleegd; geen formele beschrijving van statische factoren (aantal bewoners, gebruikte ruimtes) |
| NEN-EN 16798-1 | 2019 (verwacht) | Nee | Binnenmilieu-invoerparameters (thermisch comfort, luchtkwaliteit) | Comfortgrenzen, minimale ventilatie | Ontwerpcategorieën | **Niet toegepast** | Comfort in de score is afstand tot het eigen setpoint, geen normcategorie |
| NEN-EN ISO 7730 | 2005 (verwacht) | Nee | PMV/PPD thermisch comfort | Comfortbeoordeling | Luchttemperatuur, stralingstemperatuur, luchtsnelheid, vocht, kleding, activiteit | **Niet toepasbaar** met de beschikbare sensoren | Alleen luchttemperatuur gemeten; PMV niet te berekenen |
| Calorische waarde aardgas | Groningen-kwaliteit, bovenwaarde 35,17 MJ/m³ | Vakliteratuur, niet online gecontroleerd | Omrekening m³ naar kWh | Alle gasberekeningen | — | Toegepast: 9,769 kWh/m³ | Werkelijke calorische waarde varieert per levering; ketelrendement moet op dezelfde (boven)waarde staan (HO-A-055) |
| Home Assistant ontwikkelaarsdocumentatie, Integration Quality Scale | doorlopend | Nee (niet opnieuw beoordeeld) | Kwaliteit integraties | `quality_scale.yaml` | — | Zelfbeoordeling aanwezig | Niet onafhankelijk gecontroleerd in deze audit |
| HACS-vereisten | doorlopend | Nee | Distributie | `hacs.json` | — | CI-validatie aanwezig | CI-acties niet vastgepind (HO-A-071) |
| Documentatie ketelfabrikanten | — | Nee | Pendelen, modulatie, warmwater | Installatieonderdeel, DHW-regeling | Merk/type | Niet geraadpleegd | De 10-minutengrens voor "kort" is een vuistregel, geen fabrikantwaarde |

## Bronnen geraadpleegd in deze audit

- ASHRAE Guideline 14-criteria via secundaire bronnen, o.a. [NREL](https://www.nrel.gov:443/docs/fy19osti/70865.pdf) en [ORNL](https://impact.ornl.gov/en/publications/suitability-of-ashrae-guideline-14-metrics-for-calibration/).
- NTA 8800:2024: [Socotec](https://www.socotec.nl/en/media/news/methodology-change-NTA-8800), [Staatscourant 2024-21620](https://zoek.officielebekendmakingen.nl/stcrt-2024-21620.pdf), consultatie [EPG 2026](https://internetconsultatie.nl/epg2026/document/14150).
- IPMVP Core Concepts 2022: [EVO](https://evo-world.org/en/news-media/evo-news/1280-release-of-the-new-ipmvp-core-concepts-2022).
- ISO 50006:2023: [voorbeeldpagina's ANSI](https://webstore.ansi.org/preview-pages/ISO/preview_ISO+50006-2023.pdf).

## Wat nodig is voor een conformiteitsclaim

De normtekst, een traceerbare vergelijking per bepaling, en onafhankelijke
beoordeling. Tot die tijd: in documentatie en interface spreken van
"gebaseerd op het principe van …", nooit van "volgens" of "conform".
