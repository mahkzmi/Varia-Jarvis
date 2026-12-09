# VariaJarvis

VariaJarvis is a focused irrigation micro-tool by Varia Studio.

## First customer problem

**Calculate drip irrigation runtime for an irrigation zone from a pre-determined net water target and measured emitter specifications.**

The user enters:
- Net target water volume per palm (litres).
- Number of emitters per palm.
- Measured emitter discharge (litres/hour).
- Application efficiency (percent).
- Number of palms irrigated simultaneously in the zone.

The tool calculates gross water per palm, net and gross zone volumes, total zone flow and runtime. Runtime is rounded up to the next whole minute.

## Explicit product boundary

VariaJarvis v1 does **not** determine the crop water requirement, irrigation interval, soil-water depletion, Kc, weather forecast or the correct irrigation target. The target must come from the grower's existing irrigation plan or a qualified agronomist. It does not control pumps or valves.

The calculation assumes that the entered emitter discharge is representative and that all emitters in the selected zone operate simultaneously. Different irrigation zones or materially different emitter setups should be calculated separately.

## UX and architecture

- Single-page, Persian-first responsive experience with English language switch.
- No account, external API, analytics, tracking, server submission or browser storage.
- All calculations run locally in the browser.
- No external fonts or runtime dependencies.
- Result can be copied or printed.

## Calculation

Let:
- (V_n) = net target water per palm (L/palm)
- (E_a) = application efficiency as a fraction
- (N_e) = emitters per palm
- (q_e) = measured flow per emitter (L/h)
- (N_p) = palms in the irrigation zone

Then:
- Gross volume per palm = (V_n / E_a)
- Flow per palm = (N_e \times q_e)
- Runtime (h) = gross volume per palm / flow per palm
- Total net zone volume = (V_n \times N_p)
- Total gross zone volume = gross volume per palm \(\times N_p\)

The final displayed runtime is rounded up to the next whole minute so the rounded duration does not undercut the calculated target.

## Verification

Run:
```bash
node --check web/app.js
node --check web/calculator.js
node tests/test_calculator.cjs
python -m pip install -r requirements-phase8.txt pytest httpx
PYTHONPATH=src python -m pytest -q
```

The Python API and database remain in the repository as a separate engineering foundation, but the v1 customer-facing calculator does not depend on them.
