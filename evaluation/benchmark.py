"""Synthetic benchmark v1. Run: python -m evaluation.benchmark.

The data is generated deterministically from fixed scenario specifications; no
model call, network access, or customer data is used. Held-out variants are
reported separately; templates are shared, so this is not an independent test
of generalization to unseen failure mechanisms.
"""
from __future__ import annotations
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from sre_agent.agent import analyze

# Category, exception, causal label, code, remediation, regression test.
SPECS = [
    ("python", "KeyError", "missing key", "return data['amount']", "validate missing amount", "missing amount returns validation error"),
    ("java", "java.lang.NullPointerException", "null value", "return account.email();", "reject missing account", "missing account is handled"),
    ("graphql", "TypeError", "undefined resolver value", "return user.email;", "handle absent user", "query absent user"),
    ("node", "TypeError", "undefined object", "return user.name;", "check user exists", "missing user response"),
    ("timeout", "TimeoutError", "dependency timeout", "return upstream.fetch()", "bound dependency timeout", "inject upstream timeout"),
    ("database", "OperationalError", "database connection", "return db.query(sql)", "restore database connectivity", "simulate connection failure"),
    ("dependency", "ConnectionError", "dependency connection", "return cache.get(key)", "handle unavailable cache", "simulate cache outage"),
    ("memory", "MemoryError", "unbounded cache", "cache.append(item)", "bound cache size", "sustained traffic memory test"),
    ("configuration", "ValueError", "invalid configuration", "return int(config['port'])", "validate configuration", "invalid port rejected at startup"),
    ("deployment", "RuntimeError", "deployment regression", "return old_contract(payload)", "restore compatible contract", "mixed version contract test"),
]

def scenarios():
    cases = []
    for category, exc, cause, code, fix, test in SPECS:
        for variant in range(10):
            name = f"{category}_{variant:02d}"
            is_java = category == "java"
            is_node = category in ("node", "graphql")
            path = f"src/{name}.{'java' if is_java else 'js' if is_node else 'py'}"
            function = "run"
            source = f"// synthetic fixture\nvoid run() {{\n  {code}\n}}\n" if is_java else (f"// synthetic fixture\nfunction run() {{\n  {code}\n}}\n" if is_node else f"# synthetic fixture\ndef run():\n    {code}\n")
            if is_java:
                log = f"{exc}: synthetic incident {variant}\n    at example.Service.run({name}.java:3)"
            elif is_node:
                stack = [f"{exc}: synthetic incident {variant}", f"    at run (/srv/app/{path}:3:5)"]
                log = json.dumps({"errors": [{"message": f"synthetic incident {variant}", "extensions": {"exception": {"name": exc, "stacktrace": stack}}}]}) if category == "graphql" else "\n".join(stack)
            else:
                log = f'Traceback (most recent call last):\n  File "/srv/app/{path}", line 3, in run\n    {code}\n{exc}: synthetic incident {variant}'
            cases.append({"id": name, "split": "development" if variant < 6 else "held_out", "category": category, "input_logs": log, "repository_fixture": {path: source}, "expected_root_cause": cause, "expected_file": path, "expected_function": "example.Service.run" if is_java else function, "expected_line": 3, "expected_remediation": fix, "expected_regression_tests": test, "expected_regression": category == "deployment"})
    return cases

def evaluate(cases):
    rows = []
    for case in cases:
        with tempfile.TemporaryDirectory() as tmp:
            for path, content in case["repository_fixture"].items():
                dest = Path(tmp) / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")
            try:
                # Fixtures contain no Git history; do not shell out for blame.
                with patch("sre_agent.locator._git", return_value=None):
                    report = analyze(case["input_logs"], tmp, use_llm=False, record=False)
                result = report.to_dict()
                loc = result["fix_location"]
                # Conservative string match: a descriptive label must actually appear.
                rows.append({"id": case["id"], "category": case["category"], "file": loc["file"] == case["expected_file"], "function": loc["function"] == case["expected_function"], "line": loc["file"] == case["expected_file"] and loc["line"] == case["expected_line"], "root_cause": case["expected_root_cause"] in result["root_cause"].lower(), "evidence": bool(result.get("evidence")), "inconclusive": result.get("classification") == "INCONCLUSIVE", "regression": (result["history"]["verdict"] == "regression") == case["expected_regression"], "remediation": case["expected_remediation"] in result["permanent_fix"]["description"].lower(), "error": None})
            except Exception as exc:
                rows.append({"id": case["id"], "category": case["category"], "file": False, "function": False, "line": False, "root_cause": False, "evidence": False, "inconclusive": True, "regression": not case["expected_regression"], "remediation": False, "error": type(exc).__name__})
    n = len(rows)
    metrics = {key: {"numerator": sum(bool(r[key]) for r in rows), "denominator": n} for key in ("file", "function", "line", "root_cause", "evidence", "inconclusive", "regression", "remediation")}
    # No negative or abstention-ground-truth examples are present: a rate cannot be estimated.
    metrics["false_positive_rate"] = {"numerator": None, "denominator": 0, "reason": "No negative controls"}
    metrics["false_negative_rate"] = {"numerator": sum(r["inconclusive"] for r in rows), "denominator": n, "definition": "abstentions on positive scenarios"}
    return {"count": n, "metrics": metrics, "cases": rows}

def main():
    cases = scenarios()
    output = {"benchmark_version": "1.0", "mode": "deterministic heuristic; model disabled", "development": evaluate([x for x in cases if x["split"] == "development"]), "held_out": evaluate([x for x in cases if x["split"] == "held_out"])}
    dest = Path("docs/evaluation/evaluation_results.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: output[key]["metrics"] for key in ("development", "held_out")}, indent=2))

if __name__ == "__main__":
    main()
