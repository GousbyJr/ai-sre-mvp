"""Generate local JSON, spreadsheet-safe CSV, PDF and HTML pilot reports."""
from __future__ import annotations
import csv
import json
from html import escape
from pathlib import Path
from .pilot import Measurement, Pilot, roi, summarize

def build_report(document: dict) -> dict:
    pilot = Pilot(**document["pilot"])
    measurements = [Measurement(**m) for m in document.get("measurements", [])]
    report = summarize(pilot, measurements, document.get("prevention"))
    report["roi"] = roi(document.get("roi_inputs", {}))
    report["unified_risk"] = document.get("unified_risk", [])
    report["report_status"] = "LOCAL_DRAFT_UNVERIFIED"
    return report

def _cell(value) -> str:
    text = str(value if value is not None else "")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text

def write_csv(path: Path, report: dict) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "metric", "value", "unit", "origin", "evidence", "population", "method"])
        for period, metrics in report["measurements"].items():
            for name, item in sorted(metrics.items()):
                writer.writerow([_cell(value) for value in (period, name, item["value"], item["unit"], item["origin"], item["evidence"], item["population"], item["method"])])

def render_html(report: dict) -> str:
    pilot = report["pilot"]
    rows = []
    for period, metrics in report["measurements"].items():
        for name, item in sorted(metrics.items()):
            rows.append("<tr>" + "".join("<td>" + escape(str(x)) + "</td>" for x in (period, name, item["value"], item["unit"], item["origin"], item["evidence"])) + "</tr>")
    return "<!doctype html><html lang='en'><meta charset='utf-8'><title>Pilot value report</title><style>body{font:15px system-ui;margin:2rem;max-width:1100px;color:#1b2940}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd4e0;padding:.4rem;text-align:left}pre{white-space:pre-wrap}</style><h1>Pilot value report</h1><p>Local draft - evidence and customer assumptions require review. Missing results are not zero.</p><h2>Organization and scope</h2><p>" + escape(pilot["organization"]) + " | " + escape(pilot["start"]) + " to " + escape(pilot["end"]) + "</p><h2>Baseline and pilot measurements</h2><table><tr><th>Period</th><th>Metric</th><th>Value</th><th>Unit</th><th>Origin</th><th>Evidence</th></tr>" + "".join(rows) + "</table><h2>ROI and sensitivity</h2><pre>" + escape(json.dumps(report["roi"], indent=2)) + "</pre><h2>Prevention stages</h2><pre>" + escape(json.dumps(report["prevention"], indent=2)) + "</pre><h2>Unified risk input</h2><pre>" + escape(json.dumps(report["unified_risk"], indent=2)) + "</pre><p>Verified outcomes must be independently evidenced. No prevented outage or attack is inferred.</p></html>"

def write_pdf(path: Path, report: dict) -> None:
    try:
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
    except ImportError as exc:
        raise RuntimeError("PDF export requires the optional reportlab dependency: pip install -e '.[reports]'") from exc
    styles = getSampleStyleSheet()
    story = [Paragraph("Pilot value report", styles["Title"]), Paragraph("LOCAL DRAFT - independently review evidence and assumptions", styles["Normal"]), Spacer(1, 12), Paragraph(escape(report["pilot"]["organization"]), styles["Heading2"]), Paragraph(f"Pilot: {escape(report['pilot']['start'])} to {escape(report['pilot']['end'])}", styles["Normal"]), Paragraph("Missing values are not zero. Alerts are not prevented incidents or attacks.", styles["Normal"]), Spacer(1, 12), Paragraph("Baseline and pilot measurements", styles["Heading2"])]
    rows = [[Paragraph(x, styles["BodyText"]) for x in ("Period", "Metric", "Value", "Origin / evidence")]]
    for period, metrics in report["measurements"].items():
        for name, item in sorted(metrics.items()):
            rows.append([Paragraph(escape(str(x)), styles["BodyText"]) for x in (period, name.replace("_", " "), f"{item['value']} {item['unit']}", f"{item['origin']}: {item['evidence']}")])
    empty = len(rows) == 1
    if empty: rows.append([Paragraph("No measurements supplied", styles["BodyText"]), "", "", ""])
    table = LongTable(rows, colWidths=[.7*inch, 1.8*inch, 1.1*inch, 3.1*inch], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf0f8")), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#ccd4e0")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    if empty: table.setStyle(TableStyle([("SPAN", (0, 1), (-1, 1))]))
    story += [table, Spacer(1, 12), Paragraph("Financial outcome", styles["Heading2"])]
    value = report["roi"]
    if value["status"] == "NOT_AVAILABLE":
        story.append(Paragraph("ROI unavailable. Missing inputs: " + escape(", ".join(value["missing"]).replace("_", " ")) + ".", styles["BodyText"]))
    else:
        story.append(Paragraph(escape(value["classification"].replace("_", " ")) + ": " + escape(value["method"]), styles["BodyText"]))
        for label, scenario in [("Base", value["base"]), *value["sensitivity"].items()]:
            story.append(Paragraph(escape(f"{label.replace('_', ' ')}: labor benefit {scenario['labor_benefit']:.2f}; costs {scenario['costs']:.2f}; net {scenario['net_benefit']:.2f}; ROI {scenario['roi'] if scenario['roi'] is not None else 'unavailable'}"), styles["BodyText"]))
        for key, datum in value["inputs"].items():
            story.append(Paragraph(escape(f"{key.replace('_', ' ')}: {datum['value']} ({datum['origin']}; evidence: {datum['evidence']})"), styles["BodyText"]))
    story += [Spacer(1, 12), Paragraph("Prevention and verification", styles["Heading2"])]
    for name, item in report["prevention"].items():
        text = f"{name.replace('_', ' ')}: " + (f"{item['value']} ({item['origin']}; evidence: {item['evidence']})" if item else "not supplied")
        story.append(Paragraph(escape(text), styles["BodyText"]))
    story += [Spacer(1, 12), Paragraph("Remaining risks and next steps", styles["Heading2"]), Paragraph("Review source evidence, missing metrics, outstanding security review, customer impact and assumptions before making a value claim. No outage or attack savings are inferred.", styles["BodyText"])]
    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(7.9*inch, .45*inch, f"Local draft | Page {doc.page}")
    SimpleDocTemplate(str(path), pagesize=(8.5*inch, 11*inch), leftMargin=.9*inch, rightMargin=.9*inch, topMargin=.7*inch, bottomMargin=.7*inch).build(story, onFirstPage=footer, onLaterPages=footer)

def export(document: dict, destination: Path) -> dict:
    report = build_report(document)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "pilot-report.json").write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    write_csv(destination / "pilot-report.csv", report)
    (destination / "pilot-report.html").write_text(render_html(report), encoding="utf-8")
    write_pdf(destination / "pilot-report.pdf", report)
    return report
