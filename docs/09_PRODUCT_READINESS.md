# VariaJarvis — Product and launch readiness

## Product definition

VariaJarvis is an irrigation decision-support product for growers in arid and semi-arid regions. It should help a grower answer three practical questions:

1. What is the current water status of the crop root zone?
2. Has depletion reached the justified irrigation threshold?
3. Given the field area and actual irrigation-system parameters, what net and gross application scenario should be reviewed?

The first validation scenario is mature Mazafati date palms in Bam, Kerman, under drip irrigation. The product should remain extensible to other crops and regions.

## Implemented in this branch

| Area | Current capability | Boundary |
|---|---|---|
| Agronomy calculations | ET₀, ETc, TAW, RAW, daily root-zone balance, drip volume/runtime utilities | Deterministic models; input quality controls output quality |
| Weather | NASA POWER daily point adapter; elevation-corrected pressure path | Historical daily gridded data, not a farm sensor or forecast |
| Planning | Multi-day bucket-model irrigation scenarios with rainfall/ETc inputs and assumptions | No spatial drip wetting geometry, crop stress model or hardware actuation |
| Farm records | Owner-scoped farm profile, validated scientific inputs, structured EC basis, soil observations, irrigation events and saved plans | Hosted PostgreSQL; SQLite for local development/tests; chat transcript is not durable |
| API | FastAPI routes, Pydantic contracts, Supabase HS256/JWKS JWT verification, exact CORS allowlist, security headers and OpenAPI | Hosted API and database connection are deployed; authenticated CRUD and tenant isolation still require live tests |
| Web experience | Responsive Persian RTL / English LTR UI, email/password Supabase Auth, session refresh/logout, farm profile, observations, planning and educational helper | Dashboard reference metrics remain synthetic; Auth redirect configuration and live user journey still need verification |
| CI | Python regression suite and JavaScript syntax check | Does not replace browser E2E, security, load or field validation |

## Release gates — do not skip

### 1. Identity and account security
- Add the Vercel preview origin to Supabase Auth Site URL / Redirect URLs.
- Verify live email sign-up, confirmation callback, sign-in, token refresh and sign-out.
- Verify tenant isolation on every read/write path using at least two independent test accounts.
- Add rate limiting, request-size limits, monitoring and abuse detection; review security headers and exact CORS allowlist.
- Never accept a client-supplied owner ID as authorization.

### 2. Durable data layer
- Hosted PostgreSQL is connected and its live health/integrity check has passed.
- Complete authenticated create/read/update tests for farms, soil observations, irrigation events and irrigation plans.
- Add and test automated backups, restore drills, retention policy and audit-log access controls.
- Persist chat/session state only if conversational continuity is part of the product promise.

### 3. Scientific validation — Bam Mazafati scenario
- Collect measured soil FC/WP by depth and characterize soil texture and salinity.
- Determine effective root depth and depletion fraction p for the relevant growth stage.
- Establish Kc source and local transferability; do not present generic Kc as Bam-validated.
- Verify NASA POWER variables, elevation/pressure, ET₀ outputs and missing-data behavior against an independent reference dataset or station observations.
- Validate the water balance against measured soil moisture and irrigation events.
- Characterize drip emitter discharge, number/spacing, wetted fraction, application efficiency, pressure variation and irrigation zones.
- Compare modelled schedules with an agronomist-reviewed field protocol before farmer-facing operational claims.

### 4. Farmer UX and product quality
- Complete browser-based E2E tests for onboarding, farm selection, profile editing, observation entry, plan creation and error recovery.
- Test Persian RTL and English LTR at phone, tablet and desktop breakpoints.
- Test keyboard navigation, screen-reader labels, focus management, contrast and reduced motion.
- Replace synthetic dashboard values with source-labelled live data only after API integration.
- Add clear empty, loading, offline, stale-data and permission-denied states.
- Provide exportable records and understandable explanations of each model output.

### 5. Pilot and commercial readiness
- Run a supervised pilot on a real Bam farm with grower consent and agronomist oversight.
- Log input provenance, model outputs, actual irrigation, soil response and deviations.
- Define success metrics (water applied, root-zone depletion, crop stress indicators, usability, recommendation overrides).
- Publish a clear limitations statement, support channel, privacy policy and terms before a public pilot.

## Current go/no-go

**No-go for unsupervised commercial irrigation recommendations today.** The infrastructure and account interface are deployed, but authenticated production data flows, two-account isolation, scientific calibration, browser E2E and a real supervised field pilot remain open. A controlled demonstration or supervised research pilot can be prepared after these gates are addressed.
