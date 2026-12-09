# Deployment notes

## Web preview on Vercel

- Project: `variajarvis-preview`
- Git repository: `mahkzmi/Varia-Jarvis`
- Root directory: `web`
- Framework: static / no framework
- Current branch: `feature/production-integration`
- Current branch preview alias: `https://variajarvis-preview-git-feature-066b96-mahdieh-kazemis-projects.vercel.app`
- Stable project domain: `https://variajarvis-preview.vercel.app`
- SSO and password protection are disabled for this public preview.

The static preview has response security headers in `web/vercel.json`. It does not host the Python API.

## Backend on Render

- Service: `variajarvis-api`
- Region: Frankfurt
- URL: `https://variajarvis-api.onrender.com`
- Branch: `feature/production-integration`
- Runtime: FastAPI / Uvicorn

The hosted `/health` endpoint has been manually checked and returned `status=ok`, database `ok=true`, integrity `ok`, and engine `postgresql`. The service is configured to fail closed when `VARIAJARVIS_REQUIRE_POSTGRES=true` and `DATABASE_URL` is missing.

## Supabase project

A dedicated Supabase project is provisioned for VariaJarvis:

- Project ref: `vnqcvabaygrtneclayzo`
- Region: Frankfurt (`eu-central-1`)
- PostgreSQL: 17
- Status: `ACTIVE_HEALTHY`
- API URL: `https://vnqcvabaygrtneclayzo.supabase.co`

The initial PostgreSQL schema is applied and tracked by Supabase migration `20261209165747_initial_variajarvis_schema`. Its source-controlled SQL is `supabase/migrations/20261209165747_initial_variajarvis_schema.sql`.

Tables:
- `farms`
- `irrigation_events`
- `soil_observations`
- `irrigation_plans`
- `audit_events`

All five tables have RLS enabled and owner-scoped policies based on `auth.uid() = owner_id`. Each policy applies the same ownership predicate in both `USING` and `WITH CHECK`. Foreign keys enforce ownership-consistent farm relationships. The schema preserves typed `ec_basis` values. Direct table privileges are revoked from both `anon` and `authenticated` on all five tables; end-user data access goes through the authenticated FastAPI API only. RLS owner policies remain enabled as defence in depth, and the backend database role is the only application data-access path. Current Supabase security and health advisors report no lints.

The browser uses only the Supabase publishable key. Never expose a Supabase secret/service-role key to the browser or store credentials in Git.

## Backend environment variables

The Render service has these server-side environment variable names configured:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Private Supabase PostgreSQL connection URI; never expose to the browser |
| `SUPABASE_URL` | Supabase project URL for JWKS-based token validation |
| `VARIAJARVIS_REQUIRE_POSTGRES` | Fail closed if hosted API has no PostgreSQL URL |
| `VARIAJARVIS_CORS_ORIGINS` | Exact comma-separated allowlist of stable and branch preview origins |
| `PYTHONPATH` | Python source package path |

The JWT resolver validates token signature, issuer, audience (`authenticated`), expiry and required claims. The authenticated Supabase user UUID (`sub`) becomes the owner scope. For modern asymmetric signing, the resolver reads the project's JWKS endpoint. Only legacy HS256 projects require `SUPABASE_JWT_SECRET`.

## PostgreSQL application adapter

The API selects `PostgresDatabase` when `DATABASE_URL` is configured and retains SQLite for local development/tests. The adapter uses psycopg 3, TLS, per-unit-of-work transactions, PostgreSQL UUID adaptation and JSONB casts. The repository scopes operations by the authenticated owner UUID.

## Remaining hosted integration gates

1. Configure Supabase Auth Site URL and Redirect URLs to include the active Vercel preview origin.
2. Verify live sign-up, email confirmation, sign-in, refresh and logout against the hosted project.
3. Run authenticated PostgreSQL create/read/update tests and prove tenant isolation with two independent users.
4. Add and test backup/restore, retention and failure recovery.
5. Complete browser E2E, accessibility, rate limiting, monitoring and alerting.
6. Validate the Bam Mazafati agronomy scenario against measured soil, weather and drip-system data before supervised field advisory.

## Current release boundary

The feature branch preview now includes an email/password authentication interface and an API connection. It is not yet a production-ready irrigation service: the complete authenticated user journey, tenant-isolation tests, browser E2E and scientific validation have not passed. Dashboard reference values are synthetic. Do not use them to operate irrigation equipment or present unvalidated water-saving claims.
