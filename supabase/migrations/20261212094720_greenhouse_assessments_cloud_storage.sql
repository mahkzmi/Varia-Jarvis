create table if not exists public.greenhouse_assessments (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  farm_name text not null check (length(btrim(farm_name)) between 1 and 120),
  location text not null,
  crop text not null,
  period_label text,
  area_m2 numeric not null check (area_m2 > 0),
  crop_days integer not null check (crop_days > 0),
  marketable_yield_kg numeric not null check (marketable_yield_kg > 0),
  inputs_json jsonb not null check (jsonb_typeof(inputs_json) = 'object'),
  calculation_version text not null default 'kerman-cucumber-energy-v1',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists greenhouse_assessments_owner_created_idx
  on public.greenhouse_assessments(owner_id, created_at desc);
alter table public.greenhouse_assessments enable row level security;
drop policy if exists greenhouse_assessments_owner_all on public.greenhouse_assessments;
create policy greenhouse_assessments_owner_all
  on public.greenhouse_assessments for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.greenhouse_assessments to authenticated;