# VariaJarvis v1 — Drip Runtime Calculator

A Persian-first, bilingual static micro-tool that calculates drip irrigation runtime for one irrigation zone.

## Inputs
- Net water target per palm (L/palm), supplied by the grower's existing irrigation plan or agronomist.
- Emitters per palm.
- Measured emitter flow (L/h).
- Application efficiency (%).
- Palms operating simultaneously in the zone.

## Outputs
- Gross water volume per palm.
- Total net and gross zone volumes.
- Total zone flow.
- Zone runtime, rounded up to the next whole minute.
- Copyable and printable calculation summary.

## Local verification
```bash
node --check app.js
node --check calculator.js
node ../tests/test_calculator.cjs
```

No account, API, database, external font, analytics, tracking or browser storage is required. Inputs stay in page memory.

This tool does not determine the correct irrigation target or irrigation timing. Use the net target from an existing irrigation plan or qualified agronomist.
