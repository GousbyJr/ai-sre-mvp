import json
import pytest
from demo.unified_risk_demo import build
from sre_agent.unified_risk import Asset, Inventory, Observation, Relationship, analyze_risks, ingest_reliability, ingest_vulnerabilities, render_dashboard

def test_end_to_end_synthetic_scenarios_have_distinct_dimensions_and_evidence():
    risks = build()
    by_id = {risk["asset"]["id"]: risk for risk in risks}
    for asset in ("public-api", "dependency-service", "identity-service", "database"):
        risk = by_id[asset]
        assert risk["reliability"]["points"] > 0 and risk["security"]["points"] > 0
        assert all(o["evidence"] for o in risk["observations"])
        assert "do not establish causation" in risk["correlation"]
    assert build() == risks

def test_duplicate_alert_does_not_increase_rank():
    graph = Inventory([Asset("svc", "org", "prod", "SERVICE", "owner", "inventory", 1)], [])
    item = Observation("id", "svc", "THREAT_EVENT", "trace:1", "source", 1, "UNVERIFIED", "test", "investigate")
    assert analyze_risks(graph, [item]) == analyze_risks(graph, [item, item])
    other = Observation("other", "svc", "THREAT_EVENT", "trace:2", "source", 2, "UNVERIFIED", "similar", "investigate")
    assert analyze_risks(graph, [item])[0]["security"]["points"] == analyze_risks(graph, [item, other])[0]["security"]["points"]

def test_cross_tenant_graph_and_mappings_rejected():
    a = Asset("a", "one", "prod", "SERVICE", "o", "src", 1)
    b = Asset("b", "two", "prod", "SERVICE", "o", "src", 1)
    with pytest.raises(ValueError): Inventory([a, b], [Relationship("a", "b", "DEPENDS_ON", "source")])
    graph = Inventory([a, b], [])
    sarif = json.dumps({"version": "2.1.0", "runs": []}).encode()
    with pytest.raises(ValueError): ingest_vulnerabilities(sarif, "one", "b", "sca", 1, graph)
    snapshot = {"samples": [{"organization": "one", "service": "s", "environment": "prod", "metric": "cpu_utilization", "timestamp": i, "value": .9} for i in range(8)], "thresholds": {"cpu_utilization": .8}}
    with pytest.raises(ValueError): ingest_reliability(snapshot, {("one", "s", "prod"): "b"}, graph)

def test_dashboard_escapes_untrusted_asset():
    graph = Inventory([Asset("<script>", "org", "test", "API", "owner", "src", 1)], [])
    obs = Observation("id", "<script>", "THREAT_EVENT", "ref", "src", 1, "UNVERIFIED", "test", "inspect")
    assert "<script>" not in render_dashboard(analyze_risks(graph, [obs]))

def test_notification_plan_is_scoped_deduplicated_and_never_sends():
    from sre_agent.risk_notifications import Notification, plan
    item = Notification("org", "svc", "latency", "HIGH", "trace:1")
    other = Notification("other", "svc", "latency", "HIGH", "trace:2")
    result = plan([item, item, other], {"HIGH": ["slack", "pagerduty"]})
    assert len(result) == 4
    assert all(row["delivery"] == "NOT_SENT" for row in result)
