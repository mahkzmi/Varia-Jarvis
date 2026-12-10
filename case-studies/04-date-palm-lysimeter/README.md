# Case Study 04 — Reconstructing a measured date-palm soil-moisture depletion cycle

**Status:** reproducible curve-reconstruction and water-balance implementation test.  
**Not:** blind model validation, a field trial by VariaJarvis, or proof of irrigation-scheduling accuracy.

## Research source

Abdelhadi, A.W. et al. (2020), *Actual water use of young date palm trees as affected by aminolevulinic acid application and different irrigation water salinities*, **Irrigation and Drainage**. Open-access article, DOI: https://doi.org/10.1002/ird.2414  
Accessible full-text PDF: https://niadbh.com/wp-content/uploads/2021/09/DR.-ABDELHADI.pdf

## Why this dataset

The experiment used 20 concrete lysimeters at Arabian Gulf University, Bahrain, from 20 June 2016 to 6 September 2017. The palms were young (four years old at the experiment), and soil moisture was read almost daily with a Diviner 2000 at six 10-cm increments across a 0–60 cm profile. The article describes a calibrated soil-water balance and reports an example moisture-depletion curve in Figure 6.

The paper reports the fitted curves for Figure 6:

- Linear segment, first five days: storage = -5.4063 × day + 103.21, R² = 0.9997.
- Polynomial segment, days 1–8: storage = 0.072 × day³ - 0.5792 × day² - 4.1256 × day + 102.45, R² = 0.9996.

The curve shows an initially near-linear decline followed by a flattening that the authors interpret as the onset of soil-moisture limitation to evapotranspiration. Their field rule was to irrigate when at least two of three replicate trees showed a change in depletion-curve slope; straight-line depletion indicated no soil-moisture stress.

## Reproducible work performed

1. Reconstructed the eight daily profile-storage values from the polynomial equation printed in Figure 6.
2. Calculated each daily storage loss as the difference between adjacent fitted values.
3. Passed those daily losses through VariaJarvis' simulateStorageSeries water-balance function, with zero rainfall, irrigation and drainage for this illustrated dry-down segment.
4. Checked that all eight reconstructed end-of-day storage values match the published polynomial fit to within 1e-9 mm.
5. Compared the linear and polynomial fitted values over days 1–5. Their RMSE is approximately 0.1751 mm (maximum absolute difference 0.2964 mm).
6. The mean daily loss implied by the polynomial is 5.2216 mm/day over days 1–5 and 2.3672 mm/day over days 6–8, a 54.7% reduction in the fitted-curve slope. These are values derived from the published fitted curve, not a re-analysis of the authors' raw sensor file.

The executable regression test is tests/test_decision_engine.cjs.

## What this tells us

- The model's storage-accounting implementation can reproduce a published soil-profile moisture trajectory when supplied with the daily losses implied by the paper's fitted curve.
- The example demonstrates why a constant potential ETc assumption is insufficient once soil moisture becomes limiting.
- VariaJarvis now includes a transparent FAO-56-style water-stress coefficient (Ks) in its scenario engine. Ks is computed from root-zone depletion, TAW and RAW; those parameters still need site-specific calibration before operational use.

## Data limitations — stated explicitly

The article says the original Diviner measurements were exported to Excel, but the article does not provide that raw daily Excel file as a downloadable supplement. The CSV in this folder is therefore a **reconstruction from the published polynomial**, not the original measurement export. The article's weather table is monthly, not a complete daily weather series. Its experimental palms, lysimeter geometry, soil and salinity treatments are not the Bam Mazafati orchard scenario.

Consequently this case study does **not** establish:
- independent daily ET0/ETc prediction accuracy;
- correct RAW or irrigation trigger calibration; the prototype does not yet reproduce the paper’s two-of-three-replicate slope-change rule;
- a validated irrigation interval or recommended volume for Mazafati palms in Bam;
- water savings, yield improvement or commercial field performance.

## Business-safe presentation wording

> “We built a transparent root-zone water-balance and irrigation-decision prototype. In a reproducible benchmark, we reconstructed a published date-palm lysimeter soil-moisture depletion curve from its reported regression equation and verified that our water-storage accounting reproduces it. The benchmark also exposed the need to represent soil-water stress, so we added a FAO-56-style Ks adjustment. We are still acquiring the original daily sensor/weather records and local calibration data before claiming validated irrigation recommendations.”

This wording accurately describes what was implemented and tested without presenting a reconstructed curve as an independent field validation.
