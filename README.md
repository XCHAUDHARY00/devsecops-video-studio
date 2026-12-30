# Fictional Video Studio — DevSecOps and Product Security

A local, synthetic-data prototype of a credit-metered AI video generation application. It simulates generation with a 30-second worker sleep; **no real video model, billing, production service, customer data or paid cloud resource** is used.

## Architecture

Browser → Nginx (body limits, rate limiting, private-route deny) → FastAPI (session, validation, authorization) → PostgreSQL (jobs, wallets, transaction, row-level security) → transactional outbox → Celery/Redis → worker. Prometheus collects metrics; Grafana visualizes them. An isolated synthetic frontend canary checks the actual browser API-base configuration via the edge.

See [system architecture](docs/system-architecture.svg), [security architecture](docs/security-boundaries.svg), [editable flow](docs/architecture.md), and [visual risk assessment](docs/risk-assessment.svg).

## Start locally

Prerequisites: Docker Desktop/Engine with Docker Compose, Python 3.12+ for local helpers, about 3–4 GB Docker RAM. On Apple Silicon use the native Docker Desktop build.
```sh
python3 scripts/init-env.py
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8088/health
```
Open <http://127.0.0.1:8088>. Sign in as fictional user `alice` using the `DEMO_PASSWORD` in your private local `.env`. `bob`, `load` and `operator` are other synthetic users. Never copy the local password into screenshots, reports, issue comments or GitHub. Grafana: <http://127.0.0.1:3010>, admin, private `GRAFANA_PASSWORD`; Prometheus alerts: <http://127.0.0.1:9097/alerts>. All host mappings are loopback only; no production deployment. Screenshot / postmortem generators are optional Mac test helpers (Chrome + Playwright), not required to run the Compose stack.

Enter a fictional product and Generate. The API returns HTTP 202 and a job ID immediately; the page polls its status. Credits are reserved until success, not deducted at request acceptance. Failed/abandoned jobs release reservations. Same account + idempotency key returns the same job; conflicting payload returns 409. DB row locking serializes wallet changes, RLS scopes reads/writes, and the unique ledger key + transaction prevent duplicate charges.

## Test mode

Only local fixtures; never enable on production. Enable intentional failure simulation:
```sh
TEST_MODE=true docker compose up -d api
sh scripts/run-integration.sh
sh scripts/rls-evidence.sh
# Additional local-only checks (run on fresh fictional state as documented):
sh scripts/concurrency-check.sh
sh scripts/catalog-comparison.sh
```
Use a fresh synthetic stack when comparing runs so prior credit/queue state does not distort results. This command stops only this project and preserves volumes: `docker compose down`. To reset **only** this project's fictional data, explicitly run `docker compose down -v` (destructive for demo state only), then recreate. Do not reset while collecting evidence.

### Load test

Locust runs in a temporary Docker container. Use one-shot 50-user synchronized test; each virtual user performs a single generate request with a five-second client timeout. No external targets.
```sh
BASELINE_SYNC=true TEST_MODE=true docker compose up -d api
sh scripts/load.sh baseline
# Wait for the baseline queue to drain or recreate an isolated synthetic stack.
BASELINE_SYNC=false TEST_MODE=true docker compose up -d api
sh scripts/load.sh async
```
Baseline uses the same worker and durable credits but holds the HTTP response until generation completes. Async returns the queued job immediately. This specifically isolates synchronous response waiting; not a comparison of two different servers. See the [measured test report](docs/test-report.md). Initial comparison used the same dependency build; patched checks are documented separately.

### Monitoring and alerts

Dashboard measures request/error rates, p95 response latency, queued/running jobs, job failure count, queue length, worker and dispatcher heartbeat, authorization denials and throttled requests. The frontend canary rejects any API base other than same-origin /api and checks /api/probe. Its rule evaluates every ten seconds, with a 30-second hold. To test on this local stack only, temporarily change the HTML API_BASE to an invalid localhost address, rebuild API, capture actual firing alert, restore the file and rebuild. Browser still uses same-origin by default; canary does **not** request external destinations.

### Security details

Nginx acts as a local equivalent edge control, not a production managed WAF. The per-account Redis rate limiter protects catalog bulk extraction and job creation; edge applies a bounded per-IP limit, method allowlist and dotfile denies. High-risk catalog callers must respond to a short-lived, single-use, account-bound illustrative proof-of-work challenge without bypassing the hard quota. It is not a production CAPTCHA. IP limits can affect shared NAT users; determined distributed bots need risk-based managed controls. No object storage or Supabase in this demo: results are synthetic text held behind authenticated job access; object storage and Supabase RLS policies are deployment considerations, not tested claims.

### Release and rollback

See [runbooks](docs/runbooks.md), [incident postmortem PDF](docs/postmortem.pdf), [security assessment](docs/security.md), [rubric and evidence](docs/evidence.md) and [AI disclosure](docs/ai-disclosure.md). CI defines dependency audit, secret checks and container-image scan. The exact tested Python dependency set is in requirements.lock (use pip install -r requirements.txt -c requirements.lock for exact resolution). See [local scan findings](docs/security.md); high/critical image findings block production release. This is a local assessment, not a production deployment.
