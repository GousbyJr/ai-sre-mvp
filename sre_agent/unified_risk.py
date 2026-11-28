"""Local evidence-linked risk view over the existing offline analyzers.

This is not an authorization boundary, a production inventory, or a causal model.
Only explicit same-organization, same-environment links are used for correlation.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from html import escape
from typing import Any

from .reliability_cli import run as analyze_telemetry
from .vulnerability import import_sarif

ASSET_TYPES = {"APPLICATION", "API", "SERVICE", "DATABASE", "CONTAINER", "KUBERNETES_WORKLOAD", "CLOUD_RESOURCE", "REPOSITORY", "DEPENDENCY", "ENVIRONMENT", "DEPLOYMENT"}
SIGNAL_TYPES = {"VULNERABILITY", "SECURITY_FINDING", "THREAT_EVENT", "RELIABILITY_ANOMALY", "INCIDENT", "REMEDIATION", "CHANGE"}
RULE_VERSION = "unified-local-1"

def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty")
    return value.strip()

def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

@dataclass(frozen=True)
class Asset:
    id: str
    organization: str
    environment: str
    kind: str
    owner: str
    discovery_source: str
    last_observed: int
    criticality: str = "UNKNOWN"

    def __post_init__(self):
        for k in ("id", "organization", "environment", "owner", "discovery_source"): _text(getattr(self, k), k)
        if self.kind not in ASSET_TYPES or type(self.last_observed) is not int or self.last_observed < 0:
            raise ValueError("Invalid asset kind or observation time")
        if self.criticality not in {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"}:
            raise ValueError("Invalid criticality")

@dataclass(frozen=True)
class Relationship:
    source: str
    target: str
    kind: str
    provenance: str

@dataclass(frozen=True)
class Observation:
    id: str
    asset: str
    kind: str
    evidence: str
    source: str
    observed_at: int
    status: str
    detail: str
    recommendation: str

    def __post_init__(self):
        for k in ("id", "asset", "evidence", "source", "status", "detail", "recommendation"): _text(getattr(self, k), k)
        if self.kind not in SIGNAL_TYPES or type(self.observed_at) is not int or self.observed_at < 0: raise ValueError("Invalid observation")

class Inventory:
    def __init__(self, assets: list[Asset], relationships: list[Relationship]):
        self.assets = {asset.id: asset for asset in assets}
        if len(self.assets) != len(assets): raise ValueError("Duplicate asset identity")
        self.relationships = relationships
        for edge in relationships:
            _text(edge.kind, "relationship kind"); _text(edge.provenance, "relationship provenance")
            if edge.source not in self.assets or edge.target not in self.assets: raise ValueError("Unknown relationship endpoint")
            a, b = self.assets[edge.source], self.assets[edge.target]
            if (a.organization, a.environment) != (b.organization, b.environment): raise ValueError("Cross-scope relationship is not permitted")

    def related(self, asset_id: str) -> set[str]:
        # Only explicitly linked immediate neighbors, not inferred causal paths.
        return {asset_id} | {r.target if r.source == asset_id else r.source for r in self.relationships if asset_id in (r.source, r.target)}

def ingest_reliability(snapshot: dict, service_assets: dict[tuple[str, str, str], str], inventory: Inventory) -> list[Observation]:
    out = []
    for finding in analyze_telemetry(snapshot)["findings"]:
        if finding["classification"] not in {"OBSERVED_ABNORMAL", "FORECASTED_RISK", "LOW_CONFIDENCE"}: continue
        key = (finding["organization"], finding["service"], finding["environment"])
        if key not in service_assets: raise ValueError("No asset mapping for telemetry")
        mapped = inventory.assets.get(service_assets[key])
        if mapped is None or (mapped.organization, mapped.environment) != (key[0], key[2]): raise ValueError("Telemetry mapping crosses organization or environment")
        metric = finding["supporting_metrics"][0]
        ref = "sha256:" + _hash({"metric": metric, "baseline": finding["baseline"], "threshold": finding["threshold"]})
        out.append(Observation("rel:" + _hash({"asset": service_assets[key], "metric": metric, "category": finding["category"]}), service_assets[key], "RELIABILITY_ANOMALY", ref, "local reliability analyzer", finding["detected_at"], finding["classification"], f"{finding['metric']}={metric['value']} {finding['unit']}; baseline={finding['baseline']['median']}", finding["recommendation"]))
    return out

def ingest_vulnerabilities(raw: bytes, organization: str, asset: str, category: str, observed_at: int, inventory: Inventory) -> list[Observation]:
    if asset not in inventory.assets or inventory.assets[asset].organization != organization: raise ValueError("Scanner mapping crosses organization or references unknown asset")
    findings = import_sarif(raw, organization, asset, category)
    return [Observation("vuln:" + _hash({"asset": asset, "source": e.artifact_sha256, "location": e.locator, "rule": f.identifier}), asset, "VULNERABILITY", f"sha256:{e.artifact_sha256}#{e.locator}", e.source, observed_at, "UNVERIFIED", f"Scanner rule {f.identifier}; review required.", "Validate scanner result and review a human-approved remediation.") for f in findings for e in f.evidence]

def analyze_risks(inventory: Inventory, observations: list[Observation], weights: dict[str, int] | None = None) -> list[dict]:
    weights = weights or {"reliability": 2, "vulnerability": 2, "threat": 3, "change": 1, "criticality": 2}
    if set(weights) != {"reliability", "vulnerability", "threat", "change", "criticality"} or any(type(v) is not int or not 0 <= v <= 100 for v in weights.values()): raise ValueError("Invalid weights")
    unique = {}
    for item in observations:
        if item.asset not in inventory.assets: raise ValueError("Observation references unknown asset")
        if item.id in unique and unique[item.id] != item: raise ValueError("Conflicting observation identity")
        unique[item.id] = item
    result = []
    for asset in sorted(inventory.assets.values(), key=lambda x: x.id):
        relevant = [o for o in unique.values() if o.asset in inventory.related(asset.id)]
        if not relevant: continue
        rel = [o for o in relevant if o.kind in {"RELIABILITY_ANOMALY", "INCIDENT"}]
        sec = [o for o in relevant if o.kind in {"VULNERABILITY", "SECURITY_FINDING", "THREAT_EVENT"}]
        change = [o for o in relevant if o.kind == "CHANGE"]
        reliability_factors = {"reliability_observation": weights["reliability"]} if rel else {}
        security_factors = {}
        if any(o.kind in {"VULNERABILITY", "SECURITY_FINDING"} for o in sec): security_factors["scanner_or_security_finding"] = weights["vulnerability"]
        if any(o.kind == "THREAT_EVENT" for o in sec): security_factors["threat_event"] = weights["threat"]
        if asset.criticality in {"HIGH", "CRITICAL"}:
            if rel: reliability_factors["criticality"] = weights["criticality"]
            if sec: security_factors["criticality"] = weights["criticality"]
        if change and rel: reliability_factors["associated_change"] = weights["change"]
        observations_out = [asdict(o) for o in sorted(relevant, key=lambda x: x.id)]
        result.append({"asset": asdict(asset), "reliability": {"points": sum(reliability_factors.values()), "factors": reliability_factors, "status": "EVIDENCE_PRESENT" if rel else "UNKNOWN"}, "security": {"points": sum(security_factors.values()), "factors": security_factors, "status": "EVIDENCE_PRESENT" if sec else "UNKNOWN"}, "combined_priority_points": sum(reliability_factors.values()) + sum(security_factors.values()), "observations": observations_out, "correlation": "Explicit asset relationship only; temporal proximity and correlation do not establish causation.", "possible_explanations": ["A common dependency or change may contribute; investigate independently."] if rel and sec else [], "business_impact": "UNKNOWN: no measured impact supplied", "investigation": "Validate source evidence and asset links; investigate the affected service and recent changes.", "recommendation": "Review associated recommendations and require human authorization for any change.", "rule_version": RULE_VERSION, "model_version": None})
    return sorted(result, key=lambda r: (-r["combined_priority_points"], r["asset"]["id"]))

def render_dashboard(risks: list[dict]) -> str:
    sections = []
    for risk in risks:
        asset = risk["asset"]
        lines = "".join(f"<li>{escape(o['kind'])}: {escape(o['detail'])} — evidence {escape(o['evidence'])}</li>" for o in risk["observations"])
        sections.append(f"<section id='{escape(asset['id'], quote=True)}'><h2>{escape(asset['id'])}</h2><p>Organization: {escape(asset['organization'])}; environment: {escape(asset['environment'])}; owner: {escape(asset['owner'])}</p><p>Reliability points: {risk['reliability']['points']} {escape(str(risk['reliability']['factors']))}; security points: {risk['security']['points']} {escape(str(risk['security']['factors']))}</p><ul>{lines}</ul><p>{escape(risk['correlation'])}</p><p>{escape(risk['recommendation'])}</p></section>")
    return "<!doctype html><html lang='en'><meta charset='utf-8'><title>Risk intelligence</title><style>body{font:16px system-ui;margin:2rem;max-width:1100px}section{border:1px solid #ccd;padding:1rem;margin:1rem 0}li{overflow-wrap:anywhere}</style><h1>Risk intelligence</h1><p>Offline prototype; unverified scanner claims and observed anomalies remain distinct. Verified remediation and security reduction are unavailable.</p>" + "".join(sections) + "</html>"
