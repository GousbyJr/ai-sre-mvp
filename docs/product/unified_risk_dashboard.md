# Local unified risk view

The static dashboard produced by the synthetic demo shows each affected asset, owner, organization/environment, independent reliability and security factors, evidence references, uncertainty and an investigation recommendation. One-hop related assets share observations in the view; this is an explicit topology association, not causal attribution. Unknown is not healthy. It does not currently show verified remediation, verified security corrections, historical improvement, real SLO feeds, incident actions, or enterprise-wide drill-down because those sources and controls are absent.

The notification module provides a pure routing plan for PagerDuty, ServiceNow, Slack and Teams labels with batch-local deduplication. It sends nothing; delivery, durable deduplication, credentials, retry and audit are not implemented. No customer or production system should rely on this local prototype.
