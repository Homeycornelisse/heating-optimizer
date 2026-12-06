/*
 * Heating Optimizer sidebar panel.
 *
 * Plain web component: no build step, no external libraries, no network
 * access outside Home Assistant. Data comes from the `heating_optimizer/result`
 * WebSocket command and Home Assistant's own history API. It only changes the
 * integration's own entities (control mode, season, room settings) and its own
 * stored data (weekly schedules, hidden advice); never devices directly.
 */

const I18N = {
  nl: {
    dhwDisabled: "Automatisch uitzetten van warm water staat in deze versie uit (audit HO-A-041): eerst moet vastliggen hoe lang het maximaal uit mag en of je installatie een voorraadvat heeft (legionella). Je instellingen blijven bewaard; er wordt niets geschakeld.",
    dhwTitle: "Warm water", dhwNow: "Nu", dhwMode_auto: "aan (Tado-schema)", dhwMode_heat: "aan", dhwMode_off: "uit",
    dhwOffWindow: "uit van {a} tot {b}", dhwNeedsActive: "Het warmwaterschema werkt alleen als de regeling op Actief staat.",
    dhwOverride: "Handmatig aangezet: blijft aan tot het einde van dit venster.",
    dhwMinutes: "Warm water vandaag: {m} minuten branden ({p}% van de branduren).",
    dhwNoPattern: "Nog geen vast patroon in je warmwatergebruik gevonden: warm water blijft aan.",
    dhwChipOn: "Warm water beschikbaar", dhwChipOff: "Warm water uit", dhwChipFor: "klaar voor {r}",
    dhwChipNight: "nachtstand", dhwChipAway: "iedereen weg", dhwChipIdle: "rond deze tijd zelden gebruikt",
    dhwSmart: "Slim: leer wanneer we warm water gebruiken",
    dhwSmartHelp: "Hij kijkt naar je watermeter en ketel van de afgelopen 4 weken, per dag van de week. In uren waarin je zelden warm water gebruikt, houdt de ketel het water niet warm. De eerste week leert hij alleen en blijft warm water aan.",
    dhwRooms: "Warm water klaar als deze ruimte op comfort gaat",
    dhwRoomsHelp: "Bijvoorbeeld de badkamer: een half uur voor de comforttijd staat warm water aan, wat er ook geleerd is.",
    dhwForRoom: "Warm water aan voor: {r}.",
    dhwLearning: "Aan het leren ({d} van 7 dagen). Warm water blijft voorlopig aan.",
    dhwLikely: "Rond deze tijd gebruik je meestal warm water: het blijft aan.",
    dhwIdle: "Rond deze tijd gebruik je zelden warm water: de ketel houdt het niet warm.",
    dhwHabits: "Geleerde uren",
    maxSetback: "Maximaal omlaag",
    maxSetbackHelp: "Maximaal omlaag: hoeveel graden de ruimte buiten comforttijd onder comfort mag zakken. Kleinere sprongen geven rustiger stoken en minder overwarming elders. 0 = geen grens.",
    bypassActive: "Rustig opwarmen: {r} is te warm door de radiator zonder thermostaatkop. Andere ruimtes warmen in stapjes van een halve graad op.",
    bBurner: "Brandersignaal (optioneel)", dhwEntity: "Warmwaterentiteit", dhwOffFrom: "Uit vanaf", dhwOffTo: "Weer aan om", dhwAway: "Ook uit als iedereen weg is",
    dhwHelp: "Kies voor 'uit vanaf' en 'weer aan om' een tijd-entiteit (bijvoorbeeld bedtijd en opstaantijd) of typ een tijd zoals 23:00. In dat venster gaat het warme water uit; daarna terug naar de stand van daarvoor. Let op: in dat venster is er ook geen warm water uit de kraan.",
    bWater: "Watermeter of debietsensor", bWaterHelp: "Een meterstand (m³ of liter) of een debietsensor (l/min, l/u, m³/u). Brandt de ketel terwijl er water stroomt en geen ruimte warmte vraagt, dan telt dat als waarschijnlijk warm water; tijdens warmtevraag als mogelijk warm water.",
    mfDelete: "Verwijderen", mfDeleteConfirm: "Deze instelling uit de vergelijking halen?",
    mfTitle: "Maximale aanvoertemperatuur", mfSetting: "Instelling", mfFrom: "Vanaf", mfGas: "m³ gas per graaddag",
    mfHelp: "Dit is een logboek, geen knop: de temperatuur zelf stel je in de Tado-app of op de ketel in. Noteer hier elke keer de nieuwe waarde; de integratie vergelijkt dan per instelling je gasverbruik, gecorrigeerd voor het weer.",
    mfWait: "nog {n} dag(en), minstens 3 nodig", mfAdd: "Nieuwe instelling vanaf vandaag",
    mfBetter: "Van {a} naar {b} °C: {p}% minder gas bij hetzelfde weer.", mfWorse: "Van {a} naar {b} °C: {p}% meer gas bij hetzelfde weer.",
    log_set_dhw: "warm water",
    bPowerNow: "Vermogen nu", bKwh: "Stroom 24 uur",
    bTitle: "Ketel", bUnknown: "Ketel (nog geen gegevens)", bYear: "Bouwjaar", bService: "Laatste onderhoud", bDue: "volgend onderhoud", bDueSoon: "onderhoud nodig vóór",
    bNow: "Ketel nu", bOn: "draait", bOff: "staat stil", bHours: "Branduren", bStarts: "Starts", bMedian: "Mediane brandduur", bFlow: "Aanvoer", bReturn: "Retour",
    bLast24: "Laatste 24 uur.", bCycling: "De ketel pendelt: veel korte branderbeurten. Dat kost rendement en slijt de ketel. Vaak staat de ketel te hoog ingesteld of staan er te weinig radiatoren open; laat de installateur kijken.",
    bNoDemand: "{m} minuten draaide de ketel terwijl geen ruimte warmte vroeg: meestal warm water (douchen, kraan).",
    bKeepWarm: "{m} minuten brandde de ketel zonder dat een ruimte warmte vroeg én zonder dat er water liep. Meestal is dat het warmhouden van het warme water (comfortstand), zodat het snel uit de kraan komt. Dat kost gas zonder dat je het merkt; het warmwaterschema 's nachts helpt hiertegen.",
    bNotCondensing: "Het retourwater is warmer dan 55 °C: de ketel condenseert niet en haalt zijn hoge rendement niet. Een lagere aanvoertemperatuur (of OpenTherm) helpt.",
    bCondensing: "Het retourwater is onder 55 °C: de ketel condenseert.",
    bNoData: "Kies een stroommeting (slimme stekker) of aanvoer/retour, dan ziet de integratie wat de ketel doet.",
    bDetails: "Gegevens", bBrand: "Merk", bModel: "Type", bYearL: "Bouwjaar", bServiceL: "Laatste onderhoud", bPhoto: "Foto",
    bPhotoHelp: "Upload hier een foto, kies er een die je al in Home Assistant hebt geüpload, of zet hem in de map www en vul in: /local/ketel.jpg.",
    bPhotoPick: "Geüploade afbeelding kiezen", bPhotoUpload: "Foto uploaden", bPhotoNone: "Geen", bPhotoBusy: "Bezig met uploaden…", bPhotoFail: "Uploaden lukte niet: {e}",
    bMeasure: "Metingen", bPower: "Stroommeting of aan/uit", bRunT: "Draait boven (W)", bBurnT: "Brander aan boven (W)",
    bThreshHelp: "Alles vanaf 'draait boven' (standaard 20 W) is ketelactiviteit. Vul de brandergrens in boven het vermogen van de pomp, in het dal tussen pomp en brander (bijvoorbeeld pomp 54-60 W, brander 70-90 W: grens 66 W). Ligt de grens in het pompvermogen, dan telt elke schommeling als een start.",
    bFlowL: "Aanvoertemperatuur", bReturnL: "Retourtemperatuur",
    tOk: "Op temperatuur", tAboveLimit: "Boven de grens", tBelowLimit: "Onder de grens",
    tBitCold: "Iets te koud",
    tCold: "Te koud",
    tBitWarm: "Iets te warm",
    tWarm: "Te warm",
    tWarming: "Warmt op",
    hHealthy: "Gezond",
    hDry: "Droog",
    hTooDry: "Te droog",
    hHumid: "Vochtig",
    hTooHumid: "Te vochtig",
    stHeat: "Verwarmt",
    stHold: "Houdt warm",
    stIdle: "Rust",
    stOff: "Uit",
    heatLabel: "Verwarming",
    demandSub: "warmtevraag {p} %",
    goalSub: "regeldoel {t}",
    bUncertainPill: "Onzeker",
    tCooling: "Koelt af",
    bNowBurn: "Brander aan",
    bNowPump: "Pomp",
    bNowIdle: "Stand-by",
    cycShort_ok: "Geen",
    cycShort_suspected: "Vermoedelijk",
    cycShort_repeated: "Herhaald",
    cycShort_insufficient: "Te weinig data",
    cycShort_unreliable: "Geen oordeel",
    cycShort_not_applicable: "N.v.t.",
    explain: "Uitleg",
    limitShort: "stookgrens {t} °C",
    kBoiler: "Ketel",
    kBoilerFlow: "aanvoer {f} · retour {r}",
    kBoilerStarts: "{n} starts in 24 uur",
    kBoilerOpen: "Ketel openen",
    kBoilerNoFlow: "aanvoer/retour: niet gemeten",
    gasSummary: "{m} · {c}",
    bEstimated: "Geschat op basis van elektrisch vermogen.",
    bUncertain: "onzeker: zie betrouwbaarheid", bUncertainNote: "De detectie is onbetrouwbaar: de getallen hieronder zijn niet bruikbaar voor conclusies.",
    bConfirmed: "Gemeten met een direct brandersignaal.",
    bActivityOnly: "Er is geen brandergrens ingesteld: alleen 'ketel actief' (pomp en/of brander) is te zien, niet de brander zelf.",
    bStateBurner: "brander aan (geschat)",
    bStatePump: "pomp, brander uit",
    bStateIdle: "stand-by",
    bStartsEst: "Branderstarts (geschat)",
    bStartsConf: "Branderstarts",
    bStartsAct: "Starts ketel actief",
    bRaw: "ruw: {n} drempelovergangen",
    bBurnHours: "Brandduur",
    bMeanRun: "gemiddeld {m} min",
    bPump: "Pomp actief",
    bPumpOnly: "{h} u zonder brander",
    bDhw: "Warm water",
    bUnknownVal: "onbekend",
    bCycle: "Pendelen",
    bReliab: "Betrouwbaarheid detectie",
    bCost: "Elektriciteit 24 uur",
    cyc_ok: "geen pendelen gezien",
    cyc_suspected: "vermoedelijk pendelen",
    cyc_repeated: "herhaald vermoedelijk pendelen",
    cyc_insufficient: "te weinig meetgegevens",
    cyc_unreliable: "geen oordeel: detectie onbetrouwbaar",
    cyc_not_applicable: "niet van toepassing",
    cycConfirmed: " (bevestigd)",
    rel_high: "hoog",
    rel_medium: "redelijk",
    rel_low: "laag",
    rel_insufficient: "onvoldoende",
    rr_direct_signal: "Direct brandersignaal.",
    rr_no_burner_threshold: "Geen brandergrens ingesteld: pomp en brander zijn niet te scheiden.",
    rr_threshold_in_steady_band: "De brandergrens ({w} W) ligt in een vast vermogensniveau: {p}% van de actieve tijd zit binnen enkele watt van de grens. Elke kleine schommeling lijkt dan een start.",
    rr_fluctuating_power: "Het vermogen schommelt rond de grens: {raw} ruwe drempelovergangen voor {n} gefilterde starts.",
    rr_levels_not_separable: "In het vermogen is geen apart niveau voor pomp en brander te zien.",
    rr_gas_confirms: "De gasmeter bevestigt de branderuren uur voor uur: brandertijd × {rate} m³/u voorspelt het gas met een typische fout van {e}%.",
    rr_rate_below_minimum: "Volgens deze branderuren zou de ketel {rate} m³ gas per uur branden, minder dan zijn laagste stand ({lo} m³/u volgens het typeplaatje). Dat kan niet: de branderuren zijn te hoog geschat.",
    rr_rate_above_maximum: "Volgens deze branderuren zou de ketel {rate} m³ gas per uur branden, meer dan zijn hoogste stand ({hi} m³/u volgens het typeplaatje). De branderuren zijn te laag geschat.",
    cause_load_below_minimum: "Het huis vroeg gemiddeld {a} kW tijdens warmtevraag, terwijl de brander niet lager kan dan {m} kW (typeplaatje). Onder zijn minimum moet een ketel aan en uit schakelen; dat is een eigenschap van ketel en huis, geen regelfout.",
    bMinIn: "Minimale belasting CV (kW)", bMaxIn: "Maximale belasting (kW)",
    bPlateHelp: "Staat op het typeplaatje als 'Nom. bel. bovenw. CV' (laagste getal) en 'Nom. bel. bovenw. WW' (hoogste getal), bijvoorbeeld 8,0 en 36,3 kW. Hiermee controleert de integratie of de geschatte branderuren bij het gasverbruik passen.",
    loadLine: "Gemiddelde gasbelasting tijdens warmtevraag: {a} kW; laagste branderstand {m} kW ({p}%).",
    rr_gas_not_decisive: "De gasmeter kan hier niet beslissen: lopen pomp- en brandertijd gelijk op, dan past het gas bij beide ({rate} m³ per 'branderuur' is laag voor een brander).",
    rr_gas_doubtful: "De gasmeter bevestigt de branderuren maar matig: typische fout {e}% per uur, {rate} m³ gas per branderuur.",
    rr_gas_contradicts: "De gasmeter spreekt de branderuren tegen (typische fout {e}% per uur, {rate} m³ per branderuur).",
    rr_partial_coverage: "Voor een deel van de periode ontbreken metingen ({c}% gemeten).",
    rr_low_coverage: "Te weinig metingen ({c}% van de periode).",
    rr_no_boiler_data: "Geen ketelmeting ingesteld.",
    rr_not_gas_boiler: "Geen cv-ketel: deze beoordeling geldt alleen voor een gasketel.",
    bLevels: "Gevonden vermogensniveaus: {l}.",
    bSuggest: "Voorstel: brandergrens {w} W, in het dal tussen pomp en brander{gas}. Dit is een detectie-instelling, geen ketelinstelling.",
    bSuggestGas: "; met de gasmeter voorspelt {g} W het gasverbruik per uur het best (typische fout {e}%)",
    bSuggestUse: "Neem over in instellingen",
    bActTitle: "Waar ging de brandertijd heen (24 uur)",
    bActTitleAct: "Waar ging de actieve keteltijd heen (24 uur)",
    act_space_heating: "Ruimteverwarming (een ruimte vroeg warmte)",
    act_dhw_likely: "Warm water, waarschijnlijk (water liep, geen warmtevraag)",
    act_dhw_possible: "Mogelijk warm water (water liep tijdens warmtevraag)",
    act_keep_warm: "Warmhouden (korte beurt zonder warmtevraag of water)",
    act_unassigned: "Niet toe te wijzen",
    act_insufficient_data: "Onvoldoende gegevens (geen watermeting)",
    act_pump_only: "Pomp zonder brander (buiten de brandertijd)",
    act_unknown: "Geen meting (buiten de brandertijd)",
    dhwUnknown: "Warmwaterproductie kon niet betrouwbaar worden vastgesteld.",
    dhwr_no_water_sensor: "Er is geen watermeter of debietsensor gekozen.",
    dhwr_water_kind_unknown: "Het type watersensor is onduidelijk: kies het type bij Ketel → bewerken.",
    dhwr_too_little_water_data: "Te weinig watergegevens.",
    dhwr_no_heat_demand_data: "Zonder warmtevraag per ruimte is warm water niet van verwarming te onderscheiden.",
    dhwr_meter_timing_estimated: "Een meterstand zegt niet precies wanneer het water liep: tijdstip en duur zijn geschat.",
    dhwr_partial_water_data: "Voor een deel van de dag ontbreken watergegevens.",
    dhwLine: "Warm water (24 uur): {m} min waarschijnlijk, {p} min mogelijk (water liep terwijl ook een ruimte warmte vroeg).",
    dhwSignal: "Gemeten met een direct warmwatersignaal.",
    dhwNotHot: "Water dat loopt bewijst geen warm water: ook de wc en de tuinkraan tellen mee. Daarom staat gelijktijdig gebruik als 'mogelijk'.",
    gasTitle: "Gas en kosten deze maand",
    gasTotal: "Gemeten gas (totaal)",
    gasHeating: "Ruimteverwarming (geschat)",
    gasOther: "Warm water, koken en niet toegewezen",
    gasDhw: "Warm water apart",
    gasDhwNo: "niet apart te bepalen: één gasmeter meet warm water en koken samen",
    gasPrice: "Gebruikt tarief: {p} per m³ ({s}).",
    gasPriceNone: "Geen gastarief ingesteld: kosten onbekend.",
    gps_fixed: "vast tarief uit de instellingen",
    gps_entity_now: "huidige waarde van de prijsentiteit",
    gps_entity_hourly: "per uur uit de prijsentiteit",
    gasBand: "band {lo} tot {hi} m³",
    gasConf: "Betrouwbaarheid verdeling: {c}.",
    conf_high: "hoog",
    conf_medium: "redelijk",
    conf_low: "laag",
    conf_insufficient: "onvoldoende",
    gasNoData: "Nog geen gasgegevens voor deze maand.",
    gasHow: "Totaal: de uurstatistiek van de gasmeter vanaf de 1e van de maand 00:00 lokale tijd ({tz}); {h} van {n} uur met gegevens. Verwarming: per uur met warmtevraag het gas boven de mediaan van uren zonder warmtevraag ({b} m³ per uur). De rest is warm water, koken en niet toegewezen gas. Kosten: m³ × tarief. Branderduur wordt niet omgerekend naar gas. Warmtevraag was bekend in {k}% van de uren met gas. Andere apps (zoals Tado) schatten met een eigen methode en dekking; verschillen zijn daardoor te verwachten.",
    detHow: "Detectie: brander aan vanaf {on} W, weer uit onder {off} W (hysterese). Een nieuwe toestand moet {c} s aanhouden; uit-dips korter dan {b} s tussen twee beurten tellen als één beurt. Ruw: {raw} drempelovergangen; {rej} korte pieken genegeerd, {br} korte dips overbrugd. Ketel actief vanaf {pon} W. Ontbrekende metingen tellen als onbekend, niet als 'uit' ({m} van {h} uur gemeten). Dit zijn detectie-instellingen, geen eigenschappen van de ketel.",
    detHowDirect: "Detectie: direct brandersignaal; elke overgang naar 'aan' is een bevestigde start ({m} van {h} uur gemeten).",
    cycHow: "Pendelen: minstens 3 korte branderbeurten (< 10 min) binnen een willekeurig uur (schuivend venster, dus ook over een uurgrens heen) met een typische pauze < 15 min, terwijl er warmtevraag is. Beurten voor warm water en de laatste korte beurt van een warmtevraag tellen niet. Alleen beoordeeld bij een betrouwbare detectie en minstens 12 uur meting ({m} uur gemeten).",
    cycCounts: "{n} beurten: {normal} normaal (≥ 10 min), {short} kort zonder pendelen (waarvan {end} aan het eind van een warmtevraag), {cyc} in pendelreeksen, {hw} warm water. Pendelen in {ch} van {dh} uren met warmtevraag.",
    cycInstaller: "Echt pendelen wijst vaak op een ketelvermogen of -instelling die niet bij het huis past. Laat dat beoordelen door een erkend installateur; Heating Optimizer verandert geen ketelinstellingen.",
    causesTitle: "Mogelijke oorzaken (advies)",
    cause_boiler_cycles_within_demand: "{p}% van de starts gebeurt terwijl er al minstens 10 minuten warmte gevraagd wordt: de ketel schakelt zichzelf aan en uit. Dat ligt bij ketel of installatie, niet bij de ruimteregeling.",
    cause_setpoint_changes: "{p}% van de starts volgt binnen 10 minuten op een hogere doeltemperatuur ({o} daarvan door Heating Optimizer).",
    cause_staggered_room_demand: "{p}% van de starts gebeurt terwijl maar één ruimte warmte vraagt, met {g} korte pauzes (< 15 min) tussen warmtevragen.",
    cause_frequent_setpoint_changes: "Veel wijzigingen van de doeltemperatuur: {r}.",
    causesNone: "Geen duidelijke oorzaak in de regeling gevonden.",
    causesShadow: "Schaduwschatting, er is niets aangepast: korte pauzes tussen warmtevragen overbruggen zou {a} in plaats van {b} warmtevraag-starts geven. Het effect op branderstarts, comfort, gas, opwarmtijd en doorverwarmen is uit deze gegevens niet te bepalen.",
    causesInsufficient: "Oorzaken worden alleen gezocht bij een betrouwbare branderdetectie en warmtevraag per ruimte.",
    causesStats: "Van {n} starts: {w} tijdens een lopende warmtevraag, {d} bij het begin van een warmtevraag, {x} zonder warmtevraag.",
    bWaterKind: "Type watersensor",
    wk_auto: "Automatisch (uit de eenheid)",
    wk_meter_m3: "Meterstand in m³",
    wk_meter_l: "Meterstand in liter",
    wk_flow_l_min: "Debiet in l/min",
    wk_flow_l_h: "Debiet in l/u",
    wk_flow_m3_h: "Debiet in m³/u",
    wk_unknown: "onbekend",
    bWaterKindNow: "Watersensor herkend als: {k} ({s}).",
    wks_user: "zelf gekozen",
    wks_unit: "uit de eenheid",
    wks_unclear: "onduidelijk, kies het type",
    bBurnOffT: "Brander uit onder (W)",
    bRunOffT: "Ketel stil onder (W)",
    bConfirmS: "Bevestigingstijd (s)",
    bBridgeS: "Korte onderbreking tot (s)",
    bDetectHelp: "Hysterese: de brander gaat 'aan' vanaf de brandergrens en pas weer 'uit' onder de uit-grens (standaard 3 W lager). Bevestigingstijd (standaard 30 s): kortere pieken tellen niet. Korte onderbreking (standaard 60 s): kortere uit-dips tussen twee beurten tellen als één beurt. Leeg laten = standaard.",
    bDhwSignal: "Warmwatersignaal (optioneel)",
    hiddenWord: "verborgen", testSent: "Verstuurd ✓", notifications: "Meldingen", notifyTo: "Meldingen gaan naar", testNotify: "Testmelding sturen",
    notifyNoTarget: "Nog geen ontvanger ingesteld. Kies je telefoon via Instellingen → Apparaten en diensten → Heating Optimizer → Configureren → Meldingen.",
    nt_airing: "Luchten klaar", ntd_airing: "Raam of deur open en de kamer is afgekoeld tot het doel: je kunt weer dichtdoen.",
    nt_window: "Raam open tijdens verwarmen", ntd_window: "Een raam of deur staat langer dan 30 minuten open terwijl de radiator nog warm is.",
    nt_sensor: "Sensor vastgelopen", ntd_sensor: "Een sensor meldt al lang dezelfde waarde, bijvoorbeeld door een lege batterij.",
    nt_mould: "Schimmelrisico", ntd_mould: "Het koudste oppervlak in een ruimte wordt naar schatting te vochtig.",
    nt_control: "Regeling", ntd_control: "Een radiator geeft geen warmte, de daglimiet is bereikt, of een thermostaat kon niet worden ingesteld.",
    nt_weekly: "Weekoverzicht", ntd_weekly: "Elke maandagochtend een korte samenvatting van je week.",
    airingTitle: "Luchten",
    airingHelp: "Zet je een raam of deur open, dan gaat de verwarming na de wachttijd omlaag (instelbaar per ruimte, tandwiel → Temperaturen). Was de kamer warmer dan het doel van dat moment (comfort in de comfortperiode, anders eco), dan krijg je een melding zodra hij daarop is afgekoeld. Was hij al op temperatuur, dan na 1 graad afkoelen: genoeg voor frisse lucht. Doe je dicht, dan gaat het programma meteen verder.",
    controlSettingsHelp: "Maximumtemperatuur, minimale tijd tussen wijzigingen, daglimiet, standaard voorverwarmtijd, sensorcompensatie en het logboek.",
    openControlSettings: "Instellingen regeling openen",
    batTitle: "Batterijen", batLow: "bijna leeg", batOk: "in orde", batChip: "{n} batterij(en) bijna leeg",
    batNone: "Geen batterijen gevonden. Automatisch tellen alleen de thermostaat en radiatorkranen in dit gebied mee; andere kies je bij de ruimte (Instellingen → Ruimtes → Meer opties → Batterijen).",
    windowsTitle: "Ramen en deuren", noWindows: "Nog geen raam- of deursensoren. Kies ze via Instellingen → Apparaten en diensten → Heating Optimizer → ruimte → opnieuw configureren (je kunt er meerdere kiezen).",
    windowDelay: "Verwarming lager na", openWord: "open", closedWord: "dicht",
    windowHelp: "Staat een raam of deur langer open dan deze tijd, dan gaat de verwarming naar de ondergrens (eco, nooit lager dan veilig tegen vocht). Zo start de verwarming niet als je even een deur doorloopt. Is alles weer dicht, dan gaat het programma meteen verder en warmt de kamer weer op als dat nodig is. 0 minuten = direct.",
    windowCounting: "raam of deur open, nog binnen de wachttijd",
    noEffectLine: "De radiator gaf 3 uur geen warmte. Om de ketel niet voor niets te laten draaien, vraagt de regeling geen warmte tot", seasonNowLabel: "Seizoen nu", settings: "Instellingen", holdingWarm: "houdt warm", season: "Seizoen",
    season_auto: "Automatisch", season_heating: "Stookseizoen", season_summer: "Zomer",
    seasonNow_heating: "stookseizoen", seasonNow_summer: "zomer",
    limitLearned: "Stookgrens van jouw huis: {t} °C, waarschijnlijk tussen {lo} en {hi} °C (geleerd uit {d} dagen). Is het 3 dagen gemiddeld een graad warmer, dan is het zomer.",
    limitExcluded: "{n} koude dag(en) waarop de verwarming duidelijk uit stond, tellen niet mee.",
    limitValOk: "Controle: op dagen die het model niet kende, zat de voorspelling gemiddeld {p}% ernaast.",
    limitValBad: "Let op: op nieuwe dagen zit de voorspelling gemiddeld {p}% ernaast; je verbruik is recent veranderd of het model past (nog) niet goed.",
    limitDefault: "Stookgrens: nog niet geleerd, standaard 15,5 °C. Daarvoor zijn zowel koude dagen als warme dagen zonder stoken nodig.", outdoor72: "buiten gemiddeld (3 dagen)",
    mtab_temps: "Temperaturen", mtab_schedule: "Weekschema", mtab_presence: "Aanwezigheid", mtab_info: "Status",
    sourceOrder: "Heeft deze ruimte ook tijd-entiteiten (bijvoorbeeld van een slaapcoach), dan gaan die voor op het weekschema.",
    thermostat: "Thermostaat", roomSensor: "kamersensor",
    reconfigureHint: "Sensoren, ramen en tijd-entiteiten kies je via Instellingen → Apparaten en diensten → Heating Optimizer → ruimte → opnieuw configureren.",
    tempHelp: "Comfort: als je er bent. Eco: de rest van de tijd; nooit lager dan nodig tegen vocht en schimmel. Toegestane daling: hoeveel de kamer aan het eind van een comfortblok mag zakken, zodat de verwarming eerder terug kan.",
    why_control_active: "De automatische regeling is actief.", why_control_shadow: "De regeling staat op schaduw: hij laat zien wat hij zou doen, maar stuurt nog niet.",
    why_control_off: "De automatische regeling staat uit.", why_rooms_without_comfort: "{n} ruimte(s) zonder comforttijd: die verwarmen op de eigen thermostaat.",
    why_use_up: "Deze week {pct}% meer gas dan normaal voor hetzelfde weer.", why_use_down: "Deze week {pct}% minder gas dan normaal voor hetzelfde weer.",
    why_use_same: "Je gasverbruik is normaal voor dit weer.",
    why_use_physics_more: "Verbruik: {pct}% boven de berekende referentie uit je opgegeven warmteverlies ({week} tegen {expected} m³ per graaddag, zonder warm water). Dat zegt nog niet waardoor.",
    why_use_physics_less: "Verbruik: {pct}% minder gas dan je huis volgens zijn warmteverlies nodig heeft ({week} tegen {expected} m³ per graaddag).",
    why_use_physics_same: "Verbruik: precies wat je huis volgens zijn warmteverlies nodig heeft ({week} m³ per graaddag).",
    why_use_own_history_more: "Verbruik: deze week {pct}% meer gas per graaddag dan je huis eerder nodig had ({week} tegen {expected} m³, zonder warm water).",
    why_use_own_history_less: "Verbruik: deze week {pct}% minder gas per graaddag dan je huis eerder nodig had ({week} tegen {expected} m³).",
    why_use_own_history_same: "Verbruik: gelijk aan wat je huis eerder per graaddag nodig had ({week} m³).",
    why_use_reference_more: "Verbruik: {pct}% meer gas per graaddag dan je huis nodig had vóór de automatische regeling ({week} tegen {expected} m³, zonder warm water).",
    why_use_reference_less: "Verbruik: {pct}% minder gas per graaddag dan je huis nodig had vóór de automatische regeling ({week} tegen {expected} m³).",
    why_use_reference_same: "Verbruik: gelijk aan wat je huis vóór de automatische regeling per graaddag nodig had ({week} m³).",
    why_waste: "Mogelijke verspilling: bij {pct}% van de uren dat ruimtes warmte vroegen was er een teken van verspilling ({hours} van {heat} ruimte-uren per dag: raam of deur open, of verwarmen zonder effect). Dit zijn signalen, geen gemeten verloren energie.",
    why_comfort: "Comfort: ruimtes zitten gemiddeld {dev} °C naast de ingestelde temperatuur.",
    why_comfort_cold: "Comfort: ruimtes zitten gemiddeld {dev} °C naast de ingestelde temperatuur; {cold}% van de comforturen was een ruimte meer dan 1 °C te koud.",
    why_learning: "Nog aan het leren: {parts}. Die tellen mee zodra er genoeg metingen zijn.",
    part_use: "verbruik", part_waste: "mogelijke verspilling", part_comfort: "comfort", part_installation: "installatie",
    why_installation: "Installatie: in {hours} van de {dhours} uur met warmtevraag pendelde de ketel (minstens 3 korte branderbeurten in een uur, met korte pauzes). {starts} starts in 24 uur, meestal {median} min. {method} Pendelen kost rendement en slijtage; vaak staat het cv-vermogen te hoog voor het huis. Laat dat beoordelen en instellen door een erkend installateur.",
    method_indirect: "Afgeleid uit het stroomverbruik van de ketel, dus minder zeker.", method_direct: "Gemeten met het brandersignaal.",
    miss_too_little_boiler_data: "minder dan 12 uur ketelgegevens", need_too_little_boiler_data: "Wacht een dag.",
    miss_structural_change: "je verbruik is blijvend veranderd na de periode waarmee vergeleken wordt", need_structural_change: "Leg een nieuwe referentie vast (Details → Referentiemodel) of geef het warmteverlies op. Een blijvende verandering telt niet vanzelf als besparing of verspilling.",
    limitFit_control: "Betrouwbaar genoeg om de zomerstand te sturen.",
    limitFit_informative: "Ter informatie: nog niet betrouwbaar genoeg om de zomerstand te sturen. De regeling gebruikt daarom de vaste grens (zomer boven 16,5 °C, stookseizoen onder 14,5 °C, 3 dagen gemiddeld).",
    limitChange: "Je gasverbruik per graaddag veranderde blijvend rond {d}: van {b} naar {a} m³ ({p}). {k}",
    change_heating_hours: "Er werd ook meer of minder uren per dag warmte gevraagd: waarschijnlijk andere schema's of meer verwarmde ruimtes.",
    change_unexplained: "De oorzaak is niet uit de metingen te halen (gedrag, temperaturen, installatie of een andere warmtebron). Dit telt niet vanzelf als besparing of verspilling.",
    limitRelearn: "Er zijn genoeg dagen na de verandering om opnieuw te leren.", why_summer: "Zomer: de verwarming rust.", why_no_rooms: "Voeg ruimtes toe voor een oordeel.",
    verdict_good: "Je stookt slim", verdict_fair: "Redelijk, maar het kan slimmer", verdict_poor: "Duidelijke verbeterpunten gevonden", verdict_learning: "Nog in de leerfase",
    savTitle: "Sinds de referentie ({d} dagen)", savActual: "Werkelijk verbruikt", savExpected: "Verwacht volgens de referentie", savSaved: "Geschatte besparing", savPredicted: "Voorspelde extra besparing (adviezen)",
    savFew: "Nog minder dan 7 dagen sinds de referentie: nog geen vergelijking.",
    savNote_structural_change: "Je verbruik veranderde blijvend in deze periode: het verschil wordt niet als besparing geteld.",
    savNote_comfort_lower: "Ruimtes waren vaker te koud: een lager verbruik wordt niet als besparing geteld.",
    savNote_within_margin: "Het verschil valt binnen de onzekerheid: nog niet te zeggen of er bespaard is.",
    savHelp: "Verwacht = wat je huis bij dit weer zou gebruiken volgens het referentiemodel. De besparing is een schatting, geen bewezen oorzaak: ook ander gedrag of ander weer dan het model kent, telt mee. De marge (ongeveer 95%) is eerder te krap dan te ruim.",
    prov_measured: "gemeten", prov_calculated: "berekend", prov_estimated: "geschat", yearShort: "jaar",
    refTitle: "Referentiemodel", refActive: "In gebruik", refOld: "Eerder",
    refHelp: "Het gasverbruik van je huis in een vaste periode, waarmee de stookscore en de besparing vergelijken. Het verandert niet vanzelf mee met de besparing die de regeling oplevert. Oudere modellen blijven bewaard.",
    refParams: "Stookgrens {l} °C · basisverbruik {b} m³ per dag · {s} m³ per graaddag",
    refQuality: "{d} dagen · R² {r2} · voorspelfout op nieuwe dagen {v}% · typische afwijking {e} m³ per dag",
    refBeforeControl: "Geleerd voordat de automatische regeling aan stond.", refDuringControl: "Geleerd terwijl de automatische regeling al aan stond.",
    refDemand: "Gemiddeld {h} uur per dag warmtevraag.", refCreated: "Vastgelegd {c}", refUnknownDate: "vóór versiebeheer", refReplaced: "vervangen {d}: {r}",
    refNone: "Nog geen referentiemodel: dat wordt vastgelegd zodra er genoeg dagen zijn en het model nieuwe dagen goed voorspelt.",
    refLearning: "Nieuw referentiemodel wordt geleerd vanaf {d}.", refReset: "Nieuwe referentie vastleggen",
    refResetAsk: "Waarom een nieuwe referentie? (bijvoorbeeld: andere ketel, meer ruimtes verwarmd, isolatie). Het huidige model blijft bewaard; het nieuwe wordt geleerd vanaf vandaag.",
    verdictSub_learning: "Je energieverbruik is gemeten, maar de verwachte warmtebehoefte kan nog niet betrouwbaar worden vastgesteld. Daarom nog geen totaalscore; de onderdelen hieronder staan er los.",
    why_bypass: "{hours} uur per dag werd een ruimte met een radiator zonder thermostaatkop meer dan 1 °C te warm terwijl andere ruimtes stookten. Telt niet als verspilling: de warmte blijft in huis en hoeveel er extra weglekt is niet te meten.",
    why_use_band: "Waarschijnlijk tussen {lo}% en {hi}%; de referentie zelf is ±{tol}% onzeker.",
    why_use_provisional: "Voorlopig: dit telt niet mee in een oordeel, want het model waarop de vergelijking rust is nog niet betrouwbaar genoeg.",
    partScore: "deelscore {n}/100",
    miss_model_provisional: "het model waarop de vergelijking rust is nog niet gevalideerd", need_model_provisional: "Wacht op meer dagen met en zonder stoken; de vergelijking staat er al, met een band, maar telt nog niet mee.",
    howCalc: "Hoe is dit berekend?",
    how_use_physics: "Verbruik: gas voor verwarming per graaddag over de laatste 7 dagen ({week} m³; warm water en koken eraf, graaddagen boven {base} °C), gedeeld door wat je opgegeven warmteverlies vraagt: warmteverlies (W/K) × 24 h ÷ (9,769 kWh/m³ × ketelrendement) = {expected} m³ per graaddag. Band {lo}% tot {hi}%: dezelfde week gerekend met de laagste en hoogste waarschijnlijke stookgrens. Onzekerheid van de referentie zelf: ±{tol}% (aanname voor een opgegeven warmteverlies en rendement).",
    how_use_reference: "Verbruik: gas voor verwarming per graaddag over de laatste 7 dagen ({week} m³), gedeeld door de helling van het gasmodel van je huis vóór de automatische regeling ({expected} m³ per graaddag, bevroren). Toegestane afwijking ±{tol}%, afgeleid van de voorspelfout van dat model.",
    how_use_own_history: "Verbruik: gas voor verwarming per graaddag over de laatste 7 dagen ({week} m³), gedeeld door de helling van het gasmodel uit de weken daarvoor ({expected} m³ per graaddag; schuift mee). Toegestane afwijking ±{tol}%, afgeleid van de voorspelfout van dat model.",
    how_status: "Status van de vergelijking: {s}",
    how_limit: "Stookgrens {t} °C (waarschijnlijk {lo}-{hi} °C) uit {d} dagen: knikpuntregressie van gas per dag tegen buitentemperatuur. Controle op dagen die het model niet kende: gemiddelde fout {err}% van het verbruik, CV(RMSE) {cv}%, gemiddelde afwijking (NMBE) {nmbe}%. Status: {s}.",
    how_extrapolates: "Let op: die dagen waren kouder dan alle leerdagen, dus dit toetst ook doortrekken naar kouder weer.",
    how_waste: "Mogelijke verspilling: per ruimte de uren met warmtevraag én raam of deur open, plus warmtevraag van 3 uur of langer zonder dat de kamer opwarmt; gedeeld door alle ruimte-uren met warmtevraag. Een signaal, geen gemeten hoeveelheid verloren energie.",
    how_comfort: "Comfort: de slechtste van twee: gemiddeld hoeveel ruimtes te koud waren ten opzichte van de ingestelde temperatuur (tot 0,2 °C telt niet) en het deel van de comfortperiode dat een ruimte meer dan 1 °C te koud was (de eerste 2 uur na een verhoging tellen niet).",
    how_installation: "Installatie: per uur met warmtevraag of de brander minstens drie korte beurten (< 10 min) met korte pauzes maakte; warm water en een enkele korte beurt tellen niet.",
    status_not_configured: "niet ingesteld", status_insufficient_data: "onvoldoende gegevens", status_collecting: "gegevens verzamelen",
    status_learning: "leerfase", status_provisional: "voorlopig", status_validated: "gevalideerd binnen het bekende bereik",
    status_degraded: "verminderde betrouwbaarheid", status_relearning: "opnieuw leren", status_invalid: "ongeldig model",
    verdict_insufficient: "Te weinig gemeten voor een oordeel", verdictSub_insufficient: "Minder dan 40% van de stookscore is gemeten. Hieronder staat wat er al bekend is en wat nog ontbreekt.",
    why_insufficient_coverage: "Pas {pct}% van de score is gemeten: te weinig voor een eerlijk totaalcijfer.",
    why_comfort_gate: "Comfort te laag: zuinig zijn door het koud te hebben telt niet als slim stoken.",
    covLine: "Meetdekking {c}% · betrouwbaarheid {r}",
    cov_high: "hoge meetdekking", cov_mostly: "grotendeels onderbouwd", cov_provisional: "voorlopige beoordeling", cov_insufficient: "onvoldoende gegevens",
    rel_high: "hoog", rel_medium: "middel", rel_low: "laag",
    covTitle: "Wat is gemeten", covHelp: "Meetdekking: welk deel van de score echt gemeten is (de gewichten van de beschikbare onderdelen opgeteld). Betrouwbaarheid: hoe goed die metingen zijn (aantal dagen, direct of indirect gemeten, hoe goed de vergelijking klopt). De grenzen 40/70/90% zijn ontwerpkeuzes van Heating Optimizer, geen norm. De score is geen officieel energielabel.",
    covMeasured: "gemeten", covMissing: "ontbreekt", covQuality: "kwaliteit {q}%",
    miss_no_gas_or_outdoor: "geen gasmeter-statistiek of buitentemperatuur", miss_too_few_heating_days: "deze week minder dan 4 dagen met stookweer", miss_no_reference: "nog geen vergelijkingsmodel van je huis",
    miss_no_heat_demand: "geen warmtevraag van de thermostaten", miss_no_heating_hours: "er werd (bijna) geen warmte gevraagd", miss_no_rooms: "geen ruimtes",
    miss_too_few_comfort_hours: "nog te weinig uren met een comforttemperatuur", miss_no_boiler_power: "geen stroommeting van de ketel ingesteld", miss_not_gas_boiler: "alleen voor een cv-ketel", miss_no_data: "nog geen gegevens",
    need_no_gas_or_outdoor: "Kies een gasmeter en buitentemperatuur bij de opties.", need_too_few_heating_days: "Wacht op koudere dagen.", need_no_reference: "Geef het warmteverlies op (energielabel of berekening), of wacht een paar weken.",
    need_no_heat_demand: "Koppel per ruimte de warmtevraag (bij Tado: sensor ..._verwarmen).", need_no_heating_hours: "Wacht op dagen waarop gestookt wordt.", need_no_rooms: "Voeg ruimtes toe.",
    need_too_few_comfort_hours: "Wacht een paar dagen met comforttijden.", need_no_boiler_power: "Stel bij Instellingen → Ketel een stroommeting in.", need_not_gas_boiler: "", need_no_data: "",
    verdict_summer: "Zomer: de verwarming rust", verdict_unknown: "Nog geen oordeel",
    verdictSub_good: "Verbruik, verspilling en comfort zitten goed.", verdictSub_fair: "", verdictSub_poor: "",
    verdictSub_summer: "Het is warm genoeg buiten. Er worden nu geen stookkosten gemaakt.", verdictSub_unknown: "Voeg ruimtes toe en wacht op de eerste analyse.",
    whyScore: "Waarom deze score?", scoreHelp: "De stookscore is een eigen beoordelingsmethode van Heating Optimizer: geen norm, en niet onafhankelijk wetenschappelijk gevalideerd. Hij komt alleen uit metingen: verbruik (40%), mogelijke verspilling (20%), comfort (25%) en installatie (15%). Bij elk onderdeel staat waarmee vergeleken wordt. Een onderdeel telt pas mee als het model waarop het rust gevalideerd is, en alleen het deel van een afwijking dat de onzekerheid niet verklaart kost punten. Zonder betrouwbaar verbruiksonderdeel is er geen totaalscore. Adviezen en instellingen geven zelf geen punten. Sensorproblemen tellen niet mee.",
    dataShaky: "sommige sensoren onbetrouwbaar",
    kpiCostNow: "Warm huis kost nu", kpiCostNowSub: "Hele huis op 20 °C · ongeveer {day} per dag", hourShort: "uur",
    kpiDegree: "1 graad lager", kpiDegreeSub: "bespaart ongeveer zoveel bij dit weer", monthShort: "mnd",
    kpiUse: "Gas per graaddag deze week", kpiUseNoBase: "nog geen vergelijking (eerst meer data)", kpiUseNoBaseShort: "nog geen vergelijking",
    kpiUseMore: "{pct}% meer dan normaal", kpiUseLess: "{pct}% minder dan normaal", kpiUseSame: "net als normaal", ddShort: "graaddag",
    kpiUseSub: "Eerlijk vergeleken: rekening gehouden met hoe koud het was.", whatMeans: "Wat betekent dit?",
    kpiUseExplain: "Als het kouder is, stook je meer. Dat is normaal en zegt niets over hoe slim je stookt. Daarom kijkt deze tegel niet naar hoeveel gas je gebruikte, maar naar hoeveel gas per beetje kou. Dat beetje kou heet een graaddag: elke graad dat het buiten een dag kouder is dan de stookgrens van je huis ({limit} °C; zolang die niet geleerd is 18 °C). Voorbeeld met 18 °C: is het een dag gemiddeld 8 °C, dan is dat 10 graaddagen; gebruik je die dag 2 m³ gas, dan is dat 0,2 m³ per graaddag. Deze week was het bij jou {week} m³ per graaddag, normaal is {base}. Hoger dan normaal betekent: bij dezelfde kou meer gas, bijvoorbeeld door kamers warmer te stoken, een raam open of een verwarming die onnodig doorstookt.",
    kpiMonth: "Stookkosten deze maand", kpiToday: "vandaag {v}", kpiSaved: "Gemeten besparing",
    reassureTitle: "Moet de verwarming uit om geld te besparen?",
    reassure1: "Nee. Je hele huis op 20 °C kost bij dit weer ongeveer {hour} per uur; een warme avond van vijf uur dus zo'n {evening}.",
    reassure2: "Helemaal uitzetten spaart minder dan het lijkt: een koude kamer moet je later weer opwarmen, en onder ongeveer 15 °C groeit het risico op vocht en schimmel. Slim lager zetten als je er niet bent, doet de regeling al voor je.",
    reassure3: "Je huis heeft voor een heel stookseizoen ongeveer {m3} m³ gas nodig voor verwarming. Ter vergelijking: een gemiddeld Nederlands huishouden gebruikt rond {ref} m³ per jaar, inclusief warm water en koken.",
    todoTitle: "Wat kun je verbeteren", todoEmpty: "Niets te verbeteren gevonden. Goed bezig.",
    kind_energy: "energie", kind_health: "gezondheid", kind_comfort: "comfort", kind_data: "sensor", kind_info: "info",
    whatToDo: "Wat kun je doen:", installerNote: "Laat dit door een installateur doen.",
    showAgain: "Weer tonen", snoozeWeek: "Over een week weer tonen", hideForever: "Niet meer tonen",
    showHidden: "Toon verborgen ({n})", hideHidden: "Verberg verborgen ({n})",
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
    comfortAdvice: "Comfortadvies",
    stLine: "Ketelstarts: {w} per graaddag deze week, {b} vóór de regeling ({pct}). Per dag: {wd} tegen {bd}.",
    stLineNoDd: "Ketelstarts per dag: {wd} deze week, {bd} vóór de regeling.",
    stFew: "Ketelstarts: nog te weinig betrouwbaar getelde dagen om te vergelijken ({w} deze week, {b} ervoor). Dagen waarop de branderdetectie twijfelachtig was, tellen niet mee.",
    dfTitle: "Waar komt het verschil vandaan? (verdeling, geschat)",
    dfRoom: "{name}: {hb} → {hw} uur warmtevraag per dag, gemiddeld {tb} → {tw} °C",
    dfHotWater: "Overig gas (koken en warm water): {b} → {w} m³ per dag",
    dfRest: "Niet toe te wijzen: {r} (andere ruimtes, schommeling van dag tot dag)",
    dfMissing: "Te weinig gegevens van vóór de regeling voor: {list}",
    dfHotWaterName: "overig gas (koken en warm water)",
    dfNote: "Geen meter meet gas per ruimte. Het gemeten verschil in verwarmingsgas ({h}) is verdeeld naar de extra uren warmtevraag per ruimte: die verdeling is een schatting, de uren en temperaturen zijn gemeten.",
    dfNotDivided: "Het verschil in verwarmingsgas ({h}) is niet uit de warmtevraag per ruimte te verklaren: de uren wijzen de andere kant op. Mogelijke oorzaken: een hogere watertemperatuur, de radiator zonder thermostaatkop, of ruimtes zonder thermostaat.",
    bkLast24: "Laatste 24 uur", bkBurner: "brander", bkPumpOnly: "alleen pomp (wacht)", bkStartsLine: "{n} starts in 24 uur · meestal {m} min branden",
    bkWhere: "Waar ging de brandertijd heen", bkMore: "Meer over de ketel", bkOpen: "Naar het tabblad Ketel", bkHeat: "verwarmen", bkDhw: "warm water", bkOther: "overig",
    bkUnsure: "onzeker", bkWeakLine: "Detectie nog onbetrouwbaar: zie het voorstel onder Meer over de ketel.", bkNoTimeline: "Geen brandermomenten bekend: stel een stroommeting of branderdrempel in.",
    rmLearned: "Wat de app over deze ruimte geleerd heeft", rmLearning: "nog aan het leren", rmAll: "Alle meetwaarden", rmToday: "Temperatuur en warmtevraag",
    rmComfortProgress: "{d} van {n} dagen gemeten · advies over {l} dagen",
    ctlPlanComfort: "Comfort tot {t}, dan {e}°", ctlPlanEco: "{c}° vanaf {t}", ctlPlanPresence: "{c}° zodra er iemand is, anders {e}°",
    ctlPlanOverride: "Met de hand tot {t}", ctlFollowsOwn: "volgt het eigen schema van de thermostaat",
    ctlMonitor: "Bewaken: minimaal {l}° (veiligheidsgrens)", ctlRoomOff: "Uit: alleen vorstbeveiliging", ctlNow: "nu",
    ctlSensorOffline: "Aanwezigheidssensor offline: {n}. De ruimte blijft op eco tot hij weer werkt.",
    ctlSt_heat: "Verwarmt", ctlSt_comfort: "Comfort", ctlSt_eco: "Eco", ctlSt_off: "Uit", ctlSt_override: "Met de hand", ctlSt_window: "Raam open", ctlSt_preheat: "Voorverwarmen",
    ctlModeLabel: "Automatische regeling", ctlSeasonLabel: "Seizoen", ctlPlanNone: "Vandaag geen comforttijd",
    ovWeekLabel: "Gas laatste 7 volle dagen ({from} t/m {until}), vergeleken met normaal bij dit weer",
    ovRolling: "Dit venster schuift elke dag een dag op.",
    ovReliab: "Betrouwbaarheid: het model zat op dagen die het niet kende gemiddeld {e}% per dag naast het werkelijke verbruik. Over deze periode is de onzekerheid ±{mg} m³ (±{mp}%).",
    ovReliabFit: "Onzekerheid over deze periode: ±{mg} m³ (±{mp}%).",
    ovExtrap: "{n} van deze dagen waren kouder dan elke dag waaruit het model geleerd heeft (koudste {t} °C): daar is de verwachting doorgetrokken en dus minder zeker.",
    ovDays: "Per dag", ovDayRow: "{day}: {g} m³, verwacht {e} m³ ({d}), {o} °C buiten",
    ovSinceLabel: "Sinds de laatste wijziging ({start} t/m {until})",
    ovSinceSub: "Dit is het getal om op te sturen: alle dagen sinds {start}, niet een schuivende week. De startdatum stel je in bij \"Verbruik vergelijken vanaf\".",
    ovSinceNoStart: "Nog geen startdatum: stel \"Verbruik vergelijken vanaf\" in, of wacht tot de regeling op Actief staat.",
    ovSinceNoDays: "Vanaf {start}: nog geen volle dag gemeten.",
    ovSinceOverlap: "Let op: een deel van deze dagen zit ook in de periode waaruit het model geleerd heeft. Het verschil is daardoor kleiner dan het werkelijk is.",
    ovHouse_dhw_off: "Warm water staat sinds {d} uit op de ketel. Het model kende dat niet: wat dat bespaart, telt hier mee als besparing maar komt niet van de regeling.",
    ovHouse_other: "Woningwijziging op {d}: niet meegenomen in het model.",
    ovUsed: "{m} m³ gebruikt", ovExpected: "{e} m³ verwacht",
    ovMore: "Meer dan normaal", ovLess: "Minder dan normaal", ovSame: "Normaal", ovSpread: "Binnen de onzekerheid",
    ovNoCtl: "zonder regeling", ovCtl: "met regeling", ovExp: "verwacht",
    ovNoWeek: "Nog geen vergelijking: daarvoor zijn eerst meer stookdagen nodig.",
    ovWhere: "Waar komt het verschil vandaan? (verdeling, geschat)", ovWhereFoot: "m³ in deze 7 dagen. Verdeling, geschat uit de warmtevraag per ruimte: geen meter meet gas per ruimte.", ovHotWater: "Overig gas (koken en warm water)", ovRest: "Overig",
    ovStarts: "Ketelstarts", ovPerDd: "per graaddag", ovWas: "was {v}", ovFewDays: "nog te weinig dagen geteld",
    ovCost: "Kosten deze maand", ovCostSub: "verwarming", ovNow: "nu {v} / uur", ovDegree: "1° lager: −{v} / mnd",
    ovBench: "Jaarverbruik vergeleken met vergelijkbare huishoudens", ovHome: "Jouw woning",
    ovBetter: "{p}% zuiniger", ovWorse: "{p}% meer", ovEqual: "Ongeveer gelijk", ovUnsure: "nog onzeker",
    ovRooms: "Ruimtes", ovGoal: "doel {t}", ovScore: "Stookscore",
    rs_comfort: "comfort", rs_eco: "eco", rs_preheat: "voorverwarmen", rs_coast: "uitlopen", rs_window_open: "raam open", rs_away: "afwezig",
    rs_presence: "aanwezig", rs_absent: "niemand", rs_override: "met de hand", rs_manual_change: "met de hand", rs_summer: "zomer",
    rs_summer_cold: "te koud", rs_no_effect: "geen warmte", rs_automation: "automatisering", rs_not_configured: "niet ingesteld",
    uwTitle: "Gas deze week",
    uwMore: "{pct}% meer dan normaal voor dit weer",
    uwLess: "{pct}% minder dan normaal voor dit weer",
    uwSame: "net als normaal voor dit weer",
    uwSpread: " (binnen de normale schommeling)",
    uwSub_reference: "Vergeleken met je verbruik vóór de automatische regeling, bij hetzelfde weer.",
    uwSub_before_control: "Vergeleken met je verbruik vóór de automatische regeling, bij hetzelfde weer.",
    uwSub_before_week: "Vergeleken met je verbruik van vóór deze week, bij hetzelfde weer.",
    uwExplain: "Deze week ({from} t/m {until}) gebruikte je {m} m³ gas. Bij hetzelfde weer gebruikte je huis vroeger ongeveer {e} m³: {f} m³ vaste lasten (warm water en koken) en {h} m³ verwarming. Verschil: {d} m³. Een verschil tot {mg} m³ valt binnen de normale schommeling van dag tot dag. Dit is het model van je huis, geleerd uit {mfrom} t/m {muntil}: {b} m³ per dag vast, plus {s} m³ per graaddag (elke graad dat het buiten een dag kouder is dan {l} °C).",
    uwDay: "{day}: {g} m³, verwacht {e} m³ ({o} °C buiten)",
    uwRough: "Ruwe vergelijking: er is nog geen model van je huis (te weinig stookdagen).",
    bmTitle: "Vergelijkbare huishoudens",
    bmNoProfile: "Kies met welk soort huishouden je wilt vergelijken: Instellingen → Apparaten en diensten → Heating Optimizer → Configureren → Woning → Vergelijk met.",
    bmNoModel: "Nog te weinig stookdagen om je verbruik in een normaal jaar te schatten.",
    bmHome: "Jouw woning in een normaal jaar",
    bmHomeNote: "uit je verbruik van de afgelopen {d} dagen",
    bmBefore: "Vóór de automatische regeling",
    bmCbs: "{profile} (CBS {year}{prov})",
    bmProv: ", voorlopig",
    bmLess: "Je gebruikt ongeveer {p} % minder gas dan vergelijkbare huishoudens.",
    bmMore: "Je gebruikt ongeveer {p} % meer gas dan vergelijkbare huishoudens.",
    bmSame: "Je gebruikt ongeveer evenveel gas als vergelijkbare huishoudens.",
    bmUncertain: "Nog onzeker: het gasmodel voorspelt nieuwe dagen gemiddeld {v} % verkeerd. Dit wordt beter met meer koude dagen.",
    bmExplain: "Allebei inclusief warm water en koken. Een normaal jaar telt hier {dd} graaddagen vanaf jouw stookgrens. Het CBS-cijfer is het gemiddelde werkelijke verbruik van zulke huishoudens in dat jaar. Dit zegt vooral iets over je woning (isolatie, grootte) en je huishouden; of je slimmer stookt dan voorheen staat in de tegel op het overzicht.",
    warmer: "Warmer",
    cooler: "Kouder",
    overrideFailed: "Instellen mislukt",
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
    log_paused: "gepauzeerd", log_skipped: "overgeslagen", log_error: "fout bij instellen", log_protect: "beschermd: geen warmte meer gevraagd",
    log_external_change: "gewijzigd van buiten", log_foreign_overlay: "overlay van een ander systeem", log_write_failed: "niet overgenomen", log_no_data: "geen nieuwe meting van de kraan",
    log_limit: "veiligheidsgrens", log_mode: "stand gekozen", log_resumed: "hervat",
    roomMode: "Stand van deze kamer", rm_comfort: "Comfort", rm_eco: "Eco", rm_monitor: "Bewaken", rm_off: "Uit",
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
    compensateLabel: "Regel op het gemiddelde van alle thermostaten en temperatuursensoren in deze ruimte (uit: alleen de thermostaat; de rest is dan ter info)",
    goal: "doel", sendsShort: "thermostaat op", avgWord: "gemiddeld", ignored: "(genegeerd)", restInfo: "andere sensoren ter info",
    whyThermoOnly: "Regelt op de thermostaat: {t}", whySensorBad: "Kamersensor onbetrouwbaar, regelt op de thermostaat: {t}",
    whyThermoInfo: "Regelt op de thermostaat: {t} (kamersensor {r}, ter info)",
    whyAverage: "Thermostaat {t} + kamersensor {r} → gemiddeld {a}",
    whyCompLower: "Thermostaat {c} · tado meet {d} lager dan gemiddeld {a}",
    whyCompHigher: "Thermostaat {c} · tado meet {d} hoger dan gemiddeld {a}",
    noRoomSensor: "Kies een losse kamertemperatuursensor bij deze ruimte om de meting van de thermostaat te compenseren.",
    maxOffset: "Maximale compensatie van de thermostaatmeting",
    tab_overview: "Overzicht", tab_rooms: "Ruimtes", tab_control: "Regeling", tab_boiler: "Ketel", tab_settings: "Instellingen", tab_details: "Details",
    needsAttention: "punten vragen aandacht", needsAttentionOne: "punt vraagt aandacht", allGood: "Alles in orde",
    awayNow: "iedereen weg", awayActive: "Afwezigheidsstand actief: iedereen is weg, geregelde ruimtes staan op eco.", moreAdvice: "Alle adviezen staan onder Details.",
    showAll: "Toon ook waarden die nog onbekend zijn", hiddenUnknown: "nog onbekende waarden verborgen",
    noReliableYet: "Nog geen betrouwbare waarden. Die komen na een paar dagen stoken.",
    homeValues: "Woning", exportHint: "Exporteren naar CSV of JSON kan met de actie heating_optimizer.export_report.",
  },
  en: {
    dhwDisabled: "Automatically switching hot water off is disabled in this version (audit HO-A-041): a maximum off-time and whether your installation has a storage tank (legionella) must be settled first. Your settings are kept; nothing is switched.",
    dhwTitle: "Hot water", dhwNow: "Now", dhwMode_auto: "on (Tado schedule)", dhwMode_heat: "on", dhwMode_off: "off",
    dhwOffWindow: "off from {a} to {b}", dhwNeedsActive: "The hot water schedule only works when control is Active.",
    dhwOverride: "Switched on by hand: stays on until the end of this window.",
    dhwMinutes: "Hot water today: {m} minutes of burning ({p}% of burner hours).",
    dhwNoPattern: "No regular pattern in your hot water use found yet: hot water stays on.",
    dhwChipOn: "Hot water available", dhwChipOff: "Hot water off", dhwChipFor: "ready for {r}",
    dhwChipNight: "night mode", dhwChipAway: "everybody away", dhwChipIdle: "rarely used around this time",
    dhwSmart: "Smart: learn when we use hot water",
    dhwSmartHelp: "It looks at your water meter and boiler over the last 4 weeks, per day of the week. In hours when you rarely use hot water, the boiler does not keep it warm. The first week it only learns and hot water stays on.",
    dhwRooms: "Hot water ready when this room goes to comfort",
    dhwRoomsHelp: "For example the bathroom: half an hour before its comfort time hot water is on, whatever was learned.",
    dhwForRoom: "Hot water on for: {r}.",
    dhwLearning: "Learning ({d} of 7 days). Hot water stays on for now.",
    dhwLikely: "Around this time you usually use hot water: it stays on.",
    dhwIdle: "Around this time you rarely use hot water: the boiler does not keep it warm.",
    dhwHabits: "Learned hours",
    maxSetback: "Max setback",
    maxSetbackHelp: "Max setback: how many degrees below comfort the room may drop outside comfort time. Smaller jumps mean calmer heating and less overheating elsewhere. 0 = no limit.",
    bypassActive: "Gentle warm-up: {r} is too warm because of the radiator without thermostat head. Other rooms warm up in steps of half a degree.",
    bBurner: "Burner signal (optional)", dhwEntity: "Hot water entity", dhwOffFrom: "Off from", dhwOffTo: "On again at", dhwAway: "Also off when everybody is away",
    dhwHelp: "For 'off from' and 'on again at' pick a time entity (e.g. bedtime and wake-up time) or type a time like 23:00. In that window hot water is off; afterwards back to the previous mode. Note: there is no hot tap water in that window either.",
    bWater: "Water meter or flow sensor", bWaterHelp: "A meter reading (m³ or litres) or a flow sensor (l/min, l/h, m³/h). Burner time while water flows and no room asks heat counts as likely hot water; during heat demand as possible hot water.",
    mfDelete: "Remove", mfDeleteConfirm: "Remove this setting from the comparison?",
    mfTitle: "Maximum flow temperature", mfSetting: "Setting", mfFrom: "From", mfGas: "m³ gas per degree day",
    mfHelp: "This is a log, not a control: you set the temperature itself in the Tado app or on the boiler. Note each new value here; the integration then compares your gas use per setting, corrected for the weather.",
    mfWait: "{n} day(s) so far, at least 3 needed", mfAdd: "New setting from today",
    mfBetter: "From {a} to {b} °C: {p}% less gas in the same weather.", mfWorse: "From {a} to {b} °C: {p}% more gas in the same weather.",
    log_set_dhw: "hot water",
    bPowerNow: "Power now", bKwh: "Electricity 24 h",
    bTitle: "Boiler", bUnknown: "Boiler (no details yet)", bYear: "Built", bService: "Last service", bDue: "next service", bDueSoon: "service due before",
    bNow: "Boiler now", bOn: "running", bOff: "idle", bHours: "Burner hours", bStarts: "Starts", bMedian: "Median run", bFlow: "Flow", bReturn: "Return",
    bLast24: "Last 24 hours.", bCycling: "The boiler short-cycles: many short burner runs. That costs efficiency and wears the boiler. Often it is set too high or too few radiators are open; have an installer look at it.",
    bNoDemand: "For {m} minutes the boiler ran while no room asked for heat: usually hot water (shower, tap).",
    bKeepWarm: "For {m} minutes the boiler burned while no room asked for heat and no water was used. Usually that is keeping hot water warm (comfort mode) so it comes out of the tap quickly. It costs gas without you noticing; the hot water schedule at night helps.",
    bNotCondensing: "The return water is above 55 °C: the boiler does not condense and misses its high efficiency. A lower flow temperature (or OpenTherm) helps.",
    bCondensing: "The return water is below 55 °C: the boiler condenses.",
    bNoData: "Pick a power measurement (smart plug) or flow/return, so the integration sees what the boiler does.",
    bDetails: "Details", bBrand: "Brand", bModel: "Model", bYearL: "Year built", bServiceL: "Last service", bPhoto: "Photo",
    bPhotoHelp: "Upload a photo here, choose one you already uploaded in Home Assistant, or put it in the www folder and enter: /local/boiler.jpg.",
    bPhotoPick: "Choose an uploaded image", bPhotoUpload: "Upload photo", bPhotoNone: "None", bPhotoBusy: "Uploading…", bPhotoFail: "Upload failed: {e}",
    bMeasure: "Measurements", bPower: "Power or on/off", bRunT: "Running above (W)", bBurnT: "Burner on above (W)",
    bThreshHelp: "Everything from 'running above' (default 20 W) is boiler activity. Set the burner threshold above the pump's power, in the valley between pump and burner (e.g. pump 54-60 W, burner 70-90 W: threshold 66 W). A threshold inside the pump's power counts every wobble as a start.",
    bFlowL: "Flow temperature", bReturnL: "Return temperature",
    tOk: "On target", tAboveLimit: "Above the limit", tBelowLimit: "Below the limit",
    tBitCold: "A bit cold",
    tCold: "Too cold",
    tBitWarm: "A bit warm",
    tWarm: "Too warm",
    tWarming: "Warming up",
    hHealthy: "Healthy",
    hDry: "Dry",
    hTooDry: "Too dry",
    hHumid: "Humid",
    hTooHumid: "Too humid",
    stHeat: "Heating",
    stHold: "Keeping warm",
    stIdle: "Idle",
    stOff: "Off",
    heatLabel: "Heating",
    demandSub: "heat demand {p} %",
    goalSub: "control target {t}",
    bUncertainPill: "Uncertain",
    tCooling: "Cooling down",
    bNowBurn: "Burner on",
    bNowPump: "Pump",
    bNowIdle: "Standby",
    cycShort_ok: "None",
    cycShort_suspected: "Suspected",
    cycShort_repeated: "Repeated",
    cycShort_insufficient: "Too little data",
    cycShort_unreliable: "No verdict",
    cycShort_not_applicable: "N/a",
    explain: "Explanation",
    limitShort: "heating limit {t} °C",
    kBoiler: "Boiler",
    kBoilerFlow: "flow {f} · return {r}",
    kBoilerStarts: "{n} starts in 24 h",
    kBoilerOpen: "Open boiler",
    kBoilerNoFlow: "flow/return: not measured",
    gasSummary: "{m} · {c}",
    bEstimated: "Estimated from electrical power.",
    bUncertain: "uncertain: see reliability", bUncertainNote: "The detection is unreliable: the numbers below cannot support conclusions.",
    bConfirmed: "Measured with a direct burner signal.",
    bActivityOnly: "No burner threshold set: only 'boiler active' (pump and/or burner) is visible, not the burner itself.",
    bStateBurner: "burner on (estimated)",
    bStatePump: "pump, burner off",
    bStateIdle: "standby",
    bStartsEst: "Burner starts (estimated)",
    bStartsConf: "Burner starts",
    bStartsAct: "Boiler-active starts",
    bRaw: "raw: {n} threshold crossings",
    bBurnHours: "Burner time",
    bMeanRun: "mean {m} min",
    bPump: "Pump active",
    bPumpOnly: "{h} h without burner",
    bDhw: "Hot water",
    bUnknownVal: "unknown",
    bCycle: "Short cycling",
    bReliab: "Detection reliability",
    bCost: "Electricity 24 h",
    cyc_ok: "no short cycling seen",
    cyc_suspected: "suspected short cycling",
    cyc_repeated: "repeated suspected short cycling",
    cyc_insufficient: "too little measured data",
    cyc_unreliable: "no verdict: detection unreliable",
    cyc_not_applicable: "not applicable",
    cycConfirmed: " (confirmed)",
    rel_high: "high",
    rel_medium: "medium",
    rel_low: "low",
    rel_insufficient: "insufficient",
    rr_direct_signal: "Direct burner signal.",
    rr_no_burner_threshold: "No burner threshold set: pump and burner cannot be told apart.",
    rr_threshold_in_steady_band: "The burner threshold ({w} W) lies inside a steady power level: {p}% of the active time is within a few watts of it. Every small wobble then looks like a start.",
    rr_fluctuating_power: "The power wobbles around the threshold: {raw} raw crossings for {n} filtered starts.",
    rr_levels_not_separable: "The power shows no separate level for pump and burner.",
    rr_gas_confirms: "The gas meter confirms the burner hours hour by hour: burner time × {rate} m³/h predicts the gas with a typical error of {e}%.",
    rr_rate_below_minimum: "These burner hours mean the boiler burned {rate} m³ gas per hour, below its lowest setting ({lo} m³/h from the rating plate). That is impossible: the burner hours are overestimated.",
    rr_rate_above_maximum: "These burner hours mean the boiler burned {rate} m³ gas per hour, above its highest setting ({hi} m³/h from the rating plate). The burner hours are underestimated.",
    cause_load_below_minimum: "The house asked on average {a} kW during heat demand, while the burner cannot go below {m} kW (rating plate). Below its minimum a boiler has to switch on and off; that is a property of boiler and house, not a control fault.",
    bMinIn: "Minimum heating input (kW)", bMaxIn: "Maximum input (kW)",
    bPlateHelp: "On the rating plate as the gross heat input for heating (lowest number) and hot water (highest number), e.g. 8.0 and 36.3 kW. The integration then checks whether the estimated burner hours fit the gas use.",
    loadLine: "Average gas input during heat demand: {a} kW; lowest burner setting {m} kW ({p}%).",
    rr_gas_not_decisive: "The gas meter cannot decide here: when pump and burner time rise and fall together, the gas fits both ({rate} m³ per 'burner hour' is low for a burner).",
    rr_gas_doubtful: "The gas meter only partly confirms the burner hours: typical error {e}% per hour, {rate} m³ gas per burner hour.",
    rr_gas_contradicts: "The gas meter contradicts the burner hours (typical error {e}% per hour, {rate} m³ per burner hour).",
    rr_partial_coverage: "Measurements are missing for part of the period ({c}% measured).",
    rr_low_coverage: "Too few measurements ({c}% of the period).",
    rr_no_boiler_data: "No boiler measurement set up.",
    rr_not_gas_boiler: "Not a gas boiler: this assessment only applies to a gas boiler.",
    bLevels: "Power levels found: {l}.",
    bSuggest: "Suggestion: burner threshold {w} W, in the valley between pump and burner{gas}. This is a detection setting, not a boiler setting.",
    bSuggestGas: "; against the gas meter {g} W predicts the hourly gas best (typical error {e}%)",
    bSuggestUse: "Copy to settings",
    bActTitle: "Where the burner time went (24 h)",
    bActTitleAct: "Where the active boiler time went (24 h)",
    act_space_heating: "Space heating (a room asked heat)",
    act_dhw_likely: "Hot water, likely (water flowed, no heat demand)",
    act_dhw_possible: "Possibly hot water (water flowed during heat demand)",
    act_keep_warm: "Keep-warm (short burn without demand or water)",
    act_unassigned: "Unassigned",
    act_insufficient_data: "Insufficient data (no water measurement)",
    act_pump_only: "Pump without burner (outside burner time)",
    act_unknown: "No measurement (outside burner time)",
    dhwUnknown: "Hot water production could not be determined reliably.",
    dhwr_no_water_sensor: "No water meter or flow sensor selected.",
    dhwr_water_kind_unknown: "The type of water sensor is unclear: choose it under Boiler → edit.",
    dhwr_too_little_water_data: "Too little water data.",
    dhwr_no_heat_demand_data: "Without heat demand per room, hot water cannot be told apart from heating.",
    dhwr_meter_timing_estimated: "A meter reading does not say exactly when water flowed: time and duration are estimated.",
    dhwr_partial_water_data: "Water data is missing for part of the day.",
    dhwLine: "Hot water (24 h): {m} min likely, {p} min possible (water flowed while a room also asked heat).",
    dhwSignal: "Measured with a direct hot water signal.",
    dhwNotHot: "Flowing water does not prove hot water: toilet and garden tap count too. Use at the same time as heat demand is therefore 'possible'.",
    gasTitle: "Gas and cost this month",
    gasTotal: "Measured gas (total)",
    gasHeating: "Space heating (estimated)",
    gasOther: "Hot water, cooking and unassigned",
    gasDhw: "Hot water separately",
    gasDhwNo: "cannot be determined: one gas meter measures hot water and cooking together",
    gasPrice: "Tariff used: {p} per m³ ({s}).",
    gasPriceNone: "No gas tariff set: cost unknown.",
    gps_fixed: "fixed tariff from the settings",
    gps_entity_now: "current value of the price entity",
    gps_entity_hourly: "per hour from the price entity",
    gasBand: "band {lo} to {hi} m³",
    gasConf: "Reliability of the split: {c}.",
    conf_high: "high",
    conf_medium: "medium",
    conf_low: "low",
    conf_insufficient: "insufficient",
    gasNoData: "No gas data for this month yet.",
    gasHow: "Total: the gas meter's hourly statistics from the 1st of the month 00:00 local time ({tz}); {h} of {n} hours with data. Heating: per hour with heat demand, the gas above the median of hours without demand ({b} m³ per hour). The rest is hot water, cooking and unassigned gas. Cost: m³ × tariff. Burner time is not turned into gas. Heat demand was known in {k}% of the hours with gas. Other apps (such as Tado) estimate with their own method and coverage, so differences are to be expected.",
    detHow: "Detection: burner on from {on} W, off again below {off} W (hysteresis). A new state must hold {c} s; off-dips shorter than {b} s between two burns count as one burn. Raw: {raw} threshold crossings; {rej} short spikes ignored, {br} short dips bridged. Boiler active from {pon} W. Missing readings count as unknown, not as 'off' ({m} of {h} hours measured). These are detection settings, not properties of the boiler.",
    detHowDirect: "Detection: direct burner signal; every change to 'on' is a confirmed start ({m} of {h} hours measured).",
    cycHow: "Short cycling: at least 3 short burner runs (< 10 min) within any hour (sliding window, so also across a clock hour) with a typical pause < 15 min, while heat is asked. Runs for hot water and the last short run of a heat request do not count. Judged only with reliable detection and at least 12 measured hours ({m} hours measured).",
    cycCounts: "{n} runs: {normal} normal (≥ 10 min), {short} short without cycling ({end} of them at the end of a heat request), {cyc} in cycling series, {hw} hot water. Short cycling in {ch} of {dh} hours with heat demand.",
    cycInstaller: "Real short cycling often points to boiler power or a boiler setting that does not suit the house. Have a qualified installer assess it; Heating Optimizer does not change boiler settings.",
    causesTitle: "Possible causes (advice)",
    cause_boiler_cycles_within_demand: "{p}% of the starts happen while heat has been asked for at least 10 minutes: the boiler switches itself on and off. That is the boiler or installation, not room control.",
    cause_setpoint_changes: "{p}% of the starts follow a higher target temperature within 10 minutes ({o} of them by Heating Optimizer).",
    cause_staggered_room_demand: "{p}% of the starts happen while only one room asks heat, with {g} short pauses (< 15 min) between heat requests.",
    cause_frequent_setpoint_changes: "Many target temperature changes: {r}.",
    causesNone: "No clear cause found in the room control.",
    causesShadow: "Shadow estimate, nothing was changed: bridging short pauses between heat requests would give {a} instead of {b} heat-request starts. The effect on burner starts, comfort, gas, heat-up time and overheating cannot be determined from this data.",
    causesInsufficient: "Causes are only looked for with reliable burner detection and heat demand per room.",
    causesStats: "Of {n} starts: {w} during ongoing heat demand, {d} at the start of a heat request, {x} without heat demand.",
    bWaterKind: "Water sensor type",
    wk_auto: "Automatic (from the unit)",
    wk_meter_m3: "Meter reading in m³",
    wk_meter_l: "Meter reading in litres",
    wk_flow_l_min: "Flow in l/min",
    wk_flow_l_h: "Flow in l/h",
    wk_flow_m3_h: "Flow in m³/h",
    wk_unknown: "unknown",
    bWaterKindNow: "Water sensor recognised as: {k} ({s}).",
    wks_user: "chosen by you",
    wks_unit: "from the unit",
    wks_unclear: "unclear, choose the type",
    bBurnOffT: "Burner off below (W)",
    bRunOffT: "Boiler idle below (W)",
    bConfirmS: "Confirmation time (s)",
    bBridgeS: "Short interruption up to (s)",
    bDetectHelp: "Hysteresis: the burner goes 'on' from the burner threshold and only 'off' again below the off threshold (default 3 W lower). Confirmation time (default 30 s): shorter spikes do not count. Short interruption (default 60 s): shorter off-dips between two burns count as one burn. Leave empty = default.",
    bDhwSignal: "Hot water signal (optional)",
    hiddenWord: "hidden", testSent: "Sent ✓", notifications: "Notifications", notifyTo: "Notifications go to", testNotify: "Send test notification",
    notifyNoTarget: "No recipient yet. Pick your phone via Settings → Devices & services → Heating Optimizer → Configure → Notifications.",
    nt_airing: "Airing done", ntd_airing: "Window or door open and the room has cooled to its target: you can close it again.",
    nt_window: "Window open while heating", ntd_window: "A window or door has been open for more than 30 minutes while the radiator is still warm.",
    nt_sensor: "Sensor stuck", ntd_sensor: "A sensor reports the same value for a long time, e.g. because of an empty battery.",
    nt_mould: "Mould risk", ntd_mould: "The coldest surface in a room is estimated to get too humid.",
    nt_control: "Control", ntd_control: "A radiator gives no heat, the daily limit was reached, or a thermostat could not be set.",
    nt_weekly: "Weekly summary", ntd_weekly: "Every Monday morning a short summary of your week.",
    airingTitle: "Airing",
    airingHelp: "When you open a window or door, heating goes down after the delay (per room, cog → Temperatures). If the room was warmer than its target at that moment (comfort in the comfort period, otherwise eco), you get a message once it has cooled to it. If it was already at temperature, after a 1 degree drop: enough for fresh air. When you close it, the program continues at once.",
    controlSettingsHelp: "Maximum temperature, minimum time between changes, daily limit, default preheat time, sensor compensation and the log.",
    openControlSettings: "Open control settings",
    batTitle: "Batteries", batLow: "almost empty", batOk: "OK", batChip: "{n} batter(y/ies) almost empty",
    batNone: "No batteries found. Only the thermostat and radiator valves in this area count automatically; pick others for the room (Settings → Rooms → More options → Batteries).",
    windowsTitle: "Windows and doors", noWindows: "No window or door sensors yet. Pick them via Settings → Devices & services → Heating Optimizer → room → reconfigure (you can pick several).",
    windowDelay: "Heating down after", openWord: "open", closedWord: "closed",
    windowHelp: "If a window or door is open longer than this, heating goes to the lower limit (eco, never below what is safe against damp). Walking through a door does not change anything. When everything is closed again, the program continues at once and the room warms up again if needed. 0 minutes = at once.",
    windowCounting: "window or door open, still within the delay",
    noEffectLine: "The radiator gave no heat for 3 hours. So the boiler does not run for nothing, control asks no heat until", seasonNowLabel: "Season now", settings: "Settings", holdingWarm: "keeping warm", season: "Season",
    season_auto: "Automatic", season_heating: "Heating season", season_summer: "Summer",
    seasonNow_heating: "heating season", seasonNow_summer: "summer",
    limitLearned: "Heating limit of your house: {t} °C, probably between {lo} and {hi} °C (learned from {d} days). One degree warmer on a 3-day average means summer.",
    limitExcluded: "{n} cold day(s) with the heating evidently off are left out.",
    limitValOk: "Check: on days the model had not seen, the prediction was off by {p}% on average.",
    limitValBad: "Note: on new days the prediction is off by {p}% on average; your use changed recently or the model does not fit (yet).",
    limitDefault: "Heating limit: not learned yet, default 15.5 °C. It needs cold days as well as warm days without heating.", outdoor72: "outdoor mean (3 days)",
    mtab_temps: "Temperatures", mtab_schedule: "Weekly schedule", mtab_presence: "Presence", mtab_info: "Status",
    sourceOrder: "If this room also has time entities (e.g. from a sleep coach), they come before the weekly schedule.",
    thermostat: "Thermostat", roomSensor: "room sensor",
    reconfigureHint: "Pick sensors, windows and time entities via Settings → Devices & services → Heating Optimizer → room → reconfigure.",
    tempHelp: "Comfort: when you are there. Eco: the rest of the time; never lower than needed against damp and mould. Allowed drop: how much the room may cool at the end of a comfort block, so heating can stop earlier.",
    why_control_active: "Automatic control is active.", why_control_shadow: "Control is in shadow mode: it shows what it would do but does not steer yet.",
    why_control_off: "Automatic control is off.", why_rooms_without_comfort: "{n} room(s) without a comfort time: they heat on their own thermostat.",
    why_use_up: "This week {pct}% more gas than usual for the same weather.", why_use_down: "This week {pct}% less gas than usual for the same weather.",
    why_use_same: "Your gas use is normal for this weather.",
    why_use_physics_more: "Use: {pct}% above the reference calculated from the heat loss you entered ({week} vs {expected} m³ per degree day, without hot water). That does not say why.",
    why_use_physics_less: "Use: {pct}% less gas than your house needs for its heat loss ({week} vs {expected} m³ per degree day).",
    why_use_physics_same: "Use: exactly what your house needs for its heat loss ({week} m³ per degree day).",
    why_use_own_history_more: "Use: this week {pct}% more gas per degree day than your house needed before ({week} vs {expected} m³, without hot water).",
    why_use_own_history_less: "Use: this week {pct}% less gas per degree day than your house needed before ({week} vs {expected} m³).",
    why_use_own_history_same: "Use: the same as your house needed per degree day before ({week} m³).",
    why_use_reference_more: "Use: {pct}% more gas per degree day than your house needed before automatic control ({week} vs {expected} m³, without hot water).",
    why_use_reference_less: "Use: {pct}% less gas per degree day than your house needed before automatic control ({week} vs {expected} m³).",
    why_use_reference_same: "Use: the same per degree day as your house needed before automatic control ({week} m³).",
    why_waste: "Possible waste: in {pct}% of the hours rooms asked for heat there was a sign of waste ({hours} of {heat} room-hours a day: window or door open, or heating without effect). These are signs, not measured lost energy.",
    why_comfort: "Comfort: rooms are on average {dev} °C away from their set temperature.",
    why_comfort_cold: "Comfort: rooms are on average {dev} °C away from their set temperature; {cold}% of the comfort hours a room was more than 1 °C too cold.",
    why_learning: "Still learning: {parts}. They count once there are enough measurements.",
    part_use: "use", part_waste: "possible waste", part_comfort: "comfort", part_installation: "installation",
    why_installation: "Installation: in {hours} of the {dhours} hours with heat demand the boiler short-cycled (at least 3 short burner runs in an hour, with short pauses). {starts} starts in 24 hours, typically {median} min. {method} Short cycling costs efficiency and wear; often the heating power is set too high for the house. Have a qualified installer assess and set it.",
    method_indirect: "Inferred from the boiler's power use, so less certain.", method_direct: "Measured with the burner signal.",
    miss_too_little_boiler_data: "less than 12 hours of boiler data", need_too_little_boiler_data: "Wait a day.",
    miss_structural_change: "your use changed for good after the period it is compared with", need_structural_change: "Set a new reference (Details → Reference model) or enter the heat loss. A lasting change is not counted as saving or waste by itself.",
    limitFit_control: "Reliable enough to steer the summer switch.",
    limitFit_informative: "For information: not yet reliable enough to steer the summer switch. The control therefore uses the fixed limit (summer above 16.5 °C, heating season below 14.5 °C, 3-day mean).",
    limitChange: "Your gas per degree day changed for good around {d}: from {b} to {a} m³ ({p}). {k}",
    change_heating_hours: "Heat was also asked for more or fewer hours a day: probably other schedules or more heated rooms.",
    change_unexplained: "The cause cannot be read from the measurements (behaviour, temperatures, installation or another heat source). It is not counted as saving or waste by itself.",
    limitRelearn: "There are enough days after the change to learn again.", why_summer: "Summer: heating is resting.", why_no_rooms: "Add rooms to get a verdict.",
    verdict_good: "You heat smartly", verdict_fair: "Fair, but it can be smarter", verdict_poor: "Clear points to improve found", verdict_learning: "Still learning",
    savTitle: "Since the reference ({d} days)", savActual: "Actually used", savExpected: "Expected from the reference", savSaved: "Estimated saving", savPredicted: "Predicted extra saving (advice)",
    savFew: "Less than 7 days since the reference: no comparison yet.",
    savNote_structural_change: "Your use changed for good in this period: the difference is not counted as a saving.",
    savNote_comfort_lower: "Rooms were too cold more often: a lower use is not counted as a saving.",
    savNote_within_margin: "The difference is within the uncertainty: too early to say whether anything was saved.",
    savHelp: "Expected = what your home would use in this weather according to the reference model. The saving is an estimate, not a proven cause: other behaviour or weather the model does not know also count. The margin (about 95%) is more likely too narrow than too wide.",
    prov_measured: "measured", prov_calculated: "calculated", prov_estimated: "estimated", yearShort: "year",
    refTitle: "Reference model", refActive: "In use", refOld: "Earlier",
    refHelp: "Your home's gas use in a fixed period, which the heating score and the savings compare with. It does not move along with the savings the control makes. Older models are kept.",
    refParams: "Heating limit {l} °C · base use {b} m³ per day · {s} m³ per degree day",
    refQuality: "{d} days · R² {r2} · error on new days {v}% · typical deviation {e} m³ per day",
    refBeforeControl: "Learned before automatic control was switched on.", refDuringControl: "Learned while automatic control was already on.",
    refDemand: "On average {h} hours of heat demand per day.", refCreated: "Set {c}", refUnknownDate: "before versioning", refReplaced: "replaced {d}: {r}",
    refNone: "No reference model yet: it is set once there are enough days and the model predicts new days well.",
    refLearning: "A new reference model is learned from {d}.", refReset: "Set a new reference",
    refResetAsk: "Why a new reference? (for example: new boiler, more rooms heated, insulation). The current model is kept; the new one is learned from today.",
    verdictSub_learning: "Your energy use is measured, but the heat your house is expected to need cannot be determined reliably yet. So no total score yet; the parts below stand on their own.",
    why_bypass: "For {hours} hours a day a room with a radiator without thermostat head was more than 1 °C too warm while other rooms heated. Not counted as waste: the heat stays in the house and how much extra leaks out cannot be measured.",
    why_use_band: "Probably between {lo}% and {hi}%; the reference itself is uncertain by ±{tol}%.",
    why_use_provisional: "Provisional: this does not count towards a verdict, because the model the comparison rests on is not reliable enough yet.",
    partScore: "part score {n}/100",
    miss_model_provisional: "the model the comparison rests on is not validated yet", need_model_provisional: "Wait for more days with and without heating; the comparison is shown already, with a band, but does not count yet.",
    howCalc: "How is this calculated?",
    how_use_physics: "Use: heating gas per degree day over the last 7 days ({week} m³; hot water and cooking taken out, degree days above {base} °C), divided by what the heat loss you entered needs: heat loss (W/K) × 24 h ÷ (9.769 kWh/m³ × boiler efficiency) = {expected} m³ per degree day. Band {lo}% to {hi}%: the same week with the lowest and highest likely heating limit. Uncertainty of the reference itself: ±{tol}% (assumption for an entered heat loss and efficiency).",
    how_use_reference: "Use: heating gas per degree day over the last 7 days ({week} m³), divided by the slope of your house's gas model before automatic control ({expected} m³ per degree day, frozen). Allowed deviation ±{tol}%, from that model's prediction error.",
    how_use_own_history: "Use: heating gas per degree day over the last 7 days ({week} m³), divided by the slope of the gas model from the weeks before ({expected} m³ per degree day; moves along). Allowed deviation ±{tol}%, from that model's prediction error.",
    how_status: "Status of the comparison: {s}",
    how_limit: "Heating limit {t} °C (probably {lo}-{hi} °C) from {d} days: change-point regression of daily gas against outdoor temperature. Check on days the model had not seen: mean error {err}% of use, CV(RMSE) {cv}%, mean bias (NMBE) {nmbe}%. Status: {s}.",
    how_extrapolates: "Note: those days were colder than all training days, so this also tests extrapolation to colder weather.",
    how_waste: "Possible waste: per room the hours with a heat request and a window or door open, plus heat requests of 3 hours or more without the room warming; divided by all room-hours with a heat request. A sign, not a measured amount of lost energy.",
    how_comfort: "Comfort: the worse of two: how much rooms were too cold on average against their set temperature (up to 0.2 °C does not count) and the share of comfort time a room was more than 1 °C too cold (the first 2 hours after a raise do not count).",
    how_installation: "Installation: per hour with heat demand, whether the burner made at least three short runs (< 10 min) with short pauses; hot water and a single short run do not count.",
    status_not_configured: "not configured", status_insufficient_data: "insufficient data", status_collecting: "collecting data",
    status_learning: "learning", status_provisional: "provisional", status_validated: "validated within the known range",
    status_degraded: "reduced reliability", status_relearning: "relearning", status_invalid: "invalid model",
    verdict_insufficient: "Too little measured for a verdict", verdictSub_insufficient: "Less than 40% of the heating score is measured. Below is what is known and what is still missing.",
    why_insufficient_coverage: "Only {pct}% of the score is measured: too little for a fair total.",
    why_comfort_gate: "Comfort too low: saving by being cold does not count as heating smartly.",
    covLine: "Coverage {c}% · reliability {r}",
    cov_high: "high coverage", cov_mostly: "mostly supported", cov_provisional: "provisional verdict", cov_insufficient: "insufficient data",
    rel_high: "high", rel_medium: "medium", rel_low: "low",
    covTitle: "What is measured", covHelp: "Coverage: which share of the score is actually measured (the weights of the available parts added up). Reliability: how good those measurements are (number of days, direct or indirect, how well the comparison fits). The limits 40/70/90% are design choices of Heating Optimizer, not a standard. The score is not an official energy label.",
    covMeasured: "measured", covMissing: "missing", covQuality: "quality {q}%",
    miss_no_gas_or_outdoor: "no gas meter statistics or outdoor temperature", miss_too_few_heating_days: "fewer than 4 heating days this week", miss_no_reference: "no comparison model of your home yet",
    miss_no_heat_demand: "no heat demand from the thermostats", miss_no_heating_hours: "(almost) no heat was requested", miss_no_rooms: "no rooms",
    miss_too_few_comfort_hours: "too few hours with a comfort temperature yet", miss_no_boiler_power: "no boiler power measurement set up", miss_not_gas_boiler: "only for a gas boiler", miss_no_data: "no data yet",
    need_no_gas_or_outdoor: "Choose a gas meter and outdoor temperature in the options.", need_too_few_heating_days: "Wait for colder days.", need_no_reference: "Enter the heat loss (energy label or calculation), or wait a few weeks.",
    need_no_heat_demand: "Link each room's heat demand (Tado: sensor ..._heating).", need_no_heating_hours: "Wait for days with heating.", need_no_rooms: "Add rooms.",
    need_too_few_comfort_hours: "Wait a few days with comfort times.", need_no_boiler_power: "Set a power measurement under Settings → Boiler.", need_not_gas_boiler: "", need_no_data: "",
    verdict_summer: "Summer: heating is resting", verdict_unknown: "No verdict yet",
    verdictSub_good: "Use, waste and comfort are good.", verdictSub_fair: "", verdictSub_poor: "",
    verdictSub_summer: "It is warm enough outside. There are no heating costs now.", verdictSub_unknown: "Add rooms and wait for the first analysis.",
    whyScore: "Why this score?", scoreHelp: "The heating score is Heating Optimizer's own assessment method: not a standard, and not validated scientifically by anyone independent. It comes only from measurements: use (40%), possible waste (20%), comfort (25%) and installation (15%). Each part says what it is compared with. A part only counts once the model it rests on is validated, and only the part of a deviation the uncertainty cannot explain costs points. Without a reliable use part there is no total score. Advice and settings carry no points of their own. Sensor problems do not count.",
    dataShaky: "some sensors unreliable",
    kpiCostNow: "A warm house costs now", kpiCostNowSub: "Whole house at 20 °C · about {day} per day", hourShort: "h",
    kpiDegree: "1 degree lower", kpiDegreeSub: "saves about this much in this weather", monthShort: "mo",
    kpiUse: "Gas per degree day this week", kpiUseNoBase: "no comparison yet (needs more data)", kpiUseNoBaseShort: "no comparison yet",
    kpiUseMore: "{pct}% more than usual", kpiUseLess: "{pct}% less than usual", kpiUseSame: "same as usual", ddShort: "degree day",
    kpiUseSub: "A fair comparison: corrected for how cold it was.", whatMeans: "What does this mean?",
    kpiUseExplain: "When it is colder you heat more. That is normal and says nothing about how smartly you heat. So this tile does not look at how much gas you used, but at how much gas per bit of cold. That bit of cold is called a degree day: every degree that a day is colder outside than your house's heating limit ({limit} °C; 18 °C until it is learned). Example with 18 °C: a day averaging 8 °C is 10 degree days; if you use 2 m³ of gas that day, that is 0.2 m³ per degree day. This week you used {week} m³ per degree day, usually {base}. Higher than usual means: more gas for the same cold, for example from warmer rooms, an open window or heating that keeps running for nothing.",
    kpiMonth: "Heating cost this month", kpiToday: "today {v}", kpiSaved: "Measured saving",
    reassureTitle: "Do you need to switch the heating off to save money?",
    reassure1: "No. Your whole house at 20 °C costs about {hour} per hour in this weather; a warm five-hour evening about {evening}.",
    reassure2: "Switching off completely saves less than it seems: a cold room has to be heated again later, and below about 15 °C the risk of damp and mould grows. Turning down smartly when you are away is what the control already does.",
    reassure3: "Your house needs about {m3} m³ of gas for a whole heating season. For comparison: an average Dutch household uses around {ref} m³ a year, including hot water and cooking.",
    todoTitle: "What you can improve", todoEmpty: "Nothing to improve found. Well done.",
    kind_energy: "energy", kind_health: "health", kind_comfort: "comfort", kind_data: "sensor", kind_info: "info",
    whatToDo: "What you can do:", installerNote: "Have an installer do this.",
    showAgain: "Show again", snoozeWeek: "Show again in a week", hideForever: "Don't show again",
    showHidden: "Show hidden ({n})", hideHidden: "Hide hidden ({n})",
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
    comfortAdvice: "Comfort advice",
    stLine: "Boiler starts: {w} per degree day this week, {b} before control ({pct}). Per day: {wd} against {bd}.",
    stLineNoDd: "Boiler starts per day: {wd} this week, {bd} before control.",
    stFew: "Boiler starts: too few reliably counted days to compare yet ({w} this week, {b} before). Days with a doubtful burner detection do not count.",
    dfTitle: "Where does the difference come from? (split, estimated)",
    dfRoom: "{name}: {hb} → {hw} hours of heat demand a day, on average {tb} → {tw} °C",
    dfHotWater: "Other gas (cooking and hot water): {b} → {w} m³ a day",
    dfRest: "Not attributable: {r} (other rooms, day-to-day spread)",
    dfMissing: "Too little data from before control for: {list}",
    dfHotWaterName: "other gas (cooking and hot water)",
    dfNote: "No meter measures gas per room. The measured difference in heating gas ({h}) is divided over the rooms by their extra hours of heat demand: that division is an estimate, the hours and temperatures are measured.",
    dfNotDivided: "The difference in heating gas ({h}) cannot be explained by heat demand per room: the hours point the other way. Possible causes: a higher water temperature, the radiator without thermostat head, or rooms without a thermostat.",
    bkLast24: "Last 24 hours", bkBurner: "burner", bkPumpOnly: "pump only (waiting)", bkStartsLine: "{n} starts in 24 hours · usually {m} min burning",
    bkWhere: "Where the burner time went", bkMore: "More about the boiler", bkOpen: "Go to the Boiler tab", bkHeat: "heating", bkDhw: "hot water", bkOther: "other",
    bkUnsure: "uncertain", bkWeakLine: "Detection not reliable yet: see the suggestion under More about the boiler.", bkNoTimeline: "No burner periods known: set up a power meter or burner threshold.",
    rmLearned: "What the app learned about this room", rmLearning: "still learning", rmAll: "All measurements", rmToday: "Temperature and heat demand",
    rmComfortProgress: "{d} of {n} days measured · advice in {l} days",
    ctlPlanComfort: "Comfort until {t}, then {e}°", ctlPlanEco: "{c}° from {t}", ctlPlanPresence: "{c}° when someone is there, else {e}°",
    ctlPlanOverride: "By hand until {t}", ctlFollowsOwn: "follows the thermostat's own schedule",
    ctlMonitor: "Monitor: at least {l}° (safety limit)", ctlRoomOff: "Off: frost protection only", ctlNow: "now",
    ctlSensorOffline: "Presence sensor offline: {n}. The room stays on eco until it works again.",
    ctlSt_heat: "Heating", ctlSt_comfort: "Comfort", ctlSt_eco: "Eco", ctlSt_off: "Off", ctlSt_override: "By hand", ctlSt_window: "Window open", ctlSt_preheat: "Preheating",
    ctlModeLabel: "Automatic control", ctlSeasonLabel: "Season", ctlPlanNone: "No comfort time today",
    ovWeekLabel: "Gas last 7 full days ({from} to {until}), compared with usual for this weather",
    ovRolling: "This window moves on one day every day.",
    ovReliab: "Reliability: on days it had not seen, the model was off by {e}% a day on average. Over this period the uncertainty is ±{mg} m³ (±{mp}%).",
    ovReliabFit: "Uncertainty over this period: ±{mg} m³ (±{mp}%).",
    ovExtrap: "{n} of these days were colder than any day the model learned from (coldest {t} °C): there the expectation is extrapolated and less certain.",
    ovDays: "Per day", ovDayRow: "{day}: {g} m³, expected {e} m³ ({d}), {o} °C outside",
    ovSinceLabel: "Since the last change ({start} to {until})",
    ovSinceSub: "This is the number to steer on: every day since {start}, not a moving week. Set the start in \"Compare gas from\".",
    ovSinceNoStart: "No start date yet: set \"Compare gas from\", or wait until control is Active.",
    ovSinceNoDays: "From {start}: no full day measured yet.",
    ovSinceOverlap: "Note: some of these days are also in the period the model learned from, so the difference shows smaller than it is.",
    ovHouse_dhw_off: "Hot water has been off on the boiler since {d}. The model did not know that: what it saves counts as savings here but is not the control's doing.",
    ovHouse_other: "Change to the house on {d}: not in the model.",
    ovUsed: "{m} m³ used", ovExpected: "{e} m³ expected",
    ovMore: "More than usual", ovLess: "Less than usual", ovSame: "As usual", ovSpread: "Within the uncertainty",
    ovNoCtl: "without control", ovCtl: "with control", ovExp: "expected",
    ovNoWeek: "No comparison yet: more heating days are needed first.",
    ovWhere: "Where does the difference come from? (split, estimated)", ovWhereFoot: "m³ in these 7 days. Split estimated from heat demand per room: no meter measures gas per room.", ovHotWater: "Other gas (cooking and hot water)", ovRest: "Other",
    ovStarts: "Boiler starts", ovPerDd: "per degree day", ovWas: "was {v}", ovFewDays: "too few days counted yet",
    ovCost: "Cost this month", ovCostSub: "heating", ovNow: "now {v} / hour", ovDegree: "1° lower: −{v} / mo",
    ovBench: "Yearly use compared with similar households", ovHome: "Your home",
    ovBetter: "{p}% more economical", ovWorse: "{p}% more", ovEqual: "About the same", ovUnsure: "still uncertain",
    ovRooms: "Rooms", ovGoal: "target {t}", ovScore: "Heating score",
    rs_comfort: "comfort", rs_eco: "eco", rs_preheat: "preheating", rs_coast: "coasting", rs_window_open: "window open", rs_away: "away",
    rs_presence: "present", rs_absent: "nobody", rs_override: "by hand", rs_manual_change: "by hand", rs_summer: "summer",
    rs_summer_cold: "too cold", rs_no_effect: "no heat", rs_automation: "automation", rs_not_configured: "not set up",
    uwTitle: "Gas this week",
    uwMore: "{pct}% more than usual for this weather",
    uwLess: "{pct}% less than usual for this weather",
    uwSame: "as usual for this weather",
    uwSpread: " (within the normal spread)",
    uwSub_reference: "Compared with your use before automatic control, in the same weather.",
    uwSub_before_control: "Compared with your use before automatic control, in the same weather.",
    uwSub_before_week: "Compared with your use before this week, in the same weather.",
    uwExplain: "This week ({from} to {until}) you used {m} m³ of gas. In the same weather your home used to need about {e} m³: {f} m³ fixed use (hot water and cooking) and {h} m³ heating. Difference: {d} m³. A difference up to {mg} m³ is within the normal day-to-day spread. This is your home's model, learned from {mfrom} to {muntil}: {b} m³ a day fixed, plus {s} m³ per degree day (every degree a day is colder outside than {l} °C).",
    uwDay: "{day}: {g} m³, expected {e} m³ ({o} °C outside)",
    uwRough: "Rough comparison: there is no model of your home yet (too few heating days).",
    bmTitle: "Similar households",
    bmNoProfile: "Choose which kind of household to compare with: Settings → Devices & services → Heating Optimizer → Configure → Home → Compare with.",
    bmNoModel: "Not enough heating days yet to estimate your use in a normal year.",
    bmHome: "Your home in a normal year",
    bmHomeNote: "from your use over the last {d} days",
    bmBefore: "Before automatic control",
    bmCbs: "{profile} (CBS {year}{prov})",
    bmProv: ", provisional",
    bmLess: "You use about {p} % less gas than similar households.",
    bmMore: "You use about {p} % more gas than similar households.",
    bmSame: "You use about as much gas as similar households.",
    bmUncertain: "Still uncertain: the gas model predicts new days {v} % off on average. This improves with more cold days.",
    bmExplain: "Both include hot water and cooking. A normal year counts {dd} degree days from your heating limit here. The CBS figure is the average actual use of such households in that year. This says most about your home (insulation, size) and household; whether you heat smarter than before is in the tile on the overview.",
    warmer: "Warmer",
    cooler: "Cooler",
    overrideFailed: "Setting failed",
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
    log_paused: "paused", log_skipped: "skipped", log_error: "error while setting", log_protect: "protected: no more heat requested",
    log_external_change: "changed from elsewhere", log_foreign_overlay: "overlay of another system", log_write_failed: "not taken over", log_no_data: "no new reading from the valve",
    log_limit: "safety limit", log_mode: "mode chosen", log_resumed: "resumed",
    roomMode: "Mode of this room", rm_comfort: "Comfort", rm_eco: "Eco", rm_monitor: "Monitor", rm_off: "Off",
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
    compensateLabel: "Regulate on the average of all thermostats and temperature sensors in this room (off: thermostat only; the rest is for information)",
    goal: "target", sendsShort: "thermostat at", avgWord: "average", ignored: "(ignored)", restInfo: "other sensors for information",
    whyThermoOnly: "Regulates on the thermostat: {t}", whySensorBad: "Room sensor unreliable, regulates on the thermostat: {t}",
    whyThermoInfo: "Regulates on the thermostat: {t} (room sensor {r}, for information)",
    whyAverage: "Thermostat {t} + room sensor {r} → average {a}",
    whyCompLower: "Thermostat {c} · tado reads {d} below the average {a}",
    whyCompHigher: "Thermostat {c} · tado reads {d} above the average {a}",
    noRoomSensor: "Select a separate room temperature sensor for this room to compensate the thermostat's reading.",
    maxOffset: "Maximum compensation of the thermostat reading",
    tab_overview: "Overview", tab_rooms: "Rooms", tab_control: "Control", tab_boiler: "Boiler", tab_settings: "Settings", tab_details: "Details",
    needsAttention: "things need attention", needsAttentionOne: "thing needs attention", allGood: "All good",
    awayNow: "everybody away", awayActive: "Away mode active: everybody is away, controlled rooms are at eco.", moreAdvice: "All recommendations are under Details.",
    showAll: "Also show values that are still unknown", hiddenUnknown: "unknown values hidden",
    noReliableYet: "No reliable values yet. They appear after a few days of heating.",
    homeValues: "Home", exportHint: "Export to CSV or JSON with the action heating_optimizer.export_report.",
  },
};


/* Fields of the room editor (same keys as the integration's room settings). */
const ROOM_FIELDS = [
  { group: "basic", key: "climate_entity", domains: ["climate"] },
  { group: "temp", key: "temperature_sensor", domains: ["sensor"], dc: ["temperature"] },
  { group: "temp", key: "extra_temperature_sensors", domains: ["sensor"], dc: ["temperature"], multi: true },
  { group: "time", key: "comfort_start_entity", domains: ["input_datetime", "input_text", "text", "sensor"] },
  { group: "time", key: "comfort_end_entity", domains: ["input_datetime", "input_text", "text", "sensor"] },
  { group: "wp", key: "window_sensors", domains: ["binary_sensor"], dc: ["window", "door", "opening"], multi: true },
  { group: "wp", key: "presence_sensor", domains: ["binary_sensor"], dc: ["occupancy", "presence", "motion"], multi: true },
  { group: "more", key: "schedule_entity", domains: ["schedule"] },
  { group: "more", key: "heat_demand_entity", domains: ["sensor", "binary_sensor"] },
  { group: "more", key: "humidity_sensor", domains: ["sensor"], dc: ["humidity"] },
  { group: "more", key: "battery_entities", domains: ["sensor", "binary_sensor"], dc: ["battery"], multi: true },
  { group: "more", key: "uncontrolled_radiator", type: "bool" },
  { group: "more", key: "ventilation_type", type: "select", options: ["none", "natural", "mechanical_supply", "mechanical_exhaust", "balanced_hr", "hybrid", "unknown"] },
  { group: "more", key: "ventilation_entity", domains: ["fan", "input_select", "select", "sensor", "number", "input_number", "switch", "binary_sensor"] },
  { group: "more", key: "valve_position_entity", domains: ["sensor", "number", "valve"] },
  { group: "more", key: "target_temperature_entity", domains: ["number", "input_number", "sensor"] },
  { group: "more", key: "power_sensor", domains: ["sensor"], dc: ["power"] },
  { group: "more", key: "energy_sensor", domains: ["sensor"], dc: ["energy"] },
  { group: "more", key: "flow_temperature_sensor", domains: ["sensor"], dc: ["temperature"] },
  { group: "more", key: "return_temperature_sensor", domains: ["sensor"], dc: ["temperature"] },
];
const ROOM_LABELS = {
  nl: {
    climate_entity: "Thermostaat", temperature_sensor: "Kamersensor", extra_temperature_sensors: "Extra temperatuursensoren",
    comfort_start_entity: "Comfort vanaf (tijd-entiteit)", comfort_end_entity: "Comfort tot (tijd-entiteit)",
    window_sensors: "Ramen en deuren", presence_sensor: "Aanwezigheid (één of meer sensoren)", schedule_entity: "Schema-helper",
    heat_demand_entity: "Warmtevraag (%)", humidity_sensor: "Luchtvochtigheid", battery_entities: "Batterijen",
    uncontrolled_radiator: "Er hangt ook een radiator zonder thermostaatkop", ventilation_type: "Ventilatie",
    ventilation_entity: "Ventilatiestand", valve_position_entity: "Klepstand", target_temperature_entity: "Doeltemperatuur (zonder thermostaat)",
    power_sensor: "Vermogen (elektrische verwarming)", energy_sensor: "Energie (elektrische verwarming)",
    flow_temperature_sensor: "Aanvoertemperatuur", return_temperature_sensor: "Retourtemperatuur",
    g_basic: "Ruimte", g_temp: "Temperatuur", g_time: "Comforttijd", g_wp: "Ramen en aanwezigheid", g_more: "Meer opties",
    notFound: "niet gevonden", roomName: "Naam", area: "Gebied", chooseArea: "Kies een gebied", none: "—", add: "+ toevoegen",
    timeHint: "Of maak een weekschema in Regeling → tandwiel.", save: "Opslaan", cancel: "Annuleren", deleteRoom: "Ruimte verwijderen",
    deleteConfirm: "Ruimte verwijderen? Instellingen en entiteiten van deze ruimte verdwijnen.", saved: "Opgeslagen. De integratie laadt opnieuw…",
    newRoom: "Nieuwe ruimte", rooms: "Ruimtes", addRoom: "+ Ruimte toevoegen", edit: "Bewerken", suggested: "Ingevuld uit het gebied; pas aan waar nodig.",
    err_need_temperature: "Kies een thermostaat of een kamersensor.", err_area_already_configured: "Dit gebied heeft al een ruimte.",
    vt_none: "Geen", vt_natural: "Natuurlijk", vt_mechanical_supply: "Mechanische toevoer", vt_mechanical_exhaust: "Mechanische afzuiging",
    vt_balanced_hr: "Gebalanceerd (WTW)", vt_hybrid: "Mechanisch en natuurlijk", vt_unknown: "Onbekend",
  },
  en: {
    climate_entity: "Thermostat", temperature_sensor: "Room sensor", extra_temperature_sensors: "More temperature sensors",
    comfort_start_entity: "Comfort from (time entity)", comfort_end_entity: "Comfort until (time entity)",
    window_sensors: "Windows and doors", presence_sensor: "Presence (one or more sensors)", schedule_entity: "Schedule helper",
    heat_demand_entity: "Heat demand (%)", humidity_sensor: "Humidity", battery_entities: "Batteries",
    uncontrolled_radiator: "There is also a radiator without thermostat head", ventilation_type: "Ventilation",
    ventilation_entity: "Ventilation level", valve_position_entity: "Valve position", target_temperature_entity: "Target temperature (no thermostat)",
    power_sensor: "Power (electric heating)", energy_sensor: "Energy (electric heating)",
    flow_temperature_sensor: "Flow temperature", return_temperature_sensor: "Return temperature",
    g_basic: "Room", g_temp: "Temperature", g_time: "Comfort time", g_wp: "Windows and presence", g_more: "More options",
    notFound: "not found", roomName: "Name", area: "Area", chooseArea: "Choose an area", none: "—", add: "+ add",
    timeHint: "Or make a weekly schedule in Control → cog.", save: "Save", cancel: "Cancel", deleteRoom: "Delete room",
    deleteConfirm: "Delete this room? Its settings and entities disappear.", saved: "Saved. The integration reloads…",
    newRoom: "New room", rooms: "Rooms", addRoom: "+ Add room", edit: "Edit", suggested: "Filled in from the area; adjust where needed.",
    err_need_temperature: "Choose a thermostat or a room sensor.", err_area_already_configured: "This area already has a room.",
    vt_none: "None", vt_natural: "Natural", vt_mechanical_supply: "Mechanical supply", vt_mechanical_exhaust: "Mechanical exhaust",
    vt_balanced_hr: "Balanced (heat recovery)", vt_hybrid: "Mechanical and natural", vt_unknown: "Unknown",
  },
};

const VENT_TYPES = {
  nl: { none: "Geen", natural: "Natuurlijk (A)", mechanical_supply: "Mechanische toevoer (B)", mechanical_exhaust: "Mechanische afzuiging (C)", balanced_hr: "Gebalanceerd met WTW (D)", hybrid: "Mechanisch en natuurlijk" },
  en: { none: "None", natural: "Natural (A)", mechanical_supply: "Mechanical supply (B)", mechanical_exhaust: "Mechanical exhaust (C)", balanced_hr: "Balanced with heat recovery (D)", hybrid: "Mechanical and natural" },
};

const REASONS = {
  nl: { comfort: "comfortperiode", eco: "buiten comforttijd", preheat: "voorverwarmen", coast: "uitlopen, verwarming eerder terug", window_open: "raam of deur open", no_schedule: "schema niet beschikbaar", thermostat_unavailable: "thermostaat niet bereikbaar", not_configured: "nog geen comforttijd of thermostaat: maak hieronder een weekschema", manual_change: "handmatige wijziging", override: "met de hand ingesteld", automation: "aangepast door een andere automatisering (zie Reparaties)", presence: "iemand aanwezig", absent: "al een tijd niemand aanwezig", daily_limit: "daglimiet bereikt", summer: "zomer: verwarming rust", summer_cold: "zomer, maar de kamer is te koud: toch verwarmen", no_effect: "radiator geeft geen warmte: tijdelijk geen warmte gevraagd", dhw_off: "uit volgens schema", dhw_on: "weer aan", control_off: "regeling uitgezet: thermostaat terug naar zijn eigen schema", removed: "integratie verwijderd: thermostaat terug naar zijn eigen schema" },
  en: { comfort: "comfort period", eco: "outside comfort time", preheat: "preheating", coast: "coasting, heating back early", window_open: "window or door open", no_schedule: "schedule unavailable", thermostat_unavailable: "thermostat unavailable", not_configured: "no comfort time or thermostat yet: create a weekly schedule below", manual_change: "manual change", override: "set by hand", automation: "changed by another automation (see Repairs)", presence: "someone present", absent: "nobody present for a while", daily_limit: "daily limit reached", summer: "summer: heating resting", summer_cold: "summer, but the room is too cold: heating anyway", no_effect: "radiator gives no heat: no heat requested for now", dhw_off: "off by schedule", dhw_on: "on again", control_off: "control switched off: thermostat back to its own schedule", removed: "integration removed: thermostat back to its own schedule" },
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

const BM_PROFILES = {"nl": {"single_new_small_apartment": "Een bewoner in nieuw, klein appartement", "single_old_small_apartment": "Een bewoner in oud, klein appartement", "multi_old_small_apartment": "Twee of meer bewoners in oud, klein appartement", "single_old_small_terraced": "Een bewoner in oude, kleine rijwoning", "single_old_medium_terraced": "Een bewoner in oude, middelgrote rijwoning", "multi_old_small_terraced": "Twee of meer bewoners in oude, kleine rijwoning", "multi_new_medium_terraced": "Twee of meer bewoners in nieuwe, middelgrote rijwoning", "multi_old_medium_terraced": "Twee of meer bewoners in oude, middelgrote rijwoning", "multi_old_large_terraced": "Twee of meer bewoners in oude, grote rijwoning", "multi_old_large_detached": "Twee of meer bewoners in oude, grote vrijstaande woning"}, "en": {"single_new_small_apartment": "One occupant, new small apartment", "single_old_small_apartment": "One occupant, old small apartment", "multi_old_small_apartment": "Two or more occupants, old small apartment", "single_old_small_terraced": "One occupant, old small terraced house", "single_old_medium_terraced": "One occupant, old medium terraced house", "multi_old_small_terraced": "Two or more occupants, old small terraced house", "multi_new_medium_terraced": "Two or more occupants, new medium terraced house", "multi_old_medium_terraced": "Two or more occupants, old medium terraced house", "multi_old_large_terraced": "Two or more occupants, old large terraced house", "multi_old_large_detached": "Two or more occupants, old large detached house"}};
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
    this._onKey = (e) => { if (e.key === "Escape" && this._modal) this._closeModal(); };
    window.addEventListener("keydown", this._onKey);
  }

  _closeModal() {
    this._modal = null;
    this._edit = null;
    this._bedit = null;
    this._render();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    if (this._onKey) window.removeEventListener("keydown", this._onKey);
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

  _pauseLine(room, c) {
    if (c.no_effect_until) {
      const until = new Date(c.no_effect_until).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" });
      return `<p class="warnline">${esc(this._t("noEffectLine"))} ${esc(until)}. <button class="zbtn" data-act="resume" data-room="${esc(room.room_id)}">${esc(this._t("resume"))}</button></p>`;
    }
    if (!c.paused_until) return "";
    const until = new Date(c.paused_until).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" });
    return `<p class="warnline">${esc(this._t("pausedUntil"))} ${esc(until)} (${esc(this._reasonText(c.pause_reason))}) <button class="zbtn" data-act="resume" data-room="${esc(room.room_id)}">${esc(this._t("resume"))}</button></p>`;
  }

  _decisionHtml(c, mode) {
    const d = c.decision;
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
    return decision;
  }

  _sourceText(c) {
    const stateWord = c.schedule_state === "on" ? this._t("schedOn") : c.schedule_state === "off" ? this._t("schedOff") : this._t("schedUnknown");
    if (c.schedule_source === "times" && c.comfort_times) {
      const [a, b] = c.comfort_times;
      return a === b ? `${this._t("noComfortToday")} (${this._t("fromTimes")})` : `${a}–${b} ${this._t("fromTimes")} · ${this._t("nowWord")} ${stateWord}`;
    }
    if (c.schedule_source === "presence") return this._t("presenceOnly");
    if (c.schedule_source === "own") return `${this._t("fromOwn")} · ${this._t("nowWord")} ${stateWord}`;
    if (c.schedule_source === "schedule" && c.schedule_state) return `${this._t("fromSchedule")} ${c.schedule_name || c.schedule} · ${this._t("nowWord")} ${stateWord}`;
    if (!c.schedule_source) return this._t("noSource");
    return stateWord;
  }

  _probLine(c) {
    const probs = (c.comfort_problems || []).map((p) => this._t("prob_" + p));
    if (probs.length) probs.push(c.schedule_state ? this._t("probFallback") : this._t("probNone"));
    return probs.length ? `<p class="warnline">${esc(probs.join(" "))}</p>` : "";
  }

  _nextText(c) {
    return c.schedule_next ? new Date(c.schedule_next).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }) : null;
  }

  _tempSettings(c) {
    return `
      <div class="settings">
        <label>${esc(this._t("comfortTemp"))} ${this._numInput(c.entities.comfort, c.comfort, 0.5, 12, 24, "°C")}</label>
        <label>${esc(this._t("ecoTemp"))} ${this._numInput(c.entities.eco, c.eco, 0.5, 10, 21, "°C")}</label>
        <label>${esc(this._t("allowedDrop"))} ${this._numInput(c.entities.allowed_drop, c.allowed_drop, 0.1, 0, 2, "°C")}</label>
        ${c.entities.max_setback ? `<label>${esc(this._t("maxSetback"))} ${this._numInput(c.entities.max_setback, c.max_setback, 0.5, 0, 6, "°C")}</label>` : ""}
      </div>
      <p class="muted">${esc(this._t("maxSetbackHelp"))}</p>
      ${c.room_sensor ? `<label class="tgl comptgl"><input type="checkbox" data-act="toggle" data-entity="${esc(c.entities.compensate || "")}" ${c.compensate ? "checked" : ""}><span>${esc(this._t("compensateLabel"))}</span></label>` : `<p class="muted">${esc(this._t("noRoomSensor"))}</p>`}
      <p class="muted">${esc(this._t("tempHelp"))}</p>
      ${this._windowSettings(c)}`;
  }

  _windowSettings(c) {
    const wins = c.windows || [];
    if (!wins.length) return `<h4>${esc(this._t("windowsTitle"))}</h4><p class="muted">${esc(this._t("noWindows"))}</p>`;
    const list = wins.map((w) => `<li><ha-icon icon="${w.open ? "mdi:window-open-variant" : "mdi:window-closed-variant"}"></ha-icon>${esc(w.name)} <span class="muted">${esc(w.open ? this._t("openWord") : this._t("closedWord"))}</span></li>`).join("");
    return `
      <h4>${esc(this._t("windowsTitle"))}</h4>
      <ul class="wins">${list}</ul>
      <div class="settings"><label>${esc(this._t("windowDelay"))} ${this._numInput(c.entities.window_delay, c.window_delay, 1, 0, 60, "min")}</label></div>
      <p class="muted">${esc(this._t("windowHelp"))}</p>`;
  }

  /* --------------------------------------------------- control: room card */

  _statusWord(room, s) {
    if (s.off) return { text: this._t("off"), cls: "off", icon: "mdi:radiator-off" };
    if (s.heating) {
      const holding = s.pct != null && s.pct < 35 && s.now != null && s.target != null && s.now >= s.target - 0.3;
      const pct = s.pct != null ? ` (${Math.round(s.pct)} %)` : "";
      return holding
        ? { text: this._t("holdingWarm") + pct, cls: "hold", icon: "mdi:radiator" }
        : { text: this._t("heatingNow") + pct, cls: "heat", icon: "mdi:radiator" };
    }
    if (s.heating === false) return { text: this._t("notHeating"), cls: "idle", icon: "mdi:radiator-disabled" };
    return { text: "–", cls: "idle", icon: "mdi:radiator-disabled" };
  }

  _whyLine(room, c, s) {
    const f = (v) => (v == null ? "–" : `${this._fmtNumber(v, 1)}°`);
    const d = c.decision;
    const goal = d?.setpoint != null ? ` · ${this._t("goal")} ${f(d.setpoint)}` : "";
    const sends = d?.command != null && d?.setpoint != null && Math.abs(d.command - d.setpoint) >= 0.05
      ? ` · ${this._t("sendsShort")} ${f(d.command)}` : "";
    const label = (p) => (p.name || p.entity_id).replace(/ (temperatuur|temperature)$/i, "");
    // Corrected for the thermostat's own reading: one short line, the sensors are in the details.
    if (sends && c.compensate !== false && s.thermo != null && s.now != null && Math.abs(s.now - s.thermo) >= 0.05) {
      const diff = s.now - s.thermo;
      return this._t(diff > 0 ? "whyCompLower" : "whyCompHigher")
        .replace("{c}", f(d.command)).replace("{d}", f(Math.abs(diff))).replace("{a}", f(s.now));
    }
    if (s.parts && s.parts.length > 1) {
      if (c.compensate === false) return `${this._t("whyThermoOnly").replace("{t}", f(s.thermo))}${goal} (${this._t("restInfo")})`;
      const list = s.parts.map((p) => `${label(p)} ${f(p.value)}${p.kind === "sensor" && !p.trusted ? " " + this._t("ignored") : ""}`).join(" + ");
      return s.usable.length > 1 ? `${list} → ${this._t("avgWord")} ${f(s.now)}${goal}${sends}` : `${list}${goal}${sends}`;
    }
    if (!room.sources.temperature) return `${this._t("whyThermoOnly").replace("{t}", f(s.thermo))}${goal}`;
    if (!s.sensorOk) return `${this._t("whySensorBad").replace("{t}", f(s.thermo))}${goal}`;
    if (c.compensate === false) return `${this._t("whyThermoInfo").replace("{t}", f(s.thermo)).replace("{r}", f(s.sensor))}${goal}`;
    return `${this._t("whyAverage").replace("{t}", f(s.thermo)).replace("{r}", f(s.sensor)).replace("{a}", f(s.now))}${goal}${sends}`;
  }

  _roomCtlCard(room, entry) {
    const c = entry.control?.rooms?.[room.room_id];
    if (!c) return "";
    const s = this._roomState(room);
    const d = c.decision;
    const mode = entry.control.mode;
    const f1 = (v) => this._fmtNumber(v, 1);
    const head = (pill) => `<div class="rchead">
        <span class="rcname">${esc(room.name)}</span>
        <span class="liveopen" data-open-room="${esc(room.room_id)}">${this._openIcon(room)}</span>
        ${this._batteryIcon(room)}
        <span class="rcright">${pill}
        <select class="rmode" title="${esc(this._t("roomMode"))}" data-act="roommode" data-entity="${esc(c.entities.room_mode || "")}">${["comfort", "eco", "monitor", "off"].map((o) => `<option value="${o}" ${c.room_mode === o ? "selected" : ""}>${esc(this._t("rm_" + o))}</option>`).join("")}</select>
        <button class="iconbtn" data-modal="room" data-room="${esc(room.room_id)}" title="${esc(this._t("settings"))}"><ha-icon icon="mdi:cog-outline"></ha-icon></button></span>
      </div>`;
    // monitor (only the safety limit) or off: one line
    if (!c.enabled) {
      return `<div class="rcard ovcard off">${head("")}
        <div class="rcoff"><b>${s.now == null ? "–" : esc(f1(s.now)) + "°"}</b> <span class="osub">${esc(this._planLine(c, mode))}</span></div></div>`;
    }
    if (!this._hasComfortSource(c) && mode !== "off") {
      return `<div class="rcard ovcard">${head("")}<button class="linkbtn" data-modal="room" data-room="${esc(room.room_id)}" data-mtab="schedule">${esc(this._t("schedNew"))} ›</button></div>`;
    }
    const paused = c.paused_until && c.pause_reason;
    const override = c.pause_reason === "override" && c.override != null;
    const reason = d?.reason;
    const ecoLike = ["eco", "coast", "absent", "away", "summer", "window_open", "no_effect"].includes(reason);
    const status = reason === "window_open" ? ["warn", "mdi:window-open-variant", "ctlSt_window"]
      : override || paused ? ["mute", "mdi:hand-back-right-outline", "ctlSt_override"]
      : s.heating ? ["heat", "mdi:fire", "ctlSt_heat"]
      : reason === "preheat" ? ["heat", "mdi:clock-fast", "ctlSt_preheat"]
      : ecoLike ? ["mute", "mdi:weather-night", "ctlSt_eco"]
      : ["good", "mdi:check", "ctlSt_comfort"];
    const pill = `<span class="opill ${status[0]}"><ha-icon icon="${status[1]}"></ha-icon>${esc(this._t(status[2]))}</span>`;
    // dial: current temperature on a 12-24 °C arc, the target as a dot
    const lo = 12, hi = 24, R = 46, C = 2 * Math.PI * R, arc = 0.75 * C;
    const frac = (v) => Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
    const color = s.heating ? "#f57c00" : ecoLike ? "#2a7fd4" : "var(--primary-color, #03a9f4)";
    const goal = override ? c.override : d?.setpoint ?? s.target;
    const ang = (v) => (135 + 270 * frac(v)) * Math.PI / 180;
    const dot = goal != null ? `<circle cx="${55 + R * Math.cos(ang(goal))}" cy="${55 + R * Math.sin(ang(goal))}" r="5" fill="var(--card-background-color, #fff)" stroke="var(--primary-text-color, #212121)" stroke-width="2.5"/>` : "";
    const dial = `<svg class="rcdial" viewBox="0 0 110 110" width="110" height="110" aria-hidden="true">
        <circle cx="55" cy="55" r="${R}" fill="none" stroke="rgba(127,127,127,.18)" stroke-width="9" stroke-dasharray="${arc} ${C}" transform="rotate(135 55 55)" stroke-linecap="round"/>
        ${s.now != null ? `<circle cx="55" cy="55" r="${R}" fill="none" stroke="${color}" stroke-width="9" stroke-dasharray="${Math.max(1, arc * frac(s.now))} ${C}" transform="rotate(135 55 55)" stroke-linecap="round"/>` : ""}
        ${dot}
        <text x="55" y="58" text-anchor="middle" font-size="24" font-weight="700" fill="var(--primary-text-color, #212121)">${s.now == null ? "–" : esc(f1(s.now)) + "°"}</text>
        <text x="55" y="76" text-anchor="middle" font-size="11" fill="var(--secondary-text-color, #666)">${esc(this._t("ctlNow"))}</text></svg>`;
    const t = this._shownTarget(room, c, s);
    const target = `<div class="rctarget"><span class="olabel">${esc(this._t("goal"))}</span>
        <div class="rcstep"><button class="stepbtn" data-act="step" data-room="${esc(room.room_id)}" data-delta="-0.5" aria-label="${esc(this._t("cooler"))}" title="${esc(this._t("cooler"))}">−</button>
        <b>${t == null ? "–" : esc(f1(t)) + "°"}</b>
        <button class="stepbtn" data-act="step" data-room="${esc(room.room_id)}" data-delta="0.5" aria-label="${esc(this._t("warmer"))}" title="${esc(this._t("warmer"))}">+</button></div></div>`;
    const plan = this._planLine(c, mode);
    // presence-only room whose sensors are all unavailable
    const pres = c.presence?.sensors || [];
    const presDead = c.schedule_source === "presence" && pres.length && pres.every((id) => ["unavailable", "unknown", undefined].includes(this._hass.states[id]?.state));
    const presWarn = presDead ? `<div class="rcwarn"><ha-icon icon="mdi:motion-sensor-off"></ha-icon><span>${esc(this._t("ctlSensorOffline").replace("{n}", pres.map((id) => this._hass.states[id]?.attributes?.friendly_name || id).join(", ")))}</span></div>` : "";
    const warn = c.paused_until && !override || c.no_effect_until ? this._pauseLine(room, c) : override ? this._pauseLine(room, c) : (c.comfort_problems || []).length ? this._probLine(c) : "";
    return `<div class="rcard ovcard ${presDead ? "alert" : ""}">${head(pill)}
      <div class="rcmain">${dial}<div class="rcside">${target}${plan ? `<div class="osub">${esc(plan)}</div>` : ""}</div></div>
      ${this._dayStrip(c)}
      ${presWarn}${warn}
      <div class="rcwhy">${esc(this._whyLine(room, c, s))}</div>
    </div>`;
  }

  /** The room's plan in one line: "Comfort until 01:00, then 15°", "No comfort time today", ... */
  _planLine(c, mode) {
    const f1 = (v) => this._fmtNumber(v, 1);
    const hm = (iso) => new Date(iso).toLocaleTimeString(this._lang, { hour: "2-digit", minute: "2-digit" });
    const next = c.schedule_next ? hm(c.schedule_next) : null;
    if (mode === "off") return this._t("ctlFollowsOwn");
    if (c.room_mode === "off") return this._t("ctlRoomOff");
    if (c.room_mode === "monitor") return this._t("ctlMonitor").replace("{l}", c.safety_limit == null ? "–" : f1(c.safety_limit));
    if (c.pause_reason === "override" && c.override != null && c.paused_until) return this._t("ctlPlanOverride").replace("{t}", hm(c.paused_until));
    if (c.schedule_source === "times" && c.comfort_times && c.comfort_times[0] === c.comfort_times[1]) return this._t("ctlPlanNone");
    if (c.schedule_source === "presence") return this._t("ctlPlanPresence").replace("{c}", f1(c.comfort)).replace("{e}", f1(c.eco));
    if (next && c.schedule_state === "on") return this._t("ctlPlanComfort").replace("{t}", next).replace("{e}", f1(c.eco));
    if (next) return this._t("ctlPlanEco").replace("{c}", f1(c.comfort)).replace("{t}", next);
    return "";
  }

  /** Today's comfort periods as a 24-hour strip (comfort warm, eco cool), with a marker for now. */
  _dayStrip(c) {
    const hm = (t) => { const [h, m] = String(t).split(":").map(Number); return Number.isFinite(h) ? h + (m || 0) / 60 : null; };
    let blocks = null;
    if (c.schedule_source === "times" && c.comfort_times) {
      const [a, b] = c.comfort_times.map(hm);
      if (a != null && b != null) blocks = a === b ? [] : a < b ? [[a, b]] : [[0, b], [a, 24]];
    } else if (c.schedule_source === "own" && Array.isArray(c.own_schedule)) {
      const day = (new Date().getDay() + 6) % 7;
      blocks = (c.own_schedule[day] || []).map(([x, y]) => [hm(x), hm(y) || 24]).filter(([x, y]) => x != null && y > x);
    }
    if (!blocks) return "";
    const now = new Date();
    const pos = ((now.getHours() + now.getMinutes() / 60) / 24) * 100;
    const segs = blocks.map(([x, y]) => `<i style="left:${(x / 24) * 100}%;width:${((y - x) / 24) * 100}%"></i>`).join("");
    return `<div class="rcstrip">${segs}<span style="left:${pos}%"></span></div><div class="rcticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>`;
  }

  _controlTab(entry) {
    const c = entry.control;
    if (!c) return "";
    const modes = ["off", "shadow", "active"]
      .map((m) => `<button class="seg ${c.mode === m ? "act " + m : ""}" data-act="mode" data-val="${m}" data-entity="${esc(c.entities.mode || "")}">${esc(this._t("mode_" + m))}</button>`).join("");
    const a = entry.assessment || {};
    const seasonEntity = c.entities.season_mode || "";
    const seasons = ["auto", "heating", "summer"]
      .map((m) => `<button class="seg ${a.season_mode === m ? "act active" : ""}" data-act="mode" data-val="${m}" data-entity="${esc(seasonEntity)}">${esc(this._t("season_" + m))}</button>`).join("");
    const out = entry.result?.values?.outdoor_mean_72h;
    const lim = entry.result?.values?.heating_limit;
    const det = entry.result?.heating_limit_details || {};
    let limitLine = lim?.value != null
      ? this._t("limitLearned").replace("{t}", this._fmtNumber(lim.value, 1)).replace("{d}", lim.samples)
        .replace("{lo}", this._fmtNumber(lim.low ?? lim.value, 1)).replace("{hi}", this._fmtNumber(lim.high ?? lim.value, 1))
      : this._t("limitDefault");
    if (lim?.value != null && det.excluded_days) limitLine += " " + this._t("limitExcluded").replace("{n}", det.excluded_days);
    if (lim?.value != null && det.validation_error_pct != null) limitLine += " " + this._t(det.validation_error_pct > 35 ? "limitValBad" : "limitValOk").replace("{p}", Math.round(det.validation_error_pct));
    if (lim?.value != null && det.fitness) limitLine += " " + this._t("limitFit_" + det.fitness);
    if (det.change) {
      const ch = det.change;
      limitLine += " " + this._t("limitChange").replace("{d}", new Date(ch.on).toLocaleDateString(this._lang, { day: "numeric", month: "long" }))
        .replace("{b}", this._fmtNumber(ch.before, 2)).replace("{a}", this._fmtNumber(ch.after, 2))
        .replace("{p}", (ch.change_pct > 0 ? "+" : "") + ch.change_pct + "%").replace("{k}", this._t("change_" + ch.kind));
      if (det.relearn) limitLine += " " + this._t("limitRelearn");
    }
    const seasonNow = `${esc(this._t("seasonNow_" + (a.season || "heating")))}${out?.value != null ? ` · ${esc(this._fmtNumber(out.value, 1))} °C ${esc(this._t("outdoor72"))}` : ""}${lim?.value != null ? ` · ${esc(this._t("limitShort").replace("{t}", this._fmtNumber(lim.value, 1)))}` : ""}`;
    const explain = `<p>${esc(this._t(`modeHelp_${c.mode}`))}</p><p>${esc(limitLine)}</p>`;
    return `
      <div class="ovcard ctltop">
        <div class="ctlsegs">
          <div><div class="olabel">${esc(this._t("ctlModeLabel"))}</div><div class="segs">${modes}</div></div>
          <div><div class="olabel">${esc(this._t("ctlSeasonLabel"))}</div><div class="segs">${seasons}</div></div>
          <button class="iconbtn big" data-modal="home" title="${esc(this._t("settings"))}"><ha-icon icon="mdi:cog-outline"></ha-icon></button>
        </div>
        <details class="oinfo" style="margin-top:10px"><summary><span class="olabel">${seasonNow}</span><span class="ibtn">i</span></summary><div class="oexplain">${explain}</div></details>
        ${c.away ? `<p class="warnline">${esc(this._t("awayActive"))}</p>` : ""}
        ${c.bypass_hot?.length ? `<p class="okline">${esc(this._t("bypassActive").replace("{r}", c.bypass_hot.join(", ")))}</p>` : ""}
      </div>
      <div class="ctlgrid">${entry.rooms.map((r) => this._roomCtlCard(r, entry)).join("")}</div>`;
  }

  /* ------------------------------------------------------------- modals */

  _modalHtml(entry) {
    const m = this._modal;
    if (!m || (!entry?.control && m.kind !== "roomedit" && m.kind !== "boiler")) return "";
    const c = entry.control || {};
    let title;
    let body;
    let tabs = "";
    if (m.kind === "boiler") {
      title = this._t("bTitle");
      body = this._boilerEditHtml(entry);
    } else if (m.kind === "roomedit") {
      title = this._edit?.room_id ? (this._edit.name || "") : this._rl("newRoom");
      body = this._roomEditorHtml();
    } else if (m.kind === "home") {
      title = this._t("controlSettings");
      const log = (c.log || []).slice(0, 25).map((l) => {
        const when = new Date(l.time).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" });
        const what = l.action === "set" ? `→ ${this._fmtNumber(l.setpoint, 1)} °C` : this._t("log_" + l.action);
        return `<li><span class="muted">${esc(when)}</span> <b>${esc(l.room)}</b> ${esc(what)} <span class="muted">(${esc(this._reasonText(l.reason))})</span></li>`;
      }).join("");
      body = `
        <div class="settings">
          <label>${esc(this._t("maxTemp"))} ${this._numInput(c.entities.max_temperature, c.max_temperature, 0.5, 16, 25, "°C")}</label>
          <label>${esc(this._t("minInterval"))} ${this._numInput(c.entities.min_interval_min, c.min_interval_min, 5, 5, 120, "min")}</label>
          <label>${esc(this._t("maxChanges"))} ${this._numInput(c.entities.max_changes_per_day, c.max_changes_per_day, 5, 5, 500, "")}</label>
          <label>${esc(this._t("defaultPreheat"))} ${this._numInput(c.entities.default_preheat_min, c.default_preheat_min, 5, 0, 360, "min")}</label>
          <label>${esc(this._t("maxOffset"))} ${this._numInput(c.entities.max_offset, c.max_offset, 0.5, 0, 5, "°C")}</label>
        </div>
        <p class="muted">${esc(this._t("tadoNote"))}</p>
        <h4>${esc(this._t("changesToday"))}: ${c.changes_today} / ${Math.round(c.max_changes_per_day)}</h4>
        <h4>${esc(this._t("actionLog"))}</h4>
        ${log ? `<ul class="log">${log}</ul>` : `<p class="muted">${esc(this._t("noActions"))}</p>`}`;
    } else {
      const room = entry.rooms.find((r) => r.room_id === m.room);
      const rc = c.rooms?.[m.room];
      if (!room || !rc) return "";
      title = room.name;
      const names = ["temps", "schedule", ...(rc.presence ? ["presence"] : []), "info"];
      const tab = names.includes(m.tab) ? m.tab : "temps";
      tabs = `<nav class="mtabs">${names.map((t) => `<button class="mtab ${t === tab ? "act" : ""}" data-mtab-switch="${t}">${esc(this._t("mtab_" + t))}</button>`).join("")}</nav>`;
      if (tab === "temps") body = this._tempSettings(rc);
      else if (tab === "schedule") body = `${this._schedEditor(room.room_id, rc, true)}<p class="muted">${esc(this._t("sourceOrder"))}</p>`;
      else if (tab === "presence") body = this._presenceBlock(room, rc, true);
      else body = `
        <p>${this._decisionHtml(rc, c.mode)}</p>
        <p class="muted">${esc(this._t("comfortSource"))}: ${esc(this._sourceText(rc))}${this._nextText(rc) ? ` · ${esc(this._t("nextChange"))} ${esc(this._nextText(rc))}` : ""}</p>
        ${this._probLine(rc)}
        ${this._pauseLine(room, rc)}
        <p class="muted">${esc(this._t("thermostat"))}: ${esc(room.sources.climate || "–")}${rc.room_sensor ? ` · ${esc(this._t("roomSensor"))}: ${esc(rc.room_sensor)}` : ""}</p>
        <h4>${esc(this._t("batTitle"))}</h4>
        ${this._batteryList(room)}
        <p class="muted">${esc(this._t("reconfigureHint"))}</p>`;
    }
    return `
      <div class="backdrop" data-close-modal="1">
        <div class="modal" role="dialog" aria-modal="true" aria-label="${esc(title)}">
          <div class="mhead"><b>${esc(title)}</b><button class="iconbtn" data-close-modal="1" aria-label="close"><ha-icon icon="mdi:close"></ha-icon></button></div>
          ${tabs}
          <div class="mbody">${body}</div>
        </div>
      </div>`;
  }

  _openIcon(room) {
    const c = this._data?.entries?.[0]?.control?.rooms?.[room.room_id];
    const open = (c?.windows || [])
      .map((w) => this._hass.states[w.entity_id])
      .filter((st) => st && st.state === "on");
    if (!open.length) return "";
    const door = open.some((st) => st.attributes?.device_class === "door");
    const names = open.map((st) => st.attributes?.friendly_name || st.entity_id).join(", ");
    return `<ha-icon class="openpulse" icon="${door ? "mdi:door-open" : "mdi:window-open-variant"}" title="${esc(names)} ${esc(this._t("openWord"))}"></ha-icon>`;
  }

  _batteryIcon(room) {
    const bats = room.batteries || [];
    if (!bats.length) return "";
    const low = bats.filter((b) => b.low);
    const title = bats.map((b) => `${b.name}: ${b.level != null ? b.level + " %" : b.low ? this._t("batLow") : this._t("batOk")}`).join("\n");
    return low.length
      ? `<ha-icon class="batlow" icon="mdi:battery-alert-variant-outline" title="${esc(title)}"></ha-icon>`
      : `<ha-icon class="batok" icon="mdi:battery-high" title="${esc(title)}"></ha-icon>`;
  }

  _batteryList(room) {
    const bats = room.batteries || [];
    if (!bats.length) return `<p class="muted">${esc(this._t("batNone"))}</p>`;
    return `<ul class="wins">${bats.map((b) => `<li><ha-icon class="${b.low ? "batlow" : "batok"}" icon="${b.low ? "mdi:battery-alert-variant-outline" : "mdi:battery-high"}"></ha-icon>${esc(b.name)} <span class="${b.low ? "warnline" : "muted"}">${b.level != null ? esc(b.level + " %") : ""}${b.low ? " · " + esc(this._t("batLow")) : b.level == null ? esc(this._t("batOk")) : ""}</span></li>`).join("")}</ul>`;
  }

  _hasComfortSource(c) {
    return !!(c.schedule || (c.comfort_start_entity && c.comfort_end_entity) || c.own_schedule || c.presence?.heat_on_presence);
  }

  _presenceBlock(room, c, inModal = false) {
    const p = c.presence;
    if (!p) return "";
    const e = c.entities;
    const occ = p.occupied === true ? this._t("occYes") : p.occupied === false ? this._t("occNo") : this._t("occMaybe");
    const seen = p.last_seen ? new Date(p.last_seen).toLocaleString(this._lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }) : null;
    const st = this._hass?.states?.[p.sensor];
    const sensorOk = st && (st.state === "on" || st.state === "off");
    const bedroom = /slaap|bed/i.test(room.name || "") || /slaap|bed/i.test(room.area_id || "");
    const inner = `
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
        `;
    if (inModal) return `<p><b>${esc(sensorOk ? occ : this._t("occUnknown"))}</b></p>${inner}`;
    return `
      <details class="metric" ${p.heat_on_presence || p.eco_on_absence ? "open" : ""}>
        <summary><span class="mlabel">${esc(this._t("presenceTitle"))}</span><span class="mvalue small">${esc(sensorOk ? occ : this._t("occUnknown"))}</span></summary>
        <div class="mhelp">${inner}</div>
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

  _schedEditor(roomId, c, inModal = false) {
    const week = this._schedWeek(roomId);
    if (!week) {
      return `${inModal ? `<p class="muted">${esc(this._t("schedHelp"))}</p>` : ""}<p><button class="zbtn" data-act="sched-new" data-room="${esc(roomId)}">${esc(this._t("schedNew"))}</button></p>`;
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
    const inner = `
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
          </div>`;
    if (inModal) return `${dirty ? `<p class="warnline">${esc(this._t("schedUnsaved"))}</p>` : ""}${inner}`;
    return `
      <details class="metric sched" data-sched-room="${r}" ${this._openSched.has(roomId) || dirty ? "open" : ""}>
        <summary><span class="mlabel">${esc(this._t("weekSchedule"))}${dirty ? ` · <span class="warnline">${esc(this._t("schedUnsaved"))}</span>` : ""}</span></summary>
        <div class="mhelp">${inner}</div>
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

  /** Target shown in a room card: a value being chosen, a hand-set one, or the program's. */
  _shownTarget(room, c, s) {
    const pending = this._pendingTarget?.[room.room_id];
    // keep showing the chosen value until the server confirms it
    if (pending != null && c?.override === pending && !this._stepTimers?.[room.room_id]) delete this._pendingTarget[room.room_id];
    else if (pending != null) return pending;
    if (c?.pause_reason === "override" && c.override != null) return c.override;
    if (s.off && !c?.decision) return null;
    return c?.decision?.setpoint ?? s.target ?? null;
  }

  /** − / + in a room card: show at once, send one command after the last tap. */
  _step(el) {
    const roomId = el.dataset.room;
    const entry = this._data?.entries?.[0];
    const room = entry?.rooms?.find((r) => r.room_id === roomId);
    if (!room) return;
    const c = entry.control?.rooms?.[roomId];
    const s = this._roomState(room);
    const base = this._shownTarget(room, c, s) ?? s.now ?? 20;
    const next = Math.min(25, Math.max(5, Math.round((base + Number(el.dataset.delta)) * 2) / 2));
    this._pendingTarget = { ...(this._pendingTarget || {}), [roomId]: next };
    this._stepTimers = this._stepTimers || {};
    clearTimeout(this._stepTimers[roomId]);
    this._stepTimers[roomId] = setTimeout(async () => {
      delete this._stepTimers[roomId];
      try {
        const res = await this._hass.callWS({ type: "heating_optimizer/override", room_id: roomId, temperature: next });
        // the thermostat may round or limit the value: show what was really set
        if (this._pendingTarget?.[roomId] === next && res?.temperature != null) this._pendingTarget[roomId] = res.temperature;
        this._error = null;
      } catch (err) {
        if (this._pendingTarget?.[roomId] === next) delete this._pendingTarget[roomId];
        this._error = `${this._t("overrideFailed")}: ${err?.message || String(err)}`;
        window.alert(this._error);
      }
      this._dataKey = null;
      await this._load();
      this._render();
    }, 1200);
    this._render();
  }

  async _act(el) {
    const act = el.dataset.act;
    if (act.startsWith("sched-")) return this._schedAct(el);
    if (act === "step") return this._step(el);
    try {
      if (act === "mode" && el.dataset.entity) {
        await this._hass.callService("select", "select_option", { entity_id: el.dataset.entity, option: el.dataset.val });
      } else if (act === "num" && el.dataset.entity && el.value !== "") {
        await this._hass.callService("number", "set_value", { entity_id: el.dataset.entity, value: Number(el.value) });
      } else if (act === "roommode" && el.dataset.entity) {
        await this._hass.callService("select", "select_option", { entity_id: el.dataset.entity, option: el.value });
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
    const thermo = parseFloat(climate?.attributes?.current_temperature);
    const sensor = tempSensor ? parseFloat(tempSensor.state) : NaN;
    // Show what the control regulates on: the average of all trusted readings
    // (thermostats in the room + room sensors) when "average" is on, else the thermostat.
    const c = this._data?.entries?.[0]?.control?.rooms?.[room.room_id];
    const sensorOk = Number.isFinite(sensor) && c?.reading?.room_ok !== false;
    const parts = (c?.reading?.parts || []).map((p) => {
      const ps = this._hass.states[p.entity_id];
      const v = p.kind === "thermostat" ? parseFloat(ps?.attributes?.current_temperature) : parseFloat(ps?.state);
      return { ...p, value: Number.isFinite(v) ? v : null };
    });
    const usable = parts.filter((p) => p.value != null && (p.kind === "thermostat" || p.trusted));
    let now = NaN;
    if (c?.compensate !== false && usable.length > 1) now = usable.reduce((a, p) => a + p.value, 0) / usable.length;
    else if (Number.isFinite(thermo)) now = thermo;
    else if (sensorOk) now = sensor;
    let target = null;
    let off = false;
    if (climate) {
      off = climate.state === "off";
      target = off ? null : parseFloat(climate.attributes.temperature);
    }
    let heating = null;
    let pct = null;
    const demand = st(room.sources.heat_demand);
    if (demand && !["unavailable", "unknown"].includes(demand.state)) {
      heating = Number(demand.state) > 0 || demand.state === "on";
      if (Number.isFinite(Number(demand.state)) && demand.attributes?.unit_of_measurement === "%") pct = Number(demand.state);
    } else if (climate?.attributes?.hvac_action) {
      heating = ["heating", "preheating"].includes(climate.attributes.hvac_action);
    }
    const vent = st(room.sources.ventilation);
    const humSensor = st(room.sources.humidity);
    let rh = humSensor ? parseFloat(humSensor.state) : NaN;
    if (!Number.isFinite(rh)) rh = parseFloat(climate?.attributes?.current_humidity);
    return { parts, usable, thermo: Number.isFinite(thermo) ? thermo : null, sensor: Number.isFinite(sensor) ? sensor : null, sensorOk, now: Number.isFinite(now) ? now : null, target: Number.isFinite(target) ? target : null, off, heating, pct, vent, rh: Number.isFinite(rh) ? rh : null };
  }

  _dew(t, rh) {
    const es = 6.112 * Math.exp((17.62 * t) / (243.12 + t));
    const g = Math.log((Math.max(rh, 0.1) / 100) * es / 6.112);
    return (243.12 * g) / (17.62 - g);
  }

  _liveHtml(room, compact = false) {
    const s = this._roomState(room);
    if (compact) {
      const c = this._data?.entries?.[0]?.control?.rooms?.[room.room_id];
      const d = c?.decision;
      const reason = c?.pause_reason && c?.paused_until ? c.pause_reason : d?.reason;
      const goal = c?.pause_reason === "override" && c.override != null ? c.override : d?.setpoint ?? s.target;
      const warn = (room.batteries || []).some((b) => b.low) || c?.no_effect_until || (c?.comfort_problems || []).length;
      const st = this._statusWord(room, s);
      const pill = warn ? `<span class="opill warn" title="${esc(this._t("stHold"))}"><ha-icon icon="mdi:alert-outline"></ha-icon></span>`
        : st.cls === "heat" || s.heating ? `<span class="opill heat" title="${esc(this._t("stHeat"))}"><ha-icon icon="mdi:fire"></ha-icon></span>`
        : s.off ? `<span class="opill mute" title="${esc(this._t("off"))}"><ha-icon icon="mdi:power"></ha-icon></span>`
        : ["eco", "coast", "absent", "away", "summer"].includes(reason) ? `<span class="opill mute"><ha-icon icon="mdi:weather-night"></ha-icon></span>` : "";
      const rs = reason ? this._t("rs_" + reason) : "";
      const goalLine = s.off ? this._t("off") : [goal != null ? this._t("ovGoal").replace("{t}", this._fmtNumber(goal, 1) + "°") : "", rs.startsWith("rs_") ? "" : rs].filter(Boolean).join(" · ");
      return `<div class="rh"><span class="rn">${esc(room.name)}</span><span class="liveopen" data-open-room="${esc(room.room_id)}">${this._openIcon(room)}</span>${pill}</div>
        <div class="rt">${s.now == null ? "–" : esc(this._fmtNumber(s.now, 1))}<small> °C</small></div>
        <div class="rg">${esc(goalLine)}</div>`;
    }
    const deg = (v) => (v == null ? "–" : `${this._fmtNumber(v, 1)} °C`);
    // the letters A-D of the ventilation classes help in the editor, not on a tile
    const ventType = room.ventilation_type && room.ventilation_type !== "unknown" ? String((VENT_TYPES[this._lang] || VENT_TYPES.en)[room.ventilation_type] || "").replace(/\s*\([A-D]\)$/, "") : null;
    const ventState = s.vent && !["unavailable", "unknown"].includes(s.vent.state)
      ? (s.vent.attributes?.percentage != null && s.vent.state === "on" ? `${s.vent.attributes.percentage} %` : this._hass.formatEntityState ? this._hass.formatEntityState(s.vent) : s.vent.state)
      : null;
    const t = this._roomTones(room, s);
    const icon = (ic, tone) => `<span class="sicon tone-${tone}"><ha-icon icon="${ic}"></ha-icon></span>`;
    const pill = (tone, text) => `<span class="pill tone-${tone}"><i></i>${esc(text)}</span>`;
    const tile = (tone, ic, label, value, extra = "") => `<div class="stat tone-${tone}"><div class="slabel">${icon(ic, tone)}<span>${esc(label)}</span></div><div class="svalue">${value}</div>${extra}</div>`;
    const goalSub = t.goal != null && s.target != null && Math.abs(t.goal - s.target) >= 0.05 ? `<div class="ssub">${esc(this._t("goalSub").replace("{t}", deg(t.goal)))}</div>` : "";
    return [
      tile(t.temp.tone, "mdi:thermometer", this._t("current"), esc(deg(s.now)), t.temp.text ? pill(t.temp.tone, t.temp.text) : ""),
      tile("info", "mdi:target", this._t("target"), s.off ? esc(this._t("off")) : esc(deg(s.target)), goalSub),
      tile(t.heat.tone, t.heat.icon, this._t("heatLabel"), s.pct != null ? `${esc(this._fmtNumber(s.pct, 0))} %` : esc(t.heat.text),
        `${pill(t.heat.tone, t.heat.text)}`),
      s.rh != null ? tile(t.hum.tone, "mdi:water-percent", this._t("humidity"), `${esc(this._fmtNumber(s.rh, 0))} %`,
        `${pill(t.hum.tone, t.hum.text)}${s.now != null ? `<div class="ssub">${esc(this._t("dewPoint"))} ${esc(this._fmtNumber(this._dew(s.now, s.rh), 1))} °C</div>` : ""}`) : "",
      ventType || ventState ? tile("info", "mdi:fan", this._t("ventilation"), `<span class="svtext">${esc(ventType || ventState)}</span>`,
        ventType && ventState ? `<div class="ssub">${esc(this._t("ventLevel"))}: ${esc(ventState)}</div>` : "") : "",
    ].join("");
  }

  /** Calm status per tile: a tone (good / warn / bad / info / muted) and one word. */
  _roomTones(room, s) {
    const ctl = this._data?.entries?.[0]?.control?.rooms?.[room.room_id];
    const goal = ctl?.decision?.setpoint ?? s.target;
    const dev = s.now != null && goal != null && !s.off ? s.now - goal : null;
    let temp = { tone: "muted", text: "" };
    if (ctl?.room_mode === "monitor" && ctl.safety_limit != null && s.now != null) {
      // Bewaken: the limit is a floor, not a goal. Above it is fine, however far.
      const below = ctl.safety_limit - s.now;
      if (below <= 0.5) temp = { tone: "good", text: this._t("tAboveLimit") };
      else temp = below <= 1.5 ? { tone: "warn", text: this._t("tBelowLimit") } : { tone: "bad", text: this._t("tBelowLimit") };
    } else if (ctl?.room_mode === "off") {
      temp = { tone: "muted", text: "" };
    } else if (dev != null) {
      if (Math.abs(dev) <= 0.5) temp = { tone: "good", text: this._t("tOk") };
      else if (dev < 0 && s.heating) temp = { tone: "warn", text: this._t("tWarming") };
      else if (dev < 0) temp = dev >= -1.5 ? { tone: "warn", text: this._t("tBitCold") } : { tone: "bad", text: this._t("tCold") };
      else if (!s.heating) temp = { tone: "info", text: this._t("tCooling") }; // after comfort time: cooling to the lower target
      else temp = dev <= 1.5 ? { tone: "warn", text: this._t("tBitWarm") } : { tone: "bad", text: this._t("tWarm") };
    }
    const w = this._statusWord(room, s);
    const heat = {
      heat: { tone: "bad", text: this._t("stHeat"), icon: "mdi:radiator" },
      hold: { tone: "warn", text: this._t("stHold"), icon: "mdi:radiator" },
      off: { tone: "muted", text: this._t("stOff"), icon: "mdi:radiator-off" },
    }[w.cls] || { tone: s.heating === false ? "good" : "muted", text: s.heating === false ? this._t("stIdle") : "–", icon: "mdi:radiator-disabled" };
    let hum = { tone: "muted", text: "" };
    if (s.rh != null) {
      if (s.rh < 30) hum = { tone: "bad", text: this._t("hTooDry") };
      else if (s.rh < 40) hum = { tone: "warn", text: this._t("hDry") };
      else if (s.rh <= 60) hum = { tone: "good", text: this._t("hHealthy") };
      else if (s.rh <= 70) hum = { tone: "warn", text: this._t("hHumid") };
      else hum = { tone: "bad", text: this._t("hTooHumid") };
    }
    return { goal, temp, heat, hum };
  }

  _updateLive() {
    if (!this.shadowRoot || !this._data) return;
    const entry = this._data.entries?.[0];
    if (!entry) return;
    this.shadowRoot.querySelectorAll("[data-open-room]").forEach((el) => {
      const room = entry.rooms.find((r) => r.room_id === el.dataset.openRoom);
      const html = room ? this._openIcon(room) : "";
      if (el._last !== html) { el.innerHTML = html; el._last = html; }
    });
    for (const room of entry.rooms) {
      const el = this.shadowRoot.getElementById(`live-${room.room_id}`);
      if (el) {
        const html = this._liveHtml(room, el.dataset.compact === "1");
        if (el._last !== html) {
          el.innerHTML = html;
          el._last = html;
        }
      }
    }
  }

  _roomCard(room, currency) {
    const p = room.profile;
    const s = this._roomState(room);
    const c = this._data?.entries?.[0]?.control?.rooms?.[room.room_id];
    const mode = this._data?.entries?.[0]?.control?.mode;
    const issues = p ? p.issues.filter((i) => i.severity !== "info") : [];
    const plan = c ? this._planLine(c, mode) : "";
    const h = this._roomTones(room, s).heat;
    // four learned facts as tiles
    const facts = ["recovery_minutes_per_degree", "cooling_rate", "heating_hours_per_day", "setpoint_deviation"].map((k) => {
      const v = p?.values?.[k];
      const txt = v && v.confidence !== "insufficient" ? this._fmtValue(k, v, currency) : null;
      const label = (METRICS[this._lang]?.[k] || METRICS.en[k] || [k])[0];
      return `<div class="rfact"><div class="olabel">${esc(label)}</div><div class="rfv">${txt == null ? "–" : esc(txt)}</div>${txt == null ? `<div class="osub">${esc(this._t("rmLearning"))}</div>` : ""}</div>`;
    }).join("");
    const ca = p?.comfort_advice;
    const comfort = room.comfort_text ? `<div class="ovcard">${this._oinfo(this._t("comfortAdvice"))}
        ${ca && ca.status === "learning"
          ? `<div class="rprog"><i style="width:${Math.min(100, (ca.days / (ca.days_needed || 90)) * 100)}%"></i></div><div class="osub">${esc(this._t("rmComfortProgress").replace("{d}", ca.days).replace("{n}", ca.days_needed || 90).replace("{l}", Math.max(0, (ca.days_needed || 90) - ca.days)))}</div>`
          : `<p class="rctext">${esc(room.comfort_text)}</p>`}</div>` : "";
    return `
      <details class="room card ovcard" data-room="${esc(room.room_id)}" open>
        <summary class="rhead">
          <div class="rtitle">
            <span class="rname">${esc(room.name)}</span>
            ${h.text && h.text !== "–" ? `<span class="pill tone-${h.tone}"><i></i>${esc(h.text)}</span>` : ""}
            <span class="liveopen" data-open-room="${esc(room.room_id)}">${this._openIcon(room)}</span>
          </div>
          ${plan ? `<div class="osub">${esc(plan)}</div>` : ""}
          <div class="live" id="live-${esc(room.room_id)}">${this._liveHtml(room)}</div>
        </summary>
      </details>
      <div class="rgrid">
        <div class="ovcard rg-chart">${this._oinfo(this._t("rmToday"), `<p>${esc(this._t("chartHint"))}</p>`)}<div class="chartbox" id="chart-${esc(room.room_id)}">${this._chartHtml(room)}</div></div>
        <div class="rg-side">
          <div class="ovcard">${this._oinfo(this._t("rmLearned"))}<div class="rfacts">${facts}</div></div>
          ${comfort}
          ${room.recommendations.map((r) => this._adviceCard(r, currency)).join("")}
        </div>
      </div>
      <details class="ovcard rall"><summary class="olabel">${esc(this._t("rmAll"))}</summary>
        <div class="tabtools"><label class="tgl"><input type="checkbox" class="showall" ${this._showAll ? "checked" : ""}><span>${esc(this._t("showAll"))}</span></label></div>
        ${p ? this._groupedMetrics(p, currency) : `<p class="muted">${esc(this._t("noAnalysis"))}</p>`}
        ${p ? `<div class="metric static"><span class="mlabel">${esc(this._t("roomQuality"))}</span><span class="mvalue">${esc(this._fmtNumber(p.data_quality, 0))} %</span></div>` : ""}
        ${issues.length ? `<h4>${esc(this._t("dataQuality"))}</h4>${this._issueList(issues)}` : ""}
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
    if (!svgBox) return; // no chart drawn (no data yet): nothing to bind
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

  _money(v, currency, digits = 2) {
    if (v == null) return "–";
    return new Intl.NumberFormat(this._lang, { style: "currency", currency: currency || "EUR", minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
  }

  _reasonLine(r, entry) {
    const t = (k) => this._t("why_" + k);
    if (r.code === "finding") {
      const rec = (entry.recommendations || []).find((x) => x.code === r.finding && (x.room || null) === (r.room || null));
      return `${r.room ? r.room + ": " : ""}${rec ? rec.title : r.finding}`;
    }
    const num = (v, d = 1) => (v == null ? "–" : this._fmtNumber(v, d));
    if (r.code === "use_physics" || r.code === "use_own_history" || r.code === "use_reference") {
      const key = r.pct > 2 ? "_more" : r.pct < -2 ? "_less" : "_same";
      let line = t(r.code + key).replace("{pct}", Math.abs(r.pct)).replace("{week}", num(r.week, 2)).replace("{expected}", num(r.expected, 2));
      if (r.low_pct != null && r.high_pct != null && (r.low_pct !== r.high_pct || r.tolerance_pct)) {
        line += " " + t("use_band").replace("{lo}", r.low_pct).replace("{hi}", r.high_pct).replace("{tol}", r.tolerance_pct ?? "–");
      }
      if (r.status && r.status !== "validated") line += " " + t("use_provisional");
      return line;
    }
    if (r.code === "comfort" && r.cold_pct != null) return t("comfort_cold").replace("{dev}", num(r.dev, 1)).replace("{cold}", r.cold_pct);
    if (r.code === "learning") return t("learning").replace("{parts}", (r.parts || []).map((p) => this._t("part_" + p)).join(", "));
    return t(r.code).replace("{n}", r.n ?? "").replace("{pct}", r.pct ?? "")
      .replace("{hours}", num(r.hours)).replace("{heat}", num(r.heat_hours)).replace("{dev}", num(r.dev, 1)).replace("{cold}", r.cold_pct ?? "–").replace("{starts}", r.starts ?? "–").replace("{median}", num(r.median, 1))
      .replace("{dhours}", r.demand_hours ?? "–").replace("{method}", r.method ? this._t("method_" + r.method) : "");
  }

  /** "How is this calculated?": inputs, formula, reference, band and model status per part (audit). */
  _howCalc(entry, reasons) {
    const num = (v, d = 2) => (v == null ? "–" : this._fmtNumber(v, d));
    const lim = entry.result?.values?.heating_limit;
    const det = entry.result?.heating_limit_details || {};
    const rows = [];
    const use = reasons.find((r) => String(r.code).startsWith("use_"));
    if (use) {
      rows.push(this._t("how_use_" + use.code.slice(4)).replace("{week}", num(use.week)).replace("{expected}", num(use.expected))
        .replace("{base}", num(use.base, 1)).replace("{tol}", use.tolerance_pct ?? "–")
        .replace("{lo}", use.low_pct ?? "–").replace("{hi}", use.high_pct ?? "–"));
      rows.push(this._t("how_status").replace("{s}", this._t("status_" + (use.status || "validated"))));
    }
    if (lim?.value != null) {
      rows.push(this._t("how_limit").replace("{t}", num(lim.value, 1)).replace("{lo}", num(lim.low, 1)).replace("{hi}", num(lim.high, 1))
        .replace("{d}", lim.samples ?? "–").replace("{err}", num(det.validation_error_pct, 0)).replace("{cv}", num(det.validation_cv_rmse_pct, 0))
        .replace("{nmbe}", num(det.validation_nmbe_pct, 0)).replace("{s}", this._t("status_" + (det.status || "provisional")))
        + (det.validation_extrapolates ? " " + this._t("how_extrapolates") : ""));
    }
    if (reasons.some((r) => r.code === "waste")) rows.push(this._t("how_waste"));
    if (reasons.some((r) => r.code === "comfort")) rows.push(this._t("how_comfort"));
    if (reasons.some((r) => r.code === "installation")) rows.push(this._t("how_installation"));
    if (!rows.length) return "";
    return `<details class="hhow"><summary>${esc(this._t("howCalc"))}</summary><ul>${rows.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>`;
  }

  _hero(entry, currency) {
    const a = entry.assessment || {};
    const verdict = a.verdict || "unknown";
    const score = a.score;
    const reasons = a.reasons || [];
    const cov = a.coverage || {};
    const covParts = cov.parts && verdict !== "summer" ? `<h4>${esc(this._t("covTitle"))}</h4><ul class="covlist">${cov.parts.map((p) => p.available
      ? `<li class="pos"><ha-icon icon="mdi:check-circle-outline"></ha-icon><span><b>${esc(this._t("part_" + p.part))}</b> (${p.weight}%) · ${esc(this._t("covMeasured"))}${p.quality != null ? " · " + esc(this._t("covQuality").replace("{q}", Math.round(p.quality * 100))) : ""}</span></li>`
      : `<li><ha-icon icon="mdi:help-circle-outline"></ha-icon><span><b>${esc(this._t("part_" + p.part))}</b> (${p.weight}%) · ${esc(this._t("covMissing"))}: ${esc(this._t("miss_" + p.reason))}. ${esc(this._t("need_" + p.reason))}</span></li>`).join("")}</ul><p class="muted">${esc(this._t("covHelp"))}</p>` : "";
    const neg = reasons.filter((r) => r.sign < 0);
    const pos = reasons.filter((r) => r.sign > 0);
    const sub = verdict === "learning" || verdict === "insufficient" ? this._t("verdictSub_" + verdict) : neg.length ? this._reasonLine(neg[0], entry) : pos.length ? this._reasonLine(pos[0], entry) : this._t("verdictSub_" + verdict);
    const ring = score == null
      ? `<div class="ring ${verdict}"><ha-icon icon="${verdict === "summer" ? "mdi:weather-sunny" : "mdi:help-circle-outline"}"></ha-icon></div>`
      : `<div class="ring ${verdict}"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.9" class="trk"/><circle cx="18" cy="18" r="15.9" class="val" stroke-dasharray="${score} 100"/></svg><span>${score}</span></div>`;
    const list = reasons.filter((r) => r.code !== "summer" && r.code !== "no_rooms").slice(0, 5)
      .map((r) => `<li class="${r.sign < 0 ? "neg" : r.sign > 0 ? "pos" : ""}"><ha-icon icon="${r.sign < 0 ? "mdi:alert-circle-outline" : r.sign > 0 ? "mdi:check-circle-outline" : "mdi:minus-circle-outline"}"></ha-icon><span>${esc(this._reasonLine(r, entry))}${r.hidden ? ` <span class="muted">(${esc(this._t("hiddenWord"))})</span>` : ""}</span>${r.points ? `<em>−${r.points}</em>` : score == null && r.part_score != null ? `<em>${esc(this._t("partScore").replace("{n}", r.part_score))}</em>` : ""}</li>`).join("");
    return this._scoreCard(entry, verdict, ring, cov, sub, list, covParts, reasons);
  }

  /** Small status labels above the overview: season, control, hot water, batteries, data. */
  _statusChips(entry) {
    const a = entry.assessment || {};
    const out = entry.result?.values?.outdoor_now;
    const quality = entry.result?.data_quality;
    return [
      `<span class="hchip" data-tab="control"><ha-icon icon="${a.season === "summer" ? "mdi:weather-sunny" : "mdi:snowflake"}"></ha-icon>${esc(this._t("seasonNow_" + (a.season || "heating")))}${out?.value != null ? ` · ${esc(this._fmtNumber(out.value, 1))} °C` : ""}</span>`,
      entry.control ? `<span class="hchip" data-tab="control"><ha-icon icon="mdi:thermostat-auto"></ha-icon>${esc(this._t("control"))}: ${esc(this._t("mode_" + entry.control.mode))}${entry.control.away ? " · " + esc(this._t("awayNow")) : ""}</span>` : "",
      (() => {
        const w = entry.control?.dhw;
        if (!w || !w.state || w.state === "unavailable") return "";
        const on = w.state !== "off";
        let why = "";
        if (on && w.room_need?.length) why = " · " + this._t("dhwChipFor").replace("{r}", w.room_need.join(", "));
        else if (!on && w.in_window) why = " · " + this._t("dhwChipNight");
        else if (!on && w.away) why = " · " + this._t("dhwChipAway");
        else if (!on && w.idle) why = " · " + this._t("dhwChipIdle");
        return `<span class="hchip${on ? "" : " warn"}" data-tab="settings"><ha-icon icon="${on ? "mdi:water-boiler" : "mdi:water-boiler-off"}"></ha-icon>${esc(this._t(on ? "dhwChipOn" : "dhwChipOff"))}${esc(why)}</span>`;
      })(),
      (() => { const n = entry.rooms.reduce((a, r) => a + (r.batteries || []).filter((b) => b.low).length, 0); return n ? `<span class="hchip warn" data-tab="control"><ha-icon icon="mdi:battery-alert-variant-outline"></ha-icon>${esc(this._t("batChip").replace("{n}", n))}</span>` : ""; })(),
      quality != null && quality < 70 ? `<span class="hchip warn" data-tab="details"><ha-icon icon="mdi:database-alert-outline"></ha-icon>${esc(this._t("dataShaky"))}</span>` : "",
    ].join("");
  }

  _scoreCard(entry, verdict, ring, cov, sub, list, covParts, reasons) {
    return `
      <div class="hero compact ${verdict}">
        <div class="htop">
          ${ring}
          <div class="htext">
            <div class="hverdict">${esc(this._t("verdict_" + verdict))}</div>
            ${cov.coverage != null && verdict !== "summer" ? `<div class="hcov">${esc(this._t("covLine").replace("{c}", cov.coverage).replace("{r}", this._t("rel_" + cov.reliability_cls)))} · ${esc(this._t("cov_" + cov.cls))}</div>` : ""}
            <div class="hsub">${esc(sub)}</div>
          </div>
        </div>
        ${list || covParts ? `<details class="hwhy"><summary>${esc(this._t("whyScore"))}</summary><ul>${list}</ul>${covParts}<p class="muted">${esc(this._t("scoreHelp"))}</p>${this._howCalc(entry, reasons)}</details>` : ""}
      </div>`;
  }

  _kpis(entry, currency) {
    const v = entry.result?.values || {};
    const hc = entry.result?.heat_cost_now || {};
    const summer = entry.assessment?.season === "summer";
    const tile = (icon, label, value, sub, cls = "") => `<div class="kpi ${cls}"><div class="klabel"><ha-icon icon="${icon}"></ha-icon>${esc(label)}</div><div class="kvalue">${value}</div>${sub ? `<div class="ksub">${sub}</div>` : ""}</div>`;
    const tiles = [];
    if (hc.per_hour != null && !summer) {
      tiles.push(tile("mdi:home-thermometer-outline", this._t("kpiCostNow"), `${esc(this._money(hc.per_hour, currency))}<small> / ${esc(this._t("hourShort"))}</small>`,
        esc(this._t("kpiCostNowSub").replace("{day}", this._money(hc.per_day, currency)))));
      tiles.push(tile("mdi:thermometer-minus", this._t("kpiDegree"), `${esc(this._money(hc.per_degree_month, currency, 0))}<small> / ${esc(this._t("monthShort"))}</small>`, esc(this._t("kpiDegreeSub"))));
    }
    const uw = entry.result?.use_week;
    if (uw && uw.status === "ok") tiles.push(this._useWeekTile(uw));
    const w = v.gas_per_dd_week;
    const b = v.gas_per_dd_baseline;
    if ((!uw || uw.status === "no_model") && w && w.value != null) {
      let main = esc(this._t("kpiUseNoBaseShort"));
      let cls = "";
      if (b && b.value) {
        const pct = Math.round(((w.value - b.value) / b.value) * 100);
        cls = pct >= 15 ? "bad" : pct <= -5 ? "good" : "";
        main = Math.abs(pct) < 5
          ? esc(this._t("kpiUseSame"))
          : esc((pct > 0 ? this._t("kpiUseMore") : this._t("kpiUseLess")).replace("{pct}", Math.abs(pct)));
      }
      const explain = this._t("kpiUseExplain")
        .replace("{week}", this._fmtNumber(w.value, 2))
        .replace("{base}", b && b.value ? this._fmtNumber(b.value, 2) : "–")
        .replace("{limit}", entry.result?.values?.heating_limit?.value != null ? this._fmtNumber(entry.result.values.heating_limit.value, 1) : "18");
      tiles.push(`<details class="kpi ${cls} kpiwide"><summary><div class="klabel"><ha-icon icon="mdi:fire"></ha-icon>${esc(this._t("kpiUse"))}</div><div class="kvalue">${main}</div><div class="ksub">${esc(this._t("kpiUseSub"))} <span class="kmore">${esc(this._t("whatMeans"))}</span></div></summary><p class="kexplain">${esc(explain)}</p><p class="kexplain muted">${esc(this._t("uwRough"))}</p></details>`);
    }
    const bt = this._boilerKpi();
    if (bt) tiles.push(bt);
    if (this._known(v.heating_cost_month)) {
      tiles.push(tile("mdi:cash", this._t("kpiMonth"), esc(this._money(v.heating_cost_month.value, currency)),
        this._known(v.heating_cost_today) ? esc(this._t("kpiToday").replace("{v}", this._money(v.heating_cost_today.value, currency))) : ""));
    }
    if (this._known(v.measured_savings_percent)) {
      tiles.push(tile("mdi:trending-down", this._t("kpiSaved"), `${esc(this._fmtNumber(v.measured_savings_percent.value, 0))} %`, this._known(v.measured_savings_cost) ? esc(this._money(v.measured_savings_cost.value, currency)) : "", "good"));
    }
    return tiles.length ? `<div class="kpis">${tiles.join("")}</div>` : "";
  }

  /** Overview tile: what the boiler does now, flow/return, starts and short-cycling at a glance. */
  _boilerKpi() {
    const r = this._boiler;
    this._loadBoiler(); // at most once a minute
    if (!r || r.error || (!r.boiler?.power_entity && !r.boiler?.burner_entity && r.flow == null)) return "";
    const a = r.analysis;
    const state = r.burner_now === true ? ["bad", this._t("bNowBurn")] : r.now ? ["info", r.burner_now === false ? this._t("bNowPump") : this._t("bOn")] : ["muted", this._t("bNowIdle")];
    const deg = (v) => `${this._fmtNumber(v, 0)} °C`;
    const subs = [];
    if (r.power_now != null) subs.push(`${this._fmtNumber(r.power_now, 0)} W`);
    const flowLine = r.flow != null || r.return != null
      ? `<div class="ksub kflow">${esc(this._t("kBoilerFlow").replace("{f}", r.flow != null ? deg(r.flow) : "–").replace("{r}", r.return != null ? deg(r.return) : "–"))}</div>`
      : `<div class="ksub kflow muted">${esc(this._t("kBoilerNoFlow"))}</div>`;
    const est = a?.starts?.confirmed ?? a?.starts?.estimated;
    if (est != null) subs.push(this._t("kBoilerStarts").replace("{n}", est));
    const cy = a?.cycling?.status;
    const ctone = { ok: "good", suspected: "warn", repeated: "bad" }[cy] || "muted";
    const pills = cy && cy !== "not_applicable" ? `<span class="pill tone-${ctone}"><i></i>${esc(this._t("bCycle"))}: ${esc(this._t("cycShort_" + cy))}</span>` : "";
    return `<div class="kpi kboiler" data-tab="boiler" title="${esc(this._t("kBoilerOpen"))}">
      <div class="klabel"><ha-icon icon="mdi:water-boiler"></ha-icon>${esc(this._t("kBoiler"))}</div>
      <div class="kvalue"><i class="vdot tone-${state[0]}"></i>${esc(state[1])}</div>
      ${subs.length ? `<div class="ksub">${esc(subs.join(" · "))}</div>` : ""}${flowLine}${pills}</div>`;
  }

  _reassure(entry, currency) {
    const hc = entry.result?.heat_cost_now || {};
    const v = entry.result?.values || {};
    if (entry.assessment?.season === "summer") return "";
    const parts = [];
    if (hc.per_hour != null) {
      parts.push(this._t("reassure1").replace("{hour}", this._money(hc.per_hour, currency)).replace("{evening}", this._money(hc.per_hour * 5, currency)));
    }
    parts.push(this._t("reassure2"));
    if (this._known(v.annual_heating_gas)) {
      parts.push(this._t("reassure3").replace("{m3}", this._fmtNumber(v.annual_heating_gas.value, 0)).replace("{ref}", this._fmtNumber(entry.result?.benchmark?.cbs_m3 || entry.assessment?.reference_household_gas || 1100, 0)));
    }
    return `<details class="card fold reassure"><summary><span class="sicon tone-info"><ha-icon icon="mdi:lightbulb-on-outline"></ha-icon></span><span class="ftitle">${esc(this._t("reassureTitle"))}</span></summary><div class="fbody">${parts.map((t) => `<p>${esc(t)}</p>`).join("")}</div></details>`;
  }

  _todoList(entry, currency) {
    const recs = entry.recommendations || [];
    const open = recs.filter((r) => !r.dismissed);
    const hidden = recs.filter((r) => r.dismissed);
    const show = this._showHidden ? recs : open;
    const kindIcon = { energy: "mdi:lightning-bolt", health: "mdi:water-alert-outline", comfort: "mdi:sofa-outline", data: "mdi:database-alert-outline", info: "mdi:information-outline" };
    const items = show.map((r) => `
      <details class="todo ${r.kind} ${r.dismissed ? "hidden" : ""}">
        <summary>
          <ha-icon icon="${kindIcon[r.kind] || "mdi:information-outline"}"></ha-icon>
          <span class="ttitle">${r.room ? `<span class="troom">${esc(r.room)}</span>` : ""}${esc(r.title)}</span>
          <span class="tkind">${esc(this._t("kind_" + r.kind))}</span>
        </summary>
        <div class="tbody">
          <p>${esc(r.problem)}</p>
          <p><b>${esc(this._t("whatToDo"))}</b> ${esc(r.suggestion)}</p>
          ${r.requires_installer ? `<p class="muted">${esc(this._t("installerNote"))}</p>` : ""}
          <div class="sactions">
            ${r.dismissed
              ? `<button class="zbtn" data-dismiss="${esc(r.key)}" data-days="0">${esc(this._t("showAgain"))}</button>`
              : `<button class="zbtn" data-dismiss="${esc(r.key)}" data-days="7">${esc(this._t("snoozeWeek"))}</button><button class="zbtn" data-dismiss="${esc(r.key)}" data-forever="1">${esc(this._t("hideForever"))}</button>`}
          </div>
        </div>
      </details>`).join("");
    return `
      <div class="sechead"><h2>${esc(this._t("todoTitle"))}${open.length ? ` <span class="count">${open.length}</span>` : ""}</h2>
        ${hidden.length ? `<button class="linkbtn" data-toggle-hidden="1">${esc((this._showHidden ? this._t("hideHidden") : this._t("showHidden")).replace("{n}", hidden.length))}</button>` : ""}</div>
      <div class="card todos">${items || `<p class="muted">${esc(this._t("todoEmpty"))}</p>`}</div>`;
  }

  _overviewTab(entry, currency) {
    const rooms = entry.rooms.map((r) => `
      <div class="ovroom" data-room-link="${esc(r.room_id)}"><div id="live-${esc(r.room_id)}" data-compact="1">${this._liveHtml(r, true)}</div></div>`).join("");
    const cell = (cls, html) => (html ? `<div class="${cls}">${html}</div>` : "");
    return `
      <div class="ovstatus">${this._statusChips(entry)}</div>
      <div class="ovgrid">
        ${cell("ov-hero", this._weekCard(entry))}
        ${cell("ov-where", this._whereCard(entry))}
        ${cell("ov-tiles", this._ovTiles(entry, currency))}
        ${cell("ov-bench", this._benchCard(entry))}
        ${cell("ov-rooms", rooms ? `<div class="ovsec">${esc(this._t("ovRooms"))}</div><div class="ovrooms" style="margin-top:10px">${rooms}</div>` : `<div class="ovcard"><p class="muted">${esc(this._t("noRooms"))}</p></div>`)}
        ${cell("ov-score", this._hero(entry, currency))}
      </div>
      ${this._todoList(entry, currency)}`;
  }

  /** A card label with an (i) that opens the explanation. */
  _oinfo(label, explainHtml) {
    if (!explainHtml) return `<div class="oinfo"><div class="olabel">${esc(label)}</div></div>`;
    return `<details class="oinfo"><summary><span class="olabel">${esc(label)}</span><span class="ibtn">i</span></summary><div class="oexplain">${explainHtml}</div></details>`;
  }

  /** Hero: this week's gas against the home's own model, as a chart per day. */
  _weekCard(entry) {
    const uw = entry.result?.use_week;
    if (!uw || uw.status === "not_gas") return "";
    if (uw.status !== "ok") return `<div class="ovcard">${this._oinfo(this._t("ovWeekLabel"))}<p class="muted">${esc(this._t("ovNoWeek"))}</p></div>`;
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const pct = uw.difference_pct;
    const tone = uw.within_margin || pct == null ? "mute" : pct >= 15 ? "bad" : pct <= -5 ? "good" : "mute";
    const pill = uw.within_margin ? this._t("ovSpread") : pct == null || Math.abs(pct) < 5 ? this._t("ovSame") : this._t(pct > 0 ? "ovMore" : "ovLess");
    const rows = uw.rows || [];
    const top = Math.max(1, ...rows.map((r) => Math.max(r.gas, r.expected)));
    const step = [0.5, 1, 2, 3, 5, 10, 20].find((x) => top / x <= 3.5) || 50;
    const max = top * 1.12;
    const day = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { weekday: "short" });
    const before = (iso) => uw.method === "before_control" && uw.model_until && iso <= uw.model_until;
    const grid = [];
    for (let v = step; v < max; v += step) grid.push(`<span style="bottom:${(v / max) * 100}%">${esc(n(v, step < 1 ? 1 : 0))} m³</span>`);
    const cols = rows.map((r) => `<div class="wcol" title="${esc(this._t("uwDay").replace("{day}", day(r.day)).replace("{g}", n(r.gas)).replace("{e}", n(r.expected)).replace("{o}", n(r.outdoor)))}">
        <div class="wbar ${before(r.day) ? "before" : ""}" style="height:${(r.gas / max) * 100}%"></div>
        <div class="wexp" style="bottom:${(r.expected / max) * 100}%"></div><span class="wday">${esc(day(r.day))}</span></div>`).join("");
    const anyBefore = rows.some((r) => before(r.day));
    const legend = `<div class="olegend">${anyBefore ? `<span><b style="background:rgba(127,127,127,.32)"></b>${esc(this._t("ovNoCtl"))}</span><span><b style="background:#f57c00"></b>${esc(this._t("ovCtl"))}</span>` : ""}<span><b style="background:var(--primary-text-color);height:3px;width:12px"></b>${esc(this._t("ovExp"))}</span></div>`;
    const big = pct == null ? "–" : `${pct > 0 ? "+" : ""}${pct}%`;
    const dshort = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { day: "numeric", month: "short" });
    const label = this._t("ovWeekLabel").replace("{from}", dshort(uw.week_from)).replace("{until}", dshort(uw.week_until));
    return `<div class="ovcard">
      ${this._oinfo(label, this._weekExplain(uw))}
      <div class="obigrow"><div class="obig ${tone === "bad" ? "tone-txt-bad" : tone === "good" ? "tone-txt-good" : ""}">${esc(big)}</div>
        <div class="osub">${esc(this._t("ovUsed").replace("{m}", n(uw.measured_m3)))}<br>${esc(this._t("ovExpected").replace("{e}", n(uw.expected_m3)))}</div>
        <span class="opill ${tone}">${esc(pill)}</span></div>
      <div class="wchart"><div class="wgrid">${grid.join("")}</div>${cols}</div>
      ${legend}
      <p class="osub">${esc(this._t("ovRolling"))} ${esc(this._reliability(uw))}</p>
      ${this._houseChanges(uw)}
      ${this._dayList(uw)}
      ${this._sinceBlock(entry)}
    </div>`;
  }

  /** Model reliability for a comparison: error on unseen days, band, extrapolation. */
  _reliability(c) {
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const pct = c.margin_pct == null ? "–" : c.margin_pct;
    let t = (c.model_error_pct != null ? this._t("ovReliab").replace("{e}", n(c.model_error_pct, 1)) : this._t("ovReliabFit"))
      .replace("{mg}", n(c.margin_m3)).replace("{mp}", pct);
    const ex = c.extrapolated_days || [];
    if (ex.length && c.model_outdoor_min != null) t += " " + this._t("ovExtrap").replace("{n}", ex.length).replace("{t}", n(c.model_outdoor_min));
    return t;
  }

  _houseChanges(c) {
    const ch = c.house_changes || [];
    if (!ch.length) return "";
    const d = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { day: "numeric", month: "long" });
    return ch.map((x) => `<p class="osub tone-txt-bad">${esc(this._t(x.kind === "dhw_off" ? "ovHouse_dhw_off" : "ovHouse_other").replace("{d}", d(x.date)))}</p>`).join("");
  }

  /** The days of a comparison, the one with the largest difference in bold. */
  _dayList(c) {
    const rows = c.rows || [];
    if (!rows.length) return "";
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const day = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { weekday: "short", day: "numeric", month: "short" });
    const li = rows.map((r) => {
      const diff = r.difference ?? r.gas - r.expected;
      const t = this._t("ovDayRow").replace("{day}", day(r.day)).replace("{g}", n(r.gas)).replace("{e}", n(r.expected))
        .replace("{d}", `${diff > 0 ? "+" : diff < 0 ? "−" : ""}${n(Math.abs(diff))} m³`).replace("{o}", n(r.outdoor));
      return `<li class="${r.day === c.largest_day ? "largest" : ""}">${r.day === c.largest_day ? `<b>${esc(t)}</b>` : esc(t)}</li>`;
    }).join("");
    return `<details class="odays"><summary class="osub">${esc(this._t("ovDays"))}</summary><ul class="uwdays">${li}</ul></details>`;
  }

  /** Gas since the last change (compare_from) against the same model. */
  _sinceBlock(entry) {
    const s = entry.result?.use_since;
    if (!s || s.status === "not_gas" || s.status === "no_model") return "";
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const d = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { day: "numeric", month: "short" });
    if (s.status === "no_start") return `<div class="osince"><p class="osub">${esc(this._t("ovSinceNoStart"))}</p></div>`;
    if (s.status !== "ok") return `<div class="osince"><p class="osub">${esc(this._t("ovSinceNoDays").replace("{start}", d(s.start)))}</p></div>`;
    const pct = s.difference_pct;
    const tone = s.within_margin || pct == null ? "mute" : pct >= 15 ? "bad" : pct <= -5 ? "good" : "mute";
    const pill = s.within_margin ? this._t("ovSpread") : pct == null || Math.abs(pct) < 5 ? this._t("ovSame") : this._t(pct > 0 ? "ovMore" : "ovLess");
    const big = pct == null ? "–" : `${pct > 0 ? "+" : ""}${pct}%`;
    return `<div class="osince">
      <div class="olabel">${esc(this._t("ovSinceLabel").replace("{start}", d(s.start)).replace("{until}", d(s.until)))}</div>
      <div class="obigrow"><div class="obig ${tone === "bad" ? "tone-txt-bad" : tone === "good" ? "tone-txt-good" : ""}">${esc(big)}</div>
        <div class="osub">${esc(this._t("ovUsed").replace("{m}", n(s.measured_m3)))}<br>${esc(this._t("ovExpected").replace("{e}", n(s.expected_m3)))}</div>
        <span class="opill ${tone}">${esc(pill)}</span></div>
      <p class="osub">${esc(this._t("ovSinceSub").replace("{start}", d(s.start)))} ${esc(this._reliability(s))}</p>
      ${s.overlaps_model ? `<p class="osub">${esc(this._t("ovSinceOverlap"))}</p>` : ""}
      ${this._houseChanges(s)}
      ${this._dayList(s)}
    </div>`;
  }

  _weekExplain(uw) {
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const day = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { weekday: "short", day: "numeric", month: "short" });
    const m = uw.model || {};
    const text = this._t("uwExplain")
      .replace("{from}", day(uw.week_from)).replace("{until}", day(uw.week_until))
      .replace("{m}", n(uw.measured_m3)).replace("{e}", n(uw.expected_m3))
      .replace("{f}", n(uw.expected_fixed_m3)).replace("{h}", n(uw.expected_heating_m3))
      .replace("{d}", (uw.difference_m3 > 0 ? "+" : "") + n(uw.difference_m3)).replace("{mg}", n(uw.margin_m3))
      .replace("{mfrom}", uw.model_from ? day(uw.model_from) : "–").replace("{muntil}", uw.model_until ? day(uw.model_until) : "–")
      .replace("{b}", n(m.base, 2)).replace("{s}", n(m.slope, 3)).replace("{l}", n(m.limit, 1));
    const rows = (uw.rows || []).map((r) => `<li>${esc(this._t("uwDay").replace("{day}", day(r.day)).replace("{g}", n(r.gas)).replace("{e}", n(r.expected)).replace("{o}", n(r.outdoor)))}</li>`).join("");
    return `<p>${esc(this._t("uwSub_" + (uw.method || "before_week")))}</p><p>${esc(text)}</p><ul>${rows}</ul>`;
  }

  /** Where this week's difference comes from, as bars around zero. */
  _whereCard(entry) {
    const df = entry.result?.difference;
    if (!df || df.status !== "ok") return "";
    const n = (x) => this._fmtNumber(x, 1);
    const items = df.items.filter((i) => i.gas_m3 != null).map((i) => ({ name: i.kind === "hot_water" ? this._t("ovHotWater") : i.name, v: i.gas_m3, kind: i.kind }));
    if (Math.abs(df.rest_m3) >= 0.05) items.push({ name: this._t("ovRest"), v: df.rest_m3, kind: "rest" });
    if (!items.length) return "";
    const maxPos = Math.max(0, ...items.map((i) => i.v));
    const maxNeg = Math.max(0, ...items.map((i) => -i.v));
    const span = maxPos + maxNeg || 1;
    const zero = (maxNeg / span) * 100;
    const bars = items.map((i) => {
      const w = (Math.abs(i.v) / span) * 100;
      const left = i.v >= 0 ? zero : zero - w;
      const color = i.v < 0 ? "var(--success-color, #2e9d5b)" : i.kind === "room" ? "#f57c00" : i.kind === "hot_water" ? "#f3a24c" : "rgba(127,127,127,.5)";
      return `<div class="dbar"><span class="dn">${esc(i.name)}</span><div class="dt"><i class="df" style="left:${left}%;width:${Math.max(w, 1.5)}%;background:${color}"></i></div><span class="dv ${i.v > 0 ? "tone-txt-bad" : "tone-txt-good"}">${i.v > 0 ? "+" : "−"}${esc(n(Math.abs(i.v)))}</span></div>`;
    }).join("");
    return `<div class="ovcard">${this._oinfo(this._t("ovWhere"), this._diffBreakdown())}${bars}<div class="osub" style="margin-top:6px">${esc(this._t("ovWhereFoot"))}</div></div>`;
  }

  /** Two tiles: boiler starts per degree day, and heating cost this month. */
  _ovTiles(entry, currency) {
    const v = entry.result?.values || {};
    const hc = entry.result?.heat_cost_now || {};
    const st = entry.result?.use_week?.starts;
    const tiles = [];
    if (st && st.status === "ok" && st.week_per_degree_day != null) {
      const p = st.difference_pct;
      const tone = p == null ? "mute" : p > 10 ? "bad" : p < -10 ? "good" : "mute";
      tiles.push(`<div class="ovcard">${this._oinfo(this._t("ovStarts"), this._startsLine(st))}
        <div class="omid">${esc(this._fmtNumber(st.week_per_degree_day, 1))}</div><div class="osub">${esc(this._t("ovPerDd"))}</div>
        ${st.before_per_degree_day != null ? `<span class="opill ${tone}">${p != null && p > 0 ? "↑" : p != null && p < 0 ? "↓" : ""} ${esc(this._t("ovWas").replace("{v}", this._fmtNumber(st.before_per_degree_day, 1)))}</span>` : ""}</div>`);
    } else if (st && st.status === "too_few_days") {
      tiles.push(`<div class="ovcard">${this._oinfo(this._t("ovStarts"), this._startsLine(st))}<div class="omid">–</div><div class="osub">${esc(this._t("ovFewDays"))}</div></div>`);
    } else {
      const bt = this._boilerKpi();
      if (bt) tiles.push(bt.replace('class="kpi kboiler"', 'class="ovcard kboiler"'));
    }
    if (this._known(v.heating_cost_month) && entry.assessment?.season !== "summer") {
      tiles.push(`<div class="ovcard">${this._oinfo(this._t("ovCost"))}
        <div class="omid">${esc(this._money(v.heating_cost_month.value, currency))}</div><div class="osub">${esc(this._t("ovCostSub"))}</div>
        ${hc.per_hour != null ? `<span class="opill mute">${esc(this._t("ovNow").replace("{v}", this._money(hc.per_hour, currency)))}</span>` : ""}
        ${hc.per_degree_month ? `<span class="opill good">${esc(this._t("ovDegree").replace("{v}", this._money(hc.per_degree_month, currency, 0)))}</span>` : ""}</div>`);
    }
    return tiles.length ? `<div class="ovtiles">${tiles.join("")}</div>` : "";
  }

  /** This home in a normal year next to similar households (CBS), as two bars. */
  _benchCard(entry) {
    const b = entry.result?.benchmark;
    if (!b || b.status === "not_gas") return "";
    const label = this._t("ovBench");
    if (b.status === "no_profile") return `<div class="ovcard">${this._oinfo(label)}<p class="muted">${esc(this._t("bmNoProfile"))}</p></div>`;
    if (b.status === "no_model") return `<div class="ovcard">${this._oinfo(label)}<p class="muted">${esc(this._t("bmNoModel"))}</p></div>`;
    const home = b.home_now_m3 ?? b.home_before_m3;
    const max = Math.max(home || 0, b.cbs_m3 || 0) * 1.06 || 1;
    const prof = (BM_PROFILES[this._lang] || BM_PROFILES.en)[b.profile] || b.profile;
    const bar = (name, val, color) => `<div class="bmrow"><span>${esc(name)}</span><b>${esc(this._fmtNumber(val, 0))} m³</b></div><div class="bmt"><i style="width:${(val / max) * 100}%;background:${color}"></i></div>`;
    const p = b.difference_pct ?? b.difference_before_pct;
    const pill = p == null ? "" : Math.abs(p) < 5 ? `<span class="opill mute">${esc(this._t("ovEqual"))}</span>`
      : p < 0 ? `<span class="opill good">${esc(this._t("ovBetter").replace("{p}", Math.abs(p)))}</span>` : `<span class="opill bad">${esc(this._t("ovWorse").replace("{p}", p))}</span>`;
    const unsure = b.validation_error_pct != null && b.validation_error_pct > 35;
    const explain = `<p>${esc(this._t("bmExplain").replace("{dd}", this._fmtNumber(b.normal_degree_days ?? 0, 0)))}</p>${unsure ? `<p>${esc(this._t("bmUncertain").replace("{v}", Math.round(b.validation_error_pct)))}</p>` : ""}<p class="muted">${esc(b.source || "")}</p>`;
    return `<div class="ovcard">${this._oinfo(label, explain)}
      ${home != null ? bar(this._t("ovHome"), home, "var(--success-color, #2e9d5b)") : ""}
      ${bar(prof, b.cbs_m3, "rgba(127,127,127,.45)")}
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">${pill}<span class="osub" style="margin-top:8px">CBS ${esc(b.cbs_year)}${unsure ? " · " + esc(this._t("ovUnsure")) : ""}</span></div></div>`;
  }

  _roomsTab(entry, currency) {
    if (!entry.rooms.length) return `<div class="card"><p class="muted">${esc(this._t("noRooms"))}</p></div>`;
    const sel = entry.rooms.find((r) => r.room_id === this._selRoom) || entry.rooms[0];
    this._selRoom = sel.room_id;
    this._openRooms = new Set([sel.room_id]); // the chart of the shown room is bound after rendering
    const chips = entry.rooms.map((r) => {
      const s = this._roomState(r);
      return `<button class="rselbtn ${r.room_id === sel.room_id ? "act" : ""}" data-room-select="${esc(r.room_id)}">${esc(r.name)}<span>${s.now == null ? "" : esc(this._fmtNumber(s.now, 1)) + "°"}</span></button>`;
    }).join("");
    return `<div class="rsel">${chips}</div>${this._roomCard(sel, currency)}`;
  }


  _rl(key) {
    return (ROOM_LABELS[this._lang] || ROOM_LABELS.en)[key] ?? ROOM_LABELS.en[key] ?? key;
  }

  _entSelect(attrs, f, current, placeholder, exclude = []) {
    const opts = this._entityOptions(f).filter(([v]) => !exclude.includes(v));
    if (current && !opts.some(([v]) => v === current)) opts.unshift([current, this._hass.states[current]?.attributes?.friendly_name || current]);
    return `<select class="ent" ${attrs}><option value="">${esc(placeholder)}</option>${opts.map(([v, n]) => `<option value="${esc(v)}" ${v === current ? "selected" : ""}>${esc(n)}</option>`).join("")}</select>`;
  }

  _entityOptions(f) {
    const out = [];
    for (const [id, st] of Object.entries(this._hass.states)) {
      const dom = id.split(".")[0];
      if (!f.domains.includes(dom)) continue;
      if (f.dc && !f.dc.includes(st.attributes?.device_class)) continue;
      out.push([id, st.attributes?.friendly_name || id]);
    }
    return out.sort((a, b) => a[1].localeCompare(b[1]));
  }

  async _openRoomEditor(roomId) {
    try {
      this._roomsCfg = await this._hass.callWS({ type: "heating_optimizer/rooms" });
    } catch (err) {
      this._error = err?.message || String(err);
      this._render();
      return;
    }
    const room = roomId ? this._roomsCfg.rooms.find((r) => r.room_id === roomId) : null;
    const data = { ...(room?.data || {}) };
    for (const f of ROOM_FIELDS) if (f.multi && typeof data[f.key] === "string") data[f.key] = [data[f.key]];
    const area = data.area_id || "";
    delete data.area_id;
    this._edit = { room_id: room?.room_id || null, name: room?.name || "", area_id: area, data, msg: null, more: false, suggested: false };
    this._modal = { kind: "roomedit" };
    this._render();
  }

  _roomEditorHtml() {
    const e = this._edit;
    if (!e) return "";
    const areas = this._roomsCfg?.areas || [];
    const fieldHtml = (f) => {
      const id = `rf-${f.key}`;
      const label = `<span class="flabel">${esc(this._rl(f.key))}</span>`;
      if (f.type === "bool") {
        return `<label class="tgl frow"><input type="checkbox" data-rf="${f.key}" ${e.data[f.key] ? "checked" : ""}><span>${esc(this._rl(f.key))}</span></label>`;
      }
      if (f.type === "select") {
        return `<label class="frow">${label}<select data-rf="${f.key}"><option value="">${esc(this._rl("none"))}</option>${f.options.map((o) => `<option value="${o}" ${e.data[f.key] === o ? "selected" : ""}>${esc(this._rl("vt_" + o))}</option>`).join("")}</select></label>`;
      }
      const name = (v) => this._hass.states[v]?.attributes?.friendly_name || v;
      if (f.multi) {
        const vals = e.data[f.key] || [];
        return `<div class="frow">${label}<div class="chips">${vals.map((v) => `<span class="echip">${esc(name(v))}<button class="xbtn" data-rf-del="${f.key}" data-val="${esc(v)}" aria-label="remove">×</button></span>`).join("")}</div>
          ${this._entSelect(`id="${id}" data-rf-add="${f.key}"`, f, "", this._rl("add"), vals)}</div>`;
      }
      const cur = e.data[f.key] || "";
      const missing = cur && !this._hass.states[cur];
      return `<label class="frow">${label}${this._entSelect(`id="${id}" data-rf="${f.key}"`, f, cur, this._rl("none"))}${missing ? `<span class="fname">${esc(this._rl("notFound"))}</span>` : ""}</label>`;
    };
    const group = (g) => ROOM_FIELDS.filter((f) => f.group === g).map(fieldHtml).join("");
    return `
      <div class="redit">
        ${e.msg ? `<p class="${e.ok ? "okline" : "warnline"}">${esc(e.msg)}</p>` : ""}
        <h4>${esc(this._rl("g_basic"))}</h4>
        <label class="frow"><span class="flabel">${esc(this._rl("area"))}</span><select data-rf-area="1"><option value="">${esc(this._rl("chooseArea"))}</option>${areas.map((a) => `<option value="${esc(a.area_id)}" ${a.area_id === e.area_id ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select></label>
        <label class="frow"><span class="flabel">${esc(this._rl("roomName"))}</span><input class="ent" data-rf-name="1" value="${esc(e.name)}"></label>
        ${e.suggested ? `<p class="muted">${esc(this._rl("suggested"))}</p>` : ""}
        ${group("basic")}
        <h4>${esc(this._rl("g_temp"))}</h4>${group("temp")}
        <h4>${esc(this._rl("g_time"))}</h4>${group("time")}<p class="muted">${esc(this._rl("timeHint"))}</p>
        <h4>${esc(this._rl("g_wp"))}</h4>${group("wp")}
        <details class="more" ${e.more ? "open" : ""} data-rf-more="1"><summary>${esc(this._rl("g_more"))}</summary>${group("more")}</details>
        <div class="sactions">
          <button class="zbtn act" data-rf-save="1">${esc(this._rl("save"))}</button>
          <button class="zbtn" data-close-modal="1">${esc(this._rl("cancel"))}</button>
          ${e.room_id ? `<button class="zbtn danger" data-rf-delete="1">${esc(this._rl("deleteRoom"))}</button>` : ""}
        </div>
      </div>`;
  }

  _bindRoomEditor(root) {
    const e = this._edit;
    if (!e) return;
    root.querySelectorAll("[data-rf]").forEach((el) => el.addEventListener("change", () => {
      const k = el.dataset.rf;
      if (el.type === "checkbox") e.data[k] = el.checked;
      else e.data[k] = el.value.trim();
      if (el.classList.contains("ent")) this._render();
    }));
    root.querySelectorAll("[data-rf-add]").forEach((el) => el.addEventListener("change", () => {
      const k = el.dataset.rfAdd;
      const v = el.value.trim();
      if (!v) return;
      e.data[k] = [...new Set([...(e.data[k] || []), v])];
      this._render();
    }));
    root.querySelectorAll("[data-rf-del]").forEach((el) => el.addEventListener("click", () => {
      const k = el.dataset.rfDel;
      e.data[k] = (e.data[k] || []).filter((x) => x !== el.dataset.val);
      this._render();
    }));
    root.querySelector("[data-rf-name]")?.addEventListener("input", (ev) => { e.name = ev.target.value; });
    root.querySelector("[data-rf-more]")?.addEventListener("toggle", (ev) => { e.more = ev.target.open; });
    root.querySelector("[data-rf-area]")?.addEventListener("change", async (ev) => {
      e.area_id = ev.target.value;
      const area = (this._roomsCfg?.areas || []).find((a) => a.area_id === e.area_id);
      if (area && !e.name) e.name = area.name;
      if (area && !e.room_id) {
        try {
          const sug = await this._hass.callWS({ type: "heating_optimizer/room_suggest", area_id: e.area_id });
          for (const [k, v] of Object.entries(sug)) if (e.data[k] == null || e.data[k] === "" || (Array.isArray(e.data[k]) && !e.data[k].length)) e.data[k] = v;
          e.suggested = Object.keys(sug).length > 0;
        } catch (err) { /* suggestions are optional */ }
      }
      this._render();
    });
    root.querySelector("[data-rf-save]")?.addEventListener("click", async () => {
      const data = {};
      for (const [k, v] of Object.entries(e.data)) {
        if (v === "" || v == null || (Array.isArray(v) && !v.length) || v === false) continue;
        data[k] = v;
      }
      const msg = { type: "heating_optimizer/room_save", name: (e.name || "").trim() || "?", area_id: e.area_id, data };
      if (e.room_id) msg.room_id = e.room_id;
      try {
        await this._hass.callWS(msg);
        e.msg = this._rl("saved"); e.ok = true;
        this._render();
        setTimeout(() => { this._modal = null; this._edit = null; this._dataKey = null; this._load(); }, 2500);
      } catch (err) {
        e.msg = this._rl("err_" + err?.code) !== "err_" + err?.code ? this._rl("err_" + err.code) : (err?.message || String(err));
        e.ok = false;
        this._render();
      }
    });
    root.querySelector("[data-rf-delete]")?.addEventListener("click", async () => {
      if (!window.confirm(this._rl("deleteConfirm"))) return;
      try {
        await this._hass.callWS({ type: "heating_optimizer/room_delete", room_id: e.room_id });
        this._modal = null; this._edit = null;
        setTimeout(() => { this._dataKey = null; this._load(); }, 2500);
        this._render();
      } catch (err) { e.msg = err?.message || String(err); e.ok = false; this._render(); }
    });
  }


  async _loadBoiler(force = false) {
    if (this._boilerLoading || (!force && this._boilerAt && Date.now() - this._boilerAt < 60000)) return;
    this._boilerLoading = true;
    try {
      this._boiler = await this._hass.callWS({ type: "heating_optimizer/boiler" });
    } catch (err) {
      this._boiler = { error: err?.message || String(err) };
    }
    this._boilerAt = Date.now();
    this._boilerLoading = false;
    if (["settings", "overview", "boiler"].includes(this._tab) && !this._modal) this._render();
  }

  /** The Boiler tab: what it does now, a 24-hour timeline, tiles, where the burner time went, details folded. */
  _boilerTab(entry) {
    const r = this._boiler;
    this._loadBoiler();
    if (!r) return `<div class="ovcard" style="margin-top:12px"><p class="muted">${esc(this._t("loading"))}</p></div>`;
    if (r.error) return `<div class="ovcard" style="margin-top:12px"><p class="warnline">${esc(r.error)}</p></div>`;
    const b = r.boiler || {};
    const a = r.analysis;
    const n1 = (v, d = 1) => this._fmtNumber(v, d);
    const weak = a && a.method === "indirect" && ["low", "insufficient"].includes(a.reliability?.level);
    const name = b.brand || b.model ? [b.brand, b.model].filter(Boolean).join(" ") : this._t("bUnknown");
    const pic = b.photo ? `<img class="bkpic" src="${esc(b.photo)}" alt="">` : `<div class="bkpic"><ha-icon icon="mdi:water-boiler"></ha-icon></div>`;
    const state = r.burner_now === true ? ["heat", "mdi:fire", this._t("bNowBurn")] : r.now ? ["mute", "mdi:pump", r.burner_now === false ? this._t("bNowPump") : this._t("bOn")] : ["mute", "mdi:power-sleep", this._t("bNowIdle")];
    const cy = a?.cycling?.status;
    const cyPill = cy && cy !== "not_applicable" ? `<span class="opill ${{ ok: "good", suspected: "warn", repeated: "bad" }[cy] || "mute"}">${esc(this._t("cycShort_" + cy))}</span>` : "";
    const starts = a?.starts?.confirmed ?? a?.starts?.estimated;
    const med = a?.burner?.median_minutes;
    const line = weak ? this._t("bkWeakLine") : starts != null && med != null ? this._t("bkStartsLine").replace("{n}", starts).replace("{m}", n1(med)) : "";
    const hero = `<div class="ovcard bkhero">
        <div class="bkrow">${pic}<div class="bktext"><div class="omid">${esc(state[2])}</div>
          <div class="osub">${r.power_now != null ? `${esc(n1(r.power_now, 0))} W · ` : ""}${esc(name)}</div></div>
          <button class="iconbtn" data-boiler-edit="1" title="${esc(this._rl("edit"))}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button></div>
        ${cyPill || line ? `<div class="bkline">${cyPill}<span class="osub">${esc(line)}</span></div>` : ""}
      </div>`;
    // 24-hour timeline
    let timeline = "";
    const tl = a?.timeline;
    if (a && tl && tl.burner) {
      const total = (a.period?.hours || 24) * 60;
      const seg = (list, cls) => (list || []).map(([x, y]) => `<i class="${cls}" style="left:${(x / total) * 100}%;width:${Math.max(0.15, ((y - x) / total) * 100)}%"></i>`).join("");
      const t = (iso) => new Date(iso).toLocaleTimeString(this._lang, { hour: "2-digit", minute: "2-digit" });
      const mid = a.period ? new Date((new Date(a.period.start).getTime() + new Date(a.period.end).getTime()) / 2).toISOString() : null;
      timeline = `<div class="ovcard">${this._oinfo(this._t("bkLast24"), `<p>${esc(this._t(a.method === "direct" ? "bConfirmed" : "bEstimated"))}</p>`)}
        <div class="bktl">${seg(tl.pump_only, "p")}${seg(tl.burner, "b")}</div>
        <div class="bkticks"><span>${a.period ? esc(t(a.period.start)) : ""}</span><span>${mid ? esc(t(mid)) : ""}</span><span>${esc(this._t("ctlNow"))}</span></div>
        <div class="olegend"><span><b style="background:#f57c00"></b>${esc(this._t("bkBurner"))}</span><span><b style="background:rgba(127,127,127,.35)"></b>${esc(this._t("bkPumpOnly"))}</span>${weak ? `<span style="color:var(--warning-color,#b26a00);font-weight:600">${esc(this._t("bUncertainPill"))}</span>` : ""}</div></div>`;
    } else if (a) {
      timeline = `<div class="ovcard">${this._oinfo(this._t("bkLast24"))}<p class="muted">${esc(this._t("bkNoTimeline"))}</p></div>`;
    }
    // tiles
    const tile = (label, value, sub, pill) => `<div class="ovcard">${this._oinfo(label)}<div class="omid">${value}</div>${sub ? `<div class="osub">${esc(sub)}</div>` : ""}${pill || ""}</div>`;
    const tiles = [];
    const st = entry.result?.use_week?.starts;
    if (st && st.status === "ok" && st.week_per_degree_day != null) {
      const p = st.difference_pct;
      tiles.push(tile(this._t("ovStarts"), esc(n1(st.week_per_degree_day)), this._t("ovPerDd"),
        st.before_per_degree_day != null ? `<span class="opill ${p > 10 ? "bad" : p < -10 ? "good" : "mute"}">${esc(this._t("ovWas").replace("{v}", n1(st.before_per_degree_day)))}</span>` : ""));
    }
    const unc = weak ? `<span class="opill warn">${esc(this._t("bUncertainPill"))}</span>` : "";
    const u = (sub) => (weak ? [sub, this._t("bUncertain")].filter(Boolean).join(" · ") : sub);
    if (a?.method === "direct" && a.starts?.confirmed != null) tiles.push(tile(this._t("bStartsConf"), esc(a.starts.confirmed), "", ""));
    else if (a?.starts?.estimated != null) tiles.push(tile(this._t("bStartsEst"), esc(a.starts.estimated), u(this._t("bRaw").replace("{n}", a.starts.raw ?? "–")), unc));
    if (a?.burner?.hours != null) tiles.push(tile(this._t("bBurnHours"), `${esc(n1(a.burner.hours))} ${esc(this._t("hourShort"))}`, u(a.burner.mean_minutes != null ? this._t("bMeanRun").replace("{m}", n1(a.burner.mean_minutes)) : ""), unc));
    if (med != null) tiles.push(tile(this._t("bMedian"), `${esc(n1(med))} min`, u(""), unc));
    if (a?.dhw) tiles.push(tile(this._t("bDhw"), a.dhw.status === "unknown" || a.dhw.minutes == null ? "–" : `${esc(n1(a.dhw.minutes, 0))} min`, "", ""));
    if (r.kwh_24h != null) tiles.push(tile(this._t("bCost"), `${esc(n1(r.kwh_24h, 2))} kWh`, r.cost_24h != null ? this._money(r.cost_24h, entry.currency) : "", ""));
    if (r.flow != null) tiles.push(tile(this._t("bFlow"), `${esc(n1(r.flow))} °C`, r.return != null ? `${this._t("bReturn")} ${n1(r.return)} °C` : "", ""));
    // where the burner time went (donut)
    let donut = "";
    const act = a?.activity || {};
    const heat = act.space_heating || 0, dhw = (act.dhw_likely || 0) + (act.dhw_possible || 0), other = (act.keep_warm || 0) + (act.unassigned || 0);
    const sum = heat + dhw + other;
    if (sum > 0) {
      const C = 2 * Math.PI * 30;
      let off = 0;
      const arc = (v, color) => { const len = (v / sum) * C; const el = `<circle cx="40" cy="40" r="30" fill="none" stroke="${color}" stroke-width="12" stroke-dasharray="${len} ${C}" stroke-dashoffset="${-off}" transform="rotate(-90 40 40)"/>`; off += len; return v > 0 ? el : ""; };
      const pct = (v) => `${Math.round((v / sum) * 100)}%`;
      donut = `<div class="ovcard">${this._oinfo(this._t("bkWhere"))}<div class="bkdonut">
        <svg viewBox="0 0 80 80" width="96" height="96">${arc(heat, "#f57c00")}${arc(dhw, "#5aa0e6")}${arc(other, "rgba(127,127,127,.45)")}
          <text x="40" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="var(--primary-text-color, #212121)">${esc(n1(sum / 60))} ${esc(this._t("hourShort"))}</text></svg>
        <div class="olegend" style="flex-direction:column;gap:6px"><span><b style="background:#f57c00"></b>${esc(pct(heat))} ${esc(this._t("bkHeat"))}</span><span><b style="background:#5aa0e6"></b>${esc(pct(dhw))} ${esc(this._t("bkDhw"))}</span>${other ? `<span><b style="background:rgba(127,127,127,.45)"></b>${esc(pct(other))} ${esc(this._t("bkOther"))}</span>` : ""}</div></div></div>`;
    }
    const notes = [];
    if (r.condensing === false) notes.push(`<p class="warnline">${esc(this._t("bNotCondensing"))}</p>`);
    if (r.condensing === true) notes.push(`<p class="okline">${esc(this._t("bCondensing"))}</p>`);
    if (!b.power_entity && !b.flow_entity && !b.burner_entity) notes.push(`<p class="muted">${esc(this._t("bNoData"))}</p>`);
    const method = a ? `<p class="muted">${esc(a.method === "direct" ? this._t("bConfirmed") : a.method === "indirect" ? this._t("bEstimated") : "")}${a.basis === "activity" ? ` ${esc(this._t("bActivityOnly"))}` : ""}</p>` : "";
    const more = `${method}${a ? this._reliabilityBlock(a) : ""}${a ? this._activityBlock(a) : ""}${this._dhwBlock(r)}${a ? this._cyclingBlock(a, r.causes) : ""}${this._gasBlock(r.gas)}${this._maxFlowBlock(r)}`;
    return `<div class="bkgrid">
        <div class="bk-hero">${hero}</div>
        <div class="bk-tl">${timeline}</div>
        <div class="bk-tiles"><div class="bktiles">${tiles.join("")}</div></div>
        <div class="bk-donut">${donut}</div>
      </div>
      ${notes.join("")}
      ${more ? `<div class="ovcard card boiler bkmore"><div class="olabel" style="margin-bottom:4px">${esc(this._t("bkMore"))}</div>${more}</div>` : ""}`;
  }

  _boilerCard() {
    const r = this._boiler;
    this._loadBoiler(); // refreshes at most once a minute
    if (!r) { return `<div class="card"><p class="muted">${esc(this._t("loading"))}</p></div>`; }
    if (r.error) return `<div class="card"><p class="warnline">${esc(r.error)}</p></div>`;
    const b = r.boiler || {};
    const a = r.analysis;
    const known = b.brand || b.model;
    const svc = b.last_service ? new Date(b.last_service) : null;
    const due = svc ? new Date(svc.getFullYear() + 1, svc.getMonth(), svc.getDate()) : null;
    const dueSoon = due && due - Date.now() < 30 * 864e5;
    const pic = b.photo ? `<img class="bpic" src="${esc(b.photo)}" alt="">` : `<div class="bpic icon"><ha-icon icon="mdi:water-boiler"></ha-icon></div>`;
    const lines = [];
    if (b.year) lines.push(`${this._t("bYear")} ${b.year}`);
    if (svc) lines.push(`${this._t("bService")} ${svc.toLocaleDateString(this._lang)}${due ? ` · ${this._t(dueSoon ? "bDueSoon" : "bDue")} ${due.toLocaleDateString(this._lang, { month: "long", year: "numeric" })}` : ""}`);
    const unk = esc(this._t("bUnknownVal"));
    const toneOf = { bunc: "unc", good: "good", bad: "bad", warn: "warn", muted: "muted", info: "info" };
    const tile = (label, value, sub, cls = "") => {
      const tone = toneOf[cls] || "";
      const dot = tone && tone !== "unc" ? `<i class="vdot tone-${tone}"></i>` : "";
      const subHtml = tone === "unc" ? `<span class="pill tone-warn"><i></i>${esc(this._t("bUncertainPill"))}</span>${sub && sub !== this._t("bUncertain") ? `<span>${esc(sub.replace(` · ${this._t("bUncertain")}`, ""))}</span>` : ""}<span class="sr">${esc(this._t("bUncertain"))}</span>`
        : sub ? `<span>${esc(sub)}</span>` : "";
      return `<div class="bstat${tone ? ` tone-${tone === "unc" ? "warn" : tone}` : ""}"><span class="blabel">${esc(label)}</span><b>${dot}${value}</b>${subHtml}</div>`;
    };
    const stats = [];
    if (r.now != null) {
      const state = r.burner_now === true ? this._t("bNowBurn") : r.now ? (r.burner_now === false ? this._t("bNowPump") : this._t("bOn")) : this._t("bNowIdle");
      stats.push(tile(this._t("bNow"), esc(state), "", r.burner_now === true ? "bad" : r.now ? "info" : "muted"));
    }
    if (r.power_now != null) stats.push(tile(this._t("bPowerNow"), `${esc(this._fmtNumber(r.power_now, 0))} W`));
    if (r.kwh_24h != null) stats.push(tile(this._t("bCost"), `${esc(this._fmtNumber(r.kwh_24h, 2))} kWh`, r.cost_24h != null ? this._money(r.cost_24h, this._data?.entries?.[0]?.currency) : ""));
    if (a) {
      const st = a.starts || {}, bu = a.burner || {}, pu = a.pump || {};
      // burner numbers from an unreliable detection are marked, never shown as plain facts
      const weak = a.method === "indirect" && ["low", "insufficient"].includes(a.reliability?.level);
      const u = (sub) => (weak ? this._t("bUncertain") : sub);
      const wc = weak ? "bunc" : "";
      if (a.method === "direct") stats.push(tile(this._t("bStartsConf"), esc(st.confirmed ?? "–")));
      else if (st.estimated != null) stats.push(tile(this._t("bStartsEst"), esc(st.estimated), weak ? `${this._t("bRaw").replace("{n}", st.raw ?? "–")} · ${this._t("bUncertain")}` : this._t("bRaw").replace("{n}", st.raw ?? "–"), wc));
      else if (st.activity != null) stats.push(tile(this._t("bStartsAct"), esc(st.activity)));
      if (bu.hours != null) stats.push(tile(this._t("bBurnHours"), `${esc(this._fmtNumber(bu.hours, 1))} ${esc(this._t("hourShort"))}`, u(bu.mean_minutes != null ? this._t("bMeanRun").replace("{m}", this._fmtNumber(bu.mean_minutes, 1)) : ""), wc));
      if (bu.median_minutes != null) stats.push(tile(this._t("bMedian"), `${esc(this._fmtNumber(bu.median_minutes, 1))} min`, u(""), wc));
      if (pu.active_hours != null) stats.push(tile(this._t("bPump"), `${esc(this._fmtNumber(pu.active_hours, 1))} ${esc(this._t("hourShort"))}`, pu.pump_only_hours != null ? this._t("bPumpOnly").replace("{h}", this._fmtNumber(pu.pump_only_hours, 1)) : ""));
      const dh = a.dhw || {};
      stats.push(tile(this._t("bDhw"), dh.status === "unknown" || dh.minutes == null ? unk : `${esc(this._fmtNumber(dh.minutes, 0))} min`, u(dh.possible_minutes ? `+ ${this._fmtNumber(dh.possible_minutes, 0)} min ?` : ""), dh.status === "unknown" ? "" : wc));
      const cy = a.cycling || {};
      stats.push(tile(this._t("bCycle"), esc(this._t("cycShort_" + cy.status)), cy.confirmed && ["suspected", "repeated"].includes(cy.status) ? this._t("cycConfirmed").trim() : "", { ok: "good", suspected: "warn", repeated: "bad" }[cy.status] || "muted"));
      stats.push(tile(this._t("bReliab"), esc(this._t("rel_" + a.reliability.level)), "", { high: "good", medium: "warn", low: "bad", insufficient: "bad" }[a.reliability.level]));
    } else if (r.day) {
      const d = r.burner || r.day;
      stats.push(tile(this._t("bHours"), `${esc(this._fmtNumber(d.hours, 1))} ${esc(this._t("hourShort"))}`));
      stats.push(tile(this._t("bStarts"), esc(d.starts)));
      if (d.median_run_minutes != null) stats.push(tile(this._t("bMedian"), `${esc(this._fmtNumber(d.median_run_minutes, 0))} min`));
    }
    if (r.flow != null) stats.push(tile(this._t("bFlow"), `${esc(this._fmtNumber(r.flow, 1))} °C`));
    if (r.return != null) stats.push(tile(this._t("bReturn"), `${esc(this._fmtNumber(r.return, 1))} °C`));
    const notes = [];
    if (a) {
      notes.push(`<p class="muted">${esc(a.method === "direct" ? this._t("bConfirmed") : a.method === "indirect" ? this._t("bEstimated") : "")}${a.basis === "activity" ? ` ${esc(this._t("bActivityOnly"))}` : ""}</p>`);
    }
    if (r.condensing === false) notes.push(`<p class="warnline">${esc(this._t("bNotCondensing"))}</p>`);
    if (r.condensing === true) notes.push(`<p class="okline">${esc(this._t("bCondensing"))}</p>`);
    if (!b.power_entity && !b.flow_entity && !b.burner_entity) notes.push(`<p class="muted">${esc(this._t("bNoData"))}</p>`);
    return `
      <div class="card boiler">
        <div class="bhead">${pic}<div class="btext"><div class="bname">${esc(known ? [b.brand, b.model].filter(Boolean).join(" ") : this._t("bUnknown"))}</div>${lines.map((l) => `<div class="muted">${esc(l)}</div>`).join("")}</div>
          <button class="iconbtn" data-boiler-edit="1" title="${esc(this._rl("edit"))}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button></div>
        ${stats.length ? `<div class="bstats">${stats.join("")}</div><p class="muted small">${esc(this._t("bLast24"))}</p>` : ""}
        ${notes.join("")}
        ${a ? this._reliabilityBlock(a) : ""}
        ${a ? this._activityBlock(a) : ""}
        ${this._dhwBlock(r)}
        ${a ? this._cyclingBlock(a, r.causes) : ""}
        ${this._gasBlock(r.gas)}
        ${this._maxFlowBlock(r)}
      </div>`;
  }

  _how(items) {
    const rows = items.filter(Boolean);
    return rows.length ? `<details class="hhow"><summary>${esc(this._t("howCalc"))}</summary><ul>${rows.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>` : "";
  }

  _reliabilityBlock(a) {
    const rel = a.reliability || {};
    const det = a.detection || {};
    const p = det.params || {};
    const gc = a.gas_check || {};
    const cov = a.coverage || {};
    const pct = (x) => (x == null ? "–" : Math.round(x * 100));
    const reasons = (rel.reasons || []).map((code) => this._t("rr_" + code)
      .replace("{w}", this._fmtNumber(p.burner_on, 0)).replace("{p}", pct(det.near_threshold_share))
      .replace("{raw}", det.raw_crossings ?? "–").replace("{n}", a.starts?.estimated ?? "–")
      .replace("{e}", gc.nrmse != null ? Math.round(gc.nrmse * 100) : "–").replace("{rate}", gc.rate_m3_per_h != null ? this._fmtNumber(gc.rate_m3_per_h, 2) : "–")
      .replace("{c}", pct(cov.power))
      .replace("{lo}", a.rating?.rate_range_m3_h ? this._fmtNumber(a.rating.rate_range_m3_h[0], 2) : "–")
      .replace("{hi}", a.rating?.rate_range_m3_h ? this._fmtNumber(a.rating.rate_range_m3_h[1], 2) : "–"));
    const lv = a.levels?.levels || [];
    const levels = lv.length ? this._t("bLevels").replace("{l}", lv.map((x) => `~${this._fmtNumber(x.w, 0)} W (${Math.round(x.share * 100)}%)`).join(", ")) : "";
    let sug = "";
    if (a.suggestion?.burner_threshold != null) {
      const g = a.suggestion.gas_best;
      const gas = g ? this._t("bSuggestGas").replace("{g}", this._fmtNumber(g.w, 0)).replace("{e}", Math.round(g.nrmse * 100)) : "";
      sug = `<p class="body14">${esc(this._t("bSuggest").replace("{w}", this._fmtNumber(a.suggestion.burner_threshold, 0)).replace("{gas}", gas))}</p>
        <div class="sactions"><button class="zbtn" data-boiler-suggest="${esc(g ? g.w : a.suggestion.burner_threshold)}">${esc(this._t("bSuggestUse"))}</button></div>`;
    }
    const h = a.period?.hours, m = cov.measured_hours;
    const how = a.method === "direct"
      ? this._t("detHowDirect").replace("{m}", this._fmtNumber(m, 1)).replace("{h}", this._fmtNumber(h, 0))
      : a.method === "indirect" ? this._t("detHow").replace("{on}", p.burner_on != null ? this._fmtNumber(p.burner_on, 0) : "–")
        .replace("{off}", p.burner_off != null ? this._fmtNumber(p.burner_off, 0) : "–").replace("{c}", this._fmtNumber(p.confirm_s, 0))
        .replace("{b}", this._fmtNumber(p.bridge_s, 0)).replace("{raw}", det.raw_crossings ?? "–").replace("{rej}", det.rejected_blips ?? 0)
        .replace("{br}", det.bridged_dips ?? 0).replace("{pon}", this._fmtNumber(p.pump_on, 0)).replace("{m}", this._fmtNumber(m, 1)).replace("{h}", this._fmtNumber(h, 0)) : "";
    const warn = ["low", "insufficient"].includes(rel.level);
    const rtone = { high: "good", medium: "warn", low: "bad", insufficient: "bad" }[rel.level] || "muted";
    return `<details class="fold" ${warn ? "open" : ""}><summary><span class="ftitle">${esc(this._t("bReliab"))}</span><span class="pill tone-${rtone}"><i></i>${esc(this._t("rel_" + rel.level))}</span></summary><div class="fbody">
      ${reasons.map((x) => `<p class="${warn ? "warnline" : "muted"}">${esc(x)}</p>`).join("")}
      ${levels ? `<p class="muted">${esc(levels)}</p>` : ""}${sug}${this._how([how])}</div></details>`;
  }

  _activityBlock(a) {
    const act = a.activity || {};
    const order = ["space_heating", "dhw_likely", "dhw_possible", "keep_warm", "unassigned", "insufficient_data"];
    const extra = ["pump_only", "unknown"];
    const total = order.reduce((s, k) => s + (act[k] || 0), 0);
    const rows = [...order, ...extra].filter((k) => act[k] != null && (act[k] > 0 || order.includes(k) && k in act))
      .map((k) => `<tr${extra.includes(k) ? ' class="muted"' : ""}><td>${esc(this._t("act_" + k))}</td><td>${esc(this._fmtNumber(act[k], 0))} min</td><td>${order.includes(k) && total ? `${Math.round((act[k] / total) * 100)}%` : ""}</td></tr>`).join("");
    if (!rows) return "";
    const weak = a.method === "indirect" && ["low", "insufficient"].includes(a.reliability?.level);
    return `<details class="fold"><summary><span class="ftitle">${esc(this._t(a.basis === "activity" ? "bActTitleAct" : "bActTitle"))}</span></summary><div class="fbody">${weak ? `<p class="warnline">${esc(this._t("bUncertainNote"))}</p>` : ""}<table class="mft${weak ? " weak" : ""}">${rows}</table></div></details>`;
  }

  _dhwBlock(r) {
    const d = r.dhw;
    const a = r.analysis;
    const parts = [];
    if (a?.dhw) {
      const dh = a.dhw;
      if (dh.status === "unknown") {
        parts.push(`<p class="body14">${esc(this._t("dhwUnknown"))}</p>`);
      } else {
        parts.push(`<p class="body14">${esc(this._t("dhwLine").replace("{m}", this._fmtNumber(dh.minutes ?? 0, 0)).replace("{p}", this._fmtNumber(dh.possible_minutes ?? 0, 0)))}</p>`);
        if (dh.status === "measured") parts.push(`<p class="muted">${esc(this._t("dhwSignal"))}</p>`);
        else parts.push(`<p class="muted">${esc(this._t("dhwNotHot"))}</p>`);
      }
      if (dh.reason) parts.push(`<p class="muted">${esc(this._t("dhwr_" + dh.reason))}</p>`);
      const w = a.water;
      if (w) parts.push(`<p class="muted small">${esc(this._t("bWaterKindNow").replace("{k}", this._t("wk_" + w.kind)).replace("{s}", this._t("wks_" + (a.water_kind_source || "unclear"))))}</p>`);
    } else if ((r.burner || r.day)?.hot_water_minutes != null) {
      const day = r.burner || r.day;
      const share = day.hours ? Math.round((day.hot_water_minutes / 60 / day.hours) * 100) : null;
      parts.push(`<p class="body14">${esc(this._t("dhwMinutes").replace("{m}", day.hot_water_minutes).replace("{p}", share ?? "–"))}</p>`);
    }
    if (d) {
      const sch = d.schedule || {};
      const mode = this._t("dhwMode_" + d.state) !== "dhwMode_" + d.state ? this._t("dhwMode_" + d.state) : d.state;
      let line = `${this._t("dhwNow")}: <b>${esc(mode)}</b>${d.temperature != null ? ` · ${esc(this._fmtNumber(d.temperature, 0))} °C` : ""}`;
      if (sch.off_window) line += ` · ${esc(this._t("dhwOffWindow").replace("{a}", sch.off_window[0]).replace("{b}", sch.off_window[1]))}`;
      const warn = sch.off_window && !sch.active ? `<p class="muted">${esc(this._t("dhwNeedsActive"))}</p>` : "";
      const ovr = sch.override ? `<p class="muted">${esc(this._t("dhwOverride"))}</p>` : "";
      let smart = "";
      if (sch.smart) {
        let why;
        if (sch.room_need?.length) why = this._t("dhwForRoom").replace("{r}", sch.room_need.join(", "));
        else if (sch.learned_need == null && (sch.learned_days || 0) >= 7) why = this._t("dhwNoPattern");
        else if (sch.learned_need == null) why = this._t("dhwLearning").replace("{d}", sch.learned_days || 0);
        else why = sch.learned_need ? this._t("dhwLikely") : this._t("dhwIdle");
        const days = this._lang.startsWith("nl") ? ["ma", "di", "wo", "do", "vr", "za", "zo"] : ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
        const hrs = sch.learned_hours && sch.learned_need != null
          ? Object.entries(sch.learned_hours).filter(([, h]) => h.length).map(([d, h]) => `${days[d]} ${h.map((x) => String(x).padStart(2, "0")).join(", ")}`).join(" · ")
          : "";
        smart = `<p class="body14">${esc(why)}</p>${hrs ? `<p class="muted">${esc(this._t("dhwHabits"))}: ${esc(hrs)}</p>` : ""}`;
      }
      parts.push(`<p class="body14">${line}</p>${smart}${warn}${ovr}`);
    }
    const dhwPill = a?.dhw ? (a.dhw.status === "unknown" ? `<span class="pill tone-muted"><i></i>${esc(this._t("bUnknownVal"))}</span>` : `<span class="fval">${esc(this._fmtNumber(a.dhw.minutes ?? 0, 0))} min</span>`) : "";
    return parts.length ? `<details class="fold"><summary><span class="ftitle">${esc(this._t("dhwTitle"))}</span>${dhwPill}</summary><div class="fbody">${parts.join("")}</div></details>` : "";
  }

  _cyclingBlock(a, causes) {
    const cy = a.cycling || {};
    const c = cy.counts || {};
    const parts = [];
    const bad = ["suspected", "repeated"].includes(cy.status);
    const ctone = { ok: "good", suspected: "warn", repeated: "bad" }[cy.status] || "muted";
    parts.push(`<p class="body14">${esc(this._t("cyc_" + cy.status) + (cy.confirmed && bad ? this._t("cycConfirmed") : ""))}.</p>`);
    if (c.normal != null) {
      parts.push(`<p class="muted">${esc(this._t("cycCounts").replace("{n}", cy.runs).replace("{normal}", c.normal).replace("{short}", c.short_normal)
        .replace("{end}", c.end_of_demand).replace("{cyc}", c.short_cycling).replace("{hw}", c.hot_water).replace("{ch}", cy.cycling_hours).replace("{dh}", cy.demand_hours))}</p>`);
    }
    if (bad) parts.push(`<p class="muted">${esc(this._t("cycInstaller"))}</p>`);
    if (a.load) parts.push(`<p class="muted">${esc(this._t("loadLine").replace("{a}", this._fmtNumber(a.load.avg_input_kw, 1)).replace("{m}", this._fmtNumber(a.load.min_input_kw, 1)).replace("{p}", Math.round(a.load.ratio * 100)))}</p>`);
    if (causes) {
      const ca = [];
      if (causes.status !== "ok") ca.push(`<p class="muted">${esc(this._t("causesInsufficient"))}</p>`);
      else {
        ca.push(`<p class="muted">${esc(this._t("causesStats").replace("{n}", causes.starts).replace("{w}", causes.within_demand).replace("{d}", causes.at_demand_start).replace("{x}", causes.without_demand))}</p>`);
        const list = (causes.contributors || []).map((x) => {
          const pct = x.share != null ? Math.round(x.share * 100) : "–";
          const rooms = x.rooms ? Object.entries(x.rooms).map(([k, v]) => `${(this._data?.entries?.[0]?.rooms || []).find((r) => r.room_id === k)?.name || k} ${v}×`).join(", ") : "";
          return `<li>${esc(this._t("cause_" + x.code).replace("{a}", x.avg_kw != null ? this._fmtNumber(x.avg_kw, 1) : "–").replace("{m}", x.min_kw != null ? this._fmtNumber(x.min_kw, 1) : "–").replace("{p}", pct).replace("{o}", x.by_optimizer ?? 0).replace("{g}", x.short_gaps ?? "–").replace("{r}", rooms))}</li>`;
        }).join("");
        ca.push(list ? `<ul>${list}</ul>` : `<p class="muted">${esc(this._t("causesNone"))}</p>`);
        const sh = causes.shadow;
        if (sh) ca.push(`<p class="muted">${esc(this._t("causesShadow").replace("{a}", sh.demand_starts_shadow).replace("{b}", sh.demand_starts_now))}</p>`);
      }
      parts.push(`<h4>${esc(this._t("causesTitle"))}</h4>${ca.join("")}`);
    }
    return `<details class="fold"><summary><span class="ftitle">${esc(this._t("bCycle"))}</span><span class="pill tone-${ctone}"><i></i>${esc(this._t("cycShort_" + cy.status))}</span></summary><div class="fbody">${parts.join("")}${this._how([this._t("cycHow").replace("{m}", this._fmtNumber(cy.measured_hours ?? 0, 1))])}</div></details>`;
  }

  _gasBlock(g) {
    if (!g) return "";
    const cur = this._data?.entries?.[0]?.currency;
    if (g.total_m3 == null) return `<details class="fold"><summary><span class="ftitle">${esc(this._t("gasTitle"))}</span></summary><div class="fbody"><p class="muted">${esc(this._t("gasNoData"))}</p></div></details>`;
    const h = g.heating_m3 || {};
    const m3 = (v) => (v == null ? esc(this._t("bUnknownVal")) : `${esc(this._fmtNumber(v, 1))} m³`);
    const money = (v) => (v == null ? "" : esc(this._money(v, cur)));
    const band = h.low != null && h.high != null ? `<br><span class="muted small">(${esc(this._t("gasBand").replace("{lo}", this._fmtNumber(h.low, 1)).replace("{hi}", this._fmtNumber(h.high, 1)))})</span>` : "";
    const rows = [
      `<tr><td>${esc(this._t("gasTotal"))}</td><td>${m3(g.total_m3)}</td><td>${money(g.cost?.total?.value)}</td></tr>`,
      `<tr><td>${esc(this._t("gasHeating"))}</td><td>${m3(h.value)}${band}</td><td>${money(g.cost?.heating?.value)}</td></tr>`,
      `<tr><td>${esc(this._t("gasOther"))}</td><td>${m3(g.other_m3)}</td><td>${money(g.cost?.other)}</td></tr>`,
      `<tr class="muted"><td>${esc(this._t("gasDhw"))}</td><td colspan="2">${esc(this._t("gasDhwNo"))}</td></tr>`,
    ].join("");
    const price = g.price?.value != null ? this._t("gasPrice").replace("{p}", this._money(g.price.value, cur, 3)).replace("{s}", this._t("gps_" + g.price.source)) : this._t("gasPriceNone");
    const how = this._t("gasHow").replace("{tz}", g.period?.timezone || "").replace("{h}", g.hours_with_gas_data).replace("{n}", g.hours_in_period)
      .replace("{b}", g.baseline_m3_per_hour != null ? this._fmtNumber(g.baseline_m3_per_hour, 3) : "–").replace("{k}", g.demand_known_share != null ? Math.round(g.demand_known_share * 100) : "–");
    const gsum = `<span class="fval">${esc(this._fmtNumber(g.total_m3, 1))} m³${g.cost?.total?.value != null ? ` · ${esc(this._money(g.cost.total.value, cur))}` : ""}</span>`;
    return `<details class="fold"><summary><span class="ftitle">${esc(this._t("gasTitle"))}</span>${gsum}</summary><div class="fbody"><table class="mft">${rows}</table>
      <p class="muted small">${esc(price)} ${esc(this._t("gasConf").replace("{c}", this._t("conf_" + (h.confidence || "insufficient"))))}</p>${this._how([how])}</div></details>`;
  }

  _maxFlowBlock(r) {
    const hist = r.max_flow || [];
    const rows = hist.map((h) => `<tr><td>${esc(this._fmtNumber(h.value, 0))} °C</td><td>${esc(new Date(h.from).toLocaleDateString(this._lang))}</td><td>${h.gas_per_dd != null ? esc(this._fmtNumber(h.gas_per_dd, 3)) : `<span class="muted">${esc(this._t("mfWait").replace("{n}", h.days))}</span>`}</td><td><button class="xbtn" data-mf-del="${esc(h.from)}" title="${esc(this._t("mfDelete"))}" aria-label="${esc(this._t("mfDelete"))}">×</button></td></tr>`).join("");
    const vals = hist.filter((h) => h.gas_per_dd != null);
    let verdict = "";
    if (vals.length >= 2) {
      const a = vals[vals.length - 2], b = vals[vals.length - 1];
      const pct = Math.round(((b.gas_per_dd - a.gas_per_dd) / a.gas_per_dd) * 100);
      verdict = `<p class="body14">${esc(this._t(pct <= 0 ? "mfBetter" : "mfWorse").replace("{a}", this._fmtNumber(a.value, 0)).replace("{b}", this._fmtNumber(b.value, 0)).replace("{p}", Math.abs(pct)))}</p>`;
    }
    const last = hist.length ? `<span class="fval">${esc(this._fmtNumber(hist[hist.length - 1].value, 0))} °C</span>` : "";
    return `
      <details class="fold"><summary><span class="ftitle">${esc(this._t("mfTitle"))}</span>${last}</summary><div class="fbody">
      ${rows ? `<table class="mft"><tr><th>${esc(this._t("mfSetting"))}</th><th>${esc(this._t("mfFrom"))}</th><th>${esc(this._t("mfGas"))}</th><th></th></tr>${rows}</table><p class="muted small">${esc(this._t("mfHelp"))}</p>` : `<p class="muted">${esc(this._t("mfHelp"))}</p>`}
      ${verdict}
      <div class="sactions"><input class="num" type="number" min="25" max="90" step="1" data-mf-new="1" placeholder="°C"><button class="zbtn" data-mf-add="1">${esc(this._t("mfAdd"))}</button></div></div></details>`;
  }

  _boilerEditHtml(entry) {
    const e = this._bedit || {};
    const linked = new Set(e.dhw_rooms || []);
    const roomBoxes = (entry?.rooms || []).map((r) => `<label class="tgl frow"><input type="checkbox" data-be-room="${esc(r.room_id)}" ${linked.has(r.room_id) ? "checked" : ""}><span>${esc(r.name)}</span></label>`).join("");
    const ent = (key, f) => {
      const opts = this._entityOptions(f);
      if (key !== "dhw_off_start" && key !== "dhw_off_end") return this._entSelect(`data-be="${key}"`, f, e[key] || "", this._rl("none"));
      return `<input class="ent" list="be-${key}-dl" data-be="${key}" value="${esc(e[key] || "")}" placeholder="${esc(this._rl("none"))}"><datalist id="be-${key}-dl">${opts.map(([v, n]) => `<option value="${esc(v)}">${esc(n)}</option>`).join("")}</datalist>`;
    };
    const row = (label, input) => `<label class="frow"><span class="flabel">${esc(label)}</span>${input}</label>`;
    const txt = (key, type = "text") => `<input class="ent" type="${type}" data-be="${key}" value="${esc(e[key] ?? "")}">`;
    return `
      <div class="redit">
        ${e.msg ? `<p class="${e.ok ? "okline" : "warnline"}">${esc(e.msg)}</p>` : ""}
        <h4>${esc(this._t("bDetails"))}</h4>
        ${row(this._t("bBrand"), txt("brand"))}
        ${row(this._t("bModel"), txt("model"))}
        ${row(this._t("bYearL"), txt("year", "number"))}
        ${row(this._t("bServiceL"), txt("last_service", "date"))}
        ${row(this._t("bPhoto"), this._photoPicker(e))}
        <p class="muted">${esc(this._t("bPhotoHelp"))}</p>
        <h4>${esc(this._t("bMeasure"))}</h4>
        ${row(this._t("bPower"), ent("power_entity", { domains: ["sensor", "binary_sensor", "switch"] }))}
        ${row(this._t("bBurner"), ent("burner_entity", { domains: ["binary_sensor", "sensor"] }))}
        ${row(this._t("bRunT"), txt("run_threshold", "number"))}
        ${row(this._t("bRunOffT"), txt("run_off_threshold", "number"))}
        ${row(this._t("bBurnT"), txt("burner_threshold", "number"))}
        ${row(this._t("bBurnOffT"), txt("burner_off_threshold", "number"))}
        <p class="muted">${esc(this._t("bThreshHelp"))}</p>
        ${row(this._t("bConfirmS"), txt("confirm_seconds", "number"))}
        ${row(this._t("bBridgeS"), txt("bridge_seconds", "number"))}
        <p class="muted">${esc(this._t("bDetectHelp"))}</p>
        ${row(this._t("bMinIn"), txt("min_input_kw", "number"))}
        ${row(this._t("bMaxIn"), txt("max_input_kw", "number"))}
        <p class="muted">${esc(this._t("bPlateHelp"))}</p>
        ${row(this._t("bFlowL"), ent("flow_entity", { domains: ["sensor"], dc: ["temperature"] }))}
        ${row(this._t("bReturnL"), ent("return_entity", { domains: ["sensor"], dc: ["temperature"] }))}
        ${row(this._t("bWater"), ent("water_entity", { domains: ["sensor"] }))}
        ${row(this._t("bWaterKind"), `<select class="ent" data-be="water_kind">${["auto", "meter_m3", "meter_l", "flow_l_min", "flow_l_h", "flow_m3_h"].map((k) => `<option value="${k}" ${(e.water_kind || "auto") === k ? "selected" : ""}>${esc(this._t("wk_" + k))}</option>`).join("")}</select>`)}
        <p class="muted">${esc(this._t("bWaterHelp"))}</p>
        ${row(this._t("bDhwSignal"), ent("dhw_signal_entity", { domains: ["binary_sensor", "sensor"] }))}
        <h4>${esc(this._t("dhwTitle"))}</h4>
        ${row(this._t("dhwEntity"), ent("dhw_entity", { domains: ["water_heater"] }))}
        ${row(this._t("dhwOffFrom"), ent("dhw_off_start", { domains: ["input_datetime", "input_text", "text", "sensor"] }))}
        ${row(this._t("dhwOffTo"), ent("dhw_off_end", { domains: ["input_datetime", "input_text", "text", "sensor"] }))}
        <label class="tgl frow"><input type="checkbox" data-be-bool="dhw_away_off" ${e.dhw_away_off ? "checked" : ""}><span>${esc(this._t("dhwAway"))}</span></label>
        <p class="warnline">${esc(this._t("dhwDisabled"))}</p>
        <p class="muted">${esc(this._t("dhwHelp"))}</p>
        <label class="tgl frow"><input type="checkbox" data-be-bool="dhw_smart" ${e.dhw_smart ? "checked" : ""}><span>${esc(this._t("dhwSmart"))}</span></label>
        <p class="muted">${esc(this._t("dhwSmartHelp"))}</p>
        ${roomBoxes ? `<div class="clabel">${esc(this._t("dhwRooms"))}</div>${roomBoxes}<p class="muted">${esc(this._t("dhwRoomsHelp"))}</p>` : ""}
        <div class="sactions"><button class="zbtn act" data-be-save="1">${esc(this._rl("save"))}</button><button class="zbtn" data-close-modal="1">${esc(this._rl("cancel"))}</button></div>
      </div>`;
  }

  _photoPicker(e) {
    const imgs = this._images || [];
    const opts = imgs.map((i) => {
      const url = `/api/image/serve/${i.id}/512x512`;
      return `<option value="${esc(url)}" ${e.photo && e.photo.includes(`/${i.id}/`) ? "selected" : ""}>${esc(i.name || i.id)}</option>`;
    }).join("");
    return `<div class="photopick">
      ${e.photo ? `<img class="bprev" src="${esc(e.photo)}" alt="">` : ""}
      ${imgs.length ? `<select class="ent" data-be-img aria-label="${esc(this._t("bPhotoPick"))}"><option value="">${esc(this._t("bPhotoPick"))}</option>${opts}</select>` : ""}
      <label class="zbtn upl"><ha-icon icon="mdi:upload"></ha-icon> ${esc(this._t(e.uploading ? "bPhotoBusy" : "bPhotoUpload"))}<input type="file" accept="image/png,image/jpeg,image/gif" data-be-upload hidden></label>
      <input class="ent" type="text" data-be="photo" value="${esc(e.photo ?? "")}" placeholder="/local/ketel.jpg">
    </div>`;
  }

  async _loadImages() {
    try {
      this._images = await this._hass.callWS({ type: "image/list" });
    } catch (_err) {
      this._images = []; // image upload not available: the text field still works
    }
    if (this._modal?.kind === "boiler") this._render();
  }

  _bindBoilerEditor(root) {
    const e = this._bedit;
    if (!e) return;
    root.querySelector("[data-be-img]")?.addEventListener("change", (ev) => {
      if (ev.target.value) { e.photo = ev.target.value; this._render(); }
    });
    root.querySelector("[data-be-upload]")?.addEventListener("change", async (ev) => {
      const file = ev.target.files?.[0];
      if (!file) return;
      e.uploading = true; e.msg = ""; this._render();
      try {
        const fd = new FormData();
        fd.append("file", file);
        const res = await this._hass.fetchWithAuth("/api/image/upload", { method: "POST", body: fd });
        if (!res.ok) throw new Error(`${res.status} ${res.statusText || ""}`.trim());
        const item = await res.json();
        e.photo = `/api/image/serve/${item.id}/512x512`;
        await this._loadImages();
      } catch (err) {
        e.msg = this._t("bPhotoFail").replace("{e}", err?.message || String(err)); e.ok = false;
      }
      e.uploading = false;
      this._render();
    });
    root.querySelectorAll("[data-be]").forEach((el) => el.addEventListener("change", () => { e[el.dataset.be] = el.value.trim(); }));
    root.querySelectorAll("[data-be-bool]").forEach((el) => el.addEventListener("change", () => { e[el.dataset.beBool] = el.checked; }));
    root.querySelectorAll("[data-be-room]").forEach((el) => el.addEventListener("change", () => {
      e.dhw_rooms = [...root.querySelectorAll("[data-be-room]")].filter((x) => x.checked).map((x) => x.dataset.beRoom);
    }));
    root.querySelector("[data-be-save]")?.addEventListener("click", async () => {
      const boiler = {};
      for (const k of ["brand", "model", "last_service", "photo", "power_entity", "burner_entity", "flow_entity", "return_entity", "water_entity", "water_kind", "dhw_signal_entity", "dhw_entity", "dhw_off_start", "dhw_off_end"]) if (e[k]) boiler[k] = e[k];
      if (e.dhw_away_off) boiler.dhw_away_off = true;
      if (e.dhw_smart) boiler.dhw_smart = true;
      if (Array.isArray(e.dhw_rooms) && e.dhw_rooms.length) boiler.dhw_rooms = e.dhw_rooms;
      if (Array.isArray(e.max_flow_history) && e.max_flow_history.length) boiler.max_flow_history = e.max_flow_history;
      for (const k of ["year", "run_threshold", "run_off_threshold", "burner_threshold", "burner_off_threshold", "confirm_seconds", "bridge_seconds", "min_input_kw", "max_input_kw"]) if (e[k] !== "" && e[k] != null && !Number.isNaN(Number(e[k]))) boiler[k] = Number(e[k]);
      try {
        await this._hass.callWS({ type: "heating_optimizer/boiler_save", boiler });
        this._modal = null; this._bedit = null;
        await this._loadBoiler(true);
        this._render();
      } catch (err) {
        e.msg = err?.message || String(err); e.ok = false; this._render();
      }
    });
  }

  _settingsTab(entry) {
    const n = entry.notify || { enabled: false, targets: [], types: [], all_types: [] };
    const types = n.all_types.map((t) => `
      <label class="tgl setrow"><input type="checkbox" data-notify-type="${esc(t)}" ${n.types.includes(t) ? "checked" : ""}>
        <span><b>${esc(this._t("nt_" + t))}</b><br><span class="muted">${esc(this._t("ntd_" + t))}</span></span></label>`).join("");
    const roomList = entry.rooms.map((r) => `<div class="rlrow"><span>${esc(r.name)}</span><button class="iconbtn" data-room-edit="${esc(r.room_id)}" title="${esc(this._rl("edit"))}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button></div>`).join("");
    return `
      <h2>${esc(this._rl("rooms"))}</h2>
      <div class="card">${roomList}<div class="sactions"><button class="zbtn act" data-room-edit="">${esc(this._rl("addRoom"))}</button></div></div>
      <h2>${esc(this._t("bTitle"))}</h2>
      <div class="card"><div class="sactions"><button class="zbtn act" data-tab="boiler">${esc(this._t("bkOpen"))}</button><button class="zbtn" data-boiler-edit="1">${esc(this._rl("edit"))}</button></div></div>
      <h2>${esc(this._t("notifications"))}</h2>
      <div class="card">
        ${n.enabled
          ? `<p class="muted">${esc(this._t("notifyTo"))}: ${esc(n.targets.join(", "))}</p>`
          : `<p class="warnline">${esc(this._t("notifyNoTarget"))}</p>`}
        ${types}
        <div class="sactions"><button class="zbtn" data-test-notify="1" ${n.enabled ? "" : "disabled"}>${esc(this._t("testNotify"))}</button></div>
      </div>
      <h2>${esc(this._t("airingTitle"))}</h2>
      <div class="card"><p class="body14">${esc(this._t("airingHelp"))}</p></div>
      <h2>${esc(this._t("controlSettings"))}</h2>
      <div class="card"><p class="muted">${esc(this._t("controlSettingsHelp"))}</p>
        <div class="sactions"><button class="zbtn" data-modal="home">${esc(this._t("openControlSettings"))}</button></div></div>`;
  }

  _savingsBlock(entry) {
    const b = entry.result?.savings_breakdown;
    if (!b || b.actual_m3 == null) return b?.note === "too_few_days" ? `<p class="muted">${esc(this._t("savFew"))}</p>` : "";
    const m3 = (v) => (v == null ? "–" : `${this._fmtNumber(v, 1)} m³`);
    const rows = [
      [this._t("savActual"), m3(b.actual_m3), this._t("prov_measured")],
      [this._t("savExpected"), m3(b.expected_m3), this._t("prov_calculated")],
      [this._t("savSaved"), b.valid ? `${m3(b.saved_m3)}${b.saved_low != null ? ` (${this._fmtNumber(b.saved_low, 0)} tot ${this._fmtNumber(b.saved_high, 0)})` : ""}` : "–", this._t("prov_estimated")],
    ];
    const pred = b.predicted?.value;
    if (pred != null) rows.push([this._t("savPredicted"), this._money(pred, entry.currency, 0) + " / " + this._t("yearShort"), this._t("prov_estimated")]);
    const note = b.note ? `<p class="${b.valid ? "muted" : "warnline"}">${esc(this._t("savNote_" + b.note))}</p>` : "";
    return `<h4>${esc(this._t("savTitle").replace("{d}", b.days))}</h4>${rows.map(([k, v, p]) => `<div class="metric static"><span class="mlabel">${esc(k)} <span class="muted">(${esc(p)})</span></span><span class="mvalue">${esc(v)}</span></div>`).join("")}${note}<p class="muted">${esc(this._t("savHelp"))}</p>`;
  }

  _referenceBlock(entry) {
    const refs = entry.result?.references || [];
    const from = entry.result?.reference_from;
    const date = (v) => (v ? new Date(v).toLocaleDateString(this._lang, { day: "numeric", month: "short", year: "numeric" }) : "–");
    const row = (r) => `
      <details class="metric ${r.active ? "" : "muted"}"><summary><span class="mlabel">${esc(r.active ? this._t("refActive") : this._t("refOld"))} · ${esc(r.id)}</span><span class="mvalue">${esc(date(r.period_from))} – ${esc(date(r.period_until))}</span></summary>
        <div class="mhelp"><p>${esc(this._t("refParams").replace("{l}", this._fmtNumber(r.limit, 1)).replace("{b}", this._fmtNumber(r.base, 2)).replace("{s}", this._fmtNumber(r.slope, 3)))}</p>
        <p>${esc(this._t("refQuality").replace("{d}", r.days ?? "–").replace("{r2}", r.r_squared != null ? this._fmtNumber(r.r_squared, 2) : "–").replace("{v}", r.validation_error_pct != null ? Math.round(r.validation_error_pct) : "–").replace("{e}", r.rmse_m3_per_day != null ? this._fmtNumber(r.rmse_m3_per_day, 2) : "–"))}</p>
        <p>${esc(this._t(r.heating_behaviour?.control_active_during_period ? "refDuringControl" : "refBeforeControl"))}${r.heating_behaviour?.demand_hours_per_day != null ? " " + esc(this._t("refDemand").replace("{h}", this._fmtNumber(r.heating_behaviour.demand_hours_per_day, 1))) : ""}</p>
        <p class="muted">${esc(this._t("refCreated").replace("{c}", r.created_at ? date(r.created_at) : this._t("refUnknownDate")))}${r.replaced_at ? " · " + esc(this._t("refReplaced").replace("{d}", date(r.replaced_at)).replace("{r}", r.replaced_reason || "")) : ""}</p></div></details>`;
    return `
      <h2>${esc(this._t("refTitle"))}</h2>
      <div class="card">
        <p class="muted">${esc(this._t("refHelp"))}</p>
        ${refs.length ? refs.slice().reverse().map(row).join("") : `<p class="muted">${esc(this._t("refNone"))}</p>`}
        ${from ? `<p class="okline">${esc(this._t("refLearning").replace("{d}", date(from)))}</p>` : ""}
        ${this._savingsBlock(entry)}
        <button class="zbtn" data-ref-reset="1">${esc(this._t("refReset"))}</button>
      </div>`;
  }

  /** Boiler starts this week against before control (analytics/use_week.py). */
  _startsLine(st) {
    if (!st || st.status === "no_comparison") return "";
    const n = (x, d = 1) => this._fmtNumber(x, d);
    if (st.status === "too_few_days") return `<p class="kexplain muted small">${esc(this._t("stFew").replace("{w}", st.week_days).replace("{b}", st.before_days))}</p>`;
    let text;
    if (st.difference_pct != null) {
      const pct = `${st.difference_pct > 0 ? "+" : ""}${st.difference_pct}%`;
      text = this._t("stLine").replace("{w}", n(st.week_per_degree_day)).replace("{b}", n(st.before_per_degree_day)).replace("{pct}", pct);
    } else {
      text = this._t("stLineNoDd");
    }
    text = text.replace("{wd}", n(st.week_per_day)).replace("{bd}", n(st.before_per_day));
    return `<p class="kexplain">${esc(text)}</p>`;
  }

  /** The items that explain this week's difference (analytics/difference.py). */
  _diffBreakdown() {
    const df = this._data?.entries?.[0]?.result?.difference;
    if (!df || df.status !== "ok") return "";
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const m3 = (x) => (x == null ? "" : ` <b>${x > 0 ? "+" : ""}${esc(n(x))} m³</b>`);
    const lines = df.items.map((i) => {
      if (i.kind === "hot_water") return `<li>${esc(this._t("dfHotWater").replace("{b}", n(i.per_day_before, 2)).replace("{w}", n(i.per_day_week, 2)))}${m3(i.gas_m3)}</li>`;
      const text = this._t("dfRoom").replace("{name}", i.name).replace("{hb}", n(i.hours_per_day_before)).replace("{hw}", n(i.hours_per_day_week))
        .replace("{tb}", n(i.temperature_before)).replace("{tw}", n(i.temperature_week));
      return `<li>${esc(text)}${m3(i.gas_m3)}</li>`;
    });
    if (Math.abs(df.rest_m3) >= 0.05) lines.push(`<li class="muted">${esc(this._t("dfRest").replace("{r}", `${df.rest_m3 > 0 ? "+" : ""}${n(df.rest_m3)} m³`))}</li>`);
    const missing = (df.missing || []).map((x) => (x === "hot_water" ? this._t("dfHotWaterName") : x));
    return `<div class="kexplain dfbox"><b>${esc(this._t("dfTitle"))}</b><ul>${lines.join("")}</ul>
      ${missing.length ? `<p class="muted small">${esc(this._t("dfMissing").replace("{list}", missing.join(", ")))}</p>` : ""}
      <p class="muted small">${esc(this._t(df.divided_by_hours ? "dfNote" : "dfNotDivided").replace("{h}", `${df.heating_difference_m3 > 0 ? "+" : ""}${n(df.heating_difference_m3)} m³`))}</p></div>`;
  }

  /** Overview tile: this week's gas against the home's own model, in the same weather. */
  _useWeekTile(uw) {
    const pct = uw.difference_pct;
    let main = this._t("uwSame");
    if (pct != null && Math.abs(pct) >= 5) main = this._t(pct > 0 ? "uwMore" : "uwLess").replace("{pct}", Math.abs(pct));
    if (uw.within_margin && pct != null && Math.abs(pct) >= 5) main += this._t("uwSpread");
    const cls = uw.within_margin || pct == null ? "" : pct >= 15 ? "bad" : pct <= -5 ? "good" : "";
    const day = (iso) => new Date(iso + "T12:00:00").toLocaleDateString(this._lang, { weekday: "short", day: "numeric", month: "short" });
    const n = (x, d = 1) => this._fmtNumber(x, d);
    const m = uw.model || {};
    const explain = this._t("uwExplain")
      .replace("{from}", day(uw.week_from)).replace("{until}", day(uw.week_until))
      .replace("{m}", n(uw.measured_m3)).replace("{e}", n(uw.expected_m3))
      .replace("{f}", n(uw.expected_fixed_m3)).replace("{h}", n(uw.expected_heating_m3))
      .replace("{d}", (uw.difference_m3 > 0 ? "+" : "") + n(uw.difference_m3)).replace("{mg}", n(uw.margin_m3))
      .replace("{mfrom}", uw.model_from ? day(uw.model_from) : "–").replace("{muntil}", uw.model_until ? day(uw.model_until) : "–")
      .replace("{b}", n(m.base, 2)).replace("{s}", n(m.slope, 3)).replace("{l}", n(m.limit, 1));
    const rows = (uw.rows || []).map((r) => this._t("uwDay").replace("{day}", day(r.day)).replace("{g}", n(r.gas)).replace("{e}", n(r.expected)).replace("{o}", n(r.outdoor)));
    return `<details class="kpi ${cls} kpiwide"><summary><div class="klabel"><ha-icon icon="mdi:fire"></ha-icon>${esc(this._t("uwTitle"))}</div><div class="kvalue">${esc(main)}</div><div class="ksub">${esc(this._t("uwSub_" + (uw.method || "before_week")))} <span class="kmore">${esc(this._t("whatMeans"))}</span></div></summary><p class="kexplain">${esc(explain)}</p><ul class="kexplain uwdays">${rows.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>${this._diffBreakdown()}${this._startsLine(uw.starts)}</details>`;
  }

  /** This home in a normal year next to similar households (CBS). */
  _benchmarkBlock(entry) {
    const b = entry.result?.benchmark;
    if (!b || b.status === "not_gas") return "";
    const head = `<h2>${esc(this._t("bmTitle"))}</h2>`;
    if (b.status === "no_profile") return `${head}<div class="card"><p class="muted">${esc(this._t("bmNoProfile"))}</p></div>`;
    if (b.status === "no_model") return `${head}<div class="card"><p class="muted">${esc(this._t("bmNoModel"))}</p></div>`;
    const m3 = (v) => `${this._fmtNumber(v, 0)} m³`;
    const label = (BM_PROFILES[this._lang] || BM_PROFILES.en)[b.profile] || b.profile;
    const rows = [];
    if (b.home_now_m3 != null) rows.push([this._t("bmHome"), m3(b.home_now_m3), b.model_days ? this._t("bmHomeNote").replace("{d}", b.model_days) : ""]);
    if (b.home_before_m3 != null) rows.push([this._t("bmBefore"), m3(b.home_before_m3), ""]);
    rows.push([this._t("bmCbs").replace("{profile}", label).replace("{year}", b.cbs_year).replace("{prov}", b.cbs_provisional ? this._t("bmProv") : ""), m3(b.cbs_m3), ""]);
    const p = b.difference_pct ?? b.difference_before_pct;
    const verdict = p == null ? "" : Math.abs(p) < 5 ? this._t("bmSame") : this._t(p < 0 ? "bmLess" : "bmMore").replace("{p}", Math.abs(p));
    const unsure = b.validation_error_pct != null && b.validation_error_pct > 35 ? this._t("bmUncertain").replace("{v}", Math.round(b.validation_error_pct)) : "";
    return `${head}<div class="card bm">
      ${rows.map(([l, v, n]) => `<div class="metric static"><span class="mlabel">${esc(l)}${n ? `<br><small class="muted">${esc(n)}</small>` : ""}</span><span class="mvalue">${esc(v)}</span></div>`).join("")}
      ${verdict ? `<p><b>${esc(verdict)}</b></p>` : ""}
      ${unsure ? `<p class="warnline">${esc(unsure)}</p>` : ""}
      <p class="muted small">${esc(this._t("bmExplain").replace("{dd}", this._fmtNumber(b.normal_degree_days ?? 0, 0)))}</p>
      <p class="muted small">${esc(b.source || "")}</p>
    </div>`;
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
      ${this._referenceBlock(entry)}
      ${this._benchmarkBlock(entry)}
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
        boiler: () => this._boilerTab(entry),
        settings: () => this._settingsTab(entry),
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
      <nav class="tabs">${["overview", "rooms", "control", "boiler", "settings", "details"].map((t) => `<button class="tab ${(this._tab || "overview") === t ? "act" : ""}" data-tab="${t}">${esc(this._t("tab_" + t))}</button>`).join("")}</nav>
      <div class="content ${["overview", "control", "rooms", "boiler"].includes(this._tab || "overview") ? "wide" : ""}">${body}</div>
      ${entry ? this._modalHtml(entry) : ""}`;
    this._updateMenuButton();
    for (const room of entry?.rooms || []) if (this._openRooms.has(room.room_id)) this._bindChart(room);
    this.shadowRoot.querySelector(".refresh")?.addEventListener("click", () => this._refresh());
    this.shadowRoot.querySelectorAll("[data-tab], [data-room-link]").forEach((el) => {
      if (el.matches("input, [data-act]")) return;
      el.addEventListener("click", () => {
        const room = el.dataset.roomLink;
        this._tab = room ? "rooms" : el.dataset.tab;
        if (room) this._selRoom = room;
        try { localStorage.setItem("ho_tab", this._tab); } catch (e) { /* ignore */ }
        this._render();
        if (room) window.scrollTo?.({ top: 0 });
      });
    });
    this.shadowRoot.querySelectorAll("input.showall").forEach((el) => el.addEventListener("change", () => {
      this._showAll = el.checked;
      try { localStorage.setItem("ho_show_all", this._showAll ? "1" : "0"); } catch (e) { /* ignore */ }
      this._render();
    }));
    this.shadowRoot.querySelectorAll("[data-act]").forEach((el) => {
      const ev = el.tagName === "INPUT" || el.tagName === "SELECT" ? "change" : "click";
      el.addEventListener(ev, (e) => {
        e.stopPropagation();
        if (el.tagName === "BUTTON") e.preventDefault();
        this._act(el);
      });
    });
    const root = this.shadowRoot;
    root.querySelectorAll("[data-modal]").forEach((el) => el.addEventListener("click", (e) => {
      e.stopPropagation();
      this._modal = { kind: el.dataset.modal, room: el.dataset.room, tab: el.dataset.mtab || "temps" };
      this._render();
    }));
    root.querySelectorAll("[data-mtab-switch]").forEach((el) => el.addEventListener("click", () => {
      this._modal = { ...this._modal, tab: el.dataset.mtabSwitch };
      this._render();
    }));
    root.querySelectorAll("[data-close-modal]").forEach((el) => el.addEventListener("click", (e) => {
      if (e.target !== el && !el.matches("button")) return; // clicks inside the dialog do not close it
      this._closeModal();
    }));
    root.querySelectorAll("[data-dismiss]").forEach((el) => el.addEventListener("click", async (e) => {
      e.preventDefault();
      const msg = { type: "heating_optimizer/dismiss", key: el.dataset.dismiss };
      if (el.dataset.forever) msg.forever = true;
      else if (Number(el.dataset.days) > 0) msg.days = Number(el.dataset.days);
      try {
        await this._hass.callWS(msg);
      } catch (err) {
        this._error = err?.message || String(err);
      }
      this._dataKey = null;
      await this._load();
    }));
    root.querySelectorAll("[data-room-edit]").forEach((el) => el.addEventListener("click", () => this._openRoomEditor(el.dataset.roomEdit || null)));
    if (this._modal?.kind === "roomedit") this._bindRoomEditor(root);
    if (this._modal?.kind === "boiler") this._bindBoilerEditor(root);
    root.querySelectorAll("[data-mf-del]").forEach((el) => el.addEventListener("click", async () => {
      if (!window.confirm(this._t("mfDeleteConfirm"))) return;
      const b = { ...(this._boiler?.boiler || {}) };
      b.max_flow_history = (b.max_flow_history || []).filter((h) => h.date !== el.dataset.mfDel);
      if (!b.max_flow_history.length) delete b.max_flow_history;
      try { await this._hass.callWS({ type: "heating_optimizer/boiler_save", boiler: b }); } catch (err) { this._error = err?.message || String(err); }
      await this._loadBoiler(true);
    }));
    root.querySelectorAll("[data-mf-add]").forEach((el) => el.addEventListener("click", async () => {
      const v = Number(root.querySelector("[data-mf-new]")?.value);
      if (!Number.isFinite(v) || v < 25 || v > 90) return;
      const b = { ...(this._boiler?.boiler || {}) };
      const today = new Date();
      const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
      b.max_flow_history = [...(b.max_flow_history || []).filter((h) => h.date !== iso), { date: iso, value: v }];
      try { await this._hass.callWS({ type: "heating_optimizer/boiler_save", boiler: b }); } catch (err) { this._error = err?.message || String(err); }
      await this._loadBoiler(true);
    }));
    root.querySelectorAll("[data-ref-reset]").forEach((el) => el.addEventListener("click", async () => {
      const reason = window.prompt(this._t("refResetAsk"));
      if (!reason || reason.trim().length < 3) return;
      try { await this._hass.callWS({ type: "heating_optimizer/reference_reset", reason: reason.trim() }); } catch (err) { this._error = err?.message || String(err); }
      await this._load();
    }));
    root.querySelectorAll("[data-boiler-suggest]").forEach((el) => el.addEventListener("click", () => {
      // Opens the editor with the suggestion filled in; nothing is saved until the user saves.
      this._bedit = { ...(this._boiler?.boiler || {}), burner_threshold: Number(el.dataset.boilerSuggest), burner_off_threshold: "" };
      this._modal = { kind: "boiler" };
      this._render();
    }));
    root.querySelectorAll("[data-boiler-edit]").forEach((el) => el.addEventListener("click", () => {
      this._bedit = { ...(this._boiler?.boiler || {}) };
      this._modal = { kind: "boiler" };
      this._render();
      this._loadImages();
    }));
    root.querySelectorAll("[data-notify-type]").forEach((el) => el.addEventListener("change", async () => {
      const types = [...root.querySelectorAll("[data-notify-type]")].filter((x) => x.checked).map((x) => x.dataset.notifyType);
      try { await this._hass.callWS({ type: "heating_optimizer/set_notify", types }); } catch (err) { this._error = err?.message || String(err); }
      this._dataKey = null;
      await this._load();
    }));
    root.querySelectorAll("[data-test-notify]").forEach((el) => el.addEventListener("click", async () => {
      el.disabled = true;
      try {
        await this._hass.callWS({ type: "heating_optimizer/test_notify" });
        el.textContent = this._t("testSent");
      } catch (err) {
        el.textContent = err?.message || String(err);
      }
    }));
    root.querySelectorAll("[data-toggle-hidden]").forEach((el) => el.addEventListener("click", () => {
      this._showHidden = !this._showHidden;
      this._render();
    }));
    this.shadowRoot.querySelectorAll("details.sched").forEach((el) => {
      el.addEventListener("toggle", () => {
        if (el.open) this._openSched.add(el.dataset.schedRoom);
        else this._openSched.delete(el.dataset.schedRoom);
      });
    });
    this.shadowRoot.querySelectorAll("[data-room-select]").forEach((el) => el.addEventListener("click", () => {
      this._selRoom = el.dataset.roomSelect;
      this._render();
    }));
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
  /* ---------- boiler tab (0.18.0-beta.12) ---------- */
  .bkgrid { display: grid; gap: 14px; grid-template-columns: minmax(0, 1fr); margin: 12px 0 14px; align-items: start; }
  .bkrow { display: flex; align-items: center; gap: 14px; }
  .bkpic { width: 58px; height: 58px; border-radius: 16px; background: rgba(245,124,0,.13); display: grid; place-items: center; object-fit: cover; flex: none; color: #e86f00; }
  .bkpic ha-icon { --mdc-icon-size: 32px; }
  .bktext { flex: 1; min-width: 0; } .bktext .omid { margin-top: 0; }
  .bkline { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-top: 12px; }
  .bkline .opill { margin: 0; }
  .bktl { position: relative; height: 26px; border-radius: 8px; background: rgba(127,127,127,.1); margin-top: 12px; overflow: hidden; }
  .bktl i { position: absolute; top: 0; bottom: 0; }
  .bktl i.p { background: rgba(127,127,127,.35); }
  .bktl i.b { background: #f57c00; }
  .bkticks { display: flex; justify-content: space-between; font-size: 10.5px; color: var(--secondary-text-color, #666b72); margin: 4px 0 8px; }
  .bktiles { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
  .bktiles .ovcard { padding: 14px; }
  .bkdonut { display: flex; align-items: center; gap: 16px; margin-top: 8px; }
  .bkmore { padding: 12px 16px; }
  @media (min-width: 1000px) {
    .bkgrid { grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); grid-template-areas: "hero donut" "tl tl" "tiles tiles"; }
    .bk-hero { grid-area: hero; } .bk-tl { grid-area: tl; } .bk-tiles { grid-area: tiles; } .bk-donut { grid-area: donut; }
    .bktiles { grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); }
  }
  /* ---------- rooms tab (0.18.0-beta.12) ---------- */
  .rsel { display: flex; gap: 8px; overflow-x: auto; padding: 10px 2px 4px; margin-bottom: 10px; scrollbar-width: none; }
  .rselbtn { font: inherit; font-size: 14px; display: inline-flex; gap: 8px; align-items: baseline; white-space: nowrap; border: 1px solid var(--divider-color, #e3e5e8); background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121); border-radius: 999px; padding: 8px 14px; cursor: pointer; }
  .rselbtn span { color: var(--secondary-text-color, #666b72); font-size: 13px; }
  .rselbtn.act { background: var(--primary-color, #03a9f4); border-color: var(--primary-color, #03a9f4); color: #fff; font-weight: 600; }
  .rselbtn.act span { color: rgba(255,255,255,.85); }
  details.room.ovcard { margin: 0 0 14px; padding: 16px; }
  details.room.ovcard > summary { list-style: none; cursor: default; }
  details.room.ovcard > summary::-webkit-details-marker { display: none; }
  details.room.ovcard .rtitle { display: flex; align-items: center; gap: 10px; }
  details.room.ovcard .rname { font-size: 20px; font-weight: 600; }
  details.room.ovcard .live { margin-top: 12px; }
  .rgrid { display: grid; gap: 14px; grid-template-columns: minmax(0, 1fr); align-items: start; }
  .rg-side { display: grid; gap: 14px; min-width: 0; }
  .rg-chart .chartbox { margin-top: 8px; }
  .rg-chart .hint, .rg-chart .charttitle { display: none; }
  .rfacts { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px; }
  .rfact { background: rgba(127,127,127,.07); border-radius: 14px; padding: 10px 12px; min-width: 0; }
  .rfact .olabel { font-size: 12px; }
  .rfv { font-size: 18px; font-weight: 700; margin-top: 4px; }
  .rprog { height: 8px; border-radius: 6px; background: rgba(127,127,127,.15); overflow: hidden; margin: 12px 0 6px; }
  .rprog i { display: block; height: 100%; background: var(--primary-color, #03a9f4); border-radius: 6px; }
  .rctext { font-size: 13.5px; margin: 8px 0 0; }
  .rall { margin-top: 14px; }
  .rall > summary { cursor: pointer; padding: 2px 0; }
  .rg-side .advice, .rg-side .card { margin: 0; }
  @media (min-width: 1000px) { .rgrid { grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); } }
  /* ---------- control tab (0.18.0-beta.12) ---------- */
  .content.wide .ctltop { margin-top: 10px; }
  .ctlsegs { display: flex; flex-wrap: wrap; gap: 14px 24px; align-items: flex-end; }
  .ctlsegs .segs { margin: 6px 0 0; display: inline-flex; gap: 2px; padding: 3px; border: none; border-radius: 12px; background: rgba(127,127,127,.14); }
  .ctlsegs .seg { border-radius: 9px; padding: 7px 16px; color: var(--secondary-text-color, #666b72); font-weight: 500; }
  .ctlsegs .seg.act, .ctlsegs .seg.act.off, .ctlsegs .seg.act.shadow, .ctlsegs .seg.act.active { background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121); font-weight: 600; box-shadow: 0 1px 3px rgba(0,0,0,.15); }
  .ctlsegs .iconbtn.big { margin-left: auto; }
  .ctlgrid { display: grid; gap: 14px; grid-template-columns: minmax(0, 1fr); margin: 14px 0; align-items: start; }
  .rcard.ovcard { margin: 0; }
  .rcard .rchead { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .rcard .rcname { font-size: 15px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .rcard .rcright { margin-left: auto; display: flex; align-items: center; gap: 8px; flex: none; }
  .rcard .rcright .opill { margin: 0; }
  .rcard .rcright .opill ha-icon { --mdc-icon-size: 15px; }
  .rcmain { display: grid; grid-template-columns: 110px minmax(0, 1fr); gap: 14px; align-items: center; margin-top: 8px; }
  .rcside .rctarget { display: block; }
  .rcstep { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin: 6px 0 8px; }
  .rcstep b { font-size: 26px; font-weight: 700; letter-spacing: -.5px; }
  .rcstep .stepbtn { width: 42px; height: 42px; font-size: 22px; margin: 0; border: 1.5px solid var(--divider-color, #e3e5e8); }
  .rcstrip { position: relative; height: 10px; border-radius: 6px; background: #cfe2f6; margin-top: 12px; overflow: hidden; }
  .rcstrip i { position: absolute; top: 0; bottom: 0; background: #ffc58a; }
  .rcstrip span { position: absolute; top: 0; bottom: 0; width: 3px; margin-left: -1px; background: var(--primary-text-color, #212121); border-radius: 2px; }
  .rcticks { display: flex; justify-content: space-between; font-size: 10.5px; color: var(--secondary-text-color, #666b72); margin-top: 3px; }
  .rcwarn { display: flex; gap: 10px; align-items: flex-start; margin-top: 12px; padding: 10px 12px; border-radius: 12px; background: rgba(217,138,0,.13); font-size: 13px; }
  .rcwarn ha-icon { color: #c47a00; flex: none; }
  .rcard.alert { border-color: rgba(217,138,0,.55); }
  .rcard.off { padding: 12px 16px; }
  .rcoff { margin-top: 4px; display: flex; gap: 8px; align-items: baseline; }
  .rcoff b { font-size: 18px; }
  .rcwhy { margin-top: 10px; font-size: 11.5px; color: var(--secondary-text-color, #666b72); }
  @media (min-width: 700px) { .ctlgrid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (min-width: 1100px) { .ctlgrid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  /* ---------- overview (0.18.0-beta.11): graphic cards, text behind (i) ---------- */
  .content.wide { max-width: 1240px; }
  .ovstatus { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 4px; }
  .ovgrid { display: grid; gap: 14px; grid-template-columns: minmax(0, 1fr); margin: 10px 0 14px; align-items: start; }
  .ovcard { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, #e3e5e8); border-radius: 18px; padding: 16px; box-shadow: var(--ha-card-box-shadow, none); min-width: 0; }
  .ovtiles { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; min-width: 0; }
  .ovtiles .ovcard { padding: 14px; }
  .oinfo > summary { list-style: none; display: flex; align-items: center; gap: 8px; cursor: pointer; }
  .oinfo > summary::-webkit-details-marker { display: none; }
  .olabel { font-size: 13px; color: var(--secondary-text-color, #666b72); flex: 1; min-width: 0; }
  .ibtn { width: 18px; height: 18px; border-radius: 50%; border: 1.5px solid var(--secondary-text-color, #666b72); color: var(--secondary-text-color, #666b72); font: 700 11px/1 Roboto, sans-serif; display: inline-grid; place-items: center; flex: none; opacity: .7; }
  .oinfo[open] .ibtn { background: var(--primary-color, #03a9f4); border-color: var(--primary-color, #03a9f4); color: #fff; opacity: 1; }
  .oexplain { font-size: 13.5px; line-height: 1.45; margin: 10px 0 4px; padding: 10px 12px; border-radius: 12px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .oexplain p { margin: 4px 0; } .oexplain ul { margin: 6px 0; padding-left: 18px; }
  .obigrow { display: flex; align-items: flex-end; gap: 14px; flex-wrap: wrap; margin-top: 10px; }
  .obig { font-size: 44px; font-weight: 700; letter-spacing: -1px; line-height: 1; }
  .omid { font-size: 26px; font-weight: 700; letter-spacing: -.5px; line-height: 1.1; margin-top: 8px; }
  .osub { font-size: 12.5px; color: var(--secondary-text-color, #666b72); line-height: 1.35; }
  .tone-txt-bad { color: var(--error-color, #d64545); } .tone-txt-good { color: var(--success-color, #2e9d5b); }
  .opill { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 999px; margin-top: 8px; white-space: nowrap; }
  .opill.bad { background: rgba(214,69,69,.13); color: var(--error-color, #d64545); }
  .opill.good { background: rgba(46,157,91,.14); color: var(--success-color, #2e9d5b); }
  .opill.heat { background: rgba(245,124,0,.14); color: #e86f00; }
  .opill.mute { background: rgba(127,127,127,.12); color: var(--secondary-text-color, #666b72); }
  .opill.warn { background: rgba(217,138,0,.15); color: #c47a00; }
  .obigrow .opill { margin: 0 0 4px auto; }
  .osince { border-top: 1px solid var(--divider-color, rgba(127,127,127,.25)); margin-top: 14px; padding-top: 12px; }
  .odays summary { cursor: pointer; margin-top: 6px; }
  .odays ul { margin: 6px 0 0; padding-left: 18px; font-size: 13px; }
  .wchart { position: relative; display: flex; gap: 8px; height: 140px; margin: 16px 0 24px 34px; }
  .wgrid { position: absolute; inset: 0 0 0 -34px; pointer-events: none; }
  .wgrid span { position: absolute; left: 0; right: 0; border-top: 1px solid var(--divider-color, #e3e5e8); font-size: 10px; color: var(--secondary-text-color, #666b72); padding-top: 1px; }
  .wcol { flex: 1; position: relative; min-width: 0; }
  .wbar { position: absolute; bottom: 0; left: 12%; right: 12%; border-radius: 7px 7px 4px 4px; background: #f57c00; }
  .wbar.before { background: rgba(127,127,127,.32); }
  .wexp { position: absolute; left: 3%; right: 3%; height: 3px; background: var(--primary-text-color, #212121); border-radius: 2px; }
  .wday { position: absolute; bottom: -19px; left: 0; right: 0; text-align: center; font-size: 11px; color: var(--secondary-text-color, #666b72); }
  .olegend { display: flex; flex-wrap: wrap; gap: 12px; font-size: 11.5px; color: var(--secondary-text-color, #666b72); }
  .olegend b { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; vertical-align: -1px; }
  .dbar { display: grid; grid-template-columns: minmax(70px, 34%) 1fr 52px; align-items: center; gap: 8px; font-size: 13px; margin: 8px 0; }
  .dbar .dn { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .dbar .dt { height: 10px; background: rgba(127,127,127,.12); border-radius: 6px; position: relative; }
  .dbar .df { position: absolute; top: 0; bottom: 0; border-radius: 6px; }
  .dbar .dv { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }
  .bmrow { display: flex; justify-content: space-between; gap: 10px; font-size: 12.5px; color: var(--secondary-text-color, #666b72); margin: 10px 0 5px; }
  .bmrow b { color: var(--primary-text-color, #212121); white-space: nowrap; }
  .bmt { height: 10px; background: rgba(127,127,127,.12); border-radius: 6px; overflow: hidden; }
  .bmt i { display: block; height: 100%; border-radius: 6px; }
  .ovrooms { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .ovroom { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, #e3e5e8); border-radius: 16px; padding: 12px; cursor: pointer; min-width: 0; }
  .ovroom .rh { display: flex; align-items: center; gap: 6px; font-size: 13.5px; font-weight: 600; min-width: 0; }
  .ovroom .rh .rn { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ovroom .rh .opill { margin: 0 0 0 auto; padding: 2px 7px; }
  .ovroom .rh .opill ha-icon { --mdc-icon-size: 15px; }
  .ovroom .rt { font-size: 27px; font-weight: 700; letter-spacing: -.5px; margin-top: 6px; }
  .ovroom .rt small { font-size: 14px; color: var(--secondary-text-color, #666b72); font-weight: 500; }
  .ovroom .rg { font-size: 12px; color: var(--secondary-text-color, #666b72); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ovsec { font-size: 13px; color: var(--secondary-text-color, #666b72); margin: 4px 4px -6px; }
  .hero.compact { margin: 0; border-radius: 18px; }
  .hero.compact .hverdict { font-size: 17px; }
  @media (min-width: 700px) {
    .ovgrid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
    .ov-hero, .ov-bench, .ov-rooms, .ov-score { grid-column: 1 / -1; }
    .ovrooms { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .obig { font-size: 52px; }
    .wchart { height: 170px; }
  }
  @media (min-width: 1100px) {
    .ovgrid { grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr); grid-template-areas: "hero where" "hero tiles" "bench rooms" "score rooms"; }
    .ov-hero { grid-area: hero; } .ov-where { grid-area: where; } .ov-tiles { grid-area: tiles; } .ov-bench { grid-area: bench; } .ov-rooms { grid-area: rooms; } .ov-score { grid-area: score; }
    .ov-hero, .ov-bench, .ov-rooms, .ov-score { grid-column: auto; }
    .ovrooms { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .wchart { height: 200px; }
  }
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
  .tile { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-radius: 12px; padding: 12px; min-width: 0; overflow-wrap: break-word; }
  .tlabel { font-size: 13px; color: var(--secondary-text-color); }
  .tvalue { font-size: 22px; margin: 4px 0; }
  .unknown { color: var(--secondary-text-color); font-style: italic; }
  .metric { border-bottom: 1px solid var(--divider-color); }
  .metric:last-child { border-bottom: none; }
  .metric summary, .metric.static { display: flex; align-items: center; gap: 6px 10px; padding: 10px 0; cursor: pointer; list-style: none; flex-wrap: wrap; min-width: 0; }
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
  .tags { display: inline-flex; gap: 6px; align-items: center; flex-wrap: wrap; min-width: 0; max-width: 100%; }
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
  .live { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; margin-top: 12px; }
  /* Status tones: calm neutral tiles, colour only on the status itself. */
  .tone-good { --tone: var(--success-color, #2e7d32); --tone-bg: rgba(46,125,50,.12); }
  .tone-warn { --tone: var(--warning-color, #e65100); --tone-bg: rgba(230,81,0,.12); }
  .tone-bad { --tone: var(--error-color, #c62828); --tone-bg: rgba(198,40,40,.12); }
  .tone-info { --tone: var(--primary-color, #1976d2); --tone-bg: rgba(25,118,210,.10); }
  .tone-muted { --tone: var(--secondary-text-color, #757575); --tone-bg: rgba(127,127,127,.12); }
  .stat { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, rgba(0,0,0,.12)); border-radius: 12px; padding: 10px 12px; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
  .slabel { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 500; color: var(--secondary-text-color); min-width: 0; }
  .slabel > span:last-child { min-width: 0; overflow-wrap: break-word; line-height: 1.2; }
  .sicon { flex: none; width: 26px; height: 26px; border-radius: 50%; display: inline-grid; place-items: center; background: var(--tone-bg); color: var(--tone); }
  .sicon ha-icon { --mdc-icon-size: 16px; display: block; }
  .svalue { font-size: 22px; font-weight: 600; line-height: 1.15; font-variant-numeric: tabular-nums; color: var(--primary-text-color); min-width: 0; overflow-wrap: break-word; }
  .svalue.small, .svtext { font-size: 16px; font-weight: 500; }
  .ssub { font-size: 12px; color: var(--secondary-text-color); overflow-wrap: break-word; }
  .pill { display: inline-flex; align-items: center; gap: 6px; align-self: flex-start; max-width: 100%; padding: 2px 9px 2px 8px; border-radius: 999px; background: var(--tone-bg); color: var(--tone); font-size: 12px; font-weight: 500; line-height: 18px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pill i { flex: none; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
  .rtitle .pill { margin-left: 4px; }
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
  .stepbtn { width: 30px; height: 30px; border-radius: 50%; border: 1px solid var(--divider-color); background: var(--card-background-color, #fff); color: var(--primary-text-color); font-size: 18px; line-height: 1; cursor: pointer; padding: 0; margin: 0 4px; touch-action: manipulation; }
  .stepbtn:active { background: var(--secondary-background-color); }
  .comfortadv { display: flex; gap: 10px; align-items: flex-start; background: rgba(76,175,80,.10); border-radius: 8px; padding: 8px 12px; margin: 8px 0; }
  .comfortadv p { margin: 2px 0 0; }
  .comfortadv ha-icon { color: var(--success-color, #4caf50); flex: none; }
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

  /* ---------- 0.9 dashboard ---------- */
  .hero { border-radius: 16px; padding: 16px; margin: 8px 0 12px; border: 1px solid var(--divider-color); background: var(--card-background-color, #fff); }
  .hero.good { background: linear-gradient(135deg, rgba(76,175,80,.16), rgba(76,175,80,.04)); }
  .hero.fair { background: linear-gradient(135deg, rgba(255,152,0,.16), rgba(255,152,0,.04)); }
  .hero.poor { background: linear-gradient(135deg, rgba(244,67,54,.16), rgba(244,67,54,.04)); }
  .hero.summer { background: linear-gradient(135deg, rgba(255,193,7,.18), rgba(255,193,7,.04)); }
  .htop { display: flex; gap: 16px; align-items: center; }
  .ring { position: relative; width: 76px; height: 76px; flex: none; display: grid; place-items: center; }
  .ring svg { position: absolute; inset: 0; transform: rotate(-90deg); }
  .ring circle { fill: none; stroke-width: 3.2; }
  .ring .trk { stroke: var(--divider-color); }
  .ring .val { stroke-linecap: round; stroke: var(--primary-color); }
  .ring.good .val { stroke: var(--success-color, #2e7d32); }
  .ring.fair .val { stroke: var(--warning-color, #ef6c00); }
  .ring.poor .val { stroke: var(--error-color, #c62828); }
  .ring span { font-size: 24px; font-weight: 600; }
  .ring ha-icon { --mdc-icon-size: 40px; color: var(--secondary-text-color); }
  .ring.summer ha-icon { color: #f9a825; }
  .htext { min-width: 0; }
  .warnline { color: var(--warning-color, #ef6c00); font-size: 13px; margin: 4px 0; }
  .hhow { margin-top: 8px; } .hhow summary { cursor: pointer; } .hhow li { margin: 4px 0; }
  .hverdict { font-size: 22px; font-weight: 600; line-height: 1.2; }
  .hsub { margin-top: 4px; font-size: 14px; color: var(--secondary-text-color); }
  .hchips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
  .hchip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; padding: 3px 10px; border-radius: 12px; background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); cursor: pointer; }
  .hchip ha-icon { --mdc-icon-size: 16px; }
  .hchip.warn { color: var(--warning-color, #ef6c00); }
  .hwhy { margin-top: 12px; font-size: 14px; }
  .hwhy summary { cursor: pointer; color: var(--primary-color); }
  .hwhy ul { list-style: none; padding: 0; margin: 8px 0; }
  .hwhy li { display: flex; gap: 8px; align-items: flex-start; padding: 4px 0; }
  .hwhy li span { flex: 1; }
  .hwhy li em { font-style: normal; color: var(--secondary-text-color); font-size: 12px; }
  .hwhy li ha-icon { --mdc-icon-size: 18px; }
  .hwhy li.neg ha-icon { color: var(--warning-color, #ef6c00); }
  .hwhy li.pos ha-icon { color: var(--success-color, #2e7d32); }
  .kpis { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap: 10px; margin-bottom: 12px; }
  .kpi { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-radius: 12px; padding: 10px 12px; min-width: 0; overflow-wrap: break-word; }
  .klabel { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--secondary-text-color); }
  .klabel ha-icon { --mdc-icon-size: 16px; }
  .kvalue { font-size: 22px; font-weight: 600; margin: 4px 0 2px; }
  .kvalue small { font-size: 13px; font-weight: normal; color: var(--secondary-text-color); }
  .ksub { font-size: 12px; color: var(--secondary-text-color); }
  .kpi.good .kvalue { color: var(--success-color, #2e7d32); }
  .kpi.bad .kvalue { color: var(--error-color, #c62828); }
  details.kpi summary { list-style: none; cursor: pointer; }
  details.kpi summary::-webkit-details-marker { display: none; }
  .kmore { color: var(--primary-color); white-space: nowrap; }
  .kexplain { font-size: 13px; line-height: 1.5; margin: 8px 0 2px; }
  details.kpi[open] { grid-column: 1 / -1; }
  .reassure { font-size: 14px; line-height: 1.5; }
  .reassure p { margin: 6px 0; }
  .rtitle2 { display: flex; gap: 8px; align-items: center; margin-top: 4px; }
  .sechead { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
  .sechead h2 { margin-bottom: 10px; }
  .count { display: inline-block; min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--primary-color); color: #fff; font-size: 13px; text-align: center; }
  .linkbtn { font: inherit; font-size: 13px; border: none; background: none; color: var(--primary-color); cursor: pointer; padding: 4px 0; }
  .todos { padding: 4px 12px; }
  .todo { border-bottom: 1px solid var(--divider-color); }
  .todo:last-child { border-bottom: none; }
  .todo summary { display: flex; align-items: center; gap: 10px; padding: 10px 0; cursor: pointer; list-style: none; }
  .todo summary::-webkit-details-marker { display: none; }
  .todo summary ha-icon { --mdc-icon-size: 20px; flex: none; }
  .todo.energy summary ha-icon { color: var(--warning-color, #ef6c00); }
  .todo.health summary ha-icon { color: #0288d1; }
  .todo.data summary ha-icon, .todo.info summary ha-icon { color: var(--secondary-text-color); }
  .todo.hidden { opacity: .55; }
  .ttitle { flex: 1; font-size: 14px; }
  .troom { font-weight: 600; margin-right: 6px; }
  .tkind { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color); }
  .tbody { padding: 0 0 12px 30px; font-size: 14px; line-height: 1.45; }
  .tbody p { margin: 4px 0; }
  .minis { grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }
  .live[data-compact] { display: flex; align-items: baseline; gap: 10px; margin-top: 4px; font-size: 14px; flex-wrap: wrap; }
  .live[data-compact] .cnow { font-size: 24px; font-weight: 300; }
  .live[data-compact] .ctarget { color: var(--secondary-text-color); }
  .live[data-compact] .rcstatus { margin-left: auto; }
  .ctlrow { display: flex; flex-wrap: wrap; gap: 8px 20px; align-items: flex-end; }
  .ctlrow .iconbtn.big { margin-left: auto; }
  .clabel { font-size: 12px; color: var(--secondary-text-color); margin-top: 6px; }
  .iconbtn { border: none; background: none; color: var(--secondary-text-color); cursor: pointer; padding: 4px; border-radius: 50%; display: inline-grid; place-items: center; }
  .iconbtn:hover { background: var(--secondary-background-color, #eee); color: var(--primary-text-color); }
  .rcards { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 10px; }
  .rcard { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color); border-radius: 14px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px; }
  .rcard.dim { opacity: .7; }
  .rchead { display: flex; align-items: center; gap: 8px; }
  .rcname { flex: 1; font-weight: 600; font-size: 16px; }
  .rcbody { display: flex; align-items: center; gap: 14px; }
  .rctemp { font-size: 34px; font-weight: 300; line-height: 1; }
  .rctemp small { font-size: 15px; margin-left: 2px; color: var(--secondary-text-color); }
  .rcside { display: grid; gap: 4px; font-size: 13px; }
  .rcstatus:not(.pill) { display: inline-flex; align-items: center; gap: 4px; color: var(--secondary-text-color); }
  .rcstatus ha-icon { --mdc-icon-size: 18px; }
  .rcstatus.heat { color: #e65100; }
  .rcstatus.hold { color: #f57c00; }
  .rctarget::first-letter { text-transform: uppercase; }
  .rcwhy { font-size: 12px; color: var(--secondary-text-color); }
  .rcfoot { display: flex; align-items: center; flex-wrap: wrap; gap: 6px 10px; font-size: 13px; }
  .rcfoot .chip { padding: 2px 10px; border-radius: 12px; background: var(--secondary-background-color, #eee); font-size: 12px; }
  .hcov { font-size: 13px; opacity: .85; margin: 2px 0 6px; }
  .covlist { list-style: none; padding: 0; }
  .covlist li { display: flex; gap: 6px; margin: 4px 0; }
  select.ent { width: 100%; min-height: 40px; font-size: 16px; }
  .echip .xbtn { min-width: 32px; min-height: 32px; }
  .rcfoot .chip.comfort, .rcfoot .chip.presence { background: rgba(76,175,80,.18); }
  .rcfoot .chip.preheat { background: rgba(255,152,0,.2); }
  .rcfoot .chip.window_open, .rcfoot .chip.thermostat_unavailable, .rcfoot .chip.no_effect { background: rgba(244,67,54,.16); }
  .rcicons { margin-left: auto; display: inline-flex; gap: 4px; color: var(--secondary-text-color); }
  .rcicons ha-icon { --mdc-icon-size: 18px; }
  .warnicon { color: var(--warning-color, #ef6c00); }
  .rmode { font: inherit; font-size: 12px; padding: 2px 4px; border-radius: 6px; border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color, #fff); color: inherit; }
  .sw { position: relative; display: inline-block; width: 36px; height: 20px; flex: none; }
  .sw input { opacity: 0; width: 0; height: 0; }
  .sw span { position: absolute; inset: 0; border-radius: 10px; background: var(--divider-color); transition: .2s; cursor: pointer; }
  .sw span::before { content: ""; position: absolute; width: 16px; height: 16px; left: 2px; top: 2px; border-radius: 50%; background: #fff; transition: .2s; box-shadow: 0 1px 2px rgba(0,0,0,.3); }
  .sw input:checked + span { background: var(--primary-color); }
  .sw input:checked + span::before { transform: translateX(16px); }
  .backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 10; display: grid; place-items: center; padding: 16px; }
  .modal { background: var(--card-background-color, #fff); color: var(--primary-text-color); border-radius: 16px; width: min(560px, 100%); max-height: calc(100vh - 32px); display: flex; flex-direction: column; box-shadow: 0 8px 32px rgba(0,0,0,.3); }
  .mhead { display: flex; align-items: center; justify-content: space-between; padding: 14px 16px 6px; font-size: 18px; }
  .mtabs { display: flex; gap: 2px; padding: 0 12px; border-bottom: 1px solid var(--divider-color); overflow-x: auto; }
  .mtab { font: inherit; font-size: 14px; border: none; background: none; color: var(--secondary-text-color); padding: 10px 10px; cursor: pointer; border-bottom: 2px solid transparent; white-space: nowrap; }
  .mtab.act { color: var(--primary-color); border-bottom-color: var(--primary-color); }
  .mbody { padding: 12px 16px 18px; overflow-y: auto; font-size: 14px; }
  .mbody .tgl { margin: 6px 0; display: flex; }
  .batlow { color: var(--error-color, #c62828); --mdc-icon-size: 20px; }
  .batok { color: var(--success-color, #2e7d32); --mdc-icon-size: 18px; }
  .openpulse { color: var(--error-color, #d32f2f); --mdc-icon-size: 20px; animation: openpulse 1.4s ease-in-out infinite; }
  @keyframes openpulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: .35; transform: scale(.9); } }
  @media (prefers-reduced-motion: reduce) { .openpulse { animation: none; } }
  .liveopen { display: inline-flex; vertical-align: middle; }
  .body14 { font-size: 14px; line-height: 1.5; }
  .setrow { display: flex; align-items: flex-start; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--divider-color); font-size: 14px; }
  .setrow input { margin-top: 3px; }
  .wins { list-style: none; padding: 0; margin: 6px 0; }
  .wins li { display: flex; align-items: center; gap: 6px; padding: 3px 0; }
  .wins ha-icon { --mdc-icon-size: 18px; color: var(--secondary-text-color); }
  @media (max-width: 480px) { .modal { width: 100%; max-height: 92vh; align-self: end; border-radius: 16px 16px 0 0; } .backdrop { padding: 0; } .hverdict { font-size: 19px; } .ring { width: 64px; height: 64px; } }

  .redit h4 { margin: 14px 0 4px; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color); }
  .frow { display: grid; grid-template-columns: minmax(110px, 38%) 1fr; gap: 8px; align-items: center; padding: 4px 0; font-size: 14px; }
  .frow.tgl { display: flex; }
  .frow input.ent, .frow select { font: inherit; font-size: 14px; padding: 5px 8px; border: 1px solid var(--divider-color); border-radius: 8px; background: var(--card-background-color, #fff); color: var(--primary-text-color); width: 100%; box-sizing: border-box; min-width: 0; }
  .fname { grid-column: 2; font-size: 12px; color: var(--secondary-text-color); margin-top: -4px; }
  .chips { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
  .chips input.ent { flex: 1; min-width: 120px; }
  .echip { display: inline-flex; align-items: center; font-size: 12px; padding: 1px 2px 1px 8px; border-radius: 12px; background: var(--secondary-background-color, #eee); }
  .more summary { cursor: pointer; color: var(--primary-color); margin: 12px 0 4px; font-size: 14px; }
  .zbtn.danger { color: var(--error-color, #c62828); border-color: var(--error-color, #c62828); margin-left: auto; }
  .okline { color: var(--success-color, #2e7d32); font-size: 14px; }
  .rlrow { display: flex; align-items: center; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid var(--divider-color); font-size: 15px; }
  @media (max-width: 480px) { .frow { grid-template-columns: 1fr; gap: 2px; } }

  .boiler .bhead { display: flex; gap: 12px; align-items: center; padding: 6px 0; }
  .bpic { width: 64px; height: 64px; object-fit: cover; border-radius: 10px; flex: none; background: var(--secondary-background-color, #eee); }
  .bpic.icon { display: grid; place-items: center; }
  .bpic.icon ha-icon { --mdc-icon-size: 36px; color: var(--secondary-text-color); }
  .btext { flex: 1; min-width: 0; }
  .bname { font-weight: 600; font-size: 16px; }
  .bstats { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; margin: 8px 0 2px; }
  .bstat { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, rgba(0,0,0,.12)); border-radius: 12px; padding: 10px 12px; font-size: 12px; display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .bstat span { color: var(--secondary-text-color); overflow-wrap: break-word; }
  .bstat .blabel { font-size: 13px; font-weight: 500; }
  h4.hpill { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .bstat b { font-size: 17px; font-weight: 600; line-height: 1.2; font-variant-numeric: tabular-nums; overflow-wrap: break-word; display: flex; align-items: baseline; gap: 7px; }
  .bstat .pill { color: var(--tone); }
  .vdot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--tone); transform: translateY(-1px); }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  details.fold { border-top: 1px solid var(--divider-color, rgba(0,0,0,.12)); }
  details.fold > summary { display: flex; align-items: center; gap: 10px; padding: 12px 0; cursor: pointer; list-style: none; }
  details.fold > summary::-webkit-details-marker { display: none; }
  details.fold > summary::after { content: ""; margin-left: auto; width: 8px; height: 8px; border-right: 2px solid var(--secondary-text-color, #727272); border-bottom: 2px solid var(--secondary-text-color, #727272); transform: rotate(45deg); transition: transform .15s; flex: none; }
  details.fold[open] > summary::after { transform: rotate(-135deg); }
  details.fold .ftitle { font-weight: 600; font-size: 15px; }
  details.fold .fval { color: var(--secondary-text-color); font-size: 14px; font-variant-numeric: tabular-nums; }
  details.fold .fbody { padding: 0 0 12px; }
  details.fold.inline { border-top: none; }
  details.fold.inline > summary { padding: 4px 0; }
  details.fold.inline .ftitle { font-weight: 500; font-size: 14px; color: var(--primary-color, #03a9f4); }
  details.card.fold { border-top: none; }
  details.card.fold > summary { padding: 4px 0; }
  .kpi.kboiler { cursor: pointer; display: flex; flex-direction: column; gap: 4px; }
  .kpi.kboiler .kvalue { display: flex; align-items: center; gap: 8px; }
  .kpi.kboiler .vdot { width: 10px; height: 10px; }
  .photopick { display: grid; gap: 6px; min-width: 0; }
  .bprev { width: 96px; height: 96px; object-fit: cover; border-radius: 10px; background: var(--secondary-background-color, #eee); }
  .zbtn.upl { display: inline-flex; align-items: center; gap: 6px; justify-self: start; cursor: pointer; }
  .zbtn.upl ha-icon { --mdc-icon-size: 18px; }
  .mft.weak td { color: var(--secondary-text-color); }
  .boiler h4 { margin: 14px 0 4px; }
  .boiler .mft { table-layout: fixed; }
  .boiler .mft td { overflow-wrap: break-word; vertical-align: top; }
  .boiler .mft td:nth-child(2) { text-align: right; padding-left: 8px; width: 30%; }
  .boiler .mft td:nth-child(3) { text-align: right; white-space: nowrap; padding-left: 8px; width: 22%; }
  .boiler .mft td[colspan] { text-align: left; width: auto; }
  .boiler ul { margin: 4px 0; padding-left: 18px; font-size: 14px; }

  .mft { width: 100%; border-collapse: collapse; font-size: 13px; margin: 4px 0; }
  .mft th { text-align: left; color: var(--secondary-text-color); font-weight: normal; border-bottom: 1px solid var(--divider-color); padding: 4px 0; }
  .mft td { padding: 4px 0; border-bottom: 1px solid var(--divider-color); }
`;

if (!customElements.get("heating-optimizer-panel")) {
  customElements.define("heating-optimizer-panel", HeatingOptimizerPanel);
}
