"""SYNTHETIC test data generators. Never presented as real measurements."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from heating_core.models.timeseries import TimeSeries

T0 = datetime(2026, 1, 12, 0, 0, tzinfo=UTC)


def simulate_room(
    *,
    days: int = 3,
    tau_h: float = 20.0,
    heater_rate: float = 1.5,  # °C/h the heater adds at full power
    outdoor: float = 2.0,
    gain_offset: float = 6.0,  # equilibrium above outdoor (neighbour rooms)
    schedule: tuple[tuple[int, float | None], ...] = ((7, 20.0), (22, None)),
    start_temp: float = 17.0,
    step_min: int = 5,
    resolution: float = 0.1,
    start: datetime = T0,
):
    """1R1C room with an on/off heater and hysteresis 0.2 °C.

    Returns (temperature, setpoint, heating_active, outdoor) TimeSeries.
    ``schedule`` lists (hour_of_day, setpoint or None=off), applied daily.
    """
    te = outdoor + gain_offset
    temp = start_temp
    dt_h = step_min / 60.0
    temps, sps, acts, outs = [], [], [], []
    heating = False
    sp_current: float | None = None
    for k in range(int(days * 24 * 60 / step_min) + 1):
        t = start + timedelta(minutes=k * step_min)
        hour = t.hour + t.minute / 60.0
        sp = None
        for h, v in schedule:
            if hour >= h:
                sp = v
        if hour < schedule[0][0]:
            sp = schedule[-1][1]
        if sp != sp_current:
            sps.append((t, sp))
            sp_current = sp
        if sp is None:
            heating = False
        elif temp < sp - 0.2:
            heating = True
        elif temp >= sp + 0.1:
            heating = False
        acts.append((t, heating))
        temps.append((t, round(round(temp / resolution) * resolution, 2)))
        outs.append((t, outdoor))
        temp += ((te - temp) / tau_h + (heater_rate if heating else 0.0)) * dt_h
    return (
        TimeSeries.from_pairs("synthetic.temperature", temps, "°C"),
        TimeSeries.from_pairs("synthetic.setpoint", sps, "°C"),
        TimeSeries.from_pairs("synthetic.heating", acts),
        TimeSeries.from_pairs("synthetic.outdoor", outs, "°C"),
    )


def exponential(tau_h: float, te: float, t0: float, hours: float, step_min: int = 10):
    pts = []
    n = int(hours * 60 / step_min)
    for i in range(n + 1):
        th = i * step_min / 60.0
        pts.append((th, te + (t0 - te) * math.exp(-th / tau_h)))
    return pts


def trv_bias_scenario(start: datetime = T0):
    """SYNTHETIC bedroom evening/night with a radiator-mounted sensor.

    * 14:00-15:00 thermostat at 18 °C, room ~18.4 °C.
    * 15:00 thermostat off: free cooling, tau 3.5 h towards 14.0 °C
      (heat from the rest of the house), outdoor falls from +0.5 to -2.5 °C.
    * 00:30 thermostat back to 18 °C: the sensor sits on the radiator and
      jumps +3.4 °C within 30 min, while humidity barely drops (air did not
      really warm). This mirrors a pattern seen in practice; all numbers here
      are generated, not measured.

    Returns (temperature, setpoint, heating_active, humidity, outdoor).
    """
    temps, sps, acts, hums, outs = [], [], [], [], []
    for k in range(0, 13 * 60, 5):  # 13 hours, 5-minute steps
        t = start + timedelta(minutes=k)
        h = k / 60.0
        outs.append((t, round(0.5 - 3.0 * h / 13.0, 2)))
        if h < 1.0:
            temp, sp, act, rh = 18.4, 18.0, False, 36.8
        elif h < 10.5:
            temp = 14.0 + 4.4 * math.exp(-(h - 1.0) / 3.5)
            sp, act, rh = None, False, 36.0 + 0.15 * (h - 1.0)
        elif h < 11.0:
            temp, sp, act, rh = 14.0 + 4.4 * math.exp(-9.5 / 3.5), 18.0, False, 37.4
        else:
            # sensor reads the radiator: big jump, humidity hardly changes
            temp = 18.0 if h < 11.5 else 18.6
            sp, act, rh = 18.0, h < 11.5, 35.2
        temps.append((t, round(temp, 1)))
        sps.append((t, sp))
        acts.append((t, act))
        hums.append((t, round(rh, 1)))
    return (
        TimeSeries.from_pairs("synthetic.bedroom.temperature", temps, "°C"),
        TimeSeries.from_pairs("synthetic.bedroom.setpoint", sps, "°C"),
        TimeSeries.from_pairs("synthetic.bedroom.heating", acts),
        TimeSeries.from_pairs("synthetic.bedroom.humidity", hums, "%"),
        TimeSeries.from_pairs("synthetic.outdoor", outs, "°C"),
    )
