"""Transparent multi-day root-zone irrigation planning.

This is a deterministic planning aid, not an irrigation controller. Rainfall
is converted to effective rainfall only using an explicit caller-supplied
fraction. ETc values must be supplied with provenance; this module does not
invent crop coefficients or weather forecasts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from math import isfinite
from typing import Iterable

from ..drip_engine import mm_over_area_to_liters, runtime_for_gross_volume_hours
from ..water_balance_engine import SoilWaterState, update_daily_balance, readily_available_water_mm


class IrrigationPlanError(ValueError):
    """Raised when required planning inputs are missing or inconsistent."""


@dataclass(frozen=True)
class DailyForecastInput:
    day: date
    etc_mm: float
    rainfall_mm: float = 0.0
    source: str = "caller_supplied"


@dataclass(frozen=True)
class IrrigationPlan:
    date: str
    etc_mm: float
    rainfall_mm: float
    effective_rainfall_mm: float
    depletion_start_mm: float
    depletion_before_irrigation_mm: float
    raw_mm: float
    irrigate: bool
    net_irrigation_mm: float
    gross_irrigation_mm: float
    gross_volume_liters: float
    runtime_hours: float | None
    depletion_end_mm: float
    deep_percolation_mm: float
    forecast_source: str
    warnings: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _finite_nonnegative(name: str, value: float) -> float:
    value = float(value)
    if not isfinite(value) or value < 0:
        raise IrrigationPlanError(f"{name} must be finite and >= 0")
    return value


def plan_irrigation(
    days: Iterable[DailyForecastInput],
    *,
    initial_depletion_mm: float,
    taw_mm: float,
    depletion_fraction_p: float,
    farm_area_m2: float,
    application_efficiency: float,
    effective_rainfall_fraction: float,
    emitter_count: int | None = None,
    emitter_flow_lph: float | None = None,
    safety_margin_mm: float = 0.0,
    max_net_application_mm: float | None = None,
) -> list[IrrigationPlan]:
    """Simulate a daily schedule and irrigate when depletion reaches RAW.

    Irrigation refills toward field capacity, optionally capped by
    ``max_net_application_mm``. The cap can cause multiple-day recovery.
    Water depths are over the modeled farm/root-zone area; drip wetting
    geometry is not represented.
    """
    rows = list(days)
    if not rows:
        raise IrrigationPlanError("At least one forecast day is required")
    if any(not isinstance(row, DailyForecastInput) for row in rows):
        raise IrrigationPlanError("days must contain DailyForecastInput records")
    if any(rows[i].day >= rows[i + 1].day for i in range(len(rows) - 1)):
        raise IrrigationPlanError("Forecast dates must be unique and strictly increasing")

    taw = _finite_nonnegative("taw_mm", taw_mm)
    if taw <= 0:
        raise IrrigationPlanError("taw_mm must be > 0")
    depletion = _finite_nonnegative("initial_depletion_mm", initial_depletion_mm)
    if depletion > taw:
        raise IrrigationPlanError("initial_depletion_mm cannot exceed taw_mm")
    p = float(depletion_fraction_p)
    efficiency = float(application_efficiency)
    rain_fraction = float(effective_rainfall_fraction)
    margin = _finite_nonnegative("safety_margin_mm", safety_margin_mm)
    area = float(farm_area_m2)
    if not isfinite(p) or not 0 < p <= 1:
        raise IrrigationPlanError("depletion_fraction_p must be in (0, 1]")
    if not isfinite(efficiency) or not 0 < efficiency <= 1:
        raise IrrigationPlanError("application_efficiency must be in (0, 1]")
    if not isfinite(rain_fraction) or not 0 <= rain_fraction <= 1:
        raise IrrigationPlanError("effective_rainfall_fraction must be in [0, 1]")
    if not isfinite(area) or area <= 0:
        raise IrrigationPlanError("farm_area_m2 must be > 0")
    cap = None if max_net_application_mm is None else _finite_nonnegative("max_net_application_mm", max_net_application_mm)
    if (emitter_count is None) != (emitter_flow_lph is None):
        raise IrrigationPlanError("emitter_count and emitter_flow_lph must be supplied together")
    if emitter_count is not None and (int(emitter_count) <= 0 or not isfinite(float(emitter_flow_lph)) or float(emitter_flow_lph) <= 0):
        raise IrrigationPlanError("Drip emitter count and flow must be positive")

    raw = readily_available_water_mm(taw, p)
    output: list[IrrigationPlan] = []
    for row in rows:
        etc = _finite_nonnegative("etc_mm", row.etc_mm)
        rainfall = _finite_nonnegative("rainfall_mm", row.rainfall_mm)
        if not isinstance(row.day, date):
            raise IrrigationPlanError("Each forecast day must have a datetime.date")
        effective_rain = rainfall * rain_fraction
        start = depletion
        # First apply today's crop water use and effective rainfall.
        pre = update_daily_balance(
            SoilWaterState(start, taw), crop_et_mm=etc,
            effective_rain_mm=effective_rain,
        )
        depletion_before_irrigation = pre.depletion_after_mm
        threshold = max(0.0, raw - margin)
        irrigate = depletion_before_irrigation > 0.0 and depletion_before_irrigation >= threshold
        net = depletion_before_irrigation if irrigate else 0.0
        if cap is not None:
            net = min(net, cap)
        gross = net / efficiency
        volume = mm_over_area_to_liters(gross, area)
        runtime = None
        if emitter_count is not None:
            runtime = runtime_for_gross_volume_hours(volume, int(emitter_count), float(emitter_flow_lph))
        final = update_daily_balance(
            SoilWaterState(depletion_before_irrigation, taw),
            crop_et_mm=0.0, net_irrigation_mm=net,
        )
        warnings = [
            "Deterministic scenario simulation; future ETc and rainfall are only as reliable as their supplied sources.",
            "Effective rainfall is a user-configured fraction, not a locally calibrated rainfall-infiltration model.",
            "Uniform root-zone bucket assumption; drip wetted-area geometry, runoff, capillary rise, and layered soil are not modeled.",
        ]
        if row.source == "caller_supplied":
            warnings.append("Forecast source was not identified; provide source metadata before operational use.")
        if cap is not None and irrigate and net + 1e-9 < depletion_before_irrigation:
            warnings.append("Net application was capped; root zone may remain above the target depletion after irrigation.")
        output.append(IrrigationPlan(
            date=row.day.isoformat(), etc_mm=etc, rainfall_mm=rainfall,
            effective_rainfall_mm=effective_rain, depletion_start_mm=start,
            depletion_before_irrigation_mm=depletion_before_irrigation,
            raw_mm=raw, irrigate=irrigate, net_irrigation_mm=net,
            gross_irrigation_mm=gross, gross_volume_liters=volume,
            runtime_hours=runtime, depletion_end_mm=final.depletion_after_mm,
            deep_percolation_mm=pre.deep_percolation_mm + final.deep_percolation_mm,
            forecast_source=row.source, warnings=tuple(warnings),
        ))
        depletion = final.depletion_after_mm
    return output
