"""Home Assistant adapter: recorder history/statistics -> heating_core models.

Database load is kept low:

* One executor job per refresh that issues a single significant-states query
  for all entities and one statistics query per statistic type set.
* Detailed state history is limited to ``HISTORY_DAYS`` (and never more than
  the recorder keeps). Older periods use hourly long-term statistics, which
  the recorder already aggregates. Nothing is copied into our own storage.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.components.recorder import get_instance, history, statistics
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util

from ..const import HISTORY_DAYS, STATISTICS_DAYS
from ..heating_core.engine import HomeData, heating_hours_from_series
from ..heating_core.models.config import HomeConfig, RoomConfig
from ..heating_core.models.results import DataIssue, IssueSeverity
from ..heating_core.models.timeseries import Sample, TimeSeries
from ..heating_core.recommendations.rules import ComfortLimits
from ..heating_core.thermal.profile import RoomData
from ..heating_core.validation.quality import normalize_unit

_LOGGER = logging.getLogger(__name__)

HEATING_ACTIONS = {"heating", "preheating"}
BINARY_ON = {"on", "open", "true", "home", "detected"}

#: Units passed to the statistics API so the recorder converts for us.
STAT_UNITS = {"temperature": "°C", "volume": "m³", "energy": "kWh"}


def _float(value: Any) -> float | None:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return f if f == f else None  # NaN check


def _utc(dt: datetime) -> datetime:
    return dt.astimezone(UTC)


def numeric_series(name: str, states: list[State], unit: str | None) -> TimeSeries:
    samples: list[Sample] = []
    for st in states:
        value = None
        if st.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            raw = _float(st.state)
            if raw is not None:
                value, _ = normalize_unit(raw, unit)
        samples.append(Sample(_utc(st.last_changed), value))
    return TimeSeries(name, normalize_unit(0.0, unit)[1], samples)


def binary_series(name: str, states: list[State]) -> TimeSeries:
    samples: list[Sample] = []
    for st in states:
        if st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            samples.append(Sample(_utc(st.last_changed), None))
            continue
        num = _float(st.state)
        value = num > 0 if num is not None else st.state.lower() in BINARY_ON
        samples.append(Sample(_utc(st.last_changed), value))
    return TimeSeries(name, None, samples)


#: Words that mean "asking for heat" / "not asking" in a heat-demand entity.
#: Anything else (e.g. a Tado mode "HOME") is not a heat demand at all.
DEMAND_ON = {"on", "true", "heating", "heat"}
DEMAND_OFF = {"off", "false", "idle", "cooling", "fan"}


def demand_series(name: str, states: list[State]) -> TimeSeries:
    """Heat demand: a number above 0 (percentage) or on/heating. Other text is unknown."""
    samples: list[Sample] = []
    for st in states:
        num = _float(st.state)
        word = st.state.lower()
        value = num > 0 if num is not None else True if word in DEMAND_ON else False if word in DEMAND_OFF else None
        samples.append(Sample(_utc(st.last_changed), value))
    return TimeSeries(name, None, samples)


def climate_series(entity_id: str, states: list[State], unit: str | None) -> dict[str, TimeSeries]:
    """Split climate history into temperature, setpoint, action and humidity."""
    temp, sp, act, hum = [], [], [], []
    for st in states:
        t = _utc(st.last_updated)
        if st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            for lst in (temp, sp, act, hum):
                lst.append(Sample(t, None))
            continue
        cur = _float(st.attributes.get("current_temperature"))
        temp.append(Sample(t, normalize_unit(cur, unit)[0] if cur is not None else None))
        target = _float(st.attributes.get("temperature"))
        if st.state == "off" or target is None:
            sp.append(Sample(t, None))
        else:
            sp.append(Sample(t, normalize_unit(target, unit)[0]))
        action = st.attributes.get("hvac_action")
        act.append(Sample(t, None if action is None else action in HEATING_ACTIONS))
        hum.append(Sample(t, _float(st.attributes.get("current_humidity"))))

    def dedupe(samples: list[Sample]) -> list[Sample]:
        out: list[Sample] = []
        for s in samples:
            if out and out[-1].value == s.value:
                continue
            out.append(s)
        return out

    return {
        "temperature": TimeSeries(f"{entity_id}.current_temperature", "°C", dedupe(temp)),
        "setpoint": TimeSeries(f"{entity_id}.temperature", "°C", dedupe(sp)),
        "action": TimeSeries(f"{entity_id}.hvac_action", None, dedupe(act)),
        "humidity": TimeSeries(f"{entity_id}.current_humidity", "%", dedupe(hum)),
    }


def ventilation_level(state: State) -> float | None:
    """Map a ventilation entity's state to a number (higher = more ventilation)."""
    if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    domain = state.entity_id.split(".", 1)[0]
    if domain == "fan":
        if state.state == "off":
            return 0.0
        pct = _float(state.attributes.get("percentage"))
        return pct if pct is not None else 100.0
    if domain in ("input_select", "select"):
        options = state.attributes.get("options") or []
        return float(options.index(state.state)) if state.state in options else None
    if state.state in ("on", "off"):
        return 1.0 if state.state == "on" else 0.0
    return _float(state.state)


def ventilation_series(name: str, states: list[State]) -> TimeSeries:
    return TimeSeries(name, None, [Sample(_utc(st.last_changed), ventilation_level(st)) for st in states])


def stats_series(name: str, rows: list[dict[str, Any]], key: str, unit: str | None) -> TimeSeries:
    samples = []
    for row in rows:
        start = row.get("start")
        if start is None:
            continue
        when = (
            datetime.fromtimestamp(start, tz=UTC)
            if isinstance(start, (int, float))
            else _utc(start)
        )
        samples.append(Sample(when, _float(row.get(key))))
    return TimeSeries(name, unit, samples)


@dataclass(slots=True)
class FetchPlan:
    history_ids: set[str] = field(default_factory=set)
    attribute_ids: set[str] = field(default_factory=set)  # need attributes (climate)
    stat_mean_ids: set[str] = field(default_factory=set)
    stat_change_ids: set[str] = field(default_factory=set)


def build_plan(home: HomeConfig) -> FetchPlan:
    plan = FetchPlan()
    for room in home.rooms:
        if room.climate:
            plan.attribute_ids.add(room.climate)
        for ent in (room.temperature, room.target_temperature, room.heat_demand, room.humidity, room.power):
            if ent:
                plan.history_ids.add(ent)
        plan.history_ids.update(room.windows)
        if room.ventilation:
            # fan percentage / select options live in attributes
            plan.attribute_ids.add(room.ventilation)
        if room.temperature:
            plan.stat_mean_ids.add(room.temperature)
        if room.heat_demand:
            plan.stat_mean_ids.add(room.heat_demand)
    if home.outdoor_temperature:
        plan.history_ids.add(home.outdoor_temperature)
        plan.stat_mean_ids.add(home.outdoor_temperature)
    if home.gas_meter:
        plan.history_ids.add(home.gas_meter)
        plan.stat_change_ids.add(home.gas_meter)
    for ent in (home.gas_price_entity, home.electricity_price_entity):
        if ent:
            plan.history_ids.add(ent)
            plan.stat_mean_ids.add(ent)
    plan.history_ids -= plan.attribute_ids
    return plan


def _fetch_sync(
    hass: HomeAssistant, plan: FetchPlan, now: datetime, history_days: int
) -> tuple[dict[str, list[State]], dict[str, list[dict]], dict[str, list[dict]]]:
    start_hist = now - timedelta(days=history_days)
    start_stats = now - timedelta(days=STATISTICS_DAYS)
    states: dict[str, list[State]] = {}
    if plan.history_ids:
        states.update(
            history.get_significant_states(
                hass,
                start_hist,
                now,
                entity_ids=sorted(plan.history_ids),
                significant_changes_only=False,
                minimal_response=False,
                no_attributes=True,
            )
        )
    if plan.attribute_ids:
        states.update(
            history.get_significant_states(
                hass,
                start_hist,
                now,
                entity_ids=sorted(plan.attribute_ids),
                significant_changes_only=False,
                minimal_response=False,
                no_attributes=False,
            )
        )
    means: dict[str, list[dict]] = {}
    changes: dict[str, list[dict]] = {}
    if plan.stat_mean_ids:
        means = statistics.statistics_during_period(
            hass, start_stats, now, plan.stat_mean_ids, "hour", STAT_UNITS, {"mean"}
        )
    if plan.stat_change_ids:
        changes = statistics.statistics_during_period(
            hass, start_stats, now, plan.stat_change_ids, "hour", STAT_UNITS, {"change"}
        )
    return states, means, changes  # type: ignore[return-value]


def _history_days(hass: HomeAssistant) -> int:
    try:
        keep = int(get_instance(hass).keep_days)
    except (AttributeError, KeyError, TypeError, ValueError):
        keep = HISTORY_DAYS
    return max(1, min(HISTORY_DAYS, keep))


def _unit(hass: HomeAssistant, entity_id: str | None) -> str | None:
    if not entity_id:
        return None
    st = hass.states.get(entity_id)
    return st.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if st else None


def _price(
    hass: HomeAssistant,
    entity_id: str | None,
    fixed: float | None,
    states: dict[str, list[State]],
    means: dict[str, list[dict]],
) -> float | TimeSeries | None:
    if not entity_id:
        return fixed
    lt = stats_series(entity_id, means.get(entity_id, []), "mean", None)
    recent = numeric_series(entity_id, states.get(entity_id, []), None)
    first_recent = recent.start
    samples = [s for s in lt.samples if first_recent is None or s.time < first_recent]
    samples.extend(recent.samples)
    series = TimeSeries(entity_id, None, samples)
    if not series.numeric():
        return fixed
    return series


async def async_collect(
    hass: HomeAssistant, home: HomeConfig, comfort: ComfortLimits, season_degree_days: float
) -> HomeData:
    now = dt_util.utcnow()
    days = _history_days(hass)
    plan = build_plan(home)
    states, means, changes = await get_instance(hass).async_add_executor_job(
        _fetch_sync, hass, plan, now, days
    )
    window_start = now - timedelta(days=days)
    issues: list[DataIssue] = []

    def hist_num(entity_id: str | None) -> TimeSeries | None:
        if not entity_id:
            return None
        rows = states.get(entity_id)
        if not rows:
            issues.append(
                DataIssue("no_history", entity_id, IssueSeverity.WARNING, "No recorded history found")
            )
            return None
        return numeric_series(entity_id, rows, _unit(hass, entity_id))

    def hist_bool(entity_id: str | None) -> TimeSeries | None:
        if not entity_id:
            return None
        rows = states.get(entity_id)
        return binary_series(entity_id, rows) if rows else None

    outdoor = hist_num(home.outdoor_temperature)
    outdoor_hourly = (
        stats_series(home.outdoor_temperature, means.get(home.outdoor_temperature, []), "mean", "°C")
        if home.outdoor_temperature
        else None
    )
    if outdoor is None and outdoor_hourly is not None and outdoor_hourly.samples:
        outdoor = outdoor_hourly

    rooms: list[RoomData] = []
    demand_series: list[TimeSeries] = []
    lt_demand: list[TimeSeries] = []
    for rc in home.rooms:
        rooms.append(_room_data(hass, rc, states, means, outdoor, outdoor_hourly, window_start, now, issues))
        rooms[-1].insulation = home.building.insulation
        if rooms[-1].heating_active is not None:
            demand_series.append(rooms[-1].heating_active)
        if rc.heat_demand and rc.heat_demand in means:
            lt_demand.append(stats_series(rc.heat_demand, means[rc.heat_demand], "mean", "%"))

    active, known = heating_hours_from_series(demand_series, window_start, now)
    for ts in lt_demand:
        for t, v in ts.numeric():
            if t < window_start:
                known.add(t)
                if v > 0:
                    active.add(t)

    gas_meter = hist_num(home.gas_meter)
    gas_hourly: list[tuple[datetime, float]] = []
    if home.gas_meter:
        for t, v in stats_series(home.gas_meter, changes.get(home.gas_meter, []), "change", "m³").numeric():
            if v < 0:
                issues.append(
                    DataIssue("negative_change", home.gas_meter, IssueSeverity.WARNING, "Negative hourly change ignored", start=t.isoformat())
                )
                continue
            gas_hourly.append((t, v))
        if not gas_hourly:
            issues.append(
                DataIssue(
                    "no_statistics",
                    home.gas_meter,
                    IssueSeverity.WARNING,
                    "Gas meter has no long-term statistics (state_class total/total_increasing needed)",
                )
            )

    return HomeData(
        config=home,
        now=now,
        tz=dt_util.get_default_time_zone(),
        rooms=rooms,
        gas_meter=gas_meter,
        gas_hourly=gas_hourly,
        heating_hours=active,
        demand_known_hours=known,
        outdoor_hourly=outdoor_hourly,
        gas_price=_price(hass, home.gas_price_entity, home.gas_price, states, means),
        electricity_price=_price(
            hass, home.electricity_price_entity, home.electricity_price, states, means
        ),
        comfort=comfort,
        season_degree_days=season_degree_days,
        issues=issues,
    )


def _room_data(
    hass: HomeAssistant,
    rc: RoomConfig,
    states: dict[str, list[State]],
    means: dict[str, list[dict]],
    outdoor: TimeSeries | None,
    outdoor_hourly: TimeSeries | None,
    window_start: datetime,
    now: datetime,
    issues: list[DataIssue],
) -> RoomData:
    clim = (
        climate_series(rc.climate, states.get(rc.climate, []), _unit(hass, rc.climate) or "°C")
        if rc.climate and states.get(rc.climate)
        else None
    )
    if rc.climate and clim is None:
        issues.append(DataIssue("no_history", rc.climate, IssueSeverity.WARNING, "No recorded history found"))

    temperature: TimeSeries | None = None
    if rc.temperature and states.get(rc.temperature):
        temperature = numeric_series(rc.temperature, states[rc.temperature], _unit(hass, rc.temperature))
    elif clim is not None:
        temperature = clim["temperature"]
    if temperature is None:
        temperature = TimeSeries(rc.temperature or rc.climate or rc.room_id, "°C", [])
        issues.append(
            DataIssue("no_temperature", rc.name, IssueSeverity.ERROR, "No temperature data for this room")
        )

    setpoint: TimeSeries | None = None
    if rc.target_temperature and states.get(rc.target_temperature):
        setpoint = numeric_series(rc.target_temperature, states[rc.target_temperature], "°C")
    elif clim is not None:
        setpoint = clim["setpoint"]

    heating_active: TimeSeries | None = None
    demand = demand_series(rc.heat_demand, states[rc.heat_demand]) if rc.heat_demand and states.get(rc.heat_demand) else None
    if demand is not None and any(s.value is not None for s in demand.samples):
        heating_active = demand
    elif clim is not None and any(s.value is not None for s in clim["action"].samples):
        heating_active = clim["action"]

    humidity: TimeSeries | None = None
    if rc.humidity and states.get(rc.humidity):
        humidity = numeric_series(rc.humidity, states[rc.humidity], "%")
    elif clim is not None and any(s.value is not None for s in clim["humidity"].samples):
        humidity = clim["humidity"]

    windows = [binary_series(w, states[w]) for w in rc.windows if states.get(w)]
    hourly_temp = (
        stats_series(rc.temperature, means[rc.temperature], "mean", "°C")
        if rc.temperature and rc.temperature in means
        else None
    )
    power = None
    if rc.power and states.get(rc.power):
        power = numeric_series(rc.power, states[rc.power], _unit(hass, rc.power) or "W")

    ventilation = None
    if rc.ventilation and states.get(rc.ventilation):
        ventilation = ventilation_series(rc.ventilation, states[rc.ventilation])

    return RoomData(
        room_id=rc.room_id,
        name=rc.name,
        window_start=window_start,
        window_end=now,
        temperature=temperature,
        setpoint=setpoint,
        heating_active=heating_active,
        humidity=humidity,
        windows=windows,
        outdoor=outdoor,
        hourly_temperature=hourly_temp,
        hourly_outdoor=outdoor_hourly,
        power=power,
        ventilation=ventilation,
        ventilation_type=rc.ventilation_type,
        uncontrolled_radiator=rc.uncontrolled_radiator,
    )
