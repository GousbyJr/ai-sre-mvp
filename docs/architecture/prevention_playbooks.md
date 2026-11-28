# Prevention playbooks: investigation guidance

All playbooks require an identified owner, authenticated human approval before a production change, evidence retention, and verification of the deployed state. Options are suggestions, not actions. If verification fails, revert the approved change using the service's tested rollback procedure and reopen investigation.

| Scenario | Detection and evidence requirements | Investigation and possible remediation | Verification and rollback |
| --- | --- | --- | --- |
| Capacity exhaustion | Sustained utilization, capacity limit and baseline | Inspect growth/workload; consider capacity or demand controls | Compare post-change utilization and SLO; revert capacity/config changes if harmful. |
| Database saturation | Connection counts, limits, pool metrics and query latency | Inspect pool leaks and slow queries; consider pool or query changes | Check pool/latency and errors; restore prior pool or deployment if degraded. |
| Vulnerable exposed API | Scanner result, deployed version, exposure and reachability evidence | Validate applicability; restrict exposure or propose supported patch | Relevant tests and clean deployed-version rescan; restore prior configuration only under approved rollback. |
| Compromised service account | Auth events, identity, source and scope | Investigate identity and revoke/rotate credentials under incident procedure | Verify new credentials and access logs; use an approved recovery account if rotation disrupts service. |
| Dependency vulnerability | SBOM, affected range, deployed dependency and advisory | Confirm applicability and propose supported upgrade | Test, deploy and rescan; roll back to approved safe artifact if needed. |
| Unstable deployment | Deployment identity, pre/post error and SLO measurements | Inspect change; recommend rollback or fix | Observe recovery and regression tests; restore previous verified release under approval. |
| Suspicious traffic | Request, network and identity evidence with baseline | Investigate source and impact; consider scoped rate limits | Observe error rates and legitimate traffic; undo restrictive policy if it harms users. |
| Security-related degradation | Security event plus independent service-health evidence | Check correlation and alternative causes; investigate controls/dependencies | Confirm service and security controls after approved change; revert using tested plan if service worsens. |
