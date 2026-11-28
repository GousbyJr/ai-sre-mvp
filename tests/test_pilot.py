import csv
import json
from pathlib import Path
import pytest
from sre_agent.discovery import DiscoveryRecord
from sre_agent.pilot import Measurement, Pilot, roi, summarize
from sre_agent.pilot_reports import build_report, render_html, write_csv

FIXTURE = Path(__file__).parent / "fixtures" / "pilot_empty.json"

def test_empty_pilot_does_not_invent_value():
    result = build_report(json.loads(FIXTURE.read_text(encoding="utf-8")))
    assert result["roi"]["status"] == "NOT_AVAILABLE"
    assert all(value is None for value in result["prevention"].values())
    assert result["measurements"] == {"baseline": {}, "pilot": {}}

def test_measurements_require_scope_evidence_and_matching_units():
    with pytest.raises(ValueError): Measurement("root_cause_accuracy", "pilot", .9, "ratio", "MEASURED", "", "all incidents", "review")
    with pytest.raises(ValueError): Measurement("root_cause_accuracy", "pilot", 2, "ratio", "MEASURED", "ref", "all incidents", "review")

def test_roi_is_traceable_and_does_not_double_count():
    def datum(value, origin="MEASURED"): return {"value": value, "origin": origin, "evidence": "customer-ledger"}
    inputs = {"currency": "USD", "net_hours_saved": datum(10), "hourly_labor_cost": datum(100, "CUSTOMER_ASSUMPTION"), "inference_cost": datum(100), "integration_cost": datum(200), "deployment_cost": datum(100)}
    result = roi(inputs)
    assert result["classification"] == "INCLUDES_CUSTOMER_ASSUMPTIONS"
    assert result["base"] == {"labor_benefit": 1000, "costs": 400, "net_benefit": 600, "roi": 1.5}
    assert result["sensitivity"]["labor_value_times_0_8"]["net_benefit"] == 400
    inputs["net_hours_saved"] = datum(-2)
    assert roi(inputs)["base"]["net_benefit"] == -600
    assert roi({})["status"] == "NOT_AVAILABLE"

def test_baseline_must_precede_pilot():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))["pilot"]
    data["baseline_end"] = data["start"]
    with pytest.raises(ValueError): Pilot(**data)

def test_csv_formula_injection_and_html_escaping(tmp_path):
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    doc["pilot"]["organization"] = "<script>"
    doc["measurements"] = [{"name": "incident_volume", "period": "pilot", "value": 1, "unit": "count", "origin": "MEASURED", "evidence": "=1+1", "population": "all", "method": "count"}]
    result = build_report(doc)
    path = tmp_path / "report.csv"
    write_csv(path, result)
    with path.open(encoding="utf-8-sig", newline="") as f: assert list(csv.reader(f))[1][5] == "'=1+1"
    assert "<script>" not in render_html(result)

def test_discovery_claims_require_a_source():
    with pytest.raises(ValueError): DiscoveryRecord("Example", "CTO", operational_pain="slow incident response")
    assert DiscoveryRecord("Example", "CTO").to_dict()["pilot_commitment"] == ""

def test_local_store_roundtrips_without_creating_customers(tmp_path):
    from sre_agent.pilot_store import LocalPilotStore
    store = LocalPilotStore(str(tmp_path / "pilot.db"))
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    try:
        assert store.get_pilot("missing") is None
        store.save_pilot(document)
        assert store.get_pilot("synthetic-template") == document
        assert store.add_discovery(DiscoveryRecord("Synthetic", "CTO")) > 0
    finally:
        store.close()
