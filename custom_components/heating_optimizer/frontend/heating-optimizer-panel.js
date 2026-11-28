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
    title: "Verwarming",
    subtitle: "Heating Optimizer",
    refresh: "Analyse nu uitvoeren",
    refreshing: "Analyse loopt…",
    lastAnalysis: "Laatste analyse",
    noAnalysis: "De eerste analyse is nog niet klaar. Die start ongeveer een minuut na het opstarten van Home Assistant.",
    noEntry: "Heating Optimizer is nog niet ingesteld. Ga naar Instellingen → Apparaten en diensten.",
    loading: "Laden…",
    loadError: "Kon de gegevens niet laden",
    overview: "Overzicht",
    advice: "Adviezen",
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
    unknown: "Onbekend",
    why: "Waarom onbekend?",
    whatIsThis: "Wat betekent dit?",
    chart: "Temperatuur afgelopen 48 uur",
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
  },
  en: {
    title: "Heating",
    subtitle: "Heating Optimizer",
    refresh: "Run analysis now",
    refreshing: "Analysis running…",
    lastAnalysis: "Last analysis",
    noAnalysis: "The first analysis has not finished yet. It starts about a minute after Home Assistant has started.",
    noEntry: "Heating Optimizer is not set up yet. Go to Settings → Devices & services.",
    loading: "Loading…",
    loadError: "Could not load data",
    overview: "Overview",
    advice: "Recommendations",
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
    unknown: "Unknown",
    why: "Why unknown?",
    whatIsThis: "What does this mean?",
    chart: "Temperature, last 48 hours",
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
  },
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
  },
};

const UNKNOWN_HELP = {
  nl: {
    house_heat_loss: "Dit wordt berekend uit minstens 10 dagen gasverbruik naast de binnen- en buitentemperatuur. Daarvoor moeten alle verwarmde ruimtes zijn toegevoegd, met een temperatuursensor die statistieken bijhoudt (bijvoorbeeld sensor.<ruimte>_temperatuur van Tado). Weet je de waarde al uit een energieadvies? Vul hem in bij Instellingen → Apparaten en diensten → Heating Optimizer → Opties.",
    heat_loss_coefficient: "Bij cv-verwarming is niet te meten hoeveel warmte deze ene kamer krijgt: de gasmeter meet het hele huis. Alleen bij elektrische verwarming met een vermogensmeter in deze ruimte kan dit worden berekend.",
    season_cost: "Hiervoor is het warmteverlies van de woning nodig (gemeten of zelf ingevuld).",
    savings_potential: "Geen van de huidige adviezen heeft een besparing die met je metingen in euro's te onderbouwen is. Liever geen getal dan een verzonnen getal.",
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
    ["Betrouwbaarheid", "Hoog, middel of laag, afhankelijk van hoeveel periodes of dagen de waarde onderbouwen. Bij onvoldoende data toont Heating Optimizer bewust geen getal."],
    ["Bandbreedte", "De laagste en hoogste waarde die met de data verenigbaar is. Hoe smaller, hoe zekerder."],
    ["W/K", "Watt per kelvin: hoeveel vermogen een woning of kamer verliest per graad verschil tussen binnen en buiten."],
    ["COP", "Coefficient of Performance: hoeveel kWh warmte een warmtepomp of airco maakt uit 1 kWh stroom."],
    ["Tijdconstante", "Maat voor de traagheid van een ruimte. Een kamer met een tijdconstante van 10 uur koelt langzaam af; bij 3 uur gaat het snel."],
  ],
  en: [
    ["°C for differences", "Where a difference between temperatures is shown (stability, overshoot, deviation), 0.3 °C means three tenths of a degree difference. Earlier versions showed K (kelvin); a difference of 1 K equals 1 °C."],
    ["Measured, calculated, estimated, user-provided", "Measured comes straight from a meter. Calculated is derived directly from measurements. Estimated depends on a model or assumption. User-provided you entered yourself."],
    ["Confidence", "High, medium or low depending on how many periods or days support the value. With insufficient data no number is shown on purpose."],
    ["Range", "Lowest and highest value consistent with the data."],
    ["W/K", "Watts per kelvin: power lost per degree difference between inside and outside."],
    ["COP", "Coefficient of Performance: kWh of heat a heat pump makes from 1 kWh of electricity."],
    ["Time constant", "How slowly a room reacts. 10 hours: cools slowly; 3 hours: cools fast."],
  ],
};

const HOME_ORDER = [
  "heating_cost_today", "heating_cost_month", "gas_today", "heating_gas_today", "gas_cost_month",
  "heat_cost_per_kwh", "breakeven_cop", "house_heat_loss", "season_cost", "savings_potential",
];
const ROOM_ORDER = [
  "heating_rate", "cooling_rate", "heatup_time", "recovery_minutes_per_degree", "time_constant",
  "equilibrium_offset", "stability", "setpoint_deviation", "overshoot", "heating_hours_per_day",
  "window_open_heating_minutes", "indoor_outdoor_slope", "heat_loss_coefficient",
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
    this._charts = {};
    this._timer = null;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._render();
      this._load();
    } else {
      this._updateMenuButton();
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
      this._dataKey = key;
      this._data = data;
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
    const digits = ["m³"].includes(unit) ? 3 : ["min", "W/K", "min/°C"].includes(unit) ? 0 : Math.abs(val) < 10 ? 2 : 1;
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
      .join(" ");
  }

  _badge(v) {
    if (!v) return "";
    const p = PROVENANCE[this._lang][v.provenance] || v.provenance;
    const c = CONFIDENCE[this._lang][v.confidence] || v.confidence;
    return `<span class="badge ${esc(v.confidence)}" title="${esc(this._t("confidence"))}: ${esc(c)}">${esc(p)} · ${esc(c)}</span>`;
  }

  _metricRow(key, v, currency) {
    const m = METRICS[this._lang][key] || METRICS.en[key] || [key, ""];
    const formatted = this._fmtValue(key, v, currency);
    const known = formatted !== null && v?.confidence !== "insufficient";
    const extra = [];
    if (known && v.low !== null && v.high !== null && v.low !== undefined && v.low !== v.high) {
      extra.push(`${this._t("range")}: ${esc(this._fmtValue(key, { ...v, value: v.low }, currency))} – ${esc(this._fmtValue(key, { ...v, value: v.high }, currency))}`);
    }
    if (known && v.samples) extra.push(`${this._t("samples")} ${v.samples} ${this._t("periods")}`);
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
    const conf = CONFIDENCE[this._lang][rec.confidence] || rec.confidence;
    return `
      <div class="advice">
        <div class="ahead">
          <ha-icon icon="mdi:lightbulb-on-outline"></ha-icon>
          <div>
            <div class="atitle">${esc(rec.title)}</div>
            ${rec.room ? `<div class="muted">${esc(this._t("room"))}: ${esc(rec.room)}</div>` : ""}
          </div>
          <span class="badge ${esc(rec.confidence)}">${esc(this._t("confidence"))}: ${esc(conf)}</span>
        </div>
        <dl>
          <dt>${esc(this._t("problem"))}</dt><dd>${esc(rec.problem)}</dd>
          <dt>${esc(this._t("cause"))}</dt><dd>${esc(rec.cause)}</dd>
          <dt>${esc(this._t("suggestion"))}</dt><dd>${esc(rec.suggestion)}</dd>
          <dt>${esc(this._t("comfort"))}</dt><dd>${esc(rec.comfort_impact)}</dd>
          <dt>${esc(this._t("saving"))}</dt><dd>${esc(sav)}</dd>
        </dl>
        ${rec.requires_installer ? `<div class="warn"><ha-icon icon="mdi:account-hard-hat"></ha-icon> ${esc(this._t("installer"))}</div>` : ""}
        <details class="evidence"><summary>${esc(this._t("evidence"))}</summary><pre>${esc(JSON.stringify(rec.evidence, null, 2))}</pre></details>
      </div>`;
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

  _roomCard(room, currency) {
    const p = room.profile;
    const open = this._openRooms.has(room.room_id);
    const demandEntity = room.sources.heat_demand || room.sources.climate;
    let heating = null;
    if (demandEntity && this._hass.states[demandEntity]) {
      const st = this._hass.states[demandEntity];
      heating = room.sources.heat_demand ? Number(st.state) > 0 || st.state === "on" : st.attributes.hvac_action === "heating";
    }
    const climate = room.sources.climate ? this._hass.states[room.sources.climate] : null;
    const tempNow = climate?.attributes?.current_temperature;
    const target = climate?.state === "off" ? null : climate?.attributes?.temperature;
    const issues = p ? p.issues.filter((i) => i.severity !== "info") : [];
    return `
      <details class="room card" data-room="${esc(room.room_id)}" ${open ? "open" : ""}>
        <summary class="rhead">
          <ha-icon icon="mdi:door"></ha-icon>
          <span class="rname">${esc(room.name)}</span>
          ${tempNow != null ? `<span class="now">${esc(this._fmtNumber(tempNow, 1))} °C${target != null ? ` → ${esc(this._fmtNumber(target, 1))} °C` : ""}</span>` : ""}
          ${heating === null ? "" : `<span class="chip ${heating ? "on" : ""}">${esc(heating ? this._t("heatingNow") : this._t("notHeating"))}</span>`}
          ${room.recommendations.length ? `<span class="chip adv">${room.recommendations.length} ${esc(this._t("advice").toLowerCase())}</span>` : ""}
        </summary>
        <div class="rbody">
          <div class="chartbox" id="chart-${esc(room.room_id)}">${open ? this._chartHtml(room) : ""}</div>
          ${p ? ROOM_ORDER.map((k) => this._metricRow(k, p.values[k], currency)).join("") : `<p class="muted">${esc(this._t("noAnalysis"))}</p>`}
          ${p ? `<div class="metric static"><span class="mlabel">${esc(this._t("roomQuality"))}</span><span class="mvalue">${esc(this._fmtNumber(p.data_quality, 0))} %</span></div>` : ""}
          ${room.recommendations.map((r) => this._adviceCard(r, currency)).join("")}
          ${issues.length ? `<h4>${esc(this._t("dataQuality"))}</h4>${this._issueList(issues)}` : ""}
        </div>
      </details>`;
  }

  _chartHtml(room) {
    const c = this._charts[room.room_id];
    if (!c) {
      this._loadChart(room);
      return `<p class="muted">${esc(this._t("loading"))}</p>`;
    }
    if (c.error || !c.series.room.length) return `<p class="muted">${esc(c.error || this._t("chartNoData"))}</p>`;
    return this._svg(room, c);
  }

  async _loadChart(room) {
    if (this._charts[room.room_id] !== undefined) return;
    this._charts[room.room_id] = null;
    const end = new Date();
    const start = new Date(end.getTime() - 48 * 3600 * 1000);
    const outdoor = this._data?.entries?.[0]?.settings?.outdoor_temperature;
    const ids = [room.sources.temperature, room.sources.climate, outdoor].filter(Boolean);
    const series = { room: [], setpoint: [], outdoor: [] };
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
      if (room.sources.temperature) {
        for (const r of rows(room.sources.temperature)) series.room.push([r.t, parseFloat(r.s)]);
      }
      if (room.sources.climate) {
        for (const r of rows(room.sources.climate)) {
          if (!room.sources.temperature) series.room.push([r.t, parseFloat(r.a.current_temperature)]);
          series.setpoint.push([r.t, r.s === "off" ? NaN : parseFloat(r.a.temperature)]);
        }
      }
      if (outdoor) for (const r of rows(outdoor)) series.outdoor.push([r.t, parseFloat(r.s)]);
      const box0 = this.shadowRoot.getElementById(`chart-${room.room_id}`);
      this._charts[room.room_id] = { start: start.getTime(), end: end.getTime(), series, width: box0?.clientWidth };
    } catch (err) {
      this._charts[room.room_id] = { error: `${this._t("loadError")}: ${err?.message || err}`, series: { room: [] } };
    }
    const box = this.shadowRoot.getElementById(`chart-${room.room_id}`);
    if (box) box.innerHTML = this._chartHtml(room);
  }

  _svg(room, c) {
    const W = Math.max(300, Math.round(c.width || 800)), H = 240, L = 34, R = 8, T = 10, B = 26;
    const all = [...c.series.room, ...c.series.setpoint, ...c.series.outdoor].map((p) => p[1]).filter((v) => Number.isFinite(v));
    if (!all.length) return `<p class="muted">${esc(this._t("chartNoData"))}</p>`;
    let lo = Math.floor(Math.min(...all) - 1), hi = Math.ceil(Math.max(...all) + 1);
    if (hi - lo < 4) hi = lo + 4;
    const x = (t) => L + ((t - c.start) / (c.end - c.start)) * (W - L - R);
    const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
    const step = (pts) => {
      let d = "";
      let prev = null;
      for (const [t, v] of pts) {
        if (t < c.start) continue;
        if (!Number.isFinite(v)) { prev = null; continue; }
        d += prev === null ? `M${x(t).toFixed(1)},${y(v).toFixed(1)}` : `H${x(t).toFixed(1)}V${y(v).toFixed(1)}`;
        prev = v;
      }
      if (prev !== null) d += `H${x(c.end).toFixed(1)}`;
      return d;
    };
    const p = room.profile;
    const bands = [];
    if (p) {
      for (const s of p.cooling_segments) bands.push([Date.parse(s.start), Date.parse(s.end), "cool"]);
      for (const s of p.heating_segments) bands.push([Date.parse(s.start), Date.parse(s.end), s.reliable ? "heat" : "bad"]);
    }
    const bandSvg = bands
      .filter(([a, b]) => b > c.start)
      .map(([a, b, cls]) => `<rect class="band ${cls}" x="${x(Math.max(a, c.start)).toFixed(1)}" y="${T}" width="${Math.max(2, x(b) - x(Math.max(a, c.start))).toFixed(1)}" height="${H - T - B}"></rect>`)
      .join("");
    let grid = "";
    const stepV = hi - lo > 12 ? 4 : 2;
    for (let v = Math.ceil(lo / stepV) * stepV; v <= hi; v += stepV) {
      grid += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"></line><text class="axis" x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}°</text>`;
    }
    const every = W < 520 ? 24 : 12;
    for (let h = 0; h <= 48; h += every) {
      const t = c.start + h * 3600 * 1000;
      const label = new Date(t).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" });
      const anchor = h === 0 ? "start" : h === 48 ? "end" : "middle";
      grid += `<text class="axis" x="${x(t)}" y="${H - 8}" text-anchor="${anchor}">${esc(label)}</text>`;
    }
    return `
      <div class="charttitle">${esc(this._t("chart"))}</div>
      <svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(this._t("chart"))}">
        ${bandSvg}${grid}
        <path class="line outdoor" d="${step(c.series.outdoor)}"></path>
        <path class="line setpoint" d="${step(c.series.setpoint)}"></path>
        <path class="line roomline" d="${step(c.series.room)}"></path>
      </svg>
      <div class="legend">
        <span><i class="lg roomline"></i>${esc(this._t("chartRoom"))}</span>
        <span><i class="lg setpoint"></i>${esc(this._t("chartSetpoint"))}</span>
        <span><i class="lg outdoor"></i>${esc(this._t("chartOutdoor"))}</span>
        <span><i class="lg heat"></i>${esc(this._t("chartHeating"))}</span>
        <span><i class="lg bad"></i>${esc(this._t("chartUnreliable"))}</span>
        <span><i class="lg cool"></i>${esc(this._t("chartCooling"))}</span>
      </div>`;
  }

  _updateMenuButton() {
    const btn = this.shadowRoot?.querySelector("ha-menu-button");
    if (btn) {
      btn.hass = this._hass;
      btn.narrow = this._narrow;
    }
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
      const v = result?.values || {};
      const recs = entry.recommendations || [];
      const homeIssues = (result?.issues || []).filter((i) => i.severity !== "info" || i.code === "no_rooms");
      const allIssues = [
        ...homeIssues,
        ...entry.rooms.flatMap((r) => (r.profile?.issues || []).filter((i) => i.severity !== "info").map((i) => ({ ...i, source: `${r.name}: ${i.source}` }))),
      ];
      const tiles = ["heating_cost_today", "heating_cost_month", "gas_today", "breakeven_cop"]
        .map((k) => {
          const m = METRICS[this._lang][k] || METRICS.en[k];
          const f = this._fmtValue(k, v[k], currency);
          const known = f !== null && v[k]?.confidence !== "insufficient";
          return `<div class="tile"><div class="tlabel">${esc(m[0])}</div><div class="tvalue ${known ? "" : "unknown"}">${known ? esc(f) : esc(this._t("unknown"))}</div>${known ? this._badge(v[k]) : ""}</div>`;
        })
        .join("");
      body = `
        ${!result ? `<div class="card notice"><p>${esc(this._t("noAnalysis"))}</p></div>` : ""}
        <section>
          <h2>${esc(this._t("overview"))}</h2>
          <div class="tiles">${tiles}
            <div class="tile"><div class="tlabel">${esc(this._t("dataQuality"))}</div><div class="tvalue">${result?.data_quality == null ? esc(this._t("unknown")) : `${esc(this._fmtNumber(result.data_quality, 0))} %`}</div></div>
            <div class="tile"><div class="tlabel">${esc(this._t("advice"))}</div><div class="tvalue">${recs.length}</div></div>
          </div>
          <div class="card">${HOME_ORDER.map((k) => this._metricRow(k, v[k], currency)).join("")}</div>
        </section>
        <section>
          <h2>${esc(this._t("advice"))} (${recs.length})</h2>
          ${recs.length ? recs.map((r) => this._adviceCard(r, currency)).join("") : `<div class="card"><p class="muted">${esc(this._t("noAdvice"))}</p></div>`}
        </section>
        <section>
          <h2>${esc(this._t("rooms"))} (${entry.rooms.length})</h2>
          ${entry.rooms.length ? entry.rooms.map((r) => this._roomCard(r, currency)).join("") : `<div class="card"><p class="muted">${esc(this._t("noRooms"))}</p></div>`}
        </section>
        <section>
          <h2>${esc(this._t("dataQuality"))} (${allIssues.length} ${esc(this._t("issueCount"))})</h2>
          <div class="card">${this._issueList(allIssues)}</div>
        </section>
        <section>
          <h2>${esc(this._t("glossary"))}</h2>
          <div class="card">${(GLOSSARY[this._lang] || GLOSSARY.en).map(([k, d]) => `<details class="metric"><summary><span class="mlabel">${esc(k)}</span></summary><div class="mhelp"><p>${esc(d)}</p></div></details>`).join("")}</div>
        </section>`;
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
      <div class="content">${body}</div>`;
    this._updateMenuButton();
    this.shadowRoot.querySelector(".refresh")?.addEventListener("click", () => this._refresh());
    this.shadowRoot.querySelectorAll("details.room").forEach((el) => {
      el.addEventListener("toggle", () => {
        const id = el.dataset.room;
        if (el.open) {
          this._openRooms.add(id);
          const room = entry.rooms.find((r) => r.room_id === id);
          const box = this.shadowRoot.getElementById(`chart-${id}`);
          if (room && box && !box.innerHTML.trim()) box.innerHTML = this._chartHtml(room);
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
  .content { max-width: 980px; margin: 0 auto; padding: 16px; }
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
  .badge { font-size: 11px; padding: 2px 8px; border-radius: 10px; background: var(--secondary-background-color, #eee); color: var(--secondary-text-color); white-space: nowrap; }
  .badge.high { background: rgba(76,175,80,.15); color: var(--success-color, #2e7d32); }
  .badge.medium { background: rgba(255,152,0,.15); color: var(--warning-color, #ef6c00); }
  .badge.low { background: rgba(244,67,54,.12); color: var(--error-color, #c62828); }
  .advice { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-left: 4px solid var(--primary-color); border-radius: 12px; padding: 12px 16px; margin-bottom: 12px; }
  .ahead { display: flex; gap: 10px; align-items: flex-start; }
  .ahead > div { flex: 1; }
  .atitle { font-weight: 500; font-size: 16px; }
  .advice dl { margin: 10px 0 0; display: grid; grid-template-columns: 170px 1fr; gap: 6px 12px; font-size: 14px; line-height: 1.45; }
  .advice dt { color: var(--secondary-text-color); }
  .advice dd { margin: 0; }
  .warn { margin-top: 10px; font-size: 14px; color: var(--warning-color, #ef6c00); display: flex; align-items: center; gap: 6px; }
  .evidence summary { cursor: pointer; font-size: 13px; color: var(--secondary-text-color); margin-top: 8px; }
  .evidence pre { font-size: 11px; overflow: auto; max-height: 220px; background: var(--secondary-background-color, #f5f5f5); padding: 8px; border-radius: 6px; }
  .room { padding: 0; }
  .rhead { display: flex; align-items: center; gap: 10px; padding: 14px 16px; cursor: pointer; list-style: none; flex-wrap: wrap; }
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

customElements.define("heating-optimizer-panel", HeatingOptimizerPanel);
