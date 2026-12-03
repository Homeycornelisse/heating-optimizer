"""Configuration models (platform-neutral)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class HeatSourceType(StrEnum):
    GAS_BOILER = "gas_boiler"
    HEAT_PUMP = "heat_pump"
    HYBRID = "hybrid"
    AIRCO = "airco"
    ELECTRIC_CONVECTOR = "electric_convector"
    INFRARED = "infrared"
    ELECTRIC_FLOOR = "electric_floor"
    DISTRICT = "district"
    OTHER = "other"


#: Conservative default efficiencies. Users can override them. Electric
#: resistance heating converts 100 % of electricity into heat inside the room.
DEFAULT_EFFICIENCY: dict[HeatSourceType, float] = {
    HeatSourceType.GAS_BOILER: 0.90,  # modern HR condensing boiler, upper heating value
    HeatSourceType.HEAT_PUMP: 3.5,  # seasonal COP placeholder (SCOP)
    HeatSourceType.HYBRID: 0.90,
    HeatSourceType.AIRCO: 3.0,
    HeatSourceType.ELECTRIC_CONVECTOR: 1.0,
    HeatSourceType.INFRARED: 1.0,
    HeatSourceType.ELECTRIC_FLOOR: 1.0,
    HeatSourceType.DISTRICT: 1.0,
    HeatSourceType.OTHER: 1.0,
}


@dataclass(slots=True)
class HeatSourceConfig:
    type: HeatSourceType = HeatSourceType.GAS_BOILER
    #: Efficiency (fraction) for combustion/resistance, or (S)COP for heat pumps.
    efficiency: float | None = None

    @property
    def effective_efficiency(self) -> float:
        return self.efficiency if self.efficiency else DEFAULT_EFFICIENCY[self.type]


@dataclass(slots=True)
class BuildingInfo:
    """All building fields are optional; they are context, not model inputs."""

    house_type: str | None = None
    construction_year: int | None = None
    insulation: str | None = None
    heating_system: str | None = None
    #: CBS household profile to compare yearly gas use with (analytics/benchmark.py)
    comparison_profile: str | None = None


@dataclass(slots=True)
class RoomConfig:
    room_id: str
    name: str
    temperature: str | None = None
    climate: str | None = None
    target_temperature: str | None = None
    heat_demand: str | None = None
    humidity: str | None = None
    valve_position: str | None = None
    windows: list[str] = field(default_factory=list)
    #: Presence/motion sensors; the room counts as occupied when any of them sees someone.
    presence: list[str] = field(default_factory=list)
    #: More room temperature sensors; the control regulates on the average
    #: of all trusted sensors and thermostats in the room.
    extra_temperatures: list[str] = field(default_factory=list)
    area_id: str | None = None
    #: Extra battery entities for this room (e.g. radiator valves that are a
    #: separate device). Batteries of the room's own devices are found automatically.
    batteries: list[str] = field(default_factory=list)
    power: str | None = None
    energy: str | None = None
    flow_temperature: str | None = None
    return_temperature: str | None = None
    #: none | natural | mechanical_exhaust | balanced_hr | unknown
    ventilation_type: str | None = None
    #: A radiator without thermostat head (e.g. for circulation) also heats
    #: this room whenever the boiler runs for any room.
    uncontrolled_radiator: bool = False
    #: Entity showing the ventilation level (fan, select, number, sensor...).
    ventilation: str | None = None
    #: Home Assistant schedule entity with this room's comfort periods.
    schedule: str | None = None
    #: Alternative to a schedule: entities holding a time of day (e.g. bedtime
    #: and wake-up time from a sleep coach). Comfort from start until end.
    comfort_start: str | None = None
    comfort_end: str | None = None


@dataclass(slots=True)
class HomeConfig:
    heat_source: HeatSourceConfig = field(default_factory=HeatSourceConfig)
    building: BuildingInfo = field(default_factory=BuildingInfo)
    gas_price: float | None = None  # EUR per m3
    electricity_price: float | None = None  # EUR per kWh
    gas_price_entity: str | None = None
    electricity_price_entity: str | None = None
    outdoor_temperature: str | None = None
    gas_meter: str | None = None
    electricity_meter: str | None = None
    rooms: list[RoomConfig] = field(default_factory=list)
    #: Heat loss coefficient (W/K) the user knows, e.g. from an energy advice
    #: report. Only used when the measured value is not available.
    known_heat_loss: float | None = None
    #: Upper heating value of Dutch natural gas (35.17 MJ/m3 = 9.77 kWh/m3).
    gas_kwh_per_m3: float = 9.769
