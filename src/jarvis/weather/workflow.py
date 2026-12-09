"""End-to-end weather → ET0 → ETc → irrigation threshold workflow."""
from __future__ import annotations
from dataclasses import asdict
from datetime import date
from ..crop_engine import calculate_etc
from ..water_balance_engine import total_available_water_mm, readily_available_water_mm, SoilWaterState
from ..irrigation_scheduler import assess_irrigation
from .nasa_power import fetch_daily_weather
from .et0 import calculate_et0

class WorkflowInputError(ValueError):
    def __init__(self, fields):
        self.fields = list(fields)
        super().__init__(", ".join(self.fields))


def assess_farm_day(profile, day: date, *, depletion_mm: float | None = None,
                    kc: float | None = None, kc_source: str | None = None,
                    elevation_m: float | None = None, weather_provider=fetch_daily_weather) -> dict:
    """Build a transparent daily assessment. No missing agronomic value is guessed."""
    required_location = [f for f in ("latitude", "longitude") if getattr(profile, f, None) is None]
    if required_location: raise WorkflowInputError(required_location)
    coefficient = kc if kc is not None else getattr(profile, "kc", None)
    if coefficient is None: raise WorkflowInputError(["kc (crop coefficient and source)"])
    resolved_elevation = elevation_m
    if resolved_elevation is None:
        resolved_elevation = getattr(profile, "elevation_m", None)

    # Keep custom/test providers compatible with their existing 3-argument contract.
    if weather_provider is fetch_daily_weather:
        weather = weather_provider(
            profile.latitude, profile.longitude, day,
            site_elevation_m=resolved_elevation,
        )
    else:
        weather = weather_provider(profile.latitude, profile.longitude, day)

    eto_elevation = 0.0 if resolved_elevation is None else float(resolved_elevation)
    eto = calculate_et0(weather, elevation_m=eto_elevation)
    crop_et = calculate_etc(eto.et0_mm_day, coefficient, source=kc_source or "farm profile / request", locally_validated=False)
    result = {"date": day.isoformat(), "weather": weather.to_dict(), "et0": asdict(eto),
              "etc": asdict(crop_et), "irrigation": None,
              "provenance": {"weather_source": weather.source, "weather_retrieved_at": weather.retrieved_at,
                             "kc_source": kc_source, "kc_locally_validated": False,
                             "site_elevation_m": resolved_elevation}}
    if depletion_mm is not None:
        required_soil = [f for f in ("theta_fc", "theta_wp", "root_depth_m", "depletion_fraction_p")
                         if getattr(profile, f, None) is None]
        if required_soil: raise WorkflowInputError(required_soil)
        taw = total_available_water_mm(profile.theta_fc, profile.theta_wp, profile.root_depth_m)
        raw = readily_available_water_mm(taw, profile.depletion_fraction_p)
        decision = assess_irrigation(SoilWaterState(float(depletion_mm), taw), profile.depletion_fraction_p)
        result["irrigation"] = {"taw_mm": taw, "raw_mm": raw, "depletion_mm": float(depletion_mm),
                                "irrigate_now": decision.irrigate_now,
                                "net_refill_mm": decision.net_refill_mm,
                                "model": "single_uniform_root_zone_bucket"}
    result["warnings"] = list(eto.warnings) + (["Site elevation was not supplied; 0 m was assumed for the clear-sky radiation correction. Supply measured/site elevation."] if resolved_elevation is None else []) + [
        "NASA POWER gridded weather is not an on-farm weather-station measurement.",
        "ETc uses a user/profile-supplied Kc; local validation for Mazafati in Bam is not established.",
        "This is a daily assessment, not a multi-day forecast or an automatic irrigation command."]
    return result
