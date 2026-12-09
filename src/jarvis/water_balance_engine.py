"""Daily root-zone soil-water balance (FAO-56 style bookkeeping).

All water depths are mm over the modeled soil/root-zone area.
This is a bucket model, not a spatial drip-wetting-front model.
"""
from dataclasses import dataclass
from math import isfinite


def _nonnegative(name, value):
    value = float(value)
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and >= 0")
    return value


@dataclass(frozen=True)
class SoilWaterState:
    depletion_mm: float  # 0 = field capacity; TAW = wilting point
    taw_mm: float


@dataclass(frozen=True)
class DailyBalanceResult:
    state: SoilWaterState
    depletion_before_mm: float
    depletion_after_mm: float
    effective_rain_mm: float
    irrigation_net_mm: float
    crop_et_mm: float
    deep_percolation_mm: float


def total_available_water_mm(theta_fc: float, theta_wp: float, root_depth_m: float) -> float:
    """TAW = 1000 * (theta_FC - theta_WP) * Zr; theta values are m3/m3."""
    fc, wp = float(theta_fc), float(theta_wp)
    zr = _nonnegative("root_depth_m", root_depth_m)
    if not (isfinite(fc) and isfinite(wp) and 0 <= wp < fc <= 1):
        raise ValueError("Require 0 <= theta_wp < theta_fc <= 1")
    if zr <= 0:
        raise ValueError("root_depth_m must be > 0")
    return 1000.0 * (fc - wp) * zr


def readily_available_water_mm(taw_mm: float, depletion_fraction_p: float) -> float:
    taw = _nonnegative("taw_mm", taw_mm)
    p = float(depletion_fraction_p)
    if not isfinite(p) or not 0 < p <= 1:
        raise ValueError("depletion_fraction_p must be in (0, 1]")
    return taw * p


def update_daily_balance(
    state: SoilWaterState,
    *,
    crop_et_mm: float,
    effective_rain_mm: float = 0.0,
    net_irrigation_mm: float = 0.0,
) -> DailyBalanceResult:
    """Update depletion: Dr_end = clamp(Dr_start + ETc - rain - irrigation)."""
    taw = _nonnegative("taw_mm", state.taw_mm)
    before = _nonnegative("depletion_mm", state.depletion_mm)
    if before > taw:
        raise ValueError("depletion_mm cannot exceed TAW")
    etc = _nonnegative("crop_et_mm", crop_et_mm)
    rain = _nonnegative("effective_rain_mm", effective_rain_mm)
    irrigation = _nonnegative("net_irrigation_mm", net_irrigation_mm)

    raw = before + etc - rain - irrigation
    deep_percolation = max(0.0, -raw)
    after = min(taw, max(0.0, raw))
    return DailyBalanceResult(
        state=SoilWaterState(after, taw),
        depletion_before_mm=before,
        depletion_after_mm=after,
        effective_rain_mm=rain,
        irrigation_net_mm=irrigation,
        crop_et_mm=etc,
        deep_percolation_mm=deep_percolation,
    )
