# Blameless incident postmortem — fictional incident supplied in the brief

**Scope:** hypothetical AI content studio; the 312 affected generations and timestamps below are from the assignment, not events observed in this prototype.

## 1. Summary and impact
At 10:05 IST on Friday a manually deployed frontend release contained a production API base pointing to localhost. Users could sign up but generation requests failed, and credit deductions still occurred. The first customer report arrived at 12:40; the configuration error was found at 13:30, and the previous frontend was restored at 14:10. There were 312 failed generations; refunds were still pending. No count of distinct users or credit units is given. Do not assume each generation maps to a unique user or a particular price. Financial loss and reputational impact remain to be reconciled.

The bad frontend reached production because environment-specific configuration was not validated before promotion and release controls did not detect broken customer journeys before deployment. Credit deduction was coupled to an unsuccessful generation rather than a durable completion record. This is a system design and process failure, not the fault of one individual.

## 2. Timeline (IST; supplied)
| Time | Event |
|---|---|
| 10:05 | Frontend release deployed manually |
| 10:20 | Generate fails while sign-ups continue; credits deducted |
| 12:40 | First customer complaint |
| 13:30 | Developer identifies localhost API URL |
| 14:10 | Previous version restored; refunds outstanding |

The first complaint arrived 140 minutes after known failure onset (155 minutes after deployment); rollback restored the old version 230 minutes after the reported failure onset. Because sign-up success did not cover the generation journey, a healthy homepage could falsely imply the entire service was healthy.

## 3. Corrective actions
| Priority | Owner (proposed role) | Action | Verification |
|---|---|---|---|
| P0 | Backend + finance | Suspend erroneous debit flow and reconcile affected generation attempts | Unique failed-job reconciliation record; duplicate refund test |
| P0 | Platform engineer | Block release if built frontend references localhost/unsafe API origins | Build validation and end-to-end same-origin generation canary |
| P0 | SRE/on-call | Monitor synthetic customer journey every 10s; alert on broken path | Recorded local bad-configuration alert firing |
| P1 | Backend engineer | Transactional reservation, success ledger and idempotency key | Concurrent repeat, failure and completion regression tests |
| P1 | Release owner | Versioned artifacts, staged deploy, smoke tests, automated approval/rollback | Previous version deploy drill |
| P1 | Support lead | Communicate status and evidence-based refund timeline | Reconciled incident case IDs, customer acknowledgment |
| P2 | Platform engineer | Structured request/job IDs and error/queue/worker panels | Trace a failed job through API and worker logs |

## 4. Credit recovery and communications
Freeze the affected debit path while retaining append-only payment/credit audit evidence. Collect generation attempts between 10:05 and 14:10 plus a buffer; join request/job IDs, account IDs, status, debit ledger, idempotency key, retry records and deployment versions. Identify confirmed unsuccessful jobs with debits but no successful artifact; review ambiguous attempts separately. Take a ledger snapshot and prepare a dry-run per-account refund list including original debit IDs and amounts. Obtain finance approval. In a transaction create one compensating credit record per original erroneous debit, using a unique reference key, and make retries no-ops. Never delete the original debit history. Reconcile totals against source ledger, spot-check affected accounts, and record unresolved cases. Notify affected users individually with verified refund details. Final incident update includes confirmed unique accounts, amounts, investigation status and controls added; avoid claiming the assignment's fictional numbers are real.

## 5. Prevention
Require reviewed environment configuration and same-origin endpoints, staged smoke tests that exercise a no-credit generation canary, immutable deployment versions and rollback. Monitor HTTP response failures, queue backlog, worker heartbeat and structured logs; alert before customer reports. The prototype's synthetic frontend probe directly inspects API_BASE and checks /api/probe without spending credits. Demonstrate it by intentionally changing the local fictional deployment configuration only. Verify recovery by reverting the known-good file; actual alert timings belong in the evidence report.


**Local drill evidence (Dec 30):** the served frontend was deliberately changed to `http://localhost:8000/api`. The synthetic `FrontendGenerationPathBroken` alert fired after 45 seconds. The original `/api` configuration was restored and the alert cleared. See [alert screenshot](../evidence/alerts-incident.png). This is a simulation, not evidence of the fictional 312-generation incident occurring.
