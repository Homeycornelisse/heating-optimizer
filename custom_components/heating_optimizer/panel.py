"""Sidebar panel: a read-only overview served by the integration itself.

The panel is a plain web component (``frontend/heating-optimizer-panel.js``,
no build step, no external libraries). It reads the analysis through the
``heating_optimizer/result`` WebSocket command and history through Home
Assistant's own history API.
"""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PANEL_COMPONENT, PANEL_STATIC_URL, PANEL_URL

_LOGGER = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).parent / "frontend"
JS_FILE = "heating-optimizer-panel.js"
_STATIC_KEY = f"{DOMAIN}_static_registered"


def _version() -> str:
    import json

    try:
        return json.loads((Path(__file__).parent / "manifest.json").read_text())["version"]
    except (OSError, ValueError, KeyError):
        return "0"


async def async_register_panel(hass: HomeAssistant, title: str) -> None:
    if not hass.data.get(_STATIC_KEY):
        # Static paths cannot be unregistered; register them once per run.
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
        hass.data[_STATIC_KEY] = True
    if PANEL_URL in hass.data.get(frontend.DATA_PANELS, {}):
        return
    version = await hass.async_add_executor_job(_version)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name=PANEL_COMPONENT,
        sidebar_title=title,
        sidebar_icon="mdi:radiator",
        module_url=f"{PANEL_STATIC_URL}/{JS_FILE}?v={version}",
        embed_iframe=False,
        require_admin=False,
    )


def async_remove_panel(hass: HomeAssistant) -> None:
    frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)
