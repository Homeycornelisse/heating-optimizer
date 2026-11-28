"""Energy and cost model, independent of any platform."""

from .energy import (
    GasSplit,
    breakeven_cop,
    cost_of_intervals,
    heat_cost_per_kwh,
    split_gas_heating,
)

__all__ = [
    "GasSplit",
    "breakeven_cop",
    "cost_of_intervals",
    "heat_cost_per_kwh",
    "split_gas_heating",
]
