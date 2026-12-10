# VariaJarvis

VariaJarvis is an irrigation decision-support prototype by Varia Studio. It is being developed from a transparent runtime calculator toward a weather-, crop- and soil-aware daily irrigation planner.

## Product surfaces

### 1. Drip runtime calculator

Open web/index.html.

Calculates gross water volume, total zone flow and irrigation runtime from a supplied water target and measured emitter specifications. This component runs locally in the browser.

### 2. Forecast-based irrigation decision support

Open web/decision.html.

The decision-support interface calls the stateless API:

- API: https://variajarvis-decision-api.onrender.com
- OpenAPI docs: https://variajarvis-decision-api.onrender.com/docs
- Health: https://variajarvis-decision-api.onrender.com/health
- Endpoint: POST /v1/demo/forecast-plan

The current prototype:
- Retrieves up to 16 days of daily FAO-56 reference ET0 and precipitation from Open-Meteo.
- Calculates crop ET using an explicitly supplied Kc.
- Calculates TAW and RAW from field capacity, wilting point, root depth and depletion fraction.
- Accepts a manual depletion estimate, a single current soil-moisture sensor reading, or a multi-depth sensor profile. Multi-depth readings are integrated by depth-weighted interpolation; a shallow or incomplete profile is explicitly flagged.
- Updates the root-zone bucket using forecast ETc and effective rainfall.
- Produces an explainable daily irrigation recommendation.
- Converts recommended net water to gross zone volume and emitter runtime when total emitter count and measured emitter flow are supplied.

The public demo endpoint is stateless and does not save farm profiles or user inputs. It does not operate pumps or valves.

## Input provenance and confidence

Kc source and soil-parameter source are required inputs. The API does not silently invent them. Measured soil-water observations must be dated today; older observations are rejected because the current implementation does not reconstruct the intervening soil-water balance. A single sensor is treated as a low-confidence proxy for the root-zone average. Multi-depth profiles use linear interpolation and nearest-value extrapolation, so adequate depth coverage is required.

The response includes data-quality warnings and an input-quality confidence label. This label is not a calibrated probability. A single constant Kc is applied across the forecast horizon; crop-stage transitions are not yet modelled.

## Case Study 04 — independent field-data evaluation

Public results dashboard: https://variajarvis-case-study-04.onrender.com

The Case Study 04 pipeline uses the KU Leuven RDR Flanders field dataset (2021–2023), including multi-crop sensor, soil, weather, irrigation and manual gravimetric samples. It contains two complementary tests: a daily 15 cm sensor stress test and a sample-to-sample two-layer holdout using 0–30 cm and 30–60 cm manual soil samples. The three TEROS 10 probes per module are at 15 cm, while the current one-layer model predicts a depth-averaged root-zone state; this observation mismatch is a material limitation.

Reproduction:

    PYTHONPATH=src python research/case_study_04/run_full_validation.py

The pipeline downloads the public dataset and writes research/case_study_04/results_full.json.

Measured Case Study 04 results: the daily 15 cm sensor stress test produced pooled MAE 0.01631 m³/m³ versus 0.01182 m³/m³ for persistence (38.0% worse), with irrigation-action precision 10.5% and recall 41.8%. A separate two-layer model, evaluated against manual 0–30 cm / 30–60 cm gravimetric samples, achieved 17.8% lower MAE than persistence on 13 held-out intervals (26 layer observations); it improved the upper layer but was worse than persistence in the lower layer. The two-layer model is currently research-only and is not yet integrated into the live API. Both tests are preliminary and cover vegetable crops in Flanders, not date palm in Bam. VariaJarvis is not ready for operational recommendations; no water-saving, yield-improvement or production-readiness claim is justified.

## Current scientific limitations

- The water balance is a simplified root-zone bucket; the profile estimator is depth-weighted and does not model root-density weighting or layered unsaturated flow.
- The live API still uses a simplified root-zone bucket. The two-layer model tested against gravimetric samples remains research-only; it needs more holdout data and integration before it can be used for recommendations.
- It does not yet represent layered soil flow, drip wetting-front geometry, capillary rise or a complete dual-Kc soil-evaporation layer.
- The forecast uses gridded Open-Meteo weather, not an on-farm station.
- Kc is fixed across the forecast horizon.
- Application efficiency and effective-rainfall assumptions must be supplied by the user.
- The Flanders case study is not a substitute for local calibration and field validation in Bam.

## Development and verification

Run the checks from the repository root:

    node --check web/app.js
    node --check web/calculator.js
    node --check web/decision.js
    node tests/test_calculator.cjs
    python -m pip install -r requirements-phase8.txt pytest httpx
    PYTHONPATH=src python -m compileall -q src tests research/case_study_04
    PYTHONPATH=src python -m pytest -q

The backend is deployed separately from the static front-end. The runtime calculator remains usable even if the free API service is sleeping or temporarily unavailable.
