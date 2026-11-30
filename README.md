# Solvcrest AI

**AI-powered retail reliability and cybersecurity intelligence — in development.**

Solvcrest AI is being designed for online retailers, ecommerce platforms, marketplaces, and direct-to-consumer businesses. Its goal is to help engineering and security teams investigate service failures, understand emerging risks, and track evidence-backed remediation across the retail journey.

This repository contains an early **local Python incident-analysis prototype** and experimental reliability, vulnerability, and evaluation modules. The integrated retail platform and isolated user acceptance testing (UAT) environment described below are planned; they are not production-ready or demonstrated by this repository alone.

## Retail product direction

The intended platform brings reliability, application resilience, and cybersecurity context together around services such as storefront, product catalog, shopping cart, checkout, simulated payments, orders, inventory, authentication, APIs, and GraphQL.

Planned capabilities include:

- **Retail service reliability:** service health, latency and error trends, SLOs, and emerging capacity risks.
- **Incident investigation:** evidence-linked analysis, affected-code context, incident history, and explicit uncertainty when the root cause is unknown.
- **Cybersecurity risk mitigation:** vulnerability and dependency intelligence, security-event investigation, asset exposure context, and prioritized remediation recommendations.
- **Verified remediation:** human-reviewed changes with relevant test, merge, deployment, observation-window, and recurrence evidence before a fix can be considered verified.
- **Retail impact intelligence:** distinguish measured synthetic results from modeled business impact and clearly label assumptions.

These are product goals, not claims that live connectors, scanners, threat detection, production authorization, or end-to-end verification already work. A security alert is not evidence of compromise or a prevented attack, and a warning is not proof of a prevented outage.

## Current prototype

The existing local analyzer can parse supported Python tracebacks, Java stack traces, and GraphQL error inputs, associate stack frames with repository context, consult local SQLite incident history, and produce an investigation report. It supports a deterministic rules-based path and optional model-assisted analysis. Experimental modules explore reliability, vulnerability management, evaluation, and reporting; their presence does not establish production coverage or integration.

```text
logs -> parser -> code locator -> local incident history -> diagnosis -> report
```

A report or recorded resolution is a **recommendation or user-entered history**, not proof that the underlying failure was permanently fixed. The current prototype does not authenticate end-to-end approval, test, merge, deployment, or observation evidence. Review its findings independently, especially when stack traces or historical matches are ambiguous.

## Security and responsible use

- Use only authorized repositories and synthetic, non-sensitive input. Do not connect this prototype to customer production systems or real payment services.
- Local mode bypasses enterprise authentication and is intended for a trusted workstation. Keep the interface on localhost and do not expose it to untrusted networks.
- Do not enter real payment card data, personal information, credentials, or customer secrets into logs, prompts, fixtures, or demonstrations. Heuristic redaction is not a guarantee.
- Model requests are optional. Enable them only with an authorized server-side credential and appropriate data-handling review; the local interface is not an enterprise secret-management solution.
- Proposed fixes and security findings require human review. The intended workflow does not automatically merge or deploy production changes.
- No independent security audit, certification, customer outcome, or production readiness is claimed.

See [SECURITY.md](SECURITY.md) for the prototype's security posture.

## Run locally

Python 3.10 or newer is required. From the repository root, run the bundled synthetic demo:

```bash
python demo/run_demo.py
```

To start the local web interface, explicitly enable local mode:

```bash
# Linux or macOS
export SRE_MODE=local
python -m sre_agent.web --repo /path/to/authorized/repository
```

```powershell
# PowerShell
$env:SRE_MODE = "local"
python -m sre_agent.web --repo C:\path\to\authorized\repository
```

The interface binds to `127.0.0.1:8000` by default, and repository paths are restricted to the configured repository root. To use the analyzer without a model, for example:

```bash
python -m sre_agent.cli analyze --log demo/samples/python_tracebacks/python_01.txt --repo . --no-llm --no-record
python -m sre_agent.cli analyze --log demo/samples/java_stack_traces/java_01.txt --repo . --no-llm --no-record
```

`demo/samples/` contains fictional example logs and stack traces. Standalone log lines have more limited parser support than the supported traceback and GraphQL formats.

Optional model support can be installed with `pip install -e '.[llm]'`; check the provider configuration and data-handling requirements before enabling it. The CLI also provides `history` and `resolve` commands for local records, but a user-supplied resolution must not be treated as independently verified remediation.

## Development direction

The next milestone is a controlled DEV/UAT environment using a separate synthetic retail application, simulated transactions, and reproducible scenarios. The proposed architecture includes a Next.js interface, Python intelligence service, TypeScript remediation service, PostgreSQL, versioned APIs, and local observability and test tooling. Production deployment, live customer integrations, and real payment systems are outside the present scope.

The future environment is subject to ownership, licensing, security, and implementation approval gates. Existing source repositories and histories remain preserved.
