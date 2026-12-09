"""Input validation and field metadata for farm-profile updates."""
from __future__ import annotations

from dataclasses import fields
from math import isfinite

from .models import FarmProfile

NUMERIC_RANGES = {
    "latitude": (-90, 90),
    "longitude": (-180, 180),
    "elevation_m": (-500, 9000),
    "palm_age_years": (0, 200),
    "planting_density_per_ha": (1, 10000),
    "theta_fc": (0.000001, 1),
    "theta_wp": (0, 0.999999),
    "root_depth_m": (0.01, 20),
    "depletion_fraction_p": (0.01, 1),
    "kc": (0.01, 5),
    "emitter_flow_lph": (0.001, 1000),
    "emitters_per_plant": (1, 10000),
    "irrigation_efficiency": (0.01, 1),
    "area_ha": (0.0001, 1_000_000),
}
ALLOWED_FIELDS = {item.name for item in fields(FarmProfile)} - {"farm_id", "extra"}


class ProfileValidationError(ValueError):
    pass



TEXT_FIELDS = {
    "language", "location_name", "crop", "cultivar",
    "irrigation_method", "soil_texture",
}


def validate_profile_payload(updates: dict, *, base: dict | None = None) -> dict:
    """Validate known scientific profile fields while preserving extension metadata."""
    if not isinstance(updates, dict):
        raise ProfileValidationError("profile must be an object")
    if base is not None and not isinstance(base, dict):
        raise ProfileValidationError("stored profile must be an object")
    merged = dict(base or {})
    merged.update(updates)

    for key, raw in merged.items():
        if raw is None or raw == "":
            continue
        if key in NUMERIC_RANGES:
            if isinstance(raw, bool):
                raise ProfileValidationError(f"{key} must be numeric")
            try:
                value = float(raw)
            except (TypeError, ValueError):
                raise ProfileValidationError(f"{key} must be numeric")
            if not isfinite(value):
                raise ProfileValidationError(f"{key} must be finite")
            low, high = NUMERIC_RANGES[key]
            if not low <= value <= high:
                raise ProfileValidationError(f"{key} must be between {low} and {high}")
            if key == "emitters_per_plant" and not value.is_integer():
                raise ProfileValidationError("emitters_per_plant must be an integer")
        elif key in TEXT_FIELDS:
            if not isinstance(raw, str):
                raise ProfileValidationError(f"{key} must be text")
            if len(raw.strip()) > 160:
                raise ProfileValidationError(f"{key} is too long")

    fc, wp = merged.get("theta_fc"), merged.get("theta_wp")
    if fc not in (None, "") and wp not in (None, "") and float(wp) >= float(fc):
        raise ProfileValidationError("theta_wp must be lower than theta_fc")
    return merged


def apply_profile_updates(profile: FarmProfile, updates: dict) -> FarmProfile:
    if not isinstance(updates, dict):
        raise ProfileValidationError("profile_updates must be an object")
    unknown = set(updates) - ALLOWED_FIELDS
    if unknown:
        raise ProfileValidationError(f"Unknown profile fields: {', '.join(sorted(unknown))}")

    for key, raw in updates.items():
        if raw is None or raw == "":
            continue
        if key in NUMERIC_RANGES:
            try:
                value = int(raw) if key == "emitters_per_plant" else float(raw)
            except (TypeError, ValueError):
                raise ProfileValidationError(f"{key} must be numeric")
            low, high = NUMERIC_RANGES[key]
            if not low <= value <= high:
                raise ProfileValidationError(f"{key} must be between {low} and {high}")
            setattr(profile, key, value)
        elif key in {
            "language",
            "location_name",
            "crop",
            "cultivar",
            "irrigation_method",
            "soil_texture",
        }:
            value = str(raw).strip()
            if len(value) > 160:
                raise ProfileValidationError(f"{key} is too long")
            setattr(profile, key, value)

    if (
        profile.theta_fc is not None
        and profile.theta_wp is not None
        and profile.theta_wp >= profile.theta_fc
    ):
        raise ProfileValidationError("theta_wp must be lower than theta_fc")
    return profile
