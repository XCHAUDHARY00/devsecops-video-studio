# Operations runbooks

## Deploy and rollback
1. Confirm environment is fictional and local. Use a fresh random local .env, free services only and loopback ports. Never log environment values.
2. Review source, run secret/dependency/image checks, run docker compose config --quiet, build images, record image IDs.
3. Start the stack. Verify /health, /api/probe, Grafana metrics, DB and queue are private, service status, one test generation and job finalization. Verify frontend contains same-origin /api. Check synthetic canary.
4. Production proposal (not performed): stage immutable images and configuration, require approval, execute smoke tests, gradually promote only after successful probe, retain the prior image digest/config, use compatible migrations and backups. On a broken deployment, stop additional rollout, restore last known-good image/config and rerun synthetic and real test customer journey. A failed database migration must be handled independently; do not automatically downgrade destructive schema changes.
5. Local stop: docker compose down (preserves synthetic volumes). For intentional fresh fixture reset only: docker compose down -v; this deletes demo data and should never be used as a deployment rollback.

## Incident response
- Triage: identify generation error, canary failure, queue backlog, suspicious denials, or worker heartbeat; note timestamp, release and request/job IDs.
- Contain: disable new requests only if needed; rollback bad frontend; isolate affected service; use targeted rate controls; never delete evidence.
- Preserve: record structured logs and immutable original debit ledger, redact secrets and personal data; preserve deployment metadata and relevant metric ranges.
- Remediate: fix configuration, auth boundary, rate control or worker; verify with a local regression and a known-good user journey.
- Recover: restore service gradually; reconcile expired jobs, reservations and failed debit records. Duplicate jobs are fenced by a claim token and unique ledger entry. A 3-minute stale run is requeued with bounded attempts; 30-minute abandoned queue jobs release reservation. The synthetic cutoff regression passed; see evidence/reconciliation.txt.
- Communicate: incident owner coordinates engineering, finance and support; report verified impact, steps taken and next update. Keep issues unresolved until evidence shows recovery.

## Alert routing
Prometheus local alert list is the working evaluation surface; for a real deployment connect an authenticated Alertmanager/workplace paging destination, route critical to on-call and warnings to triage, test delivery, and define silencing/change windows. No external notification configured in this local exercise. A dependency or secret finding blocks release, as does any HIGH/CRITICAL Trivy image finding; lower severity image findings are warning-tier and must be reviewed. Local Trivy scan currently blocks production release because the Debian base has unmatched high findings without reported fix versions. Never claim a clean scan.
