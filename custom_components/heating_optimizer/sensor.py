"""Sensors: home-level and per-room analysis results.

Every sensor shows ``unknown`` rather than a guessed number when the data
does not support a value. Attributes expose provenance (measured /
calculated / estimated), confidence and, where available, a band.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature, UnitOfTime, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import SUBENTRY_ROOM
from .coordinator import HeatingOptimizerConfigEntry, HeatingOptimizerCoordinator
from .entity import HomeEntity, RoomEntity
from .heating_core.engine import HomeResult
from .heating_core.models.results import Confidence, Provenance, Value
from .heating_core.thermal.profile import RoomThermalProfile
from .recommendation_texts import localize

PARALLEL_UPDATES = 0


def _value_attrs(v: Value | None) -> dict[str, Any]:
    if v is None:
        return {}
    attrs: dict[str, Any] = {"provenance": v.provenance.value, "confidence": v.confidence.value}
    if v.low is not None:
        attrs["low"] = v.low
    if v.high is not None:
        attrs["high"] = v.high
    if v.samples:
        attrs["samples"] = v.samples
    if v.note:
        attrs["note"] = v.note
    return attrs


@dataclass(frozen=True, kw_only=True)
class HomeSensorDescription(SensorEntityDescription):
    value_fn: Callable[[HomeResult], Value | float | None]
    currency: bool = False


@dataclass(frozen=True, kw_only=True)
class RoomSensorDescription(SensorEntityDescription):
    value_fn: Callable[[RoomThermalProfile], Value | float | None]


HOME_SENSORS: tuple[HomeSensorDescription, ...] = (
    HomeSensorDescription(
        key="gas_today",
        device_class=SensorDeviceClass.GAS,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        suggested_display_precision=3,
        value_fn=lambda r: r.gas_today,
    ),
    HomeSensorDescription(
        key="heating_gas_today",
        device_class=SensorDeviceClass.GAS,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        suggested_display_precision=3,
        value_fn=lambda r: r.heating_gas_today,
    ),
    HomeSensorDescription(
        key="heating_cost_today",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        currency=True,
        value_fn=lambda r: r.heating_cost_today,
    ),
    HomeSensorDescription(
        key="heating_cost_month",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        currency=True,
        value_fn=lambda r: r.heating_cost_month,
    ),
    HomeSensorDescription(
        key="gas_cost_month",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        currency=True,
        value_fn=lambda r: r.gas_cost_month,
    ),
    HomeSensorDescription(
        key="heat_cost_per_kwh",
        suggested_display_precision=3,
        native_unit_of_measurement="EUR/kWh",
        value_fn=lambda r: r.heat_cost_per_kwh,
    ),
    HomeSensorDescription(
        key="breakeven_cop",
        suggested_display_precision=2,
        value_fn=lambda r: r.breakeven_cop,
    ),
    HomeSensorDescription(
        key="house_heat_loss",
        native_unit_of_measurement="W/K",
        suggested_display_precision=0,
        value_fn=lambda r: r.house_heat_loss,
    ),
    HomeSensorDescription(
        key="heating_limit",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda r: r.heating_limit,
    ),
    HomeSensorDescription(
        key="score_coverage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda r: _coverage_value(r),
    ),
    HomeSensorDescription(
        key="season_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=0,
        currency=True,
        value_fn=lambda r: r.season_cost,
    ),
    HomeSensorDescription(
        key="savings_potential",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=0,
        currency=True,
        value_fn=lambda r: r.savings_potential,
    ),
    HomeSensorDescription(
        key="measured_savings_percent",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        value_fn=lambda r: r.measured_savings_percent,
    ),
    HomeSensorDescription(
        key="measured_savings_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=0,
        currency=True,
        value_fn=lambda r: r.measured_savings_cost,
    ),
    HomeSensorDescription(
        key="data_quality",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda r: r.data_quality,
    ),
    HomeSensorDescription(
        key="recommendations",
        value_fn=lambda r: len(r.recommendations),
    ),
    HomeSensorDescription(
        key="last_analysis",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda r: None,  # handled in entity
    ),
)

def _coverage_value(result) -> Value:
    """How much of the heating score is measured (see analytics/score.py)."""
    from .heating_core.analytics.score import coverage

    cov = coverage(getattr(result, "score_inputs", None))
    conf = {"high": Confidence.HIGH, "medium": Confidence.MEDIUM}.get(cov["reliability_cls"], Confidence.LOW)
    missing = ", ".join(p["part"] for p in cov["parts"] if not p["available"]) or "none"
    return Value(
        cov["coverage"], "%", Provenance.CALCULATED, conf,
        note=f"Reliability {cov['reliability']} % ({cov['reliability_cls']}); class {cov['cls']}; missing: {missing}",
    )


ROOM_SENSORS: tuple[RoomSensorDescription, ...] = (
    RoomSensorDescription(
        key="heating_rate",
        native_unit_of_measurement="°C/h",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda p: p.heating_rate,
    ),
    RoomSensorDescription(
        key="cooling_rate",
        native_unit_of_measurement="°C/h",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda p: p.cooling_rate,
    ),
    RoomSensorDescription(
        key="heatup_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda p: p.heatup_time,
    ),
    RoomSensorDescription(
        key="recovery_per_degree",
        entity_registry_enabled_default=False,
        native_unit_of_measurement="min/°C",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda p: p.recovery_minutes_per_degree,
    ),
    RoomSensorDescription(
        key="time_constant",
        entity_registry_enabled_default=False,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda p: p.time_constant,
    ),
    RoomSensorDescription(
        key="equilibrium_offset",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda p: p.equilibrium_offset,
    ),
    RoomSensorDescription(
        key="stability",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda p: p.stability,
    ),
    RoomSensorDescription(
        key="setpoint_deviation",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda p: p.setpoint_deviation,
    ),
    RoomSensorDescription(
        key="overshoot",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda p: p.overshoot,
    ),
    RoomSensorDescription(
        key="heating_hours",
        native_unit_of_measurement="h/d",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda p: p.heating_hours_per_day,
    ),
    RoomSensorDescription(
        key="heat_loss",
        native_unit_of_measurement="W/K",
        suggested_display_precision=0,
        value_fn=lambda p: p.heat_loss_coefficient,
    ),
    RoomSensorDescription(
        key="humidity_comfort",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda p: p.humidity_comfort,
    ),
    RoomSensorDescription(
        key="mould_risk_hours",
        native_unit_of_measurement="h/d",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda p: p.mould_risk_hours,
    ),
    RoomSensorDescription(
        key="min_safe_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda p: p.min_safe_temperature,
    ),
    RoomSensorDescription(
        key="comfort_advice",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda p: p.comfort_advice.advice if p.comfort_advice is not None else None,
    ),
    RoomSensorDescription(
        key="ventilation_effect",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        value_fn=lambda p: p.ventilation_effect,
    ),
    RoomSensorDescription(
        key="data_quality",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda p: p.data_quality,
    ),
    RoomSensorDescription(
        key="recommendations",
        value_fn=lambda p: None,  # handled in entity
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeatingOptimizerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(HomeSensor(coordinator, d) for d in HOME_SENSORS)
    async_add_entities([WritesTodaySensor(entry)])
    for sub in entry.subentries.values():
        if sub.subentry_type != SUBENTRY_ROOM:
            continue
        async_add_entities(
            [
                *(RoomSensor(coordinator, sub.subentry_id, sub.title, d) for d in ROOM_SENSORS),
                RoomControlSensor(entry, sub.subentry_id, sub.title),
                SafetyLimitSensor(entry, sub.subentry_id, sub.title),
                ResumeAtSensor(entry, sub.subentry_id, sub.title),
            ],
            config_subentry_id=sub.subentry_id,
        )


# Large attributes are useful on the dashboard but must not bloat the database.
_UNRECORDED = frozenset({"items", "issues", "rooms", "segments", "cooling_curves"})


class HomeSensor(HomeEntity, SensorEntity):
    entity_description: HomeSensorDescription
    _unrecorded_attributes = _UNRECORDED

    def __init__(self, coordinator: HeatingOptimizerCoordinator, description: HomeSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description
        if description.currency:
            self._attr_native_unit_of_measurement = coordinator.hass.config.currency

    def _value(self) -> Value | float | None:
        if self.result is None:
            return None
        return self.entity_description.value_fn(self.result)

    @property
    def native_value(self) -> Any:
        if self.result is None:
            return None
        if self.entity_description.key == "last_analysis":
            return self.result.generated_at
        v = self._value()
        return v.value if isinstance(v, Value) else v

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.result is None:
            return None
        key = self.entity_description.key
        if key == "recommendations":
            lang = self.hass.config.language
            return {"items": [localize(r, lang) for r in self.result.recommendations]}
        if key == "data_quality":
            return {
                "issues": [i.as_dict() for i in self.result.issues][:20],
                "rooms": {r.name: r.data_quality for r in self.result.rooms},
            }
        v = self._value()
        return _value_attrs(v) if isinstance(v, Value) else None


class RoomSensor(RoomEntity, SensorEntity):
    entity_description: RoomSensorDescription
    _unrecorded_attributes = _UNRECORDED

    def __init__(
        self,
        coordinator: HeatingOptimizerCoordinator,
        subentry_id: str,
        name: str,
        description: RoomSensorDescription,
    ) -> None:
        super().__init__(coordinator, subentry_id, name, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        p = self.profile
        if p is None:
            return None
        if self.entity_description.key == "recommendations":
            return len(self._room_recs())
        v = self.entity_description.value_fn(p)
        return v.value if isinstance(v, Value) else v

    def _room_recs(self) -> list:
        data = self.coordinator.data
        p = self.profile
        if data is None or p is None:
            return []
        return [r for r in data.recommendations if r.room == p.name]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        p = self.profile
        if p is None:
            return None
        key = self.entity_description.key
        if key == "recommendations":
            lang = self.hass.config.language
            return {"items": [localize(r, lang) for r in self._room_recs()]}
        if key == "data_quality":
            return {"issues": [i.as_dict() for i in (p.quality.issues + p.long_term_issues)][:20]}
        if key == "comfort_advice":
            if p.comfort_advice is None:
                return None
            from .comfort_texts import advice_text

            adv = p.comfort_advice.as_dict()
            return {"text": advice_text(adv, p.name, self.hass.config.language), **adv}
        if key == "heating_rate":
            return {
                **_value_attrs(p.heating_rate),
                "segments": [
                    {
                        "start": s.start.isoformat(),
                        "rate": round(s.rate, 2) if s.rate is not None else None,
                        "reached": s.reached,
                        "reliable": s.reliable,
                    }
                    for s in p.heating_segments[-10:]
                ],
            }
        if key == "time_constant":
            return {
                **_value_attrs(p.time_constant),
                "cooling_curves": [
                    {
                        "start": s.start.isoformat(),
                        "tau_h": round(s.fit.tau_h, 1) if s.fit else None,
                        "equilibrium": round(s.fit.equilibrium, 1) if s.fit else None,
                        "r_squared": round(s.fit.r_squared, 3) if s.fit else None,
                    }
                    for s in p.cooling_segments[-10:]
                ],
            }
        v = self.entity_description.value_fn(p)
        return _value_attrs(v) if isinstance(v, Value) else None


class RoomControlSensor(RoomEntity, SensorEntity):
    """What the automatic control decides for this room, and why."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _unrecorded_attributes = frozenset({"details"})

    def __init__(self, entry: HeatingOptimizerConfigEntry, room_id: str, name: str) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, "control_target")
        self._control = entry.runtime_data.control
        self._room_id = room_id

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._control.add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> float | None:
        d = self._control.state.room(self._room_id).decision
        return d.setpoint if d else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        room = self._control.state.room(self._room_id)
        d = room.decision
        return {
            "mode": self._control.state.mode,
            "room_enabled": room.enabled,
            "room_mode": room.option,
            "safety_limit": room.limit,
            "reason": d.reason if d else None,
            "command": d.command if d else None,
            "offset": round(d.offset, 2) if d and d.offset is not None else None,
            "compensation": d.compensation if d else None,
            "floor": d.floor if d else None,
            "preheat_minutes": round(d.preheat_minutes) if d and d.preheat_minutes is not None else None,
            "coast_minutes": round(d.coast_minutes) if d and d.coast_minutes is not None else None,
            "learned": d.learned if d else None,
            "paused_until": room.paused_until.isoformat() if room.paused_until else None,
            "pause_reason": room.pause_reason,
            "details": d.details if d else None,
        }


class _ControlSensor(SensorEntity):
    _control: Any

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._control.add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return True


class SafetyLimitSensor(RoomEntity, _ControlSensor):
    """The active safety limit ("veiligheidsgrens"): no mode but "off" goes below it.

    Lowest safe room temperature + 0.5 °C, rounded up to the valve's step,
    at least the hard minimum. Rises at once, falls at most once a day.
    """

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry: HeatingOptimizerConfigEntry, room_id: str, name: str) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, "safety_limit")
        self._control = entry.runtime_data.control
        self._room_id = room_id

    @property
    def native_value(self) -> float | None:
        return self._control.state.room(self._room_id).limit

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        room = self._control.state.room(self._room_id)
        r = room.ratchet
        return {
            "proposal_today": r.proposal,
            "computed_now": room.limit_computed,
            "lowest_safe_temperature": room.t_safe,
            "hard_minimum": room.hard_min,
            "last_raised": r.raised_at.isoformat() if r.raised_at else None,
            "last_lowered_day": r.last_drop.isoformat() if r.last_drop else None,
        }


class ResumeAtSensor(RoomEntity, _ControlSensor):
    """When the optimizer takes over again after a manual change."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, entry: HeatingOptimizerConfigEntry, room_id: str, name: str) -> None:
        super().__init__(entry.runtime_data.coordinator, room_id, name, "resume_at")
        self._control = entry.runtime_data.control
        self._room_id = room_id

    @property
    def native_value(self):
        return self._control.state.room(self._room_id).paused_until

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"reason": self._control.state.room(self._room_id).pause_reason}


class WritesTodaySensor(HomeEntity, _ControlSensor):
    """Own writes to the thermostats today (tado shares one API quota)."""

    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, entry: HeatingOptimizerConfigEntry) -> None:
        super().__init__(entry.runtime_data.coordinator, "writes_today")
        self._control = entry.runtime_data.control

    @property
    def native_value(self) -> int:
        return self._control.state.writes_today

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        st = self._control.state
        budget = int(st.write_budget)
        return {
            "budget": budget,
            "share": round(st.writes_today / budget, 3) if budget else None,
            "limit_raises_only": budget > 0 and st.writes_today >= 0.8 * budget,
        }
