grant all privileges on table
  public.farms,
  public.irrigation_events,
  public.soil_observations,
  public.irrigation_plans,
  public.audit_events
to service_role;

grant usage, select on all sequences in schema public to service_role;
