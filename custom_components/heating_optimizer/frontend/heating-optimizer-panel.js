/*
 * Heating Optimizer sidebar panel.
 *
 * Plain web component: no build step, no external libraries, no network
 * access outside Home Assistant. Data comes from the `heating_optimizer/result`
 * WebSocket command and Home Assistant's own history API. Read only: the only
 * action it can trigger is the integration's own `refresh` service.
 */

const I18N = {
  nl: {
    title: "Heating Optimizer",
    subtitle: "",
    refresh: "Analyse nu uitvoeren",
    refreshing: "Analyse loopt…",
    lastAnalysis: "Laatste analyse",
    noAnalysis: "De eerste analyse is nog niet klaar. Die start ongeveer een minuut na het opstarten van Home Assistant.",
    noEntry: "Heating Optimizer is nog niet ingesteld. Ga naar Instellingen → Apparaten en diensten.",
    loading: "Laden…",
    loadError: "Kon de gegevens niet laden",
    overview: "Overzicht",
    advice: "Adviezen",
    adviceOne: "advies",
    noAdvice: "Geen adviezen. Er is niets gevonden dat aandacht nodig heeft, of er is nog te weinig data.",
    rooms: "Ruimtes",
    noRooms: "Nog geen ruimtes. Voeg ze toe via Instellingen → Apparaten en diensten → Heating Optimizer → Ruimte toevoegen.",
    dataQuality: "Datakwaliteit",
    noIssues: "Geen bijzonderheden gevonden.",
    glossary: "Begrippen",
    problem: "Wat is er gezien",
    cause: "Mogelijke oorzaak",
    suggestion: "Wat kun je doen",
    comfort: "Invloed op comfort",
    evidence: "Onderliggende meetgegevens",
    installer: "Laat dit uitvoeren door een erkende installateur",
    saving: "Geschatte besparing",
    notQuantified: "niet in euro's te onderbouwen met de huidige metingen",
    confidence: "Betrouwbaarheid",
    certainty: "zekerheid",
    unknown: "Onbekend",
    why: "Waarom onbekend?",
    whatIsThis: "Wat betekent dit?",
    chart: "Temperatuurverloop",
    chartRoom: "Kamer",
    chartSetpoint: "Doeltemperatuur",
    chartOutdoor: "Buiten",
    chartHeating: "Opwarmperiode",
    chartUnreliable: "Onbetrouwbare meting",
    chartCooling: "Afkoelperiode",
    chartNoData: "Geen temperatuurhistorie beschikbaar.",
    showChart: "Grafiek tonen",
    range: "bandbreedte",
    samples: "gebaseerd op",
    periods: "periodes",
    room: "Ruimte",
    issueCount: "meldingen",
    heatingNow: "Verwarmt nu",
    notHeating: "Verwarmt niet",
    roomQuality: "Datakwaliteit ruimte",
    current: "Nu",
    target: "Ingesteld",
    off: "uit",
    status: "Status",
    ventilation: "Ventilatie",
    ventLevel: "stand",
    days7: "7 dagen",
    hoursShort: "uur",
    earlier: "Eerder",
    later: "Later",
    scroll: "Verschuif de periode",
    chartHint: "Beweeg of tik op de grafiek voor details. Sleep, gebruik de schuifbalk of de pijltjes om door de tijd te scrollen.",
    chartDemand: "Warmtevraag",
    humidity: "Luchtvochtigheid",
    dry: "droog",
    humid: "vochtig",
    healthy: "gezond",
    dewPoint: "dauwpunt",
    control: "Automatische regeling",
    mode_off: "Uit", mode_shadow: "Schaduw", mode_active: "Actief",
    modeHelp_off: "De regeling doet niets. Heating Optimizer leest en adviseert alleen.",
    modeHelp_shadow: "De regeling rekent alles uit en laat per ruimte zien wat hij zou doen, maar verandert niets aan je thermostaten.",
    modeHelp_active: "De regeling stelt de doeltemperatuur van ruimtes met een comfortschema zelf in. Verander je zelf de temperatuur, dan pauzeert die ruimte tot het volgende schemamoment.",
    noSchedules: "Nog geen ruimte heeft een comforttijd. Maak hieronder per ruimte een weekschema.",
    controlSettings: "Instellingen regeling",
    maxTemp: "Maximumtemperatuur", minInterval: "Minimale tijd tussen wijzigingen per ruimte", maxChanges: "Maximaal aantal wijzigingen per dag (hele woning)", defaultPreheat: "Standaard voorverwarmtijd zolang er niets is geleerd",
    tadoNote: "Cloudthermostaten zoals Tado hebben een limiet op het aantal opdrachten per dag. Houd het maximum ruim onder die limiet.",
    changesToday: "Wijzigingen vandaag", actionLog: "Logboek regeling", noActions: "Nog geen acties.",
    log_paused: "gepauzeerd", log_skipped: "overgeslagen", log_error: "fout bij instellen",
    needSchedule: "Deze ruimte heeft nog geen comforttijd. Maak hier een weekschema. Of kies twee tijd-entiteiten (bijvoorbeeld bedtijd en opstaantijd) of een Schema-helper via Instellingen → Apparaten en diensten → Heating Optimizer → ruimte → opnieuw configureren.",
    pausedUntil: "Gepauzeerd tot", resume: "Hervat",
    fromTimes: "uit tijd-entiteiten", noComfortToday: "geen comforttijd (begin en eind gelijk)", fromSchedule: "uit schema", fromOwn: "uit eigen weekschema",
    presenceTitle: "Aanwezigheid", heatOnPresence: "Verwarmen als er iemand is (ook buiten de comforttijd)",
    ecoOnAbsence: "Lager zetten als er niemand is (binnen de comforttijd)", presenceDelay: "Aanwezig na", absenceDelay: "Afwezig na",
    occYes: "nu: iemand aanwezig", occNo: "nu: niemand aanwezig", occMaybe: "nu: net beweging gezien, nog niet zeker", occUnknown: "sensor geeft geen waarde",
    lastSeen: "laatst gezien", presenceOnly: "Zonder schema verwarmt deze ruimte alleen als er iemand is.",
    presenceHelp: "Aanwezig = beweging verspreid over minstens de ingestelde minuten, zodat iemand die alleen even doorloopt de verwarming niet start. Afwezig = zo lang geen beweging. Een kamer warmt niet direct op: reken op een kwartier tot een uur.",
    sleepWarning: "Een bewegingsmelder ziet geen slapende mensen. Zet \"lager zetten als er niemand is\" niet aan voor een slaapkamer, of kies een lange afwezigheidstijd.",
    weekSchedule: "Weekschema", schedNew: "Eigen weekschema maken", schedSave: "Opslaan", schedDiscard: "Wijzigingen weggooien",
    schedRemove: "Weekschema verwijderen", schedRemoveConfirm: "Het eigen weekschema van deze ruimte verwijderen?",
    schedCopyWork: "Maandag naar alle werkdagen", schedCopyAll: "Maandag naar alle dagen", schedAdd: "+ blok", schedUnsaved: "niet opgeslagen",
    schedHelp: "Teken de blokken waarin de ruimte op comforttemperatuur moet zijn. Een blok dat over middernacht loopt (22:00–07:00) mag. Buiten de blokken geldt de ecotemperatuur. Voorverwarmen en uitlopen gaan automatisch.",
    schedTimesFirst: "Let op: deze ruimte heeft ook tijd-entiteiten. Die gaan voor; het weekschema is de terugval.",
    days: "ma,di,wo,do,vr,za,zo", comfortSource: "Comforttijd",
    noSource: "geen comforttijd ingesteld", nowWord: "nu",
    prob_times_unreadable: "De tijd-entiteiten geven geen geldige tijd (verwacht bijvoorbeeld 01:00).",
    prob_schedule_missing: "Het gekozen schema bestaat niet (meer).",
    prob_schedule_unavailable: "Het gekozen schema geeft geen aan/uit.",
    probFallback: "Daarom worden de tijden gebruikt.", probNone: "Er is dus geen comforttijd: de regeling wacht.",
    noDecisionOff: "Nog geen beslissing: de regeling staat uit.",
    noDecision: "Nog geen beslissing.", setsNow: "Regelt nu:", wouldSet: "Zou instellen:",
    preheat: "voorverwarmen", coast: "uitlopen", floor: "ondergrens", default: "standaardwaarde",
    schedule: "Schema", schedOn: "comfort", schedOff: "geen comfort", schedUnknown: "onbekend", nextChange: "volgende wissel",
    on: "aan", offWord: "uit",
    comfortTemp: "Comfort", ecoTemp: "Eco", allowedDrop: "Toegestane daling",
    sendsThermostat: "Naar thermostaat:", correction: "correctie", clamped: "begrensd",
    comp_no_reading: "Compensatie: geen meting van thermostaat of kamersensor.",
    comp_stale: "Compensatie uit: de kamersensor gaf al 6 uur dezelfde waarde (lege batterij?).",
    comp_window: "Compensatie uit zolang het raam open is.",
    compensateLabel: "Compenseer de meting van de thermostaat met de kamersensor",
    noRoomSensor: "Kies een losse kamertemperatuursensor bij deze ruimte om de meting van de thermostaat te compenseren.",
    maxOffset: "Maximale compensatie van de thermostaatmeting",
    tab_overview: "Overzicht", tab_rooms: "Ruimtes", tab_control: "Regeling", tab_details: "Details",
    needsAttention: "punten vragen aandacht", needsAttentionOne: "punt vraagt aandacht", allGood: "Alles in orde",
    awayNow: "iedereen weg", awayActive: "Afwezigheidsstand actief: iedereen is weg, geregelde ruimtes staan op eco.", moreAdvice: "Alle adviezen staan onder Details.",
    showAll: "Toon ook waarden die nog onbekend zijn", hiddenUnknown: "nog onbekende waarden verborgen",
    noReliableYet: "Nog geen betrouwbare waarden. Die komen na een paar dagen stoken.",
    homeValues: "Woning", exportHint: "Exporteren naar CSV of JSON kan met de actie heating_optimizer.export_report.",
  },
  en: {
    title: "Heating Optimizer",
    subtitle: "",
    refresh: "Run analysis now",
    refreshing: "Analysis running…",
    lastAnalysis: "Last analysis",
    noAnalysis: "The first analysis has not finished yet. It starts about a minute after Home Assistant has started.",
    noEntry: "Heating Optimizer is not set up yet. Go to Settings → Devices & services.",
    loading: "Loading…",
    loadError: "Could not load data",
    overview: "Overview",
    advice: "Recommendations",
    adviceOne: "recommendation",
    noAdvice: "No recommendations. Nothing needs attention, or there is not enough data yet.",
    rooms: "Rooms",
    noRooms: "No rooms yet. Add them via Settings → Devices & services → Heating Optimizer → Add room.",
    dataQuality: "Data quality",
    noIssues: "Nothing to report.",
    glossary: "Glossary",
    problem: "What was observed",
    cause: "Possible cause",
    suggestion: "What you can do",
    comfort: "Effect on comfort",
    evidence: "Underlying measurements",
    installer: "Have this done by a certified installer",
    saving: "Estimated saving",
    notQuantified: "cannot be expressed in money with the current measurements",
    confidence: "Confidence",
    certainty: "certainty",
    unknown: "Unknown",
    why: "Why unknown?",
    whatIsThis: "What does this mean?",
    chart: "Temperature history",
    chartRoom: "Room",
    chartSetpoint: "Setpoint",
    chartOutdoor: "Outdoor",
    chartHeating: "Heat-up period",
    chartUnreliable: "Unreliable measurement",
    chartCooling: "Cooling period",
    chartNoData: "No temperature history available.",
    showChart: "Show chart",
    range: "range",
    samples: "based on",
    periods: "periods",
    room: "Room",
    issueCount: "items",
    heatingNow: "Heating now",
    notHeating: "Not heating",
    roomQuality: "Room data quality",
    current: "Now",
    target: "Setpoint",
    off: "off",
    status: "Status",
    ventilation: "Ventilation",
    ventLevel: "level",
    days7: "7 days",
    hoursShort: "h",
    earlier: "Earlier",
    later: "Later",
    scroll: "Move the period",
    chartHint: "Hover or tap the chart for details. Drag, use the slider or the arrows to scroll through time.",
    chartDemand: "Heat demand",
    humidity: "Humidity",
    dry: "dry",
    humid: "humid",
    healthy: "healthy",
    dewPoint: "dew point",
    control: "Automatic control",
    mode_off: "Off", mode_shadow: "Shadow", mode_active: "Active",
    modeHelp_off: "Control does nothing. Heating Optimizer only reads and advises.",
    modeHelp_shadow: "Control calculates everything and shows per room what it would do, without changing your thermostats.",
    modeHelp_active: "Control sets the target temperature of rooms with a comfort schedule. If you change a temperature yourself, that room pauses until the next schedule change.",
    noSchedules: "No room has a comfort time yet. Create a weekly schedule per room below.",
    controlSettings: "Control settings",
    maxTemp: "Maximum temperature", minInterval: "Minimum time between changes per room", maxChanges: "Maximum changes per day (whole home)", defaultPreheat: "Default preheat time until learned",
    tadoNote: "Cloud thermostats such as Tado limit the number of commands per day. Keep the maximum well below that limit.",
    changesToday: "Changes today", actionLog: "Control log", noActions: "No actions yet.",
    log_paused: "paused", log_skipped: "skipped", log_error: "error while setting",
    needSchedule: "This room has no comfort time yet. Create a weekly schedule here. Or pick two time entities (e.g. bedtime and wake-up time) or a Schedule helper via Settings → Devices & services → Heating Optimizer → room → reconfigure.",
    pausedUntil: "Paused until", resume: "Resume",
    fromTimes: "from time entities", noComfortToday: "no comfort time (start equals end)", fromSchedule: "from schedule", fromOwn: "from own weekly schedule",
    presenceTitle: "Presence", heatOnPresence: "Heat when someone is there (also outside comfort time)",
    ecoOnAbsence: "Lower when nobody is there (within comfort time)", presenceDelay: "Present after", absenceDelay: "Absent after",
    occYes: "now: someone present", occNo: "now: nobody present", occMaybe: "now: movement seen, not sure yet", occUnknown: "sensor gives no value",
    lastSeen: "last seen", presenceOnly: "Without a schedule this room only heats when someone is there.",
    presenceHelp: "Present = movement spread over at least the set minutes, so someone just walking through does not start the heating. Absent = no movement for that long. A room does not warm up at once: expect fifteen minutes to an hour.",
    sleepWarning: "A motion sensor does not see sleeping people. Do not enable \"lower when nobody is there\" for a bedroom, or choose a long absence time.",
    weekSchedule: "Weekly schedule", schedNew: "Create own weekly schedule", schedSave: "Save", schedDiscard: "Discard changes",
    schedRemove: "Remove weekly schedule", schedRemoveConfirm: "Remove this room's own weekly schedule?",
    schedCopyWork: "Monday to all weekdays", schedCopyAll: "Monday to all days", schedAdd: "+ block", schedUnsaved: "not saved",
    schedHelp: "Draw the blocks in which the room should be at comfort temperature. A block may cross midnight (22:00–07:00). Outside the blocks the eco temperature applies. Preheating and coasting are automatic.",
    schedTimesFirst: "Note: this room also has time entities. They come first; the weekly schedule is the fallback.",
    days: "Mon,Tue,Wed,Thu,Fri,Sat,Sun", comfortSource: "Comfort time",
    noSource: "no comfort time configured", nowWord: "now",
    prob_times_unreadable: "The time entities do not hold a valid time (expected e.g. 01:00).",
    prob_schedule_missing: "The selected schedule does not exist (any more).",
    prob_schedule_unavailable: "The selected schedule gives no on/off.",
    probFallback: "So the times are used.", probNone: "So there is no comfort time: control waits.",
    noDecisionOff: "No decision yet: control is off.",
    noDecision: "No decision yet.", setsNow: "Now sets:", wouldSet: "Would set:",
    preheat: "preheat", coast: "coast", floor: "lower limit", default: "default",
    schedule: "Schedule", schedOn: "comfort", schedOff: "no comfort", schedUnknown: "unknown", nextChange: "next change",
    on: "on", offWord: "off",
    comfortTemp: "Comfort", ecoTemp: "Eco", allowedDrop: "Allowed drop",
    sendsThermostat: "Sent to thermostat:", correction: "correction", clamped: "limited",
    comp_no_reading: "Compensation: no reading from thermostat or room sensor.",
    comp_stale: "Compensation off: the room sensor reported the same value for 6 hours (empty battery?).",
    comp_window: "Compensation off while the window is open.",
    compensateLabel: "Compensate the thermostat's reading with the room sensor",
    noRoomSensor: "Select a separate room temperature sensor for this room to compensate the thermostat's reading.",
    maxOffset: "Maximum compensation of the thermostat reading",
    tab_overview: "Overview", tab_rooms: "Rooms", tab_control: "Control", tab_details: "Details",
    needsAttention: "things need attention", needsAttentionOne: "thing needs attention", allGood: "All good",
    awayNow: "everybody away", awayActive: "Away mode active: everybody is away, controlled rooms are at eco.", moreAdvice: "All recommendations are under Details.",
    showAll: "Also show values that are still unknown", hiddenUnknown: "unknown values hidden",
    noReliableYet: "No reliable values yet. They appear after a few days of heating.",
    homeValues: "Home", exportHint: "Export to CSV or JSON with the action heating_optimizer.export_report.",
  },
};

const VENT_TYPES = {
  nl: { none: "Geen", natural: "Natuurlijk (A)", mechanical_supply: "Mechanische toevoer (B)", mechanical_exhaust: "Mechanische afzuiging (C)", balanced_hr: "Gebalanceerd met WTW (D)", hybrid: "Mechanisch en natuurlijk" },
  en: { none: "None", natural: "Natural (A)", mechanical_supply: "Mechanical supply (B)", mechanical_exhaust: "Mechanical exhaust (C)", balanced_hr: "Balanced with heat recovery (D)", hybrid: "Mechanical and natural" },
};

const REASONS = {
  nl: { comfort: "comfortperiode", eco: "buiten comforttijd", preheat: "voorverwarmen", coast: "uitlopen, verwarming eerder terug", window_open: "raam open", no_schedule: "schema niet beschikbaar", thermostat_unavailable: "thermostaat niet bereikbaar", not_configured: "nog geen comforttijd of thermostaat: maak hieronder een weekschema", manual_change: "handmatige wijziging", presence: "iemand aanwezig", absent: "al een tijd niemand aanwezig", daily_limit: "daglimiet bereikt" },
  en: { comfort: "comfort period", eco: "outside comfort time", preheat: "preheating", coast: "coasting, heating back early", window_open: "window open", no_schedule: "schedule unavailable", thermostat_unavailable: "thermostat unavailable", not_configured: "no comfort time or thermostat yet: create a weekly schedule below", manual_change: "manual change", presence: "someone present", absent: "nobody present for a while", daily_limit: "daily limit reached" },
};

const PROVENANCE = {
  nl: { measured: "gemeten", calculated: "berekend", estimated: "geschat", configured: "opgegeven" },
  en: { measured: "measured", calculated: "calculated", estimated: "estimated", configured: "user-provided" },
};
const CONFIDENCE = {
  nl: { high: "hoog", medium: "middel", low: "laag", insufficient: "onvoldoende data" },
  en: { high: "high", medium: "medium", low: "low", insufficient: "insufficient data" },
};

/* label, help text and (optional) interpretation per metric */
const METRICS = {
  nl: {
    gas_today: ["Gasverbruik vandaag", "Totaal gasverbruik sinds middernacht volgens je gasmeter, inclusief warm water en koken."],
    heating_gas_today: ["Verwarmingsgas vandaag", "Het deel van het gas dat waarschijnlijk naar verwarming ging. Uren zonder warmtevraag in alle ruimtes tellen als warm water en koken; dat basisverbruik wordt van de verwarmingsuren afgetrokken."],
    heating_cost_today: ["Verwarmingskosten vandaag", "Verwarmingsgas vandaag × gasprijs."],
    heating_cost_month: ["Verwarmingskosten deze maand", "Verwarmingsgas deze maand × gasprijs."],
    gas_cost_month: ["Totale gaskosten deze maand", "Al het gas deze maand × gasprijs, dus ook warm water en koken."],
    heat_cost_per_kwh: ["Kosten per kWh warmte", "Wat één kWh warmte in huis kost met jouw warmtebron, rendement en tarief. Handig om warmtebronnen te vergelijken."],
    breakeven_cop: ["Omslagpunt COP", "Een warmtepomp of airco verwarmt goedkoper dan je ketel als zijn rendement (COP) hoger is dan dit getal. Bij vorst ligt de COP van een airco vaak rond 2 tot 3."],
    house_heat_loss: ["Warmteverlies woning", "Hoeveel watt je woning verliest per graad verschil tussen binnen en buiten. 200 W/K betekent: bij 20 °C binnen en 0 °C buiten verlies je 4.000 W. Lager is beter geïsoleerd."],
    season_cost: ["Geschatte stookkosten per seizoen", "Grove schatting op basis van het warmteverlies en een normaal stookseizoen. Gratis warmte van zon en mensen is niet meegerekend, dus dit is een bovengrens."],
    measured_savings_percent: ["Gemeten besparing", "Hoeveel minder gas je gebruikt sinds je de automatische regeling aanzette, vergeleken met wat je huis bij hetzelfde weer daarvoor gebruikte. Andere veranderingen (meer thuis, ander schema) tellen ook mee."],
    measured_savings_gas: ["Gemeten besparing (gas)", "Bespaard gas sinds de regeling aan staat, gecorrigeerd voor het weer."],
    measured_savings_cost: ["Gemeten besparing (geld)", "Bespaard gas sinds de regeling aan staat × gasprijs."],
    savings_potential: ["Besparingspotentieel", "Optelsom van adviezen waarvan de besparing in euro's te onderbouwen is."],
    heating_rate: ["Opwarmsnelheid", "Hoeveel graden per uur de kamer opwarmt nadat de verwarming aangaat (mediaan). Een radiator haalt meestal 1 à 3 °C per uur. Hogere waarden zijn verdacht en worden uitgesloten."],
    cooling_rate: ["Afkoelsnelheid", "Hoeveel graden per uur de kamer afkoelt in de eerste drie uur nadat de verwarming uitgaat."],
    heatup_time: ["Opwarmtijd", "Hoe lang het gemiddeld duurt tot de doeltemperatuur bereikt is."],
    recovery_minutes_per_degree: ["Hersteltijd per graad", "Hoeveel minuten het kost om één graad terug te winnen na een verlaging. Handig om te bepalen hoe vroeg je de verwarming moet aanzetten."],
    time_constant: ["Thermische tijdconstante", "Hoe traag de kamer reageert. Na deze tijd is ongeveer 63 % van het verschil met de evenwichtstemperatuur weggezakt. Lang betekent: de kamer houdt warmte goed vast."],
    equilibrium_offset: ["Warmte uit rest van woning", "Hoeveel graden de kamer boven de buitentemperatuur blijft als hij zelf niet verwarmd wordt. Een hoog getal betekent dat warmte uit andere kamers binnenkomt."],
    stability: ["Temperatuurstabiliteit", "Hoeveel de temperatuur schommelt (standaardafwijking) zolang de thermostaat op dezelfde stand staat. Onder 0,3 °C is zeer stabiel, boven 0,7 °C onrustig."],
    setpoint_deviation: ["Afwijking van doeltemperatuur", "Gemiddeld verschil tussen gemeten temperatuur en de ingestelde doeltemperatuur. Positief: warmer dan ingesteld."],
    overshoot: ["Doorschieting", "Hoeveel graden de kamer boven de doeltemperatuur uitkomt nadat hij is opgewarmd."],
    heating_hours_per_day: ["Verwarmingsuren per dag", "Hoe lang er per dag warmtevraag is in deze kamer. Dit is tijd, geen energie."],
    window_open_heating_minutes: ["Verwarmen met open raam", "Minuten waarin de kamer warmte vroeg terwijl een raam of deur openstond."],
    indoor_outdoor_slope: ["Gevoeligheid voor buitentemperatuur", "Hoeveel graden de kamer meebeweegt per graad verandering buiten. Dicht bij 0: de thermostaat houdt het goed vast."],
    heat_loss_coefficient: ["Warmteverlies ruimte", "Watt per graad temperatuurverschil. Alleen te meten als deze ruimte elektrisch verwarmd wordt met een vermogensmeter."],
    humidity_comfort: ["Tijd met gezonde luchtvochtigheid", "Hoeveel procent van de tijd de luchtvochtigheid tussen 40 en 60 % lag. Daaronder is de lucht droog (droge ogen en keel, voelt kouder), daarboven vochtig (benauwd, huisstofmijt, schimmel)."],
    mould_risk_hours: ["Schimmelrisico op koude plekken", "Hoeveel uur per koude dag het koudste oppervlak, zoals een raamkozijn of de hoek van een buitenmuur, naar schatting boven 80 % luchtvochtigheid komt. Blijft dat langer zo, dan kan schimmel groeien. 0 is ideaal. De oppervlaktetemperatuur wordt geschat uit binnen- en buitentemperatuur en het isolatieniveau van je woning."],
    min_safe_temperature: ["Laagste veilige kamertemperatuur", "Hoe ver je deze kamer kunt laten afkoelen zonder schimmelrisico op koude plekken, bij het gebruikelijke vocht in deze kamer en een koude nacht. Lager besparen kan, maar ventileer dan meer."],
    ventilation_effect: ["Effect ventilatie op warmteverlies", "Hoeveel sneller de kamer warmte verliest als de ventilatie hoog staat dan als hij laag staat, gecorrigeerd voor de buitentemperatuur. +30 % betekent: bij hoge ventilatie koelt de kamer 30 % sneller af. Deuren, zon en andere kamers spelen ook mee, daarom is de zekerheid nooit hoog."],
  },
  en: {
    gas_today: ["Gas today", "Total gas use since midnight according to your gas meter, including hot water and cooking."],
    heating_gas_today: ["Heating gas today", "The part of the gas that most likely went to heating. Hours without heat demand in any room count as hot water/cooking; that baseline is subtracted from heating hours."],
    heating_cost_today: ["Heating cost today", "Heating gas today × gas price."],
    heating_cost_month: ["Heating cost this month", "Heating gas this month × gas price."],
    gas_cost_month: ["Total gas cost this month", "All gas this month × gas price, including hot water and cooking."],
    heat_cost_per_kwh: ["Cost per kWh of heat", "What one kWh of heat costs with your heat source, efficiency and tariff."],
    breakeven_cop: ["Break-even COP", "A heat pump or air conditioner heats cheaper than your boiler when its COP is above this number."],
    house_heat_loss: ["House heat loss", "Watts lost per degree difference between inside and outside. 200 W/K means 4,000 W at 20 °C inside and 0 °C outside. Lower is better insulated."],
    season_cost: ["Estimated season heating cost", "Rough estimate from the heat loss and a typical heating season. Free heat from sun and people is ignored, so this is an upper estimate."],
    measured_savings_percent: ["Measured saving", "How much less gas you use since automatic control was switched on, compared with what the home used before in the same weather. Other changes also count."],
    measured_savings_gas: ["Measured saving (gas)", "Gas saved since control was switched on, corrected for the weather."],
    measured_savings_cost: ["Measured saving (money)", "Gas saved since control was switched on × gas price."],
    savings_potential: ["Savings potential", "Sum of recommendations whose saving can be expressed in money."],
    heating_rate: ["Heating rate", "Degrees per hour the room warms after heating starts (median). Radiators usually manage 1–3 °C per hour; higher values are suspicious and excluded."],
    cooling_rate: ["Cooling rate", "Degrees per hour the room cools during the first three hours after heating stops."],
    heatup_time: ["Heat-up time", "How long it typically takes to reach the setpoint."],
    recovery_minutes_per_degree: ["Recovery time per degree", "Minutes needed to regain one degree after a setback."],
    time_constant: ["Thermal time constant", "How slowly the room reacts. After this time about 63 % of the difference to the equilibrium has gone. Longer means the room holds heat well."],
    equilibrium_offset: ["Heat from rest of house", "How many degrees the room stays above outdoor temperature when it is not heated itself."],
    stability: ["Temperature stability", "How much the temperature fluctuates (standard deviation) while the setpoint is unchanged. Below 0.3 °C is very stable, above 0.7 °C restless."],
    setpoint_deviation: ["Deviation from setpoint", "Average difference between measured temperature and setpoint. Positive: warmer than set."],
    overshoot: ["Overshoot", "How far the room goes above the setpoint after heating up."],
    heating_hours_per_day: ["Heating hours per day", "Time per day with heat demand in this room. Time, not energy."],
    window_open_heating_minutes: ["Heating with window open", "Minutes the room requested heat while a window or door was open."],
    indoor_outdoor_slope: ["Sensitivity to outdoor temperature", "How many degrees the room follows per degree change outside."],
    heat_loss_coefficient: ["Room heat loss", "Watts per degree difference. Only measurable for rooms heated electrically with a power meter."],
    humidity_comfort: ["Time with healthy humidity", "Share of time humidity was between 40 and 60 %. Below is dry (dry eyes and throat, feels colder), above is humid (stuffy, dust mites, mould)."],
    mould_risk_hours: ["Mould risk on cold surfaces", "Hours per cold day the coldest surface (window frame, outer-wall corner) is estimated above 80 % humidity. If that lasts, mould can grow. 0 is ideal. Surface temperature is estimated from indoor and outdoor temperature and your insulation level."],
    min_safe_temperature: ["Lowest safe room temperature", "How far this room can cool without mould risk on cold surfaces, with its usual moisture on a cold night. Going lower is possible if you ventilate more."],
    ventilation_effect: ["Ventilation effect on heat loss", "How much faster the room loses heat with high ventilation than with low ventilation, corrected for outdoor temperature. Doors, sun and other rooms also play a role, so certainty is never high."],
  },
};

const UNKNOWN_HELP = {
  nl: {
    house_heat_loss: "Dit wordt berekend uit minstens 10 dagen gasverbruik naast de binnen- en buitentemperatuur. Daarvoor moeten alle verwarmde ruimtes zijn toegevoegd, met een temperatuursensor die statistieken bijhoudt (bijvoorbeeld sensor.<ruimte>_temperatuur van Tado). Weet je de waarde al uit een energieadvies? Vul hem in bij Instellingen → Apparaten en diensten → Heating Optimizer → Opties.",
    heat_loss_coefficient: "Bij cv-verwarming is niet te meten hoeveel warmte deze ene kamer krijgt: de gasmeter meet het hele huis. Alleen bij elektrische verwarming met een vermogensmeter in deze ruimte kan dit worden berekend.",
    season_cost: "Hiervoor is het warmteverlies van de woning nodig (gemeten of zelf ingevuld).",
    measured_savings_percent: "Dit wordt berekend zodra de automatische regeling minstens een week op Actief staat, en er van daarvoor minstens 10 stookdagen met gasmeter- en buitentemperatuurdata zijn.",
    savings_potential: "Geen van de huidige adviezen heeft een besparing die met je metingen in euro's te onderbouwen is. Liever geen getal dan een verzonnen getal.",
    humidity_comfort: "Kies bij deze ruimte een luchtvochtigheidssensor, of een thermostaat die luchtvochtigheid meet (Tado doet dat). Er is minstens 24 uur data nodig.",
    mould_risk_hours: "Hiervoor zijn luchtvochtigheid, een buitentemperatuursensor en minstens een dag koud weer nodig.",
    min_safe_temperature: "Hiervoor zijn luchtvochtigheid, een buitentemperatuursensor en minstens een dag koud weer nodig.",
    ventilation_effect: "Kies bij deze ruimte (Instellingen → Apparaten en diensten → Heating Optimizer → ruimte → opnieuw configureren) een entiteit die de ventilatiestand laat zien. Daarna zijn afkoelperiodes nodig met zowel lage als hoge ventilatie.",
    heating_rate: "Er is nog geen betrouwbare opwarmperiode gevonden. Periodes waarin de sensor onwaarschijnlijk snel stijgt (bijvoorbeeld een sensor op de radiator) tellen bewust niet mee.",
  },
  en: {
    house_heat_loss: "Calculated from at least 10 days of gas use versus indoor and outdoor temperature. All heated rooms must be added, with a temperature sensor that keeps statistics. Know the value from an energy report? Enter it in the integration options.",
    heat_loss_coefficient: "With central heating the heat delivered to one room cannot be measured: the gas meter measures the whole house. Only electric heating with a power meter in this room allows it.",
    season_cost: "Needs the house heat loss (measured or entered by you).",
    savings_potential: "None of the current recommendations has a saving that can be backed in money by your measurements.",
    heating_rate: "No reliable heat-up period found yet. Periods where the sensor rises implausibly fast (e.g. a sensor on the radiator) are deliberately excluded.",
  },
};

const NOTES_NL = [
  [/^No reliable heating periods found/, "Nog geen betrouwbare opwarmperiode gevonden."],
  [/^No completed heat-up periods found/, "Nog geen volledige opwarmperiode gevonden."],
  [/^No free-cooling periods found/, "Nog geen periode gevonden waarin de kamer vrij afkoelt."],
  [/^No cooling period fits the RC model well enough/, "Geen afkoelperiode past goed genoeg bij het model."],
  [/^Needs cooling periods with a fitted equilibrium and an outdoor sensor/, "Vereist afkoelperiodes en een buitentemperatuursensor."],
  [/^Less than 2 h with a held setpoint/, "Minder dan 2 uur met een constante doeltemperatuur."],
  [/^No thermostat\/setpoint history configured/, "Geen thermostaat of doeltemperatuur ingesteld voor deze ruimte."],
  [/^No heat-demand or hvac_action data/, "Geen gegevens over warmtevraag."],
  [/^Needs window sensors and heat-demand data/, "Vereist raamsensoren en warmtevraag."],
  [/^Needs ≥24 h of hourly indoor and outdoor statistics/, "Vereist minstens 24 uur statistieken van binnen- en buitentemperatuur (kies een temperatuursensor met statistieken)."],
  [/^Only available for rooms with a metered electric heater/, "Alleen bij elektrische verwarming met vermogensmeter."],
  [/^Needs ≥10 days with heating and temperature data \((\d+)\)/, "Vereist minstens 10 dagen met verwarmings- en temperatuurdata (nu $1)."],
  [/^Outdoor temperature varied too little/, "De buitentemperatuur varieerde te weinig."],
  [/^Energy signature fit too weak/, "Het verband tussen gasverbruik en temperatuur is (nog) te zwak."],
  [/^Needs a house heat-loss estimate and prices/, "Vereist het warmteverlies van de woning en de prijzen."],
  [/^No recommendation with a quantified saving yet/, "Nog geen advies met een onderbouwde besparing in euro's."],
  [/^Heat demand unknown: add rooms/, "Warmtevraag onbekend: voeg ruimtes toe met een thermostaat of warmtevraag."],
  [/^No gas meter configured/, "Geen gasmeter ingesteld."],
  [/^Time with active heat request; not equal to energy/, "Tijd met warmtevraag; dit is geen energie."],
  [/^Gas in hours with heat demand minus median non-heating use/, "Gas in uren met warmtevraag, min het gebruikelijke verbruik voor warm water en koken."],
  [/^All gas use incl\. hot water and cooking/, "Al het gas, inclusief warm water en koken."],
  [/^Per kWh useful heat; uses configured efficiency/, "Per kWh warmte; met het ingestelde rendement."],
  [/^Heat pump\/airco COP above which electric heating is cheaper than the boiler/, "Boven deze COP is verwarmen met warmtepomp of airco goedkoper dan de ketel."],
  [/^Provided by the user/, "Door jou ingevuld; wordt vervangen door de gemeten waarde zodra er genoeg data is."],
  [/^1R1C model, mean R² ([\d.]+)/, "Eenvoudig thermisch model, gemiddelde fit R² $1."],
  [/^Equilibrium temperature without own heating minus outdoor temperature.*/, "Evenwichtstemperatuur zonder eigen verwarming min de buitentemperatuur."],
  [/^Share of time with humidity between (\d+) and (\d+) %/, "Deel van de tijd met luchtvochtigheid tussen $1 en $2 %."],
  [/^Hours per day the coldest surface is estimated at ≥(\d+) % humidity \(surface factor f=([\d.]+).*/, "Uren per dag dat het koudste oppervlak naar schatting ≥$1 % vochtig is (oppervlaktefactor f=$2, uit het isolatieniveau)."],
  [/^Lowest room temperature that keeps the coldest surface below (\d+) % humidity on a cold night \(([-\d.]+) °C outside\) with typical moisture \(dew point ([-\d.]+) °C\), f=([\d.]+)\. Above normal comfort/, "Laagste kamertemperatuur waarbij het koudste oppervlak onder $1 % vochtigheid blijft, op een koude nacht ($2 °C buiten) met het gebruikelijke vocht (dauwpunt $3 °C), f=$4. Dat is warmer dan normaal comfort: de lucht is te vochtig om dit met stoken op te lossen, verlaag liever de luchtvochtigheid."],
  [/^Lowest room temperature that keeps the coldest surface below (\d+) % humidity on a cold night \(([-\d.]+) °C outside\) with typical moisture \(dew point ([-\d.]+) °C\), f=([\d.]+)/, "Laagste kamertemperatuur waarbij het koudste oppervlak onder $1 % vochtigheid blijft, op een koude nacht ($2 °C buiten) met het gebruikelijke vocht (dauwpunt $3 °C), f=$4."],
  [/^No humidity sensor for this room/, "Geen luchtvochtigheidsmeting voor deze ruimte."],
  [/^Needs at least 24 h of humidity data/, "Vereist minstens 24 uur luchtvochtigheidsdata."],
  [/^Needs an outdoor sensor and at least 24 h of cold weather/, "Vereist een buitentemperatuursensor en minstens 24 uur koud weer."],
  [/^Automatic control has not been switched to active yet/, "De automatische regeling heeft nog niet op Actief gestaan."],
  [/^Needs ≥(\d+) heating days before control was activated \((\d+)\)/, "Vereist minstens $1 stookdagen van vóór de regeling (nu $2)."],
  [/^Needs ≥(\d+) days with control active \((\d+)\)/, "Vereist minstens $1 dagen met de regeling actief (nu $2)."],
  [/^Baseline does not follow the weather well enough/, "Het verbruik van vóór de regeling volgt het weer te slecht voor een betrouwbare vergelijking."],
  [/^(\d+) days with control vs\. weather-normalised baseline of (\d+) days \(R²=([\d.]+)\).*/, "$1 dagen met regeling tegenover een voor het weer gecorrigeerde basis van $2 dagen (R² $3). Andere veranderingen in huis tellen ook mee."],
  [/^Choose a ventilation entity for this room/, "Kies een entiteit voor de ventilatiestand van deze ruimte."],
  [/^No ventilation entity configured/, "Geen ventilatie-entiteit ingesteld."],
  [/^Ventilation level did not change/, "De ventilatiestand veranderde niet in de geanalyseerde periode."],
  [/^Needs cooling periods with both low and high ventilation \(found (\d+) low, (\d+) high\)/, "Vereist afkoelperiodes met zowel lage als hoge ventilatie (nu $1 laag, $2 hoog)."],
  [/^Heat-loss rate with high vs low ventilation.*\((\d+) high, (\d+) low periods\)/, "Warmteverlies bij hoge versus lage ventilatie, gecorrigeerd voor buitentemperatuur ($1 hoog, $2 laag)."],
  [/^Too few hours without heat demand/, "Te weinig uren zonder warmtevraag om warm water en koken te scheiden."],
];

const ISSUE_TEXT = {
  nl: {
    flatline: "Waarde veranderde lange tijd niet (sensor mogelijk vastgelopen)",
    implausible_step: "Onwaarschijnlijk snelle temperatuursprong",
    implausible_heating_rate: "Opwarmsnelheid sneller dan mogelijk voor een kamer",
    gap: "Periode zonder geldige meting",
    out_of_range: "Waarden buiten het realistische bereik",
    counter_reset: "Meterstand is gereset",
    counter_decrease: "Meterstand daalde (genegeerd)",
    no_history: "Geen opgeslagen historie gevonden",
    no_statistics: "Geen langetermijnstatistieken",
    no_temperature: "Geen temperatuurdata",
    negative_change: "Negatief uurverbruik genegeerd",
    no_rooms: "Nog geen ruimtes ingesteld",
  },
  en: {},
};

const GLOSSARY = {
  nl: [
    ["°C bij verschillen", "Waar een verschil tussen twee temperaturen staat (stabiliteit, doorschieting, afwijking), betekent bijvoorbeeld 0,3 °C: drie tiende graad verschil. In oudere versies stond hier K (kelvin); een verschil van 1 K is precies 1 °C."],
    ["Gemeten, berekend, geschat, opgegeven", "Gemeten komt rechtstreeks van een meter. Berekend is rechtstreeks afgeleid van metingen. Geschat hangt af van een model of aanname. Opgegeven heb je zelf ingevuld."],
    ["Zekerheid ●●●", "Hoe zeker de waarde is: drie bolletjes is hoge betrouwbaarheid, twee middel, één laag. Het zegt niets over of een bedrag hoog of laag is, alleen hoeveel data de waarde onderbouwt. Bij onvoldoende data toont Heating Optimizer bewust geen getal."],
    ["Bandbreedte", "De laagste en hoogste waarde die met de data verenigbaar is. Hoe smaller, hoe zekerder."],
    ["W/K", "Watt per kelvin: hoeveel vermogen een woning of kamer verliest per graad verschil tussen binnen en buiten."],
    ["COP", "Coefficient of Performance: hoeveel kWh warmte een warmtepomp of airco maakt uit 1 kWh stroom."],
    ["Tijdconstante", "Maat voor de traagheid van een ruimte. Een kamer met een tijdconstante van 10 uur koelt langzaam af; bij 3 uur gaat het snel."],
    ["Luchtvochtigheid en dauwpunt", "Relatieve luchtvochtigheid zegt hoeveel procent van het maximale vocht de lucht bij deze temperatuur bevat. Koelt dezelfde lucht af, dan stijgt dat percentage. Bij het dauwpunt is het 100 % en condenseert water, bijvoorbeeld op een koud raam. Vocht verandert de opwarm- of afkoelsnelheid van een kamer nauwelijks: muren en meubels bevatten veel meer warmte dan de lucht."],
    ["Compensatie met kamersensor", "Een radiatorknop meet vlak bij de radiator, en soms achter een gordijn bij het raam. Tijdens het verwarmen meet hij te warm, met de verwarming uit vaak te koud. Heating Optimizer beslist daarom op basis van de kamersensor en stuurt de thermostaat een doeltemperatuur plus het meetverschil. Moet de kamer 18 °C zijn, meet de kamer 16,5 °C en de knop 19 °C, dan krijgt de knop 20,5 °C. Zo sluit hij pas als de kamer warm is."],
    ["Schimmelgrens 80 %", "Schimmel kan groeien als een oppervlak langere tijd 80 % luchtvochtigheid of meer heeft. Koude plekken (raamkozijnen, hoeken van buitenmuren) bereiken dat eerder dan de kamerlucht."],
  ],
  en: [
    ["°C for differences", "Where a difference between temperatures is shown (stability, overshoot, deviation), 0.3 °C means three tenths of a degree difference. Earlier versions showed K (kelvin); a difference of 1 K equals 1 °C."],
    ["Measured, calculated, estimated, user-provided", "Measured comes straight from a meter. Calculated is derived directly from measurements. Estimated depends on a model or assumption. User-provided you entered yourself."],
    ["Certainty ●●●", "How sure the value is: three dots is high confidence, two medium, one low. It says nothing about whether an amount is high or low, only how much data supports it. With insufficient data no number is shown on purpose."],
    ["Range", "Lowest and highest value consistent with the data."],
    ["W/K", "Watts per kelvin: power lost per degree difference between inside and outside."],
    ["COP", "Coefficient of Performance: kWh of heat a heat pump makes from 1 kWh of electricity."],
    ["Time constant", "How slowly a room reacts. 10 hours: cools slowly; 3 hours: cools fast."],
    ["Humidity and dew point", "Relative humidity is the share of the maximum moisture air can hold at its temperature. When the same air cools, the percentage rises; at the dew point it reaches 100 % and water condenses, e.g. on a cold window. Humidity barely changes how fast a room heats or cools: walls and furniture hold far more heat than the air."],
    ["Room-sensor compensation", "A radiator thermostat measures next to the radiator, sometimes behind a curtain near the window: too warm while heating, often too cold otherwise. Heating Optimizer decides from the room sensor and sends the thermostat the target plus the measurement difference, so it closes only when the room is warm."],
    ["Mould threshold 80 %", "Mould can grow when a surface stays at 80 % humidity or more for long. Cold spots (window frames, outer-wall corners) get there sooner than the room air."],
  ],
};

const GROUPS = {
  nl: [
    ["Comfort", ["setpoint_deviation", "stability", "overshoot", "heating_hours_per_day", "window_open_heating_minutes"]],
    ["Opwarmen en afkoelen", ["heating_rate", "heatup_time", "recovery_minutes_per_degree", "cooling_rate", "time_constant", "equilibrium_offset", "indoor_outdoor_slope", "heat_loss_coefficient", "ventilation_effect"]],
    ["Luchtvochtigheid", ["humidity_comfort", "mould_risk_hours", "min_safe_temperature"]],
  ],
  en: [
    ["Comfort", ["setpoint_deviation", "stability", "overshoot", "heating_hours_per_day", "window_open_heating_minutes"]],
    ["Heating up and cooling down", ["heating_rate", "heatup_time", "recovery_minutes_per_degree", "cooling_rate", "time_constant", "equilibrium_offset", "indoor_outdoor_slope", "heat_loss_coefficient", "ventilation_effect"]],
    ["Humidity", ["humidity_comfort", "mould_risk_hours", "min_safe_temperature"]],
  ],
};

const HOME_ORDER = [
  "heating_cost_today", "heating_cost_month", "gas_today", "heating_gas_today", "gas_cost_month",
  "heat_cost_per_kwh", "breakeven_cop", "house_heat_loss", "season_cost", "savings_potential",
  "measured_savings_percent", "measured_savings_gas", "measured_savings_cost",
];
const ROOM_ORDER = [
  "heating_rate", "cooling_rate", "heatup_time", "recovery_minutes_per_degree", "time_constant",
  "equilibrium_offset", "stability", "setpoint_deviation", "overshoot", "heating_hours_per_day",
  "window_open_heating_minutes", "indoor_outdoor_slope", "heat_loss_coefficient", "ventilation_effect",
  "humidity_comfort", "mould_risk_hours", "min_safe_temperature",
];

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

class HeatingOptimizerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._error = null;
    this._loading = false;
    this._refreshing = false;
    this._openRooms = new Set();
    this._openSched = new Set();
    this._schedDraft = {};
    this._charts = {};
    this._timer = null;
    try {
      this._tab = localStorage.getItem("ho_tab") || "overview";
      this._showAll = localStorage.getItem("ho_show_all") === "1";
    } catch (e) {
      this._tab = "overview";
      this._showAll = false;
    }
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._render();
      this._load();
    } else {
      this._updateMenuButton();
      // live room header (current/target temperature, heating, ventilation)
      clearTimeout(this._liveTimer);
      this._liveTimer = setTimeout(() => this._updateLive(), 500);
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._updateMenuButton();
  }

  set panel(panel) {
    this._panel = panel;
  }

  connectedCallback() {
    this._timer = setInterval(() => this._load(), 60000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  get _lang() {
    const l = (this._hass?.language || "en").split("-")[0];
    return I18N[l] ? l : "en";
  }

  _t(key) {
    return I18N[this._lang][key] ?? I18N.en[key] ?? key;
  }

  async _load() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    try {
      const data = await this._hass.callWS({ type: "heating_optimizer/result" });
      const key = JSON.stringify(data);
      this._error = null;
      this._loading = false;
      // Re-render only when the analysis changed, so opened sections stay open.
      if (key === this._dataKey) return;
      if (this.shadowRoot?.activeElement?.tagName === "INPUT") return; // user is typing; try next round
      this._dataKey = key;
      this._data = data;
      // unchanged copies of saved schedules are rebuilt from the new data
      for (const [id, d] of Object.entries(this._schedDraft)) if (d._clean) delete this._schedDraft[id];
      this._charts = {};
    } catch (err) {
      this._error = err?.message || String(err);
    }
    this._loading = false;
    this._render();
  }

  async _refresh() {
    if (this._refreshing) return;
    this._refreshing = true;
    this._render();
    try {
      await this._hass.callService("heating_optimizer", "refresh", {});
    } catch (err) {
      this._error = err?.message || String(err);
    }
    setTimeout(async () => {
      this._refreshing = false;
      await this._load();
    }, 4000);
  }

  _fmtNumber(value, digits) {
    return new Intl.NumberFormat(this._hass?.locale?.language || this._lang, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);
  }

  _fmtValue(key, v, currency) {
    if (!v || v.value === null || v.value === undefined) return null;
    const val = v.value;
    const unit = v.unit;
    if (unit === "EUR") return new Intl.NumberFormat(this._lang, { style: "currency", currency: currency || "EUR" }).format(val);
    if (unit === "EUR/kWh") return `${new Intl.NumberFormat(this._lang, { style: "currency", currency: currency || "EUR", minimumFractionDigits: 3 }).format(val)}/kWh`;
    if (unit === "EUR/year") return `${new Intl.NumberFormat(this._lang, { style: "currency", currency: currency || "EUR", maximumFractionDigits: 0 }).format(val)}/${this._lang === "nl" ? "jaar" : "year"}`;
    if (unit === "h" && key === "time_constant") {
      const h = Math.floor(val);
      const m = Math.round((val - h) * 60);
      return this._lang === "nl" ? `${h} u ${m} min` : `${h} h ${m} min`;
    }
    if (unit === "min" && val >= 90) return this._lang === "nl" ? `${this._fmtNumber(val / 60, 1)} uur` : `${this._fmtNumber(val / 60, 1)} h`;
    const shown = unit === "K" ? "°C" : unit;
    const digits = ["m³"].includes(unit) ? 3 : ["min", "W/K", "min/°C", "%"].includes(unit) ? 0 : Math.abs(val) < 10 ? 2 : 1;
    const display = {
      "h/d": this._lang === "nl" ? "uur per dag" : "h/day",
      "°C/h": this._lang === "nl" ? "°C per uur" : "°C/h",
      "min/°C": this._lang === "nl" ? "min per °C" : "min/°C",
    }[shown] || shown || "";
    return `${this._fmtNumber(val, digits)} ${display}`.trim();
  }

  _note(text) {
    if (!text) return "";
    if (this._lang !== "nl") return text;
    return text
      .split("; ")
      .map((part) => {
        for (const [re, nl] of NOTES_NL) {
          const full = new RegExp(`${re.source}.*$`);
          if (full.test(part)) return part.replace(full, nl);
        }
        return part;
      })
      .join(" ")
      .replace(/(\d)\.(\d)/g, "$1,$2");
  }

  /* How sure we are, shown as 1-3 dots. Deliberately no "low/high" word next
     to a number: "estimated · low" next to a cost reads as "low cost". */
  _certainty(level) {
    const n = { high: 3, medium: 2, low: 1 }[level] ?? 0;
    const c = CONFIDENCE[this._lang][level] || level;
    const dots = [1, 2, 3].map((i) => `<i class="dot ${i <= n ? `on ${esc(level)}` : ""}"></i>`).join("");
    return `<span class="cert" title="${esc(this._t("confidence"))}: ${esc(c)}">${esc(this._t("certainty"))} ${dots}</span>`;
  }

  _badge(v) {
    if (!v) return "";
    const p = PROVENANCE[this._lang][v.provenance] || v.provenance;
    return `<span class="tags"><span class="prov">${esc(p)}</span>${this._certainty(v.confidence)}</span>`;
  }

  _samplesText(key, n) {
    const hoursKeys = ["humidity_comfort", "mould_risk_hours"];
    if (hoursKeys.includes(key)) return `${this._t("samples")} ${n} ${this._lang === "nl" ? "uur data" : "hours of data"}`;
    return `${this._t("samples")} ${n} ${this._t("periods")}`;
  }

  _metricRow(key, v, currency) {
    const m = METRICS[this._lang][key] || METRICS.en[key] || [key, ""];
    const formatted = this._fmtValue(key, v, currency);
    const known = formatted !== null && v?.confidence !== "insufficient";
    const extra = [];
    if (known && v.low !== null && v.high !== null && v.low !== undefined && v.low !== v.high) {
      extra.push(`${this._t("range")}: ${esc(this._fmtValue(key, { ...v, value: v.low }, currency))} – ${esc(this._fmtValue(key, { ...v, value: v.high }, currency))}`);
    }
    if (known && v.samples) extra.push(this._samplesText(key, v.samples));
    const why = !known ? (UNKNOWN_HELP[this._lang][key] || UNKNOWN_HELP.en[key] || "") : "";
    return `
      <details class="metric">
        <summary>
          <span class="mlabel">${esc(m[0])}</span>
          <span class="mvalue ${known ? "" : "unknown"}">${known ? esc(formatted) : esc(this._t("unknown"))}</span>
          ${known ? this._badge(v) : ""}
        </summary>
        <div class="mhelp">
          <p>${esc(m[1])}</p>
          ${extra.length ? `<p class="muted">${extra.join(" · ")}</p>` : ""}
          ${v?.note ? `<p class="muted">${esc(this._note(v.note))}</p>` : ""}
          ${why ? `<p><strong>${esc(this._t("why"))}</strong> ${esc(why)}</p>` : ""}
        </div>
      </details>`;
  }

  _adviceCard(rec, currency) {
    const sav = rec.financial_saving?.value != null
      ? this._fmtValue("savings", rec.financial_saving, currency)
      : this._t("notQuantified");
    return `
      <details class="advice">
        <summary class="ahead">
          <ha-icon icon="mdi:lightbulb-on-outline"></ha-icon>
          <div>
            <div class="atitle">${esc(rec.title)}</div>
            ${rec.room ? `<div class="muted">${esc(this._t("room"))}: ${esc(rec.room)}</div>` : ""}
          </div>
          ${this._certainty(rec.confidence)}
          <span class="chev">▾</span>
        </summary>
        <dl>
          <dt>${esc(this._t("problem"))}</dt><dd>${esc(rec.problem)}</dd>
          <dt>${esc(this._t("cause"))}</dt><dd>${esc(rec.cause)}</dd>
          <dt>${esc(this._t("suggestion"))}</dt><dd>${esc(rec.suggestion)}</dd>
          <dt>${esc(this._t("comfort"))}</dt><dd>${esc(rec.comfort_impact)}</dd>
          <dt>${esc(this._t("saving"))}</dt><dd>${esc(sav)}</dd>
        </dl>
        ${rec.requires_installer ? `<div class="warn"><ha-icon icon="mdi:account-hard-hat"></ha-icon> ${esc(this._t("installer"))}</div>` : ""}
        <details class="evidence"><summary>${esc(this._t("evidence"))}</summary><pre>${esc(JSON.stringify(rec.evidence, null, 2))}</pre></details>
      </details>`;
  }

  _issueList(issues) {
    if (!issues || !issues.length) return `<p class="muted">${esc(this._t("noIssues"))}</p>`;
    const fmt = (iso) => (iso ? new Date(iso).toLocaleString(this._lang, { dateStyle: "short", timeStyle: "short" }) : "");
    return `<ul class="issues">${issues
      .map((i) => {
        const text = (ISSUE_TEXT[this._lang] || {})[i.code] || i.message;
        const when = i.start ? ` <span class="muted">(${esc(fmt(i.start))}${i.end ? ` – ${esc(fmt(i.end))}` : ""})</span>` : "";
        return `<li class="${esc(i.severity)}"><strong>${esc(text)}</strong>${when}<br><span class="muted">${esc(i.source)} · ${esc(i.message)}</span></li>`;
      })
      .join("")}</ul>`;
  }

  /* ------------------------------------------------------------ control UI */

  _reasonText(reason) {
    return (REASONS[this._lang] || REASONS.en)[reason] || reason;
  }

  _numInput(entity, value, step, min, max, unit) {
    if (!entity) return "";
    return `<span class="numwrap"><input class="num" type="number" data-act="num" data-entity="${esc(entity)}" value="${esc(value)}" step="${step}" min="${min}" max="${max}"><span class="unit">${esc(unit || "")}</span></span>`;
  }

  _controlSection(entry) {
    const c = entry.control;
    if (!c) return "";
    const modes = ["off", "shadow", "active"]
      .map((m) => `<button class="seg ${c.mode === m ? "act " + m : ""}" data-act="mode" data-val="${m}" data-entity="${esc(c.entities.mode || "")}">${esc(this._t("mode_" + m))}</button>`)
      .join("");
    const explain = this._t(`modeHelp_${c.mode}`);
    const log = (c.log || []).slice(0, 15).map((l) => {
      const when = new Date(l.time).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" });
      const what = l.action === "set" ? `→ ${this._fmtNumber(l.setpoint, 1)} °C` : this._t("log_" + l.action);
      return `<li><span class="muted">${esc(when)}</span> <b>${esc(l.room)}</b> ${esc(what)} <span class="muted">(${esc(this._reasonText(l.reason))})</span></li>`;
    }).join("");
    const configured = Object.values(c.rooms).filter((r) => this._hasComfortSource(r)).length;
    return `
      <section>
        <h2>${esc(this._t("control"))}</h2>
        <div class="card ctl">
          <div class="segs">${modes}</div>
          <p class="muted">${esc(explain)}</p>
          ${c.away ? `<p class="warnline">${esc(this._t("awayActive"))}</p>` : ""}
          ${configured === 0 ? `<p class="warnline">${esc(this._t("noSchedules"))}</p>` : ""}
          <details class="metric"><summary><span class="mlabel">${esc(this._t("controlSettings"))}</span></summary>
            <div class="mhelp settings">
              <label>${esc(this._t("maxTemp"))} ${this._numInput(c.entities.max_temperature, c.max_temperature, 0.5, 16, 25, "°C")}</label>
              <label>${esc(this._t("minInterval"))} ${this._numInput(c.entities.min_interval_min, c.min_interval_min, 5, 5, 120, "min")}</label>
              <label>${esc(this._t("maxChanges"))} ${this._numInput(c.entities.max_changes_per_day, c.max_changes_per_day, 5, 5, 500, "")}</label>
              <label>${esc(this._t("defaultPreheat"))} ${this._numInput(c.entities.default_preheat_min, c.default_preheat_min, 5, 0, 360, "min")}</label>
              <label>${esc(this._t("maxOffset"))} ${this._numInput(c.entities.max_offset, c.max_offset, 0.5, 0, 5, "°C")}</label>
              <p class="muted">${esc(this._t("tadoNote"))}</p>
            </div>
          </details>
          <div class="metric static"><span class="mlabel">${esc(this._t("changesToday"))}</span><span class="mvalue">${c.changes_today} / ${Math.round(c.max_changes_per_day)}</span></div>
          <details class="metric"><summary><span class="mlabel">${esc(this._t("actionLog"))} (${(c.log || []).length})</span></summary>
            <div class="mhelp">${log ? `<ul class="log">${log}</ul>` : `<p class="muted">${esc(this._t("noActions"))}</p>`}</div>
          </details>
        </div>
      </section>`;
  }

  _roomControl(room, entry) {
    const c = entry.control?.rooms?.[room.room_id];
    if (!c) return "";
    if (!this._hasComfortSource(c) && !this._schedDraft[room.room_id]) {
      return `<div class="rctl"><div class="rctlhead"><ha-icon icon="mdi:thermostat-auto"></ha-icon><b>${esc(this._t("control"))}</b></div><p class="muted">${esc(this._t("needSchedule"))}</p>${this._presenceBlock(room, c)}${this._schedEditor(room.room_id, c)}</div>`;
    }
    const d = c.decision;
    const mode = entry.control.mode;
    let status = "";
    if (c.paused_until) {
      const until = new Date(c.paused_until).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" });
      status = `<p class="warnline">${esc(this._t("pausedUntil"))} ${esc(until)} (${esc(this._reasonText(c.pause_reason))}) <button class="zbtn" data-act="resume" data-room="${esc(room.room_id)}">${esc(this._t("resume"))}</button></p>`;
    }
    let decision = mode === "off" ? this._t("noDecisionOff") : this._t("noDecision");
    if (d && d.setpoint != null) {
      const verb = mode === "active" && c.enabled ? this._t("setsNow") : this._t("wouldSet");
      decision = `${verb} <b>${esc(this._fmtNumber(d.setpoint, 1))} °C</b> · ${esc(this._reasonText(d.reason))}`;
      const extra = [];
      if (d.preheat_minutes != null) extra.push(`${this._t("preheat")}: ${d.preheat_minutes} min${d.learned ? "" : " (" + this._t("default") + ")"}`);
      if (d.coast_minutes != null) extra.push(`${this._t("coast")}: ${d.coast_minutes} min`);
      if (d.floor != null) extra.push(`${this._t("floor")}: ${this._fmtNumber(d.floor, 1)} °C`);
      if (extra.length) decision += `<br><span class="muted">${esc(extra.join(" · "))}</span>`;
      if (d.compensation === "applied" || d.compensation === "clamped") {
        const sign = d.offset >= 0 ? "+" : "−";
        decision += `<br><span class="comp">${esc(this._t("sendsThermostat"))} <b>${esc(this._fmtNumber(d.command, 1))} °C</b> (${esc(this._t("correction"))} ${sign}${esc(this._fmtNumber(Math.abs(d.offset), 1))} °C${d.compensation === "clamped" ? ", " + esc(this._t("clamped")) : ""})</span>`;
      } else if (c.room_sensor && d.compensation && d.compensation !== "off") {
        decision += `<br><span class="muted">${esc(this._t("comp_" + d.compensation))}</span>`;
      }
    } else if (d) {
      decision = esc(this._reasonText(d.reason));
    }
    const stateWord = c.schedule_state === "on" ? this._t("schedOn") : c.schedule_state === "off" ? this._t("schedOff") : this._t("schedUnknown");
    let sched;
    if (c.schedule_source === "times" && c.comfort_times) {
      const [a, b] = c.comfort_times;
      sched = a === b
        ? `${this._t("noComfortToday")} (${this._t("fromTimes")})`
        : `${a}–${b} ${this._t("fromTimes")} · ${this._t("nowWord")} ${stateWord}`;
    } else if (c.schedule_source === "presence") {
      sched = this._t("presenceOnly");
    } else if (c.schedule_source === "own") {
      sched = `${this._t("fromOwn")} · ${this._t("nowWord")} ${stateWord}`;
    } else if (c.schedule_source === "schedule" && c.schedule_state) {
      sched = `${this._t("fromSchedule")} ${c.schedule_name || c.schedule} · ${this._t("nowWord")} ${stateWord}`;
    } else if (!c.schedule_source) {
      sched = this._t("noSource");
    } else {
      sched = stateWord;
    }
    const probs = (c.comfort_problems || []).map((p) => this._t("prob_" + p));
    if (probs.length) probs.push(c.schedule_state ? this._t("probFallback") : this._t("probNone"));
    const next = c.schedule_next ? new Date(c.schedule_next).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }) : null;
    const probLine = probs.length ? `<p class="warnline">${esc(probs.join(" "))}</p>` : "";
    return `
      <div class="rctl">
        <div class="rctlhead">
          <ha-icon icon="mdi:thermostat-auto"></ha-icon><b>${esc(this._t("control"))}</b>
          <label class="tgl"><input type="checkbox" data-act="toggle" data-entity="${esc(c.entities.enabled || "")}" ${c.enabled ? "checked" : ""}><span>${esc(c.enabled ? this._t("on") : this._t("offWord"))}</span></label>
        </div>
        <p>${decision}</p>
        <p class="muted">${esc(this._t("comfortSource"))}: ${esc(sched)}${next ? ` · ${esc(this._t("nextChange"))} ${esc(next)}` : ""}</p>
        ${probLine}
        ${status}
        ${this._presenceBlock(room, c)}
        ${this._schedEditor(room.room_id, c)}
        <div class="settings inline">
          <label>${esc(this._t("comfortTemp"))} ${this._numInput(c.entities.comfort, c.comfort, 0.5, 12, 24, "°C")}</label>
          <label>${esc(this._t("ecoTemp"))} ${this._numInput(c.entities.eco, c.eco, 0.5, 10, 21, "°C")}</label>
          <label>${esc(this._t("allowedDrop"))} ${this._numInput(c.entities.allowed_drop, c.allowed_drop, 0.1, 0, 2, "°C")}</label>
        </div>
        ${c.room_sensor ? `<label class="tgl comptgl"><input type="checkbox" data-act="toggle" data-entity="${esc(c.entities.compensate || "")}" ${c.compensate ? "checked" : ""}><span>${esc(this._t("compensateLabel"))}</span></label>` : `<p class="muted">${esc(this._t("noRoomSensor"))}</p>`}
      </div>`;
  }


  _hasComfortSource(c) {
    return !!(c.schedule || (c.comfort_start_entity && c.comfort_end_entity) || c.own_schedule || c.presence?.heat_on_presence);
  }

  _presenceBlock(room, c) {
    const p = c.presence;
    if (!p) return "";
    const e = c.entities;
    const occ = p.occupied === true ? this._t("occYes") : p.occupied === false ? this._t("occNo") : this._t("occMaybe");
    const seen = p.last_seen ? new Date(p.last_seen).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }) : null;
    const st = this._hass?.states?.[p.sensor];
    const sensorOk = st && (st.state === "on" || st.state === "off");
    const bedroom = /slaap|bed/i.test(room.name || "") || /slaap|bed/i.test(room.area_id || "");
    return `
      <details class="metric" ${p.heat_on_presence || p.eco_on_absence ? "open" : ""}>
        <summary><span class="mlabel">${esc(this._t("presenceTitle"))}</span><span class="mvalue small">${esc(sensorOk ? occ : this._t("occUnknown"))}</span></summary>
        <div class="mhelp">
          <label class="tgl"><input type="checkbox" data-act="toggle" data-entity="${esc(e.heat_on_presence || "")}" ${p.heat_on_presence ? "checked" : ""}><span>${esc(this._t("heatOnPresence"))}</span></label>
          <label class="tgl"><input type="checkbox" data-act="toggle" data-entity="${esc(e.eco_on_absence || "")}" ${p.eco_on_absence ? "checked" : ""}><span>${esc(this._t("ecoOnAbsence"))}</span></label>
          <div class="settings inline">
            <label>${esc(this._t("presenceDelay"))} ${this._numInput(e.presence_delay, p.presence_delay, 1, 0, 60, "min")}</label>
            <label>${esc(this._t("absenceDelay"))} ${this._numInput(e.absence_delay, p.absence_delay, 5, 5, 480, "min")}</label>
          </div>
          <p class="muted">${esc(p.sensor)}${seen ? ` · ${esc(this._t("lastSeen"))} ${esc(seen)}` : ""}</p>
          ${p.heat_on_presence && !(c.schedule || (c.comfort_start_entity && c.comfort_end_entity) || c.own_schedule) ? `<p class="muted">${esc(this._t("presenceOnly"))}</p>` : ""}
          <p class="muted">${esc(this._t("presenceHelp"))}</p>
          ${bedroom ? `<p class="warnline">${esc(this._t("sleepWarning"))}</p>` : ""}
        </div>
      </details>`;
  }

  _ownSchedule(roomId) {
    return this._data?.entries?.[0]?.control?.rooms?.[roomId]?.own_schedule || null;
  }

  _schedWeek(roomId) {
    if (!this._schedDraft[roomId]) {
      const own = this._ownSchedule(roomId);
      if (!own) return null;
      this._schedDraft[roomId] = JSON.parse(JSON.stringify(own));
      this._schedDraft[roomId]._clean = true;
    }
    return this._schedDraft[roomId];
  }

  _schedDirty(roomId) {
    const d = this._schedDraft[roomId];
    return !!d && !d._clean;
  }

  _schedBar(week, day) {
    const min = (t) => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };
    const segs = [];
    for (const [a, b] of week[day]) {
      const s0 = min(a), e0 = min(b);
      segs.push([s0, e0 > s0 ? e0 : 1440]);
    }
    for (const [a, b] of week[(day + 6) % 7]) {
      const s0 = min(a), e0 = min(b);
      if (e0 <= s0 && e0 > 0) segs.push([0, e0]);
    }
    const ticks = [6, 12, 18].map((h) => `<i class="stick" style="left:${(h / 24) * 100}%"></i>`).join("");
    return `<div class="sbar">${ticks}${segs.map(([a, b]) => `<b style="left:${(a / 1440) * 100}%;width:${((b - a) / 1440) * 100}%"></b>`).join("")}</div>`;
  }

  _schedEditor(roomId, c) {
    const week = this._schedWeek(roomId);
    if (!week) {
      return `<p><button class="zbtn" data-act="sched-new" data-room="${esc(roomId)}">${esc(this._t("schedNew"))}</button></p>`;
    }
    const names = this._t("days").split(",");
    const r = esc(roomId);
    const rows = week.map((blocks, d) => `
      <div class="sday">
        <span class="dname">${esc(names[d])}</span>
        ${this._schedBar(week, d)}
        <div class="sblocks">
          ${blocks.map(([a, b], i) => `<span class="sblk"><input type="time" step="300" value="${esc(a)}" data-act="sched-time" data-room="${r}" data-day="${d}" data-idx="${i}" data-pos="0" aria-label="${esc(names[d])} start">–<input type="time" step="300" value="${esc(b)}" data-act="sched-time" data-room="${r}" data-day="${d}" data-idx="${i}" data-pos="1" aria-label="${esc(names[d])} end"><button class="xbtn" data-act="sched-del" data-room="${r}" data-day="${d}" data-idx="${i}" aria-label="remove">×</button></span>`).join("")}
          ${blocks.length < 6 ? `<button class="zbtn" data-act="sched-add" data-room="${r}" data-day="${d}">${esc(this._t("schedAdd"))}</button>` : ""}
        </div>
      </div>`).join("");
    const dirty = this._schedDirty(roomId);
    const timesFirst = c.comfort_start_entity && c.comfort_end_entity;
    return `
      <details class="metric sched" data-sched-room="${r}" ${this._openSched.has(roomId) || dirty ? "open" : ""}>
        <summary><span class="mlabel">${esc(this._t("weekSchedule"))}${dirty ? ` · <span class="warnline">${esc(this._t("schedUnsaved"))}</span>` : ""}</span></summary>
        <div class="mhelp">
          <p class="muted">${esc(this._t("schedHelp"))}</p>
          ${timesFirst ? `<p class="warnline">${esc(this._t("schedTimesFirst"))}</p>` : ""}
          ${rows}
          <div class="sactions">
            <button class="zbtn" data-act="sched-copy" data-room="${r}" data-target="work">${esc(this._t("schedCopyWork"))}</button>
            <button class="zbtn" data-act="sched-copy" data-room="${r}" data-target="all">${esc(this._t("schedCopyAll"))}</button>
          </div>
          <div class="sactions">
            <button class="zbtn act" data-act="sched-save" data-room="${r}" ${dirty ? "" : "disabled"}>${esc(this._t("schedSave"))}</button>
            ${dirty ? `<button class="zbtn" data-act="sched-discard" data-room="${r}">${esc(this._t("schedDiscard"))}</button>` : ""}
            <button class="zbtn" data-act="sched-remove" data-room="${r}">${esc(this._t("schedRemove"))}</button>
          </div>
        </div>
      </details>`;
  }

  async _schedAct(el) {
    const act = el.dataset.act;
    const roomId = el.dataset.room;
    const day = Number(el.dataset.day);
    const idx = Number(el.dataset.idx);
    if (act === "sched-new") {
      const work = [["06:30", "08:30"], ["17:00", "22:30"]];
      this._schedDraft[roomId] = [work, work, work, work, work, [["08:00", "23:00"]], [["08:00", "22:30"]]].map((d) => d.map((b) => [...b]));
      this._openSched.add(roomId);
      this._render();
      return;
    }
    const week = this._schedWeek(roomId);
    if (!week) return;
    const touch = () => { delete week._clean; };
    if (act === "sched-time") {
      if (!el.value) return;
      week[day][idx][Number(el.dataset.pos)] = el.value.slice(0, 5);
      touch();
      // update the bar and the save button without a full render (keeps focus)
      const row = el.closest(".sday");
      const bar = row?.querySelector(".sbar");
      if (bar) bar.outerHTML = this._schedBar(week, day);
      const det = el.closest("details.sched");
      const save = det?.querySelector('[data-act="sched-save"]');
      if (save) save.disabled = false;
      return;
    }
    if (act === "sched-add") {
      const last = week[day][week[day].length - 1];
      const start = last ? last[1] : "18:00";
      const [h, m] = start.split(":").map(Number);
      const end = `${String(Math.min(23, h + 2)).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
      week[day].push([start, end === start ? "23:55" : end]);
      touch();
    } else if (act === "sched-del") {
      week[day].splice(idx, 1);
      touch();
    } else if (act === "sched-copy") {
      const days = el.dataset.target === "work" ? [1, 2, 3, 4] : [1, 2, 3, 4, 5, 6];
      for (const d of days) week[d] = week[0].map((b) => [...b]);
      touch();
    } else if (act === "sched-discard") {
      delete this._schedDraft[roomId];
    } else if (act === "sched-save" || act === "sched-remove") {
      if (act === "sched-remove" && !window.confirm(this._t("schedRemoveConfirm"))) return;
      try {
        const clean = act === "sched-remove" ? null : week.map((d) => d.map((b) => [...b]));
        await this._hass.callWS({ type: "heating_optimizer/set_schedule", room_id: roomId, week: clean });
        delete this._schedDraft[roomId];
        this._error = null;
      } catch (err) {
        this._error = err?.message || String(err);
        window.alert(this._error);
      }
      this._dataKey = null;
      await this._load();
      return;
    }
    this._openSched.add(roomId);
    this._render();
  }

  async _act(el) {
    const act = el.dataset.act;
    if (act.startsWith("sched-")) return this._schedAct(el);
    try {
      if (act === "mode" && el.dataset.entity) {
        await this._hass.callService("select", "select_option", { entity_id: el.dataset.entity, option: el.dataset.val });
      } else if (act === "num" && el.dataset.entity && el.value !== "") {
        await this._hass.callService("number", "set_value", { entity_id: el.dataset.entity, value: Number(el.value) });
      } else if (act === "toggle" && el.dataset.entity) {
        await this._hass.callService("switch", el.checked ? "turn_on" : "turn_off", { entity_id: el.dataset.entity });
      } else if (act === "resume") {
        await this._hass.callWS({ type: "heating_optimizer/resume", room_id: el.dataset.room });
      }
    } catch (err) {
      this._error = err?.message || String(err);
    }
    setTimeout(() => this._load(), 400);
  }

  _roomState(room) {
    const st = (id) => (id ? this._hass.states[id] : null);
    const climate = st(room.sources.climate);
    const tempSensor = st(room.sources.temperature);
    let now = tempSensor ? parseFloat(tempSensor.state) : NaN;
    if (!Number.isFinite(now)) now = parseFloat(climate?.attributes?.current_temperature);
    let target = null;
    let off = false;
    if (climate) {
      off = climate.state === "off";
      target = off ? null : parseFloat(climate.attributes.temperature);
    }
    let heating = null;
    const demand = st(room.sources.heat_demand);
    if (demand && !["unavailable", "unknown"].includes(demand.state)) {
      heating = Number(demand.state) > 0 || demand.state === "on";
    } else if (climate?.attributes?.hvac_action) {
      heating = ["heating", "preheating"].includes(climate.attributes.hvac_action);
    }
    const vent = st(room.sources.ventilation);
    const humSensor = st(room.sources.humidity);
    let rh = humSensor ? parseFloat(humSensor.state) : NaN;
    if (!Number.isFinite(rh)) rh = parseFloat(climate?.attributes?.current_humidity);
    return { now: Number.isFinite(now) ? now : null, target: Number.isFinite(target) ? target : null, off, heating, vent, rh: Number.isFinite(rh) ? rh : null };
  }

  _dew(t, rh) {
    const es = 6.112 * Math.exp((17.62 * t) / (243.12 + t));
    const g = Math.log((Math.max(rh, 0.1) / 100) * es / 6.112);
    return (243.12 * g) / (17.62 - g);
  }

  _liveHtml(room) {
    const s = this._roomState(room);
    const deg = (v) => (v == null ? "–" : `${this._fmtNumber(v, 1)} °C`);
    const ventType = room.ventilation_type && room.ventilation_type !== "unknown" ? (VENT_TYPES[this._lang] || VENT_TYPES.en)[room.ventilation_type] : null;
    const ventState = s.vent && !["unavailable", "unknown"].includes(s.vent.state)
      ? (s.vent.attributes?.percentage != null && s.vent.state === "on" ? `${s.vent.attributes.percentage} %` : this._hass.formatEntityState ? this._hass.formatEntityState(s.vent) : s.vent.state)
      : null;
    return `
      <div class="stat"><div class="slabel">${esc(this._t("current"))}</div><div class="svalue">${esc(deg(s.now))}</div></div>
      <div class="stat"><div class="slabel">${esc(this._t("target"))}</div><div class="svalue">${s.off ? esc(this._t("off")) : esc(deg(s.target))}</div></div>
      <div class="stat ${s.heating ? "heating" : ""}"><div class="slabel">${esc(this._t("status"))}</div>
        <div class="svalue"><ha-icon icon="${s.heating ? "mdi:radiator" : "mdi:radiator-off"}"></ha-icon> ${esc(s.heating === null ? "–" : s.heating ? this._t("heatingNow") : this._t("notHeating"))}</div></div>
      ${s.rh != null ? `<div class="stat ${s.rh < 40 || s.rh > 60 ? "hum-warn" : ""}"><div class="slabel">${esc(this._t("humidity"))}</div><div class="svalue">${esc(this._fmtNumber(s.rh, 0))} %</div><div class="slabel">${esc(s.rh < 40 ? this._t("dry") : s.rh > 60 ? this._t("humid") : this._t("healthy"))}${s.now != null ? ` · ${esc(this._t("dewPoint"))} ${esc(this._fmtNumber(this._dew(s.now, s.rh), 1))} °C` : ""}</div></div>` : ""}
      ${ventType || ventState ? `<div class="stat"><div class="slabel">${esc(this._t("ventilation"))}</div><div class="svalue small">${esc(ventType || "")}${ventState ? `<br>${esc(this._t("ventLevel"))}: ${esc(ventState)}` : ""}</div></div>` : ""}`;
  }

  _updateLive() {
    if (!this.shadowRoot || !this._data) return;
    const entry = this._data.entries?.[0];
    if (!entry) return;
    for (const room of entry.rooms) {
      const el = this.shadowRoot.getElementById(`live-${room.room_id}`);
      if (el) {
        const html = this._liveHtml(room);
        if (el._last !== html) {
          el.innerHTML = html;
          el._last = html;
        }
      }
    }
  }

  _roomCard(room, currency) {
    const p = room.profile;
    const open = this._openRooms.has(room.room_id);
    const s = this._roomState(room);
    const issues = p ? p.issues.filter((i) => i.severity !== "info") : [];
    return `
      <details class="room card" data-room="${esc(room.room_id)}" ${open ? "open" : ""}>
        <summary class="rhead">
          <div class="rtitle">
            <ha-icon icon="mdi:door"></ha-icon>
            <span class="rname">${esc(room.name)}</span>
            ${room.recommendations.length ? `<span class="chip adv">${room.recommendations.length} ${esc(room.recommendations.length === 1 ? this._t("adviceOne") : this._t("advice").toLowerCase())}</span>` : ""}
            <span class="chev">▾</span>
          </div>
          <div class="live" id="live-${esc(room.room_id)}">${this._liveHtml(room)}</div>
        </summary>
        <div class="rbody">
          <div class="chartbox" id="chart-${esc(room.room_id)}">${open ? this._chartHtml(room) : ""}</div>
          ${p ? this._groupedMetrics(p, currency) : `<p class="muted">${esc(this._t("noAnalysis"))}</p>`}
          ${p ? `<div class="metric static"><span class="mlabel">${esc(this._t("roomQuality"))}</span><span class="mvalue">${esc(this._fmtNumber(p.data_quality, 0))} %</span></div>` : ""}
          ${room.recommendations.map((r) => this._adviceCard(r, currency)).join("")}
          ${issues.length ? `<h4>${esc(this._t("dataQuality"))}</h4>${this._issueList(issues)}` : ""}
        </div>
      </details>`;
  }

  /* ------------------------------------------------------------------ chart */

  _chartHtml(room) {
    const c = this._charts[room.room_id];
    if (!c) {
      this._loadChart(room);
      return `<p class="muted">${esc(this._t("loading"))}</p>`;
    }
    if (c.error || !c.series.room.length) return `<p class="muted">${esc(c.error || this._t("chartNoData"))}</p>`;
    const zoom = [24, 48, 168]
      .map((h) => `<button class="zbtn ${c.view === h ? "act" : ""}" data-zoom="${h}">${esc(h === 168 ? this._t("days7") : `${h} ${this._t("hoursShort")}`)}</button>`)
      .join("");
    return `
      <div class="chartbar">
        <span class="charttitle">${esc(this._t("chart"))}</span>
        <span class="zooms">${zoom}</span>
      </div>
      <div class="chartwrap">
        <div class="svgbox">${this._svg(room, c)}</div>
        <div class="tip" hidden></div>
      </div>
      <div class="pan">
        <button class="pbtn" data-pan="-1" aria-label="${esc(this._t("earlier"))}">◀</button>
        <input type="range" min="0" max="1000" step="1" value="${Math.round(this._sliderPos(c) * 1000)}" aria-label="${esc(this._t("scroll"))}">
        <button class="pbtn" data-pan="1" aria-label="${esc(this._t("later"))}">▶</button>
      </div>
      <div class="muted hint">${esc(this._t("chartHint"))}</div>
      <div class="legend">
        <span><i class="lg roomline"></i>${esc(this._t("chartRoom"))}</span>
        <span><i class="lg setpoint"></i>${esc(this._t("chartSetpoint"))}</span>
        <span><i class="lg outdoor"></i>${esc(this._t("chartOutdoor"))}</span>
        <span><i class="lg heatbar"></i>${esc(this._t("chartDemand"))}</span>
        <span><i class="lg heat"></i>${esc(this._t("chartHeating"))}</span>
        <span><i class="lg bad"></i>${esc(this._t("chartUnreliable"))}</span>
        <span><i class="lg cool"></i>${esc(this._t("chartCooling"))}</span>
      </div>`;
  }

  _sliderPos(c) {
    const span = c.view * 3600e3;
    const range = c.dataEnd - c.dataStart - span;
    return range <= 0 ? 1 : Math.min(1, Math.max(0, (c.viewEnd - span - c.dataStart) / range));
  }

  _clampView(c) {
    const span = c.view * 3600e3;
    c.viewEnd = Math.min(c.dataEnd, Math.max(c.dataStart + span, c.viewEnd));
  }

  async _loadChart(room) {
    if (this._charts[room.room_id] !== undefined) return;
    this._charts[room.room_id] = null;
    const end = new Date();
    const start = new Date(end.getTime() - 7 * 24 * 3600e3);
    const outdoor = this._data?.entries?.[0]?.settings?.outdoor_temperature;
    const ids = [room.sources.temperature, room.sources.climate, room.sources.heat_demand, room.sources.humidity, outdoor].filter(Boolean);
    const series = { room: [], setpoint: [], outdoor: [], heating: [], humidity: [] };
    try {
      const res = await this._hass.callWS({
        type: "history/history_during_period",
        start_time: start.toISOString(),
        end_time: end.toISOString(),
        entity_ids: ids,
        minimal_response: false,
        no_attributes: false,
        significant_changes_only: false,
      });
      const rows = (id) => {
        let attrs = {};
        return (res[id] || []).map((r) => {
          if (r.a) attrs = r.a;
          const t = (r.lu ?? r.lc ?? 0) * 1000 || Date.parse(r.last_updated);
          return { t, s: r.s ?? r.state, a: attrs };
        });
      };
      const num = (v) => (v === null || v === undefined || v === "" ? NaN : parseFloat(v));
      if (room.sources.temperature) for (const r of rows(room.sources.temperature)) series.room.push([r.t, num(r.s)]);
      if (room.sources.climate) {
        for (const r of rows(room.sources.climate)) {
          if (!room.sources.temperature) series.room.push([r.t, num(r.a.current_temperature)]);
          if (!room.sources.humidity && r.a.current_humidity != null) series.humidity.push([r.t, num(r.a.current_humidity)]);
          series.setpoint.push([r.t, r.s === "off" ? NaN : num(r.a.temperature)]);
          if (!room.sources.heat_demand) series.heating.push([r.t, r.a.hvac_action === "heating" || r.a.hvac_action === "preheating" ? 1 : 0]);
        }
      }
      if (room.sources.heat_demand) {
        for (const r of rows(room.sources.heat_demand)) series.heating.push([r.t, r.s === "on" || num(r.s) > 0 ? 1 : 0]);
      }
      if (outdoor) for (const r of rows(outdoor)) series.outdoor.push([r.t, num(r.s)]);
      if (room.sources.humidity) for (const r of rows(room.sources.humidity)) series.humidity.push([r.t, num(r.s)]);
      for (const k of Object.keys(series)) series[k].sort((a, b) => a[0] - b[0]);
      const first = Math.min(...Object.values(series).filter((s) => s.length).map((s) => s[0][0]), end.getTime());
      this._charts[room.room_id] = {
        dataStart: Math.max(start.getTime(), first),
        dataEnd: end.getTime(),
        view: 48,
        viewEnd: end.getTime(),
        series,
      };
    } catch (err) {
      this._charts[room.room_id] = { error: `${this._t("loadError")}: ${err?.message || err}`, series: { room: [] } };
    }
    const box = this.shadowRoot.getElementById(`chart-${room.room_id}`);
    if (box) {
      box.innerHTML = this._chartHtml(room);
      this._bindChart(room);
    }
  }

  _at(series, t) {
    let lo = 0, hi = series.length - 1, idx = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (series[mid][0] <= t) { idx = mid; lo = mid + 1; } else hi = mid - 1;
    }
    return idx < 0 ? NaN : series[idx][1];
  }

  _geom(c, box) {
    const W = Math.max(300, Math.round(box?.clientWidth || c.width || 800));
    c.width = W;
    const H = 250, L = 34, R = 8, T = 10, B = 40;
    const vs = c.viewEnd - c.view * 3600e3, ve = c.viewEnd;
    return { W, H, L, R, T, B, vs, ve, x: (t) => L + ((t - vs) / (ve - vs)) * (W - L - R) };
  }

  _svg(room, c) {
    const box = this.shadowRoot?.getElementById(`chart-${room.room_id}`);
    const g = this._geom(c, box);
    const { W, H, L, R, T, B, vs, ve, x } = g;
    const inView = (s) => s.filter(([t, v]) => t >= vs && t <= ve && Number.isFinite(v)).map((p) => p[1]);
    const all = [...inView(c.series.room), ...inView(c.series.setpoint), ...inView(c.series.outdoor),
      this._at(c.series.room, vs), this._at(c.series.outdoor, vs)].filter((v) => Number.isFinite(v));
    if (!all.length) return `<p class="muted">${esc(this._t("chartNoData"))}</p>`;
    let lo = Math.floor(Math.min(...all) - 1), hi = Math.ceil(Math.max(...all) + 1);
    if (hi - lo < 4) hi = lo + 4;
    c.lo = lo; c.hi = hi;
    const plotB = H - B;
    const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (plotB - T);
    const step = (pts) => {
      let d = "", prev = null;
      const startV = this._at(pts, vs);
      if (Number.isFinite(startV)) { d = `M${L},${y(startV).toFixed(1)}`; prev = startV; }
      for (const [t, v] of pts) {
        if (t <= vs || t > ve) continue;
        if (!Number.isFinite(v)) { if (prev !== null) d += `H${x(t).toFixed(1)}`; prev = null; continue; }
        d += prev === null ? `M${x(t).toFixed(1)},${y(v).toFixed(1)}` : `H${x(t).toFixed(1)}V${y(v).toFixed(1)}`;
        prev = v;
      }
      if (prev !== null) d += `H${x(ve).toFixed(1)}`;
      return d;
    };
    const clip = (a, b) => [Math.max(a, vs), Math.min(b, ve)];
    const p = room.profile;
    let bands = "";
    if (p) {
      const seg = (list, cls) => list.forEach((s) => {
        const [a, b] = clip(Date.parse(s.start), Date.parse(s.end));
        if (b > a) bands += `<rect class="band ${cls(s)}" x="${x(a).toFixed(1)}" y="${T}" width="${Math.max(2, x(b) - x(a)).toFixed(1)}" height="${plotB - T}"></rect>`;
      });
      seg(p.cooling_segments, () => "cool");
      seg(p.heating_segments, (s) => (s.reliable ? "heat" : "bad"));
    }
    // heat demand strip under the plot
    let strip = "";
    const hs = c.series.heating;
    for (let i = 0; i < hs.length; i++) {
      if (hs[i][1] !== 1) continue;
      const [a, b] = clip(hs[i][0], i + 1 < hs.length ? hs[i + 1][0] : c.dataEnd);
      if (b > a) strip += `<rect class="demand" x="${x(a).toFixed(1)}" y="${plotB + 2}" width="${Math.max(1, x(b) - x(a)).toFixed(1)}" height="6"></rect>`;
    }
    let grid = "";
    const stepV = hi - lo > 12 ? 4 : 2;
    for (let v = Math.ceil(lo / stepV) * stepV; v <= hi; v += stepV) {
      grid += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"></line><text class="axis" x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}°</text>`;
    }
    const spanH = c.view;
    const every = spanH <= 24 ? (W < 520 ? 6 : 3) : spanH <= 48 ? (W < 520 ? 12 : 6) : 24;
    const first = Math.ceil(vs / (every * 3600e3)) * every * 3600e3;
    for (let t = first; t <= ve; t += every * 3600e3) {
      const d = new Date(t);
      const label = spanH > 48 || d.getHours() === 0
        ? d.toLocaleDateString(this._lang, { weekday: "short", day: "numeric" })
        : d.toLocaleTimeString(this._lang, { hour: "2-digit", minute: "2-digit" });
      const xx = x(t);
      const anchor = xx < L + 30 ? "start" : xx > W - R - 30 ? "end" : "middle";
      grid += `<line class="tick" x1="${xx}" x2="${xx}" y1="${T}" y2="${plotB}"></line><text class="axis" x="${xx}" y="${H - 6}" text-anchor="${anchor}">${esc(label)}</text>`;
    }
    return `
      <svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(this._t("chart"))}">
        ${bands}${grid}${strip}
        <path class="line outdoor" d="${step(c.series.outdoor)}"></path>
        <path class="line setpoint" d="${step(c.series.setpoint)}"></path>
        <path class="line roomline" d="${step(c.series.room)}"></path>
        <line class="cursor" x1="0" x2="0" y1="${T}" y2="${plotB}" visibility="hidden"></line>
        <rect class="hit" x="${L}" y="0" width="${W - L - R}" height="${H}"></rect>
      </svg>`;
  }

  _bindChart(room) {
    const box = this.shadowRoot.getElementById(`chart-${room.room_id}`);
    const c = this._charts[room.room_id];
    if (!box || !c || c.error) return;
    const svgBox = box.querySelector(".svgbox");
    const tip = box.querySelector(".tip");
    const slider = box.querySelector('input[type="range"]');
    let raf = 0;
    const redraw = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        svgBox.innerHTML = this._svg(room, c);
        if (slider) slider.value = Math.round(this._sliderPos(c) * 1000);
      });
    };
    box.querySelectorAll(".zbtn").forEach((b) => b.addEventListener("click", (ev) => {
      ev.preventDefault();
      const center = c.viewEnd - (c.view * 3600e3) / 2;
      c.view = Number(b.dataset.zoom);
      c.viewEnd = center + (c.view * 3600e3) / 2;
      this._clampView(c);
      box.innerHTML = this._chartHtml(room);
      this._bindChart(room);
    }));
    box.querySelectorAll(".pbtn").forEach((b) => b.addEventListener("click", (ev) => {
      ev.preventDefault();
      c.viewEnd += Number(b.dataset.pan) * c.view * 3600e3 * 0.5;
      this._clampView(c);
      redraw();
    }));
    slider?.addEventListener("input", () => {
      const span = c.view * 3600e3;
      c.viewEnd = c.dataStart + span + (Number(slider.value) / 1000) * (c.dataEnd - c.dataStart - span);
      this._clampView(c);
      redraw();
    });
    const showTip = (clientX) => {
      const svg = svgBox.querySelector("svg");
      if (!svg) return;
      const rect = svg.getBoundingClientRect();
      const g = this._geom(c, box);
      const px = ((clientX - rect.left) / rect.width) * g.W;
      if (px < g.L || px > g.W - g.R) return hideTip();
      const t = g.vs + ((px - g.L) / (g.W - g.L - g.R)) * (g.ve - g.vs);
      const roomV = this._at(c.series.room, t), sp = this._at(c.series.setpoint, t), out = this._at(c.series.outdoor, t);
      const heat = c.series.heating.length ? this._at(c.series.heating, t) : NaN;
      const rh = c.series.humidity.length ? this._at(c.series.humidity, t) : NaN;
      const deg = (v) => (Number.isFinite(v) ? `${this._fmtNumber(v, 1)} °C` : "–");
      const when = new Date(t).toLocaleString(this._lang, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      tip.innerHTML = `<div class="twhen">${esc(when)}</div>
        <div><i class="lg roomline"></i>${esc(this._t("chartRoom"))}: <b>${esc(deg(roomV))}</b></div>
        ${c.series.setpoint.length ? `<div><i class="lg setpoint"></i>${esc(this._t("chartSetpoint"))}: <b>${esc(Number.isFinite(sp) ? deg(sp) : this._t("off"))}</b></div>` : ""}
        ${c.series.outdoor.length ? `<div><i class="lg outdoor"></i>${esc(this._t("chartOutdoor"))}: <b>${esc(deg(out))}</b></div>` : ""}
        ${Number.isFinite(rh) ? `<div><i class="lg humid"></i>${esc(this._t("humidity"))}: <b>${esc(this._fmtNumber(rh, 0))} %</b></div>` : ""}
        ${Number.isFinite(heat) ? `<div><i class="lg heatbar"></i>${esc(heat ? this._t("heatingNow") : this._t("notHeating"))}</div>` : ""}`;
      tip.hidden = false;
      const cur = svg.querySelector(".cursor");
      cur.setAttribute("x1", px); cur.setAttribute("x2", px); cur.setAttribute("visibility", "visible");
      const left = clientX - box.querySelector(".chartwrap").getBoundingClientRect().left;
      const wrapW = box.querySelector(".chartwrap").clientWidth;
      tip.style.left = `${Math.min(Math.max(left + 12, 4), wrapW - tip.offsetWidth - 4)}px`;
      if (left + 12 + tip.offsetWidth > wrapW) tip.style.left = `${Math.max(4, left - tip.offsetWidth - 12)}px`;
    };
    const hideTip = () => {
      tip.hidden = true;
      svgBox.querySelector(".cursor")?.setAttribute("visibility", "hidden");
    };
    let drag = null;
    svgBox.addEventListener("pointerdown", (ev) => {
      drag = { x: ev.clientX, end: c.viewEnd, moved: false, type: ev.pointerType };
      svgBox.setPointerCapture?.(ev.pointerId);
    });
    svgBox.addEventListener("pointermove", (ev) => {
      if (drag) {
        const dx = ev.clientX - drag.x;
        if (Math.abs(dx) > 6) drag.moved = true;
        if (drag.moved) {
          const svg = svgBox.querySelector("svg");
          const g = this._geom(c, box);
          const plotPx = ((g.W - g.L - g.R) / g.W) * (svg?.getBoundingClientRect().width || g.W);
          c.viewEnd = drag.end - (dx / plotPx) * c.view * 3600e3;
          this._clampView(c);
          hideTip();
          redraw();
          return;
        }
      }
      if (ev.pointerType === "mouse" || drag) showTip(ev.clientX);
    });
    svgBox.addEventListener("pointerup", (ev) => {
      if (drag && !drag.moved) showTip(ev.clientX);
      drag = null;
    });
    svgBox.addEventListener("pointercancel", () => { drag = null; });
    svgBox.addEventListener("pointerleave", (ev) => { if (ev.pointerType === "mouse" && !drag) hideTip(); });
    svgBox.addEventListener("wheel", (ev) => {
      if (Math.abs(ev.deltaX) > Math.abs(ev.deltaY) || ev.shiftKey) {
        ev.preventDefault();
        const d = ev.shiftKey ? ev.deltaY : ev.deltaX;
        c.viewEnd += (d / 800) * c.view * 3600e3;
        this._clampView(c);
        redraw();
      }
    }, { passive: false });
  }

  _updateMenuButton() {
    const btn = this.shadowRoot?.querySelector("ha-menu-button");
    if (btn) {
      btn.hass = this._hass;
      btn.narrow = this._narrow;
    }
  }

  /* ------------------------------------------------------------------ tabs */

  _known(v) {
    return v && v.value !== null && v.value !== undefined && v.confidence !== "insufficient";
  }

  _groupedMetrics(p, currency) {
    const groups = (GROUPS[this._lang] || GROUPS.en).map(([title, keys]) => {
      const shown = keys.filter((k) => this._showAll || this._known(p.values[k]));
      const hidden = keys.length - shown.length;
      const rows = shown.map((k) => this._metricRow(k, p.values[k], currency)).join("");
      return `<div class="group"><h4>${esc(title)}</h4>${rows || `<p class="muted">${esc(this._t("noReliableYet"))}</p>`}${!this._showAll && hidden ? `<p class="muted small">${hidden} ${esc(this._t("hiddenUnknown"))}</p>` : ""}</div>`;
    });
    return groups.join("");
  }

  _attention(entry) {
    const items = [];
    const result = entry.result;
    for (const i of result?.issues || []) if (i.severity !== "info") items.push(ISSUE_TEXT[this._lang]?.[i.code] || i.message);
    for (const r of entry.rooms) {
      for (const i of r.profile?.issues || []) {
        if (i.severity === "info") continue;
        const recent = i.end && Date.now() - Date.parse(i.end) < 6 * 3600e3;
        if (i.code === "flatline" && recent) items.push(`${r.name}: ${ISSUE_TEXT[this._lang]?.flatline || i.message}`);
      }
      const c = entry.control?.rooms?.[r.room_id];
      if (c?.paused_until && entry.control.mode === "active") items.push(`${r.name}: ${this._t("pausedUntil").toLowerCase()} ${new Date(c.paused_until).toLocaleTimeString(this._lang, { hour: "2-digit", minute: "2-digit" })}`);
    }
    for (const rec of entry.recommendations || []) {
      if (["mould_risk_setback", "heating_window_open", "sensor_flatline", "sensor_near_heat_source"].includes(rec.code)) items.push(`${rec.room ? rec.room + ": " : ""}${rec.title}`);
    }
    return [...new Set(items)];
  }

  _overviewTab(entry, currency) {
    const v = entry.result?.values || {};
    const attention = this._attention(entry);
    const status = attention.length
      ? `<div class="status warn"><ha-icon icon="mdi:alert-circle-outline"></ha-icon><div><b>${attention.length} ${esc(attention.length === 1 ? this._t("needsAttentionOne") : this._t("needsAttention"))}</b><ul>${attention.slice(0, 5).map((a) => `<li>${esc(a)}</li>`).join("")}</ul></div></div>`
      : `<div class="status ok"><ha-icon icon="mdi:check-circle-outline"></ha-icon><b>${esc(this._t("allGood"))}</b></div>`;
    const tile = (k) => {
      const m = METRICS[this._lang][k] || METRICS.en[k];
      if (!this._known(v[k])) return "";
      return `<div class="tile"><div class="tlabel">${esc(m[0])}</div><div class="tvalue">${esc(this._fmtValue(k, v[k], currency))}</div>${this._badge(v[k])}</div>`;
    };
    const tiles = ["heating_cost_today", "heating_cost_month", "measured_savings_percent", "gas_today"].map(tile).join("");
    const c = entry.control;
    const ctl = c ? `<div class="ctlline" data-tab="control"><ha-icon icon="mdi:thermostat-auto"></ha-icon>${esc(this._t("control"))}: <b>${esc(this._t("mode_" + c.mode))}</b>${c.away ? ` · <b>${esc(this._t("awayNow"))}</b>` : ""}<span class="chev">›</span></div>` : "";
    const rooms = entry.rooms.map((r) => `
      <div class="mini" data-room-link="${esc(r.room_id)}">
        <div class="mname">${esc(r.name)}</div>
        <div class="live small" id="live-${esc(r.room_id)}">${this._liveHtml(r)}</div>
      </div>`).join("");
    const recs = (entry.recommendations || []).slice(0, 3)
      .map((r) => `<li data-tab="rooms" data-room-link="${esc(r.room_id || "")}">${esc(r.room ? r.room + ": " : "")}${esc(r.title)}</li>`).join("");
    return `
      ${status}
      ${ctl}
      ${tiles ? `<div class="tiles">${tiles}</div>` : ""}
      <h2>${esc(this._t("rooms"))}</h2>
      ${rooms ? `<div class="minis">${rooms}</div>` : `<div class="card"><p class="muted">${esc(this._t("noRooms"))}</p></div>`}
      ${recs ? `<h2>${esc(this._t("advice"))}</h2><div class="card"><ul class="toprecs">${recs}</ul>${(entry.recommendations || []).length > 3 ? `<p class="muted small" data-tab="details">${esc(this._t("moreAdvice"))}</p>` : ""}</div>` : ""}`;
  }

  _roomsTab(entry, currency) {
    if (!entry.rooms.length) return `<div class="card"><p class="muted">${esc(this._t("noRooms"))}</p></div>`;
    return `
      <div class="tabtools"><label class="tgl"><input type="checkbox" class="showall" ${this._showAll ? "checked" : ""}><span>${esc(this._t("showAll"))}</span></label></div>
      ${entry.rooms.map((r) => this._roomCard(r, currency)).join("")}`;
  }

  _controlTab(entry) {
    if (!entry.control) return "";
    return `${this._controlSection(entry)}
      <h2>${esc(this._t("rooms"))}</h2>
      ${entry.rooms.map((r) => `<div class="card"><div class="mname big">${esc(r.name)}</div>${this._roomControl(r, entry)}</div>`).join("")}`;
  }

  _detailsTab(entry, currency) {
    const v = entry.result?.values || {};
    const recs = entry.recommendations || [];
    const homeIssues = (entry.result?.issues || []).filter((i) => i.severity !== "info" || i.code === "no_rooms");
    const allIssues = [
      ...homeIssues,
      ...entry.rooms.flatMap((r) => (r.profile?.issues || []).filter((i) => i.severity !== "info").map((i) => ({ ...i, source: `${r.name}: ${i.source}` }))),
    ];
    const keys = HOME_ORDER.filter((k) => this._showAll || this._known(v[k]));
    return `
      <div class="tabtools"><label class="tgl"><input type="checkbox" class="showall" ${this._showAll ? "checked" : ""}><span>${esc(this._t("showAll"))}</span></label></div>
      <h2>${esc(this._t("homeValues"))}</h2>
      <div class="card">${keys.map((k) => this._metricRow(k, v[k], currency)).join("") || `<p class="muted">${esc(this._t("noReliableYet"))}</p>`}</div>
      <h2>${esc(this._t("advice"))} (${recs.length})</h2>
      ${recs.length ? recs.map((r) => this._adviceCard(r, currency)).join("") : `<div class="card"><p class="muted">${esc(this._t("noAdvice"))}</p></div>`}
      <h2>${esc(this._t("dataQuality"))} (${allIssues.length})</h2>
      <div class="card">
        <div class="metric static"><span class="mlabel">${esc(this._t("dataQuality"))}</span><span class="mvalue">${entry.result?.data_quality == null ? esc(this._t("unknown")) : `${esc(this._fmtNumber(entry.result.data_quality, 0))} %`}</span></div>
        ${this._issueList(allIssues)}
      </div>
      <h2>${esc(this._t("glossary"))}</h2>
      <div class="card">${(GLOSSARY[this._lang] || GLOSSARY.en).map(([k, d]) => `<details class="metric"><summary><span class="mlabel">${esc(k)}</span></summary><div class="mhelp"><p>${esc(d)}</p></div></details>`).join("")}</div>
      <p class="muted small">${esc(this._t("exportHint"))}</p>`;
  }

  _render() {
    if (!this.shadowRoot) return;
    const entry = this._data?.entries?.[0];
    const currency = entry?.currency || "EUR";
    const result = entry?.result;
    let body;
    if (this._error && !this._data) {
      body = `<div class="card"><p>${esc(this._t("loadError"))}: ${esc(this._error)}</p></div>`;
    } else if (!this._data) {
      body = `<div class="card"><p class="muted">${esc(this._t("loading"))}</p></div>`;
    } else if (!entry) {
      body = `<div class="card"><p>${esc(this._t("noEntry"))}</p></div>`;
    } else {
      const tab = this._tab || "overview";
      const inner = {
        overview: () => this._overviewTab(entry, currency),
        rooms: () => this._roomsTab(entry, currency),
        control: () => this._controlTab(entry),
        details: () => this._detailsTab(entry, currency),
      }[tab]();
      body = `${!result ? `<div class="card notice"><p>${esc(this._t("noAnalysis"))}</p></div>` : ""}${inner}`;
    }
    const last = entry?.result?.generated_at
      ? new Date(entry.result.generated_at).toLocaleString(this._lang, { dateStyle: "medium", timeStyle: "short" })
      : "–";
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <div class="toolbar">
        <ha-menu-button></ha-menu-button>
        <div class="ttl">${esc(this._t("title"))}<span class="sub">${esc(this._t("subtitle"))}</span></div>
        <div class="last">${esc(this._t("lastAnalysis"))}: ${esc(last)}</div>
        <button class="refresh" ${this._refreshing ? "disabled" : ""}>${esc(this._refreshing ? this._t("refreshing") : this._t("refresh"))}</button>
      </div>
      <nav class="tabs">${["overview", "rooms", "control", "details"].map((t) => `<button class="tab ${(this._tab || "overview") === t ? "act" : ""}" data-tab="${t}">${esc(this._t("tab_" + t))}</button>`).join("")}</nav>
      <div class="content">${body}</div>`;
    this._updateMenuButton();
    for (const room of entry?.rooms || []) if (this._openRooms.has(room.room_id)) this._bindChart(room);
    this.shadowRoot.querySelector(".refresh")?.addEventListener("click", () => this._refresh());
    this.shadowRoot.querySelectorAll("[data-tab], [data-room-link]").forEach((el) => {
      if (el.matches("input, [data-act]")) return;
      el.addEventListener("click", () => {
        const room = el.dataset.roomLink;
        this._tab = room ? "rooms" : el.dataset.tab;
        if (room) this._openRooms.add(room);
        try { localStorage.setItem("ho_tab", this._tab); } catch (e) { /* ignore */ }
        this._render();
        if (room) this.shadowRoot.querySelector(`details.room[data-room="${CSS.escape(room)}"]`)?.scrollIntoView({ block: "start" });
      });
    });
    this.shadowRoot.querySelectorAll("input.showall").forEach((el) => el.addEventListener("change", () => {
      this._showAll = el.checked;
      try { localStorage.setItem("ho_show_all", this._showAll ? "1" : "0"); } catch (e) { /* ignore */ }
      this._render();
    }));
    this.shadowRoot.querySelectorAll("[data-act]").forEach((el) => {
      const ev = el.tagName === "INPUT" ? "change" : "click";
      el.addEventListener(ev, (e) => {
        e.stopPropagation();
        if (el.tagName === "BUTTON") e.preventDefault();
        this._act(el);
      });
    });
    this.shadowRoot.querySelectorAll("details.sched").forEach((el) => {
      el.addEventListener("toggle", () => {
        if (el.open) this._openSched.add(el.dataset.schedRoom);
        else this._openSched.delete(el.dataset.schedRoom);
      });
    });
    this.shadowRoot.querySelectorAll("details.room").forEach((el) => {
      el.addEventListener("toggle", () => {
        const id = el.dataset.room;
        if (el.open) {
          this._openRooms.add(id);
          const room = entry.rooms.find((r) => r.room_id === id);
          const box = this.shadowRoot.getElementById(`chart-${id}`);
          if (room && box && !box.innerHTML.trim()) {
            box.innerHTML = this._chartHtml(room);
            this._bindChart(room);
          }
        } else {
          this._openRooms.delete(id);
        }
      });
    });
  }
}

const STYLE = `
  :host { display: block; background: var(--primary-background-color); color: var(--primary-text-color); min-height: 100vh; font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
  .toolbar { display: flex; align-items: center; gap: 12px; height: 56px; padding: 0 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); position: sticky; top: 0; z-index: 2; }
  .ttl { font-size: 20px; flex: 1; display: flex; align-items: baseline; gap: 8px; }
  .ttl .sub { font-size: 13px; opacity: .8; }
  .last { font-size: 13px; opacity: .85; }
  .refresh { background: rgba(255,255,255,.15); color: inherit; border: 1px solid rgba(255,255,255,.4); border-radius: 18px; padding: 6px 14px; cursor: pointer; font: inherit; font-size: 13px; }
  .refresh[disabled] { opacity: .6; cursor: default; }
  .content { max-width: 980px; margin: 0 auto; padding: 8px 16px 24px; }
  h2 { font-size: 18px; font-weight: 500; margin: 24px 4px 10px; }
  h4 { margin: 16px 0 6px; font-weight: 500; }
  .card { background: var(--card-background-color, #fff); border-radius: var(--ha-card-border-radius, 12px); box-shadow: var(--ha-card-box-shadow, none); border: 1px solid var(--divider-color); padding: 8px 16px; margin-bottom: 12px; }
  .notice { border-left: 4px solid var(--warning-color, #ff9800); }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 10px; margin-bottom: 12px; }
  .tile { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-radius: 12px; padding: 12px; }
  .tlabel { font-size: 13px; color: var(--secondary-text-color); }
  .tvalue { font-size: 22px; margin: 4px 0; }
  .unknown { color: var(--secondary-text-color); font-style: italic; }
  .metric { border-bottom: 1px solid var(--divider-color); }
  .metric:last-child { border-bottom: none; }
  .metric summary, .metric.static { display: flex; align-items: center; gap: 10px; padding: 10px 0; cursor: pointer; list-style: none; }
  .metric summary::-webkit-details-marker { display: none; }
  .metric summary::before { content: "ⓘ"; color: var(--secondary-text-color); font-size: 13px; }
  .metric.static::before { content: ""; width: 13px; }
  .mlabel { flex: 1; }
  .mvalue { font-weight: 500; white-space: nowrap; }
  .mhelp { padding: 0 0 10px 23px; font-size: 14px; line-height: 1.45; }
  .mhelp p { margin: 4px 0; }
  .muted { color: var(--secondary-text-color); font-size: 13px; }
  .ctl .segs { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 18px; overflow: hidden; margin: 8px 0; }
  .seg { font: inherit; border: none; background: transparent; color: var(--primary-text-color); padding: 6px 16px; cursor: pointer; }
  .seg.act.off { background: var(--secondary-background-color, #eee); font-weight: 500; }
  .seg.act.shadow { background: rgba(3,169,244,.18); font-weight: 500; }
  .seg.act.active { background: #2e7d32; color: #fff; font-weight: 500; }
  .warnline { color: var(--warning-color, #ef6c00); font-size: 14px; }
  .sday { display: grid; grid-template-columns: 28px minmax(80px, 1fr); gap: 4px 8px; align-items: center; margin: 8px 0; }
  .sday .dname { font-weight: 600; }
  .sbar { position: relative; height: 12px; border-radius: 6px; background: var(--secondary-background-color, #eee); overflow: hidden; }
  .sbar b { position: absolute; top: 0; bottom: 0; background: var(--primary-color); border-radius: 3px; }
  .sbar .stick { position: absolute; top: 0; bottom: 0; width: 1px; background: var(--divider-color); }
  .sblocks { grid-column: 2; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .sblk { display: inline-flex; align-items: center; gap: 2px; border: 1px solid var(--divider-color); border-radius: 8px; padding: 2px 4px; }
  .sblk input { font: inherit; font-size: 13px; border: none; background: transparent; color: var(--primary-text-color); min-width: 5.6em; max-width: 8.2em; }
  .xbtn { font: inherit; border: none; background: none; color: var(--secondary-text-color); cursor: pointer; font-size: 16px; padding: 0 4px; }
  .sactions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .zbtn[disabled] { opacity: .5; cursor: default; }
  .settings { display: grid; gap: 8px; }
  .settings label { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 12px; font-size: 14px; }
  .settings.inline { grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); margin-top: 6px; }
  .settings.inline label { grid-template-columns: auto auto; justify-content: start; }
  .numwrap { display: inline-flex; align-items: center; gap: 4px; }
  .unit { display: inline-block; width: 30px; }
  input.num { width: 80px; box-sizing: border-box; font: inherit; padding: 4px 6px; border: 1px solid var(--divider-color); border-radius: 6px; background: var(--card-background-color, #fff); color: var(--primary-text-color); }
  .unit { color: var(--secondary-text-color); font-size: 13px; }
  .rctl { border: 1px solid var(--divider-color); border-radius: 10px; padding: 10px 12px; margin: 8px 0 12px; font-size: 14px; }
  .rctl p { margin: 6px 0; }
  .rctlhead { display: flex; align-items: center; gap: 8px; }
  .rctlhead b { flex: 1; }
  .tgl { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
  .comp { color: var(--primary-color); }
  .comptgl { margin-top: 8px; font-size: 13px; }
  .log { padding-left: 18px; margin: 4px 0; font-size: 13px; line-height: 1.6; }
  .tabs { display: flex; gap: 4px; padding: 0 12px; background: var(--card-background-color, #fff); border-bottom: 1px solid var(--divider-color); position: sticky; top: 56px; z-index: 2; overflow-x: auto; }
  .tab { font: inherit; border: none; background: none; color: var(--secondary-text-color); padding: 12px 14px; cursor: pointer; border-bottom: 2px solid transparent; white-space: nowrap; }
  .tab.act { color: var(--primary-color); border-bottom-color: var(--primary-color); font-weight: 500; }
  .status { display: flex; gap: 10px; align-items: flex-start; padding: 14px 16px; border-radius: 12px; margin: 8px 0 12px; }
  .status.ok { background: rgba(76,175,80,.12); }
  .status.ok ha-icon { color: var(--success-color, #2e7d32); }
  .status.warn { background: rgba(255,152,0,.12); }
  .status.warn ha-icon { color: var(--warning-color, #ef6c00); }
  .status ul { margin: 6px 0 0; padding-left: 18px; font-size: 14px; }
  .ctlline { display: flex; align-items: center; gap: 8px; padding: 10px 14px; border: 1px solid var(--divider-color); border-radius: 12px; background: var(--card-background-color, #fff); margin-bottom: 12px; cursor: pointer; font-size: 14px; }
  .ctlline .chev { margin-left: auto; }
  .minis { display: grid; gap: 10px; }
  .mini { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-radius: 12px; padding: 10px 14px; cursor: pointer; }
  .mname { font-weight: 500; }
  .mname.big { font-size: 17px; padding-top: 6px; }
  .live.small { margin-top: 6px; }
  .mvalue.small { font-size: 13px; font-weight: normal; color: var(--secondary-text-color); }
  .live.small .svalue { font-size: 16px; }
  .group h4 { margin: 14px 0 2px; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color); }
  .small { font-size: 12px; }
  .toprecs { margin: 6px 0; padding-left: 18px; line-height: 1.8; }
  .toprecs li, [data-tab].muted { cursor: pointer; }
  .tabtools { display: flex; justify-content: flex-end; margin: 4px 0 8px; font-size: 13px; }
  .tags { display: inline-flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .prov { font-size: 11px; padding: 2px 8px; border-radius: 10px; background: var(--secondary-background-color, #eee); color: var(--primary-text-color); white-space: nowrap; }
  .cert { font-size: 11px; color: var(--secondary-text-color); white-space: nowrap; display: inline-flex; align-items: center; gap: 3px; }
  .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; border: 1px solid var(--secondary-text-color); box-sizing: border-box; }
  .dot.on { border: none; }
  .dot.on.high { background: var(--success-color, #2e7d32); }
  .dot.on.medium { background: var(--warning-color, #ef6c00); }
  .dot.on.low { background: var(--error-color, #c62828); }
  .advice { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-left: 4px solid var(--primary-color); border-radius: 12px; padding: 12px 16px; margin-bottom: 12px; }
  .ahead { display: flex; gap: 10px; align-items: center; cursor: pointer; list-style: none; }
  .ahead::-webkit-details-marker { display: none; }
  .chev { color: var(--secondary-text-color); transition: transform .15s; }
  details.advice[open] .chev { transform: rotate(180deg); }
  .ahead > div { flex: 1; }
  .atitle { font-weight: 500; font-size: 16px; }
  .advice dl { margin: 10px 0 0; display: grid; grid-template-columns: 170px 1fr; gap: 6px 12px; font-size: 14px; line-height: 1.45; }
  .advice dt { color: var(--secondary-text-color); }
  .advice dd { margin: 0; }
  .warn { margin-top: 10px; font-size: 14px; color: var(--warning-color, #ef6c00); display: flex; align-items: center; gap: 6px; }
  .evidence summary { cursor: pointer; font-size: 13px; color: var(--secondary-text-color); margin-top: 8px; }
  .evidence pre { font-size: 11px; overflow: auto; max-height: 220px; background: var(--secondary-background-color, #f5f5f5); padding: 8px; border-radius: 6px; }
  .room { padding: 0; }
  .rhead { display: block; padding: 14px 16px; cursor: pointer; list-style: none; }
  .rtitle { display: flex; align-items: center; gap: 10px; }
  details.room[open] > .rhead .chev { transform: rotate(180deg); }
  .live { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin-top: 10px; }
  .stat { background: var(--secondary-background-color, #f3f3f3); border-radius: 10px; padding: 8px 12px; }
  .stat.heating { background: rgba(245,124,0,.14); }
  .stat.heating ha-icon { color: #f57c00; }
  .stat.hum-warn { background: rgba(3,169,244,.12); }
  .slabel { font-size: 12px; color: var(--secondary-text-color); }
  .svalue { font-size: 20px; font-weight: 500; display: flex; align-items: center; gap: 6px; }
  .svalue.small { font-size: 14px; font-weight: 400; display: block; }
  .chartbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: space-between; }
  .zooms { display: inline-flex; gap: 4px; }
  .zbtn, .pbtn { font: inherit; font-size: 12px; border: 1px solid var(--divider-color); background: var(--card-background-color, #fff); color: var(--primary-text-color); border-radius: 14px; padding: 3px 10px; cursor: pointer; }
  .zbtn.act { background: var(--primary-color); color: #fff; border-color: var(--primary-color); }
  .chartwrap { position: relative; }
  .svgbox { touch-action: pan-y; cursor: crosshair; user-select: none; }
  .hit { fill: transparent; }
  .cursor { stroke: var(--primary-text-color); stroke-width: 1; stroke-dasharray: 3 3; }
  .tick { stroke: var(--divider-color); stroke-width: 1; opacity: .5; }
  .demand { fill: #f57c00; opacity: .8; }
  .tip { position: absolute; top: 8px; background: var(--card-background-color, #fff); color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,.2); padding: 8px 10px; font-size: 13px; line-height: 1.5; pointer-events: none; white-space: nowrap; z-index: 1; }
  .tip .twhen { font-weight: 500; margin-bottom: 2px; }
  .pan { display: flex; align-items: center; gap: 8px; margin-top: 4px; }
  .pan input { flex: 1; accent-color: var(--primary-color); }
  .hint { margin-top: 2px; }
  .rhead::-webkit-details-marker { display: none; }
  .rname { font-size: 17px; font-weight: 500; flex: 1; }
  .now { color: var(--secondary-text-color); }
  .chip { font-size: 12px; padding: 3px 10px; border-radius: 12px; background: var(--secondary-background-color, #eee); }
  .chip.on { background: rgba(255,152,0,.2); color: var(--warning-color, #ef6c00); }
  .chip.adv { background: rgba(3,169,244,.15); color: var(--primary-color); }
  .rbody { padding: 0 16px 12px; }
  .chartbox { margin: 4px 0 8px; }
  .charttitle { font-size: 13px; color: var(--secondary-text-color); margin-bottom: 4px; }
  svg { max-width: 100%; height: auto; display: block; }
  .grid { stroke: var(--divider-color); stroke-width: 1; }
  .axis { fill: var(--secondary-text-color); font-size: 11px; }
  .line { fill: none; stroke-width: 2; vector-effect: non-scaling-stroke; }
  .roomline { stroke: #f57c00; }
  .setpoint { stroke: #009688; stroke-dasharray: 6 4; }
  .outdoor { stroke: #1e88e5; stroke-width: 1.5; }
  .band.heat { fill: rgba(245,124,0,.15); }
  .band.bad { fill: rgba(158,158,158,.3); }
  .band.cool { fill: rgba(30,136,229,.10); }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; font-size: 12px; color: var(--secondary-text-color); margin-top: 4px; }
  .lg { display: inline-block; width: 14px; height: 10px; margin-right: 4px; vertical-align: middle; border-radius: 2px; }
  .lg.roomline { background: #f57c00; } .lg.setpoint { background: #009688; } .lg.outdoor { background: #1e88e5; }
  .lg.heatbar { background: #f57c00; height: 5px; }
  .lg.humid { background: #26a69a; height: 5px; }
  .lg.heat { background: rgba(245,124,0,.3); } .lg.bad { background: rgba(158,158,158,.5); } .lg.cool { background: rgba(30,136,229,.25); }
  .issues { padding-left: 18px; margin: 8px 0; font-size: 14px; line-height: 1.4; }
  .issues li { margin-bottom: 8px; }
  .issues li.warning strong { color: var(--warning-color, #ef6c00); }
  .issues li.error strong { color: var(--error-color, #c62828); }
  ha-icon { --mdc-icon-size: 22px; color: var(--secondary-text-color); }
  @media (max-width: 600px) {
    .advice dl { grid-template-columns: 1fr; }
    .advice dt { margin-top: 4px; }
    .last { display: none; }
    .content { padding: 8px; }
  }
`;

if (!customElements.get("heating-optimizer-panel")) {
  customElements.define("heating-optimizer-panel", HeatingOptimizerPanel);
}
