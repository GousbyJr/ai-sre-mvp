# Data flow

Local browser → loopback HTTP → parser and source locator → optional model provider → report and SQLite history. Local browser key entry sets a process environment variable, not browser storage; any local process with sufficient access may still read process memory or environment. Logs, source and Git metadata may contain secrets or PII. Pattern redaction runs immediately before the model request; unknown formats can evade detection. `SRE_MASK_PII=true` additionally masks email addresses, not all PII.

No customer-facing production data flow is approved. Production HTTP and provider requests are disabled. An enterprise design needs authenticated tenant context propagated through every service and database query, a controlled source checkout, explicit data retention, and reviewed external egress policies.
