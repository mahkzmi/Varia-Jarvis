# VariaJarvis Phase 08 — API & Integration Layer

Phase 08 adds a versioned FastAPI application around the farm repository, agent and irrigation planner. It also packages the Phase 03–07 code required by these routes so this patch can be tested independently.

## Install in an isolated environment
```powershell
python -m pip install -r requirements-phase8.txt pytest httpx
$env:PYTHONPATH = "src"
python -m pytest -q
```

## Create the app
```python
from jarvis.api import create_app
app = create_app(database_path="data/variajarvis.sqlite3", owner_resolver=your_real_token_validator)
```

`owner_resolver(token)` MUST validate the token with the actual identity provider and return the stable account ID. Protected endpoints deliberately return 401 if it is not configured. Do not use a client-supplied owner ID or a fixed production token.

## Included
- FastAPI app factory and Pydantic request contracts
- owner-scoped farm CRUD/archive endpoints
- irrigation and soil history endpoints
- irrigation planning and plan lifecycle endpoints
- chat endpoint with persistent farm profile updates
- optional daily weather assessment endpoint (inject `assess_farm_day`)
- generated OpenAPI/Swagger documentation
- regression tests for Phases 03–07 plus Phase 08 API tests

## Validation
Tested in the isolated package environment: **53 passed**. Tests use temporary SQLite databases and mocked identity resolution. NASA POWER live network access, production JWT validation, and deployment were not tested. This package has not been installed into the user's Windows repository.

See `docs/08_API_AND_INTEGRATION.md` for routes, authentication contract, payloads, and production limitations.
