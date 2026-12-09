"""Emitter-based drip irrigation volume and runtime calculations."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class DripDelivery:
    emitter_count: int
    emitter_flow_lph: float
    runtime_hours: float
    gross_volume_liters: float
    net_volume_liters: float
    application_efficiency: float


def calculate_drip_delivery(
    *,
    emitter_count: int,
    emitter_flow_lph: float,
    runtime_hours: float,
    application_efficiency: float = 1.0,
) -> DripDelivery:
    n = int(emitter_count)
    q, t, efficiency = map(float, (emitter_flow_lph, runtime_hours, application_efficiency))
    if n <= 0:
        raise ValueError("emitter_count must be > 0")
    if not all(isfinite(x) for x in (q, t, efficiency)) or q <= 0 or t < 0:
        raise ValueError("Flow must be > 0 and runtime must be >= 0")
    if not 0 < efficiency <= 1:
        raise ValueError("application_efficiency must be in (0, 1]")
    gross = n * q * t
    return DripDelivery(n, q, t, gross, gross * efficiency, efficiency)


def runtime_for_gross_volume_hours(
    gross_volume_liters: float,
    emitter_count: int,
    emitter_flow_lph: float,
) -> float:
    volume = float(gross_volume_liters)
    n = int(emitter_count)
    q = float(emitter_flow_lph)
    if not isfinite(volume) or volume < 0 or n <= 0 or not isfinite(q) or q <= 0:
        raise ValueError("Invalid volume, emitter count, or emitter flow")
    return volume / (n * q)


def mm_over_area_to_liters(water_depth_mm: float, area_m2: float) -> float:
    """1 mm over 1 m² equals 1 liter."""
    depth, area = float(water_depth_mm), float(area_m2)
    if not isfinite(depth) or depth < 0 or not isfinite(area) or area <= 0:
        raise ValueError("Depth must be >= 0 and area must be > 0")
    return depth * area
