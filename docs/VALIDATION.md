# Validatie

Hoe Heating Optimizer zijn eigen modellen controleert, en wanneer een model
goed genoeg is om iets te sturen.

## Twee niveaus

| Niveau | Mag | Voorwaarden (stookgrensmodel) |
|---|---|---|
| **Informatief** | getoond worden als schatting, met bandbreedte en voorspelfout | model bekend: ≥ 14 dagen, warme én koude dagen, helling > 0, robuuste R² ≥ 0,6 |
| **Regelwaardig** | de zomerstand sturen | daarbovenop: voorspelfout op nieuwe dagen ≤ 25 %, band ≤ 2 °C, betrouwbaarheid minimaal "middel", geen structurele verandering in de laatste 21 dagen |

Een informatief model stuurt niets: de zomerstand gebruikt dan de vaste
grens (zomer boven 16,5 °C, stookseizoen onder 14,5 °C, 72-uurs gemiddelde).
Comfortbewaking in de zomerstand werkt altijd. Geen veiligheidsfunctie hangt
van een model af (zie `CONTROL_SAFETY.md`).

## Voorspelfout op onbekende dagen

Leren op de eerste 75 % van de dagen, voorspellen op de laatste 25 %
(chronologisch). De dagindeling (A/B/C/D/H) van de testdagen gebruikt alleen
wat uit de trainingsdagen is geleerd. Getoond: gemiddelde fout in m³ per dag
en als percentage van het verbruik.

Een hoge fout heeft meestal één van drie oorzaken:
1. **Gedragsverandering**: de verwarming ging in stappen aan, er werden
   ruimtes bijgezet, schema's veranderden.
2. **Extrapolatie**: geleerd op najaarsdagen, getest op vorstdagen; bij
   vorst en wind verliest een huis meer dan een rechte lijn voorspelt.
3. **Storing of uitzondering**: een vastzittende klep, een andere warmtebron.

## Structurele veranderingen

Voor elke mogelijke breukdatum met minstens 7 stookdagen en 10 graaddagen
aan beide kanten: één helling tegen twee hellingen (voor/na), met dezelfde
stookgrens en basis. De beste breuk telt als de verbetering duidelijk is
(F ≥ 15) en de hellingen minstens 25 % verschillen. De datum is de eerste
stookdag na de verandering: op warme dagen is een verandering in stookgedrag
niet te zien.

Oorzaak, voor zover meetbaar:
- **meer of minder uren warmtevraag per dag** in dezelfde richting (≥ 25 %
  verschil) → schema's, ruimtes, inschakelen in stappen;
- anders **onverklaard**: gedrag, temperaturen, isolatie, installatie of een
  andere warmtebron; de metingen kunnen dat niet scheiden.

Een structurele verandering wordt nooit vanzelf als besparing of
verspilling geteld:
- het verbruiksonderdeel van de stookscore vervalt (reden "structural_change")
  zolang de vergelijking over de verandering heen zou gaan;
- de besparingsberekening geeft "geen besparing te concluderen".

**Opnieuw leren**: zodra er 21 dagen na de verandering zijn, adviseert de
integratie een nieuwe referentie (Details → Referentiemodel). Dat gebeurt
niet automatisch: de bewoner bepaalt of de verandering blijvend is.

## Referentiemodellen

Elk referentiemodel krijgt een ID en wordt bewaard met: aanmaakdatum,
periode, stookgrens met band, basisverbruik, helling, robuuste R², typische
dagafwijking (rmse), voorspelfout, betrouwbaarheid, warmtevraaguren per dag,
of de regeling aan stond, en de minimale comforttemperatuur. Een vervangen
model blijft bewaard met datum en reden. Alleen een model dat nieuwe dagen
binnen 35 % voorspelt, wordt automatisch vastgelegd.

## Besparing

| Getal | Soort |
|---|---|
| Werkelijk verbruikt | gemeten |
| Verwacht volgens de referentie (bij het werkelijke weer) | berekend |
| Geschatte gerealiseerde besparing, met marge ± 1,96 × rmse × √dagen | geschat |
| Voorspelde extra besparing (adviezen) | geschat |

De marge neemt onafhankelijke dagfouten aan; opeenvolgende dagen lijken op
elkaar, dus de echte onzekerheid is groter. Geen besparingsclaim als de
comforturen vaker te koud waren (> 5 %), bij een structurele verandering, of
als het verschil binnen de marge valt.

## Wat nog in de praktijk moet blijken

- Of de drempels (25 % / 35 % voorspelfout, F ≥ 15, 21 dagen) in echte
  woningen de juiste kant op uitvallen: dat zijn ontwerpkeuzes.
- Hoe groot de echte marge van de besparing is bij autocorrelatie.
- Of de dagindeling met alleen warmtevraag genoeg is, of dat
  binnentemperaturen en schema's per dag nodig zijn.
