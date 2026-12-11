# VariaJarvis — Kerman Cucumber Energy Accounting

## Product definition

VariaJarvis is a Persian-first decision-support tool for energy input/output accounting and crop-cycle economics in greenhouse cucumber production, initially scoped to Kerman, Iran.

## Implemented

- Full physical input inventory for electricity, irrigation water, natural gas, gasoline, diesel, male/female labour, N/P2O5/K2O, farmyard manure, chemicals/pesticides, seed, plastic, and seven machinery operations.
- Published energy-equivalent coefficients, with source attribution at coefficient/method level.
- Energy input and output, MJ/ha, energy output/input ratio, specific energy (MJ/kg), energy productivity (kg/MJ), net energy and input contribution ranking.\n- Descriptive per-hectare comparisons with Table 6 mean ± SD from the 356-case Kerman cucumber study, limited to matching cucumber/Kerman records; aggregate fuel comparison is excluded because the source does not disclose fuel mix.
- Water productivity, yield intensity, recorded variable cost, revenue and gross margin estimate.
- Persian RTL interface, browser-local records, JSON export, print report and a clearly marked synthetic demonstration scenario.
- Regression tests for coefficient arithmetic, area normalization, missing inputs, negative values and zero output.

## Scientific method and provenance

Primary source: Behroozeh et al. (2024), Evaluation and comparison of energy use efficiency among cucumber greenhouses, Frontiers in Sustainable Food Systems 8:1427530, DOI 10.3389/fsufs.2024.1427530. The product uses the energy-equivalent factors in Table 1 for cucumber and the listed production inputs. Diesel is separately assigned 38.6 MJ/L from National Centre for Engineering in Agriculture report NEC1101; this is explicitly not a coefficient from the Kerman study's Table 1.

The product calculates conventional energy input-output accounting indicators. It does NOT calculate or claim to reproduce the study's DEA score. The study's mean DEA score of 0.72 is a sample-level relative efficiency statistic, not the output/input ratio calculated by this app.

## Known source limitation

The paper's reported aggregate energy input total in its narrative (667,442,186 MJ/ha) does not reconcile with the Table 6 aggregate current input total (1,874,837.6 MJ/ha). These totals are not used as benchmarks or optimization targets. Observation-level data for the 356 sampled greenhouses are not bundled in the paper; individual DEA scores and a peer frontier cannot be reconstructed from aggregate tables. Table 6 category means and SDs are used only as descriptive context, never as optimum targets.

## Release boundaries

- No validated agronomic prescription, optimal input target, DEA peer score, carbon footprint, full life-cycle assessment, or certified energy audit is produced.
- Transfer to another crop, region, season, fuel specification or greenhouse technology requires coefficient and boundary review.
- Input completeness is required; zero means confirmed zero use, not unknown/missing.
- Economic output is a recorded gross margin, not net profit; unentered and fixed costs remain excluded.
- Records are stored in browser local storage. Account management, cloud synchronization, multi-user access, backup and server-side persistence are not enabled.
- The synthetic demo is not measured data and must never be represented as a real greenhouse observation.

## Verification still required before commercial claims

1. Independently check every coefficient and quantity unit against the cited source.
2. Obtain the study's original observation-level dataset or author clarification before attempting DEA replication or a Kerman peer benchmark.
3. Validate input collection definitions with a greenhouse energy/agronomy specialist.
4. Test calculations against independently hand-calculated crop-cycle records.
5. Implement authenticated durable storage and privacy/backup controls before multi-user use.
6. Conduct a supervised field validation before claiming farm-level savings or recommending operational changes.
