# VariaJarvis Greenhouse Intelligence

Persian-first product for measured energy, water, production and variable-cost accounting for commercial cucumber greenhouse crop cycles, initially scoped to Kerman.

## Production behavior
- Email/password account creation and sign-in via Supabase Auth.
- Persistent records in Supabase Postgres; no browser-local-only storage.
- Row-level security isolates each user's greenhouse assessments.
- Users can create, view, export and delete their own records.
- Demo scenario is synthetic and clearly labelled; it is never stored as a real assessment.
- No service-role key is embedded in the frontend.

## Scientific boundaries
Energy coefficients and descriptive category references are based on the 2024 Kerman cucumber greenhouse study and the separately documented diesel coefficient. The product calculates physical energy accounting metrics; it does not reproduce the study's DEA frontier or assign an individual DEA score. It does not claim certification, carbon footprint, full LCA, agronomic prescriptions or guaranteed savings.

## Deploy
Render static site publishes this directory. No build command is required. Supabase URL and publishable key are configured in `cloud.js`; the database schema and RLS policies are tracked in `supabase/migrations/`.
