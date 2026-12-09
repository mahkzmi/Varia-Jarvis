"""Transparent salinity screening; not a full salt-transport model."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class SalinityScreening:
    ecw_ds_m: float
    ece_ds_m: float | None
    status: str
    note: str


def screen_salinity(ecw_ds_m: float, ece_ds_m: float | None = None) -> SalinityScreening:
    ecw = float(ecw_ds_m)
    if not isfinite(ecw) or ecw < 0:
        raise ValueError("ecw_ds_m must be finite and >= 0")
    ece = None if ece_ds_m is None else float(ece_ds_m)
    if ece is not None and (not isfinite(ece) or ece < 0):
        raise ValueError("ece_ds_m must be finite and >= 0")
    if ece is None:
        return SalinityScreening(
            ecw, None, "incomplete",
            "ECw alone is insufficient to quantify root-zone salinity or leaching need; obtain soil ECe and drainage information."
        )
    if ecw == 0 and ece == 0:
        status = "low_measured_salinity"
    else:
        status = "review_required"
    return SalinityScreening(
        ecw, ece, status,
        "Screening only. Do not calculate a leaching fraction from ECw/ECe alone without a validated crop, soil, drainage, and irrigation-system model."
    )
