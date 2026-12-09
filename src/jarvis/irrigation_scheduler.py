"""Depletion-threshold irrigation scheduling."""
from dataclasses import dataclass
from .water_balance_engine import SoilWaterState, readily_available_water_mm


@dataclass(frozen=True)
class IrrigationDecision:
    irrigate_now: bool
    depletion_mm: float
    raw_mm: float
    threshold_exceeded_mm: float
    net_refill_mm: float


def assess_irrigation(
    state: SoilWaterState,
    depletion_fraction_p: float,
    *,
    safety_margin_mm: float = 0.0,
) -> IrrigationDecision:
    """Recommend irrigation when Dr >= RAW; refill target is field capacity.

    The caller must supply a locally justified p value. A safety margin can
    trigger earlier irrigation; it cannot delay the RAW threshold.
    """
    if state.taw_mm <= 0 or not 0 <= state.depletion_mm <= state.taw_mm:
        raise ValueError("Invalid soil-water state")
    margin = float(safety_margin_mm)
    if margin < 0:
        raise ValueError("safety_margin_mm must be >= 0")
    raw = readily_available_water_mm(state.taw_mm, depletion_fraction_p)
    threshold = max(0.0, raw - margin)
    irrigate = state.depletion_mm >= threshold
    return IrrigationDecision(
        irrigate_now=irrigate,
        depletion_mm=state.depletion_mm,
        raw_mm=raw,
        threshold_exceeded_mm=max(0.0, state.depletion_mm - raw),
        net_refill_mm=state.depletion_mm if irrigate else 0.0,
    )
