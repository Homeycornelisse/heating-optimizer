from datetime import UTC, datetime, timedelta

import pytest
from heating_core.models.config import HeatSourceConfig, HeatSourceType
from heating_core.models.results import Confidence, Provenance
from heating_core.models.timeseries import TimeSeries
from heating_core.pricing.energy import breakeven_cop, cost_of_intervals, heat_cost_per_kwh, split_gas_heating

T = datetime(2026, 1, 1, tzinfo=UTC)


def test_gas_heat_cost_per_kwh():
    src = HeatSourceConfig(HeatSourceType.GAS_BOILER, 0.9)
    # 1.266 EUR/m3 / (9.769 kWh/m3 * 0.9) = 0.1440 EUR/kWh heat
    assert heat_cost_per_kwh(src, gas_price=1.266, electricity_price=None) == pytest.approx(0.1440, abs=1e-4)


def test_electric_and_heat_pump_cost():
    conv = HeatSourceConfig(HeatSourceType.ELECTRIC_CONVECTOR)
    hp = HeatSourceConfig(HeatSourceType.HEAT_PUMP, 4.0)
    assert heat_cost_per_kwh(conv, gas_price=None, electricity_price=0.30) == pytest.approx(0.30)
    assert heat_cost_per_kwh(hp, gas_price=None, electricity_price=0.30) == pytest.approx(0.075)
    assert heat_cost_per_kwh(hp, gas_price=1.2, electricity_price=None) is None


def test_default_efficiency_used_when_not_configured():
    assert HeatSourceConfig(HeatSourceType.INFRARED).effective_efficiency == 1.0
    assert HeatSourceConfig(HeatSourceType.GAS_BOILER).effective_efficiency == 0.9


def test_breakeven_cop():
    # 0.30 * 9.769 * 0.9 / 1.25 = 2.110
    assert breakeven_cop(gas_price=1.25, electricity_price=0.30) == pytest.approx(2.110, abs=0.01)


def test_fixed_and_dynamic_tariff():
    intervals = [(T + timedelta(hours=i), T + timedelta(hours=i + 1), 1.0) for i in range(3)]
    assert cost_of_intervals(intervals, 0.25) == (0.75, 0)
    prices = TimeSeries.from_pairs("price", [(T, 0.10), (T + timedelta(hours=1), 0.30)])
    cost, missing = cost_of_intervals(intervals, prices)
    assert cost == pytest.approx(0.10 + 0.30 + 0.30)
    assert missing == 0
    late = TimeSeries.from_pairs("price", [(T + timedelta(hours=1), 0.30)])
    cost, missing = cost_of_intervals(intervals, late)
    assert missing == 1 and cost == pytest.approx(0.60)
    assert cost_of_intervals(intervals, None) == (None, 0)


def test_gas_split_heating_vs_other():
    hours = [T + timedelta(hours=i) for i in range(72)]
    heating = set(hours[::2])
    # 0.05 m3/h baseline (hot water/cooking) every hour, +0.3 in heating hours
    gas = [(h, 0.05 + (0.3 if h in heating else 0.0)) for h in hours]
    split = split_gas_heating(gas, heating)
    assert split.heating.value == pytest.approx(36 * 0.3, abs=1e-6)
    assert split.heating.provenance == Provenance.ESTIMATED
    assert split.heating.confidence == Confidence.LOW  # 36 non-heating hours < 48
    assert split.heating.low <= split.heating.value <= split.heating.high
    assert split.total == pytest.approx(sum(v for _, v in gas))


def test_gas_split_without_baseline_is_low_confidence_band():
    hours = [T + timedelta(hours=i) for i in range(5)]
    split = split_gas_heating([(h, 0.2) for h in hours], set(hours))
    assert split.heating.confidence == Confidence.LOW
    assert split.heating.low == 0.0 and split.heating.high == pytest.approx(1.0)


def test_gas_split_no_heating_hours():
    hours = [T + timedelta(hours=i) for i in range(5)]
    split = split_gas_heating([(h, 0.1) for h in hours], set())
    assert split.heating.value == 0.0


def test_gas_split_with_unknown_demand_is_unknown_not_zero():
    hours = [T + timedelta(hours=i) for i in range(5)]
    split = split_gas_heating([(h, 0.2) for h in hours], set(), known_hours=set())
    assert split.heating.value is None
    assert split.heating.confidence == Confidence.INSUFFICIENT


def test_gas_split_with_partly_unknown_demand_widens_band():
    hours = [T + timedelta(hours=i) for i in range(60)]
    known = set(hours[:50])
    heating = set(hours[:50:2])
    gas = [(h, 0.05 + (0.3 if h in heating else 0.0)) for h in hours]
    split = split_gas_heating(gas, heating, known_hours=known)
    assert split.heating.value == pytest.approx(25 * 0.3, abs=1e-6)
    assert split.heating.confidence == Confidence.LOW
    assert split.heating.high >= split.heating.value + 10 * 0.05 - 1e-9
    assert "unknown heat demand" in split.heating.note
