import os
import json
from typing import List, Dict, Tuple, Optional, Any
from datetime import datetime
from agents.coordinator import SecurityAction, IncidentReport

class IncidentReportingAgent:
    """
    Automated Incident Reporting & Security Intelligence Synthesizer.
    Compiles multi-camera sighting timelines, XAI explanations, risk trajectories,
    and action logs into executive-ready incident briefing reports.
    """
    def __init__(self, export_dir: str = "data/reports"):
        self.export_dir = export_dir
        os.makedirs(self.export_dir, exist_ok=True)

    def generate_incident_report(
        self,
        person_id: str,
        events: List[Dict[str, Any]],
        xai_summary: Optional[Dict[str, Any]] = None,
        forecast_info: Optional[Dict[str, Any]] = None,
        actions_taken: Optional[List[SecurityAction]] = None
    ) -> IncidentReport:
        """
        Synthesizes raw multi-zone event telemetry into a structured incident report.
        """
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d')}-{person_id}-{len(events):02d}"

        # Determine highest severity
        max_risk = 0.0
        zones_set = set()
        timeline = []

        for e in events:
            r_score = float(e.get("risk_score", 0.0))
            if r_score > max_risk:
                max_risk = r_score
            z_id = e.get("zone_id", "unknown")
            zones_set.add(z_id)
            timeline.append({
                "timestamp": e.get("timestamp", ""),
                "zone_id": z_id,
                "camera_id": e.get("camera_id", ""),
                "event_type": e.get("event_type", "SIGHTING"),
                "risk_score": r_score,
                "risk_level": e.get("risk_level", "LOW")
            })

        if max_risk >= 80.0:
            severity = "CRITICAL"
        elif max_risk >= 60.0:
            severity = "HIGH"
        elif max_risk >= 35.0:
            severity = "MEDIUM"
        else:
            severity = "LOW"

        primary_driver = (
            xai_summary.get("primary_threat_driver", "Routine Movement")
            if xai_summary else "Automated Anomaly Metric"
        )
        xai_narrative = (
            xai_summary.get("natural_language_summary", "Standard behavioral tracking.")
            if xai_summary else "Multi-sensor baseline."
        )

        mitigations = []
        if severity in ["CRITICAL", "HIGH"]:
            mitigations.append("Secure sensitive asset perimeters and review door access badges.")
            mitigations.append("Cross-reference Re-ID biometric signature with restricted personnel database.")
            mitigations.append("Export CCTV footage clips for law enforcement and internal security audit.")
        else:
            mitigations.append("Maintain automated trajectory and dwell tracking.")

        if forecast_info and forecast_info.get("destination_zone"):
            dest = forecast_info["destination_zone"]
            prob = forecast_info.get("probability", 0.0)
            eta = forecast_info.get("estimated_arrival_seconds", 0.0)
            mitigations.append(f"Pre-position security patrol in forecasted zone '{dest}' (Confidence: {prob*100:.0f}%, ETA: {eta}s).")

        evidence_summary = (
            f"Subject [{person_id}] detected across {len(zones_set)} security zone(s) ({', '.join(zones_set)}). "
            f"Maximum risk index recorded at {max_risk:.1f}/100. "
            f"Total flagged events: {len(events)}."
        )

        report = IncidentReport(
            incident_id=incident_id,
            timestamp=now_str,
            severity=severity,
            person_id=person_id,
            zones_involved=list(zones_set),
            timeline=timeline,
            primary_threat_factor=primary_driver,
            xai_justification=xai_narrative,
            recommended_mitigation=mitigations,
            actions_taken=actions_taken or [],
            evidence_summary=evidence_summary
        )

        # Automatically export Markdown and JSON
        self.export_report_markdown(report)
        self.export_report_json(report)

        return report

    def export_report_markdown(self, report: IncidentReport) -> str:
        """Formats the incident report as a GitHub-flavored Markdown briefing."""
        md_path = os.path.join(self.export_dir, f"{report.incident_id}.md")
        
        lines = [
            f"# 🚨 Security Incident Briefing: `{report.incident_id}`",
            f"**Generated At:** {report.timestamp} | **Subject ID:** `{report.person_id}` | **Severity:** **`{report.severity}`**",
            "",
            "---",
            "",
            "## 📋 Executive Summary",
            f"> {report.evidence_summary}",
            "",
            f"**Primary Threat Driver:** `{report.primary_threat_factor}`  ",
            f"**XAI Justification:** {report.xai_justification}",
            "",
            "---",
            "",
            "## 🕒 Sighting Timeline & Cross-Zone Progression",
            "",
            "| Timestamp | Zone | Camera | Detected Event | Risk Score | Level |",
            "|---|---|---|---|---|---|"
        ]

        for item in report.timeline:
            lines.append(f"| `{item['timestamp']}` | `{item['zone_id']}` | `{item['camera_id']}` | `{item['event_type']}` | **{item['risk_score']:.1f}** | `{item['risk_level']}` |")

        lines.extend([
            "",
            "---",
            "",
            "## 🛡️ Autonomous Response Directives Dispatched",
            ""
        ])

        if report.actions_taken:
            for act in report.actions_taken:
                lines.append(f"- **[{act.urgency}] `{act.action_type}`** -> Zone `{act.target_zone}` (`{act.target_camera}`): {act.instruction}")
        else:
            lines.append("- *No automated physical guard dispatch was triggered.*")

        lines.extend([
            "",
            "---",
            "",
            "## ⚡ Recommended Mitigation Steps",
            ""
        ])

        for m in report.recommended_mitigation:
            lines.append(f"1. {m}")

        content = "\n".join(lines)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(content)

        return md_path

    def export_report_json(self, report: IncidentReport) -> str:
        """Exports report as standard JSON."""
        json_path = os.path.join(self.export_dir, f"{report.incident_id}.json")
        data = {
            "incident_id": report.incident_id,
            "timestamp": report.timestamp,
            "severity": report.severity,
            "person_id": report.person_id,
            "zones_involved": report.zones_involved,
            "evidence_summary": report.evidence_summary,
            "primary_threat_factor": report.primary_threat_factor,
            "xai_justification": report.xai_justification,
            "timeline": report.timeline,
            "actions_taken": [
                {
                    "action_id": a.action_id,
                    "action_type": a.action_type,
                    "urgency": a.urgency,
                    "target_zone": a.target_zone,
                    "instruction": a.instruction,
                    "dispatched_at": a.dispatched_at
                }
                for a in report.actions_taken
            ],
            "recommended_mitigation": report.recommended_mitigation
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            
        return json_path
