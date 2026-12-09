# Scientific validation protocol — Bam Mazafati date palm

## Purpose

This protocol defines how to validate VariaJarvis irrigation calculations before any operational recommendation is shown to growers. The initial reference is a mature, fruit-bearing Mazafati date-palm orchard in Bam, Kerman, with drip irrigation under hot-arid conditions.

This is a study protocol, not an irrigation prescription. A qualified local agronomist and the farm manager must approve the measurement plan and all irrigation actions.

## Validation sequence

### Stage A — Shadow mode (no change to irrigation)

Run the model alongside the existing farm practice. Record what the model would have recommended, but do not alter irrigation based on its output.

Objectives:
- Verify input provenance and unit conversions.
- Compare ET₀ and ETc estimates with independent measurements/references.
- Compare modelled root-zone depletion with calibrated soil-moisture observations.
- Identify systematic bias before any advisory use.

### Stage B — Supervised advisory mode

Only after Stage A review, show model outputs to the grower and agronomist as a second opinion. A human decision-maker approves, modifies or rejects every proposed irrigation event. No pump or valve automation is enabled.

### Stage C — Controlled field evaluation

If Stage B is accepted, design a replicated comparison with agronomist oversight. Pre-register treatment design, outcomes, analysis and stopping rules. Do not select success thresholds after seeing results.

## Minimum data collection

### 1. Orchard and crop

For each block:
- GPS coordinates, site elevation, block area and row/plant spacing.
- Cultivar identity, palm age distribution, fruit-bearing status and canopy characteristics.
- Phenological stage and relevant management operations.
- Palm density and the number of palms represented by each irrigation zone.
- Historical irrigation schedule and available yield/fruit-quality records.

### 2. Soil profile and water retention

Collect representative samples by depth and spatial position. Do not assume one sample represents the whole block.

Required measurements:
- Soil texture and bulk density by layer.
- Field capacity (FC) and permanent wilting point (WP), with the laboratory method and pressure heads documented.
- Effective rooting depth and, where possible, root distribution by depth.
- Infiltration/drainage observations and any restrictive layers.
- Soil salinity as ECe from the saturated-paste extract; keep irrigation-water ECw as a separate variable.
- Soil-moisture sensor type, calibration curve, installation depth and maintenance history.

Record sample location relative to the palm trunk, emitter and wetted zone. Under drip irrigation, sample both within and outside the wetted bulb where feasible.

### 3. Irrigation system

For each irrigation zone:
- Emitter manufacturer/type, nominal flow, measured discharge and pressure.
- Number and spacing of emitters per palm.
- Operating pressure and pressure variation along laterals.
- Runtime, measured applied volume and the method used to measure it.
- Application uniformity and evidence of clogging or maintenance.
- Water quality, including ECw and any relevant chemical constraints.

Do not infer gross application from nominal emitter flow alone if pressure and discharge have not been checked.

### 4. Weather and atmospheric demand

Where a reliable local station is available, collect:
- Daily maximum/minimum air temperature.
- Relative humidity, wind speed and measurement height.
- Solar radiation and rainfall.
- Station coordinates, elevation, sensor specifications, calibration and missing-data flags.

Compare NASA POWER daily point values with the local station over a representative period. Document spatial and elevation differences. NASA POWER is a gridded product and must not be labelled as an on-farm measurement.

### 5. Crop coefficient and stress

For every Kc value, record:
- Numerical value and units (dimensionless).
- Source: local measurement, published reference, calibrated estimate or user input.
- Growth/phenological stage and canopy assumptions.
- Whether the value is adjusted for local climate or management.

Do not call a generic or literature Kc “Bam-validated”. If water stress is modelled through a stress coefficient (Ks), validate it separately; do not silently reduce ETc without measured or justified inputs.

## Calculation audit

For each assessment date, retain the exact inputs and intermediate values:

1. ET₀ using the FAO-56 daily Penman–Monteith method.
2. ETc = Kc × ET₀, with Kc source and stage.
3. Total available water (TAW) from measured FC, WP and justified effective root depth.
4. Readily available water (RAW) from TAW and a justified depletion fraction p.
5. Daily depletion update using ETc, effective rainfall and documented irrigation.
6. Net and gross application depth, with application efficiency and any cap.
7. Volume conversion using the actual irrigated area.
8. Drip runtime only when emitter count, measured discharge and system assumptions are known.

Check units explicitly. In particular, 1 mm applied over 1 m² equals 1 litre; gross depth must not be confused with net root-zone refill.

## Model comparison and metrics

Agree acceptance criteria with the agronomist before analysing the data. Report metrics by date, depth, block and growth stage where sample size permits.

| Component | Compare | Suggested diagnostics |
|---|---|---|
| ET₀ | NASA POWER-derived ET₀ vs quality-controlled station/reference ET₀ | Bias, MAE, RMSE, R², missing-data rate |
| ETc | Modelled ETc vs an independent estimate or field method | Bias, MAE, RMSE; disclose Kc uncertainty |
| Soil-water balance | Modelled depletion vs calibrated, depth-resolved observations | Bias, MAE, RMSE, residual trend, water-balance closure |
| Irrigation threshold | Predicted threshold crossings vs agronomist-reviewed field decisions | Timing error, false-positive/false-negative events |
| Applied water | Modelled gross depth/volume vs measured irrigation | Absolute/relative error, system uniformity |
| Crop response | Plant-water-status indicators, yield and fruit quality | Treatment differences with uncertainty and confounders |

Do not use a high R² alone as evidence that the irrigation recommendation is safe. Inspect bias, residuals, timing errors and failure cases.

## Drip wetting-zone limitation

The current planner uses a uniform root-zone bucket. Drip irrigation creates a spatially non-uniform wetted volume. A single whole-field depletion value may therefore misrepresent the water available to active roots.

For the initial pilot:
- Measure soil moisture at multiple depths and distances from emitters.
- Record the wetted fraction and soil texture variability.
- Keep the uniform-bucket result labelled as a simplified screening estimate.
- Do not claim spatial drip-irrigation optimisation until a validated wetted-zone model is implemented.

## Data quality and provenance

Every value must carry one of these provenance labels:
- **Measured** — directly measured on the farm or in a laboratory.
- **Retrieved** — supplied by a named external dataset or station.
- **Literature-based** — taken from a cited source with its context.
- **Derived** — calculated from other identified inputs.
- **Estimated** — approximated with an explicit method and uncertainty.
- **Missing** — not available; never silently replaced with a plausible-looking number.

Record units, timestamp/time zone, location, depth, method, source, quality flags and any manual correction.

## Pilot governance and safety

- The farm manager and local agronomist approve the protocol and all actions.
- Start in shadow mode; do not act on model outputs during the first comparison period.
- Maintain a record of recommendations, human overrides and actual irrigation.
- Define stop conditions for sensor failure, unexpected crop stress, salinity concerns, extreme weather or model/data-quality warnings.
- No autonomous pump/valve control is in scope.
- Do not publish water-saving or yield-improvement claims until supported by a replicated, reviewed field evaluation.

## Sign-off before advisory release

A local agronomist should review and sign off:
- Soil sampling representativeness and FC/WP methods.
- Effective root depth and depletion fraction p.
- Kc source and crop-stage mapping.
- Weather-data quality and ET₀ comparison.
- Root-zone depletion and irrigation-event comparison.
- Drip-system discharge, uniformity and application efficiency.
- Pre-registered acceptance criteria and failure/stopping rules.

The model may move from shadow mode to supervised advisory mode only after these items are documented and the remaining uncertainty is communicated in the product UI.
