# Stookscore: methodiek

**De stookscore is een eigen beoordelingsmethode van Heating Optimizer.** Hij
is niet afgeleid van een norm en niet onafhankelijk wetenschappelijk
gevalideerd. Gewichten, drempels en hellingen zijn ontwerpkeuzes (HO-A-026).
Gebruik hem om je eigen huis over tijd te volgen, niet om huizen te
vergelijken.

## 1. Opbouw

| Onderdeel | Gewicht | Vraag | Deelscore |
|---|---|---|---|
| Verbruik | 40 | Gebruik ik meer gas dan nodig voor dit weer? | 100 − 150 · max(0, ondergrens − 1 − marge) |
| Mogelijke verspilling | 20 | Hoe vaak vroeg een ruimte warmte onder omstandigheden die op verspilling wijzen? | 100 − 300 · aandeel |
| Comfort | 25 | Haal ik de temperatuur die ik wil? | min(100 − 40·(afwijking − 0,2), 100 − 250·aandeel te koud) |
| Installatie | 15 | Pendelt de ketel? | 100 − 150 · (uren met pendelen / uren met warmtevraag), per uur beoordeeld (fase 1c) |

Totaal = 100 − Σ verloren punten, met verloren punten = gewicht/Σgewichten
bekend × (100 − deelscore). Classificatie: ≥ 80 "goed", 60-79 "redelijk",
< 60 "duidelijke verbeterpunten".

## 2. Poorten (sinds de audit)

1. **Verbruik telt alleen als het onderliggende model `validated` is.**
2. **Zonder gescoord verbruik geen totaalscore.** Oordeel "Nog in de
   leerfase"; de andere deelscores blijven zichtbaar.
3. **Alleen het onverklaarde deel van een afwijking kost punten**: de
   ondergrens van de band boven 1 + marge.
4. **Installatie** wordt per uur met warmtevraag beoordeeld; warm water en
   een losse korte beurt tellen niet (fase 1c).
5. **Meestoken telt niet als verspilling**, het wordt apart getoond.

## 3. Gevoeligheidsanalyse

Uitgangspunt (fictief, rond het praktijkvoorbeeld, alle onderdelen gescoord,
verbruik als gevalideerd behandeld): verhouding 1,42 met marge 15 %,
verspilling 26 %, comfortafwijking 0,6 K, installatiedeelscore 75. Score 60.
Berekend op 0.17.5; de installatieformule is sindsdien vervangen (fase 1c) en
de comfortafwijking telt nu alleen te koud. De orde van grootte blijft gelden.

| Verandering | Score | Δ |
|---|---|---|
| Verhouding −0,10 (bijv. stookgrens 1 K hoger) | 66 | +6 |
| Verhouding +0,10 | 54 | −6 |
| Rendement 0,85 i.p.v. 0,90 (verhouding 1,34) | 64 | +4 |
| Rendement 0,95 (verhouding 1,50) | 55 | −5 |
| Verspilling 20 % | 64 | +4 |
| Verspilling 32 % | 57 | −3 |
| Comfortafwijking 0,4 K | 62 | +2 |
| Comfortafwijking 0,8 K | 58 | −2 |
| Comfortsensor valt uit (onderdeel weg) | 53 | **−7** |
| Ketelmeting valt uit | 58 | −2 |
| Bewoner kiest 1 K warmer (≈ +10 % verhouding bij ~10 K·dag/dag) | ≈ 54 | −6 |

Lessen:
- **Sensoruitval verandert de score** door herweging (HO-A-024). Voorstel:
  een ontbrekend onderdeel niet herwegen maar de totaalscore als "onvolledig"
  tonen.
- **Comfortkeuze telt als meerverbruik.** Een warmere woonkamer is een
  legitieme keuze; de fysische referentie gaat uit van de warmte die het huis
  bij *een* binnentemperatuur nodig heeft. Voorstel: de referentie corrigeren
  met de gemeten gemiddelde binnentemperatuur (wat de energiesignatuur al
  doet, HO-A-002).
- **Rendement en stookgrens** hebben elk ±4-6 punten invloed: groter dan veel
  gedragsverbeteringen. Zonder validatie geen oordeel is daarom terecht.
- Kleine meetafwijkingen (±0,1 K comfort, ±2 % verspilling) bewegen de score
  ≤ 1-2 punten. Geen disproportionele sprongen gevonden, behalve bij uitval.

## 4. Dubbele bestraffing

- Open raam: telt in verspilling; adviezen geven geen punten. Geen dubbeltelling.
- Te warme kamer door hoger setpoint: kost in verbruik (meer gas); comfort
  bestraft alleen afwijking van het eigen setpoint. Geen dubbeltelling.
- Radiator zonder effect: telt in verspilling; de te koude kamer kan óók in
  comfort tellen. **Mogelijke dubbele bestraffing** van één defect (open,
  laag; gewenst gedrag ter discussie).

## 5. Twee vergelijkingen naast elkaar

| | Score-verbruik (R-05) | KPI-tegel (R-03) |
|---|---|---|
| Gas | zonder basislast (warm water, koken) | al het gas |
| Graaddagen | daggemiddelde (eigen-huismodel) of uurwaarden (fysica) | uurwaarden |
| Referentie | fysica of model eigen huis | eerdere weken, ruwe verhouding |
| Praktijk | 0,33 tegen 0,23 | 0,35 tegen 0,31 |

Beide zijn juist berekend voor wat ze meten, maar laten geen verschillende
getallen als "hetzelfde" ogen: de tegel heet sinds de audit "Gas per
graaddag" en noemt dat warm water erin zit.

## 6. Taal per bewijskracht

| Bewijs | Formulering |
|---|---|
| Feitelijke meting | "Je gebruikte deze week 0,35 m³ per graaddag." |
| Statistische afwijking, model gevalideerd | "Je verbruik ligt X % boven de referentie (waarschijnlijk A-B %)." |
| Afwijking, model voorlopig | "… Voorlopig: dit telt niet mee in een oordeel." |
| Mogelijke oorzaak | "Dat kan komen door …" |
| Aantoonbaar probleem | Alleen met directe meting (bijv. geen temperatuurstijging bij 3 uur volle warmtevraag) |
| Nooit zonder energiemeting | "Je lekt warmte en geld weg", "verspild" |
