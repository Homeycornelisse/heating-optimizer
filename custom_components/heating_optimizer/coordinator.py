"""Data update coordinator: collect recorder data, run the core, publish result."""

from __future__ import annotations

import logging
import statistics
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
    CONF_COMPARISON_PROFILE,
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
    HISTORY_DAYS,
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
            comparison_profile=s.get(CONF_COMPARISON_PROFILE),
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
        self._starts_running = False
        #: the last boiler analysis (same one the boiler page shows)
        self.boiler_analysis = None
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
                data.compare_from = self.store.compare_from
                data.house_changes = self.store.house_changes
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
        # Counting starts per day reads whole days of boiler power: in the
        # background, so the analysis (and the panel) does not wait for it.
        if not self._starts_running:
            self._starts_running = True
            self.config_entry.async_create_background_task(
                self.hass, self._daily_starts_in_background(), f"{DOMAIN}_daily_starts"
            )
        if self.store is not None and self.store.reference is None and result.reference_candidate:
            # Freeze the house's gas model from before automatic control.
            from homeassistant.util import dt as dt_util

            self.store.set_reference(result.reference_candidate, dt_util.utcnow())
        return result

    async def _daily_starts_in_background(self) -> None:
        try:
            await self._add_daily_starts()
        except Exception as err:  # noqa: BLE001 - starts per day are optional
            _LOGGER.debug("Daily boiler starts not available: %s", err)
        finally:
            self._starts_running = False

    async def _add_daily_starts(self, max_days: int = 3) -> None:
        """Burner starts per complete local day, for "starts per degree day".

        Each day is analysed once with the boiler analysis over exactly that
        day. Only a reliable detection (high/medium, ≥ 90 % covered) gives a
        number; otherwise the day is marked checked without one, so a doubtful
        count never enters a comparison. At most ``max_days`` per run.
        """
        from datetime import datetime, timedelta

        from homeassistant.util import dt as dt_util

        from .boiler_data import async_boiler_analysis

        if self.store is None:
            return
        cfg = self.store.boiler
        if not cfg.get("power_entity") and not cfg.get("burner_entity"):
            return
        tz = dt_util.get_default_time_zone()
        today = dt_util.now().date()
        house = self.store.house_days
        new: dict[str, dict[str, Any]] = {}
        for back in range(HISTORY_DAYS - 1, 0, -1):
            day = today - timedelta(days=back)
            if "starts_reliability" in house.get(day.isoformat(), {}):
                continue
            end = datetime.combine(day + timedelta(days=1), datetime.min.time(), tz)
            res = await async_boiler_analysis(self.hass, self.home, cfg, end=end, window=end - datetime.combine(day, datetime.min.time(), tz))
            if res is None:
                return
            det = res.detection
            ok = res.reliability in ("high", "medium") and det.coverage >= 0.9 and det.burner_known
            new[day.isoformat()] = {"starts": det.starts if ok else None, "starts_reliability": res.reliability}
            if len(new) >= max_days:
                break
        if new:
            self.store.add_house_days(new, today)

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
        """Boiler behaviour of the last 24 h for the installation part of the score.

        Uses the same analysis as the boiler page (``boiler_data``). The part
        is scored only when the burner detection is reliable (high or
        medium); otherwise it is left out with the reason, never scored on a
        guess (audit HO-A-085).
        """
        from .boiler_data import async_boiler_analysis
        from .heating_core.models.config import HeatSourceType

        cfg = self.store.boiler if self.store is not None else {}
        si = getattr(result, "score_inputs", None)
        if si is None:
            return
        if self.home.heat_source.type not in (HeatSourceType.GAS_BOILER, HeatSourceType.HYBRID):
            si.set_missing("installation", "not_gas_boiler")
            return
        price = entry_settings(self.config_entry).get(CONF_ELECTRICITY_PRICE)
        analysis = await async_boiler_analysis(
            self.hass, self.home, cfg, electricity_price=price if isinstance(price, (int, float)) else None
        )
        self.boiler_analysis = analysis
        if analysis is None:
            return
        det, report = analysis.detection, analysis.cycle
        durations = [(e - s).total_seconds() / 60 for s, e in det.burner]
        if det.burner_known:
            si.boiler_starts = len(durations)
            si.boiler_short_share = round(sum(1 for d in durations if d < 10) / len(durations), 3) if durations else 0.0
            si.boiler_median_minutes = round(statistics.median(durations), 1) if durations else None
        si.cycling_status = report.status
        si.cycling_share = report.share
        si.cycling_hours = report.cycling_hours
        si.cycling_demand_hours = report.demand_hours
        si.cycling_method = det.method
        si.boiler_reliability = analysis.reliability
        si.boiler_reliability_reasons = list(analysis.reliability_reasons)
        if report.status == "insufficient":
            si.set_missing("installation", "too_little_boiler_data")
            return
        if report.status == "unreliable":
            si.set_missing("installation", "boiler_detection_unreliable")
            return
        if report.share is None:
            si.set_missing("installation", "too_little_boiler_data")
            return
        si.set_quality("installation", round(analysis.reliability_score, 2))
        if si.missing:
            si.missing.pop("installation", None)
