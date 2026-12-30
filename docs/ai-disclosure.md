# AI-use disclosure

ChatGPT (dot) was used extensively to analyze the assessment brief, design the architecture, generate and revise the application, infrastructure and test code, assist with troubleshooting, run the initial local experiments, and draft the diagrams, reports and documentation. This is an AI-assisted prototype; the code and initial experiment artifacts are not represented as independently authored or independently executed by the applicant. All tests target the fictional local environment.

## Applicant verification — 30 December 2026

Raj Chaudhary installed Docker Desktop and independently executed `sh scripts/run-integration.sh` followed by `sh scripts/rls-evidence.sh` on his own MacBook Air. He supplied screenshots of the run and its results. The integration suite reported 16/16 passing checks, including HTTP 202 acceptance, successful and failed jobs, idempotency, credit handling, authorization and rate limiting. The PostgreSQL RLS test showed the restricted role could see zero other-user wallets and one own wallet; the API role could reserve credit but could not update the credit balance or read account password hashes.

This independent verification is limited to those two test scripts and the observed output. The other measurements, dashboard captures, incident drill and scan reports were collected with AI assistance, as documented in [the test report](test-report.md) and [security assessment](security.md). No unsupported claim of a fully independently written implementation or production readiness is made.
