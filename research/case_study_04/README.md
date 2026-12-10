# VariaJarvis Case Study 04 — Multi-crop field-data validation

## Research question

How well does the current VariaJarvis ETc + root-zone bucket + RAW decision engine
reconstruct next-day soil-moisture observations across independent crop cycles,
when initialized with the previous day's measured soil moisture?

## Independent dataset

Hendrickx et al. (2025), *Soil moisture measurements and field data from agricultural
fields in Flanders (2021–2023)*, KU Leuven RDR, DOI 10.48804/FQAAAM, CC BY 4.0.

The reproducibility mirror contains the 2021–2023 sensor workbook, field summaries,
daily ETo, precipitation and irrigation records:
https://github.com/hrishikesh-web/smart_irrigation_system

The crop parameter table and published sensor preprocessing implementation are
available at:
https://github.com/MaritHendrickx/SWIM2

## Protocol

- Parse all available crop-cycle records from Summary_sensors.xlsx.
- Parse the multi-year TEROS sensor workbook and retain each sensor's last valid
  daily channel readings.
- Apply the pooled sensor calibration used in the published SWIM2 preprocessing:
  theta_cal = -0.006 + 1.260 * theta_raw.
- Use field-specific FC and PWP values from the published summary and crop-stage
  Kc/root-depth parameters from the published FAO crop table.
- For each consecutive pair of sensor days, initialize the water balance from the
  previous day's measured soil moisture, then use the current day's measured ETo,
  rainfall and recorded irrigation to predict current-day soil moisture.
- Compare VariaJarvis with a persistence baseline (next-day moisture equals
  previous-day moisture). No parameters are fitted to the evaluation data.
- Evaluate irrigation recommendations against explicit recorded irrigation values
  only as operational agreement, not as ground truth for agronomic need.

## Reproduce

From the repository root:

    PYTHONPATH=src python research/case_study_04/run_full_validation.py

The script downloads the cited public data and writes
research/case_study_04/results_full.json.

## Interpretation boundary

This is a retrospective one-day-ahead hindcast across vegetable crop cycles in
Flanders. It is not a prospective trial, does not establish water savings or yield
improvement, and does not validate Mazafati date palm coefficients for Bam.

The comparison is between a root-zone bucket average and point sensor readings.
The model uses assumed irrigation efficiencies (0.85 for drip, 0.75 for hose reel)
and a common SCS curve number of 75; these are not measured for every field. The
model also omits layered flow, drip wetting-front geometry, capillary rise and a
full dual-Kc evaporation layer.

Business-facing material must quote the measured results in results_full.json,
include the persistence baseline, and preserve these limitations. Do not claim
predictive superiority unless the reported holdout metrics support it.
