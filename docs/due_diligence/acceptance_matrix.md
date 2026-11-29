# Acceptance matrix - baseline, not sprint completion

Status key: **NOT MET** = missing or failed functional acceptance; **NOT RUN** = not tested in this audit; **PARTIAL** = prototype exists but production acceptance is not satisfied. Approval is required before each sprint's implementation.

| Sprint / capability | Baseline | Evidence | Functional completion gate |
| --- | --- | --- | --- |
| 1. Consolidation, rights and migration | NOT MET | Separate uncommitted Pemberton candidate; repository ownership visible, IP and licensing not confirmed | Owner-approved source/rights, reviewed dependencies, compatibility and migration tests; no unauthorized merge. |
| 2. OIDC, sessions, RBAC and tenant isolation | NOT MET | Local-mode HTTP, no IdP/membership; Pemberton action endpoints accept caller actor | Real IdP and session tests; deny unauthenticated requests, unauthorized roles and cross-tenant reads/writes. |
| 2. PostgreSQL/RLS, secrets, audit | NOT MET | Target history SQLite; draft SQL only; Pemberton Prisma candidate has unscoped operations | PostgreSQL as non-bypass app role, forced RLS tests, migrations, transaction isolation, secret and tamper-resistant audit tests. |
| 3. Prometheus, Alertmanager, OTel, GitHub App | NOT MET | Snapshot inputs only; no production connectors | Authorized running targets, authenticated/replayed webhook and identity mapping tests. |
| 3. Durable processing | NOT MET | No transactional inbox, worker or dead-letter queue | Restart/replay, duplicate, transient/permanent failure and health/readiness tests. |
| 4. Verified remediation | NOT MET | Local Pemberton state-machine prototype trusts caller evidence; no coverage-aware monitoring | Authenticated event chain and end-to-end failure/recurrence/window tests, never auto-merge/deploy. |
| 5. Trivy, Semgrep, Gitleaks | NOT MET | Limited offline SARIF import, no scanner execution | Isolated real scans on synthetic fixtures, status and coverage, version matching, fresh KEV/EPSS and relevant rescan. |
| 6. Runtime threats | NOT MET | Synthetic event strings only | Authenticated ingestion and replay tests for required detections, false positives and authorization. |
| 7. Evaluation | PARTIAL | Template variants and literal-match metrics; no independent negative controls | Blinded semantic review, adversarial/negative and regression cases with reported denominators. |
| 8. Deployment and recovery | NOT MET | No target container, RLS deployment or restore drill | Functional non-production deployment, security scans, restore, all test tiers and recorded outputs. |

Baseline unit-suite success does not satisfy these functional gates. Detailed test results are in `test_results.json`; all unrun acceptance tests remain unverified.
