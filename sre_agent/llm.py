"""Strict, observable model boundary; failed responses never become diagnoses."""
from __future__ import annotations
import json
import logging
import os
from dataclasses import dataclass
from typing import Any
from .security import production_mode, redact

logger = logging.getLogger(__name__)
LEVELS = {"CONFIRMED", "PROBABLE", "HYPOTHESIS", "INCONCLUSIVE"}

@dataclass(frozen=True)
class DiagnosticResponse:
    result: dict[str, Any] | None
    status: str
    provider: str
    model: str
    model_version: str | None = None

def validate_diagnostic(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Response must be a JSON object")
    required = {"summary", "root_cause", "classification", "evidence", "fix_location", "immediate_mitigation", "permanent_fix"}
    if set(value) != required:
        raise ValueError("Unexpected or missing diagnostic fields")
    if value["classification"] not in LEVELS:
        raise ValueError("Invalid evidence classification")
    if any(not isinstance(value[k], str) for k in ("summary", "root_cause", "immediate_mitigation")):
        raise ValueError("Diagnostic text fields must be strings")
    evidence = value["evidence"]
    if not isinstance(evidence, list) or not all(isinstance(e, str) and e.strip() for e in evidence):
        raise ValueError("Evidence must be a list of nonempty references")
    if value["classification"] != "INCONCLUSIVE" and not evidence:
        raise ValueError("Actionable diagnosis requires evidence")
    location, fix = value["fix_location"], value["permanent_fix"]
    if not isinstance(location, dict) or set(location) != {"file", "line", "function", "reason"}:
        raise ValueError("Invalid fix location")
    if not all(isinstance(location[k], str) for k in ("file", "function", "reason")) or type(location["line"]) is not int or location["line"] < 0:
        raise ValueError("Invalid location field types")
    if not isinstance(fix, dict) or set(fix) != {"description", "patch", "tests", "prevention"} or not all(isinstance(v, str) for v in fix.values()):
        raise ValueError("Invalid remediation fields")
    return value

def ask_json(system: str, user: str, max_tokens: int = 2500) -> DiagnosticResponse:
    model = os.getenv("SRE_MODEL", "claude-sonnet-5-5")
    def failure(status: str) -> DiagnosticResponse:
        logger.warning("model_analysis status=%s provider=anthropic model=%s", status, model)
        return DiagnosticResponse(None, status, "anthropic", model)
    if production_mode():
        return failure("production_disabled")
    if not os.getenv("ANTHROPIC_API_KEY"):
        return failure("not_configured")
    try:
        import anthropic
    except ImportError:
        return failure("provider_unavailable")
    try:
        client = anthropic.Anthropic(timeout=15.0, max_retries=0)
        user = redact(user, mask_pii=os.getenv("SRE_MASK_PII", "false").lower() == "true")
        msg = client.messages.create(model=model, max_tokens=max_tokens, system=system, messages=[{"role": "user", "content": user}])
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        result = validate_diagnostic(json.loads(text))
        if any(reference not in user for reference in result["evidence"]):
            raise ValueError("Evidence references must quote supplied observations")
        return DiagnosticResponse(result, "success", "anthropic", model, getattr(msg, "model", None))
    except (json.JSONDecodeError, ValueError, TypeError):
        return failure("invalid_response")
    except Exception as exc:
        return failure("timeout" if "timeout" in type(exc).__name__.lower() else "provider_error")
