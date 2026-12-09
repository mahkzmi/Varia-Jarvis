# VariaJarvis

**A transparent irrigation decision-support copilot for arid and semi-arid agriculture.**

VariaJarvis helps growers organize farm data, understand crop water demand, assess root-zone depletion and review irrigation scenarios. Agronomic arithmetic is deterministic and inspectable; the conversational layer does not invent missing measurements or replace field judgement.

The initial scientific reference scenario is a mature, fruit-bearing Mazafati date-palm farm in Bam, Kerman, Iran, using drip irrigation under hot-arid conditions. This is a validation starting point, not a crop or geographic limit for the eventual product.

## Repository map

- `src/jarvis/` — Python agronomy engines, NASA POWER weather adapter, Supabase-compatible JWT resolver, agent and FastAPI API.
- `tests/` — calculation, weather, persistence, API, auth/security and web-contract tests.
- `web/` — responsive Persian RTL / English LTR product preview.
- `docs/` — API contract and product/launch-readiness notes.

## Run tests

Python 3.12+ is recommended.

```bash
python -m pip install -r requirements-phase8.txt pytest httpx
PYTHONPATH=src python -m pytest -q
```

GitHub Actions also checks JavaScript syntax with `node --check web/app.js` and runs the Python suite on feature branches and pull requests.

## Run the API locally

```bash
python -m pip install -r requirements.txt
PYTHONPATH=src python -m uvicorn jarvis.main:app --reload
```

- API documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### Authentication and CORS configuration

The API fails closed when no owner resolver is configured. A Supabase-compatible resolver is included:

- Set `SUPABASE_URL` to the project URL.
- For modern asymmetric signing, the resolver reads the project's JWKS endpoint automatically.
- For legacy HS256 projects only, set `SUPABASE_JWT_SECRET` as a secret environment variable.
- Set `VARIAJARVIS_CORS_ORIGINS` to a comma-separated allowlist of exact frontend origins.

The resolver validates signature, issuer, audience, expiry and required claims, and scopes records to the JWT `sub`. Never accept an owner ID from request payloads or commit secrets.

## Web preview

Open `web/index.html` through a static file server. The preview includes:
- Farm profile entry and validation.
- A deterministic one-day irrigation scenario calculator.
- Soil observation entry.
- An educational rule-based agronomy helper.
- Persian RTL / English LTR, responsive navigation and explicit data provenance.
- Session-only demo mode and optional bearer-token API connection.

**Demo data is synthetic.** Demo entries stay in browser session storage; they are not sent to the backend. When an API is connected, farm selection is explicit so sample values are not silently written over a real farm.

See [web/README.md](web/README.md), [docs/09_PRODUCT_READINESS.md](docs/09_PRODUCT_READINESS.md), [docs/10_DEPLOYMENT.md](docs/10_DEPLOYMENT.md) and [docs/11_BAM_VALIDATION_PROTOCOL.md](docs/11_BAM_VALIDATION_PROTOCOL.md).

## Scientific and product boundaries

- ET₀ uses the FAO-56 daily Penman–Monteith method with NASA POWER daily inputs. NASA POWER gridded values are not farm-station observations.
- ETc requires an explicit Kc and source; local validation for Mazafati in Bam is not yet established.
- The irrigation planner uses a uniform root-zone bucket. It does not represent the three-dimensional drip wetting pattern, layered soil, runoff, capillary rise or dynamic crop stress.
- Forecast ETc and rainfall must be supplied with provenance; the planner does not invent forecasts.
- The API does not control pumps, valves or irrigation hardware.
- The current persistence layer is SQLite. It is suitable for local development and tests, not a multi-instance production deployment.
- Chat session history is not durable yet.

## Production status

This repository is an engineering MVP and interactive preview, **not yet a market-ready production service**. A Supabase-compatible auth resolver and CORS/security middleware exist, but no production Supabase project is configured. Durable managed storage, deployment of the API, local agronomic calibration, browser E2E testing and a real farm pilot remain release gates. Do not use sample outputs to operate irrigation equipment.
