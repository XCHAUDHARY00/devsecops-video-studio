CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE ROLE studio_api LOGIN PASSWORD :'api_password';
CREATE ROLE studio_worker LOGIN PASSWORD :'worker_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE TABLE accounts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  username text UNIQUE NOT NULL,
  password_hash text NOT NULL,
  role text NOT NULL CHECK (role IN ('user','admin'))
);
CREATE TABLE wallets (
  user_id uuid PRIMARY KEY REFERENCES accounts(id),
  credits integer NOT NULL CHECK (credits >= 0),
  reserved integer NOT NULL DEFAULT 0 CHECK (reserved >= 0 AND reserved <= credits)
);
CREATE TABLE jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES accounts(id),
  idempotency_key text NOT NULL,
  product text NOT NULL,
  simulate_failure boolean NOT NULL DEFAULT false,
  state text NOT NULL CHECK(state IN ('queued','running','succeeded','failed')) DEFAULT 'queued',
  attempts integer NOT NULL DEFAULT 0,
  run_token uuid,
  cost integer NOT NULL DEFAULT 1 CHECK (cost = 1),
  result text,
  error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(user_id,idempotency_key)
);
CREATE INDEX jobs_state_updated ON jobs(state,updated_at);
CREATE TABLE credit_ledger (
  job_id uuid PRIMARY KEY REFERENCES jobs(id),
  user_id uuid NOT NULL REFERENCES accounts(id),
  amount integer NOT NULL CHECK(amount=1),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE queue_outbox (
  job_id uuid PRIMARY KEY REFERENCES jobs(id),
  published_at timestamptz,
  attempts integer NOT NULL DEFAULT 0
);
INSERT INTO accounts(username,password_hash,role)
SELECT username, crypt(:'demo_password',gen_salt('bf',10)), role
FROM (VALUES ('alice','user'),('bob','user'),('load','user'),('operator','admin')) a(username,role);
INSERT INTO wallets(user_id,credits) SELECT id,CASE WHEN username='load' THEN 600 ELSE 10 END FROM accounts;
ALTER TABLE wallets ENABLE ROW LEVEL SECURITY;
ALTER TABLE wallets FORCE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs FORCE ROW LEVEL SECURITY;
ALTER TABLE credit_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE credit_ledger FORCE ROW LEVEL SECURITY;
CREATE POLICY api_wallets ON wallets TO studio_api USING(user_id = nullif(current_setting('app.user_id',true),'')::uuid) WITH CHECK(user_id = nullif(current_setting('app.user_id',true),'')::uuid);
CREATE POLICY api_jobs ON jobs TO studio_api USING(user_id = nullif(current_setting('app.user_id',true),'')::uuid) WITH CHECK(user_id = nullif(current_setting('app.user_id',true),'')::uuid);
CREATE POLICY api_ledger ON credit_ledger FOR SELECT TO studio_api USING(user_id = nullif(current_setting('app.user_id',true),'')::uuid);
CREATE POLICY worker_wallets ON wallets TO studio_worker USING(true) WITH CHECK(true);
CREATE POLICY worker_jobs ON jobs TO studio_worker USING(true) WITH CHECK(true);
CREATE POLICY worker_ledger ON credit_ledger TO studio_worker USING(true) WITH CHECK(true);
CREATE FUNCTION authenticate(p_user text,p_password text)
RETURNS TABLE(id uuid,role text) LANGUAGE sql STABLE SECURITY DEFINER SET search_path=public,pg_temp AS $$
SELECT a.id,a.role FROM accounts a WHERE a.username=p_user AND a.password_hash=crypt(p_password,a.password_hash)
$$;
REVOKE ALL ON FUNCTION authenticate(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION authenticate(text,text) TO studio_api;
GRANT SELECT ON wallets TO studio_api;
GRANT UPDATE (reserved) ON wallets TO studio_api;
GRANT SELECT,UPDATE ON wallets TO studio_worker;
GRANT SELECT,INSERT ON jobs TO studio_api;
GRANT SELECT,UPDATE ON jobs TO studio_worker;
GRANT SELECT ON credit_ledger TO studio_api,studio_worker;
GRANT INSERT ON credit_ledger TO studio_worker;
GRANT INSERT ON queue_outbox TO studio_api;
GRANT SELECT,UPDATE ON queue_outbox TO studio_worker;
GRANT USAGE ON SCHEMA public TO studio_api,studio_worker;

CREATE FUNCTION job_summary()
RETURNS TABLE(state text,total bigint) LANGUAGE sql STABLE SECURITY DEFINER SET search_path=public,pg_temp AS $$
 SELECT j.state,count(*) FROM jobs j GROUP BY j.state
$$;
REVOKE ALL ON FUNCTION job_summary() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION job_summary() TO studio_api;
