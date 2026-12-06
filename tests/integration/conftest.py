"""Fixtures for Home Assistant integration tests (needs pytest-homeassistant-custom-component)."""

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Recorder (our dependency) first, then allow loading custom_components/."""
    return


@pytest.fixture(autouse=True)
def control_without_waiting_for_analysis(request, monkeypatch):
    """Control tests act at once; the startup hold has its own test."""
    if "startup_hold" in request.keywords:
        return
    from custom_components.heating_optimizer.control import ControlManager

    monkeypatch.setattr(ControlManager, "analysis_ready", property(lambda self: True))


@pytest.fixture(autouse=True)
def rooms_start_automatic(request, monkeypatch):
    """Most tests are about automatic comfort/eco: rooms start as if the old
    "automatic control" switch was on. A new room really starts on "monitor";
    tests marked ``default_room_mode`` see that."""
    if "default_room_mode" in request.keywords:
        return
    from custom_components.heating_optimizer.select import RoomModeSelect

    original = RoomModeSelect._migrate_switch

    async def migrate(self):
        return await original(self) or "auto"

    monkeypatch.setattr(RoomModeSelect, "_migrate_switch", migrate)
