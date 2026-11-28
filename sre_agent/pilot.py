"""Evidence-first local pilot reporting. No customer data is bundled."""
from __future__ import annotations
import math
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

METRICS = {
    "incident_volume": "count", "median_root_cause_minutes": "minutes", "mttr_minutes": "minutes", "slo_violations": "count", "recurring_incidents": "count", "capacity_incidents": "count", "investigation_hours": "hours",
    "vulnerability_volume": "count", "critical_high_findings": "count", "known_exploited": "count", "vulnerability_remediation_minutes": "minutes", "exposed_assets": "count", "suspicious_events": "count", "confirmed_security_incidents": "count",
    "investigation_minutes": "minutes", "validated_root_cause_minutes": "minutes", "root_cause_accuracy": "ratio", "evidence_coverage": "ratio", "recommendation_acceptance": "ratio", "remediation_completion": "ratio", "verified_fixes": "count", "post_remediation_recurrence": "ratio", "slo_performance": "ratio", "detection_lead_minutes": "minutes", "false_positive_rate": "ratio", "security_detection_latency_minutes": "minutes", "ai_inference_cost": "currency",
}
PREVENTION = ("risks_identified", "risks_investigated", "actions_approved", "actions_completed", "actions_independently_verified", "actual_customer_impact", "potential_impact_modelled")

def _nonempty(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip(): raise ValueError(f"{name} is required")
    return value.strip()

def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or value < 0: raise ValueError(f"{name} must be a finite nonnegative number")
    return float(value)

def _date(value: str, name: str) -> date:
    try: return date.fromisoformat(value)
    except (TypeError, ValueError) as exc: raise ValueError(f"{name} must be an ISO date") from exc

@dataclass(frozen=True)
class Measurement:
    name: str
    period: str
    value: float
    unit: str
    origin: str
    evidence: str
    population: str
    method: str

    def __post_init__(self):
        if self.name not in METRICS or self.unit != METRICS[self.name] or self.period not in {"baseline", "pilot"}: raise ValueError("Unknown metric, period, or unit")
        value = _number(self.value, "value")
        if self.unit == "ratio" and value > 1: raise ValueError("Ratios must be between 0 and 1")
        if self.origin not in {"MEASURED", "CUSTOMER_ASSUMPTION"}: raise ValueError("Invalid origin")
        for k in ("evidence", "population", "method"): _nonempty(getattr(self, k), k)

@dataclass(frozen=True)
class Pilot:
    id: str
    organization: str
    teams: list[str]
    services: list[str]
    environments: list[str]
    baseline_start: str
    baseline_end: str
    start: str
    end: str
    success_criteria: list[str] = field(default_factory=list)
    integration_status: str = "NOT_STARTED"
    security_review_status: str = "NOT_STARTED"
    milestones: list[dict] = field(default_factory=list)

    def __post_init__(self):
        _nonempty(self.id, "pilot ID"); _nonempty(self.organization, "organization")
        for name in ("teams", "services", "environments"):
            if not isinstance(getattr(self, name), list) or not all(isinstance(x, str) and x.strip() for x in getattr(self, name)): raise ValueError(f"Invalid {name}")
        bs, be, start, end = (_date(getattr(self, x), x) for x in ("baseline_start", "baseline_end", "start", "end"))
        if not bs <= be < start <= end: raise ValueError("Baseline must end before pilot starts")

def summarize(pilot: Pilot, measurements: list[Measurement], prevention: dict | None = None) -> dict:
    by_period = {"baseline": {}, "pilot": {}}
    for item in measurements:
        if item.name in by_period[item.period]: raise ValueError("Duplicate metric for period")
        by_period[item.period][item.name] = asdict(item)
    prevention = prevention or {}
    if set(prevention) - set(PREVENTION): raise ValueError("Unknown prevention measure")
    for value in prevention.values():
        if not isinstance(value, dict) or value.get("origin") not in {"MEASURED", "CUSTOMER_ASSUMPTION"}: raise ValueError("Prevention values need provenance")
        _number(value.get("value"), "prevention value"); _nonempty(value.get("evidence"), "evidence")
    return {"pilot": asdict(pilot), "measurements": by_period, "prevention": {name: prevention.get(name) for name in PREVENTION}, "missing_metrics": {period: sorted(set(METRICS) - set(values)) for period, values in by_period.items()}, "limitations": ["No risk alert is an incident prevented.", "A security event is not proof of an attack prevented.", "Outage savings are excluded without customer evidence.", "Organization labels do not provide authorization or tenant isolation."]}

def roi(inputs: dict) -> dict:
    """Compute net labor benefit once, with explicit costs and no assumed outages.

    `net_hours_saved` must already include all investigation, remediation and
    security-operations effort changes so overlapping savings are not added twice.
    Each quantity is {value, origin, evidence}; missing inputs yield unavailable.
    """
    keys = ("net_hours_saved", "hourly_labor_cost", "inference_cost", "integration_cost", "deployment_cost")
    missing = [key for key in (*keys, "currency") if key not in inputs or inputs[key] is None]
    if missing: return {"status": "NOT_AVAILABLE", "missing": missing}
    currency = _nonempty(inputs["currency"], "currency")
    if len(currency) != 3 or not currency.isascii() or not currency.isalpha() or currency != currency.upper(): raise ValueError("Currency must be a three-letter uppercase code")
    values = {}
    for key in keys:
        item = inputs[key]
        if not isinstance(item, dict) or item.get("origin") not in {"MEASURED", "CUSTOMER_ASSUMPTION"}: raise ValueError(f"{key} requires origin")
        _nonempty(item.get("evidence"), f"{key} evidence")
        raw = item.get("value")
        if key == "net_hours_saved" and type(raw) in (float, int) and math.isfinite(raw): values[key] = float(raw)
        else: values[key] = _number(raw, key)
    benefits = values["net_hours_saved"] * values["hourly_labor_cost"]
    costs = values["inference_cost"] + values["integration_cost"] + values["deployment_cost"]
    def scenario(factor: float) -> dict:
        labor = benefits * factor
        return {"labor_benefit": labor, "costs": costs, "net_benefit": labor - costs, "roi": (labor - costs) / costs if costs else None}
    return {"status": "CALCULATED", "classification": "MEASURED_INPUTS" if all(inputs[k]["origin"] == "MEASURED" for k in keys) else "INCLUDES_CUSTOMER_ASSUMPTIONS", "currency": currency, "inputs": {k: inputs[k] for k in keys}, "base": scenario(1), "sensitivity": {"labor_value_times_0_8": scenario(.8), "labor_value_times_1_2": scenario(1.2)}, "method": "Net labor hours saved x loaded hourly rate, less inference, integration and deployment costs; exclude outage/attack savings. ROI unavailable for zero cost."}
