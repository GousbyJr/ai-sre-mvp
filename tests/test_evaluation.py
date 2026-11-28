import pytest
from evaluation.benchmark import evaluate, scenarios
from sre_agent.llm import ask_json, validate_diagnostic

def test_benchmark_has_separate_reproducible_splits():
    cases = scenarios()
    assert len(cases) == 100
    assert len({case["id"] for case in cases}) == 100
    assert sum(case["split"] == "held_out" for case in cases) == 40
    assert scenarios() == cases
    assert all(case["input_logs"] and case["repository_fixture"] and case["expected_root_cause"] and case["expected_remediation"] and case["expected_regression_tests"] for case in cases)

def test_evaluation_is_reproducible():
    cases = scenarios()[:2]
    assert evaluate(cases) == evaluate(cases)

def test_invalid_diagnostics_are_rejected():
    with pytest.raises(ValueError):
        validate_diagnostic({"root_cause": "invented"})

def test_missing_key_is_explicit(monkeypatch):
    monkeypatch.setenv("SRE_MODE", "local")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    response = ask_json("system", "input")
    assert response.result is None
    assert response.status == "not_configured"
    assert response.provider == "anthropic"

def test_actionable_model_finding_requires_evidence():
    diagnostic = {"summary": "x", "root_cause": "x", "classification": "PROBABLE", "evidence": [], "fix_location": {"file": "x", "line": 1, "function": "x", "reason": "x"}, "immediate_mitigation": "x", "permanent_fix": {"description": "x", "patch": "x", "tests": "x", "prevention": "x"}}
    with pytest.raises(ValueError, match="evidence"):
        validate_diagnostic(diagnostic)
