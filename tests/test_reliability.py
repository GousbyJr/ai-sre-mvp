import pytest
from sre_agent.reliability import analyze, evaluate_slo, forecast, parse_samples
from sre_agent.reliability_cli import run

def points(values, metric="memory_utilization", service="checkout", environment="prod"):
    return [{"organization": "synthetic", "service": service, "environment": environment, "metric": metric, "timestamp": i * 60, "value": value} for i, value in enumerate(values)]

def test_detects_emerging_risk_from_ingested_values():
    rows = points([.2, .21, .2, .21, .2, .21, .2, .65])
    finding = analyze(parse_samples(rows), {"memory_utilization": .9})[0]
    assert finding["classification"] == "OBSERVED_ABNORMAL"
    assert finding["supporting_metrics"][0]["value"] == .65
    assert finding["intervention_status"] == "NOT_RECORDED"
    assert not finding["verified_customer_impact_reduction"]

def test_baselines_are_tenant_service_and_environment_scoped():
    rows = points([.1] * 7 + [.15]) + points([.8] * 7 + [.8], service="search") + points([.5] * 7 + [.5], environment="dev")
    findings = analyze(parse_samples(rows), {})
    assert sorted(f["baseline"]["median"] for f in findings) == [.1, .5, .8]

def test_forecast_reproducible_and_insufficient_data():
    samples = parse_samples(points([.3 + .02 * i for i in range(12)]))
    result = forecast(samples, .9)
    assert result == forecast(samples, .9)
    assert result["status"] == "FORECASTED_RISK"
    assert result["estimated_seconds_to_threshold"] > 0
    assert "uncalibrated" in result["interval_type"]
    assert forecast(samples[:3], .9)["status"] == "INSUFFICIENT_DATA"

def test_bad_and_duplicate_inputs_rejected():
    row = points([.2])[0]
    with pytest.raises(ValueError): parse_samples([row, row])
    with pytest.raises(ValueError): parse_samples([{**row, "value": float("nan")}])
    with pytest.raises(ValueError): parse_samples([{**row, "value": 2}])

def test_slo_multi_window_and_zero_denominator():
    assert evaluate_slo(0, 0, .99)["status"] == "INSUFFICIENT_DATA"
    snapshot = {"samples": [], "slos": [{"organization": "a", "service": "s", "environment": "p", "indicator": "availability", "objective": .99, "windows": {"short": {"good": 90, "total": 100}, "long": {"good": 900, "total": 1000}}}]}
    assert run(snapshot)["slos"][0]["multi_window_alert"] is True

def test_change_association_is_tenant_scoped_and_not_causal():
    rows = points([.2] * 7 + [.8])
    changes = [{"organization": "synthetic", "service": "checkout", "environment": "prod", "timestamp": 400, "type": "deployment", "identifier": "d1"}, {"organization": "other", "service": "checkout", "environment": "prod", "timestamp": 400, "identifier": "d2"}]
    events = analyze(parse_samples(rows), {}, changes)[0]["recent_changes"]
    assert len(events) == 1 and "causation not established" in events[0]["interpretation"]

@pytest.mark.parametrize("metric,baseline,spike", [
    ("request_throughput", 10, 100), ("cpu_utilization", .2, .9),
    ("database_connections", 10, 100), ("queue_depth", 2, 40),
    ("api_latency", .05, 1.0), ("dependency_errors", .01, .9),
    ("network_errors", .1, 10), ("job_failures", .1, 5),
])
def test_anomaly_categories_consume_supplied_samples(metric, baseline, spike):
    finding = analyze(parse_samples(points([baseline] * 7 + [spike], metric)), {})[0]
    assert finding["classification"] == "OBSERVED_ABNORMAL"
    assert finding["supporting_metrics"][0]["value"] == spike

def test_static_dashboard_escapes_untrusted_service_name():
    from sre_agent.reliability_dashboard import render_dashboard
    snapshot = {"samples": points([.2] * 7 + [.8], service="<script>alert(1)</script>")}
    html = render_dashboard(run(snapshot))
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
