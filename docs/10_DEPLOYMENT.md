# Deployment notes

## Web preview on Vercel

- Project: `variajarvis-preview`
- Git repository: `mahkzmi/Varia-Jarvis`
- Root directory: `web`
- Framework: static / no framework
- Branch: `feat/market-ready-mvp`
- Deployment target: preview
- The preview project has Vercel SSO protection enabled; the owner must sign in to Vercel to view the deployment.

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
| `DATABASE_URL` | Pending PostgreSQL adapter | Private PostgreSQL connection URI; do not put it in frontend variables |

The JWT resolver validates the token's signature, issuer, audience (`authenticated`), expiry and required claims. The authenticated Supabase user UUID (`sub`) becomes the owner scope.

## Production API database

The Supabase PostgreSQL database and RLS schema now exist, but the application repository still uses a SQLite-specific adapter. The schema provisioning is not yet a completed application database integration.

Before a production API deployment:
1. Implement and test a PostgreSQL repository/transaction adapter against this schema.
2. Establish a secure backend-only database connection mechanism and store its credential in the backend host's secret manager.
3. Add end-to-end authentication (signup, login, refresh, logout) to the web application and verify the Supabase JWT flow.
4. Migrate existing local SQLite records only if/when real user data exists; do not migrate demo data.
5. Test tenant isolation, concurrent writes, backup/restore and failure recovery.
6. Configure the API's exact CORS allowlist, rate limits, monitoring and Supabase Auth email settings.

## Current release boundary

The Vercel preview is a static product demonstration. It is not connected to a production API or a production identity provider. Default dashboard values are synthetic. Do not expose it as a live irrigation service or merge this draft PR to `main` until the PostgreSQL adapter, identity, security, scientific validation and supervised field-pilot release gates are satisfied.
