# Risicoregister

Kans en impact: L/M/H. Bevindingen met code-oorzaak staan ook in het
auditregister (`ENGINEERING_AUDIT.md`).

| ID | Risico | Kans | Impact | Maatregel | Eigenaar | Status |
|---|---|---|---|---|---|---|
| R-01 | Gebruiker trekt verkeerde conclusie uit de stookscore (bijv. thermostaat lager terwijl huis in orde is) | M | M | Statuspoort, band, taal per bewijskracht, "Hoe is dit berekend?" | Ontwikkelaar | Verminderd |
| R-02 | Fysische referentie structureel te laag (HO-A-002) | H | M | Beslissing methode; energiesignatuur als referentie | Ontwikkelaar + bouwfysicus | Open |
| R-03 | Schijnprecisie stookgrens (HO-A-005) | H | L | Band tonen; blok-bootstrap | Ontwikkelaar + statisticus | Open |
| R-04 | Comfort- of vochtschade door regeling | L | H | Ondergrens schimmelveilig, ook bij "geen effect" (HO-A-040) | Ontwikkelaar | Verminderd |
| R-05 | Legionella na lang uitgeschakeld warm water bij voorraadvat (HO-A-041) | L-M | H | Max. uitduur, installatietype vastleggen | Ontwikkelaar + installateur | Open |
| R-06 | Thermostaat blijft op verkeerd setpoint na mislukte commando's (HO-A-043) | M | M | Repair-issue, herhaalpoging | Ontwikkelaar | Open |
| R-07 | Besparingsclaim te stellig (HO-A-050/051) | M | M | Bredere band, bevroren baseline, taal | Ontwikkelaar | Open |
| R-08 | Historische resultaten niet reproduceerbaar na update (HO-A-060) | H | M | Model- en configversie opslaan | Ontwikkelaar | Open |
| R-09 | Privacy: dagelijks gasverbruik en aanwezigheid in diagnostiek/export | M | M | Review `diagnostics.py`, export; geen ruwe data in issues | Ontwikkelaar | Niet beoordeeld |
| R-10 | Supply chain CI (HO-A-071) | L | M | Acties vastpinnen | Ontwikkelaar | Open |
| R-11 | Websocket-invoer niet gevalideerd | ? | ? | Beveiligingsreview (HO-A-072) | Extern | Niet beoordeeld |
| R-12 | Gebruiker voert rendement op onderwaarde in ("107 %") | M | M | Invoerhulp, grens (HO-A-055) | Ontwikkelaar | Open |
| R-13 | Product wordt gepresenteerd als vervanging voor energielabel of keuring | L | H | Expliciete afbakening in README en UI | Eigenaar | Open |
| R-14 | Dashboard faalt in een HA-versie zonder dat tests het zien (HO-A-070) | M | M | Browsertests | Ontwikkelaar | Open |
| R-15 | Onterecht pendeloordeel door brandergrens in de pompband (HO-A-081) | H | M | Hysterese, betrouwbaarheid, gascheck, typeplaatje; geen oordeel bij laag | Ontwikkelaar | Verminderd |
| R-16 | Gebruiker leest "mogelijk warm water" als zeker | M | L | Aparte klasse en tekst "water bewijst geen warm water" | Ontwikkelaar | Verminderd |
| R-17 | Gebruiker past op basis van de ketelpagina zelf ketelparameters aan | L | H | Tekst: alleen een erkend installateur; integratie wijzigt geen ketelinstellingen | Eigenaar | Open |
| R-18 | Voorgestelde drempel past niet bij een andere ketel of stekker | M | L | Alleen voorstel, nooit automatisch; gascheck laat zien of het klopt | Ontwikkelaar | Verminderd |
