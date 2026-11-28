"""Shared test configuration.

The calculation core is imported as a top-level package ``heating_core`` so
its tests run without Home Assistant installed.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_PARENT = ROOT / "custom_components" / "heating_optimizer"
if str(CORE_PARENT) not in sys.path:
    sys.path.insert(0, str(CORE_PARENT))
