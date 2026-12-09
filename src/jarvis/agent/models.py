"""Typed contracts for the VariaJarvis conversational agent core."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any

@dataclass
class FarmProfile:
    farm_id: str
    language: str = "en"
    location_name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    elevation_m: float | None = None
    crop: str | None = None
    cultivar: str | None = None
    palm_age_years: float | None = None
    planting_density_per_ha: float | None = None
    irrigation_method: str | None = None
    soil_texture: str | None = None
    theta_fc: float | None = None
    theta_wp: float | None = None
    root_depth_m: float | None = None
    depletion_fraction_p: float | None = None
    kc: float | None = None
    emitter_flow_lph: float | None = None
    emitters_per_plant: int | None = None
    irrigation_efficiency: float | None = None
    area_ha: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

@dataclass
class AgentRequest:
    text: str
    farm_id: str = "default"
    language: str | None = None
    session_id: str = "default"
    context: dict[str, Any] = field(default_factory=dict)

@dataclass
class AgentResponse:
    message: str
    intent: str
    language: str
    status: str = "ok"
    data: dict[str, Any] = field(default_factory=dict)
    missing_fields: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
