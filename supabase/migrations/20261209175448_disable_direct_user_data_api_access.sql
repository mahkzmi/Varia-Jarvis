REVOKE ALL PRIVILEGES ON TABLE
  public.farms,
  public.irrigation_events,
  public.soil_observations,
  public.irrigation_plans,
  public.audit_events
FROM anon, authenticated;

REVOKE ALL PRIVILEGES ON SEQUENCE public.audit_events_id_seq FROM anon, authenticated;
