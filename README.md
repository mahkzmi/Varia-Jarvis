# VariaJarvis — Greenhouse Intelligence

A Persian-first, responsive greenhouse resource-efficiency and production-economics analysis tool. The initial product scope is cucumber greenhouses in Kerman, Iran.

## Current product scope
- Enter one greenhouse crop-cycle record: area, days, marketable production, water, electricity, fuel energy, sale price and recorded variable costs.
- Calculate yield per area, physical water productivity, direct energy intensity, revenue, recorded variable cost, gross margin and cost per kg.
- Compare indicators only against targets explicitly entered by the user.
- Generate transparent, rule-based review prompts; no unsupported claim of measured waste or agronomic optimum.
- Save up to 100 records in browser local storage; print a report or export JSON.
- Persian RTL interface, responsive layout.

## Important boundaries
- This is an early working product, not a scientifically validated farm recommendation system.
- The built-in example values are synthetic UI/demo inputs and are not observations from the 356 greenhouses in the 2024 Kerman study.
- The published 0.72 mean energy-efficiency score is shown only as research context. It is not applied as an individual farm benchmark.
- Direct energy currently includes electricity and user-entered fuel energy in kWh-equivalent only. It excludes embodied energy in fertilizer, plastics, equipment, transport and labor.
- Gross margin is based only on recorded items. It is not net profit and excludes unrecorded and fixed costs.
- Records remain in the current browser. No authentication, cloud sync, or server-side persistence is enabled.
- No sensor integration, climate control, automated irrigation, or operational prescription is provided.

## Run locally
Serve the `web/` directory with any static file server. No build step or external JavaScript dependency is required.

## Scientific next step
Before making farm-specific recommendations or publishing comparative scores, reconstruct the variables and DEA methodology of the 2024 Kerman cucumber greenhouse study, obtain the source data if available, and validate calculations against independently checked cases.
