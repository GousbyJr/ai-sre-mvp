# Access control

The existing server has no users, OIDC, sessions, organizations or RBAC. Local mode is for one trusted operator; a same-host process can access it. `SRE_MODE=production` rejects every HTTP request with 503. It is not an OIDC implementation and must not be deployed as an enterprise endpoint.

Before enabling production, use a maintained OIDC relying-party implementation with issuer, audience, signature, nonce, state, PKCE and expiration verification, secure session cookies and CSRF protection. Establish server-side organization membership and role checks on every operation. Scope all repositories, incidents, integration secrets, vulnerabilities and events to that organization and enforce PostgreSQL row-level security with non-bypass roles, transaction-local tenant context and cross-tenant tests. A path submitted by a client must never select another tenant's checkout.
