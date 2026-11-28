"""Render a local, static dashboard from an already-analyzed snapshot."""
from html import escape

def render_dashboard(result: dict) -> str:
    rows = []
    for finding in result["findings"]:
        prediction = finding["forecast"]
        cells = [finding["organization"], finding["service"], finding["environment"], finding["metric"], finding["classification"], str(finding["supporting_metrics"][0]["value"]), str(finding["baseline"]["median"]), str(prediction.get("estimated_seconds_to_threshold", "unavailable")), finding["affected_dependency"] or "—", finding["recommendation"]]
        rows.append("<tr>" + "".join("<td>" + escape(str(cell)) + "</td>" for cell in cells) + "</tr>")
    slo_rows = []
    for slo in result["slos"]:
        slo_rows.append("<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in (slo["organization"], slo["service"], slo["environment"], slo["indicator"], slo["windows"], slo["multi_window_alert"])) + "</tr>")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><title>Predictive reliability</title><style>body{font:15px system-ui;margin:2rem;color:#18233d}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #ccd4e0;padding:.45rem;text-align:left;vertical-align:top}th{background:#edf2fa}section{overflow-x:auto}p{max-width:80ch}</style><h1>Predictive reliability</h1><p>Local snapshot. Forecasts are uncertain; a warning does not establish a prevented outage. Production changes require human approval.</p><section><h2>Service metrics and emerging risks</h2><table><tr><th>Organization</th><th>Service</th><th>Environment</th><th>Metric</th><th>Status</th><th>Latest</th><th>Baseline median</th><th>Forecast seconds</th><th>Dependency</th><th>Recommended action</th></tr>""" + "".join(rows) + "</table></section><section><h2>SLO and error budgets</h2><table><tr><th>Organization</th><th>Service</th><th>Environment</th><th>Indicator</th><th>Windows</th><th>Multi-window alert</th></tr>" + "".join(slo_rows) + "</table></section><h2>Change evidence</h2><pre>" + escape(str([f["recent_changes"] for f in result["findings"] if f["recent_changes"]])) + "</pre><p>Historical prediction accuracy: " + escape(result["prediction_accuracy"]) + "</p><p>Verified interventions: none recorded. No outage prevention is claimed.</p></html>"
