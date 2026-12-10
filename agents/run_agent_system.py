import os
import sys
import json
import argparse
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agents.coordinator import SecurityCoordinatorAgent
from agents.incident_reporter import IncidentReportingAgent
from agents.collaboration import InterZoneCollaborativeProtocol

def main():
    parser = argparse.ArgumentParser(description="Phase 9: Multi-Agent Security Intelligence CLI")
    parser.add_argument("--person-id", type=str, default="P17", help="Person ID to analyze")
    parser.add_argument("--export-dir", type=str, default="data/reports", help="Directory to save incident briefing")
    args = parser.parse_args()

    print(f"=== [Phase 9] Multi-Agent Security Intelligence System ===")
    print(f"Simulating collaborative security agents for Subject: {args.person_id}...")

    coordinator = SecurityCoordinatorAgent()
    reporter = IncidentReportingAgent(export_dir=args.export_dir)
    collab = InterZoneCollaborativeProtocol()

    # Simulated multi-zone timeline
    timeline_events = [
        {
            "timestamp": "10:02:15",
            "zone_id": "zone_a",
            "camera_id": "Camera_A1",
            "event_type": "LOITERING_DETECTED",
            "risk_score": 52.0,
            "risk_level": "MEDIUM"
        },
        {
            "timestamp": "10:07:45",
            "zone_id": "zone_b",
            "camera_id": "Camera_B1",
            "event_type": "ERRATIC_PACING",
            "risk_score": 68.0,
            "risk_level": "HIGH"
        },
        {
            "timestamp": "10:12:30",
            "zone_id": "zone_c",
            "camera_id": "Camera_C1",
            "event_type": "RESTRICTED_AREA_INTRUSION",
            "risk_score": 88.5,
            "risk_level": "CRITICAL"
        }
    ]

    sys.stdout.reconfigure(encoding='utf-8')
    # Process events through collaborative protocol
    all_actions = []
    print("\n--- [Multi-Agent Consensus & Dispatch Stream] ---")
    for ev in timeline_events:
        alert = collab.register_peer_observation(
            zone_id=ev["zone_id"],
            person_id=args.person_id,
            risk_score=ev["risk_score"],
            event_type=ev["event_type"],
            timestamp=ev["timestamp"]
        )

        actions = coordinator.evaluate_threat_and_dispatch(
            person_id=args.person_id,
            current_zone=ev["zone_id"],
            current_camera=ev["camera_id"],
            risk_score=alert.aggregated_risk_score,
            risk_level=ev["risk_level"],
            event_type=ev["event_type"],
            xai_driver="Restricted Vault Perimeter Breach",
            forecast_next_zone="zone_c_vault",
            forecast_eta=2.5
        )
        all_actions.extend(actions)

        print(f"[{ev['timestamp']}] Agent-{ev['zone_id']} | Event: {ev['event_type']} | Score: {alert.aggregated_risk_score:.1f} ({alert.consensus_level})")
        for a in actions:
            print(f"   └── [DIRECTIVE] [{a.urgency}] {a.action_type} -> {a.instruction}")

    # Generate Incident Briefing Report
    xai_data = {
        "primary_threat_driver": "Restricted Area Intrusion & Erratic Loitering",
        "natural_language_summary": f"Subject [{args.person_id}] breached restricted server vault in zone_c following progressive multi-zone loitering across zone_a and zone_b."
    }
    forecast_data = {
        "destination_zone": "zone_c_vault",
        "probability": 0.85,
        "estimated_arrival_seconds": 2.5
    }

    report = reporter.generate_incident_report(
        person_id=args.person_id,
        events=timeline_events,
        xai_summary=xai_data,
        forecast_info=forecast_data,
        actions_taken=all_actions
    )

    print("\n=======================================================")
    print(f"[OK] Incident Briefing Generated: {report.incident_id}")
    print(f"Markdown Report: {args.export_dir}/{report.incident_id}.md")
    print(f"JSON Audit: {args.export_dir}/{report.incident_id}.json")
    print("=======================================================")

if __name__ == "__main__":
    main()
