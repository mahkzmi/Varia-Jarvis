# VariaJarvis

**A transparent irrigation decision-support copilot for arid and semi-arid agriculture.**

VariaJarvis helps growers organize farm data, understand crop water demand, assess root-zone depletion and review irrigation scenarios. Agronomic arithmetic is deterministic and inspectable; the conversational layer does not invent missing measurements or replace field judgement.

The initial scientific reference scenario is a mature, fruit-bearing Mazafati date-palm farm in Bam, Kerman, Iran, using drip irrigation under hot-arid conditions. This is a validation starting point, not a crop or geographic limit for the eventual product.

## Repository map

- `src/jarvis/` — Python agronomy engines, NASA POWER weather adapter, Supabase JWT resolver, agent and FastAPI API.
- `tests/` — calculation, weather, persistence, API, auth/security and web-contract tests.
- `web/` — responsive Persian RTL / English LTR web application.
- `docs/` — API contract, scientific validation protocol and product/launch-readiness notes.

## Run tests

Python 3.12+ is recommended.

```bash
python -m pip install -r requirements-phase8.txt pytest httpx
PYTHONPATH=src python -m pytest -q
```

GitHub Actions checks JavaScript syntax with `node --check web/app.js` and runs the Python suite on feature branches and pull requests.

## Run the API locally

```bash
python -m pip install -r requirements.txt
PYTHONPATH=src python -m uvicorn jarvis.api.app:create_app --factory --reload
```

- API documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

## Hosted architecture

- **Web:** Vercel static deployment.
- **API:** Render-hosted FastAPI service in Frankfurt.
- **Database:** Supabase PostgreSQL 17 in Frankfurt.
- **Identity:** Supabase Auth email/password; the browser uses only the publishable key.
- **Persistence:** PostgreSQL in the hosted API; SQLite remains the local development/test default.

The hosted API's health endpoint has been manually verified to report PostgreSQL with database integrity `ok`. The backend validates Supabase JWT signatures, issuer, audience, expiry and required claims, and scopes records to the authenticated JWT `sub`.

Configure `SUPABASE_URL`, `DATABASE_URL`, `VARIAJARVIS_REQUIRE_POSTGRES=true` and exact `VARIAJARVIS_CORS_ORIGINS` in the backend host's secret manager. For asymmetric Supabase signing keys, the resolver reads the project's JWKS endpoint. Only legacy HS256 projects require `SUPABASE_JWT_SECRET`. Never commit database credentials or expose service-role/secret keys in the browser.

## Web experience

The bilingual web application provides farm profile entry, soil observations, irrigation history, irrigation-plan workflows and an educational agronomy assistant. Email/password sign-up and sign-in use Supabase Auth; successful authentication connects the user's session to the API automatically. Access and refresh tokens are held in browser session storage, and the app refreshes sessions after API 401 responses.

The preview's overview dashboard still contains clearly labelled synthetic reference values. Those values are not live farm measurements or operational recommendations. New user data is stored in PostgreSQL only after authentication and explicit entry.

See [web/README.md](web/README.md), [docs/09_PRODUCT_READINESS.md](docs/09_PRODUCT_READINESS.md), [docs/10_DEPLOYMENT.md](docs/10_DEPLOYMENT.md) and [docs/11_BAM_VALIDATION_PROTOCOL.md](docs/11_BAM_VALIDATION_PROTOCOL.md).

## Scientific and product boundaries

- ET₀ uses the FAO-56 daily Penman–Monteith method with NASA POWER daily inputs. NASA POWER gridded values are not farm-station observations.
- ETc requires an explicit Kc and source; local validation for Mazafati in Bam is not yet established.
- The irrigation planner uses a uniform root-zone bucket. It does not represent the three-dimensional drip wetting pattern, layered soil, runoff, capillary rise or dynamic crop stress.
- Forecast ETc and rainfall must be supplied with provenance; the planner does not invent forecasts.
- The API does not control pumps, valves or irrigation hardware.
- Chat session history is not durable yet.

## Production status

The hosted API, PostgreSQL connection, Supabase owner-scoped schema and web authentication interface are deployed on the feature preview branch. This is still a controlled engineering preview, **not a market-ready production service**. Live email confirmation/sign-in, authenticated PostgreSQL CRUD, two-account tenant-isolation tests, browser E2E, security/operational hardening, local agronomic validation and a supervised farm pilot remain release gates. Do not use synthetic values or unvalidated model outputs to operate irrigation equipment.
