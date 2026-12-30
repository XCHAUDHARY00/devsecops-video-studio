# Security assessment — own fictional local app only

| Asset / surface | Threat | Control | Evidence / test |
|---|---|---|---|
| Browser HTML, API base | internal URLs/prompt/secret leak | same-origin route; no provider key or proprietary prompt in bundle | inspect static HTML and browser network |
| POST /api/login | credential abuse | signed bounded session, login rate limit, generic failure | unauthorized login test |
| GET /api/jobs/{id} | object-level access by other user | backend owner filter plus PostgreSQL FORCE RLS | cross-account 404 and direct-role negative control |
| /api/admin/summary | privilege escalation | authenticated role, no anonymous access | ordinary user 403, operator 200 |
| Wallet / ledger | double-spend / duplicate retry | atomic row lock, idempotency key and unique ledger entry | repeat and failure test |
| /api/catalog | bulk automated extraction | per-account fixed window, edge rate throttling | 24 controlled requests, report 429 count |
| /metrics, debug docs | sensitive operational exposure | denied at edge, private metrics network | 404 at edge |
| PostgreSQL / Redis | direct unauthenticated service access | no host ports, private network, least privilege API role | Compose status, DB role evidence |
| Source / dependencies | leaked credentials or supply chain risk | private .env, example placeholders, dependency/secret/image scan gates | preflight and scan outputs |
| Object storage | unauthorized stored object access | no storage provided in this prototype; only synthetic job result through owned API | no signed URL or real artifact; production needs object-level auth and short-lived links |

## Limits
TLS/managed WAF/production managed bot challenge/production auth provider not deployed. Nginx method allowlist, body cap and private-path denies are local WAF-like rules; API quota and an account-bound, one-time proof-of-work risk challenge raise the cost of high-rate extraction. This is not a CAPTCHA, a managed WAF or a guarantee against distributed bots: a determined program can solve a local challenge and low-rate extraction remains possible. Add managed protections, per-account budgets, abuse detection and bot challenges where appropriate. No probing real company, customer, third-party or other candidate systems.

Actual local frontend inspection: no configured secret values in served HTML; captured requests remained same-origin, including login, wallet and generation. [Network evidence](../evidence/frontend-network.json), [UI screenshot](../evidence/frontend-demo.png). Edge method and dotfile rules verified: [edge evidence](../evidence/edge-controls.txt).

## Findings register (observed controls and remaining risk)
| ID / severity | Affected asset | Evidence | Business impact | Remediation / owner | Retest |
|---|---|---|---|---|---|
| F01 High | User wallets and job API | Controlled schema-owner read: 1 other wallet; scoped API role: 0; cross-account HTTP 404 | Customer data disclosure | SQL RLS, separate DB role and API owner filter / backend | Pass; [RLS evidence](../evidence/rls.txt) |
| F02 High | Credits | Duplicate API requests return same ID; one success and one failed generation deduct exactly 1 credit | Incorrect charges, lost trust | Transactional reservation, claim token, unique ledger / backend | Pass; [patched checks](../evidence/integration-patched.txt) |
| F03 Medium | Catalog endpoint | 24/24 accepted without catalog quota; 12/24 accepted with quota; 12 HTTP 429 | Bulk extraction and compute abuse | Per-user Redis limiter, Nginx edge and alert / platform | Pass; [comparison](../evidence/catalog-before-after.json) |
| F04 High | Admin and private metrics | Anonymous 401, regular user 403, operator 200, metrics 404 at edge | Unauthorized operational data | RBAC and private monitoring routes / platform | Pass |
| F05 High | Frontend config | Local incorrect API_BASE served; 45-sec canary firing; restored and cleared | Broken generation and customer credit risk | Same-origin configuration, synthetic probe / release | Pass; [drill](../evidence/incident-drill.txt) |
| F06 High | Python dependency | pip-audit found 14 advisory entries (7 distinct IDs) on Starlette 0.46.2 | Vulnerable framework release | Patched FastAPI 0.170.4 and Starlette 1.11.2 / CI | 31 packages scanned, zero known findings; [retest](../evidence/dependency-audit-patched.json) |
| F07 High | Application image OS | Trivy reported 53 high-severity package findings, 16 distinct CVE IDs in Debian base; no fixed versions reported by the scanner | Container supply-chain risk | Non-root container, private interfaces, monitor vendor fixes / platform | Open; gate blocks production release. [Scan JSON](../evidence/image-scan.json) |
| F08 Review | Local repository | Exact configured secret values scan found zero matches; no .env in staged files | Secret exposure | Example placeholders, ignore real env, Gitleaks / release | Pass, staged Gitleaks found zero after stripping unrelated public GPG metadata from image report |
| F09 High | DB role permissions | API cannot update credit balance or read password hash; only reservation modification permitted | Reduced damage on erroneous API code | Column-level grants / backend | Pass; [RLS and grants](../evidence/rls.txt) |

A **high/critical image finding blocks a real production release**, including unfixed advisories; medium/low findings are recorded as warnings for owner triage. Do not bypass the gate by suppressing findings; update the base when vendor fixes are released or evaluate another hardened base with a fresh scan and functional retest. An exception in production requires explicit security-owner approval and time-bound mitigation; none granted in this prototype. Python audit scanning the exact frozen dependency set found no known advisories after the framework upgrade, which does not imply no security vulnerabilities exist. Trivy reported no high/critical Python package findings but did flag OS packages. Only app container image scanned locally; other infrastructure images require production review.

**F10 (medium): high-rate automation challenge.** Local hard quota plus short-lived, signed, account-bound, single-use proof after a risk trigger. No proof after reset: 429; valid proof: 200; same proof replay: 429. [Observed test](../evidence/bot-challenge.json). This adds cost but is not a production bot classifier. Owner: platform engineer; local retest passed.
