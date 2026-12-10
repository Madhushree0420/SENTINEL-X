import os
import sys
import pytest
import json

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agents.coordinator import SecurityCoordinatorAgent, SecurityAction, IncidentReport
from agents.incident_reporter import IncidentReportingAgent
from agents.collaboration import InterZoneCollaborativeProtocol, CollaborativeThreatAlert

def test_security_coordinator_dispatch():
    """Test autonomous guard dispatch and lockdown rules for high/critical threats."""
    coordinator = SecurityCoordinatorAgent()

    # Test Critical Breach
    actions = coordinator.evaluate_threat_and_dispatch(
        person_id="P1",
        current_zone="zone_c",
        current_camera="Camera_C1",
        risk_score=85.0,
        risk_level="CRITICAL",
        event_type="RESTRICTED_AREA_INTRUSION",
        xai_driver="Server Vault Boundary Breach",
        forecast_next_zone="zone_c_vault",
        forecast_eta=3.0
    )

    assert len(actions) >= 2
    types = [a.action_type for a in actions]
    assert "DISPATCH_GUARD" in types
    assert "LOCK_PORTAL" in types
    assert actions[0].urgency == "IMMEDIATE"

def test_collaborative_protocol_multi_zone_escalation():
    """Test cross-zone consensus and score multiplier."""
    collab = InterZoneCollaborativeProtocol()

    # Observation 1 in Zone A
    alert1 = collab.register_peer_observation(
        zone_id="zone_a",
        person_id="P7",
        risk_score=50.0,
        event_type="LOITERING_DETECTED",
        timestamp="10:00:00"
    )
    assert alert1.aggregated_risk_score == 50.0
    assert alert1.consensus_level == "MONITORING"

    # Observation 2 in Zone B (suspicious behavior in 2nd zone escalates risk)
    alert2 = collab.register_peer_observation(
        zone_id="zone_b",
        person_id="P7",
        risk_score=60.0,
        event_type="ERRATIC_PACING",
        timestamp="10:05:00"
    )
    # Multi-zone multiplier applied
    assert alert2.aggregated_risk_score > 60.0
    assert "zone_a" in alert2.threat_trajectory
    assert "zone_b" in alert2.threat_trajectory

def test_incident_reporter_markdown_and_json(tmp_path):
    """Test automated markdown and JSON briefing generation."""
    export_dir = str(tmp_path / "test_reports")
    reporter = IncidentReportingAgent(export_dir=export_dir)

    events = [
        {
            "timestamp": "10:10:00",
            "zone_id": "zone_a",
            "camera_id": "Camera_A1",
            "event_type": "LOITERING_DETECTED",
            "risk_score": 65.0,
            "risk_level": "HIGH"
        }
    ]

    report = reporter.generate_incident_report(
        person_id="P9",
        events=events,
        xai_summary={"primary_threat_driver": "Stationary Dwell", "natural_language_summary": "Subject loitered."}
    )

    assert isinstance(report, IncidentReport)
    assert report.person_id == "P9"
    assert os.path.exists(os.path.join(export_dir, f"{report.incident_id}.md"))
    assert os.path.exists(os.path.join(export_dir, f"{report.incident_id}.json"))
    
    with open(os.path.join(export_dir, f"{report.incident_id}.md"), "r", encoding="utf-8") as f:
        content = f.read()
        assert "Security Incident Briefing" in content
        assert "P9" in content
