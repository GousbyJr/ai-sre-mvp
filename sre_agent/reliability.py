"""Deterministic, read-only analysis of explicitly supplied telemetry.

No prediction is proof of an outage or of a prevented customer impact.
Timestamps are UTC epoch seconds; each input value is an interval average or
count as configured by the caller. No network requests or changes are made.
"""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Any


@dataclass(frozen=True)
class Sample:
    organization: str
    service: str
    environment: str
    metric: str
    timestamp: int
    value: float
    dependency: str | None = None


# Category, expected unit, operational investigation recommendation.
METRICS = {
    "cpu_utilization": ("cpu_saturation", "ratio", "Investigate CPU saturation and consider capacity increases."),
    "memory_utilization": ("memory_growth", "ratio", "Investigate memory growth and consider capacity increases."),
    "disk_utilization": ("disk_capacity", "ratio", "Investigate disk growth and increase capacity if appropriate."),
    "disk_io": ("disk_io", "operations_per_second", "Investigate storage I/O and workload."),
    "network_utilization": ("network_saturation", "ratio", "Investigate network saturation and capacity."),
    "network_errors": ("network_errors", "errors_per_second", "Investigate network errors and dependencies."),
    "api_latency": ("latency", "seconds", "Investigate slow requests and optimize database queries."),
    "api_error_rate": ("5xx_errors", "ratio", "Investigate 5xx responses and recent changes."),
    "request_throughput": ("traffic_spike", "requests_per_second", "Inspect traffic sources and capacity."),
    "database_connections": ("database_connections", "connections", "Investigate pool limits and connection leaks."),
    "database_query_latency": ("database_latency", "seconds", "Inspect slow queries and optimize database access."),
    "queue_depth": ("queue_backlog", "items", "Investigate consumers and consider queue scaling."),
    "job_failures": ("job_failures", "failures_per_second", "Investigate failed jobs and retry policies."),
    "timeouts": ("timeouts", "timeouts_per_second", "Investigate timeouts, dependency health and retry policies."),
    "dependency_errors": ("dependency_degradation", "ratio", "Investigate the affected dependency and retry policy."),
    "service_errors": ("service_health", "ratio", "Investigate service health and recent changes."),
}


def _number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("Telemetry values must be finite non-negative numbers")
    return float(value)


def parse_samples(rows: list[dict]) -> list[Sample]:
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"organization", "service", "environment", "metric", "timestamp", "value", "dependency"}:
            raise ValueError("Invalid telemetry fields")
        for key in ("organization", "service", "environment", "metric"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Missing {key}")
        if row["metric"] not in METRICS or type(row.get("timestamp")) is not int or row["timestamp"] < 0:
            raise ValueError("Unsupported metric or timestamp")
        if row.get("dependency") is not None and (not isinstance(row["dependency"], str) or not row["dependency"].strip()):
            raise ValueError("Invalid dependency")
        value = _number(row.get("value"))
        if METRICS[row["metric"]][1] == "ratio" and value > 1:
            raise ValueError("Ratio metrics must be between 0 and 1")
        sample = Sample(row["organization"], row["service"], row["environment"], row["metric"], row["timestamp"], value, row.get("dependency"))
        key = (sample.organization, sample.service, sample.environment, sample.metric, sample.dependency, sample.timestamp)
        if key in seen:
            raise ValueError("Duplicate sample")
        seen.add(key)
        result.append(sample)
    return result


def forecast(points: list[Sample], threshold: float | None, max_horizon_seconds: int = 7 * 86400) -> dict:
    """Least-squares linear trend, with a conservative residual sensitivity band.

    The band is a sensitivity range, not a calibrated prediction interval.
    """
    if threshold is None or len(points) < 8 or points[-1].timestamp - points[0].timestamp < 300:
        return {"status": "INSUFFICIENT_DATA", "reason": "Need a configured threshold and at least eight samples spanning five minutes."}
    xs = [(p.timestamp - points[0].timestamp) / 3600 for p in points]
    ys = [p.value for p in points]
    mean_x, mean_y = statistics.mean(xs), statistics.mean(ys)
    denom = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denom if denom else 0
    intercept = mean_y - slope * mean_x
    residual = math.sqrt(sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys)) / (len(xs) - 2))
    predicted = intercept + slope * xs[-1]
    base = {"threshold": threshold, "slope_per_hour": slope, "residual_rmse": residual, "samples": len(points), "observation_span_seconds": points[-1].timestamp - points[0].timestamp, "assumption": "Linear trend continues; residual band is uncalibrated and does not include model error."}
    if points[-1].value >= threshold:
        return {**base, "status": "OBSERVED_ABNORMAL", "reason": "Latest observation already exceeds threshold."}
    if slope <= 0:
        return {**base, "status": "INSUFFICIENT_DATA", "reason": "No positive trend; no breach time estimated."}
    hours = (threshold - predicted) / slope
    if hours <= 0 or hours * 3600 > max_horizon_seconds:
        return {**base, "status": "LOW_CONFIDENCE", "reason": "Trend extrapolation lies outside the configured horizon or is already above threshold."}
    # Vary the threshold crossing by two residual standard errors; this is not a prediction interval.
    lower = max(0.0, (threshold - 2 * residual - predicted) / slope) * 3600
    upper = (threshold + 2 * residual - predicted) / slope * 3600
    return {**base, "status": "LOW_CONFIDENCE" if residual > max(abs(threshold - predicted), 1e-9) / 2 else "FORECASTED_RISK", "estimated_seconds_to_threshold": hours * 3600, "sensitivity_range_seconds": [lower, upper], "interval_type": "uncalibrated residual sensitivity range"}


def analyze(samples: list[Sample], thresholds: dict[str, float], changes: list[dict] | None = None) -> list[dict]:
    grouped: dict[tuple, list[Sample]] = defaultdict(list)
    for sample in samples:
        grouped[(sample.organization, sample.service, sample.environment, sample.metric, sample.dependency)].append(sample)
    findings = []
    for key, points in sorted(grouped.items(), key=lambda item: str(item[0])):
        points.sort(key=lambda p: p.timestamp)
        org, service, env, metric, dependency = key
        category, unit, action = METRICS[metric]
        history = [p.value for p in points[:-1]]
        baseline = statistics.median(history) if history else None
        mad = statistics.median([abs(v - baseline) for v in history]) if history else None
        latest = points[-1]
        limit = _number(thresholds[metric]) if metric in thresholds else None
        # Median/MAD handles outliers; an explicit relative floor avoids zero-MAD noise.
        anomalous = len(history) >= 6 and latest.value > baseline + max(3 * 1.4826 * mad, abs(baseline) * 0.25, 0.001)
        if limit is not None and latest.value >= limit:
            anomalous = True
        prediction = forecast(points, limit)
        status = "OBSERVED_ABNORMAL" if anomalous else prediction["status"]
        recent = []
        for change in changes or []:
            if change.get("organization") == org and change.get("service") == service and change.get("environment") == env and type(change.get("timestamp")) is int and 0 <= latest.timestamp - change["timestamp"] <= 86400:
                recent.append({"type": change.get("type"), "identifier": change.get("identifier"), "timestamp": change["timestamp"], "interpretation": "temporal association only; causation not established"})
        findings.append({"organization": org, "service": service, "environment": env, "category": category, "metric": metric, "unit": unit, "detected_at": latest.timestamp, "classification": status, "baseline": {"median": baseline, "mad": mad, "sample_count": len(history)}, "supporting_metrics": [asdict(latest)], "affected_dependency": dependency, "threshold": limit, "forecast": prediction, "slo_impact": "not evaluated for this metric", "recent_changes": recent, "recommendation": action, "approval_required": True, "intervention_status": "NOT_RECORDED", "verified_customer_impact_reduction": False})
    return findings


def evaluate_slo(good: int, total: int, objective: float) -> dict:
    if type(good) is not int or type(total) is not int or good < 0 or total < good or not 0 < objective < 1:
        raise ValueError("Invalid SLO counts or objective")
    if total == 0:
        return {"status": "INSUFFICIENT_DATA", "good": good, "total": total}
    error_rate = (total - good) / total
    budget = 1 - objective
    return {"status": "BREACHED" if good / total < objective else "WITHIN_OBJECTIVE", "good": good, "total": total, "sli": good / total, "objective": objective, "error_budget_fraction": budget, "budget_consumption_ratio": error_rate / budget, "burn_rate": error_rate / budget}
