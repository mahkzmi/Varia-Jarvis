from __future__ import annotations

import os
from datetime import date, datetime, timezone
from typing import Any, Callable

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..persistence import Database, FarmRepository, StorageNotFoundError, StorageValidationError
from ..agent.engine import VariaJarvisAgent
from ..agent.models import AgentRequest, FarmProfile
from ..agent.profile_store import InMemoryFarmProfileStore
from ..planning import DailyForecastInput, plan_irrigation
from ..water_balance_engine import total_available_water_mm
from ..weather.open_meteo import fetch_daily_forecast, ForecastProviderError


class FarmCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    location_name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    crop: str | None = Field(default=None, max_length=100)
    cultivar: str | None = Field(default=None, max_length=100)
    profile: dict[str, Any] = Field(default_factory=dict)


class FarmUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=1, max_length=120)
    location_name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    crop: str | None = Field(default=None, max_length=100)
    cultivar: str | None = Field(default=None, max_length=100)
    profile: dict[str, Any] = Field(default_factory=dict)


class IrrigationEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    occurred_at: str = Field(min_length=1)
    net_depth_mm: float | None = Field(default=None, ge=0)
    gross_depth_mm: float | None = Field(default=None, ge=0)
    volume_liters: float | None = Field(default=None, ge=0)
    duration_minutes: float | None = Field(default=None, ge=0)
    method: str | None = None
    notes: str | None = None
    source: str = "user"


class SoilObservationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    observed_at: str = Field(min_length=1)
    theta_vwc: float | None = Field(default=None, ge=0, le=1)
    depletion_mm: float | None = Field(default=None, ge=0)
    ec_ds_m: float | None = Field(default=None, ge=0)
    ec_basis: str | None = Field(default=None, pattern="^(ECw|ECe|unknown)$")
    measurement_depth_cm: float | None = Field(default=None, gt=0)
    sensor_or_method: str | None = None
    notes: str | None = None


class ForecastDayIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: date
    etc_mm: float = Field(ge=0)
    rainfall_mm: float = Field(default=0, ge=0)
    source: str = "caller_supplied"


class PlanIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_date: date
    initial_depletion_mm: float = Field(ge=0)
    taw_mm: float = Field(gt=0)
    depletion_fraction_p: float = Field(gt=0, le=1)
    farm_area_m2: float = Field(gt=0)
    application_efficiency: float = Field(gt=0, le=1)
    effective_rainfall_fraction: float = Field(ge=0, le=1)
    days: list[ForecastDayIn] = Field(min_length=1, max_length=90)
    emitter_count: int | None = Field(default=None, gt=0)
    emitter_flow_lph: float | None = Field(default=None, gt=0)
    safety_margin_mm: float = Field(default=0, ge=0)
    max_net_application_mm: float | None = Field(default=None, ge=0)
    assumptions: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_dates_and_emitters(self):
        if self.days[0].day < self.start_date:
            raise ValueError("Forecast days cannot precede start_date")
        if any(self.days[i].day >= self.days[i + 1].day for i in range(len(self.days)-1)):
            raise ValueError("Forecast dates must be strictly increasing")
        if (self.emitter_count is None) != (self.emitter_flow_lph is None):
            raise ValueError("emitter_count and emitter_flow_lph must be supplied together")
        return self


class SoilProfileReading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    depth_cm: float = Field(gt=0, le=500)
    theta_vwc: float = Field(ge=0, le=1)


def estimate_root_zone_theta(
    readings: list[SoilProfileReading], root_depth_m: float
) -> tuple[float, float]:
    """Depth-weighted profile mean; linear interpolation and nearest-value extrapolation."""
    root_depth_cm = root_depth_m * 100.0
    ordered = sorted(readings, key=lambda item: item.depth_cm)
    points: list[tuple[float, float]] = [(0.0, ordered[0].theta_vwc)]
    coverage_depth = (
        root_depth_cm if any(item.depth_cm >= root_depth_cm for item in ordered)
        else max((item.depth_cm for item in ordered if item.depth_cm < root_depth_cm), default=0.0)
    )
    for reading in ordered:
        depth = reading.depth_cm
        if depth <= root_depth_cm:
            points.append((depth, reading.theta_vwc))
        elif points[-1][0] < root_depth_cm:
            left_depth, left_theta = points[-1]
            fraction = (root_depth_cm - left_depth) / (depth - left_depth)
            points.append((root_depth_cm, left_theta + fraction * (reading.theta_vwc - left_theta)))
            break
    if points[-1][0] < root_depth_cm:
        points.append((root_depth_cm, points[-1][1]))
    area = sum(
        (points[index][1] + points[index + 1][1]) * 0.5
        * (points[index + 1][0] - points[index][0])
        for index in range(len(points) - 1)
    )
    return area / root_depth_cm, coverage_depth


class ForecastDecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    forecast_days: int = Field(default=7, ge=1, le=16)
    kc: float = Field(gt=0, le=3)
    kc_source: str = Field(min_length=3, max_length=240)
    kc_locally_validated: bool = False
    theta_fc: float = Field(gt=0, le=1)
    theta_wp: float = Field(ge=0, le=1)
    soil_source: str = Field(min_length=3, max_length=240)
    root_depth_m: float = Field(gt=0, le=5)
    depletion_fraction_p: float = Field(gt=0, le=1)
    initial_depletion_mm: float | None = Field(default=None, ge=0)
    theta_vwc: float | None = Field(default=None, ge=0, le=1)
    soil_profile_readings: list[SoilProfileReading] | None = Field(default=None, min_length=2, max_length=8)
    soil_observation_date: date | None = None
    measurement_depth_cm: float | None = Field(default=None, gt=0)
    farm_area_m2: float = Field(gt=0)
    application_efficiency: float = Field(gt=0, le=1)
    effective_rainfall_fraction: float = Field(ge=0, le=1)
    emitter_count: int | None = Field(default=None, gt=0)
    emitter_flow_lph: float | None = Field(default=None, gt=0)
    safety_margin_mm: float = Field(default=0, ge=0)
    max_net_application_mm: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_decision_inputs(self):
        if not 0 <= self.theta_wp < self.theta_fc:
            raise ValueError("theta_wp must be lower than theta_fc")
        state_methods = (
            self.initial_depletion_mm is not None,
            self.theta_vwc is not None,
            self.soil_profile_readings is not None,
        )
        if sum(state_methods) != 1:
            raise ValueError("Supply exactly one of initial_depletion_mm, theta_vwc or soil_profile_readings")
        if self.theta_vwc is not None and (
            self.soil_observation_date is None or self.measurement_depth_cm is None
        ):
            raise ValueError("soil_observation_date and measurement_depth_cm are required with theta_vwc")
        if self.soil_profile_readings is not None:
            if self.soil_observation_date is None:
                raise ValueError("soil_observation_date is required with soil_profile_readings")
            depths = [reading.depth_cm for reading in self.soil_profile_readings]
            if len(set(depths)) != len(depths):
                raise ValueError("soil_profile_readings must use distinct sensor depths")
        if (self.emitter_count is None) != (self.emitter_flow_lph is None):
            raise ValueError("emitter_count and emitter_flow_lph must be supplied together")
        return self


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=4000)
    context: dict[str, Any] = Field(default_factory=dict)
    language: str | None = Field(default=None, pattern="^(fa|en|ar)([-_].*)?$", max_length=12)
    session_id: str | None = Field(default=None, max_length=100)
    farm_id: str | None = Field(default=None, max_length=100)


def create_app(
    *,
    database_path: str | None = None,
    owner_resolver: Callable[[str], str] | None = None,
    agent_factory: Callable[[], VariaJarvisAgent] = VariaJarvisAgent,
    weather_assessor: Callable[..., dict] | None = None,
    forecast_provider: Callable[..., dict] = fetch_daily_forecast,
) -> FastAPI:
    """Create the API. Production MUST inject an owner_resolver that validates bearer tokens."""
    path = database_path or os.getenv("VARIAJARVIS_DB_PATH", "data/variajarvis.sqlite3")
    repo = FarmRepository(Database(path))
    app = FastAPI(title="VariaJarvis API", version="0.9.0", description="Agricultural irrigation decision support API")
    origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    bearer = HTTPBearer(auto_error=False)
    app.state.repository = repo

    def current_owner(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
        if credentials is None or owner_resolver is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        try:
            owner = owner_resolver(credentials.credentials)
        except Exception:
            owner = None
        if not isinstance(owner, str) or not owner.strip():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")
        return owner.strip()

    def translate_storage_errors(exc: Exception):
        if isinstance(exc, StorageNotFoundError):
            raise HTTPException(status_code=404, detail="Resource not found")
        if isinstance(exc, StorageValidationError):
            raise HTTPException(status_code=422, detail=str(exc))
        raise exc

    @app.get("/health", tags=["system"])
    def health():
        result = repo.db.health()
        if not result["ok"]:
            raise HTTPException(status_code=503, detail="Database integrity check failed")
        return {"status": "ok", "database": result}

    @app.get("/v1/farms", tags=["farms"])
    def list_farms(owner: str = Depends(current_owner)):
        return {"items": repo.list_farms(owner)}

    @app.post("/v1/farms", status_code=201, tags=["farms"])
    def create_farm(body: FarmCreate, owner: str = Depends(current_owner)):
        try:
            return repo.create_farm(owner, **body.model_dump())
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.get("/v1/farms/{farm_id}", tags=["farms"])
    def get_farm(farm_id: str, owner: str = Depends(current_owner)):
        try:
            return repo.get_farm(owner, farm_id)
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.patch("/v1/farms/{farm_id}", tags=["farms"])
    def update_farm(farm_id: str, body: FarmUpdate, owner: str = Depends(current_owner)):
        data = body.model_dump(exclude_unset=True)
        profile = data.pop("profile", {})
        try:
            return repo.update_farm_profile(owner, farm_id, profile, **data)
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.delete("/v1/farms/{farm_id}", status_code=204, tags=["farms"])
    def archive_farm(farm_id: str, owner: str = Depends(current_owner)):
        try:
            repo.archive_farm(owner, farm_id)
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.post("/v1/farms/{farm_id}/irrigation-events", status_code=201, tags=["history"])
    def add_irrigation_event(farm_id: str, body: IrrigationEventIn, owner: str = Depends(current_owner)):
        try:
            return repo.add_irrigation_event(owner, farm_id, **body.model_dump())
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.get("/v1/farms/{farm_id}/irrigation-events", tags=["history"])
    def list_irrigation_events(farm_id: str, limit: int = Query(100, ge=1, le=500), owner: str = Depends(current_owner)):
        try:
            return {"items": repo.list_irrigation_events(owner, farm_id, limit=limit)}
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.post("/v1/farms/{farm_id}/soil-observations", status_code=201, tags=["history"])
    def add_soil_observation(farm_id: str, body: SoilObservationIn, owner: str = Depends(current_owner)):
        data = body.model_dump(exclude={"ec_basis"})
        if body.ec_ds_m is not None and body.ec_basis is None:
            raise HTTPException(422, "ec_basis is required when ec_ds_m is supplied (ECw, ECe, or unknown)")
        data["notes"] = ((data.get("notes") or "") + (f" [EC basis: {body.ec_basis}]" if body.ec_basis else "")).strip() or None
        try:
            return repo.add_soil_observation(owner, farm_id, **data)
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.get("/v1/farms/{farm_id}/soil-observations", tags=["history"])
    def list_soil_observations(farm_id: str, limit: int = Query(100, ge=1, le=500), owner: str = Depends(current_owner)):
        try:
            return {"items": repo.list_soil_observations(owner, farm_id, limit=limit)}
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.get("/v1/farms/{farm_id}/history-summary", tags=["history"])
    def history_summary(farm_id: str, owner: str = Depends(current_owner)):
        try:
            return repo.history_summary(owner, farm_id)
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.post("/v1/farms/{farm_id}/irrigation-plans", status_code=201, tags=["planning"])
    def create_irrigation_plan(farm_id: str, body: PlanIn, owner: str = Depends(current_owner)):
        try:
            repo.get_farm(owner, farm_id)
            rows = [DailyForecastInput(day=x.day, etc_mm=x.etc_mm, rainfall_mm=x.rainfall_mm, source=x.source) for x in body.days]
            results = [r.to_dict() for r in plan_irrigation(rows,
                initial_depletion_mm=body.initial_depletion_mm, taw_mm=body.taw_mm,
                depletion_fraction_p=body.depletion_fraction_p, farm_area_m2=body.farm_area_m2,
                application_efficiency=body.application_efficiency,
                effective_rainfall_fraction=body.effective_rainfall_fraction,
                emitter_count=body.emitter_count, emitter_flow_lph=body.emitter_flow_lph,
                safety_margin_mm=body.safety_margin_mm, max_net_application_mm=body.max_net_application_mm)]
            saved = repo.save_irrigation_plan(owner, farm_id, body.start_date.isoformat(), body.days[-1].day.isoformat(),
                inputs=body.model_dump(mode="json"), results={"days": results}, assumptions=body.assumptions)
            return saved
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc))

    @app.get("/v1/farms/{farm_id}/irrigation-plans", tags=["planning"])
    def list_irrigation_plans(farm_id: str, limit: int = Query(50, ge=1, le=200), owner: str = Depends(current_owner)):
        try:
            return {"items": repo.list_irrigation_plans(owner, farm_id, limit=limit)}
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.patch("/v1/irrigation-plans/{plan_id}/status", tags=["planning"])
    def update_plan_status(plan_id: str, status_value: str = Query(..., alias="status", pattern="^(proposed|accepted|completed|cancelled|superseded)$"), owner: str = Depends(current_owner)):
        try:
            return repo.update_plan_status(owner, plan_id, status_value)
        except (StorageNotFoundError, StorageValidationError) as exc:
            translate_storage_errors(exc)

    @app.post("/v1/chat", tags=["agent"])
    def chat(body: ChatIn, owner: str = Depends(current_owner)):
        farm_id = body.farm_id or body.context.get("farm_id")
        context = dict(body.context)
        if farm_id:
            try:
                farm = repo.get_farm(owner, str(farm_id))
            except StorageNotFoundError:
                raise HTTPException(404, detail="Farm not found")
            profile_data = dict(farm.get("profile") or {})
            profile_data.update({k: farm.get(k) for k in ("location_name", "latitude", "longitude", "crop", "cultivar") if farm.get(k) is not None})
            allowed = set(FarmProfile.__dataclass_fields__) - {"farm_id", "extra"}
            profile_fields = {k: v for k, v in profile_data.items() if k in allowed}
            profile_store = InMemoryFarmProfileStore()
            profile_store.save(FarmProfile(farm_id=str(farm_id), **profile_fields,
                extra={k: v for k, v in profile_data.items() if k not in allowed}))
            agent = agent_factory() if agent_factory is not VariaJarvisAgent else VariaJarvisAgent(profile_store=profile_store)
            if "profile_updates" in context:
                # Persist structured profile edits only after agent-side validation succeeds.
                response = agent.respond(AgentRequest(text=body.message.strip(), farm_id=str(farm_id),
                    session_id=body.session_id or "default", language=body.language, context=context))
                if response.status == "ok" and response.data.get("farm_profile"):
                    updated = response.data["farm_profile"]
                    fields = {k: updated[k] for k in ("location_name", "latitude", "longitude", "crop", "cultivar") if k in updated}
                    profile_keys = set(FarmProfile.__dataclass_fields__) - {"farm_id", "language", "location_name", "latitude", "longitude", "crop", "cultivar", "extra"}
                    persisted_profile = {k: updated.get(k) for k in profile_keys if updated.get(k) is not None}
                    persisted_profile.update(updated.get("extra") or {})
                    repo.update_farm_profile(owner, str(farm_id), persisted_profile, **fields)
                return response.to_dict()
        else:
            agent = agent_factory()
        request = AgentRequest(text=body.message.strip(), farm_id=str(farm_id or "default"),
            session_id=body.session_id or "default", language=body.language, context=context)
        return agent.respond(request).to_dict()

    @app.post("/v1/demo/forecast-plan", tags=["demo"])
    def demo_forecast_plan(body: ForecastDecisionIn):
        try:
            taw = total_available_water_mm(body.theta_fc, body.theta_wp, body.root_depth_m)
            warnings = [
                "Decision-support output only; VariaJarvis does not control pumps or valves.",
                "The uniform root-zone bucket does not represent drip wetting-front geometry or layered soil flow.",
                "Effective rainfall fraction and application efficiency are user-supplied assumptions, not locally calibrated values.",
                "Open-Meteo is a gridded forecast, not an on-farm weather-station measurement.",
                "One constant Kc is applied across the forecast horizon; crop-stage transitions are not modelled.",
            ]
            theta_root_zone_estimate = None
            profile_coverage_depth_cm = None
            if body.theta_vwc is not None or body.soil_profile_readings is not None:
                today = datetime.now(timezone.utc).date()
                age_days = (today - body.soil_observation_date).days
                if age_days != 0:
                    raise ValueError("soil_observation_date must be today; update the soil-water state before planning from an older observation.")
                if body.soil_profile_readings is not None:
                    theta_root_zone_estimate, profile_coverage_depth_cm = estimate_root_zone_theta(
                        body.soil_profile_readings, body.root_depth_m
                    )
                    initial_depletion = min(
                        taw, max(0.0, (body.theta_fc - theta_root_zone_estimate) * 1000.0 * body.root_depth_m)
                    )
                    state_source = "measured_multi_depth_profile"
                    if profile_coverage_depth_cm < body.root_depth_m * 100 * 0.8:
                        warnings.append("Soil sensors do not cover at least 80% of modeled root depth; the lower profile is extrapolated from the deepest sensor.")
                    warnings.append("Root-zone water content is estimated by depth-weighted linear interpolation between sensor readings.")
                else:
                    theta_root_zone_estimate = body.theta_vwc
                    initial_depletion = min(taw, max(0.0, (body.theta_fc - body.theta_vwc) * 1000.0 * body.root_depth_m))
                    state_source = "single_sensor_proxy"
                    if body.measurement_depth_cm < body.root_depth_m * 100:
                        warnings.append("A single point sensor is being used as a proxy for root-zone average water content; this is a low-confidence approximation.")
                if theta_root_zone_estimate < body.theta_wp or theta_root_zone_estimate > body.theta_fc:
                    warnings.append("Estimated root-zone water content is outside the supplied PWP–FC interval; depletion is clipped to the modelled available-water range.")
            else:
                initial_depletion = body.initial_depletion_mm
                state_source = "user_supplied_depletion_estimate"
                warnings.append("Initial depletion was manually supplied rather than derived from a current soil-moisture measurement.")
            if initial_depletion > taw:
                raise ValueError("initial_depletion_mm cannot exceed total available water (TAW)")
            if not body.kc_locally_validated:
                warnings.append("Crop coefficient Kc is not marked as locally validated for this field and growth stage.")
            forecast = forecast_provider(body.latitude, body.longitude, body.forecast_days)
            forecast_rows = forecast.get("days") or []
            if not forecast_rows:
                raise ForecastProviderError("Forecast provider returned no daily records")
            plan_inputs = [
                DailyForecastInput(
                    day=row["day"],
                    etc_mm=float(row["et0_mm"]) * body.kc,
                    rainfall_mm=float(row["rainfall_mm"]),
                    source=str(row.get("source") or forecast.get("source") or "weather forecast"),
                )
                for row in forecast_rows
            ]
            plans = plan_irrigation(
                plan_inputs,
                initial_depletion_mm=initial_depletion,
                taw_mm=taw,
                depletion_fraction_p=body.depletion_fraction_p,
                farm_area_m2=body.farm_area_m2,
                application_efficiency=body.application_efficiency,
                effective_rainfall_fraction=body.effective_rainfall_fraction,
                emitter_count=body.emitter_count,
                emitter_flow_lph=body.emitter_flow_lph,
                safety_margin_mm=body.safety_margin_mm,
                max_net_application_mm=body.max_net_application_mm,
            )
            daily = []
            for plan, weather in zip(plans, forecast_rows):
                row = plan.to_dict()
                row["et0_mm"] = float(weather["et0_mm"])
                row["kc"] = body.kc
                daily.append(row)
            profile_covers_root_zone = (
                body.soil_profile_readings is not None
                and profile_coverage_depth_cm is not None
                and profile_coverage_depth_cm >= body.root_depth_m * 100 * 0.8
            )
            confidence = "medium" if profile_covers_root_zone and body.kc_locally_validated else "low"
            return {
                "status": "ok",
                "model_version": "0.9.0",
                "location": {
                    "latitude": forecast.get("latitude", body.latitude),
                    "longitude": forecast.get("longitude", body.longitude),
                    "timezone": forecast.get("timezone"),
                },
                "weather": {
                    "source": forecast.get("source"),
                    "source_url": forecast.get("source_url"),
                    "retrieved_at": forecast.get("retrieved_at"),
                    "forecast_days": len(daily),
                },
                "crop": {"kc": body.kc, "kc_source": body.kc_source, "locally_validated": body.kc_locally_validated},
                "soil": {
                    "theta_fc": body.theta_fc, "theta_wp": body.theta_wp,
                    "source": body.soil_source,
                    "root_depth_m": body.root_depth_m, "taw_mm": taw,
                    "depletion_fraction_p": body.depletion_fraction_p,
                    "raw_mm": taw * body.depletion_fraction_p,
                    "initial_depletion_mm": initial_depletion,
                    "theta_root_zone_estimate": theta_root_zone_estimate,
                    "profile_coverage_depth_cm": profile_coverage_depth_cm,
                    "profile_reading_count": len(body.soil_profile_readings) if body.soil_profile_readings else None,
                    "state_source": state_source,
                },
                "decision": {
                    "today": daily[0],
                    "irrigate_today": daily[0]["irrigate"],
                    "confidence": confidence,
                    "confidence_note": "Confidence is an input-quality indicator, not a statistically calibrated probability.",
                },
                "daily_plan": daily,
                "warnings": warnings,
            }
        except ForecastProviderError as exc:
            raise HTTPException(502, detail=str(exc))
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(422, detail=str(exc))

    @app.post("/v1/farms/{farm_id}/daily-assessment", tags=["agronomy"])
    def daily_assessment(farm_id: str, payload: dict[str, Any], owner: str = Depends(current_owner)):
        if weather_assessor is None:
            raise HTTPException(503, detail="Weather assessment provider is not configured")
        try:
            farm = repo.get_farm(owner, farm_id)
            from types import SimpleNamespace
            profile_data = dict(farm.get("profile") or {})
            profile_data.update({k: farm.get(k) for k in ("latitude", "longitude", "crop", "cultivar") if farm.get(k) is not None})
            result = weather_assessor(SimpleNamespace(**profile_data), date.fromisoformat(payload["day"]),
                depletion_mm=payload.get("depletion_mm"), kc=payload.get("kc"), kc_source=payload.get("kc_source"),
                elevation_m=payload.get("elevation_m"))
            return result
        except StorageNotFoundError:
            raise HTTPException(404, detail="Farm not found")
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(422, detail=str(exc))

    return app
