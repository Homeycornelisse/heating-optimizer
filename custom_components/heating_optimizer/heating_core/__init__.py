"""Heating Optimizer calculation core.

Platform-independent analysis engine. This package MUST NOT import anything
from Home Assistant (or Homey). Platform adapters translate their native data
into the models in :mod:`heating_core.models` and call the analysis functions.

The package lives inside the integration folder so that HACS (which only
installs ``custom_components/<domain>/``) ships it together with the
integration. It only uses the Python standard library.
"""

CORE_VERSION = "0.1.0"
