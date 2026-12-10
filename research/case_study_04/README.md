# VariaJarvis Case Study 04 — Field-data hindcast

## Research question
Can the current VariaJarvis crop-ET, root-zone bucket and RAW scheduling components reconstruct observed soil-moisture dynamics on an independent field dataset when supplied with recorded daily weather and irrigation?

## Dataset
Hendrickx et al. (2025), "Soil moisture measurements and field data from agricultural fields in Flanders (2021–2023)", KU Leuven RDR, DOI 10.48804/FQAAAM, CC BY 4.0.

The source model and 2023 sensor archive are published at https://github.com/MaritHendrickx/SWIM2. Selected case: C58157, Herent, Flanders, 2023, witloof/chicory under drip irrigation.

## Protocol
- Use published field-specific ETo, rainfall, irrigation, soil retention and crop parameter tables.
- Convert TEROS sensor channels to volumetric water content using the calibration equation documented in the source repository.
- Initialize the VariaJarvis bucket from the first valid post-planting sensor observation; require at least two valid probes.
- Do not fit model parameters to the evaluation period.
- Run a retrospective daily water balance using recorded ETo, rainfall and irrigation.
- Compare modelled soil water content with daily sensor observations and a last-observation persistence baseline.
- Compare RAW decisions with explicitly recorded irrigation actions only as operational agreement, not as an agronomic ground-truth label.

## Reproduce
From the repository root, run:
    PYTHONPATH=src python research/case_study_04/run_validation.py

The script downloads the cited public research archive and produces research/case_study_04/results.json.

## Interpretation boundary
This is an external, retrospective, single-field/single-year hindcast. It is not a prospective field trial, does not establish water savings or yield improvement, and does not validate date-palm coefficients for Mazafati in Bam. The root-zone bucket mean is compared with sensors at approximately 15 cm, so absolute errors must be interpreted with that depth mismatch in mind. Blank rainfall/irrigation entries are treated as zero, consistent with the published SWIM2 implementation, and this is reported as a data limitation.

Business presentation must use the measured metrics from results.json; no performance claim should be made before the workflow has completed successfully.
