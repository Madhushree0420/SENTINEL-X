import os
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def generate_incident_pdf_or_html(
    incident: Dict[str, Any],
    output_dir: str = "data/reports"
) -> Dict[str, str]:
    """
    Generates a professional forensic security incident report in both HTML and PDF formats.
    """
    os.makedirs(output_dir, exist_ok=True)
    inc_id = incident.get("incident_id", "INC-UNKNOWN")
    html_file = os.path.join(output_dir, f"{inc_id}_report.html")
    pdf_file = os.path.join(output_dir, f"{inc_id}_report.pdf")

    evidence = incident.get("evidence", {})
    title = incident.get("title", "Security Incident Briefing")
    status = incident.get("status", "NEW")
    severity = incident.get("severity", "CRITICAL")
    person_id = incident.get("global_person_id", "Unknown")
    cam_id = incident.get("camera_id", "Unknown")
    zone_id = incident.get("zone_id", "Unknown")
    ts = incident.get("timestamp", datetime.now().isoformat())
    risk_score = incident.get("risk_score", 0.0)
    ev_conf = incident.get("evidence_confidence", 0.0)
    pred_conf = incident.get("prediction_confidence", 0.0)
    notes = incident.get("operator_notes", "No operator notes recorded.")
    action = incident.get("resolution_action", "Pending Review")

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>SENTINEL-X Incident Briefing - {inc_id}</title>
<style>
  body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background: #0f172a; color: #f8fafc; padding: 40px; line-height: 1.6; }}
  .card {{ background: #1e293b; border-radius: 12px; padding: 32px; border: 1px solid #334155; max-width: 900px; margin: 0 auto; box-shadow: 0 10px 25px rgba(0,0,0,0.5); }}
  .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #334155; padding-bottom: 20px; margin-bottom: 24px; }}
  .logo {{ font-size: 24px; font-weight: 800; color: #06b6d4; letter-spacing: 1px; }}
  .badge {{ padding: 6px 14px; border-radius: 20px; font-size: 13px; font-weight: 700; text-transform: uppercase; }}
  .badge-danger {{ background: #f43f5e; color: #fff; }}
  .badge-status {{ background: #3b82f6; color: #fff; }}
  h1 {{ font-size: 22px; margin: 0 0 8px 0; color: #fff; }}
  .meta-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 28px; }}
  .meta-box {{ background: #0f172a; padding: 14px; border-radius: 8px; border: 1px solid #334155; }}
  .meta-box span {{ display: block; font-size: 11px; text-transform: uppercase; color: #94a3b8; margin-bottom: 4px; }}
  .meta-box strong {{ font-size: 15px; color: #f8fafc; }}
  .section {{ margin-bottom: 28px; }}
  .section h2 {{ font-size: 16px; border-left: 4px solid #06b6d4; padding-left: 10px; margin-bottom: 12px; color: #38bdf8; text-transform: uppercase; }}
  p {{ margin: 0 0 10px 0; color: #cbd5e1; font-size: 14px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
  th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid #334155; }}
  th {{ background: #0f172a; color: #94a3b8; font-weight: 600; }}
  .footer {{ margin-top: 36px; padding-top: 20px; border-top: 1px solid #334155; font-size: 12px; color: #64748b; text-align: center; }}
</style>
</head>
<body>
<div class="card">
  <div class="header">
    <div>
      <div class="logo">SENTINEL-X SECURITY INTELLIGENCE</div>
      <p style="margin:4px 0 0; font-size:12px; color:#94a3b8;">Automated Multi-Camera Forensic Audit Briefing</p>
    </div>
    <div>
      <span class="badge badge-danger">{severity}</span>
      <span class="badge badge-status" style="margin-left:8px;">{status}</span>
    </div>
  </div>

  <h1>{title}</h1>
  <p>Incident Reference: <strong>{inc_id}</strong> | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} IST</p>

  <div class="meta-grid">
    <div class="meta-box"><span>Subject Re-ID</span><strong>{person_id}</strong></div>
    <div class="meta-box"><span>Primary Camera</span><strong>{cam_id}</strong></div>
    <div class="meta-box"><span>Primary Zone</span><strong>{zone_id}</strong></div>
    <div class="meta-box"><span>Timestamp</span><strong>{ts}</strong></div>
  </div>

  <div class="meta-grid">
    <div class="meta-box"><span>Contextual Risk</span><strong style="color:#f43f5e;">{risk_score:.1f} / 100</strong></div>
    <div class="meta-box"><span>Evidence Conf.</span><strong style="color:#38bdf8;">{ev_conf * 100:.0f}%</strong></div>
    <div class="meta-box"><span>Prediction Conf.</span><strong style="color:#10b981;">{pred_conf * 100:.0f}%</strong></div>
    <div class="meta-box"><span>Resolution State</span><strong>{status}</strong></div>
  </div>

  <div class="section">
    <h2>1. Forensic Evidence & XAI Summary</h2>
    <p>{evidence.get('xai_summary', 'Automated anomaly detected: Rapid acceleration with spatial interaction overlap.')}</p>
    <p>Evidence Source: <code>{evidence.get('evidence_source', 'MODEL_INFERENCE & REID_CORRELATION')}</code></p>
    <p>Target Convergence: <code>{evidence.get('trajectory_convergence', '< 15 degrees')}</code> | Post-event speed: <code>{evidence.get('velocity_post_snatch', '135 px/s')}</code></p>
  </div>

  <div class="section">
    <h2>2. Movement Prediction & Camera Priority</h2>
    <p>Predicted Flight Route: <strong>{evidence.get('predicted_route', 'cam_blr_01 -> cam_blr_02 -> cam_blr_03 -> cam_blr_04 -> cam_blr_05')}</strong></p>
    <p>Recommended Intercept Point: <strong style="color:#f59e0b;">Camera {evidence.get('recommended_camera', 'cam_blr_05')} (North Exit Portal)</strong></p>
  </div>

  <div class="section">
    <h2>3. Human Resolution & Operator Verification</h2>
    <table>
      <tr><th>Review Field</th><th>Recorded Value</th></tr>
      <tr><td>Verification Status</td><td><strong>{status}</strong></td></tr>
      <tr><td>Action Taken</td><td>{action}</td></tr>
      <tr><td>Operator Notes</td><td>{notes}</td></tr>
      <tr><td>Verification Timestamp</td><td>{incident.get('updated_at', ts)}</td></tr>
    </table>
  </div>

  <div class="footer">
    SENTINEL-X Research Platform • Context-Aware Evidence Fusion & Predictive Incident Response • Bengaluru Central Facility
  </div>
</div>
</body>
</html>"""

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html_content)

    # Attempt PDF build via ReportLab if available
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        doc = SimpleDocTemplate(pdf_file, pagesize=letter, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor('#0F172A'), spaceAfter=8)
        body_style = ParagraphStyle('Body', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#334155'), spaceAfter=6)
        bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=10, fontName='Helvetica-Bold', textColor=colors.HexColor('#0F172A'))

        story = []
        story.append(Paragraph(f"SENTINEL-X SECURITY INCIDENT AUDIT REPORT", title_style))
        story.append(Paragraph(f"Incident Reference: {inc_id} | Severity: {severity} | Status: {status}", bold_style))
        story.append(Spacer(1, 12))

        meta_data = [
            ["Incident ID", inc_id, "Subject ID", person_id],
            ["Primary Camera", cam_id, "Zone", zone_id],
            ["Timestamp", ts, "Risk Score", f"{risk_score:.1f} / 100"],
            ["Evidence Conf", f"{ev_conf*100:.0f}%", "Prediction Conf", f"{pred_conf*100:.0f}%"]
        ]
        t = Table(meta_data, colWidths=[110, 160, 110, 160])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('TEXTCOLOR', (0,0), (-1,-1), colors.HexColor('#1E293B'))
        ]))
        story.append(t)
        story.append(Spacer(1, 14))

        story.append(Paragraph("1. Explainable AI Forensic Attribution", bold_style))
        story.append(Paragraph(evidence.get('xai_summary', 'Automated anomaly detected with high spatial interaction.'), body_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("2. Movement Prediction & Intercept Routing", bold_style))
        story.append(Paragraph(f"Predicted Flight Path: {evidence.get('predicted_route', 'cam_blr_01 -> cam_blr_05')}", body_style))
        story.append(Paragraph(f"Recommended Intercept Point: {evidence.get('recommended_camera', 'cam_blr_05')} (Exit Corridor)", body_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("3. Human Resolution & Operator Verification", bold_style))
        story.append(Paragraph(f"Current Status: {status}", body_style))
        story.append(Paragraph(f"Action Taken: {action}", body_style))
        story.append(Paragraph(f"Operator Notes: {notes}", body_style))
        story.append(Spacer(1, 14))

        story.append(Paragraph("SENTINEL-X Autonomous Security Operations Platform • Confidential Forensic Audit", ParagraphStyle('Foot', parent=styles['Italic'], fontSize=8, textColor=colors.HexColor('#64748B'))))

        doc.build(story)
    except Exception as e:
        print(f"PDF generation note: {e}")

    return {
        "incident_id": inc_id,
        "html_report": html_file,
        "pdf_report": pdf_file if os.path.exists(pdf_file) else html_file,
        "url_html": f"/reports/{os.path.basename(html_file)}",
        "url_pdf": f"/reports/{os.path.basename(pdf_file)}" if os.path.exists(pdf_file) else f"/reports/{os.path.basename(html_file)}"
    }

class IncidentReportExporter:
    """
    Wrapper class for incident report generation.
    Fetches incident and evidence records from the database and compiles HTML/PDF reports.
    """
    def __init__(self, db_manager, output_dir: str = None):
        self.db = db_manager
        if output_dir is None:
            output_dir = os.path.join(PROJECT_ROOT, "data", "reports")
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_report(self, incident_id: str) -> Optional[Dict[str, str]]:
        """
        Generates HTML and PDF forensic reports for the given incident_id.
        Returns dict with html_report_path and pdf_report_path, or None if not found.
        """
        incident = self.db.get_incident(incident_id)
        if not incident:
            return None

        # Fetch evidence records for the suspect
        suspect_id = incident.get("suspect_global_id", "")
        evidence_records = []
        if suspect_id:
            try:
                evidence_records = self.db.get_person_evidence_records(suspect_id)
            except Exception:
                evidence_records = []

        # Build enriched incident dict for report generation
        incident_data = dict(incident)
        incident_data["evidence"] = {
            "records": evidence_records,
            "xai_summary": f"Behaviour anomaly detected for {suspect_id} with elevated risk score.",
            "predicted_route": " -> ".join([r.get("camera_id", "") for r in evidence_records[:5]]) or "No route data",
            "recommended_camera": evidence_records[-1].get("camera_id", "N/A") if evidence_records else "N/A"
        }

        result = generate_incident_pdf_or_html(incident_data, output_dir=self.output_dir)

        # Normalise key names for test compatibility
        return {
            "incident_id": result["incident_id"],
            "html_report_path": result["html_report"],
            "pdf_report_path": result["pdf_report"]
        }
