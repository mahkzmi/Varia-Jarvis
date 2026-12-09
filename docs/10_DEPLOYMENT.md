# Deployment notes

## Web preview on Vercel

- Project: `variajarvis-preview`
- Git repository: `mahkzmi/Varia-Jarvis`
- Root directory: `web`
- Framework: static / no framework
- Branch: `feat/market-ready-mvp`
- Deployment target: preview
- The production alias is `https://variajarvis-preview.vercel.app`.
- SSO and password protection are disabled for this public preview.

The static preview has response security headers in `web/vercel.json`. It does not host the Python API.

## Supabase project

A dedicated Supabase project has been provisioned for VariaJarvis:

- Project ref: `vnqcvabaygrtneclayzo`
- Region: Frankfurt (`eu-central-1`)
- PostgreSQL: 17
- Project status at provisioning: `ACTIVE_HEALTHY`
- API URL: `https://vnqcvabaygrtneclayzo.supabase.co`

The initial PostgreSQL schema is applied and tracked by Supabase migration `20261209165747_initial_variajarvis_schema`. Its source-controlled SQL is `supabase/migrations/20261209165747_initial_variajarvis_schema.sql`.

Tables:
- `farms`
- `irrigation_events`
- `soil_observations`
- `irrigation_plans`
- `audit_events`

All five tables have RLS enabled and owner-scoped policies based on `auth.uid() = owner_id`. Foreign keys enforce ownership-consistent farm relationships. The schema preserves typed `ec_basis` values.

A publishable key exists for browser-side Supabase Auth/Data API integration. It is intentionally not committed here. Never expose a Supabase secret/service-role key to the browser or store credentials in Git.

## Backend environment variables

Configure these in the backend host's secret/environment settings, never in Git:

| Variable | Required | Purpose |
|---|---:|---|
| `SUPABASE_URL` | Yes for Supabase auth | Supabase project URL; enables JWT validation using the project's JWKS endpoint |
| `SUPABASE_JWT_SECRET` | Only for legacy HS256 | Legacy symmetric JWT secret; do not set when using modern asymmetric signing unless required by the project |
| `VARIAJARVIS_CORS_ORIGINS` | Yes for cross-origin web/API | Comma-separated exact frontend origins, e.g. the Vercel preview origin and later the production domain |
| `VARIAJARVIS_DB_PATH` | Local SQLite only | Local database file path |
| `DATABASE_URL` | Yes in hosted API | Supabase PostgreSQL connection URI (backend secret only); use SSL and never expose it to the browser |

The JWT resolver validates the token's signature, issuer, audience (`authenticated`), expiry and required claims. The authenticated Supabase user UUID (`sub`) becomes the owner scope.

## PostgreSQL application adapter

The API now selects `PostgresDatabase` when `DATABASE_URL` is configured and retains SQLite for local development/tests. The adapter uses psycopg 3, TLS, per-unit-of-work transactions, PostgreSQL UUID adaptation, JSONB casts, and the provisioned schema. The repository continues to scope every operation by the authenticated owner UUID. The hosted API is not deploy-ready until the private `DATABASE_URL` has been entered in the backend host's secret manager and the live PostgreSQL integration tests pass.

Remaining hosted integration gates:
1. Deploy the Python API to a backend host in Frankfurt and set `DATABASE_URL`, `SUPABASE_URL`, and exact `VARIAJARVIS_CORS_ORIGINS` as server-side environment variables.
2. Add end-to-end signup, login, refresh and logout to the web application; use only the publishable key in the browser.
3. Migrate real SQLite records only if/when real user data exists; never migrate demo data.
4. Test tenant isolation, concurrent writes, backup/restore and failure recovery.
5. Configure rate limits, monitoring, alerts and Supabase Auth email settings.

## Current release boundary

The Vercel preview is a static product demonstration. It is not connected to a production API or a production identity provider. Default dashboard values are synthetic. Do not expose it as a live irrigation service or merge this draft PR to `main` until the PostgreSQL adapter, identity, security, scientific validation and supervised field-pilot release gates are satisfied.
