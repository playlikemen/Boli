-- 0001_init: core tenancy, keys, ledger, usage, models, voices, provenance, audit.
-- Mirrors docs/PRD.md section 11. Applied by postgres init on first boot.
-- TODO(open-question): move to Alembic revisions with downgrade (PRD section 18) once Python toolchain lands in CI.
CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE organizations (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, slug CITEXT UNIQUE NOT NULL,
  plan TEXT NOT NULL DEFAULT 'free', country TEXT,
  data_region TEXT NOT NULL DEFAULT 'global', status TEXT NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id TEXT PRIMARY KEY, email CITEXT UNIQUE NOT NULL,
  email_verified BOOLEAN NOT NULL DEFAULT false, name TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE memberships (
  org_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role TEXT NOT NULL, PRIMARY KEY (org_id, user_id)
);

CREATE TABLE api_keys (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  name TEXT NOT NULL, key_hash BYTEA NOT NULL, key_prefix TEXT NOT NULL,
  environment TEXT NOT NULL DEFAULT 'live', scopes TEXT[] NOT NULL DEFAULT '{}',
  last_used_at TIMESTAMPTZ, revoked_at TIMESTAMPTZ,
  created_by TEXT REFERENCES users(id), created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX api_keys_hash_uq ON api_keys (key_hash);
CREATE INDEX api_keys_org_active ON api_keys (org_id) WHERE revoked_at IS NULL;

CREATE TABLE credit_entries (
  id BIGSERIAL PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES organizations(id),
  kind TEXT NOT NULL CHECK (kind IN ('grant','purchase','reserve','commit','release','refund','expire','adjust')),
  amount BIGINT NOT NULL CHECK (amount >= 0),
  reservation_id TEXT, usage_event_id TEXT, payment_id TEXT,
  expires_at TIMESTAMPTZ, note TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX credit_entries_org_time ON credit_entries (org_id, created_at DESC);
CREATE UNIQUE INDEX credit_entries_resv_kind_uq ON credit_entries (reservation_id, kind) WHERE reservation_id IS NOT NULL;
CREATE UNIQUE INDEX credit_entries_payment_uq ON credit_entries (payment_id) WHERE payment_id IS NOT NULL AND kind = 'purchase';

CREATE TABLE usage_events (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES organizations(id),
  api_key_id TEXT REFERENCES api_keys(id), idempotency_key TEXT,
  capability TEXT NOT NULL, model_id TEXT NOT NULL, model_version TEXT NOT NULL,
  voice_id TEXT, characters INTEGER NOT NULL DEFAULT 0,
  audio_seconds NUMERIC(10,3) NOT NULL DEFAULT 0, compute_ms INTEGER,
  credits_charged BIGINT NOT NULL, gpu_class TEXT, worker_region TEXT,
  request_id TEXT NOT NULL, provenance_id TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX usage_events_idem_uq ON usage_events (org_id, idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX usage_events_org_time ON usage_events (org_id, created_at DESC);

CREATE TABLE models (
  id TEXT PRIMARY KEY, version TEXT NOT NULL, capability TEXT NOT NULL,
  engine TEXT NOT NULL, endpoint_url TEXT NOT NULL, gpu_class TEXT NOT NULL,
  languages TEXT[] NOT NULL,
  supports_cloning BOOLEAN NOT NULL DEFAULT false,
  supports_streaming BOOLEAN NOT NULL DEFAULT false,
  credit_multiplier NUMERIC(6,3) NOT NULL DEFAULT 1.0,
  weights_license TEXT NOT NULL CHECK (weights_license IN ('Apache-2.0','MIT')),  -- R17
  license_audited_at DATE NOT NULL,
  min_plan TEXT NOT NULL DEFAULT 'free', status TEXT NOT NULL DEFAULT 'ga',
  sunset_at TIMESTAMPTZ
);

CREATE TABLE voices (
  id TEXT PRIMARY KEY,
  org_id TEXT REFERENCES organizations(id) ON DELETE CASCADE,
  name TEXT NOT NULL, kind TEXT NOT NULL, engine TEXT NOT NULL,
  languages TEXT[] NOT NULL, embedding_uri TEXT,
  is_real_person BOOLEAN NOT NULL DEFAULT false,
  visibility TEXT NOT NULL DEFAULT 'private',
  status TEXT NOT NULL DEFAULT 'pending_review',
  revoked_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE voice_consents (
  id TEXT PRIMARY KEY,
  voice_id TEXT NOT NULL REFERENCES voices(id) ON DELETE CASCADE,
  subject_name TEXT NOT NULL, subject_email TEXT,
  subject_is_requester BOOLEAN NOT NULL, consent_type TEXT NOT NULL,
  artifact_uri TEXT NOT NULL, artifact_sha256 BYTEA NOT NULL,
  scope TEXT NOT NULL, territory TEXT, expires_at TIMESTAMPTZ,
  verified_by TEXT REFERENCES users(id), verified_at TIMESTAMPTZ,
  revoked_at TIMESTAMPTZ, revocation_reason TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX voice_consents_active ON voice_consents (voice_id) WHERE revoked_at IS NULL;

-- R10: a cloned voice cannot become 'ready' without verified, unrevoked consent
CREATE FUNCTION enforce_voice_consent() RETURNS trigger AS $$
BEGIN
  IF NEW.kind = 'cloned' AND NEW.status = 'ready' AND NOT EXISTS (
       SELECT 1 FROM voice_consents c
       WHERE c.voice_id = NEW.id AND c.revoked_at IS NULL AND c.verified_at IS NOT NULL
         AND (c.expires_at IS NULL OR c.expires_at > now())) THEN
    RAISE EXCEPTION 'cloned voice % cannot be ready without verified consent', NEW.id;
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;
CREATE TRIGGER voices_consent_gate BEFORE INSERT OR UPDATE ON voices
  FOR EACH ROW EXECUTE FUNCTION enforce_voice_consent();

CREATE TABLE provenance_records (
  id TEXT PRIMARY KEY, org_id TEXT NOT NULL, asset_id TEXT,
  model_id TEXT NOT NULL, model_version TEXT NOT NULL, voice_id TEXT,
  consent_id TEXT REFERENCES voice_consents(id),
  disclosure TEXT NOT NULL CHECK (disclosure IN ('metadata','audible','both')),
  watermarked BOOLEAN NOT NULL DEFAULT false, manifest_uri TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_log (
  id BIGSERIAL PRIMARY KEY, org_id TEXT, actor_type TEXT NOT NULL, actor_id TEXT,
  action TEXT NOT NULL, target TEXT, ip INET,
  metadata JSONB NOT NULL DEFAULT '{}', created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX audit_log_org_time ON audit_log (org_id, created_at DESC);

-- Balance (PRD 11.2). Never stored in a column (R5).
CREATE FUNCTION credit_available(p_org TEXT) RETURNS BIGINT LANGUAGE sql STABLE AS $$
  SELECT
    COALESCE(SUM(amount) FILTER (WHERE kind IN ('grant','purchase','refund','adjust')
                                 AND (expires_at IS NULL OR expires_at > now())), 0)
  - COALESCE(SUM(amount) FILTER (WHERE kind = 'commit'), 0)
  - COALESCE(SUM(r.amount) FILTER (WHERE r.kind = 'reserve' AND NOT EXISTS (
        SELECT 1 FROM credit_entries x
        WHERE x.reservation_id = r.reservation_id AND x.kind IN ('commit','release'))), 0)
  FROM credit_entries r WHERE r.org_id = p_org
$$;

-- ---------- roles + RLS (PRD 11.1) ----------
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'boli_app') THEN
    CREATE ROLE boli_app LOGIN NOBYPASSRLS PASSWORD 'boli_app';  -- overridden by infra/scripts/roles.sh in prod
  END IF;
END $$;
GRANT USAGE ON SCHEMA public TO boli_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO boli_app;
GRANT UPDATE (last_used_at) ON api_keys TO boli_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO boli_app;

DO $$ DECLARE t TEXT; BEGIN
  FOREACH t IN ARRAY ARRAY['credit_entries','usage_events','voices','provenance_records','memberships'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
  END LOOP;
END $$;
CREATE POLICY tenant_isolation ON credit_entries USING (org_id = current_setting('app.current_org', true)) WITH CHECK (org_id = current_setting('app.current_org', true));
CREATE POLICY tenant_isolation ON usage_events   USING (org_id = current_setting('app.current_org', true)) WITH CHECK (org_id = current_setting('app.current_org', true));
CREATE POLICY tenant_isolation ON provenance_records USING (org_id = current_setting('app.current_org', true)) WITH CHECK (org_id = current_setting('app.current_org', true));
CREATE POLICY tenant_isolation ON memberships    USING (org_id = current_setting('app.current_org', true));
-- presets (org_id NULL) are visible to every tenant
CREATE POLICY tenant_isolation ON voices USING (org_id IS NULL OR org_id = current_setting('app.current_org', true)) WITH CHECK (org_id = current_setting('app.current_org', true));
-- api_keys: the gateway must resolve a key before it knows the org, so lookup is by hash only.
-- TODO(open-question): move key resolution behind a SECURITY DEFINER function and enable RLS here.
