"""First-order (1R1C) thermal model.

Without heat input a room cools exponentially towards an equilibrium
temperature ``Te``::

    T(t) = Te + (T0 - Te) * exp(-t / tau)

``tau = R * C`` is the thermal time constant (hours). ``Te`` equals the
outdoor temperature only for a room that exchanges heat exclusively with the
outside. In a real home neighbouring heated rooms, the ground and internal
gains keep ``Te`` higher; the difference ``Te - T_outdoor`` is reported as the
influence of the rest of the house.

The model is fitted by a grid search over ``tau`` (log-spaced). For every
candidate ``tau`` the model is linear in ``Te`` and ``A = T0 - Te`` and solved
with ordinary least squares. This is robust, dependency-free and deterministic.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

TAU_MIN_H = 0.5
TAU_MAX_H = 300.0
_GRID = [TAU_MIN_H * (TAU_MAX_H / TAU_MIN_H) ** (i / 239) for i in range(240)]


@dataclass(slots=True)
class RCFit:
    tau_h: float
    equilibrium: float
    amplitude: float
    r_squared: float
    rmse: float
    n: int
    #: True when ``Te`` was fixed (to the outdoor temperature) instead of fitted.
    fixed_equilibrium: bool
    #: True when the best ``tau`` hit the edge of the search grid.
    at_bound: bool

    def predict(self, t_h: float) -> float:
        return self.equilibrium + self.amplitude * math.exp(-t_h / self.tau_h)


def _ols(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float, float] | None:
    """Return (intercept, slope, sse) for y = a + b*x."""
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 1e-12:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    b = sxy / sxx
    a = my - b * mx
    sse = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys, strict=True))
    return a, b, sse


def fit_cooling(
    t_hours: Sequence[float],
    temps: Sequence[float],
    *,
    fixed_equilibrium: float | None = None,
) -> RCFit | None:
    """Fit the exponential cooling curve. Returns ``None`` if not identifiable."""
    if len(t_hours) != len(temps) or len(temps) < 4:
        return None
    n = len(temps)
    mean_t = sum(temps) / n
    sst = sum((y - mean_t) ** 2 for y in temps)
    if sst <= 1e-9:
        return None

    best: tuple[float, float, float, float] | None = None  # sse, tau, te, amp
    for tau in _GRID:
        xs = [math.exp(-t / tau) for t in t_hours]
        if fixed_equilibrium is None:
            res = _ols(xs, temps)
            if res is None:
                continue
            te, amp, sse = res
        else:
            te = fixed_equilibrium
            sxx = sum(x * x for x in xs)
            if sxx <= 1e-12:
                continue
            amp = sum(x * (y - te) for x, y in zip(xs, temps, strict=True)) / sxx
            sse = sum((y - te - amp * x) ** 2 for x, y in zip(xs, temps, strict=True))
        if amp <= 0:  # must be cooling towards Te
            continue
        if best is None or sse < best[0]:
            best = (sse, tau, te, amp)
    if best is None:
        return None
    sse, tau, te, amp = best
    return RCFit(
        tau_h=tau,
        equilibrium=te,
        amplitude=amp,
        r_squared=1.0 - sse / sst,
        rmse=math.sqrt(sse / n),
        n=n,
        fixed_equilibrium=fixed_equilibrium is not None,
        at_bound=tau in (_GRID[0], _GRID[-1]),
    )


def time_to_reach(fit: RCFit, start: float, target: float) -> float | None:
    """Hours for the free-cooling model to drop from ``start`` to ``target``."""
    if not fit.equilibrium < target < start:
        return None
    return fit.tau_h * math.log((start - fit.equilibrium) / (target - fit.equilibrium))
