# Onderzoeksprotocol praktijkvalidatie

**Niet starten zonder schriftelijke toestemming van iedere deelnemer.** Deze
audit heeft alleen de installatie van de eigenaar gelezen (alleen-lezen) en
niets gewijzigd.

## 1. Vragen

1. Valideert de stookgrens binnen één stookseizoen, en hoe vaak is hij
   `provisional` door extrapolatie in de herfst?
2. Komt de verhouding gas/fysische referentie dichter bij 1 als de referentie
   op de energiesignatuur rust in plaats van op graaddagen boven de stookgrens
   (HO-A-002)?
3. Hoe goed voorspelt het knikpuntmodel bij verschillende installaties
   (combiketel, hybride, warmtepomp, stadsverwarming)?
4. Hoe vaak geeft de verspillingsanalyse een signaal dat bij navraag geen
   verspilling blijkt (luchten, bewuste keuze)?
5. Hoe stabiel is de score week op week zonder gedragswijziging?

## 2. Deelnemers en installaties

Minimaal 10 woningen, gespreid over: bouwjaar (voor 1975, 1975-2000, na
2000), type (appartement, rijwoning, vrijstaand), installatie (HR-combiketel
met en zonder OpenTherm, hybride, warmtepomp), met en zonder opgegeven
warmteverlies uit een energieadvies.

## 3. Gegevens

Uurstatistiek gas/elektra, buitentemperatuur, ruimtetemperaturen,
setpoints, warmtevraag, raamcontacten; ketelvermogen waar mogelijk. Plus
een korte vragenlijst per week (afwezigheid, bezoek, open haard, ziekte,
gewijzigde comforttemperatuur). Geanonimiseerd: geen adres, geen namen,
datums verschoven per woning; alleen geaggregeerde resultaten in de
repository.

## 4. Analyse

- Stookgrens: validatie per maand, NMBE en CV(RMSE), aandeel `validated`.
- Blok-kruisvalidatie (weken als blokken) naast de huidige 75/25-splitsing.
- Bandbreedte: blok-bootstrap versus profiellikelihood; dekking schatten
  door weken weg te laten.
- Referentievergelijking (vraag 2) per woning met en zonder opgegeven UA.
- Verspillingssignalen: steekproef van 20 signalen per woning nalopen met
  de bewoner.

## 5. Ethiek en privacy

Toestemming vooraf, recht op terugtrekken, data alleen voor dit doel, na
afloop verwijderen. Geen wijzigingen aan installaties door de onderzoekers;
de regeling blijft in de stand die de bewoner kiest.

## 6. Afbreekcriteria

Elke melding van comfort- of vochtproblemen die met de regeling samenhangt:
regeling van die woning op "schaduw", incident registreren
(`RELEASE_CHECKLIST.md` §3).
