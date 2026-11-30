# Veiligheid van de automatische regeling

## 1. Wat de regeling wel en niet doet

De regeling zet per ruimte het setpoint van een thermostaat
(`climate.set_temperature`) en kan warm water aan/uit zetten. Ze raakt
**geen** ketelinstellingen, maximale aanvoertemperatuur, vorstbeveiliging of
andere veiligheidsfuncties van de installatie. De thermostaat en ketel houden
hun eigen beveiligingen; de regeling kan die niet uitschakelen.

## 2. Basisregeling versus modelgestuurd

| Laag | Beslissing | Geleerd model nodig? | Terugval zonder model |
|---|---|---|---|
| Basis | Comfort in comfortblok, eco erbuiten, raam open → ondergrens, afwezig → ondergrens, zomer → ondergrens | nee | n.v.t. |
| Veiligheidsondergrens | Nooit onder max(eco, schimmelveilige temperatuur) | vochtmodel (R-14) | eco |
| Bovengrens | Nooit boven huismaximum en thermostaatgrens | nee | — |
| Modelgestuurd | Voorverwarmen, uitlopen, sensorcompensatie | opwarm-/afkoelsnelheid, τ | standaard voorverwarmtijd, geen uitlopen |
| Bescherming | "Radiator zonder effect": tijdelijk geen warmte vragen | nee (regel) | — |

Geleerde waarden worden alleen gebruikt als ze bekend zijn, met een
veiligheidsmarge per betrouwbaarheid (×1,1 / 1,25 / 1,5) en maxima (6 uur
voorverwarmen, 2 uur uitlopen). Onbekend ⇒ standaardwaarden, beslissing
gemarkeerd `learned = False`. De stookgrens-status uit dit audit raakt de
regeling alleen via het seizoen, met hysterese en de uitzondering "te koud in
de zomer" (ruimte > 1,5 °C te koud in comforttijd krijgt toch comfort).

## 3. Risicoanalyse

| Situatie | Huidig gedrag | Beoordeling |
|---|---|---|
| Comfortgrenzen | Clamp op [ondergrens, maximum], stapafronding | Afdoende |
| Handmatige bediening | Override-detectie op eigen context; pauze per ruimte; hervat-knop | Afdoende; gedrag na pauze-einde bij afwezigheid gedocumenteerd |
| Sensoruitval kamersensor | `trusted()` verwerpt bevroren/verouderde waarden; compensatie uit bij twijfel | Afdoende voor compensatie |
| Thermostaat onbeschikbaar | `_apply` doet niets als de entiteit ontbreekt | Geen melding na lange uitval (HO-A-043) |
| Onbetrouwbaar model | Standaardwaarden | Afdoende |
| Onjuiste voorspelling opwarmtijd | Te laat warm; marge ×1,5 bij lage betrouwbaarheid | Comfortrisico, geen veiligheidsrisico |
| Communicatiefout bij commando | Gelogd, niet herhaald; minimale interval en daglimiet blijven gelden | Kan setpoint achterlaten; **open** (HO-A-043) |
| Conflicterende automatiseringen | Herkend als handmatige wijziging ⇒ pauze | Afdoende; gebruiker moet conflict zelf oplossen |
| Herstart HA | Geen commando's tot eerste analyse (behalve raam/afwezig/zomer); status in opslag | Afdoende |
| Daglimiet wijzigingen | Na limiet geen commando's meer; melding | Afdoende; kan een ruimte op eco laten staan tot middernacht |
| Langdurige warmtevraag zonder effect | 6 uur geen warmte vragen; **sinds de audit nooit onder schimmelveilige temperatuur** (HO-A-040) | Opgelost |
| Warm water uit | Uit in venster en bij afwezigheid; vorige stand hersteld; handmatige aan gerespecteerd | **Open (HO-A-041)**: geen maximale uitduur; bij een voorraadvat legionellarisico na lange stilstand. Installateur nodig |
| Integratie verwijderd terwijl warm water uit staat | Stand blijft uit | **Open**: bij uitschakelen herstellen |

## 4. Eisen vóór 1.0

1. Maximale uitduur warm water, en alleen voor installaties zonder voorraadvat
   tenzij een installateur anders bevestigt.
2. Herstel van warm water en setpoints bij uitschakelen van de regeling of
   verwijderen van de integratie.
3. Repair-issue na herhaald falende commando's of een thermostaat die langer
   dan een uur onbeschikbaar is.
4. Foutinjectietests: thermostaat geeft fout, sensor bevriest, HA herstart
   midden in voorverwarmen, klok/zomertijd.
5. Langdurige stabiliteitstest (weken gesimuleerde tijd) op geheugen en
   logboekgroei.
