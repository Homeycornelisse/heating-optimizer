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
        if self.store is not None and self.store.reference is None and result.reference_candidate:
            # Freeze the house's gas model from before automatic control.
            self.store.set_reference(result.reference_candidate)
        return result

    async def _add_boiler(self, result: HomeResult) -> None:
        """Burner starts of the last 24 h, for the installation part of the score."""
        from datetime import timedelta as _td

        from homeassistant.components.recorder import get_instance, history
        from homeassistant.util import dt as dt_util

        from .heating_core.analytics.boiler import analyze_boiler, running_periods

        cfg = self.store.boiler if self.store is not None else {}
        power = cfg.get("power_entity")
        si = getattr(result, "score_inputs", None)
        if not power or si is None:
            return
        threshold = float(cfg.get("burner_threshold") or cfg.get("run_threshold") or 20.0)
        end = dt_util.utcnow()
        start = end - _td(hours=24)
        states = await get_instance(self.hass).async_add_executor_job(
            lambda: history.get_significant_states(
                self.hass, start, end, entity_ids=[power], significant_changes_only=False,
                minimal_response=False, no_attributes=True, include_start_time_state=True,
            )
        )
        points = []
        for s in states.get(power, []):
            try:
                v = float(s.state)
            except ValueError:
                v = None
            points.append((max(s.last_changed, start), v))
        if not points:
            return
        runs = running_periods(points, threshold, end)
        # Only runs while a room asked for heat say something about short
        # cycling of the heating. A tap or a shower makes short runs too; with
        # no heat-demand data the part is not scored (audit HO-A-030). Demand
        # is known per hour, so a tap run inside a demand hour still counts.
        demand = getattr(result, "demand_hours", None) or set()
        si.boiler_demand_known = bool(demand)
        runs = [(s, e) for s, e in runs if any(h <= s < h + _td(hours=1) for h in demand)] if demand else runs
        report = analyze_boiler(runs)
        si.boiler_starts = report.starts
        si.boiler_short_share = round(report.short_runs / report.starts, 3) if report.starts else 0.0
        si.boiler_median_minutes = report.median_run_minutes
