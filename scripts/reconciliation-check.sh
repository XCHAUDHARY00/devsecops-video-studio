#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Inject two clearly fictional, isolated synthetic fixtures to exercise time thresholds
# without waiting 30 wall-clock minutes. Never use on a production DB.
case "$(docker compose ps -q db)" in "") echo "Demo database unavailable";exit 1;; esac
KEY="$(python3 -c 'import uuid;print(uuid.uuid4().hex)')"
docker compose exec -T db psql -U postgres -d studio -v ON_ERROR_STOP=1 -v key="$KEY" <<'SQL'
BEGIN;
SELECT id AS uid FROM accounts WHERE username='bob' \gset
UPDATE wallets SET reserved=reserved+2 WHERE user_id=:'uid'::uuid AND credits-reserved>=2;
INSERT INTO jobs(user_id,idempotency_key,product,state,attempts,run_token,created_at,updated_at)
VALUES (:'uid'::uuid,:'key'||'-stale','Fictional stale run','running',1,gen_random_uuid(),now()-interval '5 minutes',now()-interval '4 minutes'),
(:'uid'::uuid,:'key'||'-expired','Fictional abandoned queue','queued',0,NULL,now()-interval '31 minutes',now())
RETURNING id;
INSERT INTO queue_outbox(job_id,published_at) SELECT id,now() FROM jobs WHERE idempotency_key IN (:'key'||'-stale',:'key'||'-expired');
COMMIT;
SQL
for i in $(seq 1 60); do
  complete="$(docker compose exec -T db psql -U postgres -d studio -Atc "select count(*) from jobs where idempotency_key in ('${KEY}-stale','${KEY}-expired') and state in ('succeeded','failed')")"
  [ "$complete" = 2 ] && break
  sleep 5
done
[ "$complete" = 2 ] || { echo "Reconciliation fixtures not terminal";exit 1; }
docker compose exec -T db psql -U postgres -d studio -v ON_ERROR_STOP=1 -v key="$KEY" <<'SQL'
SELECT j.product,j.state,j.attempts,j.error_code,count(l.job_id) AS ledger_rows FROM jobs j LEFT JOIN credit_ledger l ON l.job_id=j.id
WHERE j.idempotency_key IN (:'key'||'-stale',:'key'||'-expired') GROUP BY j.product,j.state,j.attempts,j.error_code ORDER BY j.product;
SELECT credits,reserved FROM wallets WHERE user_id=(SELECT id FROM accounts WHERE username='bob');
SQL
