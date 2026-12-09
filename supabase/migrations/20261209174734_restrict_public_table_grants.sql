REVOKE ALL PRIVILEGES ON TABLE
  public.farms,
  public.irrigation_events,
  public.soil_observations,
  public.irrigation_plans,
  public.audit_events
FROM anon;

REVOKE TRUNCATE, REFERENCES, TRIGGER ON TABLE
  public.farms,
  public.irrigation_events,
  public.soil_observations,
  public.irrigation_plans
FROM authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
  public.farms,
  public.irrigation_events,
  public.soil_observations,
  public.irrigation_plans
TO authenticated;

REVOKE ALL PRIVILEGES ON TABLE public.audit_events FROM authenticated;
REVOKE ALL PRIVILEGES ON SEQUENCE public.audit_events_id_seq FROM anon, authenticated;
