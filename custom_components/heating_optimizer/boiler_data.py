"""Fetch boiler data from the recorder and run the one boiler analysis.

Used by the boiler page (``websocket.py``) and the heating score
(``coordinator.py``): same window, same settings, same data ⇒ same result
(audit HO-A-084). Read-only: nothing here writes to a device.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.recorder import get_instance, history
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util

from .heating_core.analytics.boiler_analysis import BoilerAnalysis, BoilerInputs, analyze
from .heating_core.analytics.burner import DetectionParams
from .heating_core.analytics.cycling_causes import SetpointChange, cycling_causes
from .heating_core.analytics.water import classify_water_sensor
from .heating_core.models.config import HeatSourceType, HomeConfig

ANALYSIS_WINDOW = timedelta(hours=24)


def state_value(st: State) -> Any:
    """on/off → bool, a number → float, unavailable/unknown/other text → None."""
    if st.state in ("on", "off"):
        return st.state == "on"
    if st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    try:
        return float(st.state)
    except ValueError:
        return None


def water_kind(hass: HomeAssistant, entity_id: str | None, override: str | None):
    """(WaterKind, source) of the configured water sensor, from its metadata or the user's choice."""
    st = hass.states.get(entity_id) if entity_id else None
    attrs = st.attributes if st is not None else {}
    return classify_water_sensor(
        attrs.get("unit_of_measurement"), attrs.get("state_class"), attrs.get("device_class"), override
    )


def _fetch(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str], attributes: bool = False):
    return history.get_significant_states(
        hass, start, end, entity_ids=ids, significant_changes_only=False,
        minimal_response=False, no_attributes=not attributes, include_start_time_state=True,
    )


async def async_boiler_analysis(
    hass: HomeAssistant,
    home: HomeConfig,
    cfg: dict[str, Any],
    *,
    end: datetime | None = None,
    window: timedelta = ANALYSIS_WINDOW,
    electricity_price: float | None = None,
) -> BoilerAnalysis | None:
    """The analysis of the last ``window`` (default 24 h), or None without any boiler sensor."""
    power, burner = cfg.get("power_entity"), cfg.get("burner_entity")
    if not power and not burner:
        return None
    end = end or dt_util.utcnow()
    start = end - window
    demand_ids = {rc.room_id: rc.heat_demand for rc in home.rooms if rc.heat_demand}
    water_id, dhw_sig, gas_id = cfg.get("water_entity"), cfg.get("dhw_signal_entity"), home.gas_meter
    ids = sorted({e for e in (power, burner, water_id, dhw_sig, gas_id, *demand_ids.values()) if e})
    states = await get_instance(hass).async_add_executor_job(_fetch, hass, start, end, ids)

    def series(eid: str | None) -> list[tuple[datetime, Any]] | None:
        if not eid or not states.get(eid):
            return None
        return [(max(s.last_changed, start), state_value(s)) for s in states[eid]]

    kind, source = water_kind(hass, water_id, cfg.get("water_kind"))
    applicable = home.heat_source.type in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID)
    inputs = BoilerInputs(
        start=start,
        end=end,
        params=DetectionParams.from_config(cfg),
        power=series(power),
        burner_signal=series(burner),
        dhw_signal=series(dhw_sig),
        demand={rid: series(eid) or [] for rid, eid in demand_ids.items()} or None,
        water=series(water_id) if water_id else None,
        water_kind=kind,
        water_kind_source=source,
        gas=series(gas_id),
        applicable=applicable,
        sensors={
            "power": power, "burner": burner, "water": water_id, "dhw_signal": dhw_sig, "gas": gas_id,
            "demand": sorted(demand_ids.values()),
        },
        electricity_price=electricity_price,
        min_input_kw=_f(cfg.get("min_input_kw")),
        max_input_kw=_f(cfg.get("max_input_kw")),
        gas_kwh_per_m3=home.gas_kwh_per_m3,
    )
    return await hass.async_add_executor_job(analyze, inputs)


def _f(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None


async def async_cycling_causes(
    hass: HomeAssistant, home: HomeConfig, analysis: BoilerAnalysis, control: Any = None
) -> dict[str, Any]:
    """Advice on possible causes of short cycles (read-only; see analytics/cycling_causes.py)."""
    inp = analysis.inputs
    reliable = analysis.detection.burner_known and analysis.reliability in ("high", "medium")
    room_demand = _room_periods(inp) if inp.demand else None
    climates = {rc.climate: rc.room_id for rc in home.rooms if rc.climate}
    changes: list[SetpointChange] = []
    if climates and reliable:
        states = await get_instance(hass).async_add_executor_job(
            _fetch, hass, inp.start, inp.end, sorted(climates), True
        )
        own = set(getattr(control, "_contexts", []) or [])
        for eid, rows in states.items():
            prev = None
            for st in rows:
                t = st.attributes.get("temperature")
                t = float(t) if isinstance(t, (int, float)) else None
                if prev is not None and t is not None and t != prev and st.last_updated > inp.start:
                    changes.append(SetpointChange(
                        st.last_updated, climates[eid], prev, t,
                        (st.context.id in own) if own else None,
                    ))
                prev = t if t is not None else prev
    return cycling_causes(
        analysis.detection.burner, start=inp.start, end=inp.end, room_demand=room_demand,
        setpoints=changes, reliable=reliable, load=analysis.load,
    )


def _room_periods(inp: BoilerInputs) -> dict[str, list]:
    from .heating_core.analytics.boiler_analysis import _demand_periods

    return {rid: _demand_periods(samples, inp.start, inp.end)[0] for rid, samples in (inp.demand or {}).items()}
