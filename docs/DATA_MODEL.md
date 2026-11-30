# Datamodel

Alle modellen staan in `heating_core/models/`.

## Tijdreeksen

```python
Sample(time: datetime (UTC, aware), value: float | bool | str | None)
TimeSeries(name: str, unit: str | None, samples: list[Sample])
```

Een `TimeSeries` is **stapsgewijs**: een waarde geldt tot de volgende sample,
zoals Home Assistant states opslaat. `None` = onbekend of niet beschikbaar.
Er wordt nooit geïnterpoleerd.

## Resultaatwaarde

```python
Value(
    value: float | None,
    unit: str | None,
    provenance: "measured" | "calculated" | "estimated",
    confidence: "high" | "medium" | "low" | "insufficient",
    low: float | None, high: float | None,   # bandbreedte
    samples: int,                             # aantal onderliggende periodes/uren
    note: str | None,                         # onderbouwing of reden van ontbreken
)
```

In Home Assistant wordt `value` de state. De rest staat als attribuut.

## Configuratie

| Model | Velden |
|---|---|
| `HeatSourceConfig` | `type` (gas_boiler, heat_pump, hybrid, airco, electric_convector, infrared, electric_floor, district, other), `efficiency` (fractie of COP; leeg = standaard) |
| `BuildingInfo` | woningtype, bouwjaar, isolatie, afgiftesysteem. Allemaal optioneel, alleen context |
| `RoomConfig` | `room_id` (subentry-id), `name`, entiteiten: temperature, climate, target_temperature, heat_demand, humidity, valve_position, windows[], presence, power, energy, flow_temperature, return_temperature |
| `HomeConfig` | heat_source, building, gas_price, electricity_price, prijsentiteiten, outdoor_temperature, gas_meter, electricity_meter, rooms[], gas_kwh_per_m3 (9,769) |

## Analyse-uitvoer

### `RoomThermalProfile`

| Veld | Eenheid | Herkomst |
|---|---|---|
| heating_rate | °C/u | calculated |
| cooling_rate | °C/u | calculated |
| heatup_time | min | calculated |
| recovery_minutes_per_degree | min/°C | calculated |
| time_constant | u | estimated (RC-model) |
| equilibrium_offset | K | estimated (RC-model) |
| stability | K (std) | calculated |
| setpoint_deviation | K (gemiddeld) | calculated |
| overshoot | K | calculated |
| heating_hours_per_day | u/d | measured |
| window_open_heating_minutes | min | measured |
| indoor_outdoor_slope | K/K | calculated |
| heat_loss_coefficient | W/K | estimated, alleen elektrisch gemeten |
| data_quality | 0–100 | — |
| heating_segments, cooling_segments | lijst | — |
| quality.issues | lijst `DataIssue` | — |

### `HomeResult`

gas_today (measured), heating_gas_today (estimated), heating_cost_today,
heating_cost_month, gas_cost_month, heat_cost_per_kwh, breakeven_cop,
house_heat_loss, season_cost, savings_potential, data_quality, issues,
recommendations, rooms.

### `DataIssue`

`code` (stabiel: out_of_range, gap, flatline, implausible_step,
counter_reset, counter_decrease, no_history, no_statistics, no_temperature,
negative_change), `source`, `severity` (info/warning/error), `message`,
`start`, `end`, `details`.

### `Recommendation`

`code`, `room`, `title`, `problem`, `evidence` (onderliggende meetgegevens),
`possible_cause`, `suggestion`, `energy_saving` (Value), `financial_saving`
(Value), `confidence`, `comfort_impact`, `requires_installer`, `params`
(getallen voor vertaalde teksten).

## Export

`heating_optimizer.export_report` schrijft naar `<config>/heating_optimizer/`:

| Bestand | Inhoud |
|---|---|
| `report-<tijd>.json` | volledige `HomeResult.as_dict()` plus metadata |
| `report-<tijd>-values.csv` | alle waarden: scope, metric, value, unit, provenance, confidence, low, high, samples, note |
| `report-<tijd>-segments.csv` | alle opwarm- en afkoelsegmenten |
| `report-<tijd>-data_issues.csv` | datakwaliteitsbevindingen |
| `report-<tijd>-recommendations.csv` | adviezen |

Ruwe meetdata wordt niet geëxporteerd: die staat al in de recorder.

## Opslag (`.storage/heating_optimizer.<entry_id>`)

Versie 1, minorversie 2 (sinds 0.18.0-beta.1, fase 2). Een oudere opslag wordt bij het
laden automatisch omgezet (`storage.migrate_data`); niets gaat verloren.

| Sleutel | Inhoud |
|---|---|
| `activated` | datum waarop de automatische regeling voor het eerst actief werd |
| `alerts`, `dismissed`, `notify_types` | meldingen en verborgen adviezen |
| `schedules` | eigen weekschema's per ruimte |
| `boiler` | ketelgegevens en -instellingen (o.a. stroom, brandersignaal, warm water) |
| `references` | lijst van referentiemodellen, oudste eerst, hooguit één met `active: true` |
| `reference_from` | na een bewuste reset: de dag vanaf wanneer een nieuwe referentie wordt geleerd |

Een referentiemodel: `id`, `created_at`, `period_from`, `period_until`,
`limit` (met `limit_low`/`limit_high`), `base`, `slope`, `r_squared`,
`rmse_m3_per_day`, `validation_error_pct`, `confidence`, `days`,
`excluded_days`, `heating_behaviour` (`control_active_during_period`,
`demand_hours_per_day`), `comfort` (`min_comfort_temperature`), `active`,
`replaced_at`, `replaced_reason`. Een gemigreerd model heeft `migrated: true`
en `created_at: null`.
