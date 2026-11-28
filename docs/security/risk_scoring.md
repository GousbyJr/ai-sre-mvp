# Risk scoring

The experimental `prioritize` function returns visible triage points and the exact inputs used: known exploitation +5, internet exposure +3, reachability +3, critical service +2, sensitive data +2, business impact +2, compensating controls -1, CVSS >= 9 +2, and EPSS >= 0.1 +1. Scores >= 6 are HIGH and >= 3 MEDIUM. A low score with unknown inputs is INCOMPLETE, not evidence of low risk. These weights are uncalibrated and should not determine an SLA without human review. Inputs are caller assertions, not validated facts, and stale data must not be passed as current. EPSS is a population-level estimate, not a probability that this customer will be compromised.

Installed version, reachability, exposure, controls and exploitation need independently sourced evidence. None is inferred from a scanner claim or SBOM. An authenticated context service and asset inventory are necessary before the model is used operationally.
