import os
import sys
import pytest
import numpy as np
import cv2

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from behaviour.feature_extractor import BehaviourFeatures
from behaviour.anomaly_detector import AnomalyResult
from risk.risk_scorer import RiskAssessment
from xai.explainer import RiskExplainer, XAIExplanationReport, FeatureContribution
from xai.heatmap_generator import SpatialHeatmapGenerator
from servers.zone_server import ZoneServer
from fastapi.testclient import TestClient

def test_risk_explainer_attribution():
    """Test XAI attribution decomposition and narrative generation."""
    explainer = RiskExplainer()

    # Create high-risk features: 18s loiter near restricted zone
    features = BehaviourFeatures(
        person_id="P1",
        camera_id="Camera_A1",
        zone_id="zone_a",
        timestamp="10:00:00",
        x=200, y=200, width=50, height=120,
        center_x=225, center_y=260,
        loitering_duration=18.0,
        movement_speed=15.0,
        distance_to_restricted_zone=0.0,
        direction_changes=3,
        pacing_count=2,
        previous_events_count=2
    )

    anomaly = AnomalyResult(
        is_anomaly=True,
        event_type="RESTRICTED_AREA_INTRUSION",
        ml_anomaly_score=-0.88,
        confidence=0.92,
        detected_traits=["vault_breach"]
    )

    risk = RiskAssessment(
        risk_score=85.0,
        risk_level="CRITICAL",
        breakdown={"loiter_pts": 30.0, "restr_pts": 40.0},
        explanations=["Restricted breach", "Loitering"]
    )

    report = explainer.explain(features, anomaly, risk, previous_events_count=2)

    assert isinstance(report, XAIExplanationReport)
    assert report.person_id == "P1"
    assert report.risk_level == "CRITICAL"
    assert len(report.contributions) >= 4
    
    # Verify primary threat driver is identified
    assert "Restricted Zone Proximity" in report.primary_threat_driver or "Stationary Dwell Duration" in report.primary_threat_driver
    assert len(report.natural_language_summary) > 20
    assert "DISPATCH" in report.recommended_action or "SECURITY" in report.recommended_action

    # Verify percentages sum to ~100%
    total_pct = sum(c.percentage_weight for c in report.contributions)
    assert 99.0 <= total_pct <= 101.0

def test_spatial_heatmap_generator():
    """Test Gaussian density heatmap splatting and saliency maps."""
    gen = SpatialHeatmapGenerator()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)

    # Path lingering around (320, 240)
    coords = [(320.0 + np.random.randn(), 240.0 + np.random.randn()) for _ in range(30)]

    heatmap_frame = gen.generate_trajectory_heatmap(frame, coords, kernel_radius=25)
    assert heatmap_frame.shape == (480, 640, 3)
    assert np.max(heatmap_frame) > 0  # Heatmap applied non-zero pixels

    # Saliency overlay
    sal_frame = gen.generate_feature_saliency_overlay(
        frame=heatmap_frame,
        box=[300, 200, 350, 300],
        risk_score=75.0,
        primary_feature="Restricted Zone Proximity"
    )
    assert sal_frame.shape == (480, 640, 3)

    # Base64 encoding
    b64_str = gen.encode_image_to_base64(sal_frame)
    assert isinstance(b64_str, str)
    assert len(b64_str) > 50

def test_zone_server_xai_endpoint(tmp_path):
    """Test FastAPI ZoneServer XAI explanation endpoint."""
    db_dir = str(tmp_path / "zone_xai_db")
    server = ZoneServer(
        zone_id="zone_a",
        port=8001,
        peer_ports=[8002, 8003],
        camera_ids=["Camera_A1"],
        db_dir=db_dir
    )

    # Log an event for person P5
    server.event_db.log_event(
        person_id="P5",
        camera_id="Camera_A1",
        zone_id="zone_a",
        timestamp="10:05:00",
        x=150, y=200, width=60, height=140,
        event_type="LOITERING_DETECTED",
        confidence=0.88,
        risk_score=72.0,
        risk_level="HIGH",
        risk_breakdown={"loiter_pts": 35.0}
    )

    client = TestClient(server.app)
    resp = client.get("/api/v1/persons/P5/explanation")

    assert resp.status_code == 200
    data = resp.json()
    assert data["person_id"] == "P5"
    assert data["zone_id"] == "zone_a"
    assert "primary_threat_driver" in data
    assert "feature_contributions" in data
    assert len(data["feature_contributions"]) > 0
    assert "natural_language_summary" in data
    assert "recommended_action" in data
