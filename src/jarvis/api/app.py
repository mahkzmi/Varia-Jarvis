from __future__ import annotations

from dataclasses import asdict

import os
from datetime import date
from typing import Any, Callable

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..persistence import Database, PostgresDatabase, FarmRepository, StorageNotFoundError, StorageValidationError
from ..agent.engine import VariaJarvisAgent
from ..agent.models import AgentRequest, FarmProfile
from ..agent.profile_store import InMemoryFarmProfileStore
from ..planning import DailyForecastInput, plan_irrigation
from ..auth import owner_resolver_from_env
from ..weather.nasa_power import WeatherProviderError, fetch_daily_weather
from ..weather.et0 import calculate_et0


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
    profile: dict[str, Any] | None = None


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


class WeatherObservationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: date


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
    cors_origins: list[str] | None = None,
) -> FastAPI:
    """Create the API. Production MUST inject an owner_resolver that validates bearer tokens."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    require_postgres = os.getenv("VARIAJARVIS_REQUIRE_POSTGRES", "").lower() in {"1", "true", "yes"}
    if require_postgres and not database_url:
        raise RuntimeError("DATABASE_URL is required when VARIAJARVIS_REQUIRE_POSTGRES is enabled")
    if database_url:
        repo = FarmRepository(PostgresDatabase(database_url))
    else:
        path = database_path or os.getenv("VARIAJARVIS_DB_PATH", "data/variajarvis.sqlite3")
        repo = FarmRepository(Database(path))
    if owner_resolver is None:
        owner_resolver = owner_resolver_from_env()
    if weather_assessor is None and os.getenv("VARIAJARVIS_ENABLE_WEATHER_ASSESSMENT", "").lower() in {"1", "true", "yes"}:
        from ..weather import assess_farm_day
        weather_assessor = assess_farm_day
    app = FastAPI(title="VariaJarvis API", version="0.9.0", description="Agricultural irrigation decision support API")
    origins = cors_origins if cors_origins is not None else [
        item.strip() for item in os.getenv("VARIAJARVIS_CORS_ORIGINS", "").split(",") if item.strip()
    ]
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "Accept"],
            max_age=600,
        )
    bearer = HTTPBearer(auto_error=False)
    app.state.repository = repo
    app.state.weather_assessor = weather_assessor

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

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

    @app.api_route("/", methods=["GET", "HEAD"], tags=["system"])
    def root():
        return {"service": "VariaJarvis API", "status": "ok", "docs": "/docs", "health": "/health"}

    @app.get("/health", tags=["system"])
    def health():
        result = repo.db.health()
        if not result["ok"]:
            raise HTTPException(status_code=503, detail="Database integrity check failed")
        return {
            "status": "ok",
            "database": result,
            "auth_configured": owner_resolver is not None,
            "weather_assessment_configured": weather_assessor is not None,
        }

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
        profile = data.pop("profile", None)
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
        data = body.model_dump()
        if body.ec_ds_m is not None and body.ec_basis is None:
            raise HTTPException(422, "ec_basis is required when ec_ds_m is supplied (ECw, ECe, or unknown)")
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
                elevation_m=profile_data.get("elevation_m"))
            return result
        except StorageNotFoundError:
            raise HTTPException(404, detail="Farm not found")
        except WeatherProviderError:
            raise HTTPException(status_code=502, detail="Weather provider unavailable for this date; try a different date later")
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(422, detail=str(exc))

    @app.post("/v1/farms/{farm_id}/weather-observations", tags=["agronomy"])
    def daily_weather_observation(farm_id: str, payload: WeatherObservationIn, owner: str = Depends(current_owner)):
        """Return source weather and FAO-56 ET0 without requiring an unvalidated crop Kc."""
        try:
            farm = repo.get_farm(owner, farm_id)
            if farm.get("latitude") is None or farm.get("longitude") is None:
                raise HTTPException(422, detail="Farm latitude and longitude are required")
            requested_day = payload.day
            if requested_day > date.today():
                raise HTTPException(422, detail="Historical weather date cannot be in the future")
            profile_data = dict(farm.get("profile") or {})
            # Scientific location metadata is canonicalized from the saved farm profile.
            # A request body cannot override the elevation used for ET0.
            elevation = profile_data.get("elevation_m")
            weather = fetch_daily_weather(
                float(farm["latitude"]), float(farm["longitude"]), requested_day,
                site_elevation_m=None if elevation is None else float(elevation),
            )
            et0 = calculate_et0(weather, elevation_m=0.0 if elevation is None else float(elevation))
            warnings = list(et0.warnings) + [
                "NASA POWER gridded data are not an on-farm weather-station measurement.",
                "ET0 is reference evapotranspiration; crop ETc is not calculated because a locally supported Kc has not been supplied.",
            ]
            if elevation is None:
                warnings.append("Site elevation was not supplied; 0 m was used in the clear-sky radiation correction.")
            return {
                "date": requested_day.isoformat(),
                "weather": weather.to_dict(),
                "et0": asdict(et0),
                "warnings": warnings,
                "provenance": {
                    "weather_source": weather.source,
                    "weather_retrieved_at": weather.retrieved_at,
                    "latitude": farm["latitude"],
                    "longitude": farm["longitude"],
                    "site_elevation_m": elevation,
                    "method": "FAO-56 Penman-Monteith daily",
                },
            }
        except StorageNotFoundError:
            raise HTTPException(404, detail="Farm not found")
        except WeatherProviderError:
            raise HTTPException(status_code=502, detail="NASA POWER data unavailable for this date; try an earlier date")
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(422, detail=str(exc))

    return app
