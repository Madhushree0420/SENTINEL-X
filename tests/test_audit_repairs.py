import os
import sys
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from dashboard.app import app
from database.db_manager import DatabaseManager
from prediction.zone_forecaster import ZoneTransitionForecaster
from evidence.evidence_fusion import EvidenceFusionEngine, ReIDMatchStatus

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def db():
    return DatabaseManager("data/surveillance.db")

def test_evidence_card_consolidation_endpoint(client):
    """
    Phase 13 Test: Consolidated Predictive Security Evidence Card must return
    all 17 required forensic fields.
    """
    response = client.get("/api/v1/evidence/card?incident_id=SX-0042")
    assert response.status_code == 200
    card = response.json()

    required_fields = [
        "incident_id",
        "event_type",
        "source_camera",
        "event_timestamp",
        "current_track",
        "global_person_id",
        "cross_camera_history",
        "supporting_evidence",
        "contextual_risk",
        "evidence_confidence",
        "predicted_next_zone",
        "prediction_probability",
        "eta",
        "prediction_uncertainty",
        "xai_explanation",
        "recommended_monitoring_action",
        "human_review_status",
    ]

    for field in required_fields:
        assert field in card, f"Missing required field: {field}"
        assert card[field] is not None, f"Field {field} must not be None"

    assert card["incident_id"] == "SX-0042"
    assert card["is_simulation"] is True
    assert "SYNTHETIC SCENARIO" in card["simulation_notice"]

def test_single_camera_reid_states(db):
    """
    Phase 5 & 7 Test: Single camera tracking must report WITHIN_CAMERA_ONLY
    and never claim cross-camera associations.
    """
    engine = EvidenceFusionEngine(db_manager=db)
    rec = engine.get_or_create_record("PERSON_SINGLE_CAM", "cam_blr_01", "Zone 1", "12:00:00")
    
    # Check ReID states enum
    assert ReIDMatchStatus.WITHIN_CAMERA_ONLY.value == "WITHIN_CAMERA_ONLY"
    assert ReIDMatchStatus.MATCH_ACCEPTED.value == "MATCH ACCEPTED"
    assert ReIDMatchStatus.MATCH_INCONCLUSIVE.value == "MATCH INCONCLUSIVE"
    assert ReIDMatchStatus.MATCH_CANDIDATE.value == "MATCH CANDIDATE"

    # With no cross-camera transitions, record should have empty transitions
    assert len(rec.zone_transitions) == 0
    d = rec.to_dict()
    assert d["global_person_id"] == "PERSON_SINGLE_CAM"
    assert d["reid_associations"] == []

def test_honest_movement_prediction_fallbacks(db):
    """
    Phase 10 Test: Insufficient track history and non-intersecting trajectories
    must return honest unavailability without invented values.
    """
    engine = EvidenceFusionEngine(db_manager=db)
    forecaster = ZoneTransitionForecaster()

    # 1. Non-intersecting motion in camera with no registered gateways
    report = forecaster.forecast_transition(
        person_id="P_UNKNOWN",
        current_zone="Zone_Unknown",
        current_camera="cam_isolated",
        timestamp="12:00:00",
        current_pos=(100.0, 100.0),
        velocity_vector=(0.0, 0.0)
    )
    assert report.primary_next_zone is None
    assert report.primary_probability == 0.0
    assert report.primary_eta_seconds is None

    # 2. Evidence engine records honest unavailability
    item = engine.record_prediction(
        global_person_id="P_HONEST",
        camera_id="cam_blr_01",
        zone_id="Zone 1",
        timestamp="12:00:00",
        predicted_next_zone="PREDICTION UNAVAILABLE (No forward gateway intersection)",
        predicted_camera="N/A",
        probability=0.0,
        eta_seconds=0.0,
        confidence=0.0,
        top_k_candidates=[]
    )
    assert "UNAVAILABLE" in item.summary
    assert item.details["probability"] == 0.0

def test_camera_network_metadata_honesty(client):
    """
    Phase 9 Test: Unknown camera locations must be reported honestly.
    """
    response = client.get("/api/v1/cameras")
    assert response.status_code == 200
    data = response.json()
    assert "cameras" in data
    assert len(data["cameras"]) > 0

    for cam in data["cameras"]:
        assert "id" in cam
        assert "name" in cam
        assert "zone" in cam
        assert "location" in cam
        assert cam["name"] != ""
        assert cam["location"] != ""

def test_multicam_upload_file_validation(client):
    """
    Phase 2 Test: Ingesting multicam requests with nonexistent video paths
    must return a 400 error rather than silently substituting mock files.
    """
    payload = {
        "camera_feeds": [
            {"camera_id": "cam_blr_01", "video_path": "nonexistent/file_01.mp4"},
            {"camera_id": "cam_blr_02", "video_path": "nonexistent/file_02.mp4"}
        ],
        "scenario_name": "Test Missing Files"
    }
    response = client.post("/api/v1/upload/multicam", json=payload)
    assert response.status_code == 400
    assert "nonexistent" in response.json()["detail"]

def test_simulated_dispatch_and_resolution(client):
    """
    Phase 15 Test: Guard dispatch must be explicitly labeled as simulated,
    and human resolution must update incident status.
    """
    # 1. Dispatch
    disp_payload = {
        "action_type": "INTERCEPT",
        "target_zone": "Zone 1 - Concourse",
        "person_id": "P17_SUSPECT",
        "instruction": "Verify subject heading toward exit.",
        "guard_id": "G-01"
    }
    disp_resp = client.post("/api/v1/dispatch", json=disp_payload)
    assert disp_resp.status_code == 200
    d_data = disp_resp.json()
    assert d_data["mode"] == "SIMULATED_DISPATCH"
    assert "SIMULATED" in d_data["delivery_status"]
    assert d_data["requires_human_confirmation"] is True

    # 2. Resolution workflow
    res_payload = {
        "status": "UNDER REVIEW",
        "operator": "Senior_Watch_Officer",
        "operator_notes": "Operator reviewing concourse footage.",
        "action_taken": "Assigned ground officer for verification"
    }
    res_resp = client.post("/api/v1/incidents/SX-0042/status", json=res_payload)
    assert res_resp.status_code == 200
    res_data = res_resp.json()
    assert res_data["status"] == "SUCCESS"
    assert res_data["incident"]["status"] == "UNDER REVIEW"

def test_incident_report_generation(client):
    """
    Phase 17 Test: Incident report export must generate valid HTML format.
    """
    response = client.get("/api/v1/incidents/SX-0042/report?format=html")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "SX-0042" in response.text
    assert "SENTINEL-X" in response.text


def test_evidence_fusion_cross_camera_history_and_prediction_consistency(client):
    """
    Verify:
    1) Cross-camera history falls back to SQLite evidence_records when in-memory engine is empty.
    2) Valid prediction (SX-0042) returns consistent destination & ETA in both Evidence Card and Station Map.
    3) Selected incident_id is respected.
    4) P17_SUSPECT and P22_SUSPECT remain separate identities.
    """
    # 1. Explicit SX-0042 (simulated scenario with valid prediction)
    r_card_42 = client.get("/api/v1/evidence/card?incident_id=SX-0042")
    assert r_card_42.status_code == 200
    c42 = r_card_42.json()
    assert c42["incident_id"] == "SX-0042"
    assert c42["global_person_id"] == "P17_SUSPECT"
    assert c42["is_simulation"] is True
    assert "cam_blr_05" in c42["predicted_next_zone"]
    assert c42["eta"] == "14.0s"

    r_pri_42 = client.get("/api/v1/cameras/priority?incident_id=SX-0042")
    assert r_pri_42.status_code == 200
    p42 = r_pri_42.json()
    assert p42["incident_id"] == "SX-0042"
    assert p42["priority_camera_id"] == "cam_blr_05"
    assert p42["eta_seconds"] == 14.0

    # 2. P17_SUSPECT default lookup derives cross-camera history from SQLite evidence_records
    r_card_17 = client.get("/api/v1/evidence/card?person_id=P17_SUSPECT")
    assert r_card_17.status_code == 200
    c17 = r_card_17.json()
    assert c17["global_person_id"] == "P17_SUSPECT"
    assert "cam_blr_01" in c17["cross_camera_history"]
    assert "cam_blr_05" in c17["cross_camera_history"]

    # 3. P22_SUSPECT remains separate from P17_SUSPECT
    r_card_22 = client.get("/api/v1/evidence/card?person_id=P22_SUSPECT")
    assert r_card_22.status_code == 200
    c22 = r_card_22.json()
    assert c22["global_person_id"] == "P22_SUSPECT"
    assert c22["incident_id"] == "SX-0055"
    assert c22["event_type"] == "PHYSICAL_ALTERCATION"
    assert c22["is_simulation"] is True


def test_evidence_fusion_no_prediction_consistency(client):
    """
    When no valid prediction exists (e.g. nominal person with no incident/trajectory),
    both Evidence Card and Station Map must report PREDICTION UNAVAILABLE without
    fabricating cam_blr_05 or 14.0s ETA.
    """
    r_card = client.get("/api/v1/evidence/card?person_id=P04_VICTIM")
    assert r_card.status_code == 200
    card = r_card.json()
    assert card["is_simulation"] is False
    assert "PREDICTION UNAVAILABLE" in card["predicted_next_zone"]
    assert card["prediction_probability"] == 0.0
    assert card["eta"] == "ETA UNAVAILABLE"

    r_pri = client.get("/api/v1/cameras/priority?person_id=P04_VICTIM")
    assert r_pri.status_code == 200
    pri = r_pri.json()
    assert pri["priority_camera_id"] is None
    assert pri["priority_zone"] == "PREDICTION UNAVAILABLE"
    assert pri["eta_seconds"] is None
    assert pri["prediction_confidence"] == 0.0
