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

## Backend environment variables

Configure these in the backend host's secret/environment settings, never in Git:

| Variable | Required | Purpose |
|---|---:|---|
| `SUPABASE_URL` | Yes for Supabase auth | Supabase project URL; enables JWT validation using the project's JWKS endpoint |
| `SUPABASE_JWT_SECRET` | Only for legacy HS256 | Legacy symmetric JWT secret; do not set when using modern asymmetric signing unless required by the project |
| `VARIAJARVIS_CORS_ORIGINS` | Yes for cross-origin web/API | Comma-separated exact frontend origins, e.g. the Vercel preview origin and later the production domain |
| `VARIAJARVIS_DB_PATH` | Local SQLite only | Local database file path |

The JWT resolver validates the token's signature, issuer, audience (`authenticated`), expiry and required claims. The authenticated Supabase user UUID (`sub`) becomes the owner scope.

## Production API database

The current repository adapter is SQLite-specific. Do not deploy it as a multi-instance service or rely on ephemeral serverless storage. Before a production API deployment:
1. Provision a managed PostgreSQL database.
2. Implement and test a PostgreSQL repository/transaction adapter and versioned migrations.
3. Migrate audit, farm, soil-observation, irrigation-event and plan tables.
4. Test tenant isolation and backup/restore.
5. Configure the API's exact CORS allowlist and Supabase project settings.

## Current release boundary

The Vercel preview is a static product demonstration. It is not connected to a production API or a production identity provider. Default dashboard values are synthetic. Do not expose it as a live irrigation service or merge this draft PR to `main` until the scientific, identity, persistence, security and field-pilot release gates are satisfied.
