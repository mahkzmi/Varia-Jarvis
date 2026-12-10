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
