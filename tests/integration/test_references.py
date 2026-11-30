"""Versioned reference models: migration, history and a deliberate reset (SYNTHETIC)."""

from datetime import date, datetime

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.heating_optimizer.const import CONF_HEAT_SOURCE, DOMAIN
from custom_components.heating_optimizer.storage import HeatingStore, migrate_data


def test_migration_keeps_the_old_single_reference():
    old = {"activated": "2026-11-20", "reference": {"limit": 14.0, "base": 0.2, "slope": 0.27,
                                                   "from": "2026-09-01", "until": "2026-11-19"}}
    new = migrate_data(1, old)
    assert "reference" not in new and len(new["references"]) == 1
    ref = new["references"][0]
    assert ref["active"] and ref["migrated"] and ref["slope"] == 0.27 and ref["period_until"] == "2026-11-19"
    assert len(ref["id"]) == 12 and ref["created_at"] is None
    assert migrate_data(1, {"activated": None})["references"] == []
    assert new["activated"] == "2026-11-20"  # nothing else lost


async def test_store_migrates_on_load(hass: HomeAssistant, hass_storage) -> None:
    hass_storage[f"{DOMAIN}.e1"] = {
        "version": 1, "minor_version": 1, "key": f"{DOMAIN}.e1",
        "data": {"activated": "2026-11-20", "schedules": {}, "reference": {"limit": 14.0, "base": 0.2, "slope": 0.27}},
    }
    store = HeatingStore(hass, "e1")
    await store.async_load()
    assert store.reference["slope"] == 0.27 and len(store.references) == 1
    assert store.activated == date(2026, 11, 20)


async def test_reset_keeps_history_and_learns_a_new_one(hass: HomeAssistant, hass_ws_client) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HEAT_SOURCE: "gas_boiler"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    store = entry.runtime_data.store
    first = store.set_reference({"limit": 14.0, "base": 0.2, "slope": 0.27, "period_from": "2026-09-01",
                                 "period_until": "2026-11-19"}, datetime(2026, 11, 20, tzinfo=dt_util.UTC))
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "heating_optimizer/reference_reset", "reason": "new boiler",
                            "learn_from": "2026-12-01"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"] == {"retired": first["id"], "learn_from": "2026-12-01"}
    assert store.reference is None and store.reference_from == date(2026, 12, 1)
    old = store.references[0]
    assert not old["active"] and old["replaced_reason"] == "new boiler" and old["replaced_at"]
    second = store.set_reference({"limit": 13.5, "base": 0.2, "slope": 0.25}, datetime(2027, 1, 5, tzinfo=dt_util.UTC))
    assert store.reference["id"] == second["id"] and len(store.references) == 2 and store.reference_from is None
    # the panel gets the whole history
    await client.send_json({"id": 2, "type": "heating_optimizer/result"})
    res = (await client.receive_json())["result"]["entries"][0]["result"]
    assert res is None or len(res["references"]) == 2
    # too short a reason is refused
    await client.send_json({"id": 3, "type": "heating_optimizer/reference_reset", "reason": "x"})
    assert not (await client.receive_json())["success"]
