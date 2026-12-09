"""Crop evapotranspiration calculations.

FAO-56 single crop-coefficient approach:
    ETc = Kc * ET0

Kc values are deliberately supplied by the caller. This module does not
claim that generic FAO date-palm coefficients are locally validated for
Mazafati palms in Bam.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Optional


def _positive_finite(name: str, value: float, *, allow_zero: bool = False) -> float:
    value = float(value)
    if not isfinite(value) or (value < 0 if allow_zero else value <= 0):
        op = ">= 0" if allow_zero else "> 0"
        raise ValueError(f"{name} must be finite and {op}")
    return value


@dataclass(frozen=True)
class CropETResult:
    et0_mm_day: float
    kc: float
    etc_mm_day: float
    source: Optional[str] = None
    locally_validated: bool = False


def calculate_etc(
    et0_mm_day: float,
    kc: float,
    *,
    source: Optional[str] = None,
    locally_validated: bool = False,
) -> CropETResult:
    """Calculate standard crop ET in mm/day from ET0 and an explicit Kc."""
    et0 = _positive_finite("et0_mm_day", et0_mm_day, allow_zero=True)
    coefficient = _positive_finite("kc", kc)
    return CropETResult(
        et0_mm_day=et0,
        kc=coefficient,
        etc_mm_day=et0 * coefficient,
        source=source,
        locally_validated=bool(locally_validated),
    )


def calculate_etc_series(
    et0_values_mm_day: list[float],
    kc_values: list[float] | float,
    *,
    source: Optional[str] = None,
    locally_validated: bool = False,
) -> list[CropETResult]:
    """Calculate aligned daily ETc values; accepts one Kc or one Kc per day."""
    if isinstance(kc_values, (int, float)):
        coefficients = [float(kc_values)] * len(et0_values_mm_day)
    else:
        coefficients = list(kc_values)
    if len(coefficients) != len(et0_values_mm_day):
        raise ValueError("ET0 and Kc series must have the same length")
    return [
        calculate_etc(e, k, source=source, locally_validated=locally_validated)
        for e, k in zip(et0_values_mm_day, coefficients)
    ]
