# VariaJarvis — Decision-support prototype and validation status

## Product boundary

The feature branch adds a transparent, deterministic irrigation scenario engine and a Persian-first decision-support page. It does not replace the existing runtime calculator. The calculator converts a pre-determined water target to runtime; the new decision engine estimates crop water use, updates root-zone depletion, evaluates a RAW trigger and translates a refill depth into water volume and runtime.

The new page is a browser-only prototype. Daily ET0, Kc, rainfall, soil properties, initial depletion and irrigation-system parameters are entered by the operator. It does not currently fetch live weather, read soil sensors, persist farm histories or send pump commands.

## Model chain

1. Total available water: TAW = 1000 × (thetaFC − thetaWP) × root depth.
2. Readily available water: RAW = p × TAW.
3. Potential crop evapotranspiration: ETc,pot = ET0 × Kc.
4. Water-stress coefficient: Ks = 1 when depletion is at or below RAW; above RAW, Ks = (TAW − depletion) / (TAW − RAW), bounded at zero.
5. Actual modelled crop use: ETc,actual = Ks × ETc,pot.
6. Daily depletion update: Dr = clamp(Dr_previous + ETc,actual − effective rainfall, 0, TAW).
7. If depletion after the daily water-use update reaches RAW, the scenario recommends irrigation and refills the modelled bucket toward field capacity.
8. Gross application depth is net refill divided by application efficiency; volume and runtime use the explicitly entered effective root-zone area, emitter count and measured emitter flow.

The daily step is a deterministic bucket-model approximation. It does not resolve the three-dimensional drip wetting front, layered soil hydraulics, preferential flow, runoff, capillary rise, leaching requirement, salinity stress or spatial differences between palms.

## Code

- web/decision-engine.js: pure JavaScript engine, stress adjustment, daily plan and absolute soil-storage balance.
- web/decision-support.html, web/decision-support.js, web/decision-support.css: browser-only scenario interface.
- tests/test_decision_engine.cjs: arithmetic, boundary, rainfall, stress-coefficient and Case Study 04 regression checks.
- case-studies/04-date-palm-lysimeter/: published-curve reconstruction and its derived CSV.

## Verification levels

- Software arithmetic and boundary checks: automated tests are included and must pass in CI.
- Published-curve reconstruction: the storage-balance function reproduces the fitted Figure 6 curve from Abdelhadi et al. (2020). This is an implementation/reconstruction test, not an independent forecast test because daily losses are derived from the published fitted curve.
- Crop-demand accuracy: not yet established.
- RAW/irrigation-trigger accuracy: not yet established against independent raw soil-moisture observations.
- Local Mazafati/Bam calibration: not established.
- Field validation, water savings and yield impact: not tested.

## Operational safety rules

- Missing or invalid scientific inputs are rejected rather than silently filled with generic date-palm values.
- The interface marks its default daily rows as illustrative scenario data.
- The model emits warnings when soil status or weather is not identified as measured.
- Users must obtain Kc, p, field capacity, wilting point, root depth, effective wetted area and system efficiency from defensible sources or field measurements before operational use.
- Do not use the prototype alone to set commercial irrigation schedules until independent agronomic review and field validation are complete.

## Next validation gates

1. Obtain the authors' original daily Diviner/ET0/irrigation Excel export for the Bahrain lysimeter study, or another open daily dataset with synchronized soil moisture, ET0, irrigation, rainfall and drainage.
2. Re-run a blind time-series comparison: initialize on an observed date, predict subsequent storage/depletion without feeding the observed future values back into the model, and report MAE, RMSE, bias and trigger-date error.
3. Validate ET0 independently against a station series and ETc against measured crop water use.
4. Calibrate Kc, p, root depth and effective wetted area for mature Mazafati palms in Bam using local measurements.
5. Conduct a controlled orchard pilot before making claims about water savings, yield or commercial readiness.
