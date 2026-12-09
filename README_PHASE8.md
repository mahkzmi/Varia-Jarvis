# VariaJarvis — Phase 08 API & Integration Layer

This repository contains the integrated Phase 03–08 backend and the first bilingual web preview. For the product overview and local setup, see [README.md](README.md).

## API factory

```python
from jarvis.api import create_app
from jarvis.weather.workflow import assess_farm_day

app = create_app(
    database_path="data/variajarvis.sqlite3",
    owner_resolver=your_real_identity_provider_token_validator,
    weather_assessor=assess_farm_day,
)
```

The token resolver must validate the access token with the actual identity provider and return a stable account ID. Protected endpoints fail closed if no resolver is configured.

## API capabilities

- Owner-scoped farm create/read/update/archive.
- Irrigation-event and soil-observation history.
- Deterministic irrigation-plan creation and lifecycle status.
- Rule-based agent responses and validated farm-profile updates.
- Optional NASA POWER → FAO-56 ET₀ → ETc daily assessment.
- Generated OpenAPI documentation at `/docs`.

## Validation

The latest GitHub Actions run for `feat/market-ready-mvp` completed successfully:
- **70 Python tests passed**.
- Frontend JavaScript syntax check passed.
- One dependency deprecation warning remains in the Starlette/httpx test-client stack; it does not fail the suite.

Tests use temporary SQLite databases and mocked identity resolution. Live NASA POWER access, a production identity provider, managed database deployment and a real field pilot are not certified by this test run.

## Production boundary

The current SQLite adapter, missing production identity-provider configuration, non-durable chat sessions and unvalidated local crop coefficients prevent production launch. See [docs/09_PRODUCT_READINESS.md](docs/09_PRODUCT_READINESS.md).
