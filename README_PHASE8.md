# VariaJarvis — Phase 08 API & Integration Layer

This repository contains the integrated Phase 03–08 backend and the first bilingual web preview. For product overview and local setup, see [README.md](README.md).

## API factory

```python
from jarvis.api import create_app
from jarvis.weather.workflow import assess_farm_day

app = create_app(
    database_path="data/variajarvis.sqlite3",
    owner_resolver=your_identity_provider_token_validator,
    weather_assessor=assess_farm_day,
)
```

If `owner_resolver` is omitted, the API loads the Supabase-compatible resolver when `SUPABASE_URL` is configured. Modern asymmetric JWT keys are read from JWKS; legacy HS256 projects may use `SUPABASE_JWT_SECRET`. Configure exact frontend origins through `VARIAJARVIS_CORS_ORIGINS`.

## API capabilities

- Owner-scoped farm create/read/update/archive.
- Irrigation-event and soil-observation history.
- Deterministic irrigation-plan creation and lifecycle status.
- Rule-based agent responses and validated farm-profile updates.
- Optional NASA POWER → FAO-56 ET₀ → ETc daily assessment.
- Supabase-compatible JWT verification, security headers, allowlisted CORS and generated OpenAPI docs at `/docs`.
- Structured soil EC basis with SQLite schema migration v2 and profile-field validation.

## Validation

The latest successful GitHub Actions run on the current feature branch:
- **81 Python tests passed**.
- Frontend JavaScript syntax check passed.
- One Starlette/httpx test-client deprecation warning remains.

The suite uses temporary SQLite databases and mocked identity resolution. It does not certify a production Supabase project, managed database deployment, browser E2E, live weather quality or a real field pilot.

## Production boundary

The current SQLite adapter, unconfigured production auth project, non-durable chat sessions and unvalidated local crop coefficients prevent production launch. See [docs/09_PRODUCT_READINESS.md](docs/09_PRODUCT_READINESS.md).
