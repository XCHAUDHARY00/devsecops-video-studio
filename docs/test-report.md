# Measured performance and security test report

## Test environment
December 30, 2026, local Apple Silicon Mac, Docker Desktop Engine 29.10.2 / Compose 5.8.1, Docker allocation approximately 4.1GB RAM and 8 virtual CPUs. Python 3.12 Linux containers; PostgreSQL 17, Redis 7, Celery 5.5.3, Nginx, Prometheus and Grafana. Simulation waits 30 seconds per job; worker concurrency 4; all records synthetic. Locust 2.49.0, 50 users synchronized by a barrier, each submits one request, client timeout 5 seconds, 20-second run. No third-party traffic or real model call. Same services and fixture wallet, each test began after previous queue completely drained.

## Initial load comparison
Both runs below used the **same initial build** (FastAPI 0.115.12/Starlette 0.46.2); the later dependency audit discovered and remediated a vulnerable dependency. The initial before/after comparison isolates response behavior, not dependency version. The final build's integration tests and audit are reported separately.
| Metric | Synchronous response baseline | Asynchronous HTTP 202 |
|---|---:|---:|
| Simultaneous users | 50 | 50 |
| Total create requests | 50 | 50 |
| Failed client requests | 50 (100%) | 0 (0%) |
| Average response / timeout time | 5,017.5 ms | 149.0 ms |
| Median | 5,009.3 ms | 150 ms |
| Locust p95 (approx.) | 5,009 ms | 207 ms |
| Maximum | 5,022.2 ms | 207.1 ms |
| Locust measured burst request rate | 9.94 req/s (failed) | 218.15 req/s (accepted) |
| Successful accepted requests in full 20s window | 0 | 50 (2.5/s averaged over window) |
| Peak observed queued | see sampled CSV/JSONL | 50 |
| Worker concurrency | 4 | 4 |

Locust's burst throughput is **not sustained generation throughput**. Four workers each sleeping 30 seconds yield roughly eight completions per minute in steady operation; the observed queue declined from 50 to 0 while requests returned earlier. The first breaking point is the synchronous HTTP wait against the client deadline, not necessarily the generation. All baseline jobs also completed eventually, with one debit per successful job; clients did not receive the prompt job ID. Asynchronous acceptance separates the response from generation completion and returns an ID for retry/polling. Real model latency, paid billing, multi-server load, network conditions, and horizontal scaling are outside this test.

Evidence: [async stats](../evidence/async_stats.csv), [baseline stats](../evidence/baseline_stats.csv), [async queue samples](../evidence/async-queue.jsonl), [baseline queue samples](../evidence/baseline-queue.jsonl), [queue drain](../evidence/async-drained.txt), [baseline drain](../evidence/baseline-drained.txt).

## Security test methodology
Own loopback-only demo. No third-party targets, real business data, bypass attempts or destructive tests. Synthetic user sessions authenticate via signed expiry-bound token; access checks include anonymous wallet, ordinary vs operator privileges, cross-account job read, SQL RLS negative control, duplicate key, malformed/changed payload, credit reservation and outcome. Controlled catalog test used 24 requests to a temporary local negative control with only the catalog quota disabled, and 24 to the protected service. The temporary container was removed. API role cannot alter credit balances or read account password hashes. RLS alone is not protection against a compromised trusted API credential able to set the app's user context; network isolation and least privilege remain important.

Evidence: [16 live initial checks](../evidence/integration.txt), [RLS/privilege retest](../evidence/rls.txt), [catalog control comparison](../evidence/catalog-before-after.json), [security alert data](../evidence/alerts-security.json). 
- Owner control sees Bob's wallet (1 row); actual restricted role with Alice context sees 0, own wallet 1. This is a controlled privilege comparison, not a claim that an earlier released version exposed data.
- Catalog quota disabled: 24/24 successful, no 429. Protected quota: 12 accepted, 12 returned HTTP 429 on localhost.
- Valid duplicate job ID, original credit 10→9 after one success and one simulated failure; reservation returned to 0.
- Prometheus reported both repeated authorization failure and bulk extraction alerts firing. Actual dashboard and alert images in evidence.

The browser bundle/network check captured no exact local secrets in the HTML and only same-origin app requests. Nginx blocked unsupported DELETE (405) and private dotfile path (404). See [network evidence](../evidence/frontend-network.json), [edge controls](../evidence/edge-controls.txt), [structured job trace](../evidence/request-job-trace.json).

## Incident detection
Local invalid frontend base was served, `FrontendGenerationPathBroken` fired after **45 seconds** (under five minutes), and restored the original `/api`; canary alert cleared. [Drill log](../evidence/incident-drill.txt), [firing screenshot](../evidence/alerts-incident.png).

## Final patched-stack verification
Dependency audit on initial installed versions found 14 advisory entries (7 distinct IDs) for Starlette 0.46.2. Upgraded to FastAPI 0.170.4 and Starlette 1.11.2; scanned 31 exact installed dependencies, no known vulnerabilities reported, exit 0. Final patched 16/16 integration checks passed; live HTTP 202 response in functional test took 16ms. 
- Eight concurrent identical requests: one unique job ID, one reservation, one debit, and zero reservations after success. Explicit duplicate delivery to the worker left attempts at one and success ledger rows at one. [Concurrency evidence](../evidence/concurrency-check.txt).
- New 50-user async load test: 50 requests, 0 failures, average approximately 138ms, p95 220ms, max 227ms, Locust burst 206.14 requests/s. [Final async statistics](../evidence/async-patched_stats.csv), [queue samples](../evidence/async-patched-queue.jsonl). Initial baseline is kept separate rather than falsely labeling it final-version synchronous measurement.
- Original and final dependency scans are available as [before](../evidence/dependency-audit.json) and [after](../evidence/dependency-audit-patched.json). Image scan produced 53 HIGH OS-package findings (16 unique CVE IDs; no fix versions reported) and zero HIGH/CRITICAL Python findings. Release gate deliberately fails on those OS findings, so no production release or claim of security certification. [Image scan](../evidence/image-scan.json).

### Risk-based bot challenge (final app)
In the local own-system test, 24 catalog requests produced 12 HTTP 429. After the fixed window reset, a missing proof still received 429. A valid account-bound proof received 200; replay of the same proof returned 429. This is a small proof-of-work risk challenge, not a third-party CAPTCHA or a production bot defense. It never relaxes the hard API quota. [Measured output](../evidence/bot-challenge.json). The exact final Python freeze matches requirements.lock; pip check reports no broken requirements. Re-scan of the final locked image reproduced 53 HIGH Debian findings, zero reported fixes, zero HIGH/CRITICAL Python package findings; gate remains blocking production.

### Recovery and clean-setup checks
Final 50-job load drained completely. A fresh disposable database image (no host network and no prior volume) initialized four fictional wallets; FORCE RLS enabled on wallets, jobs and credit_ledger; API direct credit-balance UPDATE denied, reserved-column UPDATE allowed. [Fresh bootstrap evidence](../evidence/fresh-db-init.txt).
A bounded local recovery regression used two explicitly backdated fictional SQL fixtures: stale running job (attempt 1, old lease) recovered and succeeded on attempt 2 with exactly one ledger row; abandoned queued job expired with QUEUE_EXPIRED and no ledger row. Final reservation for the test wallet was zero. [Reconciliation evidence](../evidence/reconciliation.txt). The backdated timestamp accelerates the time-threshold test; the worker itself still slept 30 seconds. [Final queue drain](../evidence/final-load-drained.txt).
