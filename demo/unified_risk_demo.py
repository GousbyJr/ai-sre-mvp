"""Synthetic local end-to-end demo; no external access or production data."""
import json
import sys
from pathlib import Path
from sre_agent.unified_risk import Asset, Inventory, Observation, Relationship, analyze_risks, ingest_reliability, ingest_vulnerabilities, render_dashboard

def build():
    names = ("public-api", "dependency-service", "identity-service", "database")
    assets = [Asset(name, "synthetic-org", "test", "DATABASE" if name == "database" else "SERVICE", "synthetic-owner", "synthetic-inventory", 1000, "HIGH") for name in names]
    assets += [Asset("application", "synthetic-org", "test", "APPLICATION", "synthetic-owner", "synthetic-inventory", 1000)]
    graph = Inventory(assets, [Relationship("application", name, "DEPENDS_ON", "synthetic topology") for name in names])
    samples = []
    metrics = (("public-api", "api_latency", .1, 1.0), ("public-api", "request_throughput", 10, 100), ("dependency-service", "api_error_rate", .01, .2), ("identity-service", "dependency_errors", .01, .2), ("database", "database_connections", 10, 100))
    for service, metric, baseline, spike in metrics:
        for i in range(8): samples.append({"organization": "synthetic-org", "service": service, "environment": "test", "metric": metric, "timestamp": i * 60, "value": spike if i == 7 else baseline})
    mapping = {("synthetic-org", name, "test"): name for name in names}
    observations = ingest_reliability({"samples": samples}, mapping, graph)
    sarif = json.dumps({"version": "2.1.0", "runs": [{"results": [{"ruleId": "SYNTHETIC-DEPENDENCY"}]}]}).encode()
    for asset in ("public-api", "dependency-service"):
        observations += ingest_vulnerabilities(sarif, "synthetic-org", asset, "sca", 420, graph)
    observations += [
        Observation("synthetic-deploy", "dependency-service", "CHANGE", "synthetic:deployment-1", "synthetic event", 400, "OBSERVED", "Synthetic dependency deployment recorded.", "Review change and consider rollback with approval."),
        Observation("synthetic-permission", "identity-service", "SECURITY_FINDING", "synthetic:permission-1", "synthetic event", 400, "UNVERIFIED", "Synthetic permission change requires review.", "Review least privilege and connectivity."),
        Observation("synthetic-auth", "database", "THREAT_EVENT", "synthetic:authentication-1", "synthetic event", 400, "UNVERIFIED", "Synthetic unusual authentication activity reported.", "Investigate authentication and connection saturation."),
    ]
    return analyze_risks(graph, observations)

if __name__ == "__main__":
    risks = build()
    if len(sys.argv) == 3 and sys.argv[1] == "--html": Path(sys.argv[2]).write_text(render_dashboard(risks), encoding="utf-8")
    print(json.dumps(risks, indent=2, sort_keys=True))
