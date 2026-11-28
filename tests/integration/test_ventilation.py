"""Ventilation level mapping and room configuration (SYNTHETIC states)."""

from homeassistant.core import HomeAssistant, State

from custom_components.heating_optimizer.adapters.ha_recorder import ventilation_level
from custom_components.heating_optimizer.coordinator import room_config_from_subentry


def test_ventilation_level_mapping(hass: HomeAssistant) -> None:
    assert ventilation_level(State("fan.wtw", "off", {"percentage": 0})) == 0.0
    assert ventilation_level(State("fan.wtw", "on", {"percentage": 66})) == 66.0
    assert ventilation_level(State("fan.wtw", "on", {})) == 100.0
    sel = {"options": ["Stand 1", "Stand 2", "Stand 3"]}
    assert ventilation_level(State("input_select.ventilatie_standen", "Stand 3", sel)) == 2.0
    assert ventilation_level(State("input_select.ventilatie_standen", "Onbekend", sel)) is None
    assert ventilation_level(State("switch.afzuiging", "on")) == 1.0
    assert ventilation_level(State("sensor.fan_speed", "42.5")) == 42.5
    assert ventilation_level(State("sensor.fan_speed", "unavailable")) is None


def test_room_config_reads_ventilation() -> None:
    rc = room_config_from_subentry(
        "s1",
        "Badkamer",
        {"area_id": "badkamer", "climate_entity": "climate.badkamer", "ventilation_type": "hybrid",
         "ventilation_entity": "input_select.ventilatie_standen"},
    )
    assert rc.ventilation_type == "hybrid"
    assert rc.ventilation == "input_select.ventilatie_standen"
