# VariaJarvis

**A transparent irrigation decision-support copilot for arid and semi-arid agriculture.**

VariaJarvis helps growers organize farm data, understand crop water demand, assess root-zone depletion and review irrigation scenarios. Its agronomic arithmetic is deterministic and inspectable; the conversational layer does not invent missing measurements or replace field judgement.

The initial scientific reference scenario is a mature, fruit-bearing Mazafati date-palm farm in Bam, Kerman, Iran, using drip irrigation under hot-arid conditions. This is a validation starting point, not a crop or geographic limit for the eventual product.

## Current repository

- `src/jarvis/` — Python agronomy engines, weather adapter, agent and FastAPI API.
- `tests/` — regression tests for the calculation engines, weather workflow, persistence and API.
- `web/` — responsive Persian RTL / English LTR product preview.
- `docs/` — API contract and product-readiness notes.

## Run the test suite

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

The default application intentionally has no permissive authentication resolver. Protected `/v1/*` routes return 401 until a real identity-provider token validator is injected into `create_app(owner_resolver=...)`. Do not add a fixed production token or accept an owner ID from the request body.

## Web preview

Open `web/index.html` through a static file server. The preview is bilingual, responsive and supports:
- Farm profile entry and validation.
- A deterministic one-day irrigation scenario calculator.
- Soil observation entry.
- An educational rule-based agronomy helper.
- A session-only demo mode and an optional bearer-token API connection.

**Demo data is synthetic.** The preview clearly labels it as such. Demo entries stay in browser session storage; they are not sent to the backend. When an API is connected, farm selection is explicit so sample values are not silently written over a real farm.

See [web/README.md](web/README.md) for the preview boundary and [docs/09_PRODUCT_READINESS.md](docs/09_PRODUCT_READINESS.md) for the launch-readiness assessment.

## Scientific and product boundaries

- ET₀ uses the FAO-56 daily Penman–Monteith method with NASA POWER daily inputs. NASA POWER gridded values are not farm-station observations.
- ETc requires an explicit Kc and source; local validation for Mazafati in Bam is not yet established.
- The irrigation planner uses a uniform root-zone bucket. It does not represent the three-dimensional drip wetting pattern, layered soil, runoff, capillary rise or dynamic crop stress.
- Forecast ETc and rainfall must be supplied with provenance; the planner does not invent forecasts.
- The API does not control pumps, valves or irrigation hardware.
- The current persistence layer is SQLite. It is suitable for local development and tests, not a multi-instance production deployment without a durable database migration.
- Chat session history is not durable yet.

## Production status

This repository is an engineering MVP and interactive preview, **not yet a market-ready production service**. Production authentication, durable managed storage, deployment configuration, CORS allowlisting, operational monitoring, backup/restore, scientific calibration and a real farm pilot remain release gates. Do not use the sample scenario to operate irrigation equipment.
