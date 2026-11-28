# Proposed six-week paid pilot

This is a proposed commercial structure, not an existing customer engagement. Agree scope, price, security terms and baseline with the customer before starting. Limit the pilot to selected engineering teams, services, environments and use cases. Production deployment is not currently supported by this repository; begin only in an isolated, approved non-production environment until the missing enterprise controls and integrations are independently reviewed.

| Week | Proposed milestone |
| --- | --- |
| 1 | Confirm sponsor, inventory, access boundaries, security review and historical baseline. |
| 2 | Establish approved telemetry and evidence collection; validate baseline definitions. |
| 3 | Review synthetic and authorized historical cases; assess diagnosis and evidence quality. |
| 4 | Evaluate supervised investigation and remediation proposals; obtain human approval for any production change through the customer's existing process. |
| 5 | Review independently verified outcomes, false positives and operational costs. |
| 6 | Reconcile metrics, assumptions and ROI; deliver executive readout and decide whether to proceed. |

Deliverables: agreed measurement plan, evidence-linked baseline and pilot report, security and reliability findings, action and verification register, cost ledger and final readout. Customer responsibilities: nominate owners and reviewers, approve scope, provide lawful data access and baseline records, validate diagnoses and outcomes, approve changes, and supply cost assumptions. Conversion is a mutual decision based on achieved criteria, security review, integration requirements, procurement and a separately agreed commercial proposal; it is not automatic.

The local prototype accepts a JSON pilot record and can export JSON, spreadsheet-safe CSV, HTML and PDF with `python -m sre_agent.pilot_cli INPUT.json OUTPUT_DIRECTORY`. Install the optional `reports` dependency for PDF export. A no-customer template is at `tests/fixtures/pilot_empty.json`. An optional SQLite helper stores pilot and discovery records locally; it has no authentication, access control, encryption, tenant isolation or retention enforcement. Do not use real customer data until those controls are implemented and reviewed. Existing unified-risk output can be supplied as an explicitly labeled input, but verified-remediation and other enterprise systems are not connected automatically.
