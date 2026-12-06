/*
 * Browser tests of the Heating Optimizer panel (SYNTHETIC data).
 *
 * The panel is loaded on its own in Chromium with a fake `hass` object that
 * answers the websocket commands from tests/frontend/fixtures/result.json,
 * changed per scenario. Run:  node tests/frontend/panel.test.cjs [screenshot-dir]
 * Needs the `playwright` package and a Chromium it can launch.
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..", "..");
const PANEL = fs.readFileSync(path.join(ROOT, "custom_components/heating_optimizer/frontend/heating-optimizer-panel.js"), "utf8");
const BASE = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures/result.json"), "utf8"));
const BOILER = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures/boiler.json"), "utf8"));
const SHOTS = process.argv[2] || null;

const clone = (o) => JSON.parse(JSON.stringify(o));
let failures = 0;
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? " - " + detail : ""}`);
  if (!ok) failures += 1;
};

/* A scored home: four parts, one missing, a heating limit with a structural change. */
function scored() {
  const d = clone(BASE);
  const e = d.entries[0];
  e.result.use_week = {
    status: "ok", method: "before_control", week_from: "2026-11-26", week_until: "2026-12-02", model_from: "2026-10-31", model_until: "2026-11-27",
    days: 7, model: { base: 0.49, slope: 0.219, limit: 13.0, days: 28, rmse: 0.67 }, measured_m3: 28.45, expected_m3: 19.26, difference_m3: 9.19,
    difference_pct: 48, expected_fixed_m3: 3.44, expected_heating_m3: 15.81, margin_m3: 3.49, within_margin: false,
    rows: [{ day: "2026-11-29", outdoor: 3.2, degree_days: 9.8, gas: 6.555, expected: 2.635, difference: 3.92 }],
    margin_pct: 18, model_error_pct: 44.7, model_outdoor_min: 4.0, extrapolated_days: ["2026-11-29"], largest_day: "2026-11-29",
    house_changes: [{ kind: "dhw_off", date: "2026-11-30" }],
    starts: { status: "ok", week_days: 6, before_days: 5, week_per_day: 88.5, before_per_day: 61.2, week_per_degree_day: 9.1, before_per_degree_day: 5.2, difference_pct: 75 },
  };
  e.result.use_since = {
    status: "ok", start: "2026-12-01", until: "2026-12-02", days: 2, measured_m3: 5.1, expected_m3: 6.0, difference_m3: -0.9, difference_pct: -15,
    margin_m3: 2.3, margin_pct: 38, within_margin: true, model_error_pct: 44.7, model_outdoor_min: 4.0, extrapolated_days: [], largest_day: "2026-12-02",
    rows: [{ day: "2026-12-01", outdoor: 6, degree_days: 7, gas: 2.6, expected: 2.9, difference: -0.3 }, { day: "2026-12-02", outdoor: 5, degree_days: 8, gas: 2.5, expected: 3.1, difference: -0.6 }],
    house_changes: [], overlaps_model: false,
  };
  e.result.difference = {
    status: "ok", difference_m3: 9.19, explained_m3: 9.19, rest_m3: 0, heating_difference_m3: 6.99, divided_by_hours: true, missing: ["Badkamer"],
    items: [
      { kind: "room", name: "Kantoor", hours_per_day_before: 0, hours_per_day_week: 4.2, temperature_before: 15.5, temperature_week: 16.4, gas_m3: 3.5 },
      { kind: "hot_water", per_day_before: 0.49, per_day_week: 0.8, gas_m3: 2.2 },
      { kind: "room", name: "Woonkamer", hours_per_day_before: 5.4, hours_per_day_week: 4.9, temperature_before: 19.8, temperature_week: 20.6, gas_m3: 0.4 },
    ],
  };
  e.result.benchmark = {
    status: "ok", profile: "single_new_small_apartment", source: "CBS, De energierekening januari 2026 (aardgasverbruik per profielgroep)",
    cbs_year: 2024, cbs_m3: 550, cbs_provisional: true, home_now_m3: 505, home_before_m3: null,
    difference_pct: -8, normal_degree_days: 1487, model_days: 86, validation_error_pct: 59.2, confidence: "low",
  };
  e.assessment = {
    score: 57, verdict: "poor", season: "heating", season_mode: "auto",
    reasons: [
      { code: "use_physics", sign: -1, points: 16, pct: 42, week: 0.33, expected: 0.23 },
      { code: "waste", sign: -1, points: 15, pct: 26, hours: 4.5, heat_hours: 17.5 },
      { code: "comfort", sign: -1, points: 3, dev: 0.4, cold_pct: 1 },
    ],
    coverage: {
      coverage: 85, reliability: 62, cls: "mostly", reliability_cls: "medium",
      parts: [
        { part: "use", weight: 40, available: true, score: 60, quality: 0.8, reason: null },
        { part: "waste", weight: 20, available: true, score: 23, quality: 0.9, reason: null },
        { part: "comfort", weight: 25, available: true, score: 90, quality: 0.76, reason: null },
        { part: "installation", weight: 15, available: false, score: null, quality: null, reason: "no_boiler_power" },
      ],
    },
  };
  e.result = e.result || {};
  e.result.values = e.result.values || {};
  e.result.values.heating_limit = { value: 13.0, unit: "°C", provenance: "calculated", confidence: "low", low: 12.5, high: 14.0, samples: 85 };
  e.result.heating_limit_details = {
    fitness: "informative", relearn: true, excluded_days: 2, validation_error_pct: 62.9,
    change: { on: "2026-11-09", before: 0.12, after: 0.32, change_pct: 160, kind: "unexplained", days_after: 21 },
  };
  e.result.references = [
    { id: "a1b2c3d4e5f6", active: false, period_from: "2026-09-01", period_until: "2026-11-19", limit: 14, base: 0.2, slope: 0.27,
      days: 80, r_squared: 0.84, validation_error_pct: 58, rmse_m3_per_day: 0.3, created_at: "2026-11-20T10:00:00",
      replaced_at: "2026-11-30T10:00:00", replaced_reason: "meer ruimtes verwarmd",
      heating_behaviour: { control_active_during_period: false, demand_hours_per_day: 6.2 } },
    { id: "f6e5d4c3b2a1", active: true, period_from: "2026-11-30", period_until: "2027-01-10", limit: 13.5, base: 0.2, slope: 0.3,
      days: 42, r_squared: 0.9, validation_error_pct: 18, rmse_m3_per_day: 0.25, created_at: "2027-01-11T10:00:00",
      heating_behaviour: { control_active_during_period: true, demand_hours_per_day: 9.1 } },
  ];
  e.result.savings_breakdown = {
    reference_id: "f6e5d4c3b2a1", since: "2027-01-11", days: 21, actual_m3: 60.2, expected_m3: 68.9, saved_m3: 8.7,
    saved_low: 2.1, saved_high: 15.3, saved_pct: 12.6, valid: true, note: null, comfort_ok: true,
    predicted: { value: 85, unit: "EUR", provenance: "estimated", confidence: "low" },
  };
  return d;
}

function insufficient() {
  const d = scored();
  const a = d.entries[0].assessment;
  a.score = null;
  a.verdict = "insufficient";
  a.reasons = [{ code: "insufficient_coverage", sign: 0, pct: 25 }];
  a.coverage = { coverage: 25, reliability: 10, cls: "insufficient", reliability_cls: "low",
    parts: a.coverage.parts.map((p) => (p.part === "comfort" ? p : { ...p, available: false, score: null, quality: null, reason: p.reason || "no_data" })) };
  a.coverage.parts[0].reason = "structural_change";
  a.coverage.parts[1].reason = "no_heat_demand";
  return d;
}

/* Audit HO-A-001/020: use above a reference whose model is not validated: no score, band, provisional. */
function learning() {
  const d = scored();
  const a = d.entries[0].assessment;
  a.score = null;
  a.verdict = "learning";
  a.reasons = [
    { code: "use_physics", sign: 0, points: null, part_score: null, pct: 42, low_pct: 19, high_pct: 44, tolerance_pct: 16,
      week: 0.33, expected: 0.23, base: 13.5, status: "provisional", status_reason: "heating_limit_not_validated" },
    { code: "waste", sign: 0, points: null, part_score: 70, pct: 10, hours: 0.7, heat_hours: 7.2 },
    { code: "bypass", sign: 0, hours: 3.1 },
  ];
  a.coverage.parts[0] = { ...a.coverage.parts[0], available: false, score: null, quality: null, reason: "model_provisional" };
  d.entries[0].result.heating_limit_details = { ...(d.entries[0].result.heating_limit_details || {}),
    status: "provisional", validation_error_pct: 57.7, validation_cv_rmse_pct: 67.2, validation_nmbe_pct: 57.5, validation_extrapolates: true };
  return d;
}

function longTexts() {
  const d = scored();
  const e = d.entries[0];
  const long = "Woonkamer met open keuken en een hele lange naam die niet op een telefoonscherm past zonder af te breken";
  e.rooms.forEach((r) => { r.name = long; });
  e.assessment.reasons.unshift({ code: "finding", sign: -1, finding: "heating_window_open", room: long, hidden: false });
  e.recommendations = [{ code: "heating_window_open", room: long, title: "Verwarmen met een open raam ".repeat(6), problem: "x ".repeat(200),
    cause: "", suggestion: "", key: "k", kind: "energy", weight: 15, dismissed: false, energy_saving: {}, financial_saving: {}, confidence: "medium", evidence: {} }];
  return d;
}

async function open(browser, viewport, data, { fail = false, boiler = null, lang = "nl", extraStates = {} } = {}) {
  const page = await browser.newPage({ viewport });
  const errors = [];
  page.on("pageerror", (err) => errors.push(String(err)));
  await page.setContent("<!doctype html><html><head><meta name=viewport content='width=device-width'></head><body style='margin:0'></body></html>");
  await page.addScriptTag({ content: PANEL });
  await page.evaluate(({ data, fail, rooms, boiler, lang, extraStates }) => {
    const el = document.createElement("heating-optimizer-panel");
    document.body.appendChild(el);
    const states = {
      "sensor.bedroom_motion": { attributes: { friendly_name: "Bedroom motion", device_class: "motion" } },
      "sensor.hall_motion": { attributes: { friendly_name: "Hall motion", device_class: "motion" } },
      "binary_sensor.bedroom_motion": { attributes: { friendly_name: "Bewegingssensor slaapkamer", device_class: "motion" } },
      "binary_sensor.desk": { attributes: { friendly_name: "Bureau aanwezigheid", device_class: "occupancy" } },
      "climate.bedroom": { attributes: { friendly_name: "Thermostaat slaapkamer" } },
      ...extraStates,
    };
    el.hass = {
      language: lang, states, themes: {}, user: { is_admin: true },
      callWS: async (msg) => {
        (window.__ws = window.__ws || []).push(msg);
        if (fail) throw new Error("Verbinding met Home Assistant verbroken");
        if (msg.type === "heating_optimizer/result") return data;
        if (msg.type === "heating_optimizer/rooms") return rooms;
        if (msg.type === "heating_optimizer/boiler") return boiler || { boiler: {}, now: null, day: null };
        if (msg.type === "image/list") return [{ id: "abc123def", name: "ketel.jpg" }];
        return {};
      },
      callService: async () => {},
    };
  }, { data, fail, boiler, lang, extraStates, rooms: { rooms: [{ room_id: data.entries[0].rooms[0].room_id, name: "Slaapkamer", data: { area_id: "slaapkamer", climate_entity: "climate.bedroom", presence_sensor: "binary_sensor.bedroom_motion" } }], areas: [{ area_id: "slaapkamer", name: "Slaapkamer" }] } });
  await page.waitForTimeout(400);
  return { page, errors };
}

const shadow = (page, fn, arg) => page.evaluate(({ fn, arg }) => {
  const root = document.querySelector("heating-optimizer-panel").shadowRoot;
  return new Function("root", "arg", fn)(root, arg);
}, { fn, arg });

async function noOverflow(page) {
  return page.evaluate(() => {
    const root = document.querySelector("heating-optimizer-panel").shadowRoot;
    const vw = window.innerWidth;
    // elements inside a horizontally scrolling strip (the tab bar) may extend past the edge
    const inScroller = (n) => {
      for (let p = n.parentElement; p; p = p.parentElement) {
        const o = getComputedStyle(p).overflowX;
        if (o === "auto" || o === "scroll") return true;
      }
      return false;
    };
    const wide = [...root.querySelectorAll("*")].filter((n) => n.getBoundingClientRect().right > vw + 1 && n.getBoundingClientRect().width > 0 && !inScroller(n))
      .map((n) => `${n.tagName.toLowerCase()}.${[...n.classList].join(".")}`);
    return { ok: document.documentElement.scrollWidth <= vw + 1 && wide.length === 0, wide: wide.slice(0, 5) };
  });
}

async function shot(page, name) {
  if (!SHOTS) return;
  fs.mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: path.join(SHOTS, name + ".png"), fullPage: true });
}

(async () => {
  const browser = await chromium.launch();
  const views = { desktop: { width: 1280, height: 900 }, mobile: { width: 390, height: 844 } };
  for (const [vname, vp] of Object.entries(views)) {
    // 1. scored home: coverage line, "Wat is gemeten", missing part with reason and need
    let { page, errors } = await open(browser, vp, scored());
    check(`${vname}: no script errors`, errors.length === 0, errors.join(" | "));
    const tilesText = await shadow(page, "return root.querySelector('.ovgrid')?.textContent.replace(/\\s+/g, ' ') || ''");
    check(`${vname}: weekly card compares with the home's own model`, /\+48%/.test(tilesText) && /Meer dan normaal/.test(tilesText) && /vóór de automatische regeling/.test(tilesText) && !/Gas per graaddag deze week/.test(tilesText), tilesText.slice(0, 300));
    const bars = await shadow(page, "return { bars: root.querySelectorAll('.ov-hero .wbar').length, exp: root.querySelectorAll('.ov-hero .wexp').length, where: root.querySelectorAll('.ov-where .dbar').length }");
    check(`${vname}: week chart has a bar and an expected marker per day; difference as bars`, bars.bars === 1 && bars.exp === 1 && bars.where === 3, JSON.stringify(bars));
    check(`${vname}: tile explains fixed use, heating, margin and the model`, /3,4 m³ vaste lasten/.test(tilesText) && /15,8 m³ verwarming/.test(tilesText) && /tot 3,5 m³/.test(tilesText), "");
    const heroText = await shadow(page, "return root.querySelector('.ov-hero')?.textContent || ''");
    check(`${vname}: week label names the 7 full days and says it rolls`, /laatste 7 volle dagen \(26 nov\.? t\/m 2 dec\.?\)/.test(heroText) && /schuift elke dag/.test(heroText), heroText.slice(0, 200));
    check(`${vname}: reliability next to the percentage`, /44,7% per dag/.test(heroText) && /±3,5 m³ \(±18%\)/.test(heroText) && /1 van deze dagen waren kouder/.test(heroText), "");
    check(`${vname}: hot water off recorded as a change to the house`, /Warm water staat sinds 30 november uit/.test(heroText), "");
    const bold = await shadow(page, "return root.querySelector('.ov-hero .odays li.largest b')?.textContent || ''");
    check(`${vname}: per-day rows, largest difference in bold`, /\+3,9 m³/.test(bold), bold);
    check(`${vname}: since the last change is shown with its own uncertainty`, /Sinds de laatste wijziging \(1 dec\.? t\/m 2 dec\.?\)/.test(heroText) && /-15%/.test(heroText) && /Binnen de onzekerheid/.test(heroText), heroText.slice(heroText.indexOf("Sinds"), heroText.indexOf("Sinds") + 300));
    check(`${vname}: breakdown names the rooms, hot water and the rest`, /Waar komt het verschil vandaan/.test(tilesText) && /Kantoor: 0,0 → 4,2 uur/.test(tilesText)
      && /Overig gas \(koken en warm water\): 0,49 → 0,80 m³ per dag/.test(tilesText) && !/Niet toe te wijzen/.test(tilesText) && /verdeeld naar de extra uren warmtevraag/.test(tilesText) && /Badkamer/.test(tilesText), tilesText.slice(tilesText.indexOf("Waar komt"), tilesText.indexOf("Waar komt") + 400));
    check(`${vname}: boiler starts per degree day in the tile`, /Ketelstarts: 9,1 per graaddag deze week, 5,2 vóór de regeling \(\+75%\)/.test(tilesText) && /88,5 tegen 61,2/.test(tilesText), tilesText.slice(tilesText.indexOf("Ketelstarts"), tilesText.indexOf("Ketelstarts") + 200));
    const cov = await shadow(page, "return root.querySelector('.hcov')?.textContent || ''");
    check(`${vname}: coverage and reliability shown`, /Meetdekking 85%/.test(cov) && /betrouwbaarheid middel/.test(cov) && /grotendeels onderbouwd/.test(cov), cov);
    await shadow(page, "root.querySelector('details.hwhy').open = true");
    const parts = await shadow(page, "return [...root.querySelectorAll('.covlist li')].map((li) => li.textContent.trim())");
    check(`${vname}: 'Wat is gemeten' lists all four parts`, parts.length === 4, JSON.stringify(parts));
    check(`${vname}: missing part says why and what is needed`, parts.some((t) => /installatie/.test(t) && /ontbreekt/.test(t) && /stroommeting/.test(t)));
    let ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (overview)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-overview`);
    // heating limit details on the control tab
    await shadow(page, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /Regeling/.test(t.textContent))?.click()");
    await page.waitForTimeout(200);
    const lim = await shadow(page, "return root.textContent");
    check(`${vname}: heating limit band, fitness and change shown`,
      /waarschijnlijk tussen 12,5 en 14,0/.test(lim) && /Ter informatie/.test(lim) && /veranderde blijvend/.test(lim), "");
    // set a room by hand: − / + change the shown target at once, one command after the last tap
    const steps = await shadow(page, "return root.querySelectorAll('.rcard .stepbtn').length");
    check(`${vname}: − and + buttons in every room card`, steps >= 2, String(steps));
    const plus = "[...root.querySelectorAll('.rcard .stepbtn')].find((x) => x.dataset.delta === '0.5').click()";
    const shown = "return root.querySelector('.rcard .rctarget b')?.textContent || ''";
    await shadow(page, plus);
    await page.waitForTimeout(50);
    const first = await shadow(page, shown);
    await shadow(page, plus);
    await page.waitForTimeout(50);
    const after = await shadow(page, shown);
    const num = (t) => parseFloat(t.replace(',', '.'));
    check(`${vname}: each tap on + shows half a degree more at once`, num(after) === num(first) + 0.5, `${first} -> ${after}`);
    await page.waitForTimeout(1400);
    const sent = await page.evaluate(() => (window.__ws || []).filter((m) => m.type === "heating_optimizer/override"));
    check(`${vname}: one override command after the last tap`, sent.length === 1 && sent[0].temperature === num(after), JSON.stringify(sent));
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (control)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-control`);
    // reference models and savings on the details tab
    await shadow(page, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /Details/.test(t.textContent))?.click()");
    await page.waitForTimeout(200);
    const det = await shadow(page, "return root.textContent");
    check(`${vname}: reference history and savings with margin shown`,
      /Referentiemodel/.test(det) && /f6e5d4c3b2a1/.test(det) && /a1b2c3d4e5f6/.test(det) && /Geschatte besparing/.test(det) && /\(2 tot 15\)/.test(det), "");
    check(`${vname}: similar households: home in a normal year, CBS profile, verdict, source`,
      /Vergelijkbare huishoudens/.test(det) && /Een bewoner in nieuw, klein appartement \(CBS 2024, voorlopig\)/.test(det)
      && /505 m³/.test(det) && /550 m³/.test(det) && /8 % minder gas/.test(det) && /nog onzeker|Nog onzeker/.test(det) && /De energierekening/.test(det), "");
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (details)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-details`);
    await page.close();

    // 2. too little measured: no total score, reasons per part
    ({ page, errors } = await open(browser, vp, insufficient()));
    const hero = await shadow(page, "return root.querySelector('.hero')?.textContent || ''");
    check(`${vname}: insufficient coverage shows no score`, /Te weinig gemeten/.test(hero) && !/\b57\b/.test(hero), "");
    await shadow(page, "root.querySelector('details.hwhy').open = true");
    const miss = await shadow(page, "return root.querySelector('.covlist')?.textContent || ''");
    check(`${vname}: structural change and missing heat demand explained`, /blijvend veranderd/.test(miss) && /warmtevraag/.test(miss), "");
    await shot(page, `${vname}-insufficient`);
    await page.close();

    // 2b. learning: use shown with band and provisional, no score, no "leaking" claim, how-calculated
    ({ page, errors } = await open(browser, vp, learning()));
    const lhero = await shadow(page, "return root.querySelector('.hero')?.textContent || ''");
    check(`${vname}: learning verdict without a score`, /Nog in de leerfase/.test(lhero) && !/lekken/.test(lhero) && !/\b57\b/.test(lhero), "");
    await shadow(page, "root.querySelector('details.hwhy').open = true; const h = root.querySelector('details.hhow'); if (h) h.open = true");
    const why = await shadow(page, "return root.querySelector('details.hwhy')?.textContent || ''");
    check(`${vname}: band, provisional and part score shown`, /tussen 19% en 44%/.test(why) && /Voorlopig/.test(why) && /deelscore 70\/100/.test(why), "");
    check(`${vname}: 'Hoe is dit berekend?' with validation metrics`, /Hoe is dit berekend/.test(why) && /CV\(RMSE\) 67%/.test(why) && /kouder dan alle leerdagen/.test(why), "");
    check(`${vname}: bypass heat not called waste`, /Telt niet als verspilling/.test(why), "");
    check(`${vname}: no script errors (learning)`, errors.length === 0, errors.join("; "));
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (learning)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-learning`);
    await page.close();

    // 3. long texts must wrap, not push the page wider
    ({ page, errors } = await open(browser, vp, longTexts()));
    ov = await noOverflow(page);
    check(`${vname}: long texts wrap`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-long`);
    await page.close();

    // 4. connection error is shown, not a blank page
    ({ page, errors } = await open(browser, vp, scored(), { fail: true }));
    const err = await shadow(page, "return root.textContent");
    check(`${vname}: error message shown`, /Verbinding met Home Assistant verbroken/.test(err), "");
    await page.close();

    // 5. room editor: native selects, several presence sensors
    ({ page, errors } = await open(browser, vp, scored()));
    await shadow(page, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /Instellingen/.test(t.textContent))?.click()");
    await page.waitForTimeout(200);
    await shadow(page, "root.querySelector('[data-room-edit]:not([data-room-edit=\\'\\'])')?.click()");
    await page.waitForTimeout(400);
    const sel = await shadow(page, `
      const s = root.querySelector('select[data-rf-add="presence_sensor"]');
      if (!s) return null;
      return { options: [...s.options].map((o) => o.textContent), chips: [...root.querySelectorAll('.echip')].map((c) => c.textContent) };`);
    check(`${vname}: presence uses a native select with matching sensors`, !!sel && sel.options.some((o) => /Bureau aanwezigheid/.test(o)), JSON.stringify(sel));
    check(`${vname}: existing sensor shown as a chip`, !!sel && sel.chips.some((c) => /Bewegingssensor slaapkamer/.test(c)), "");
    if (sel) {
      await page.evaluate(() => {
        const root = document.querySelector("heating-optimizer-panel").shadowRoot;
        const s = root.querySelector('select[data-rf-add="presence_sensor"]');
        s.value = "binary_sensor.desk";
        s.dispatchEvent(new Event("change", { bubbles: true }));
      });
      await page.waitForTimeout(200);
      const chips = await shadow(page, "return [...root.querySelectorAll('.echip')].map((c) => c.textContent)");
      check(`${vname}: adding a second presence sensor works`, chips.some((c) => /Bureau aanwezigheid/.test(c)), JSON.stringify(chips));
    }
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (room editor)`, ov.ok, ov.wide.join(", "));
    // the editor scrolls inside the sheet: the save button can be reached
    const reach = await page.evaluate(() => {
      const root = document.querySelector("heating-optimizer-panel").shadowRoot;
      const body = root.querySelector(".mbody");
      if (!body) return false;
      body.scrollTop = body.scrollHeight;
      const btn = root.querySelector("[data-rf-save]").getBoundingClientRect();
      return btn.top >= 0 && btn.bottom <= window.innerHeight;
    });
    check(`${vname}: save button reachable in the room editor`, reach, "");
    await shot(page, `${vname}-room-editor`);
    await page.close();

    // 6. boiler page, detection unreliable (threshold inside the pump band): no verdict, a suggestion
    const toSettings = async (pg) => {
      await shadow(pg, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /^(Ketel|Boiler)$/.test(t.textContent.trim()))?.click()");
      await pg.waitForTimeout(600);
    };
    ({ page, errors } = await open(browser, vp, scored(), { boiler: BOILER.unreliable }));
    await toSettings(page);
    const bt = await shadow(page, "return root.querySelector('.content')?.textContent || ''");
    check(`${vname}: boiler says the burner is estimated from power`, /Geschat op basis van elektrisch vermogen/.test(bt), "");
    check(`${vname}: unreliable detection gives no cycling verdict`, /geen oordeel: detectie onbetrouwbaar/.test(bt) && !/herhaald vermoedelijk pendelen/.test(bt), "");
    check(`${vname}: threshold in the pump band explained, gas rate impossible for this burner`, /ligt in een vast vermogensniveau/.test(bt) && /minder dan zijn laagste stand/.test(bt), "");
    check(`${vname}: burner numbers of an unreliable detection are marked uncertain`, /onzeker: zie betrouwbaarheid/.test(bt) && /niet bruikbaar voor conclusies/.test(bt), "");
    check(`${vname}: raw crossings shown next to filtered starts`, /ruw: \d+ drempelovergangen/.test(bt), "");
    check(`${vname}: median labelled as median`, /Mediane brandduur/.test(bt) && !/Gemiddelde brandduur/.test(bt), "");
    check(`${vname}: gas breakdown with categories and tariff`, /Gemeten gas \(totaal\)/.test(bt) && /niet apart te bepalen/.test(bt) && /Gebruikt tarief/.test(bt), "");
    check(`${vname}: no script errors (boiler)`, errors.length === 0, errors.join(" | "));
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (boiler)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-boiler-unreliable`);
    // the suggestion opens the editor with the value filled in, nothing saved yet
    await shadow(page, "root.querySelector('[data-boiler-suggest]')?.click()");
    await page.waitForTimeout(300);
    const val = await shadow(page, "return root.querySelector('[data-be=\"burner_threshold\"]')?.value || ''");
    check(`${vname}: suggestion fills the editor`, /^6\d$/.test(val), val);
    const kinds = await shadow(page, "return [...(root.querySelector('select[data-be=\"water_kind\"]')?.options || [])].map((o) => o.value)");
    check(`${vname}: water sensor type can be chosen`, kinds.includes("flow_l_min") && kinds.includes("meter_m3"), JSON.stringify(kinds));
    await page.close();

    // 7. boiler page, reliable detection: cycling with causes; English
    ({ page, errors } = await open(browser, vp, scored(), { boiler: BOILER.reliable, lang: "en" }));
    await toSettings(page);
    const rt = await shadow(page, "return root.querySelector('.content')?.textContent || ''");
    check(`${vname}: reliable detection, repeated cycling, installer`, /repeated suspected short cycling/.test(rt) && /qualified installer/.test(rt), "");
    check(`${vname}: load below the burner minimum explained`, /cannot go below 8(\.0)? kW/.test(rt) && /lowest burner setting 8(\.0)? kW/.test(rt), "");
    check(`${vname}: causes point at the boiler side`, /the boiler switches itself on and off/.test(rt) && /Shadow estimate/.test(rt), "");
    check(`${vname}: possible hot water shown apart`, /min possible/.test(rt), "");
    await shadow(page, "root.querySelectorAll('.card.boiler details.hhow').forEach((d) => { d.open = true; })");
    const how = await shadow(page, "return [...root.querySelectorAll('.card.boiler details.hhow')].map((d) => d.textContent).join(' ')");
    check(`${vname}: 'How is this calculated?' for detection, cycling and gas`, /hysteresis/.test(how) && /sliding window/.test(how) && /Burner time is not turned into gas/.test(how), "");
    check(`${vname}: no script errors (boiler en)`, errors.length === 0, errors.join(" | "));
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (boiler en)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-boiler-reliable`);
    await page.close();

    // 8. rooms tab: traffic light for humidity, heating in red, ventilation without class letter
    const roomy = scored();
    const rr = roomy.entries[0].rooms[0];
    rr.sources = { ...rr.sources, humidity: "sensor.bedroom_rh", heat_demand: "sensor.bedroom_demand" };
    rr.ventilation_type = "natural";
    const extraStates = {
      "climate.bedroom": { state: "heat", attributes: { friendly_name: "Thermostaat slaapkamer", current_temperature: 17.0, temperature: 20.0 } },
      "sensor.bedroom_rh": { state: "72", attributes: { unit_of_measurement: "%" } },
      "sensor.bedroom_demand": { state: "80", attributes: { unit_of_measurement: "%" } },
    };
    ({ page, errors } = await open(browser, vp, roomy, { extraStates }));
    await shadow(page, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /Ruimtes/.test(t.textContent))?.click()");
    await page.waitForTimeout(300);
    const tiles = await shadow(page, `return [...root.querySelectorAll('details.room .live .stat')].map((t) => ({ cls: t.className, text: t.textContent.replace(/\\s+/g, ' ').trim() }))`);
    const find = (re) => tiles.find((t) => re.test(t.text)) || { cls: "", text: "" };
    const hum = find(/Luchtvochtigheid/i), heat = find(/Verwarming/i), now = find(/^Nu/i), vent = find(/Ventilatie/i);
    check(`${vname}: humidity 72 % is red with a word`, /tone-bad/.test(hum.cls) && /Te vochtig/.test(hum.text), JSON.stringify(hum));
    check(`${vname}: heating is red`, /tone-bad/.test(heat.cls) && /Verwarmt/.test(heat.text) && /80 %/.test(heat.text), JSON.stringify(heat));
    check(`${vname}: 3 degrees too cold while warming up is orange, not red`, /tone-warn/.test(now.cls) && /Warmt op/.test(now.text), JSON.stringify(now));
    check(`${vname}: ventilation without class letter`, /Natuurlijk/.test(vent.text) && !/\(A\)/.test(vent.text), vent.text);
    const head = await shadow(page, "return root.querySelector('details.room .rtitle .pill')?.className + ' ' + root.querySelector('details.room .rtitle .pill')?.textContent");
    check(`${vname}: room header shows one calm status label`, /tone-bad/.test(head) && /Verwarmt/.test(head), head);
    check(`${vname}: no script errors (rooms)`, errors.length === 0, errors.join(" | "));
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (rooms)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-rooms`);
    await page.close();

    // 8a. Bewaken: the safety limit is a floor, a warmer room is not "too warm"
    const watch = scored();
    const wr = watch.entries[0].rooms[0];
    wr.sources = { ...wr.sources, heat_demand: "sensor.bedroom_demand" };
    const wc = watch.entries[0].control;
    wc.rooms = wc.rooms || {};
    wc.rooms[wr.room_id] = { ...(wc.rooms[wr.room_id] || {}), room_mode: "monitor", safety_limit: 14.0, decision: { setpoint: 14.0 } };
    const watchStates = {
      "climate.bedroom": { state: "heat", attributes: { friendly_name: "Thermostaat slaapkamer", current_temperature: 15.6, temperature: 14.0 } },
      "sensor.bedroom_demand": { state: "70", attributes: { unit_of_measurement: "%" } },
    };
    ({ page, errors } = await open(browser, vp, watch, { extraStates: watchStates }));
    await shadow(page, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /Ruimtes/.test(t.textContent))?.click()");
    await page.waitForTimeout(300);
    const wtiles = await shadow(page, `return [...root.querySelectorAll('details.room .live .stat')].map((t) => ({ cls: t.className, text: t.textContent.replace(/\\s+/g, ' ').trim() }))`);
    const wnow = wtiles.find((t) => /^Nu/i.test(t.text)) || { cls: "", text: "" };
    check(`${vname}: Bewaken above the limit is fine, not too warm`, /tone-good/.test(wnow.cls) && /Boven de grens/.test(wnow.text) && !/warm/i.test(wnow.text), JSON.stringify(wnow));
    check(`${vname}: no script errors (Bewaken)`, errors.length === 0, errors.join(" | "));
    await page.close();

    // 8a2. compensated for the thermostat's own reading: one short line
    const comp = scored();
    const cr = comp.entries[0].rooms[0];
    cr.sources = { ...cr.sources, temperature: "sensor.bedroom_station" };
    comp.entries[0].control.mode = "active";
    Object.assign(comp.entries[0].control.rooms[cr.room_id], { compensate: true, enabled: true, schedule: "schedule.bedroom",
      reading: { room_ok: true, parts: [{ kind: "thermostat", entity_id: "climate.bedroom", name: "Woonkamer" }, { kind: "sensor", entity_id: "sensor.bedroom_station", name: "Weather station", trusted: true }] }, room_mode: "comfort", safety_limit: 14.4, decision: { setpoint: 20.0, command: 19.6, reason: "comfort" } });
    const compStates = {
      "climate.bedroom": { state: "heat", attributes: { friendly_name: "Thermostaat slaapkamer", current_temperature: 20.0, temperature: 19.6 } },
      "sensor.bedroom_station": { state: "20.7", attributes: { unit_of_measurement: "°C", friendly_name: "Weather station" } },
    };
    ({ page, errors } = await open(browser, vp, comp, { extraStates: compStates }));
    await shadow(page, "[...root.querySelectorAll('.tab, [data-tab]')].find((t) => /Regeling/.test(t.textContent))?.click()");
    await page.waitForTimeout(300);
    const whyLine = await shadow(page, "return [...root.querySelectorAll('.rcwhy')].map((x) => x.textContent).join(' | ')");
    check(`${vname}: compensation in one short line`, /Thermostaat 19,6° · tado meet 0,4° lager dan gemiddeld 20,4°/.test(whyLine) && !/\+/.test(whyLine), whyLine);
    check(`${vname}: no script errors (compensation)`, errors.length === 0, errors.join(" | "));
    await page.close();

    // 8b. overview without starts per degree day: the boiler tile instead; no long text blocks
    const noStarts = scored();
    delete noStarts.entries[0].result.use_week.starts;
    ({ page, errors } = await open(browser, vp, noStarts, { boiler: BOILER.reliable }));
    await page.waitForTimeout(500);
    const kb = await shadow(page, "return root.querySelector('.ovcard.kboiler')?.textContent.replace(/\\s+/g, ' ') || ''");
    check(`${vname}: boiler tile says flow/return are not measured instead of hiding them`, /aanvoer\/retour: niet gemeten/.test(kb), kb);
    check(`${vname}: overview shows a boiler tile with state and cycling`, /Ketel/.test(kb) && /(Pomp|Brander aan|Stand-by)/.test(kb) && /Pendelen: Herhaald/.test(kb), kb);
    const rs = await shadow(page, "return { reassure: !!root.querySelector('details.reassure'), bench: root.querySelector('.ov-bench')?.textContent || '' }");
    check(`${vname}: no text block on the overview; similar households as a card`, !rs.reassure && /Jaarverbruik vergeleken/.test(rs.bench), JSON.stringify(rs).slice(0, 200));
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (overview with boiler)`, ov.ok, ov.wide.join(", "));
    await shot(page, `${vname}-overview-boiler`);
    await page.close();

    // 9. boiler photo: choose an image uploaded in Home Assistant
    ({ page, errors } = await open(browser, vp, scored(), { boiler: BOILER.reliable }));
    await toSettings(page);
    await shadow(page, "root.querySelector('[data-boiler-edit]')?.click()");
    await page.waitForTimeout(500);
    const opts = await shadow(page, "return [...(root.querySelector('select[data-be-img]')?.options || [])].map((o) => o.value)");
    check(`${vname}: uploaded images can be chosen`, opts.includes("/api/image/serve/abc123def/512x512"), JSON.stringify(opts));
    await page.evaluate(() => {
      const root = document.querySelector("heating-optimizer-panel").shadowRoot;
      const sel = root.querySelector("select[data-be-img]");
      sel.value = "/api/image/serve/abc123def/512x512";
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    });
    await page.waitForTimeout(300);
    const prev = await shadow(page, "return root.querySelector('img.bprev')?.getAttribute('src') || ''");
    check(`${vname}: chosen image is previewed`, prev === "/api/image/serve/abc123def/512x512", prev);
    check(`${vname}: upload button present`, await shadow(page, "return !!root.querySelector('input[type=file][data-be-upload]')"), "");
    ov = await noOverflow(page);
    check(`${vname}: no horizontal overflow (photo editor)`, ov.ok, ov.wide.join(", "));
    await page.close();
  }
  await browser.close();
  console.log(failures ? `\n${failures} check(s) failed` : "\nall checks passed");
  process.exit(failures ? 1 : 0);
})();
