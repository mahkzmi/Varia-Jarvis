"""Deterministic calculation tools. LLMs must never perform agronomic arithmetic."""
from __future__ import annotations
from dataclasses import asdict
from ..crop_engine import calculate_etc
from ..water_balance_engine import SoilWaterState, total_available_water_mm, readily_available_water_mm
from ..irrigation_scheduler import assess_irrigation
from ..drip_engine import calculate_drip_delivery, runtime_for_gross_volume_hours

class MissingInputError(ValueError):
    def __init__(self, fields):
        self.fields = list(fields)
        super().__init__(", ".join(self.fields))

def calculate_crop_water_demand(profile, et0_mm_day: float, kc: float | None = None):
    coefficient = kc if kc is not None else profile.kc
    if coefficient is None:
        raise MissingInputError(["kc (crop coefficient with a documented source)"])
    result = calculate_etc(et0_mm_day, coefficient, source="user/farm profile", locally_validated=False)
    return {**asdict(result), "unit": "mm/day", "interpretation": "standard crop evapotranspiration estimate"}

def assess_root_zone(profile, depletion_mm: float):
    required = [name for name in ("theta_fc", "theta_wp", "root_depth_m", "depletion_fraction_p") if getattr(profile, name) is None]
    if required:
        raise MissingInputError(required)
    taw = total_available_water_mm(profile.theta_fc, profile.theta_wp, profile.root_depth_m)
    raw = readily_available_water_mm(taw, profile.depletion_fraction_p)
    decision = assess_irrigation(SoilWaterState(float(depletion_mm), taw), profile.depletion_fraction_p)
    return {"taw_mm": taw, "raw_mm": raw, "depletion_mm": float(depletion_mm),
            "irrigate_now": decision.irrigate_now, "net_refill_mm": decision.net_refill_mm,
            "unit": "mm", "model": "single_root_zone_bucket"}

def calculate_drip_runtime(profile, gross_volume_liters: float):
    required = [name for name in ("emitter_flow_lph", "emitters_per_plant", "planting_density_per_ha", "area_ha") if getattr(profile, name) is None]
    if required:
        raise MissingInputError(required)
    plants = profile.planting_density_per_ha * profile.area_ha
    emitters = plants * profile.emitters_per_plant
    efficiency = profile.irrigation_efficiency if profile.irrigation_efficiency is not None else 1.0
    delivery = calculate_drip_delivery(emitter_count=int(emitters), emitter_flow_lph=profile.emitter_flow_lph,
                                       runtime_hours=1.0, application_efficiency=efficiency)
    runtime = runtime_for_gross_volume_hours(gross_volume_liters, int(emitters), profile.emitter_flow_lph)
    return {"plants": plants, "emitters": emitters, "total_flow_lph": delivery.gross_volume_liters,
            "gross_volume_liters": gross_volume_liters, "runtime_hours": runtime, "application_efficiency": efficiency,
            "unit": "hours"}
