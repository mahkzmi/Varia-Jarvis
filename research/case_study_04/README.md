# VariaJarvis Case Study 04 — Multi-crop field-data stress test

## Research question

Does the current VariaJarvis ETc + root-zone bucket + RAW decision engine improve
one-day-ahead soil-moisture reconstruction over a persistence baseline when
initialized with the previous day's field sensor reading?

## Independent dataset

Hendrickx et al. (2025), *Soil moisture measurements and field data from agricultural
fields in Flanders (2021–2023)*, KU Leuven RDR, DOI 10.48804/FQAAAM, CC BY 4.0.

The reproducibility mirror contains the 2021–2023 sensor workbook, field summaries,
daily ETo, precipitation and irrigation records:
https://github.com/hrishikesh-web/smart_irrigation_system

The crop parameter table and published sensor preprocessing implementation are
available at:
https://github.com/MaritHendrickx/SWIM2

The field sensor modules contain three TEROS 10 probes at 15 cm depth. The published
preprocessing averages the calibrated probe readings for each day.

## Protocol

- Parse the available crop-cycle records from Summary_sensors.xlsx.
- Parse the multi-year TEROS sensor workbook and retain each probe's last valid
  daily reading.
- Apply the pooled sensor calibration used in the published SWIM2 preprocessing:
  theta_cal = -0.006 + 1.260 * theta_raw.
- Use field-specific FC and PWP values from the published summary and crop-stage
  Kc/root-depth parameters from the published FAO crop table.
- For each consecutive pair of sensor days, initialize the water balance from the
  previous day's measured sensor mean, then use the current day's measured ETo,
  rainfall and recorded irrigation to predict current-day soil moisture.
- Compare VariaJarvis with a persistence baseline (next-day moisture equals
  previous-day observed moisture). No parameters are fitted to the evaluation data.
- Evaluate irrigation recommendations against explicit recorded irrigation values
  only as operational agreement, not as ground truth for agronomic need.

## Measured result

The reproducible run evaluated 12 crop-cycle records over 1,126 one-day pairs;
7 additional summary entries did not meet the minimum data criteria.

- Pooled VariaJarvis MAE: 0.01631 m³/m³.
- Pooled persistence MAE: 0.01182 m³/m³.
- Pooled MAE change: 38.0% worse than persistence.
- VariaJarvis beat persistence in 8 of 12 crop-cycle records individually; the
  median per-cycle improvement was 11.5%, but large negative outliers made the
  pooled result worse.
- Irrigation-action precision: 10.5%; recall: 41.8%; F1: 16.8%.

Conclusion: this version has not demonstrated reliable predictive superiority and
is not ready for operational irrigation recommendations. The positive per-cycle
median does not override the worse pooled result or weak action precision.

## Why this test is diagnostic, not final root-zone validation

The field observations are at 15 cm, while VariaJarvis predicts a depth-averaged
root-zone water state. The test uses the 15 cm sensor mean as a proxy for the
root-zone state. That is not a validated observation operator and is a material
measurement mismatch. The current bucket also omits layered soil flow, drip
wetting-front geometry, capillary rise and a full dual-Kc evaporation layer.

The irrigation-efficiency assumptions (0.85 for drip, 0.75 for hose reel) and
common SCS curve number of 75 are modelling assumptions, not measured for every
field. Recorded weather is used retrospectively, so this test does not validate
live weather-forecast skill.


## Additional two-layer gravimetric holdout

To reduce the mismatch between 15 cm point sensors and a root-zone average, the
pipeline also evaluates manual oven-dried soil samples from the same field dataset.
Replicate measurements are averaged for the 0–30 cm and 30–60 cm layers and
converted from gravimetric to volumetric water content using the field mean bulk
density measured at 15 cm. That bulk-density transfer to both layers is an explicit
approximation.

A two-layer bucket was initialized from one sample date and simulated daily to the
next sample date using measured ETo, rainfall and recorded irrigation. The first
40% of sample intervals per field were used to select global parameters; later
intervals were held out chronologically.

Measured holdout results:

| Metric | Default two-layer model | Persistence baseline |
|---|---:|---:|
| Combined MAE | 0.03182 m³/m³ | 0.03871 m³/m³ |
| Combined RMSE | 0.03858 m³/m³ | 0.04780 m³/m³ |
| MAE improvement | +17.8% | — |
| 0–30 cm MAE | 0.03397 m³/m³ | 0.05083 m³/m³ |
| 30–60 cm MAE | 0.02966 m³/m³ | 0.02660 m³/m³ |

There were 9 training intervals and 13 held-out intervals (26 layer observations).
The default parameter set was evap_fraction=0.20, root_top_fraction=0.60,
curve_number=75 and efficiency_scale=1.00.

A global grid search on the small training set selected a different parameter set,
but it achieved only 10.4% MAE improvement on holdout, below the untuned default
model's 17.8%. This is a warning against overfitting; the calibrated values are not
adopted as product defaults.

Interpretation: the two-layer model is promising for the 0–30 cm layer but still
underperforms persistence in the 30–60 cm layer. The sample size is small, bulk
density is transferred between layers, and the model is simplified. This is
preliminary evidence, not proof of general predictive skill or operational readiness.

## Reproduce

From the repository root:

    PYTHONPATH=src python research/case_study_04/run_full_validation.py

The script downloads the cited public data and writes
research/case_study_04/results_full.json.

## Business-facing boundary

This case study demonstrates the working data pipeline, model implementation,
reproducible evaluation and identified engineering gaps. It does not demonstrate
water savings, yield improvement, production readiness or validation for Mazafati
date palm in Bam. Present VariaJarvis as a functioning research prototype, not as
a proven irrigation recommendation system.
