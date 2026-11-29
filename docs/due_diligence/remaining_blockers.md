# Remaining blockers

1. **Unconfirmed rights:** GitHub owner/admin visibility is not corporate ownership, a license grant or approval to transfer private Pemberton working-tree code into the public target. Obtain owner/legal direction and review third-party license obligations.
2. **Untrusted remediation candidate:** Pemberton's local implementation accepts caller-provided approval, test, merge and deployment claims; no authenticated evidence chain or verified telemetry coverage. The uncommitted worktree must be preserved.
3. **Production security absent:** target has no OIDC, authenticated organization membership, RBAC, PostgreSQL RLS or durable protected privileged audit. Production access must remain disabled. No external security attestation is asserted.
4. **Live systems absent:** connectors, authenticated source identities, durable queue, deployment evidence and recurrence monitoring do not exist in the target. Authorized local/synthetic integration systems and credentials are needed for functional tests.
5. **Scanning and threat detection absent:** no actual Trivy/Semgrep/Gitleaks integration, trusted feeds or runtime security event collector. Dependency version matching, clean-rescan coverage and synthetic replay remain to be built and exercised.
6. **Evaluation and operations:** held-out benchmark shares scenario templates and lacks negative controls. Container, PostgreSQL/RLS, backup/restore, readiness and full integration/security/e2e tests are not demonstrated. Docker command exists locally; no claim is made that its daemon or required services are available.
7. **Product decisions:** canonical implementation language, identity provider and test issuer, event transport, GitHub App owner/installation, deployment attestation source, target ASVS level, operational ownership and verification policy need selection before their dependent work.

No customer data or production credentials were used, and no production deployment was attempted. No sprint is complete from the planning work alone.
