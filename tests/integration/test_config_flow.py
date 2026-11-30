"""Config flow and room subentry flow."""

from homeassistant import config_entries
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.heating_optimizer.const import (
    CONF_AREA,
    CONF_CLIMATE,
    CONF_GAS_PRICE,
    CONF_HEAT_DEMAND,
    CONF_HEAT_SOURCE,
    CONF_TEMPERATURE,
    DOMAIN,
    SUBENTRY_ROOM,
)


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HEAT_SOURCE: "gas_boiler", CONF_GAS_PRICE: 1.25}
    )
    assert result["step_id"] == "building"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_HEAT_SOURCE: "gas_boiler", CONF_GAS_PRICE: 1.25}


async def test_single_instance(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "gas_boiler"}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT


async def test_room_subentry_flow_suggests_area_entities(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "gas_boiler"})
    entry.add_to_hass(hass)
    area = ar.async_get(hass).async_create("Slaapkamer")
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    device = dev_reg.async_get_or_create(config_entry_id=other.entry_id, identifiers={("test", "tado1")})
    dev_reg.async_update_device(device.id, area_id=area.id)
    ent_reg.async_get_or_create("climate", "test", "c1", device_id=device.id, suggested_object_id="slaapkamer")
    ent_reg.async_get_or_create("sensor", "test", "h1", device_id=device.id, suggested_object_id="slaapkamer_verwarmen")
    hass.states.async_set("sensor.slaapkamer_verwarmen", "0", {"unit_of_measurement": "%"})

    result = await hass.config_entries.subentries.async_init((entry.entry_id, SUBENTRY_ROOM), context={"source": "user"})
    assert result["step_id"] == "user"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {CONF_AREA: area.id})
    assert result["step_id"] == "entities"
    schema = result["data_schema"].schema
    suggested = {str(k): k.description.get("suggested_value") for k in schema if k.description}
    assert suggested.get(CONF_CLIMATE) == "climate.slaapkamer"
    assert suggested.get(CONF_HEAT_DEMAND) == "sensor.slaapkamer_verwarmen"

    # A temperature source is required
    bad = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert bad["errors"] == {"base": "need_temperature"}
    done = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {CONF_CLIMATE: "climate.slaapkamer", CONF_HEAT_DEMAND: "sensor.slaapkamer_verwarmen"}
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    sub = next(iter(entry.subentries.values()))
    assert sub.title == "Slaapkamer"
    assert sub.data[CONF_AREA] == area.id

    # same area twice is refused
    again = await hass.config_entries.subentries.async_init((entry.entry_id, SUBENTRY_ROOM), context={"source": "user"})
    again = await hass.config_entries.subentries.async_configure(again["flow_id"], {CONF_AREA: area.id})
    assert again["errors"] == {CONF_AREA: "area_already_configured"}


async def test_options_flow(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HEAT_SOURCE: "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(
                data={CONF_AREA: "x", CONF_TEMPERATURE: "sensor.t"}, subentry_type=SUBENTRY_ROOM, title="X", unique_id="x"
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_HEAT_SOURCE: "heat_pump", "efficiency": 3.8}
    )
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"min_comfort_temperature": 19})
    assert result["step_id"] == "presence"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"away_persons": ["person.ruud"], "away_delay_minutes": 20}
    )
    assert result["step_id"] == "notify"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"notify_service": "notify.mobile_app_phone", "notify_types": ["window"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["away_persons"] == ["person.ruud"]
    assert entry.options["notify_service"] == "mobile_app_phone"
    assert entry.options[CONF_HEAT_SOURCE] == "heat_pump"
    assert entry.options["min_comfort_temperature"] == 19


async def test_energy_dashboard_suggestions(hass: HomeAssistant) -> None:
    """Gas and grid settings are read from the Energy dashboard (SYNTHETIC)."""
    from unittest.mock import AsyncMock, MagicMock, patch

    from custom_components.heating_optimizer.config_flow import energy_dashboard_suggestions

    assert await energy_dashboard_suggestions(hass) == {}  # energy not loaded
    hass.config.components.add("energy")
    prefs = {
        "energy_sources": [
            {"type": "gas", "stat_energy_from": "sensor.gas", "number_energy_price": 1.3,
             "entity_energy_price": "sensor.gas_price"},
            {"type": "grid", "flow_from": [{"stat_energy_from": "sensor.grid", "number_energy_price": 0.3}],
             "entity_energy_price": "sensor.grid_price"},
            {"type": "solar"},
        ]
    }
    manager = MagicMock(data=prefs)
    with patch("homeassistant.components.energy.data.async_get_manager", AsyncMock(return_value=manager)):
        out = await energy_dashboard_suggestions(hass)
    assert out == {
        "gas_meter": "sensor.gas", "gas_price": 1.3, "gas_price_entity": "sensor.gas_price",
        "electricity_meter": "sensor.grid", "electricity_price": 0.3, "electricity_price_entity": "sensor.grid_price",
    }
    with patch("homeassistant.components.energy.data.async_get_manager", AsyncMock(return_value=MagicMock(data=None))):
        assert await energy_dashboard_suggestions(hass) == {}
    with patch("homeassistant.components.energy.data.async_get_manager", AsyncMock(side_effect=RuntimeError)):
        assert await energy_dashboard_suggestions(hass) == {}


async def test_room_suggestions_all_kinds(hass: HomeAssistant) -> None:
    """Humidity, power, windows and presence are recognised; disabled entities skipped (SYNTHETIC)."""
    from custom_components.heating_optimizer.config_flow import suggest_room_entities

    area = ar.async_get(hass).async_create("Kantoor")
    ent_reg = er.async_get(hass)

    def add(domain, uid, dc, **kw):
        e = ent_reg.async_get_or_create(domain, "test", uid, original_device_class=dc, **kw)
        ent_reg.async_update_entity(e.entity_id, area_id=area.id)
        return e.entity_id

    t = add("sensor", "t", "temperature")
    h = add("sensor", "h", "humidity")
    p = add("sensor", "p", "power")
    w = add("binary_sensor", "w", "window")
    d = add("binary_sensor", "d", "door")
    m = add("binary_sensor", "m", "motion")
    off = add("sensor", "x", "temperature", disabled_by=er.RegistryEntryDisabler.USER)
    out = suggest_room_entities(hass, area.id)
    assert out["temperature_sensor"] == t and out["humidity_sensor"] == h and out["power_sensor"] == p
    assert out["window_sensors"] == [w, d] and out["presence_sensor"] == [m]
    assert off not in out.values()


async def test_room_reconfigure(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HEAT_SOURCE: "gas_boiler"},
        subentries_data=[
            ConfigSubentryData(data={CONF_AREA: "kantoor", CONF_CLIMATE: "climate.k"}, subentry_type=SUBENTRY_ROOM,
                               title="Kantoor", unique_id="kantoor")
        ],
    )
    entry.add_to_hass(hass)
    sub_id = next(iter(entry.subentries))
    result = await entry.start_subentry_reconfigure_flow(hass, sub_id)
    assert result["step_id"] == "reconfigure"
    bad = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert bad["errors"] == {"base": "need_temperature"}
    done = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {CONF_TEMPERATURE: "sensor.kantoor"}
    )
    assert done["type"] is FlowResultType.ABORT and done["reason"] == "reconfigure_successful"
    assert entry.subentries[sub_id].data == {CONF_AREA: "kantoor", CONF_TEMPERATURE: "sensor.kantoor"}


async def test_old_single_presence_sensor_shows_as_list_in_reconfigure(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_HEAT_SOURCE: "gas_boiler"},
        subentries_data=[ConfigSubentryData(
            data={CONF_AREA: "k", CONF_CLIMATE: "climate.k", "presence_sensor": "binary_sensor.pir"},
            subentry_type=SUBENTRY_ROOM, title="K", unique_id="k")],
    )
    entry.add_to_hass(hass)
    result = await entry.start_subentry_reconfigure_flow(hass, next(iter(entry.subentries)))
    schema = result["data_schema"].schema
    suggested = {str(k): k.description.get("suggested_value") for k in schema if k.description}
    assert suggested["presence_sensor"] == ["binary_sensor.pir"]
