#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
set -a
. ./.env
set +a
mkdir -p evidence/raw
python3 tests/concurrency.py > evidence/raw/concurrency.json
cat evidence/raw/concurrency.json
JOB="$(python3 -c 'import json; print(json.load(open("evidence/raw/concurrency.json"))["job_id"])')"
# Deliver a duplicate broker message for the same completed synthetic job.
docker compose exec -T worker python -c 'import sys;from studio.worker import celery;celery.send_task("studio.generate",args=[sys.argv[1]],queue="video")' "$JOB"
sleep 4
docker compose exec -T db psql -U postgres -d studio -v ON_ERROR_STOP=1 -v job="$JOB" <<'SQL'
SELECT j.state,j.attempts,count(l.job_id) AS success_ledger_rows
FROM jobs j LEFT JOIN credit_ledger l ON j.id=l.job_id
WHERE j.id=:'job'::uuid GROUP BY j.state,j.attempts;
SQL
