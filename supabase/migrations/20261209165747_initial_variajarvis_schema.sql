create table public.farms (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  name text not null check (length(btrim(name)) > 0),
  location_name text,
  latitude double precision check (latitude is null or latitude between -90 and 90),
  longitude double precision check (longitude is null or longitude between -180 and 180),
  crop text,
  cultivar text,
  profile_json jsonb not null default '{}'::jsonb check (jsonb_typeof(profile_json) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  archived_at timestamptz,
  unique (owner_id, id)
);
create index farms_owner_updated_idx on public.farms(owner_id, updated_at desc);

create table public.irrigation_events (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  farm_id uuid not null,
  occurred_at timestamptz not null,
  net_depth_mm double precision check (net_depth_mm is null or net_depth_mm >= 0),
  gross_depth_mm double precision check (gross_depth_mm is null or gross_depth_mm >= 0),
  volume_liters double precision check (volume_liters is null or volume_liters >= 0),
  duration_minutes double precision check (duration_minutes is null or duration_minutes >= 0),
  method text,
  notes text,
  source text not null default 'user',
  created_at timestamptz not null default now(),
  foreign key (owner_id, farm_id) references public.farms(owner_id, id) on delete cascade
);
create index irrigation_events_farm_date_idx on public.irrigation_events(owner_id, farm_id, occurred_at desc);

create table public.soil_observations (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  farm_id uuid not null,
  observed_at timestamptz not null,
  theta_vwc double precision check (theta_vwc is null or theta_vwc between 0 and 1),
  depletion_mm double precision check (depletion_mm is null or depletion_mm >= 0),
  ec_ds_m double precision check (ec_ds_m is null or ec_ds_m >= 0),
  ec_basis text check (ec_basis is null or ec_basis in ('ECw','ECe','unknown')),
  measurement_depth_cm double precision check (measurement_depth_cm is null or measurement_depth_cm > 0),
  sensor_or_method text,
  notes text,
  created_at timestamptz not null default now(),
  foreign key (owner_id, farm_id) references public.farms(owner_id, id) on delete cascade
);
create index soil_observations_farm_date_idx on public.soil_observations(owner_id, farm_id, observed_at desc);

create table public.irrigation_plans (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  farm_id uuid not null,
  created_at timestamptz not null default now(),
  start_date date not null,
  end_date date not null,
  status text not null default 'proposed' check (status in ('proposed','accepted','completed','cancelled','superseded')),
  inputs_json jsonb not null check (jsonb_typeof(inputs_json) = 'object'),
  results_json jsonb not null check (jsonb_typeof(results_json) = 'object'),
  assumptions_json jsonb not null default '{}'::jsonb check (jsonb_typeof(assumptions_json) = 'object'),
  check (end_date >= start_date),
  foreign key (owner_id, farm_id) references public.farms(owner_id, id) on delete cascade
);
create index irrigation_plans_farm_created_idx on public.irrigation_plans(owner_id, farm_id, created_at desc);

create table public.audit_events (
  id bigint generated always as identity primary key,
  owner_id uuid not null references auth.users(id) on delete cascade,
  farm_id uuid,
  event_type text not null,
  entity_id uuid,
  details_json jsonb not null default '{}'::jsonb check (jsonb_typeof(details_json) = 'object'),
  occurred_at timestamptz not null default now()
);
create index audit_events_owner_time_idx on public.audit_events(owner_id, occurred_at desc);

alter table public.farms enable row level security;
alter table public.irrigation_events enable row level security;
alter table public.soil_observations enable row level security;
alter table public.irrigation_plans enable row level security;
alter table public.audit_events enable row level security;

create policy farms_owner_all on public.farms for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);
create policy irrigation_events_owner_all on public.irrigation_events for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);
create policy soil_observations_owner_all on public.soil_observations for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);
create policy irrigation_plans_owner_all on public.irrigation_plans for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);
create policy audit_events_owner_all on public.audit_events for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);

grant select, insert, update, delete on public.farms, public.irrigation_events, public.soil_observations, public.irrigation_plans, public.audit_events to authenticated;
grant usage, select on all sequences in schema public to authenticated;
