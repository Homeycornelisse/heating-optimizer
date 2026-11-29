"""Notifier: sending, failures, analysis alerts and the weekly summary (SYNTHETIC)."""

from datetime import timedelta
from types import SimpleNamespace

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.heating_optimizer.notifier import Notifier


def _result(now, *, frozen: bool, mould: bool):
    end = (now - timedelta(minutes=30)).isoformat()
    start = (now - timedelta(hours=5, minutes=30)).isoformat()
    issue = SimpleNamespace(code="flatline", start=start, end=end, source="sensor.x", details={"value": 19.5})
    room = SimpleNamespace(
        room_id="r1", name="Kantoor",
        quality=SimpleNamespace(issues=[issue] if frozen else []),
        mould_risk_hours=SimpleNamespace(value=3.0),
    )
    recs = [SimpleNamespace(code="mould_risk_setback", room="Kantoor")] if mould else []
    return SimpleNamespace(rooms=[room], recommendations=recs)


async def test_send_to_entities_and_service_and_survive_failures(hass: HomeAssistant) -> None:
    sent = async_mock_service(hass, "notify", "send_message")
    legacy = async_mock_service(hass, "notify", "phone")
    n = Notifier(hass, None, entities=["notify.a"], service="notify.phone", types=["sensor", "mould"])
    assert n.enabled and n.lang == "en" and n.service == "phone"
    await n.async_send("t", "m")
    assert sent[0].data == {"entity_id": "notify.a", "title": "t", "message": "m"} and legacy[0].data["title"] == "t"

    def boom(call: ServiceCall) -> None:
        raise RuntimeError("offline")

    hass.services.async_register("notify", "send_message", boom)
    hass.services.async_register("notify", "phone", boom)
    await n.async_send("t", "m")  # logged, not raised


async def test_alerts_from_analysis(hass: HomeAssistant) -> None:
    sent = async_mock_service(hass, "notify", "send_message")
    n = Notifier(hass, None, entities=["notify.a"], service=None, types=["sensor", "mould"])
    now = dt_util.utcnow()
    await n.async_check_result(_result(now, frozen=True, mould=True))
    titles = [c.data["title"] for c in sent]
    assert any("same value" in t for t in titles) and any("Mould" in t for t in titles)
    assert "5 hours" in sent[0].data["message"]
    # all fine: nothing new, the alerts are resolved
    await n.async_check_result(_result(now, frozen=False, mould=False))
    assert len(sent) == 2
    await n.async_check_result(None)


async def test_disabled_and_bad_parameters(hass: HomeAssistant) -> None:
    sent = async_mock_service(hass, "notify", "send_message")
    off = Notifier(hass, None, entities=[], service=None, types=["sensor"])
    assert not off.enabled
    await off.async_check_result(_result(dt_util.utcnow(), frozen=True, mould=False))
    n = Notifier(hass, None, entities=["notify.a"], service=None, types=["sensor"])
    assert await n.async_alert("sensor", "k", {"room": "X"}) is False  # missing parameters
    assert sent == []


async def test_weekly_summary(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-11-30 08:04:00+00:00")  # Monday 09:04 Amsterdam
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    hass.config.language = "nl"
    n = Notifier(hass, None, entities=["notify.a"], service=None, types=["weekly"])
    calls = []

    async def weekly() -> None:
        calls.append(1)

    n.async_start(weekly)
    freezer.tick(timedelta(minutes=1))
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls == [1]
    n.async_stop()
    n.async_stop()  # twice is fine

    body = n.weekly_body(SimpleNamespace(recommendations=[1, 2]), 12.34, 1.3, SimpleNamespace(value=11.6))
    assert body == "Gas afgelopen 7 dagen: 12,3 m³ (€ 16,04). Gemeten besparing sinds de regeling aan staat: 12 %. 2 advies(en) in Heating Optimizer."
    hass.config.language = "en"
    assert n.weekly_body(None, None, None, None) == "0 recommendation(s) in Heating Optimizer."
