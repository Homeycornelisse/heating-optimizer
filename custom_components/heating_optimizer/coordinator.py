"""Data update coordinator: collect recorder data, run the core, publish result."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .adapters.ha_recorder import async_collect
from .const import (
    CONF_AREA,
    CONF_BATTERIES,
    CONF_CLIMATE,
    CONF_COMFORT_END,
    CONF_COMFORT_START,
    CONF_CONSTRUCTION_YEAR,
    CONF_EFFICIENCY,
    CONF_ELECTRICITY_METER,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_ENERGY,
    CONF_EXTRA_TEMPERATURES,
    CONF_FLOW_TEMP,
    CONF_GAS_METER,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_HEAT_DEMAND,
    CONF_HEAT_SOURCE,
    CONF_HEATING_SYSTEM,
    CONF_HOUSE_TYPE,
    CONF_HUMIDITY,
    CONF_INSULATION,
    CONF_KNOWN_HEAT_LOSS,
    CONF_MAX_OVERSHOOT,
    CONF_MIN_COMFORT,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_POWER,
    CONF_PRESENCE,
    CONF_RETURN_TEMP,
    CONF_SCAN_INTERVAL,
    CONF_SCHEDULE,
    CONF_SEASON_DEGREE_DAYS,
    CONF_TARGET,
    CONF_TEMPERATURE,
    CONF_UNCONTROLLED_RADIATOR,
    CONF_VALVE,
    CONF_VENTILATION,
    CONF_VENTILATION_TYPE,
    CONF_WINDOWS,
    DEFAULT_MAX_OVERSHOOT,
    DEFAULT_MIN_COMFORT,
    DEFAULT_SCAN_INTERVAL_MIN,
    DEFAULT_SEASON_DEGREE_DAYS,
    DOMAIN,
    SUBENTRY_ROOM,
)
from .heating_core.engine import HomeResult, analyze_home
from .heating_core.models.config import BuildingInfo, HeatSourceConfig, HeatSourceType, HomeConfig, RoomConfig
from .heating_core.recommendations.rules import ComfortLimits

_LOGGER = logging.getLogger(__name__)


def entry_settings(entry: ConfigEntry) -> dict[str, Any]:
    """Merged home settings (options override initial data)."""
    return {**entry.data, **entry.options}


def as_list(value: Any) -> list[str]:
    """A setting that used to hold one entity and may now hold several."""
    if not value:
        return []
    return [value] if isinstance(value, str) else [v for v in value if v]


def build_home_config(entry: ConfigEntry) -> HomeConfig:
    s = entry_settings(entry)
    try:
        source_type = HeatSourceType(s.get(CONF_HEAT_SOURCE, HeatSourceType.GAS_BOILER))
    except ValueError:
        source_type = HeatSourceType.OTHER
    eff = s.get(CONF_EFFICIENCY)
    if eff is not None and source_type in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID) and eff > 1.5:
        eff = eff / 100.0  # entered as percentage
    rooms = [
        room_config_from_subentry(sub.subentry_id, sub.title, dict(sub.data))
        for sub in entry.subentries.values()
        if sub.subentry_type == SUBENTRY_ROOM
    ]
    return HomeConfig(
        heat_source=HeatSourceConfig(source_type, eff),
        building=BuildingInfo(
            house_type=s.get(CONF_HOUSE_TYPE),
            construction_year=s.get(CONF_CONSTRUCTION_YEAR),
            insulation=s.get(CONF_INSULATION),
            heating_system=s.get(CONF_HEATING_SYSTEM),
        ),
        gas_price=s.get(CONF_GAS_PRICE),
        electricity_price=s.get(CONF_ELECTRICITY_PRICE),
        gas_price_entity=s.get(CONF_GAS_PRICE_ENTITY),
        electricity_price_entity=s.get(CONF_ELECTRICITY_PRICE_ENTITY),
        outdoor_temperature=s.get(CONF_OUTDOOR_TEMPERATURE),
        gas_meter=s.get(CONF_GAS_METER),
        electricity_meter=s.get(CONF_ELECTRICITY_METER),
        known_heat_loss=s.get(CONF_KNOWN_HEAT_LOSS),
        rooms=rooms,
    )


def room_config_from_subentry(subentry_id: str, title: str, data: dict[str, Any]) -> RoomConfig:
    return RoomConfig(
        room_id=subentry_id,
        name=title,
        temperature=data.get(CONF_TEMPERATURE),
        extra_temperatures=[e for e in data.get(CONF_EXTRA_TEMPERATURES, []) if e != data.get(CONF_TEMPERATURE)],
        area_id=data.get(CONF_AREA),
        climate=data.get(CONF_CLIMATE),
        target_temperature=data.get(CONF_TARGET),
        heat_demand=data.get(CONF_HEAT_DEMAND),
        humidity=data.get(CONF_HUMIDITY),
        valve_position=data.get(CONF_VALVE),
        windows=list(data.get(CONF_WINDOWS) or []),
        presence=as_list(data.get(CONF_PRESENCE)),
        batteries=list(data.get(CONF_BATTERIES, [])),
        power=data.get(CONF_POWER),
        energy=data.get(CONF_ENERGY),
        flow_temperature=data.get(CONF_FLOW_TEMP),
        return_temperature=data.get(CONF_RETURN_TEMP),
        ventilation_type=data.get(CONF_VENTILATION_TYPE),
        uncontrolled_radiator=bool(data.get(CONF_UNCONTROLLED_RADIATOR, False)),
        ventilation=data.get(CONF_VENTILATION),
        schedule=data.get(CONF_SCHEDULE),
        comfort_start=data.get(CONF_COMFORT_START),
        comfort_end=data.get(CONF_COMFORT_END),
    )


@dataclass
class RuntimeData:
    coordinator: HeatingOptimizerCoordinator
    home: HomeConfig
    control: Any = None  # ControlManager
    notifier: Any = None
    store: Any = None


type HeatingOptimizerConfigEntry = ConfigEntry[RuntimeData]


class HeatingOptimizerCoordinator(DataUpdateCoordinator[HomeResult | None]):
    """Runs the analysis periodically. Never writes to any device."""

    config_entry: HeatingOptimizerConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, home: HomeConfig) -> None:
        settings = entry_settings(entry)
        minutes = int(settings.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN))
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=max(5, minutes)),
            always_update=False,
        )
        self.home = home
        self.comfort = ComfortLimits(
            min_comfort_temperature=float(settings.get(CONF_MIN_COMFORT, DEFAULT_MIN_COMFORT)),
            max_overshoot=float(settings.get(CONF_MAX_OVERSHOOT, DEFAULT_MAX_OVERSHOOT)),
        )
        self.season_degree_days = float(settings.get(CONF_SEASON_DEGREE_DAYS, DEFAULT_SEASON_DEGREE_DAYS))
        self.store = None  # HeatingStore, set in async_setup_entry
        self.room_areas = {
            sub.subentry_id: sub.data.get(CONF_AREA) for sub in entry.subentries.values()
        }

    async def _async_update_data(self) -> HomeResult | None:
        try:
            data = await async_collect(self.hass, self.home, self.comfort, self.season_degree_days)
            data.control_activated = self.store.activated if self.store is not None else None
            data.reference = self.store.reference if self.store is not None else None
            data.reference_from = self.store.reference_from if self.store is not None else None
            if self.store is not None:
                data.room_days, data.house_days = self.store.room_days, self.store.house_days
            data.main_comfort = self._main_comfort()
        except Exception as err:  # recorder errors are not typed consistently
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="recorder_failed", translation_placeholders={"error": str(err)}
            ) from err
        try:
            result = await self.hass.async_add_executor_job(analyze_home, data)
        except Exception as err:
            _LOGGER.exception("Heating analysis failed")
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="analysis_failed", translation_placeholders={"error": str(err)}
            ) from err
        try:
            await self._add_boiler(result)
        except Exception as err:  # noqa: BLE001 - boiler data is optional for the score
            _LOGGER.debug("Boiler data for the score not available: %s", err)
        if self.store is not None and (result.new_room_days or result.new_house_days):
            from homeassistant.util import dt as dt_util

            self.store.add_days(result.new_room_days, result.new_house_days, dt_util.now().date())
        if self.store is not None and self.store.reference is None and result.reference_candidate:
            # Freeze the house's gas model from before automatic control.
            from homeassistant.util import dt as dt_util

            self.store.set_reference(result.reference_candidate, dt_util.utcnow())
        return result

    def _main_comfort(self) -> float | None:
        """Comfort temperature of the living room, for the step rule of the comfort advice."""
        from .heating_core.analytics.comfort_advice import is_main_room

        control = getattr(getattr(self.config_entry, "runtime_data", None), "control", None)
        if control is None:
            return None
        for rc in self.home.rooms:
            if is_main_room(rc.name):
                return control.state.room(rc.room_id).comfort
        return None

    async def _add_boiler(self, result: HomeResult) -> None:
        """Short cycling of the last 24 h, for the installation part of the score."""
        from datetime import timedelta as _td

        from homeassistant.components.recorder import get_instance, history
        from homeassistant.util import dt as dt_util

        from .heating_core.analytics.boiler import (
            analyze_boiler,
            assess_cycling,
            running_periods,
            water_periods_from_meter,
        )
        from .heating_core.models.config import HeatSourceType

        cfg = self.store.boiler if self.store is not None else {}
        si = getattr(result, "score_inputs", None)
        if si is None:
            return
        if self.home.heat_source.type not in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID):
            si.set_missing("installation", "not_gas_boiler")
            return
        power, burner_entity = cfg.get("power_entity"), cfg.get("burner_entity")
        if not power and not burner_entity:
            return
        end = dt_util.utcnow()
        start = end - _td(hours=24)
        demand_ids = sorted({rc.heat_demand for rc in self.home.rooms if rc.heat_demand})
        water_id = cfg.get("water_entity")
        ids = [e for e in (power, burner_entity, water_id, *demand_ids) if e]
        states = await get_instance(self.hass).async_add_executor_job(
            lambda: history.get_significant_states(
                self.hass, start, end, entity_ids=ids, significant_changes_only=False,
                minimal_response=False, no_attributes=True, include_start_time_state=True,
            )
        )

        def series(eid: str) -> list:
            pts = []
            for s in states.get(eid, []):
                if s.state in ("on", "off"):
                    v: Any = s.state == "on"
                else:
                    try:
                        v = float(s.state)
                    except ValueError:
                        v = None
                pts.append((max(s.last_changed, start), v))
            return pts

        data_start = None
        if burner_entity and states.get(burner_entity):
            pts = series(burner_entity)
            burner = running_periods(pts, 0.0, end)
            method, quality = "direct", 0.9
        else:
            pts = series(power) if power else []
            if not pts:
                return
            burner = running_periods(pts, float(cfg.get("burner_threshold") or cfg.get("run_threshold") or 20.0), end)
            method, quality = "indirect", 0.6
        data_start = pts[0][0] if pts else end
        pump = None
        if power and cfg.get("burner_threshold"):
            pump = running_periods(series(power), float(cfg.get("run_threshold") or 20.0), end)
        demand = None
        if demand_ids:
            demand = []
            for eid in demand_ids:
                demand += running_periods(series(eid), 0.0, end)
        water = None
        if water_id and states.get(water_id):
            wst = self.hass.states.get(water_id)
            unit = str((wst.attributes.get("unit_of_measurement") if wst else None) or "m³").lower()
            water = water_periods_from_meter(series(water_id), 1.0 if unit in ("l", "liter", "litre") else 1000.0)
        report = assess_cycling(burner, start=data_start, end=end, method=method, demand=demand, water=water,
                                pump=pump)
        old = analyze_boiler(burner)
        si.boiler_starts = old.starts
        si.boiler_short_share = round(old.short_runs / old.starts, 3) if old.starts else 0.0
        si.boiler_median_minutes = old.median_run_minutes
        si.cycling_status = report.status
        si.cycling_share = report.share
        si.cycling_hours = report.cycling_hours
        si.cycling_demand_hours = report.demand_hours
        si.cycling_method = method
        if report.share is None:
            si.set_missing("installation", "too_little_boiler_data")
            return
        si.set_quality("installation", quality)
        if si.missing:
            si.missing.pop("installation", None)
