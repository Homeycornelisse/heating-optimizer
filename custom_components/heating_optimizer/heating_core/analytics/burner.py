"""Burner and pump activity of a boiler, from a direct signal or its electricity.

Two sources, never mixed up:

* **direct**: a burner on/off signal (OpenTherm flame, a boiler integration).
  Its starts are *confirmed* starts.
* **indirect**: the electrical power of the boiler (smart plug). A gas
  burner uses no electricity itself; what the plug sees is the fan (only
  while the burner burns), the pump (while heat is moved, also before and
  after the burner) and the electronics. The power level can therefore only
  *suggest* that the burner burns. Results are **estimates**.

Why one threshold is not enough (audit HO-A-031/HO-A-081): with the pump
running at 54-60 W and the fan adding 10-30 W, a burner threshold of 55 W
lies *inside* the pump's own steady band. Every 1 W wobble of the pump then
counts as a burner start: dozens of "starts" of about a minute, while gas
shows the burner was off. The detection here therefore uses:

1. **Hysteresis**: on at ``burner_on``, off only below ``burner_off``
   (default 3 W lower). A wobble around one value no longer toggles.
2. **Confirmation time** (default 30 s): a new state must hold this long.
   Shorter blips are rejected and *counted*.
3. **Bridging** (default 60 s): an off-dip shorter than this between two
   burner periods joins them (modulation dip). Bridged dips are *counted*.
4. **Unknown time**: unavailable/missing readings are unknown, never "off".

Nothing is hidden: the result carries the raw number of threshold
crossings next to the filtered starts, and the numbers of rejected blips
and bridged dips. The default values are detection parameters chosen for
smart plugs that report every 5-60 s; they are not properties of boilers
and can be changed per installation.

The power histogram (:func:`power_levels`) and, with a gas meter, the
hour-by-hour agreement between burner time and gas (:func:`gas_consistency`)
show whether the threshold separates pump and burner.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .intervals import Period, clip, merge, subtract, total

#: Detection defaults (see module docstring and docs/CALCULATIONS.md).
DEFAULT_PUMP_ON_W = 20.0
DEFAULT_HYSTERESIS_W = 3.0
DEFAULT_CONFIRM = timedelta(seconds=30)
DEFAULT_BRIDGE = timedelta(seconds=60)


@dataclass(frozen=True, slots=True)
class DetectionParams:
    """Detection parameters. ``burner_on`` None: no burner threshold set."""

    burner_on: float | None = None
    burner_off: float | None = None
    pump_on: float = DEFAULT_PUMP_ON_W
    pump_off: float | None = None
    confirm: timedelta = DEFAULT_CONFIRM
    bridge: timedelta = DEFAULT_BRIDGE

    @property
    def burner_off_w(self) -> float | None:
        if self.burner_on is None:
            return None
        off = self.burner_off if self.burner_off is not None else self.burner_on - DEFAULT_HYSTERESIS_W
        return min(off, self.burner_on)

    @property
    def pump_off_w(self) -> float:
        off = self.pump_off if self.pump_off is not None else self.pump_on - DEFAULT_HYSTERESIS_W
        return min(off, self.pump_on)

    @classmethod
    def from_config(cls, cfg: dict[str, Any]) -> DetectionParams:
        def f(key: str) -> float | None:
            v = cfg.get(key)
            return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None

        burner_on = f("burner_threshold")
        pump_on = f("run_threshold")
        confirm, bridge = f("confirm_seconds"), f("bridge_seconds")
        return cls(
            burner_on=burner_on,
            burner_off=f("burner_off_threshold"),
            pump_on=pump_on if pump_on is not None else DEFAULT_PUMP_ON_W,
            pump_off=f("run_off_threshold"),
            confirm=timedelta(seconds=confirm) if confirm is not None else DEFAULT_CONFIRM,
            bridge=timedelta(seconds=bridge) if bridge is not None else DEFAULT_BRIDGE,
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "burner_on": self.burner_on, "burner_off": self.burner_off_w,
            "pump_on": self.pump_on, "pump_off": self.pump_off_w,
            "confirm_s": self.confirm.total_seconds(), "bridge_s": self.bridge.total_seconds(),
        }


@dataclass(slots=True)
class Detection:
    """Activity of a boiler in a window.

    ``burner``: burner periods (confirmed for a direct signal, estimated
    otherwise; empty and ``burner_known`` False without a burner threshold).
    ``active``: boiler doing something (pump and/or burner). ``unknown``:
    no valid measurement.
    """

    method: str  # direct / indirect / none
    start: datetime
    end: datetime
    burner: list[Period] = field(default_factory=list)
    active: list[Period] = field(default_factory=list)
    unknown: list[Period] = field(default_factory=list)
    burner_known: bool = False
    raw_crossings: int = 0
    rejected_blips: int = 0
    bridged_dips: int = 0
    #: share of the active time with power within the hysteresis band around
    #: the burner threshold (the threshold lies in a steady power level)
    near_threshold_share: float | None = None
    params: DetectionParams | None = None

    @property
    def window(self) -> timedelta:
        return max(timedelta(), self.end - self.start)

    @property
    def measured(self) -> timedelta:
        return max(timedelta(), self.window - total(self.unknown))

    @property
    def coverage(self) -> float:
        return self.measured / self.window if self.window else 0.0

    @property
    def pump_only(self) -> list[Period]:
        """Active without (detected) burner: pump, before/after a burn, or electronics."""
        return subtract(self.active, self.burner) if self.burner_known else []

    @property
    def starts(self) -> int:
        return len(self.burner) if self.burner_known else 0

    @property
    def fluctuating(self) -> bool:
        """Power wobbles around the threshold: many raw crossings per filtered start."""
        return self.method == "indirect" and self.raw_crossings >= max(6, 2 * max(1, self.starts))


def _num(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v) if v >= 0 else None


def _segments(samples, start: datetime, end: datetime):
    """(value or None, a, b) step-wise segments inside the window."""
    pts = sorted((t, v) for t, v in samples if t < end)
    out = []
    for (t, v), nxt in zip(pts, [*pts[1:], (end, None)], strict=False):
        a, b = max(t, start), min(nxt[0], end)
        if b > a:
            out.append((v, a, b))
    if not pts:
        return [(None, start, end)]
    if pts[0][0] > start:
        out.insert(0, (None, start, min(pts[0][0], end)))
    return out


def _runs(labels: list[tuple[str, datetime, datetime]]) -> list[list]:
    runs: list[list] = []
    for lab, a, b in labels:
        if runs and runs[-1][0] == lab and runs[-1][2] == a:
            runs[-1][2] = b
        else:
            runs.append([lab, a, b])
    return runs


def _confirm(runs: list[list], confirm: timedelta, counted: str) -> tuple[list[list], int, int]:
    """Runs shorter than ``confirm`` take the state before them.

    Returns (runs, rejected ``counted`` blips, short dips absorbed into a ``counted`` run).
    """
    rejected = dips = 0
    out: list[list] = []
    for lab, a, b in runs:
        if out and lab not in ("unknown",) and out[-1][0] != "unknown" and b - a < confirm:
            if lab == counted:
                rejected += 1
            elif out[-1][0] == counted:
                dips += 1
            lab = out[-1][0]
        if out and out[-1][0] == lab and out[-1][2] == a:
            out[-1][2] = b
        else:
            out.append([lab, a, b])
    return out, rejected, dips


def detect_power(
    samples: list[tuple[datetime, Any]], params: DetectionParams, start: datetime, end: datetime
) -> Detection:
    """Burner/pump activity from a power series in W (step-wise, irregular intervals allowed)."""
    det = Detection("indirect", start, end, params=params, burner_known=params.burner_on is not None)
    segs = _segments(samples, start, end)
    on, off = params.burner_on, params.burner_off_w
    p_on, p_off = params.pump_on, params.pump_off_w
    labels: list[tuple[str, datetime, datetime]] = []
    state = "standby"
    raw_prev: bool | None = None
    near = timedelta()
    for v, a, b in segs:
        x = _num(v)
        if x is None:
            labels.append(("unknown", a, b))
            state, raw_prev = "standby", None
            continue
        raw = on is not None and x > on
        if raw and raw_prev is False:
            det.raw_crossings += 1
        raw_prev = raw
        if on is not None and (x >= on or (state == "burner" and x >= off)):
            state = "burner"
        elif x >= p_on or (state in ("pump", "burner") and x >= p_off):
            state = "pump"
        else:
            state = "standby"
        if on is not None and state != "standby" and abs(x - on) <= max(DEFAULT_HYSTERESIS_W, on - off):
            near += b - a
        labels.append((state, a, b))
    runs, rejected, dips = _confirm(_runs(labels), params.confirm, "burner")
    det.rejected_blips, det.bridged_dips = rejected, dips
    active = [(a, b) for lab, a, b in runs if lab in ("pump", "burner")]
    burner = [(a, b) for lab, a, b in runs if lab == "burner"]
    det.unknown = merge((a, b) for lab, a, b in runs if lab == "unknown")
    # Bridge short off-dips between two burner periods; never across unknown time.
    bridged: list[Period] = []
    for s, e in burner:
        if bridged and s - bridged[-1][1] < params.bridge and not clip(det.unknown, bridged[-1][1], s):
            bridged[-1] = (bridged[-1][0], e)
            det.bridged_dips += 1
        else:
            bridged.append((s, e))
    det.burner = bridged if det.burner_known else []
    det.active = merge([*active, *det.burner])
    act = total(det.active)
    det.near_threshold_share = round(near / act, 3) if on is not None and act > timedelta() else None
    return det


def detect_signal(samples: list[tuple[datetime, Any]], start: datetime, end: datetime) -> Detection:
    """Burner periods from a direct on/off signal (True/False, on/off or a number > 0)."""
    det = Detection("direct", start, end, burner_known=True)
    labels = []
    prev = None
    for v, a, b in _segments(samples, start, end):
        if v is True or v is False:
            on = bool(v)
        else:
            x = _num(v)
            on = None if x is None else x > 0
        if on is None:
            labels.append(("unknown", a, b))
            prev = None
            continue
        if on and prev is False:
            det.raw_crossings += 1
        prev = on
        labels.append(("burner" if on else "off", a, b))
    runs = _runs(labels)
    det.burner = [(a, b) for lab, a, b in runs if lab == "burner"]
    det.active = list(det.burner)
    det.unknown = [(a, b) for lab, a, b in runs if lab == "unknown"]
    return det


# ------------------------------------------------------------------ power levels


@dataclass(slots=True)
class PowerLevels:
    """Steady power levels found in the series, and suggested thresholds.

    ``levels``: (W, share of measured time). ``suggested_pump``: between
    standby and the first active level. ``suggested_burner``: the quietest
    point between the two main active levels (pump, pump + fan), when two
    are found. Advice only; never applied automatically.
    """

    levels: list[tuple[float, float]] = field(default_factory=list)
    standby: float | None = None
    suggested_pump: float | None = None
    suggested_burner: float | None = None
    separable: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "levels": [{"w": w, "share": s} for w, s in self.levels],
            "standby": self.standby, "suggested_pump": self.suggested_pump,
            "suggested_burner": self.suggested_burner, "separable": self.separable,
        }


def power_levels(samples: list[tuple[datetime, Any]], start: datetime, end: datetime, bin_w: float = 2.0) -> PowerLevels:
    """Time-weighted histogram of the power, its levels and the valleys between them."""
    hist: dict[int, float] = {}
    for v, a, b in _segments(samples, start, end):
        x = _num(v)
        if x is None:
            continue
        k = int(x // bin_w)
        hist[k] = hist.get(k, 0.0) + (b - a).total_seconds()
    tot = sum(hist.values())
    out = PowerLevels()
    if tot <= 0:
        return out
    keys = range(min(hist), max(hist) + 1)
    dens = {k: hist.get(k, 0.0) / tot for k in keys}
    # smooth over 3 bins
    sm = {k: (dens.get(k - 1, 0) + dens[k] + dens.get(k + 1, 0)) / 3 for k in keys}
    peaks = [k for k in keys if sm[k] >= 0.01 and sm[k] >= sm.get(k - 1, 0) and sm[k] > sm.get(k + 1, 0)]
    # keep distinct peaks (at least 4 bins apart, the larger wins)
    peaks.sort(key=lambda k: -sm[k])
    chosen: list[int] = []
    for k in peaks:
        if all(abs(k - c) >= 4 for c in chosen):
            chosen.append(k)
    chosen.sort()
    out.levels = [(round((k + 0.5) * bin_w, 1), round(sum(dens.get(j, 0) for j in range(k - 2, k + 3)), 3)) for k in chosen]
    if not chosen:
        return out
    out.standby = out.levels[0][0] if out.levels[0][0] < DEFAULT_PUMP_ON_W else None

    def valley(lo: int, hi: int) -> int:
        """Middle of the quietest stretch between two levels."""
        if hi - lo <= 1:
            return lo
        inner = range(lo + 1, hi)
        floor = min(sm[k] for k in inner)
        quiet = [k for k in inner if sm[k] <= floor * 1.1 + 1e-9]
        runs: list[list[int]] = []
        for k in quiet:
            if runs and k == runs[-1][-1] + 1:
                runs[-1].append(k)
            else:
                runs.append([k])
        best = max(runs, key=len)
        return best[len(best) // 2]

    active = [k for k in chosen if (k + 0.5) * bin_w >= DEFAULT_PUMP_ON_W]
    if out.standby is not None and active:
        out.suggested_pump = round((valley(chosen[0], active[0]) + 0.5) * bin_w, 1)
    if len(active) >= 2:
        # the two active levels with most time: pump (lower) and burner (higher)
        main = sorted(sorted(active, key=lambda k: -sm[k])[:2])
        v = valley(main[0], main[1])
        lower_peak = min(sm[main[0]], sm[main[1]])
        if sm[v] <= 0.35 * lower_peak:
            out.separable = True
            out.suggested_burner = round((v + 1) * bin_w, 1)
    return out


# ------------------------------------------------------------------ check against gas


@dataclass(slots=True)
class GasCheck:
    """Agreement between burner time and gas use, hour by hour.

    A burner burns gas; a pump does not. If the burner detection is right,
    the gas of each hour is about the burner time of that hour times one
    gas rate. ``rate``: total gas / total burner hours (m³/h; 1 m³/h is
    about 9.8 kW). ``nrmse``: the typical error of that prediction per hour
    with gas or burner activity, relative to the mean gas of those hours.
    ``r``: the correlation, for information only (it is meaningless when
    every hour looks the same). ``gas_without_burner``: share of the gas in
    hours without any detected burner time.

    ``verdict``: consistent (nrmse ≤ 0.35, ≤ 10 % gas without burner and a
    plausible rate), doubtful (nrmse ≤ 0.6), inconsistent, or insufficient
    (fewer than 8 active hours).
    """

    verdict: str
    r: float | None = None
    hours: int = 0
    burner_hours: float | None = None
    gas_m3: float | None = None
    rate: float | None = None
    nrmse: float | None = None
    gas_without_burner: float | None = None
    #: "below"/"above" the burner's own range from the rating plate
    rate_out_of_range: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"verdict": self.verdict, "r": self.r, "nrmse": self.nrmse, "hours": self.hours,
                "burner_hours": self.burner_hours, "gas_m3": self.gas_m3, "rate_m3_per_h": self.rate,
                "gas_without_burner": self.gas_without_burner, "rate_out_of_range": self.rate_out_of_range}


GAS_MIN_HOURS = 8
GAS_RATE_RANGE = (0.2, 5.0)  # m³/h: about 2 to 50 kW
GAS_NRMSE_OK, GAS_NRMSE_DOUBT, GAS_WITHOUT_BURNER_MAX = 0.35, 0.6, 0.10


def _hour(t: datetime) -> datetime:
    return t.replace(minute=0, second=0, microsecond=0)


def gas_consistency(
    burner: list[Period], gas: list[tuple[datetime, Any]], start: datetime, end: datetime,
    rate_range: tuple[float, float] | None = None,
) -> GasCheck:
    """Compare burner time with gas meter readings, per clock hour of ``[start, end)``.

    Each rise of the meter is counted in the hour of the new reading. Meters
    report with a delay of a few minutes, which hourly totals mostly absorb.
    Falls (resets, glitches) are skipped. Hours before the first reading are
    left out; after the last reading the meter simply did not change (Home
    Assistant records changes only), so those hours had no gas.

    ``rate_range``: the gas rate (m³/h) the burner can physically burn,
    from the rating plate (minimum and maximum input). A rate outside it is
    impossible: then the burner time must be wrong (``rate_out_of_range``).
    Without it a wide general range (2-50 kW) is used.
    """
    pts = sorted((t, _num(v)) for t, v in gas if _num(v) is not None)
    pts = [(t, v) for t, v in pts if t < end]
    if len(pts) < 2:
        return GasCheck("insufficient")
    first, last = _hour(max(pts[0][0], start)) + timedelta(hours=1), _hour(end)
    gas_h: dict[datetime, float] = {}
    for (_ta, va), (tb, vb) in zip(pts, pts[1:], strict=False):
        if vb >= va and tb >= start:
            gas_h[_hour(tb)] = gas_h.get(_hour(tb), 0.0) + (vb - va)
    burn_h: dict[datetime, float] = {}
    for s, e in clip(burner, start, end):
        t = s
        while t < e:
            n = min(e, _hour(t) + timedelta(hours=1))
            burn_h[_hour(t)] = burn_h.get(_hour(t), 0.0) + (n - t).total_seconds() / 3600
            t = n
    hours = []
    h = first
    while h < last:
        hours.append(h)
        h += timedelta(hours=1)
    pairs = [(burn_h.get(h, 0.0), gas_h.get(h, 0.0)) for h in hours]
    act = [(x, y) for x, y in pairs if x > 0 or y > 0]
    if len(act) < GAS_MIN_HOURS:
        return GasCheck("insufficient", hours=len(hours))
    bh, gm = sum(x for x, _ in act), sum(y for _, y in act)
    if gm <= 0 or bh <= 0:
        return GasCheck("inconsistent" if gm > 0 or bh > 0 else "insufficient", hours=len(hours),
                        burner_hours=round(bh, 2), gas_m3=round(gm, 3),
                        gas_without_burner=1.0 if gm > 0 and bh <= 0 else None)
    rate = gm / bh
    mean = gm / len(act)
    nrmse = (sum((y - rate * x) ** 2 for x, y in act) / len(act)) ** 0.5 / mean
    without = sum(y for x, y in act if x == 0) / gm
    xs, ys = [x for x, _ in act], [y for _, y in act]
    r = round(statistics.correlation(xs, ys), 3) if len(set(xs)) > 1 and len(set(ys)) > 1 else None
    lo, hi = rate_range or GAS_RATE_RANGE
    plausible = lo <= rate <= hi
    if nrmse <= GAS_NRMSE_OK and without <= GAS_WITHOUT_BURNER_MAX and plausible:
        verdict = "consistent"
    elif nrmse <= GAS_NRMSE_DOUBT and plausible:
        verdict = "doubtful"
    else:
        verdict = "inconsistent"
    chk = GasCheck(verdict, r, len(hours), round(bh, 2), round(gm, 3), round(rate, 2), round(nrmse, 3),
                   round(without, 3))
    if rate_range is not None and not plausible:
        chk.verdict = "inconsistent"
        chk.rate_out_of_range = "below" if rate < lo else "above"
    return chk


def best_threshold_by_gas(
    samples: list[tuple[datetime, Any]],
    gas: list[tuple[datetime, Any]],
    start: datetime,
    end: datetime,
    candidates: list[float],
    params: DetectionParams | None = None,
    rate_range: tuple[float, float] | None = None,
) -> tuple[float, float] | None:
    """(threshold, nrmse) of the candidate burner threshold whose burner time predicts the gas best."""
    base = params or DetectionParams()
    best: tuple[float, float] | None = None
    for c in candidates:
        det = detect_power(samples, DetectionParams(c, None, base.pump_on, base.pump_off, base.confirm, base.bridge),
                           start, end)
        chk = gas_consistency(det.burner, gas, start, end, rate_range)
        if chk.nrmse is not None and chk.rate_out_of_range is None and (best is None or chk.nrmse < best[1]):
            best = (c, chk.nrmse)
    return best
