# Threat model

The local prototype reads operator-supplied logs and repository files, runs fixed Git commands, optionally sends context to a model, and stores incident history in SQLite. Untrusted content may contain instructions, secrets, malicious filenames, or oversized data. Browser origin attacks, DNS rebinding, symlink escapes, model prompt injection, credential disclosure, and local database modification are material risks.

The web UI now restricts request host/origin and repository paths and the locator checks resolved Java paths. The model receives best-effort redacted input. These controls do not establish tenant isolation, prevent all prompt injection, constrain all Git behavior, or replace operating-system isolation. Production HTTP and model calls are disabled until identity, authorization, data isolation and an authenticated deployment architecture exist. The CLI is trusted operator access, not a remotely exposed API.
