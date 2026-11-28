# Secrets management

The local service accepts an Anthropic key into process memory and never stores it in browser storage. This is not a production secret manager: all local users or processes with sufficient privileges may be able to recover it. Do not use production credentials. Best-effort redaction removes common token formats and configured provider keys before a model call; unknown secrets may remain.

Production requires workload identity, a managed secret store, least-privilege secret retrieval, encryption, rotation, access audit and revocation. Those adapters are not implemented. Do not place secrets in repository fixtures, prompts, logs, images, container environment files or client responses. Define per-provider allowlists and review outbound data with a policy capable of failing closed before enabling model access.
