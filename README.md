# VariaJarvis — Kerman Cucumber Greenhouse Energy & Economics

A Persian-first, responsive scientific accounting tool for one greenhouse cucumber crop cycle, initially scoped to Kerman, Iran.

## What the product calculates

- Energy input inventory from measured quantities of electricity, irrigation water, natural gas, gasoline, diesel, human labour, N/P₂O₅/K₂O fertilizers, farmyard manure, chemicals/pesticides, seed, plastic and selected machinery operations.
- Energy output from marketable cucumber yield.
- Total input energy (MJ), input energy per hectare (MJ/ha), output energy (MJ), output energy per hectare, energy-use ratio (output MJ / input MJ), specific energy (MJ/kg), energy productivity (kg/MJ), net energy (MJ), and per-input energy contribution.
- Physical water productivity, yield per area, recorded variable costs, revenue and estimated gross margin.
- Scoped descriptive comparison of per-hectare input categories with Table 6 mean ± SD from the 356-greenhouse Kerman study, only for cucumber in Kerman; fuel is excluded because the source does not disclose its mix. This is not an optimum or DEA score.\n- Account-based cloud records, private per-user access, JSON export and printable report.

## Scientific method

The energy-equivalent coefficients are taken from Table 1 of:

Behroozeh, S., Hayati, D., Karami, E., Nassiri, S. M., & Rezaei-Moghaddam, K. (2024). Evaluation and comparison of energy use efficiency among cucumber greenhouses. Frontiers in Sustainable Food Systems, 8, 1427530. DOI: 10.3389/fsufs.2024.1427530.

The diesel coefficient (38.6 MJ/L) is separately sourced from the National Centre for Engineering in Agriculture report NEC1101. It is not a coefficient from Table 1 of the Kerman paper.

The calculation is explicit: each physical input quantity is multiplied by its energy equivalent; all input energies are summed. Cucumber output energy is marketable kilograms multiplied by 0.8 MJ/kg. The product then calculates output/input energy ratio, specific energy, energy productivity and net energy.

## Scientific boundaries — important

- The paper's mean DEA score of 0.72 is not the same as the energy output/input ratio calculated here. This product does not claim to reproduce the paper's DEA model.
- The original observation-level data for the 356 greenhouses are not bundled in the paper. Therefore this product does not fabricate individual DEA scores, a peer frontier, or farm-specific optimal input targets. It only compares category-level MJ/ha against the published Table 6 mean ± SD for descriptive context.
- The paper reports inconsistent aggregate energy totals in its narrative and tables (the narrative total and Table 6 total do not reconcile). These aggregate totals are intentionally not used as a farm benchmark pending clarification.
- Coefficients and system boundaries must be reviewed before transferring this method to other crops, regions, fuel specifications, or production systems.
- Diesel uses a separately sourced factor; users should document fuel grade and quantity basis. The app does not infer a fuel type from cost.
- Enter the complete input inventory for the crop cycle. Enter 0 only when the input was genuinely not used; blank or missing quantities are rejected.
- The result is energy accounting, not an agronomic prescription, energy audit certification, life-cycle assessment, carbon footprint, or profitability guarantee.
- Gross margin is based only on the cost categories entered; it is not net profit.
- User records are stored in Supabase Postgres and protected by Supabase Auth + row-level security. Each signed-in user can access only their own records; anonymous table privileges are revoked.
- Email/password authentication requires email confirmation when that setting is enabled in the Supabase project. Configure the Render site URL in Supabase Auth redirect allow-list before public onboarding.

## Run locally

Serve the web directory with any static file server. No build step or external JavaScript dependency is required.

## Tests

- node --check web/energy-engine.js
- node --check web/app.js
- node --test tests/energy-engine.test.cjs


## Production deployment
- Public app: https://variajarvis-kerman-energy.onrender.com
- Hosting: Render static site, connected to `feature/kerman-scientific-energy-engine`.
- Persistence and authentication: Supabase project `variajarvis` (EU Central), table `public.greenhouse_assessments`.
- Browser code uses only the Supabase publishable key. No service-role key is exposed.
- RLS is enabled. Table grants are limited to authenticated users; row policies bind every row to `auth.uid()`.
- Scientific calculation remains client-side and deterministic; saved records include the complete user-entered input inventory and calculation version.
