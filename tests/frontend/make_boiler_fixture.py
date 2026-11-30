"""Write tests/frontend/fixtures/boiler.json from the real analysis code (ALL DATA SYNTHETIC).

Run from the repository root:  python tests/frontend/make_boiler_fixture.py
tests/core/test_frontend_fixture.py fails when the fixture no longer has
the shape the analysis returns, so panel and backend cannot drift apart.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "custom_components" / "heating_optimizer"), str(ROOT / "tests" / "core")]

from heating_core.analytics.boiler_analysis import BoilerInputs, analyze  # noqa: E402
from heating_core.analytics.burner import DetectionParams  # noqa: E402
from heating_core.analytics.cycling_causes import cycling_causes  # noqa: E402
from heating_core.analytics.water import WaterKind  # noqa: E402
from synthetic_boiler import T0, cycling_day, gas_readings, trace  # noqa: E402


def payload(threshold: float) -> dict:
    samples, truth, end = trace(cycling_day(100), seed=7)
    gas = gas_readings(truth, T0, end)
    demand = {"living": [(T0, 0.0), (T0.replace(hour=0, minute=40), 40.0)]}
    water = [(T0, 0.0), (T0.replace(hour=3, minute=0), 8.0), (T0.replace(hour=3, minute=9), 0.0)]
    a = analyze(BoilerInputs(T0, end, DetectionParams(threshold, pump_on=20), power=samples, gas=gas, demand=demand,
                             water=water, water_kind=WaterKind.FLOW_L_MIN, water_kind_source="unit",
                             sensors={"power": "sensor.cv_ketel_power"}, electricity_price=0.3,
                             min_input_kw=8.0, max_input_kw=36.3))
    rooms = {"living": a.demand_installation or []}
    reliable = a.reliability in ("high", "medium")
    return {
        "boiler": {"brand": "Testketel", "power_entity": "sensor.cv_ketel_power", "run_threshold": 20,
                   "burner_threshold": threshold, "water_entity": "sensor.flow"},
        "now": True, "burner_now": False, "power_now": 57.3, "flow": None, "return": None, "condensing": None,
        "kwh_24h": a.kwh, "cost_24h": a.as_dict()["cost"],
        "analysis": a.as_dict(),
        "causes": cycling_causes(a.detection.burner, start=T0, end=end, room_demand=rooms, reliable=reliable,
                                 load=a.load),
        "gas": {
            "period": {"start": "2026-11-01T00:00:00+01:00", "end": "2026-11-30T12:00:00+01:00",
                       "timezone": "Europe/Amsterdam"},
            "hours_in_period": 707, "hours_with_gas_data": 707, "demand_known_share": 0.98,
            "total_m3": 70.3,
            "heating_m3": {"value": 62.2, "unit": "m³", "provenance": "estimated", "confidence": "medium",
                           "low": 57.9, "high": 64.0, "samples": 0, "note": None},
            "dhw_m3": None, "dhw_reason": "not_separable_from_cooking", "other_m3": 8.1,
            "baseline_m3_per_hour": 0.011, "heating_hours": 512, "other_hours": 195,
            "price": {"value": 1.266, "source": "fixed"},
            "cost": {"total": {"value": 89.0}, "heating": {"value": 78.71}, "other": 10.29},
            "method": "baseline_split",
        },
        "day": None, "burner": None,
    }


def main() -> None:
    out = {"unreliable": payload(55.0), "reliable": payload(66.0)}
    path = ROOT / "tests" / "frontend" / "fixtures" / "boiler.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
