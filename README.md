# VariaJarvis

VariaJarvis is an irrigation decision-support product in development by Varia Studio. The main branch's released customer-facing tool is a drip-irrigation runtime calculator. This feature branch adds an explicitly labelled decision-support prototype.

## Released calculator

**Customer problem:** calculate drip-irrigation runtime for a zone from a pre-determined net water target and measured emitter specifications.

Inputs: target net water per palm, emitters per palm, measured emitter discharge, application efficiency and palms in the irrigation zone.

Outputs: gross water per palm and zone, zone flow and runtime rounded up to the next whole minute.

The calculator does not determine crop water requirement, irrigation interval, soil-water depletion, Kc, weather forecast or the correct irrigation target. It does not control pumps or valves.

## Decision-support prototype (feature branch)

Open web/decision-support.html. The prototype combines:
- ETc = ET0 × Kc, adjusted with a FAO-56-style root-zone stress coefficient Ks.
- TAW and RAW from explicitly supplied soil-water properties and root depth.
- Daily soil-water depletion accounting with effective rainfall.
- A threshold-based irrigation decision and refill volume.
- Gross irrigation volume and drip runtime using measured emitter specifications.

The prototype accepts daily ET0, Kc and rainfall values manually. Its prefilled rows are illustrative interface data, not field observations. It does not currently fetch live weather, read soil sensors, store farm histories or issue pump commands.

**Model boundary:** a single uniform root-zone bucket. Drip wetting geometry, layered hydraulics, runoff, capillary rise, leaching requirements, salinity stress and spatial variability are not represented. Kc, p, FC, WP, root depth, effective wetted area and system efficiency must be defensibly sourced or measured before operational use.

## Case Study 04

The presentation page is web/case-study-04.html. The case study reconstructs the published Figure 6 date-palm lysimeter soil-moisture curve from Abdelhadi et al. (2020). The water-storage accounting reproduces the published fitted curve. This is a reproducible curve-reconstruction / implementation test, not blind prediction validation or a VariaJarvis field trial. The source paper does not publish its original daily Diviner Excel export. See case-studies/04-date-palm-lysimeter/README.md.

## UX and architecture

- Persian-first responsive experience with English language switch.
- Existing runtime calculator computes locally in the browser.
- Decision-support prototype also computes locally in the browser.
- No external fonts or runtime dependencies in the static web UI.

## Verification

Run:
```bash
node --check web/app.js
node --check web/calculator.js
node --check web/decision-engine.js
node --check web/decision-support.js
node tests/test_calculator.cjs
node tests/test_decision_engine.cjs
node tests/test_case_study_page.cjs
node tests/test_decision_support_ui.cjs
python -m pip install -r requirements-phase8.txt pytest httpx
PYTHONPATH=src python -m pytest -q
```

See docs/11_DECISION_SUPPORT_PROTOTYPE.md for model equations, current validation status and remaining gates.
