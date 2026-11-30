# Onzekerheidsmodel

Harde eis: onzekerheid van een model werkt door in alles wat ervan afhangt.
Een onzeker brongegeven mag verderop nooit als exacte waarde behandeld worden.

## 1. Soorten waarden

| Soort | In de code | Voorbeeld |
|---|---|---|
| Gemeten | `Provenance.MEASURED` | gasmeter vandaag, temperatuur |
| Opgegeven | `Provenance.CONFIGURED` | warmteverlies uit energieadvies, rendement |
| Berekend | `Provenance.CALCULATED` | graaddagen, gas per graaddag |
| Geschat | `Provenance.ESTIMATED` | energiesignatuur-UA, verwarmingsgas, kosten per seizoen |
| Voorspeld | `ESTIMATED` + modelstatus | opwarmtijd, verwachte gas per graaddag |
| Onbekend | `Value.unknown(...)`, `Confidence.INSUFFICIENT` | altijd met reden |

Elke `Value` heeft optioneel `low`/`high` (band) en `samples`.

## 2. Modelstatus (levenscyclus)

`heating_core/models/status.py`:

| Status | Betekenis | Mag oordeel dragen |
|---|---|---|
| `not_configured` | Benodigde invoer niet ingesteld | nee |
| `insufficient_data` | Ingesteld, geen data | nee |
| `collecting` | Data komt binnen, te weinig voor een fit | nee |
| `learning` | Genoeg dagen, niet de benodigde variatie (warm én koud) | nee |
| `provisional` | Fit bestaat, validatie of band te zwak | nee, wel tonen met band |
| `validated` | Voorspelt onbekende dagen goed binnen het geziene bereik | **ja** |
| `degraded` | Was gevalideerd, recente data past niet meer | nee (nog niet geïmplementeerd) |
| `relearning` | Bewust opnieuw leren na structurele wijziging | nee (nog niet geïmplementeerd) |
| `invalid` | Data spreekt model tegen | nee |

Overgangen voor de stookgrens:

```
0 dagen ─► insufficient_data ─(1-13 dagen)─► collecting ─(≥14)─► learning
learning ─(warm én koud, R² ≥ 0,6, helling > 0)─► provisional
provisional ─(fout ≤ 25 %, band ≤ 2 K, ≥30 dagen, 5 per kant, R² ≥ 0,75)─► validated
helling ≤ 0 ─► invalid
```

Er is geen vast aantal dagen dat betrouwbaarheid bewijst: het zijn variatie
(beide kanten van de knik), validatiefout en bandbreedte samen.

## 3. Doorwerking: gekozen methode

Volledige foutvoortplanting (Monte Carlo over alle invoer) is voor een
integratie die elke paar minuten draait te zwaar en vraagt verdelingen die
niet bekend zijn. Gekozen is **interval-doorrekening met expliciete
tolerantie** plus een **statuspoort**:

1. **Band uit de bron.** Waar een parameter een band heeft (stookgrens), wordt
   de afhankelijke grootheid ook bij de randen van die band berekend. Dat
   vangt niet-lineaire effecten (graaddagen bij een andere basis) zonder
   linearisatie.
2. **Tolerantie van de referentie.** Combinatie in kwadratuur van
   onafhankelijke relatieve onzekerheden, bijvoorbeeld
   `√(0,15² + (0,05/η)²)` voor opgegeven UA en aangenomen rendement.
   Voor eigen modellen: `max(5 %, voorspelfout/√7)`.
3. **Beslisregel.** Een afwijking telt alleen voor zover de **ondergrens**
   van de band boven `1 + tolerantie` ligt.
4. **Statuspoort.** Een berekening die op een niet-`validated` model rust,
   wordt getoond (met band en reden) maar draagt geen oordeel. Zonder
   oordeelbaar verbruiksonderdeel geen totaalscore.

Waar dit nu is toegepast: score-verbruik (stookgrensband, referentie-
tolerantie, status). Nog niet: gemeten besparing (HO-A-050), seizoenskosten,
kosten nu, KPI-tegel gas per graaddag, kamerprofielen.

## 4. Bekende onderschatting

- De stookgrensband veronderstelt onafhankelijke dagfouten (HO-A-005).
- `fout/√7` veronderstelt hetzelfde. Met AR(1) ρ ≈ 0,7 is de effectieve
  steekproefgrootte van een week ongeveer 7·(1−ρ)/(1+ρ) ≈ 1,2 dagen; de echte
  weekonzekerheid ligt dan dicht bij de dagfout. Voorstel: ρ schatten uit de
  residuen en `n_eff` gebruiken.
- Gemeten besparing: band `1,96·s·√n` mist parameteronzekerheid en
  autocorrelatie. ASHRAE G14 geeft hiervoor een formule met een
  `(1 + 2/n)`-term en een autocorrelatiecorrectie (secundaire bron; normtekst
  niet geraadpleegd).

## 5. Regels voor nieuwe berekeningen

1. Geef een `Value` met herkomst, betrouwbaarheid, en waar mogelijk band.
2. Hangt het af van een geleerd model, neem diens status over (de slechtste
   van alle bronnen geldt).
3. Rond pas af bij weergave, nooit voor een vervolgberekening.
4. Toon een getal niet nauwkeuriger dan de band rechtvaardigt.
5. Bij twijfel: `unknown` met reden. Een onbekende waarde is beter dan een
   verkeerde.
