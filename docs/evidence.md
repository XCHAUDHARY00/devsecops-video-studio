# Assignment evidence checklist

| Required deliverable | Source | Status |
|---|---|---|
| Application, queue worker, infrastructure and CI | studio/, compose.yaml, Dockerfile, db/, .github/ | working on local Docker; clean DB bootstrap and recovery verified |
| System/security architecture | [system](system-architecture.svg), [security](security-boundaries.svg), [Mermaid](architecture.md) | editable, diagrams reviewed |
| Monitoring screenshot and fired alert | [Grafana](../evidence/grafana-dashboard.png), [security](../evidence/alerts-security.png), [incident](../evidence/alerts-incident.png) | measured actual local evidence |
| Security assessment, findings and retests | [visual risk assessment](risk-assessment.svg), [findings register](security.md), [tests](test-report.md) | RLS, controlled catalog negative/positive, auth, credit tests |
| Load and security report | [test report](test-report.md), [raw statistics](../evidence/async_stats.csv), [final retest](../evidence/async-patched_stats.csv) | 50-user comparison with real outputs; final 16 integration checks pass |
| Incident postmortem | [3-page PDF](postmortem.pdf), [editable source](postmortem.md) | fictional case plus measured 45s alert drill |
| Setup, deployment, rollback, runbooks | [README](../README.md), [runbooks](runbooks.md) | local setup verified; production deployment is only proposed |
| DevSecOps scan gates | [CI](../.github/workflows/security.yml), [scan report](security.md) | dependency remediation verified; OS image findings block production release |
| AI-use disclosure | [disclosure](ai-disclosure.md) | applicant independently reran integration (16/16) and RLS checks; scope disclosed |

All data and tests are fictional and executed against the local assessment app. No paid infrastructure, third-party testing, or asserted enterprise production readiness.
