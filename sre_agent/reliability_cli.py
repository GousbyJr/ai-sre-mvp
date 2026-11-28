"""Run reliability analysis on an explicit JSON telemetry snapshot."""
import argparse
import json
from pathlib import Path
from .reliability import analyze, evaluate_slo, parse_samples
from .reliability_dashboard import render_dashboard

def run(snapshot: dict) -> dict:
    samples = parse_samples(snapshot.get("samples", []))
    findings = analyze(samples, snapshot.get("thresholds", {}), snapshot.get("changes", []))
    slos = []
    for item in snapshot.get("slos", []):
        windows = {name: evaluate_slo(counts["good"], counts["total"], item["objective"]) for name, counts in item["windows"].items()}
        slos.append({"organization": item["organization"], "service": item["service"], "environment": item["environment"], "indicator": item["indicator"], "windows": windows, "multi_window_alert": all(windows.get(name, {}).get("burn_rate", 0) >= item.get("burn_rate_threshold", 2) for name in ("short", "long"))})
    return {"findings": findings, "slos": slos, "prediction_accuracy": "NOT_AVAILABLE: no outcome observations", "verified_interventions": [], "note": "Recommendations require human review; no production action was taken."}

def main():
    parser = argparse.ArgumentParser(description="Analyze a local telemetry JSON snapshot")
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--html", type=Path, help="write a local static dashboard")
    args = parser.parse_args()
    result = run(json.loads(args.snapshot.read_text(encoding="utf-8")))
    if args.html:
        args.html.write_text(render_dashboard(result), encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))

if __name__ == "__main__":
    main()
