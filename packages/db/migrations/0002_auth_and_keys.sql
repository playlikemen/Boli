-- 0002: auth schema for Better Auth (owned by boli_web), key revocation grant, user->org lookup.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'boli_web') THEN
    CREATE ROLE boli_web LOGIN NOBYPASSRLS;  -- password set by infra/scripts/deploy.sh
  END IF;
END $$;
CREATE SCHEMA IF NOT EXISTS auth AUTHORIZATION boli_web;

-- control-api (as boli_app) revokes keys and mirrors identity
GRANT UPDATE (revoked_at) ON api_keys TO boli_app;
GRANT UPDATE (email_verified, name) ON users TO boli_app;

-- Resolve a user's org before app.current_org is known (memberships is RLS-protected).
CREATE OR REPLACE FUNCTION user_org(p_user TEXT) RETURNS TABLE (org_id TEXT, role TEXT)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT m.org_id, m.role FROM memberships m WHERE m.user_id = p_user
  ORDER BY (m.role = 'owner') DESC LIMIT 1
$$;
REVOKE ALL ON FUNCTION user_org(TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION user_org(TEXT) TO boli_app;

-- ASR model needs a capability-appropriate multiplier; usage reads by model
CREATE INDEX IF NOT EXISTS usage_events_model_time ON usage_events (model_id, created_at DESC);
