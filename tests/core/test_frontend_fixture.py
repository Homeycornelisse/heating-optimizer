"""The panel's boiler fixture has the shape the analysis returns (SYNTHETIC)."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _keys(d, prefix=""):
    out = set()
    if isinstance(d, dict):
        for k, v in d.items():
            out.add(prefix + k)
            if k not in ("activity", "issues", "per_room", "counts", "params", "rooms"):
                out |= _keys(v, prefix + k + ".")
    return out


def test_boiler_fixture_matches_the_analysis_output():
    spec = importlib.util.spec_from_file_location("mk", ROOT / "tests" / "frontend" / "make_boiler_fixture.py")
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    fixture = json.loads((ROOT / "tests" / "frontend" / "fixtures" / "boiler.json").read_text())
    for name, threshold in (("unreliable", 55.0), ("reliable", 66.0)):
        fresh = json.loads(json.dumps(mk.payload(threshold), default=str))
        assert _keys(fixture[name]["analysis"]) == _keys(fresh["analysis"]), "run tests/frontend/make_boiler_fixture.py"
        assert fixture[name]["analysis"]["reliability"] == fresh["analysis"]["reliability"]
