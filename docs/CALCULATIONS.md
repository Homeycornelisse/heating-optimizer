# Berekeningen

Dit document beschrijft elke berekening in `heating_core`, met de aannames
erachter. Elke waarde draagt een **herkomst** (`provenance`) en een
**betrouwbaarheid** (`confidence`):

| Herkomst | Betekenis | Voorbeeld |
|---|---|---|
| `measured` | Rechtstreeks van een meter of sensor | Gasverbruik vandaag |
| `calculated` | Deterministisch afgeleid van metingen | Opwarmsnelheid |
| `estimated` | Hangt af van een model, aanname of vuistregel | Tijdconstante, verwarmingsgas |
| `configured` | Door de gebruiker opgegeven | Bekend warmteverlies uit energieadvies |

`confidence` is `high`, `medium`, `low` of `insufficient`. Bij `insufficient`
is de waarde altijd leeg (`unknown` in Home Assistant) en staat de reden in
het attribuut `note`. Er wordt nooit een ontbrekende meting ingevuld.

Geleerde modellen dragen daarnaast een **status** (`models/status.py`,
uitgewerkt in `UNCERTAINTY_MODEL.md`): `collecting`, `learning`,
`provisional`, `validated`, `invalid` en enkele andere. Alleen een
`validated` model mag een oordeel dragen. Het register van alle
berekeningen staat in `CALCULATION_REGISTER.md`; de auditbevindingen
(HO-A-…) in `ENGINEERING_AUDIT.md` en `OPEN_AUDIT_FINDINGS.md`.

## 1. Datavalidatie (`validation/quality.py`)

**Eenheden.** Alles wordt omgerekend naar °C, kWh, m³ en W. °F, K, Wh, MWh,
GJ, MJ, L, ft³, CCF en kW worden herkend. Bij langetermijnstatistieken laat
de integratie de recorder zelf omrekenen.

**Buiten bereik.** Kamertemperaturen buiten −10…45 °C worden `unavailable`.

**Gaten.** Een periode zonder geldige waarde van meer dan 6 uur, of met
`unavailable`/`unknown`, wordt gemeld en uitgesloten. Home Assistant slaat
alleen *wijzigingen* op, dus een stabiele temperatuur zonder nieuwe rij is
geen gat. Daarom is de drempel ruim.

**Bevroren waarde (flatline).** Een exact gelijke waarde gedurende ≥ 12 uur
en ≥ 3 metingen, of ≥ 12 uurgemiddelden, wordt gemeld en uitgesloten. Bijvoorbeeld
een sensor die dagenlang exact dezelfde waarde rapporteert.

**Onwaarschijnlijke sprong.** Twee opeenvolgende metingen met een verschil
van ≥ 1 °C en een snelheid boven `max_plausible_rate` (standaard 4 °C/u).
Een kamer met lucht, muren en meubels warmt met normale verwarming niet
enkele graden in een paar minuten op. Na lange stilte telt de verstreken tijd
mee, zodat een trage, ongemeten stijging geen sprong is.

**Luchtvochtigheidscontrole.** Als er een vochtsensor is, wordt de
verwachte relatieve vochtigheid na opwarming berekend bij gelijke absolute
vochtigheid (Magnus-formule):

    e_s(T) = 6,112 · exp(17,62·T / (243,12 + T))   [hPa]
    RH_verwacht = RH_voor · e_s(T_voor) / e_s(T_na)

Ligt de werkelijke RH meer dan 3 procentpunt boven de verwachting, dan is de
lucht niet echt opgewarmd: de sensor meet waarschijnlijk de radiator.
Voorbeeld: 14,6 → 18,0 °C met RH 37,3 → 35,0 %. Bij echte opwarming was
ongeveer 30,0 % verwacht. Conclusie: de sensor wordt beïnvloed door de
warmtebron.

**Tellerstanden.** Verbruik = verschil tussen opeenvolgende standen. Daalt
de stand naar minder dan 50 % van de vorige, dan is het een reset en telt de
nieuwe stand als verbruik. Een kleinere daling is een glitch: de meting wordt
genegeerd en de vorige (hogere) stand blijft referentie, zodat er geen
spookverbruik ontstaat bij herstel.

**Datakwaliteitsscore** = 100 × dekking − 25 per fout − 10 per waarschuwing,
begrensd op 0…100.

## 2. Segmenten (`thermal/segments.py`)

**Opwarmsegment.** De doeltemperatuur wordt verhoogd naar `S` (≥ 0,5 °C
hoger dan ervoor) terwijl de kamer ≥ 1 °C onder `S` zit. Het segment eindigt
bij `T ≥ S − 0,2` (bereikt), bij een nieuwe wijziging van de doeltemperatuur
(onderbroken) of na 8 uur (niet bereikt).

- Opwarmsnelheid = (T_eind − T_start) / duur  [°C/u]
- Opwarmtijd = duur tot bereikt [min]
- Hersteltijd per graad = opwarmtijd / (S − T_start) [min/°C]
- Doorschieting = max(T) in de 2 uur na bereiken − S (≥ 0)

Een segment dat overlapt met uitgesloten data krijgt `reliable = false` en
telt niet mee in de mediaan.

**Afkoelsegment (vrije afkoeling).** De doeltemperatuur daalt (of de
thermostaat gaat uit) naar ≥ 1 °C onder de kamertemperatuur. Het segment
loopt tot de volgende wijziging, tot er warmtevraag is, of tot de kamer
binnen 0,3 °C van de verlaagde doeltemperatuur komt. Minimaal 2 uur en
6 metingen.

- Afkoelsnelheid = (T_start − T na 3 uur) / 3 uur [°C/u]

**Verwarmingsuren per dag** = tijd met warmtevraag (`hvac_action = heating`
of een warmtevraagsensor > 0) gedeeld door het aantal dagen. Dit is *tijd*,
geen energie. Een thermostaatpercentage wordt nooit als vermogen gebruikt.

## 3. RC-model (`thermal/rc_model.py`)

Eerste-orde model (1R1C) zonder eigen verwarming:

    T(t) = Te + (T0 − Te) · exp(−t / τ)

- τ = R·C, de thermische tijdconstante in uren.
- Te = evenwichtstemperatuur. Alleen bij een ruimte die uitsluitend met
  buiten warmte uitwisselt is Te gelijk aan de buitentemperatuur.

**Fit.** Rasterzoektocht over 240 log-verdeelde waarden van τ tussen 0,5 en
300 uur. Voor elke τ is het model lineair in Te en A = T0 − Te, opgelost met
kleinste kwadraten. A moet positief zijn (afkoeling). Valt de beste τ op de
rand van het raster, of ligt Te meer dan 2 K onder de buitentemperatuur,
dan is Te niet identificeerbaar en wordt opnieuw gefit met Te = gemiddelde
buitentemperatuur (`equilibrium_fixed_to_outdoor`).

**Tijdconstante** = mediaan van τ over fits met R² ≥ 0,8 die niet op de rand
liggen. Betrouwbaarheid naar aantal segmenten (≥ 5 hoog, ≥ 2 middel, 1 laag),
en één stap lager als de gemiddelde R² < 0,9.

**Warmte uit rest van woning** = Te − gemiddelde buitentemperatuur over het
segment, alleen voor vrij gefitte Te. Een grote waarde betekent dat
aangrenzende verwarmde ruimtes, de grond of interne bronnen de kamer warm
houden.

Voorbeeld (synthetisch scenario uit de tests): T0 = 18,4 °C, τ = 3,5 u,
Te = 14,0 °C bij ongeveer −1 °C buiten. De kamer koelt snel af, maar stopt
rond 14 °C: ongeveer 15 K boven buiten.

**Tijd tot een temperatuur** (voor fase 3, voorverwarmen):

    t = τ · ln((T_start − Te) / (T_doel − Te))

## 4. Warmteverliescoëfficiënt

### Per ruimte (alleen bij gemeten elektrische verwarming)

    UA = gemiddeld vermogen / gemiddelde (T_binnen − T_buiten)   [W/K]

Voorwaarden: ≥ 3 dagen, ≥ 80 % dekking van vermogen en temperatuur,
gemiddeld ΔT ≥ 8 K. Aanname: de gemeten verwarmer is de enige warmtebron.
Band ±25 %. Bij cv-verwarming is de warmte-input per ruimte onbekend. Dan
wordt **geen** W/K gegeven: τ zegt alleen iets over R·C samen.

### Woning (energiesignatuur)

Per dag `d`:

    Q_d = η · h · V_verwarming,d       [kWh warmte]
    Q_d = a + b · ΔT_d

met `h` = 9,769 kWh/m³ (bovenwaarde Gronings-kwaliteit aardgas, 35,17 MJ/m³),
`η` het ingestelde rendement en ΔT_d het daggemiddelde van de geconfigureerde
kamers min buiten. UA = b / 24 · 1000 [W/K]. Het intercept `a` vangt zon en
interne warmte. Voorwaarden: ≥ 10 volledige dagen, ΔT-spreiding ≥ 4 K,
R² ≥ 0,5. Band = 1,96 × standaardfout van de helling.

Let op: de binnentemperatuur is het gemiddelde van de *geconfigureerde*
kamers. Zijn er weinig kamers geconfigureerd, dan is UA minder representatief.

## 5. Energie en kosten (`pricing/energy.py`)

Drie grootheden blijven gescheiden: **eindenergie** (m³, kWh op de meter),
**nuttige warmte** (kWh_th) en **kosten**.

| Warmtebron | Kosten per kWh warmte |
|---|---|
| Gasketel, hybride (gasdeel) | p_gas / (h · η) |
| Elektrisch (convector, infrarood, vloer) | p_el / 1 |
| Warmtepomp, airco | p_el / COP |

Standaardrendementen (overschrijfbaar): HR-ketel 0,90; warmtepomp SCOP 3,5;
airco 3,0; elektrisch 1,0.

**Omslagpunt COP**: een warmtepomp of airco is goedkoper dan de ketel als

    COP > p_el · h · η / p_gas

Voorbeeld (p_gas = 1,25 €/m³, p_el = 0,30 €/kWh, η = 0,9): COP > 2,11.

**Dynamische tarieven.** Bij een prijsentiteit wordt per uur de prijs aan het
begin van dat uur gebruikt (uit langetermijnstatistieken en recente
historie). Uren zonder prijs worden geteld en verlagen de betrouwbaarheid.

### Gas splitsen: verwarming versus overig

1. Uren zonder warmtevraag in alle geconfigureerde kamers tellen als
   *niet-verwarming* (warm water, koken).
2. De mediaan van het gasverbruik in die uren is de basislast per uur.
3. Verwarmingsgas = Σ over uren mét warmtevraag van max(0, gas − basislast).

Band: van "basislast dubbel afgetrokken" (laag) tot "al het gas in
verwarmingsuren" (hoog). Betrouwbaarheid laag bij < 48 basisuren, en laag
als de warmtevraag voor < 80 % van de maand bekend is.

Bekende fout: warmtevraag in kamers die *niet* zijn geconfigureerd, zie je
niet. Configureer daarom alle verwarmde kamers. Gasverbruik wordt nooit aan
één kamer toegeschreven.

### Seizoensschatting

    kosten ≈ UA · 24/1000 · graaddagen · kosten per kWh warmte

Standaard 2900 graaddagen (Nederland, basis 18 °C, instelbaar). Gratis
warmte (intercept) wordt genegeerd, dus dit is een bovengrens.

## 6. Effect van ventilatie

Per vrije afkoelperiode wordt het warmteverlies genormaliseerd voor het
temperatuurverschil met buiten:

    k = afkoelsnelheid / (T_start − T_buiten)   [1/u]

De ventilatiestand wordt omgezet naar een getal (ventilator: percentage of
0/100; keuzelijst: positie in de lijst; schakelaar: 0/1; anders de numerieke
waarde) en tijdgewogen gemiddeld over de periode. Periodes boven het midden
tussen de laagste en hoogste stand tellen als "hoog".

    effect = gemiddelde k(hoog) / gemiddelde k(laag) − 1   [%]

Betrouwbaarheid is maximaal "middel" (≥ 3 periodes per groep), want deuren,
zon en buurkamers beïnvloeden k ook.

## 7. Luchtvochtigheid

Luchtvochtigheid verandert de opwarm- of afkoelsnelheid nauwelijks: lucht is
een fractie van de warmtecapaciteit van een kamer (muren, vloer, meubels).
Het verschil in soortelijke warmte tussen 35 % en 60 % vochtigheid is
minder dan 1 % van de lucht, dus minder dan 0,01 % van de kamer. Daarom
wordt vocht gebruikt voor comfort en schimmelrisico.

**Comfort.** Tijdgewogen aandeel met relatieve vochtigheid 40–60 %
(gemeten). Minimaal 24 uur data.

**Oppervlak.** Dampspanning `e = RH/100 · e_s(T_lucht)` (Magnus). Het koudste
oppervlak (raamkozijn, hoek buitenmuur):

    T_opp = T_buiten + f · (T_binnen − T_buiten)
    RH_opp = 100 · e / e_s(T_opp)

Temperatuurfactor `f` uit het isolatieniveau: slecht 0,5, matig 0,6, goed 0,7,
zeer goed 0,8, onbekend 0,6. Het Bouwbesluit vraagt f ≥ 0,65 voor
nieuwbouw. Alleen momenten met ≥ 3 °C verschil tussen binnen en buiten tellen.

**Schimmelrisico** = uren met RH_opp ≥ 80 % per dag koud weer (geschat).

**Laagste veilige kamertemperatuur.** Met de 75e percentiel van de
dampspanning (vochtige momenten) en de 10e percentiel van de
buitentemperatuur (koude nacht): de oppervlaktetemperatuur moet minstens
`T_s` zijn waar `e_s(T_s) = e / 0,8`, dus

    T_binnen,min = T_buiten + (T_s − T_buiten) / f

Komt dit boven 21 °C, dan is de lucht te vochtig om met stoken op te lossen
en adviseert Heating Optimizer de vochtigheid te verlagen.

## 8. Automatische regeling

Per ruimte, elke minuut en bij een wijziging van schema, raam of thermostaat.

**Waarop geregeld wordt.** Het gemiddelde van alle betrouwbare metingen in de
ruimte: de eigen thermostaat, andere thermostaten in hetzelfde gebied, de
kamersensor en extra temperatuursensoren. Een sensor zonder wijziging in 6 uur,
of die de analyse als vastgelopen ziet, telt niet mee. Is er maar één meting,
of staat "gemiddelde" uit, dan alleen de eigen thermostaat.
De opdracht aan de thermostaat is dan `doel + (thermostaat − gemiddelde)`,
dus de helft van het verschil tussen beide sensoren (begrensd op de maximale
sensorcompensatie).

**Comforttijd.** De bron is, in deze volgorde: twee tijd-entiteiten
(bijvoorbeeld bedtijd en opstaantijd), het eigen weekschema uit het paneel,
een Schema-helper van Home Assistant. Geeft een bron geen bruikbaar antwoord,
dan geldt de volgende. Een weekschema bestaat uit blokken per dag (maandag =
0). Een blok waarvan het einde niet na het begin ligt (22:00–07:00) loopt
door in de volgende dag. Aansluitende blokken worden samengevoegd, ook over
middernacht, zodat er geen onnodige wissel ontstaat. Tijden zijn lokale
tijd, dus een blok 01:00–09:00 eindigt ook op de dag van de zomertijd om
09:00.

    ondergrens = max(eco, laagste veilige temperatuur), maar nooit boven comfort
                 (de veilige temperatuur alleen als ≤ 21 °C en betrouwbaarheid ≥ middel)
    comfort    = tussen ondergrens en maximum

1. Thermostaat onbereikbaar of schema onbekend → niets doen.
2. Raam open → ondergrens. Iedereen weg → ondergrens.
2a. Aanwezigheid (per ruimte, standaard uit). Een bewegingsmelder gaat bij
   elke beweging een minuut of twee aan. Daarom telt een verblijf als
   *aanwezig* zodra er detecties zijn verspreid over minstens "Aanwezig na"
   minuten (eerste tot laatste detectie), en als *afwezig* na "Afwezig na"
   minuten zonder detectie. Daartussen is het "nog niet zeker" en doen beide
   regels niets. Binnen een comfortblok en afwezig → ondergrens ("absent").
   Buiten een comfortblok en aanwezig → comfort ("presence").
3. In een comfortblok → comfort, behalve in de laatste *uitlooptijd*:
   `uitlooptijd = toegestane daling / afkoelsnelheid` (alleen bij
   betrouwbaarheid middel of hoog, maximaal 2 uur) → ondergrens.
4. Buiten een comfortblok → ondergrens, behalve in de *voorverwarmtijd*
   vóór het volgende blok:
   `voorverwarmtijd = (comfort − huidige temperatuur) × hersteltijd per graad × marge`
   met marge 1,1 (hoog), 1,25 (middel) of 1,5 (laag), maximaal 6 uur. Zonder
   geleerde hersteltijd geldt de ingestelde standaard voorverwarmtijd.

Elk setpoint wordt afgerond op de stapgrootte van de thermostaat.

**Compensatie met kamersensor.** Met een losse kamersensor is de beslissing
hierboven een *kamerdoel*. Naar de thermostaat gaat:

    opdracht = kamerdoel + begrensd(meting thermostaat − meting kamer, ±max)

binnen de eigen grenzen van de thermostaat (`min_temp`, `max_temp`).
Voorbeeld: kamerdoel 18 °C, kamer 16,5 °C, radiatorknop 19 °C → opdracht
20,5 °C. Met de verwarming uit en een knop die de koude raamlucht meet
(16,1 tegen 19,2 °C) wordt het eco-doel 16 °C juist 13 °C. Geen compensatie
bij open raam, zonder meting, of als de kamersensor ≥ 6 uur niet veranderde.
Een nieuwe opdracht alleen als die ≥ 1 °C afwijkt van wat de thermostaat al
heeft, of als het kamerdoel of de reden verandert.

## 9. Gemeten besparing

Basis: alle volledige dagen vóór de dag waarop de regeling voor het eerst
op Actief ging, met meer dan 2 graaddagen. Per dag:

    gas_d = a + b · graaddagen_d      (graaddagen = Σ max(0, 18 − T_buiten,uur) / 24)

Voor elke dag daarna voorspelt de basis het verbruik bij dat weer.
Besparing = Σ voorspeld − Σ werkelijk; percentage ten opzichte van
voorspeld. Band: ±1,96 × standaardafwijking van de residuen × √dagen.
Voorwaarden: ≥ 10 basisdagen, ≥ 7 dagen met regeling, R² ≥ 0,5.
Betrouwbaarheid "middel" bij ≥ 20 basisdagen, ≥ 14 dagen erna en R² ≥ 0,7,
anders "laag". Andere veranderingen in huis tellen mee in het resultaat.

## 10. Stookoordeel, seizoen en kosten van warmte (`analytics/assessment.py`)

**Seizoen.** Boven een gemiddelde buitentemperatuur van ongeveer 16 °C houdt
een gemiddeld huis zichzelf warm met zon, mensen en apparaten (dat is ook de
basis van graaddagen). Gebruikt wordt het gemiddelde over 72 uur. Boven
16,5 °C wordt het zomer, onder 14,5 °C stookseizoen; daartussen blijft de
vorige stand (hysterese), zodat één warme dag de verwarming niet uitzet.
Zonder buitentemperatuur blijft het stookseizoen.

**Verbruik per graaddag.** Gas per dag gedeeld door graaddagen corrigeert
voor het weer. Dagen met minder dan 1 graaddag tellen niet mee (dan
overheerst warm water). De afgelopen 7 dagen (minstens 4 dagen en 10
graaddagen) worden vergeleken met alle eerdere dagen (minstens 10).

**Kosten van warmte nu.** Warmteverlies is evenredig met het verschil
binnen-buiten: `P = UA × (20 − T_buiten)`. Met UA = 68,5 W/K en 5 °C buiten
is dat ongeveer 1 kW; bij 0,144 € per kWh warmte ongeveer € 0,15 per uur.
Eén graad lager scheelt `UA × 24 × 30 / 1000 × prijs` per maand.

**Score.** Komt sinds 0.16.0 alleen uit metingen; zie sectie 15. 80 of
hoger is "slim", 60 tot 80 "redelijk", daaronder "hier lekt geld weg".

**Seizoen** gebruikt sinds 0.15.0 de geleerde stookgrens (sectie 14) als die
bekend is.

Het referentiegetal "gemiddeld Nederlands huishouden rond 1.100 m³ per jaar,
inclusief warm water en koken" is alleen een indicatie op het scherm.

## 11. Radiator zonder effect en radiator zonder thermostaatkop

**Radiator geeft geen warmte.** Een werkende radiator warmt een kamer die
duidelijk onder het doel zit binnen ongeveer een uur. Een periode met
warmtevraag van ≥ 3 uur, waarin de kamer steeds ≥ 0,5 °C onder het doel
blijft en < 0,3 °C stijgt, betekent dat er geen warm water aankomt. Live:
bij ≥ 90 % warmtevraag (of "verwarmen" zonder percentage) gedurende 3 uur
zonder 0,3 °C stijging krijgt de thermostaat 6 uur een doel net onder de
kamertemperatuur.

**Radiator zonder thermostaatkop.** Telt per uur waarin een andere ruimte
warmte vroeg en deze niet: is deze ruimte > 1 °C boven het eigen doel, dan
en koelt deze ruimte in dat uur niet af, dan is dat een uur "meegewarmd". Een ruimte
die na de avond langzaam afkoelt telt dus niet mee. Advies vanaf gemiddeld 1 uur per dag. Per
meegewarmd uur wordt ook geteld welke andere ruimtes toen warmte vroegen;
het advies noemt de top 3 ("wie stookte er").

**Meestook-bescherming (live).** Is een ruimte met radiator zonder
thermostaatkop meer dan 1 °C boven het eigen doel, dan zet de regeling het
doel van de andere ruimtes hooguit 0,5 °C boven hun huidige temperatuur
(nooit onder hun eco/vloer). Bij een modulerende (OpenTherm) ketel geeft
een klein verschil koeler aanvoerwater, waardoor de open radiator minder
afgeeft. Opwarmen duurt dan wat langer.

**Kleinere sprongen.** Per ruimte "maximaal omlaag": de vloer buiten
comforttijd is minstens comfort min dit getal (0 = geen grens).

## 12. Ketel (`analytics/boiler.py`)

Uit een stroommeting: alles boven de grens (standaard 20 W) is "draait",
een optionele tweede grens scheidt pomp en brander. Per periode: branduren,
starts, korte beurten (< 10 min). Pendelen: ≥ 6 starts, meer dan de helft
kort, en ≥ 4 starts per branduur. Draaien zonder warmtevraag: de looptijd
die niet samenvalt met een periode waarin een ruimte warmte vroeg.
Condenseren: retour < 55 °C; daarboven condenseert de waterdamp in het
rookgas niet en mist een HR-ketel zijn extra rendement.

**Slim warm water.** Uit de uurstatistiek van de afgelopen 28 dagen: een uur
telt als "warm water gebruikt" bij ≥ 3 liter water én (als de stroom van de
ketel bekend is) gemiddeld > 15 W. Per weekdag en uur: het aandeel van die
weekdagen waarop dat gebeurde. Warm water blijft aan als dat aandeel ≥ 0,3
is voor dit uur of het volgende; anders houdt de ketel het niet warm. Met
minder dan 7 dagen data blijft het aan. Gekoppelde ruimtes (bijvoorbeeld de
badkamer) winnen altijd: vanaf 30 minuten voor hun comforttijd tot het eind
staat warm water aan.

### 12a. Eén ketelanalyse (0.18.0-beta.2, `analytics/boiler_analysis.py`)

De ketelpagina en het installatieonderdeel van de stookscore gebruiken
dezelfde functie (`boiler_data.async_boiler_analysis` → `analyze`) over
hetzelfde venster (laatste 24 uur) met dezelfde instellingen. Vóór deze
versie waren dat twee rekenpaden met verschillende waterverwerking en
drempels (HO-A-084).

**Soorten uren** (`analytics/intervals.py`). *Klokuren*: de wandtijd van het
venster. *Installatie-uren*: tijd waarin minstens één ruimte warmte vroeg
(vereniging van de ruimteperiodes, nooit meer dan de klokuren). *Ruimte-uren*:
som per ruimte van haar eigen vraagtijd (twee ruimtes tegelijk een uur = 2
ruimte-uren, 1 installatie-uur). *Branderuren* en *pompuren*: tijd dat brander
of pomp draaide. Perioden uit meerdere bronnen worden altijd eerst
samengevoegd; daardoor kan een duur niet negatief worden of boven 100 % uitkomen
(HO-A-083).

**Branderdetectie** (`analytics/burner.py`).

| Bron | Uitkomst | Benaming |
|---|---|---|
| Direct brandersignaal (OpenTherm-vlam, ketelintegratie) | starts en brandertijd | *bevestigd* |
| Elektrisch vermogen (slimme stekker) | starts en brandertijd | *geschat op basis van elektrisch vermogen* |
| Alleen een "draait"-grens, geen brandergrens | ketel actief (pomp en/of brander) | *activiteit*, geen branderstarts |
| Geen geldige meting | onbekend | nooit "uit" of 0 |

Een gasbrander gebruikt zelf geen stroom: de stekker ziet de ventilator (alleen
bij branden), de pomp (ook vóór en na) en de elektronica. Een vermogensniveau
*wijst op* branden, het bewijst het niet. Stappen bij indirecte detectie:

1. *Hysterese*: brander aan vanaf `burner_threshold`, uit pas onder
   `burner_off_threshold` (standaard 3 W lager). Idem voor "ketel actief"
   (`run_threshold`, `run_off_threshold`).
2. *Bevestigingstijd* (`confirm_seconds`, standaard 30 s): een nieuwe toestand
   moet zo lang aanhouden. Kortere pieken heten *rejected blips* en worden geteld.
3. *Overbrugging* (`bridge_seconds`, standaard 60 s): een uit-dip korter dan
   dit tussen twee brandperiodes maakt er één beurt van (modulatiedip); geteld
   als *bridged dips*. Nooit over onbekende tijd heen.
4. *Onregelmatige intervallen*: de reeks is stapsgewijs (een waarde geldt tot
   de volgende, zoals Home Assistant registreert); er wordt niet per sample maar
   per tijdsduur gerekend.
5. *Meetonderbreking*: `unavailable`/`unknown`/geen getal = onbekende tijd.

Onderbouwing standaardwaarden: 30 s is korter dan een echte branderbeurt
(ontsteking plus vlambewaking duren al ~10-20 s, beurten < 1 min zijn zeldzaam)
en langer dan een losse meetpiek van een stekker die elke 5-15 s rapporteert.
60 s ligt ruim onder de gangbare anti-pendeltijd van ketels (enkele minuten),
zodat een echte herstart zelden wordt samengevoegd. 3 W hysterese ligt boven de
ruis van een stekker (±0,5 W) en onder het verschil tussen pomp en ventilator
(10-30 W). Het zijn detectie-instellingen, geen eigenschappen van ketels.

Altijd zichtbaar: *ruwe drempelovergangen* (zoals de oude methode telde), het
aantal *gefilterde starts*, en de aantallen genegeerde pieken en overbrugde dips.

**Betrouwbaarheid** (0-1, `_reliability`). Direct signaal 0,9. Indirect: basis
0,6; brandergrens in een vast vermogensniveau (> 15 % van de actieve tijd
binnen de hysteresebreedte van de grens) → max 0,3; vermogen schommelt rond de
grens (≥ 2 ruwe overgangen per gefilterde start) −0,1; geen apart pomp- en
brandersniveau → max 0,45; gas bevestigt → +0,2 (max 0,8), twijfelachtig →
max 0,45, tegengesproken of fysiek onmogelijk debiet → max 0,25; < 90 %
gemeten −0,1; < 50 % gemeten → onvoldoende. Zonder brandergrens 0,35.
Niveaus: hoog ≥ 0,75, redelijk ≥ 0,5, laag ≥ 0,3, anders onvoldoende.

**Vermogensniveaus** (`power_levels`): tijdgewogen histogram in stappen van
2 W, afgevlakt over 3 stappen; pieken met ≥ 1 % van de tijd zijn niveaus. Bij
twee actieve niveaus met een dal ertussen (dichtheid ≤ 35 % van de kleinste
piek) is de *voorgestelde brandergrens* het stilste punt van dat dal. Een
voorstel wordt getoond, nooit automatisch toegepast.

**Controle met de gasmeter** (`gas_consistency`). Per klokuur: brandertijd *x*
(uur) en gasverbruik *y* (m³, toegekend aan het uur waarin de nieuwe stand
binnenkwam). Debiet = Σy / Σx. Voorspelfout NRMSE = √(gemiddelde (y − debiet·x)²)
/ gemiddeld y, over uren met gas of brander. *Consistent*: NRMSE ≤ 0,35, ≤ 10 %
gas in uren zonder brander, debiet plausibel; *twijfelachtig*: NRMSE ≤ 0,6;
anders *tegengesproken*; < 8 actieve uren: onvoldoende. Correlatie r staat
erbij ter informatie (bij een gelijkmatig patroon zegt die niets). Grens: als
pomp- en brandertijd evenredig oplopen, past het gas bij beide; daarom kan gas
een drempel in de pompband niet bevestigen (`gas_not_decisive`).

**Typeplaatje.** Met de minimale CV-belasting en de maximale belasting (kW,
bovenwaarde) is het mogelijke debiet [Qmin/9,769 × 0,85; Qmax/9,769 × 1,1]
m³/u. Valt het berekende debiet erbuiten, dan zijn de branderuren fout
(`rate_below_minimum` / `rate_above_maximum`). *Gemiddelde belasting* = gas ×
9,769 / installatie-uren; onder Qmin moet de ketel aan/uit schakelen.

**Classificatie van brandertijd.** Elke brandminuut valt in precies één klasse
(de klassen tellen op tot de brandertijd):

| Klasse | Regel |
|---|---|
| warm water, waarschijnlijk | direct warmwatersignaal aan; of water loopt en geen ruimte vraagt warmte |
| mogelijk warm water | water loopt terwijl een ruimte warmte vraagt (combiketel onderbreekt CV voor de kraan, maar koud water loopt ook) |
| ruimteverwarming | geen water, een ruimte vraagt warmte |
| warmhouden | hele beurt ≤ 10 min zonder warmtevraag en zonder water |
| niet toe te wijzen | de rest |
| onvoldoende gegevens | brandertijd zonder geldige watermeting |

Vóór deze versie werd overlappende warmtevraag van de warmwatertijd
afgetrokken: douchen tijdens warmtevraag gaf 0 minuten (HO-A-082). Zonder
watersensor, met een onduidelijk sensortype of zonder watergegevens is warm
water *onbekend*, nooit 0.

**Watersensoren** (`analytics/water.py`). Type uit de eenheid (m³, L → meterstand;
L/min, L/h, m³/h → debiet) of door de gebruiker gekozen (`water_kind`); zonder
eenheid onbekend. Debiet: perioden ≥ 0,5 l/min, liters = debiet × tijd, negatief
of > 60 l/min genegeerd, een niet-nul waarde > 60 min zonder update afgekapt.
Meterstand: elke stijging vóór de nieuwe stand geplaatst (volume / 6 l/min,
30 s-15 min), daling naar < 50 % = tellerreset, kleinere daling genegeerd,
sprong > 2000 l uitschieter; tijdstip en duur zijn dan *geschat*. Uurwaarden voor
het leren van warmwatergewoontes: meterstand → uurverschil, debiet → uurgemiddelde
× 60 (HO-A-080).

### 12b. Pendelen in context (`assess_cycling`)

Kort = < 10 min. *Pendelreeks*: ≥ 3 korte verwarmingsbeurten die binnen 60
minuten starten (schuivend venster, dus ook over een klokuurgrens) met een
typische pauze < 15 min. Beurten voor warm water tellen niet; een korte beurt
die binnen 5 min van het einde van een warmtevraag eindigt is een normale
laatste beurt (`end_of_demand`). *Pendeluren*: klokuren waarin een
pendelbeurt start; aandeel = pendeluren / klokuren met warmtevraag (max 100 %).
Status: ok / vermoedelijk / herhaald (≥ 3 uur) / onvoldoende (< 12 uur
*gemeten*, onbekende tijd telt niet mee) / **onbetrouwbaar** (detectie laag of
onvoldoende: geen oordeel) / niet van toepassing (geen gasketel). Bij een direct
signaal zijn het *bevestigde* cycli.

In de stookscore telt het installatieonderdeel alleen bij betrouwbaarheid hoog
of redelijk; de betrouwbaarheid is dan de datakwaliteit van dat onderdeel.
Anders ontbreekt het met reden `boiler_detection_unreliable` (HO-A-085).

### 12c. Mogelijke oorzaken van korte cycli (advies, `analytics/cycling_causes.py`)

Per branderstart: *tijdens lopende warmtevraag* (de ruimtes vroegen al ≥ 10 min
warmte: de ketel schakelt zelf), *bij het begin van een warmtevraag*, *zonder
warmtevraag*, *na een hogere doeltemperatuur* (≤ 10 min ervoor; door Heating
Optimizer of anders, via de context van de wijziging), *één ruimte*. Bijdragen:
≥ 60 % tijdens lopende vraag → ketel/installatie; ≥ 30 % na setpointverhoging →
regeling; ≥ 50 % één ruimte en ≥ 5 korte pauzes → gespreide vraag; > 12
wijzigingen per ruimte per dag; gemiddelde belasting onder Qmin → ketel/huis.
*Schaduwschatting*: hoeveel warmtevraag-starts overblijven als pauzes < 15 min
tussen twee vragen overbrugd worden. Het effect op branderstarts, comfort, gas,
opwarmtijd en doorverwarmen is uit deze gegevens niet te bepalen en wordt zo
vermeld. Alleen bij betrouwbare detectie. Er wordt niets aan de regeling of de
ketel veranderd.

### 12d. Gas en kosten per maand (`engine._gas_breakdown`)

Periode: vanaf de 1e van de maand 00:00 lokale tijd (tijdzone van Home
Assistant, zomer/wintertijd via de tijdzone). Totaal: uurstatistiek van de
gasmeter (plus de nog niet geaggregeerde standen van vandaag). Verwarming: de
gassplitsing hierboven (uren met warmtevraag, boven de mediaan van uren zonder
vraag), met band. Rest = totaal − verwarming: warm water, koken en niet
toegewezen. Warm water apart wordt **niet** gegeven: één gasmeter scheidt warm
water niet van koken. Branderduur wordt niet omgerekend naar gas. Kosten: m³ ×
tarief; bij een prijsentiteit per uur geprijsd, nu ook voor het totaal
(HO-A-089). Andere apps (Tado) rekenen met een eigen model en dekking.

Praktijkvoorbeeld (november, tot de 30e): Energy-dashboard 70,3 m³ / € 89,00
(€ 1,266/m³); sensor "Totale gaskosten deze maand" 89,18; "Stookkosten deze
maand" € 78,71 ⇒ ≈ 62,2 m³ verwarming en ≈ 8 m³ (≈ 0,27 m³/dag) warm water en
koken. Dat is plausibel voor een gezin met een combiketel. Tado's € 33,37 /
158,2 kWh (≈ 16 m³) is een schatting met een andere methode; geen fout in
Heating Optimizer aangetoond.

**Vandaag en middernacht.** Een stijging van de meter wordt toegekend aan het
uur waarin de nieuwe stand binnenkwam, niet aan het uur van de vorige stand
(die kan gisteravond zijn; dan miste "Verwarmingsgas vandaag" de ochtend tot de
uurstatistiek bijliep, HO-A-087). De analyse draait om 00:00:45 lokale tijd
opnieuw; daarvoor bleef de dagwaarde tot de volgende geplande update (standaard
30 min) op gisteren staan: een vertraagde update, geen rekenfout.

## 13. Adviezen (`recommendations/rules.py`)

| Code | Regel | Installateur |
|---|---|---|
| `sensor_near_heat_source` | Onwaarschijnlijke sprong ≤ 1 uur na start opwarmen | nee |
| `sensor_flatline` | Bevroren waarde | nee |
| `overshoot` | Mediane doorschieting > comfortgrens (standaard 1 °C), ≥ 2 keer | ja |
| `setpoint_not_reached` | ≥ 2 betrouwbare opwarmperiodes niet bereikt binnen 8 u | ja |
| `heating_window_open` | ≥ 30 min warmtevraag met open raam/deur | nee |
| `heat_from_neighbours` | Warmte uit rest van woning ≥ 8 K | nee |

Besparingen worden alleen in euro's gegeven als de onderliggende energie
gemeten is. Kamerniveau-adviezen zonder kamerenergiemeting blijven daarom
kwalitatief. Er zijn geen adviezen over gasinstallaties of
veiligheidsinstellingen.

## 14. Stookgrens (`analytics/heating_limit.py`)

Boven een bepaalde buitentemperatuur houdt een huis zichzelf warm met zon,
mensen en apparaten. Die stookgrens verschilt per huis: tabellen gebruiken
16-18 °C, een goed geïsoleerd appartement stookt soms pas onder 13 °C.

Model (change-point): `gas per dag = basis + helling × max(0, grens − T_buiten)`,
met T_buiten het daggemiddelde. Voor elke kandidaat-grens van 10 tot 20 °C
(stappen van 0,5) volgen basis en helling uit een **robuuste** regressie:
gewone kleinste kwadraten, gevolgd door vier rondes met Huber-gewichten
(k = 1,345 × MAD / 0,6745). Een paar afwijkende dagen (logees, een feest, een
storing) wegen dan minder zwaar. De basis blijft tijdens het fitten ≥ 0:
komt hij negatief uit, dan wordt de lijn door nul gefit, in plaats van
achteraf op nul gezet. De grens met het kleinste Huber-verlies wint; de R²
wordt met dezelfde gewichten berekend (robuuste R²). Voorwaarden: ≥ 14 complete dagen, ≥ 3 dagen
boven en ≥ 3 dagen ruim onder de grens (anders is de knik niet te zien),
helling > 0, R² ≥ 0,6, en de grens niet op de rand van het bereik.
Betrouwbaarheid "middel" vanaf 30 dagen, 5 dagen aan elke kant en R² ≥ 0,75.

Gebruik:
- **Seizoen**: zomer als het 72-uursgemiddelde ≥ grens + 1 °C, stookseizoen
  bij ≤ grens − 1 °C (zonder geleerde grens: 16,5 en 14,5 °C).
- **Graaddagen** in de vergelijking "gas per graaddag" en in de gemeten
  besparing tellen vanaf deze grens in plaats van 18 °C. Dan krijgt een dag
  van 16 °C in een huis met grens 13 °C terecht nul graaddagen.
- De seizoensschatting met `season_degree_days` blijft de standaard
  (18 °C-)graaddagen gebruiken, omdat dat getal uit tabellen komt.

**Gedrag apart van het huis (sinds 0.18.0-beta.1).** Elke dag krijgt een soort:

| Soort | Wanneer | Telt mee? |
|---|---|---|
| A | warmer dan de eerste schatting van de stookgrens − 2 °C | ja (het vlakke deel) |
| H | kouder, en er werd warmte gevraagd en gas gebruikt | ja (normale stookdag) |
| B | kouder, maar geen enkele thermostaat vroeg warmte (warmtevraag bekend ≥ 20 uur van de dag) | nee: verwarming bewust uit |
| C | kouder, er werd warmte gevraagd, maar gas bleef op warmwaterniveau | nee: andere warmtebron of meetfout |
| D | kouder, warmtevraag die dag onbekend | ja: laag gas alleen is geen bewijs |

"Warmwaterniveau" is de mediaan van de warme dagen (≥ 16 °C) × 1,5 + 0,05 m³.
Alleen feiten over de dag zelf (de gemeten warmtevraag) bepalen B en C,
nooit hoe goed een dag in het model past, zodat weglaten de passing niet
kunstmatig verbetert. Hooguit 25 % van de dagen mag wegvallen; zijn het er
meer, dan valt niets weg en wordt de betrouwbaarheid "laag" (gedrag
onduidelijk). Elke weggelaten dag staat met datum, soort en reden in de
details (`heating_limit_details.excluded`). Binnentemperaturen en schema's
per dag worden (nog) niet gebruikt; dat staat in de roadmap.

**Bandbreedte.** Alle kandidaat-grenzen die bijna even goed passen
(profiel-likelihood, ongeveer 95 %: `n · ln(SSE/SSEmin) ≤ 3,84`) vormen de
band, bijvoorbeeld 13,0-14,5 °C. Een band breder dan 3 °C maakt de
betrouwbaarheid "laag".

**Validatie op onbekende dagen.** Een hoge R² zegt hoe goed het model past
op de dagen waarop het geleerd is, niet hoe goed het nieuwe dagen
voorspelt. Daarom: model leren op de eerste 75 % van de dagen
(chronologisch) en de laatste 25 % voorspellen. De indeling in soorten van
de testdagen gebruikt alleen wat uit de trainingsdagen is geleerd (eerste
stookgrens en warmwaterniveau): niets uit de testperiode lekt in het model. De gemiddelde fout in m³
per dag en als percentage van het verbruik wordt getoond. Meer dan 35 %
fout maakt de betrouwbaarheid "laag": het verbruik is dan veranderd
(meer ruimtes verwarmd, ander gedrag) of het model past niet bij dit huis.

Sinds de audit (HO-A-007) worden naast de gemiddelde fout ook CV(RMSE) en
NMBE (zoals ASHRAE Guideline 14 ze definieert) getoond, en een melding als
de testdagen meer dan 2 °C kouder waren dan alle trainingsdagen (dan toetst
de controle extrapolatie). Een NMBE gelijk aan de gemiddelde fout betekent
dat alle fouten hetzelfde teken hebben: een systematische afwijking. De
status is `validated` als het model regelwaardig is (`fitness = control`:
fout ≤ 25 %, band ≤ 2 K, geen recente structuurbreuk, betrouwbaarheid niet
laag), anders `provisional`.

**Bekende beperking (HO-A-005).** De band veronderstelt onafhankelijke
dagfouten. In synthetische proeven bevatte de "95 %"-band de echte
stookgrens bij autocorrelatie in 79 % en bij laat aanzetten van de
verwarming plus autocorrelatie in 46 % van de seizoenen
(`MODEL_VALIDATION.md`).

## 15. Stookscore (`analytics/score.py`, `analytics/assessment.py`)

De score komt alleen uit metingen, elk met een genoemde referentie:

| Onderdeel | Gewicht | Meting | Punten van het onderdeel |
|---|---|---|---|
| Verbruik | 40 | Verwarmingsgas per graaddag over de laatste 7 dagen (dagen met ≥ 1 graaddag, minimaal 4), na aftrek van het basisverbruik voor warm water en koken uit de stookgrens-fit, gedeeld door de referentie; met een band (zie onder) | 100 − 150 × (ondergrens van de band − 1 − marge); alleen als het onderliggende model `validated` is |
| Mogelijke verspilling | 20 | Per ruimte: uren met warmtevraag én raam/deur open, plus warmtevraag zonder effect, begrensd op de eigen warmtevraag van die ruimte; opgeteld en gedeeld door alle ruimte-uren met warmtevraag (audit HO-A-012). Meestoken door een radiator zonder thermostaatkop telt niet mee, maar wordt apart getoond (HO-A-013) | 100 − 300 × aandeel |
| Installatie | 15 | Alleen cv-ketels. Per uur met warmtevraag in de laatste 24 uur: pendelen als er ≥ 3 korte branderbeurten (< 10 min) in starten met een typische pauze < 15 min. Korte beurten voor warm water (water stroomt, geen warmtevraag) en een losse korte beurt aan het eind van een warmtevraag tellen niet. Direct gemeten (brandersignaal) of indirect (stroom van de ketel, minder zeker). Minder dan 12 uur gegevens: geen oordeel | 100 − 150 × (uren met pendelen / uren met warmtevraag) |
| Comfort | 25 | Gemiddelde afwijking **onder** de ingestelde temperatuur (te warm telt hier niet: door meestoken wordt het apart getoond, door een hoger setpoint is het een keuze van de bewoner) (in perioden met een vast doel), én het deel van de comforturen (doel ≥ minimale comforttemperatuur, de eerste 2 uur na een verhoging niet meegeteld) waarin een ruimte meer dan 1 °C te koud was | het slechtste van: 100 − 40 × (afwijking − 0,2 °C) en 100 − 250 × deel te koud |

Minder gas dan de referentie levert geen extra punten op (verbruik maximaal
100), en te koude comforturen kosten punten. Zo wordt zuinig zijn door het
koud te hebben niet beloond.

**Referentie voor verbruik.** Met een warmteverlies UA (W/K) dat de gebruiker
zelf opgeeft (energielabel, warmteverliesberekening) is dat de natuurkunde. Een
warmteverlies gemeten uit de eigen gasmeter telt hier niet, want dan vergelijk
je het huis met zichzelf. De formule: `UA × 24 / 1000 / (9,769 × rendement)` m³ per graaddag. Graaddagen
tellen vanaf de stookgrens. Dat veronderstelt dat de geleerde stookgrens de
fysische balanstemperatuur van het huis is. **Die aanname is in de audit
niet houdbaar gebleken** (HO-A-002, zie `OPEN_AUDIT_FINDINGS.md`): de
stookgrens wordt uit gedrag geleerd en kan lager liggen, en dan geeft deze
vergelijking structureel "meerverbruik". Daarom, tot HO-A-002 is opgelost:

- **Band.** De week wordt ook gerekend met de laagste en hoogste
  waarschijnlijke stookgrens. Een lagere grens geeft minder graaddagen en
  dus meer gas per graaddag; de referentie verandert niet.
- **Marge.** 15 % voor een opgegeven warmteverlies (aanname), gecombineerd
  met 0,05/rendement als het rendement niet is ingevuld:
  √(0,15² + (0,05/η)²).
- **Status.** Alleen met een `validated` (regelwaardige) stookgrens telt dit
  onderdeel; anders staat het er met band als "voorlopig".

Zonder UA is de referentie het eigen huis:

1. **Vaste referentie**: het model (stookgrens, basis, helling) van de dagen
   vóór de automatische regeling aan ging. Dit wordt één keer bewaard en
   verandert daarna niet meer, zodat de referentie niet meeschuift met de
   besparing die de regeling zelf oplevert. Alleen een model dat bij de
   validatie onbekende dagen binnen 35 % voorspelt, wordt vastgelegd.
2. Tot die er is: **de eerdere weken** (schuift mee, en staat zo vermeld).

Week en referentie worden met hetzelfde model vergeleken: daggemiddelde
buitentemperatuur, graaddagen vanaf de stookgrens van de referentie, en
het eigen basisverbruik eraf. De marge is max(5 %, voorspelfout/√7). Het
onderdeel telt alleen als dat model `validated` is (vaste referentie:
opgeslagen voorspelfout ≤ 25 %).

**Meetdekking en betrouwbaarheid (sinds 0.18.0-beta.1).** Meetdekking = de som
van de oorspronkelijke gewichten van de onderdelen die gemeten zijn (alles
behalve installatie: 85 %). Betrouwbaarheid = dezelfde som, maar elk gewicht
maal de gegevenskwaliteit van dat onderdeel (0-1):

| Onderdeel | Kwaliteit |
|---|---|
| Verbruik | referentie: opgegeven warmteverlies 0,8, vaste referentie 0,9, eerdere weken 0,5; × dagen met stookweer / 7; × 0,6 als het eigen model nieuwe dagen > 35 % verkeerd voorspelt |
| Verspilling | deel van de periode waarin de warmtevraag bekend was |
| Comfort | comforturen / 168 (een week), maximaal 1 |
| Installatie | 0,9 direct (brandersignaal), 0,6 indirect (stroom) |

Klassen (ontwerpkeuze, geen norm): < 40 % meetdekking geen totaalscore,
40-69 % voorlopig, 70-89 % grotendeels onderbouwd, ≥ 90 % hoog.
Betrouwbaarheid: < 40 laag, 40-69 middel, ≥ 70 hoog. Is het comfortonderdeel
lager dan 50, dan wordt het oordeel nooit "Je stookt slim", hoe hoog de
rest ook is. De meetdekking is ook een sensor ("Meetdekking stookscore").

**Samenvoegen.** Zonder gescoord verbruiksonderdeel is er **geen
totaalscore** (audit HO-A-020): bij minder dan 40 % meetdekking het oordeel
"Te weinig gemeten", anders "Nog in de leerfase", met de andere onderdelen
los en hun deelscore. Met verbruik vallen onbekende onderdelen weg en wordt
de rest naar verhouding zwaarder (bekende beperking HO-A-024).

De stookscore is een eigen beoordelingsmethode, geen norm en niet
onafhankelijk gevalideerd (`SCORING_METHODOLOGY.md`). De verloren
punten per onderdeel worden getoond en tellen op tot 100 − score.
Regelstand, ruimtes zonder comforttijd en open adviezen staan als uitleg
bij de score, maar geven zelf geen punten: ze tellen alleen mee via wat ze
met de metingen doen. Zo geeft hetzelfde huis met dezelfde metingen altijd
dezelfde score.

## 16. Zomer en een te koude kamer (`control/controller.py`)

Het seizoen is een inschatting op basis van de buitentemperatuur. In de
zomerstand krijgt een ruimte tijdens zijn comforttijd toch zijn
comforttemperatuur als hij meer dan 1,5 °C te koud is (reden
"summer_cold"), behalve met een open raam of als iedereen weg is. Buiten
comforttijd blijft de eco-temperatuur de ondergrens, ook in de zomer.

## 17. Soort onderbouwing per onderdeel

De stookscore is een eigen beoordeling van Heating Optimizer, geen
officieel energielabel en geen wetenschappelijk gevalideerde norm.
Per onderdeel staat hier waar het op rust:

| Onderdeel | Soort | Toelichting |
|---|---|---|
| Warmteverlies `P = UA × ΔT`, ventilatie `0,33 × n × V` | natuurkunde | 0,33 Wh/(m³·K) is de warmtecapaciteit van lucht (≈ 1,2 kg/m³ × 1005 J/(kg·K) / 3600) |
| Gas → warmte: 9,769 kWh/m³ | gangbare omrekenfactor | calorische bovenwaarde van Gronings-kwaliteit aardgas zoals energieleveranciers die gebruiken; het werkelijke getal varieert iets |
| Graaddagen | gangbare methode | in Nederland gebruikelijk met 18 °C als basis; hier met de geleerde stookgrens als basis |
| Stookgrens als knik-regressie | statistiek | change-point-model voor energiegebruik tegen buitentemperatuur, zoals beschreven in ASHRAE Guideline 14 en de PRISM-methode (Fels, 1986) |
| Huber-regressie | statistiek | robuuste schatter (Huber, 1964); k = 1,345 is de gangbare keuze voor ongeveer 95 % efficiëntie bij normaal verdeelde fouten |
| Bandbreedte stookgrens | statistiek | profiel-likelihood met de χ²-grens 3,84 (1 vrijheidsgraad, 95 %), via de stelling van Wilks (1938) |
| Validatie 75/25 chronologisch | statistiek | gangbare out-of-sample-toets; de keuze 75/25 is een ontwerpkeuze |
| Rendement 90 % zonder opgave | aanname | typisch voor een HR-ketel; in de praktijk vaak lager |
| Marge 15 % / 5 % bij verbruik | aanname | onzekerheid van een berekend warmteverlies resp. van het eigen model |
| Korte branderbeurt < 10 min, ≥ 3 per uur, pauze < 15 min | ontwerpkeuze | geen norm; afgestemd op wat in de praktijk als pendelen wordt herkend |
| Gewichten 40/20/25/15, puntformules, klassengrenzen 40/70/90 | ontwerpkeuze | gekozen zodat comfort niet ondergeschikt is aan zuinigheid |

**Overlap.** Pendelen verlaagt het rendement en verhoogt zo ook het
verbruik: het installatie-onderdeel meet de oorzaak, het verbruiksonderdeel
het gevolg. Dat is bewust, maar betekent dat pendelen op twee plekken
zichtbaar is. Te warm door meestoken telt alleen bij verspilling, niet bij
comfort.

**Bronnen**
- ASHRAE Guideline 14-2014, *Measurement of Energy, Demand, and Water Savings*. ASHRAE, Atlanta.
- M. F. Fels (1986), "PRISM: An Introduction", *Energy and Buildings* 9(1-2), 5-18.
- P. J. Huber (1964), "Robust Estimation of a Location Parameter", *The Annals of Mathematical Statistics* 35(1), 73-101.
- S. S. Wilks (1938), "The Large-Sample Distribution of the Likelihood Ratio for Testing Composite Hypotheses", *The Annals of Mathematical Statistics* 9(1), 60-62.

## 18. Structurele veranderingen, geschiktheid en referenties

Zie `docs/VALIDATION.md` voor de volledige beschrijving. Kort:

- **Breukdetectie** (`analytics/heating_limit.py` `detect_change`): één
  helling tegen twee (voor/na) op stookdagen; geldig bij F ≥ 15 en ≥ 25 %
  verschil, minstens 7 stookdagen en 10 graaddagen aan elke kant.
  *Statistiek (F-toets voor een extra parameter); de drempels zijn
  ontwerpkeuzes.* Bij veel kandidaat-breukdata is de F-waarde een maximum
  over veel toetsen; daarom een strenge drempel (15) in plaats van de
  gebruikelijke kritieke waarde rond 4.
- **Geschiktheid**: regelwaardig bij voorspelfout ≤ 25 %, band ≤ 2 °C,
  betrouwbaarheid ≥ middel, geen breuk in de laatste 21 dagen;
  anders informatief en een vaste terugval voor de zomerstand.
- **Referentiemodellen**: met versie-ID en historie; een automatisch
  vastgelegd model moet nieuwe dagen binnen 35 % voorspellen.
- **Besparing**: verwacht = referentiemodel bij het werkelijke weer;
  besparing = verwacht − werkelijk, marge ± 1,96 × rmse × √dagen
  (*statistiek, met de aanname van onafhankelijke dagfouten; in werkelijkheid
  groter*). Geen claim bij een breuk, bij meer te koude comforturen (> 5 %),
  of binnen de marge.

## 19. Comfortadvies per ruimte (`analytics/comfort_advice.py`)

Doel: per ruimte één temperatuur met de beste verhouding tussen comfort en
stookkosten. "Beste" betekent (keuze van de gebruiker): **de laagste
temperatuur die comfortabel is voor wat je in de ruimte doet, en hoger alleen
als een graad extra bijna niets kost.**

**Dagboek.** Home Assistant bewaart warmtevraag (`hvac_action`) maar ~10
dagen. De integratie schrijft daarom per afgeronde dag en per ruimte één
regel weg: uren warmtevraag (`h`, geschaald naar 24 uur), gemiddelde
kamertemperatuur (`t`, na de kwaliteitscontrole, uitgesloten stukken tellen
niet) en gemiddelde buitentemperatuur (`o`). Per dag ook het verwarmingsgas
van het huis (gas splitsen, § 5), alleen als de warmtevraag de hele dag bekend
was. Een dag telt alleen met ≥ 20 uur temperatuur én warmtevraag. Opgeslagen
dagen worden nooit overschreven; 400 dagen blijven bewaard.

**Pas na 90 dagen** komt er een advies, en alleen met ≥ 30 stookdagen
(buiten ≤ 15 °C). Daarvoor is de status "aan het meten".

**Vrije temperatuur** `T_vrij(T_buiten)`: wat de ruimte haalt zonder eigen
verwarming. Op vrije dagen (warmtevraag ≤ 0,25 uur) geldt
`t = a + b·o` (kleinste kwadraten, minstens 14 vrije dagen met ≥ 4 K spreiding
in buitentemperatuur, 0 ≤ b ≤ 1). Bij vrije dagen met weinig spreiding: de
mediaan, alleen geldig als die dagen binnen 3 K van de typische
stookdagtemperatuur liggen.

**Uren per graad** `k`: op verwarmde dagen `h = k·(t − T_vrij(o))`
(regressie door de oorsprong, minstens 14 dagen met `t − T_vrij > 0,3`).
Is een ruimte (bijna) nooit vrij, dan volgen beide uit één regressie over
≥ 30 verwarmde dagen: `h = c0 + c1·t + c2·o`, met `k = c1` en
`T_vrij(o) = −(c0 + c2·o)/c1` (alleen als `c1 > 0,1` en `c2 < 0`).

**Kosten per graad per maand** = `k × gas per ruimte-warmte-uur × gasprijs ×
30,4`. Gas per ruimte-warmte-uur = Σ verwarmingsgas / Σ warmte-uren van alle
ruimtes, over dagen waarop elke ruimte een regel heeft (toerekening naar
warmtevraag-uren; een schatting).

**Comfortgrenzen** (richtwaarden): verblijfsruimte (woonkamer, kantoor,
keuken) minimaal 20, ideaal 21 °C (ontwerptemperatuur verblijfsruimte ISSO 51;
ondergrens winter EN 16798-1 cat. II); slaapkamer 16 / 18 °C (gangbaar
slaapadvies); badkamer 22 / 23 °C (ISSO 51); gang, hal, overloop en toilet
16 / 18 °C, én minimaal comfort woonkamer − 3 °C (een grotere stap vanuit de
woonkamer voelt koud). Het soort ruimte volgt uit de naam; is dat niet op te
maken, dan geen advies.

**Beslissing:**

    als een graad < € 1 per maand kost:      advies = ideaal          ("cheap")
    anders als T_vrij (typisch) ≥ minimum:   advies = T_vrij, omlaag
                                             afgerond op 0,5, ≤ ideaal  ("free")
    anders:                                  advies = minimum          ("minimum")

Typisch = de mediane buitentemperatuur van de stookdagen. Is er na 90 dagen
noch een vrije temperatuur noch een prijs per graad, dan geen advies
("nog niet vast te stellen"): het advies is nooit een gok.

## 20. Vergelijkbare huishoudens (`analytics/benchmark.py`)

Vraag: gebruikt deze woning met dit huishouden veel of weinig gas, vergeleken
met vergelijkbare huishoudens? Dat hangt vooral af van de woning (isolatie,
grootte, bouwjaar), daarom staat het als context op de detailpagina en telt
het nergens mee in een score. Of je slimmer stookt dan voorheen, staat in de
tegel op het overzicht (§ 10).

**Vergelijkbare huishoudens**: CBS, *De energierekening januari 2026*,
gemiddeld aardgasverbruik per profielgroep (m³ per jaar, woningen die
hoofdzakelijk met aardgas worden verwarmd; 2024 voorlopig). Tien profielen,
bijvoorbeeld "Een bewoner in nieuw, klein appartement" (2024: 550 m³). De
gebruiker kiest het profiel zelf (Configureren → Woning → Vergelijk met); de
app raadt het niet uit woningtype of bouwjaar, omdat de grenzen van
klein/groot en oud/nieuw niet in de tabel staan. Er wordt het nieuwste jaar
getoond, met "voorlopig" waar het CBS dat zegt.

**Deze woning in een normaal jaar** = `vast gebruik per dag × 365 + gas per
graaddag × graaddagen van een normaal jaar`, met het gasmodel uit § 14 (vast
gebruik = warm water en koken, de rest boven de stookgrens). Graaddagen tellen
vanaf de eigen stookgrens. Een normaal jaar: per maand de KNMI-normaal van De
Bilt (1991–2020) met de gebruikelijke spreiding van daggemiddelden
(normaalverdeling), opgeteld als Σ max(0, grens − T). Dat wordt geschaald
zodat het totaal bij 18 °C gelijk is aan de instelling `season_degree_days`
(standaard 2.900, het gangbare Nederlandse getal); ongeschaald geeft de
methode 2.855 bij 18 °C. Buiten Nederland past de gebruiker dat ene getal aan.
Is er een bevroren referentie (§ 18), dan staat ook "vóór de automatische
regeling" erbij.

Beide getallen zijn inclusief warm water en koken. Het CBS-getal is het
werkelijke gemiddelde verbruik in dat jaar, niet omgerekend naar een normaal
jaar. Voorspelt het gasmodel nieuwe dagen meer dan 35 % verkeerd, dan staat
er "nog onzeker" bij. Verschil binnen 5 %: "ongeveer evenveel".

## 21. Gas deze week tegen het eigen gasmodel (`analytics/use_week.py`)

De tegel op het overzicht vergeleek eerder *gas per graaddag deze week* met
*gas per graaddag van alle eerdere dagen*. Twee fouten: het vaste gebruik
(warm water, koken; elke dag ongeveer gelijk) werd ook door de graaddagen
gedeeld, waardoor een zachte week slecht leek en een koude week goed; en de
vergelijkingsperiode mengde alle eerdere dagen, ook die met automatische
regeling.

Nu: een gasmodel `gas per dag = vast + per graaddag × graaddagen`, met
graaddagen vanaf de stookgrens van dat model. Welk model:

1. de bevroren referentie van vóór de automatische regeling (§ 18), als die
   er is;
2. anders een model geleerd op de dagen vóór de automatische regeling
   (minstens 14 dagen, waarvan 7 stookdagen en samen ≥ 20 graaddagen);
   kleinste kwadraten, vast ≥ 0 (anders door de oorsprong), per graaddag > 0;
3. zonder regeling: de dagen vóór deze week.

De laatste 7 volledige dagen worden dag voor dag vergeleken met het model.
Getoond: gemeten, verwacht (vast en verwarming apart), verschil in m³ en %,
en een marge `1,96 × RMSE × √dagen` (de eigen dag-tot-dagfout van het model).
Valt het verschil binnen de marge, dan staat er "binnen de normale
schommeling". Zonder model valt de tegel terug op de oude vergelijking, met
"ruwe vergelijking" erbij.

## 22. Waar komt het verschil vandaan? (`analytics/difference.py`)

Het verschil van § 21 wordt verdeeld over oorzaken die per ruimte in het
dagboek staan (§ 19):

* **per ruimte**: uren warmtevraag deze week tegen dezelfde ruimte in de
  modelperiode, gecorrigeerd voor het weer met uren per graaddag (bij minder
  dan 10 graaddagen ervoor: uren per dag). Een ruimte die ervoor geen
  warmte vroeg, krijgt al haar uren. Extra uren × gas per uur warmtevraag
  van het huis (§ 19) = een schatting in m³. De gemiddelde kamertemperatuur
  ervoor en nu staat erbij (gemeten). Het **gemeten** verschil in
  verwarmingsgas (totaal verschil min de post warm water) wordt over de
  ruimtes verdeeld naar hun extra uren warmtevraag. Geen meter meet gas per
  ruimte, en een uur warmtevraag is geen vaste hoeveelheid gas (een kop kan
  bijna dicht staan, een radiator zonder thermostaatkop warmt mee); een vaste
  prijs per uur overschatte nieuwe ruimtes (op echte data: meer "verklaard"
  dan er verschil was). Een aandeel van het gemeten verschil kan nooit meer
  zijn dan er is. Wijzen uren en gas in tegengestelde richting, dan wordt
  niets verdeeld en staat dat erbij.
* **warm water en koken**: gas buiten de verwarming per dag (gas splitsen,
  § 5) deze week tegen ervoor, × aantal dagen.
* **niet toe te wijzen**: verschil − som van de posten (andere ruimtes,
  dag-tot-dagschommeling). Altijd getoond.

Ruimtes met minder dan 3 dagen ervoor of 4 dagen deze week worden genoemd
onder "te weinig gegevens", niet stil weggelaten. Het dagboek van het huis
bewaart daarvoor sinds 0.18.0-beta.9 ook `other` (gas buiten verwarming); een
opgeslagen dag krijgt een nieuw veld aangevuld, een opgeslagen waarde wordt
nooit overschreven.

## 23. Ketelstarts per graaddag (`analytics/use_week.py`, `coordinator.py`)

Per volledige dag in het venster van de recorder draait de ketelanalyse één
keer over precies die dag (maximaal 3 dagen per analyseronde). Alleen een
betrouwbare branderdetectie (hoog of middel, ≥ 90 % van de dag gemeten) geeft
een aantal starts; anders wordt de dag gemarkeerd zonder getal, zodat een
twijfelachtige telling nooit meetelt. Vergelijking: starts per graaddag (alleen
dagen met ≥ 1 graaddag; op dagen zonder verwarming zijn starts vooral warm
water) en starts per dag, deze week tegen de modelperiode van § 21. Minder dan
3 betrouwbaar getelde dagen aan een kant: "nog te weinig dagen".
