# Phase 08 — API & Application Integration

## Purpose
Expose the agronomy engines, farm persistence and conversational agent through a versioned HTTP API. This is an API backend package; it does not include a website, frontend, production identity provider, or deployment credentials.

## Runtime
- Python 3.11+
- FastAPI + Pydantic v2
- SQLite persistence by default; set `VARIAJARVIS_DB_PATH` to a durable absolute path.
- Install `requirements-phase8.txt`.

## Application factory
```python
from jarvis.api import create_app
from jarvis.weather.workflow import assess_farm_day

# Replace this with a real JWT/session verifier. It must return the stable
# authenticated account ID, or None/raise for invalid tokens.
def resolve_owner(token: str) -> str | None:
    return your_identity_provider.verify_access_token(token).user_id

app = create_app(
    database_path="data/variajarvis.sqlite3",
    owner_resolver=resolve_owner,
    weather_assessor=assess_farm_day,
)
```

Run from a project environment with `PYTHONPATH=src`:
```bash
uvicorn your_module:app --host 127.0.0.1 --port 8000
```

Do not deploy with a permissive resolver, a hard-coded token, or an owner ID supplied by the request body. The API rejects protected routes if `owner_resolver` is not configured. `/health` is public and exposes only database health/schema version.

## Authentication and tenant isolation
All `/v1/*` routes require `Authorization: Bearer <token>`. The injected resolver validates the credential and returns the canonical owner ID. The API passes that ID into every repository call; farm, event, observation, and plan lookups are owner-scoped. Unknown or other-owner IDs return 404 to avoid resource enumeration. The API does not implement JWT cryptography or user registration; integrate the identity provider used by the website before production.

## Routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Database health |
| GET, POST | `/v1/farms` | List/create farms |
| GET, PATCH, DELETE | `/v1/farms/{farm_id}` | Read/update/archive farm |
| POST, GET | `/v1/farms/{farm_id}/irrigation-events` | Record/list irrigation history |
| POST, GET | `/v1/farms/{farm_id}/soil-observations` | Record/list soil observations |
| GET | `/v1/farms/{farm_id}/history-summary` | Farm history summary |
| POST, GET | `/v1/farms/{farm_id}/irrigation-plans` | Calculate and persist/list plans |
| PATCH | `/v1/irrigation-plans/{plan_id}/status` | Change plan lifecycle status |
| POST | `/v1/chat` | Agent request/response |
| POST | `/v1/farms/{farm_id}/daily-assessment` | Weather-to-ET0-to-ETc daily assessment (requires injected assessor) |

Interactive API documentation is generated at `/docs`; OpenAPI JSON is at `/openapi.json`.

## Data contracts and scientific safeguards
- All water depths are millimetres; area is m²; volumes are litres; emitter flow is L/h.
- Irrigation planning accepts supplied daily ETc and rainfall values. It does not silently fetch or invent forecasts or Kc values.
- `effective_rainfall_fraction` is an explicit modelling assumption and is persisted with the request.
- EC observations require `ec_basis` (`ECw`, `ECe`, or `unknown`). The current storage schema has one numeric EC field; basis is retained in notes until a dedicated schema migration adds a typed column. Do not mix ECw and ECe analytically.
- Weather assessment uses the existing NASA POWER provider and FAO-56 ET0 module only when explicitly injected. NASA POWER grid data are not an on-farm sensor reading.
- Plan status is proposed by default. No endpoint controls pumps, valves, or physical irrigation equipment.
- Chat profile changes are persisted only when the agent returns a successful validated profile update.

## Important integration boundary
The agent's conversational session memory is not yet durable. Farm agronomic profile updates are persisted, and irrigation/soil/plan history is persisted, but chat transcript/session state is not. A production frontend should store its own session ID and should not assume the server retains full conversation history between requests.

## Frontend integration example
```http
POST /v1/farms
Authorization: Bearer <access-token>
Content-Type: application/json

{"name":"Bam orchard","location_name":"Bam, Kerman","latitude":29.1,"longitude":58.3,"crop":"date palm","cultivar":"Mazafati","profile":{}}
```

```http
POST /v1/chat
Authorization: Bearer <access-token>
Content-Type: application/json

{"farm_id":"<farm-id>","message":"آیا الان به آبیاری نیاز دارم؟","language":"fa","context":{"depletion_mm":65}}
```

## Production checklist
1. Implement and inject the real identity-provider token resolver.
2. Use PostgreSQL or durable managed storage for multi-instance deployment; current persistence adapter is SQLite.
3. Configure HTTPS, CORS allowlist, rate limits, request size limits, secrets, backups and monitoring at deployment layer.
4. Add durable chat/session storage before promising conversational continuity.
5. Add a dedicated `ec_basis` database column in a migration before building EC analytics.
6. Validate Kc, root depth, depletion fraction, effective rainfall, and irrigation efficiency for each target crop/region.
7. Run the full project test suite after merging this package into the actual local repository.
