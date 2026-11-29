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
