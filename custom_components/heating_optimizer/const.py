"""Constants for the Heating Optimizer integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "heating_optimizer"
MANUFACTURER: Final = "Homey Cornelisse"

SUBENTRY_ROOM: Final = "room"

# --- home (config entry data/options) ---------------------------------------
CONF_HEAT_SOURCE: Final = "heat_source"
CONF_EFFICIENCY: Final = "efficiency"
CONF_GAS_PRICE: Final = "gas_price"
CONF_ELECTRICITY_PRICE: Final = "electricity_price"
CONF_GAS_PRICE_ENTITY: Final = "gas_price_entity"
CONF_ELECTRICITY_PRICE_ENTITY: Final = "electricity_price_entity"
CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_GAS_METER: Final = "gas_meter"
CONF_ELECTRICITY_METER: Final = "electricity_meter"
CONF_HOUSE_TYPE: Final = "house_type"
CONF_CONSTRUCTION_YEAR: Final = "construction_year"
CONF_INSULATION: Final = "insulation"
CONF_COMPARISON_PROFILE: Final = "comparison_profile"
CONF_HEATING_SYSTEM: Final = "heating_system"
CONF_MIN_COMFORT: Final = "min_comfort_temperature"
CONF_MAX_OVERSHOOT: Final = "max_overshoot"
CONF_SCAN_INTERVAL: Final = "scan_interval_minutes"
CONF_SEASON_DEGREE_DAYS: Final = "season_degree_days"
CONF_KNOWN_HEAT_LOSS: Final = "known_heat_loss"
CONF_SHOW_PANEL: Final = "show_panel"
CONF_AWAY_PERSONS: Final = "away_persons"
CONF_AWAY_SWITCH: Final = "away_switch"
CONF_AWAY_DELAY: Final = "away_delay_minutes"
CONF_NOTIFY_ENTITIES: Final = "notify_entities"
CONF_NOTIFY_SERVICE: Final = "notify_service"
CONF_NOTIFY_TYPES: Final = "notify_types"
NOTIFY_TYPES: Final = (
    "sensor", "mould", "window", "control", "weekly", "airing",
    # full takeover of the thermostats
    "limit_breached", "write_failed", "quota", "override_below_limit", "room_off", "foreign_overlay", "no_data",
)
#: kinds added with the full takeover: switched on once for existing installs
TAKEOVER_NOTIFY_TYPES: Final = (
    "limit_breached", "write_failed", "quota", "override_below_limit", "room_off", "foreign_overlay", "no_data",
)
#: cooldown per room and per kind for the takeover notifications
TAKEOVER_ALERT_REPEAT: Final = timedelta(hours=6)
#: Airing: a room that was at or below its target counts as aired after this drop.
AIRING_FRESH_AIR_DROP: Final = 1.0
DEFAULT_AWAY_DELAY: Final = 15
WINDOW_ALERT_AFTER: Final = timedelta(minutes=30)
ALERT_REPEAT: Final = timedelta(hours=24)

# --- room (subentry data) ---------------------------------------------------
CONF_AREA: Final = "area_id"
CONF_TEMPERATURE: Final = "temperature_sensor"
CONF_EXTRA_TEMPERATURES: Final = "extra_temperature_sensors"
CONF_CLIMATE: Final = "climate_entity"
CONF_TARGET: Final = "target_temperature_entity"
CONF_HEAT_DEMAND: Final = "heat_demand_entity"
CONF_HUMIDITY: Final = "humidity_sensor"
CONF_VALVE: Final = "valve_position_entity"
CONF_WINDOWS: Final = "window_sensors"
CONF_PRESENCE: Final = "presence_sensor"
CONF_POWER: Final = "power_sensor"
CONF_ENERGY: Final = "energy_sensor"
CONF_FLOW_TEMP: Final = "flow_temperature_sensor"
CONF_RETURN_TEMP: Final = "return_temperature_sensor"
CONF_VENTILATION_TYPE: Final = "ventilation_type"
CONF_UNCONTROLLED_RADIATOR: Final = "uncontrolled_radiator"
CONF_BATTERIES: Final = "battery_entities"
BATTERY_LOW_PERCENT: Final = 20
CONF_VENTILATION: Final = "ventilation_entity"
CONF_SCHEDULE: Final = "schedule_entity"
CONF_COMFORT_START: Final = "comfort_start_entity"
CONF_COMFORT_END: Final = "comfort_end_entity"
VENTILATION_TYPES: Final = (
    "none",
    "natural",
    "mechanical_supply",
    "mechanical_exhaust",
    "balanced_hr",
    "hybrid",
    "unknown",
)
#: Types where a fan exists whose level can be measured.
MECHANICAL_VENTILATION: Final = ("mechanical_supply", "mechanical_exhaust", "balanced_hr", "hybrid")

ROOM_ENTITY_KEYS: Final = (
    CONF_TEMPERATURE,
    CONF_EXTRA_TEMPERATURES,
    CONF_CLIMATE,
    CONF_TARGET,
    CONF_HEAT_DEMAND,
    CONF_HUMIDITY,
    CONF_VALVE,
    CONF_WINDOWS,
    CONF_PRESENCE,
    CONF_POWER,
    CONF_ENERGY,
    CONF_FLOW_TEMP,
    CONF_RETURN_TEMP,
    CONF_VENTILATION_TYPE,
    CONF_VENTILATION,
    CONF_UNCONTROLLED_RADIATOR,
    CONF_BATTERIES,
    CONF_SCHEDULE,
    CONF_COMFORT_START,
    CONF_COMFORT_END,
)

HEAT_SOURCES: Final = (
    "gas_boiler",
    "heat_pump",
    "hybrid",
    "airco",
    "electric_convector",
    "infrared",
    "electric_floor",
    "district",
    "other",
)
HOUSE_TYPES: Final = ("apartment", "terraced", "corner", "semi_detached", "detached", "other")
INSULATION_LEVELS: Final = ("poor", "moderate", "good", "very_good", "unknown")
HEATING_SYSTEMS: Final = ("radiators", "floor_heating", "mixed", "air", "electric", "other")

DEFAULT_SCAN_INTERVAL_MIN: Final = 30
DEFAULT_SEASON_DEGREE_DAYS: Final = 2900.0
DEFAULT_MIN_COMFORT: Final = 18.0
DEFAULT_MAX_OVERSHOOT: Final = 1.0

#: Detailed state history window. The recorder purges states after
#: ``purge_keep_days`` (default 10); we never ask for more than it keeps.
HISTORY_DAYS: Final = 10
#: Long-term statistics window (hourly means/changes are kept indefinitely).
STATISTICS_DAYS: Final = 90
ANALYSIS_WINDOWS: Final = (7, 14, 30, 90)

STARTUP_DELAY: Final = timedelta(seconds=60)
EXPORT_DIR: Final = "heating_optimizer"
SERVICE_EXPORT: Final = "export_report"
SERVICE_REFRESH: Final = "refresh"

# --- automatic control -------------------------------------------------------
CONTROL_MODES: Final = ("off", "shadow", "active")
SEASON_MODES: Final = ("auto", "heating", "summer")
DEFAULT_COMFORT: Final = 20.0
DEFAULT_ECO: Final = 16.0
DEFAULT_ALLOWED_DROP: Final = 0.5
DEFAULT_MAX_TEMPERATURE: Final = 22.0
DEFAULT_MIN_INTERVAL_MIN: Final = 15
DEFAULT_MAX_CHANGES_PER_DAY: Final = 40
DEFAULT_PREHEAT_MIN: Final = 60
DEFAULT_MAX_OFFSET: Final = 3.0
#: Re-send a compensated command only when it drifted at least this much
#: (unless the room decision itself changed) - keeps cloud API use low.
COMPENSATION_DEADBAND: Final = 1.0
#: A room sensor that did not change for this long is treated as stale.
ROOM_SENSOR_STALE: Final = timedelta(hours=6)
DEFAULT_WINDOW_DELAY: Final = 2  # minutes a window/door must be open before heating goes down
DEFAULT_PRESENCE_DELAY: Final = 5  # minutes of presence before heating starts
DEFAULT_ABSENCE_DELAY: Final = 30  # minutes without presence before heating stops
NO_EFFECT_AFTER: Final = timedelta(hours=3)  # full heat request without warming
NO_EFFECT_PAUSE: Final = timedelta(hours=6)  # then ask no heat for this long
NO_EFFECT_MIN_DEMAND: Final = 90.0  # % heat request that counts as "full"
STARTUP_HOLD: Final = timedelta(minutes=15)  # no commands before the first analysis (max)
CONTROL_TICK: Final = timedelta(minutes=1)

# --- full takeover: the optimizer is the only writer ------------------------
#: tado overlays with a timer: when HA stops, every room falls back to the
#: tado schedule (the safety net) within this time
DEFAULT_OVERLAY_MIN: Final = 180
#: refresh an own overlay once less than this is left
OVERLAY_REFRESH_MIN: Final = 60
#: a manual change is respected this long, then the optimizer takes over
DEFAULT_RESUME_AFTER_MIN: Final = 120
#: a setpoint change this soon after an own write is not a manual change
OWN_WRITE_GRACE: Final = timedelta(minutes=2)
#: read back after a write (about two tado poll cycles)
VERIFY_AFTER: Final = timedelta(minutes=10)
#: no reading of the thermostat newer than a write for this long: "no data"
#: (tado sometimes reports only every 30 minutes, so not much shorter)
VERIFY_STALE_AFTER: Final = timedelta(minutes=60)
#: room below its safety limit this long while the setpoint is above it
LIMIT_BREACH_AFTER: Final = timedelta(minutes=30)
#: an overlay this long past the end of our own timer is someone else's
FOREIGN_OVERLAY_GRACE: Final = timedelta(minutes=15)
#: own API writes per day (shared tado quota); above 80 % only limit raises
DEFAULT_WRITE_BUDGET: Final = 500
DEFAULT_LIMIT_DROP_HOUR: Final = 4
DEFAULT_HARD_MIN: Final = 12.0
CONTROL_CSV: Final = "control_log.csv"
CONTROL_CSV_MAX_BYTES: Final = 5_000_000
EVENT_CONTROL_ACTION: Final = "heating_optimizer_control_action"

PANEL_URL: Final = "heating-optimizer"
PANEL_COMPONENT: Final = "heating-optimizer-panel"
PANEL_STATIC_URL: Final = "/heating_optimizer_static"
