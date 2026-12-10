import os
import sys
import pytest
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from database.event_db import EventDatabaseManager
from behaviour.feature_extractor import BehaviourFeatureExtractor, BehaviourFeatures, RestrictedArea
from behaviour.anomaly_detector import BehaviourAnomalyDetector
from risk.risk_scorer import RiskScorer
from fastapi.testclient import TestClient


# ─── Helpers ─────────────────────────────────────────────────────────────────

def make_features(
    loitering=0.0, speed=100.0, dir_changes=0,
    path_dev=1.0, dist_restr=400.0, approach=0.0,
    pacing=0, time_in=3.0, prior=0
) -> BehaviourFeatures:
    return BehaviourFeatures(
        person_id="P_TEST",
        camera_id="Cam_Test",
        zone_id="Zone_Test",
        timestamp="10:00:00",
        x=100, y=100, width=50, height=100,
        center_x=125, center_y=150,
        loitering_duration=loitering,
        movement_speed=speed,
        avg_speed=speed,
        max_speed=speed * 1.2,
        direction_changes=dir_changes,
        distance_travelled=speed * time_in,
        path_deviation=path_dev,
        distance_to_restricted_zone=dist_restr,
        restricted_approach_rate=approach,
        pacing_count=pacing,
        time_in_area=time_in,
        previous_events_count=prior
    )


# ─── Phase 7: Event Database Tests ───────────────────────────────────────────

class TestEventDatabaseManager:

    @pytest.fixture
    def db(self, tmp_path):
        return EventDatabaseManager(db_path=str(tmp_path / "test_events.db"))

    def test_log_and_retrieve_event(self, db):
        evt_id = db.log_event(
            person_id="P17", camera_id="Cam_B2",
            zone_id="Zone_B", timestamp="18:42:21",
            x=120, y=300, width=50, height=120,
            event_type="LOITERING",
            confidence=0.91, risk_score=72.0, risk_level="HIGH",
            risk_breakdown={"loitering": 25.0, "restricted_approach": 25.0}
        )
        assert evt_id > 0

        events = db.get_events_for_person("P17")
        assert len(events) == 1
        e = events[0]
        assert e["person_id"] == "P17"
        assert e["zone_id"] == "Zone_B"
        assert e["event_type"] == "LOITERING"
        assert e["risk_score"] == 72.0
        assert e["risk_level"] == "HIGH"

    def test_person_profile_created_on_first_event(self, db):
        db.log_event("P1", "Cam_A1", "Zone_A", "10:00:00", 0, 0, 50, 100,
                     "NORMAL", 0.85, 10.0, "LOW", {})
        profile = db.get_person_profile("P1")
        assert profile is not None
        assert profile["total_events"] == 1
        assert profile["last_seen_zone"] == "Zone_A"

    def test_person_profile_updates_on_subsequent_events(self, db):
        db.log_event("P2", "Cam_A1", "Zone_A", "10:00:00", 0, 0, 50, 100,
                     "NORMAL", 0.85, 10.0, "LOW", {})
        db.log_event("P2", "Cam_B1", "Zone_B", "10:05:00", 0, 0, 50, 100,
                     "LOITERING", 0.91, 72.0, "HIGH", {"loitering": 25.0})
        profile = db.get_person_profile("P2")
        assert profile["total_events"] == 2
        assert profile["max_risk_score"] == 72.0
        assert profile["last_event_type"] == "LOITERING"
        assert profile["last_seen_zone"] == "Zone_B"

    def test_get_zone_events(self, db):
        db.log_event("P3", "Cam_C1", "Zone_C", "10:00:00", 0, 0, 50, 100,
                     "NORMAL", 0.85, 15.0, "LOW", {})
        db.log_event("P4", "Cam_C1", "Zone_C", "10:01:00", 0, 0, 50, 100,
                     "LOITERING", 0.91, 65.0, "HIGH", {})
        events = db.get_zone_events("Zone_C")
        assert len(events) == 2

    def test_high_risk_alerts_filter(self, db):
        db.log_event("P5", "Cam", "Zone_A", "10:00:00", 0, 0, 50, 100,
                     "NORMAL", 0.85, 20.0, "LOW", {})
        db.log_event("P6", "Cam", "Zone_B", "10:01:00", 0, 0, 50, 100,
                     "RESTRICTED_APPROACH", 0.95, 82.0, "CRITICAL", {})
        alerts = db.get_high_risk_alerts(min_risk=61.0)
        assert len(alerts) == 1
        assert alerts[0]["person_id"] == "P6"
        assert alerts[0]["risk_level"] == "CRITICAL"


# ─── Phase 8: Behaviour Feature Extraction Tests ─────────────────────────────

class TestBehaviourFeatureExtractor:

    def test_feature_extraction_returns_correct_type(self):
        extractor = BehaviourFeatureExtractor(zone_id="Zone_A", camera_id="Cam_A1", fps=20.0)
        features = extractor.extract("P_TEST", 100, 100, 50, 100, "10:00:00", 1, 0)
        assert isinstance(features, BehaviourFeatures)
        assert features.person_id == "P_TEST"
        assert features.loitering_duration < 0.1  # first-frame: 1 frame / fps

    def test_loitering_accumulates_when_stationary(self):
        extractor = BehaviourFeatureExtractor(zone_id="Zone_A", camera_id="Cam_A1",
                                              fps=10.0, stationary_radius=50.0,
                                              loitering_time_threshold=2.0)
        # 40 frames at same position at 10fps = 4 seconds
        for fid in range(1, 42):
            f = extractor.extract("P_LOITER", 100, 100, 50, 100, f"10:00:{fid:02d}", fid, 0)
        assert f.loitering_duration >= 2.0

    def test_pacing_detected_on_reversals(self):
        extractor = BehaviourFeatureExtractor(zone_id="Zone_A", camera_id="Cam_A1", fps=10.0)
        # Simulate pacing: walk East (x increases), then West (x decreases), repeat
        x = 50
        for fid in range(1, 30):
            if fid <= 10:
                x = 50 + fid * 20     # Move East: +20px per frame
            elif fid <= 20:
                x = 250 - (fid - 10) * 20  # Move West: -20px per frame
            else:
                x = 50 + (fid - 20) * 20   # Move East again
            f = extractor.extract("P_PACE", x, 100, 50, 100, f"10:00:{fid:02d}", fid, 0)
        assert f.pacing_count >= 1

    def test_restricted_area_distance(self):
        ra = RestrictedArea(name="Vault", box=[400, 100, 640, 400])
        extractor = BehaviourFeatureExtractor(zone_id="Zone_B", camera_id="Cam_B1",
                                              fps=10.0, restricted_areas=[ra])
        # Position person far from restricted area
        f_far = extractor.extract("P_FAR", 50, 200, 50, 100, "10:00:00", 1, 0)
        assert f_far.distance_to_restricted_zone > 200.0
        # Position person at restricted boundary
        f_near = extractor.extract("P_NEAR", 380, 200, 50, 100, "10:00:01", 2, 0)
        assert f_near.distance_to_restricted_zone < 80.0

    def test_feature_vector_correct_dimensions(self):
        extractor = BehaviourFeatureExtractor()
        features = extractor.extract("P_VEC", 100, 100, 50, 100, "10:00:00", 1)
        vec = features.to_feature_vector()
        assert vec.shape == (8,)
        assert vec.dtype == np.float32


# ─── Phase 9: Anomaly Detection Tests ────────────────────────────────────────

class TestBehaviourAnomalyDetector:

    @pytest.fixture
    def detector(self):
        return BehaviourAnomalyDetector(
            loitering_threshold_sec=3.0,
            restricted_proximity_px=50.0
        )

    def test_normal_movement_classified_normal(self, detector):
        features = make_features(loitering=0.5, speed=100.0, dist_restr=400.0, pacing=0, path_dev=1.2)
        result = detector.detect(features)
        assert result.event_type == "NORMAL"
        assert bool(result.is_anomaly) is False

    def test_loitering_detected(self, detector):
        features = make_features(loitering=6.0, speed=2.0)
        result = detector.detect(features)
        assert result.event_type == "LOITERING"
        assert result.is_anomaly is True
        assert result.confidence > 0.70

    def test_restricted_approach_detected(self, detector):
        features = make_features(dist_restr=30.0, approach=20.0)
        result = detector.detect(features)
        assert result.event_type == "RESTRICTED_APPROACH"
        assert result.is_anomaly is True

    def test_repeated_pacing_detected(self, detector):
        features = make_features(pacing=3)
        result = detector.detect(features)
        assert result.event_type == "REPEATED_PACING"
        assert result.is_anomaly is True

    def test_route_anomaly_detected(self, detector):
        features = make_features(path_dev=3.2, time_in=6.0)
        result = detector.detect(features)
        assert result.event_type == "ROUTE_ANOMALY"
        assert result.is_anomaly is True


# ─── Phase 10: Risk Scoring Tests ────────────────────────────────────────────

class TestRiskScorer:

    @pytest.fixture
    def scorer(self):
        return RiskScorer()

    def test_low_risk_normal_person(self, scorer):
        features = make_features(loitering=0.5, speed=100.0, dist_restr=400.0, pacing=0)
        risk = scorer.compute_risk(features)
        assert risk.risk_level == "LOW"
        assert risk.risk_score <= 30.0

    def test_loitering_increases_score(self, scorer):
        features = make_features(loitering=7.0, speed=5.0)
        risk = scorer.compute_risk(features)
        assert risk.breakdown["loitering"] >= 20.0
        assert risk.risk_score >= 20.0

    def test_restricted_breach_gives_max_penalty(self, scorer):
        features = make_features(dist_restr=20.0)
        risk = scorer.compute_risk(features)
        assert risk.breakdown["restricted_approach"] == 25.0
        assert risk.risk_score == 25.0  # restricted breach alone = 25 pts

    def test_combined_high_risk_scenario(self, scorer):
        """Example from Phase 10 spec: Loitering +25, Restricted +25, Pacing +15, Route +12, History +8 = 85"""
        features = make_features(
            loitering=8.0,         # +25 (max loiter)
            dist_restr=20.0,        # +25 (breach)
            pacing=2,               # +15 (repeated pacing)
            path_dev=3.5,           # +12 (route anomaly)
            prior=1                 # +8 (prior event)
        )
        risk = scorer.compute_risk(features, previous_events_count=1)
        assert risk.risk_score >= 60.0
        assert risk.risk_level in ["HIGH", "CRITICAL"]
        assert len(risk.explanations) >= 4

    def test_risk_level_boundaries(self, scorer):
        assert scorer.get_risk_level(15.0) == "LOW"
        assert scorer.get_risk_level(45.0) == "MEDIUM"
        assert scorer.get_risk_level(70.0) == "HIGH"
        assert scorer.get_risk_level(90.0) == "CRITICAL"

    def test_risk_score_capped_at_100(self, scorer):
        # Max possible scenario: everything triggering simultaneously
        features = make_features(
            loitering=15.0, dist_restr=5.0, pacing=5,
            path_dev=5.0, time_in=30.0, prior=10
        )
        risk = scorer.compute_risk(features, previous_events_count=10)
        assert risk.risk_score <= 100.0

    def test_explanations_are_human_readable(self, scorer):
        features = make_features(loitering=6.0, dist_restr=30.0)
        risk = scorer.compute_risk(features)
        explanations_str = " ".join(risk.explanations)
        assert "Loitering" in explanations_str or "restricted" in explanations_str.lower()


# ─── Phase 6: Zone Server FastAPI Endpoint Tests ─────────────────────────────

class TestZoneServerFastAPI:

    @pytest.fixture
    def zone_a_client(self, tmp_path):
        sys.path.insert(0, PROJECT_ROOT)
        from servers.zone_server import ZoneServer
        zone = ZoneServer(
            zone_id="Zone_A",
            port=8001,
            camera_ids=["Camera_C1", "Camera_C2"],
            peer_ports=[],  # No peers in isolated test
            db_dir=str(tmp_path),
            restricted_areas=[]
        )
        return TestClient(zone.app)

    def test_health_endpoint_returns_healthy(self, zone_a_client):
        resp = zone_a_client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["zone_id"] == "Zone_A"
        assert data["port"] == 8001

    def test_status_endpoint(self, zone_a_client):
        resp = zone_a_client.get("/api/v1/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "database_stats" in data
        assert data["zone_id"] == "Zone_A"

    def test_reid_query_no_gallery(self, zone_a_client):
        dummy_embedding = [0.0] * 512
        dummy_embedding[0] = 1.0
        resp = zone_a_client.post("/api/v1/reid/query", json={
            "query_embedding": dummy_embedding,
            "origin_zone": "Zone_B",
            "origin_camera": "Camera_C3",
            "top_k": 3
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["matched"] is False

    def test_events_endpoint_returns_list(self, zone_a_client):
        resp = zone_a_client.get("/api/v1/events")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_high_risk_alerts_endpoint(self, zone_a_client):
        resp = zone_a_client.get("/api/v1/alerts/high-risk")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_peer_notification_received(self, zone_a_client):
        payload = {
            "event_type": "LOITERING",
            "person_id": "P17",
            "origin_zone": "Zone_B",
            "origin_camera": "Camera_C3",
            "timestamp": "18:42:21",
            "risk_score": 72.0,
            "risk_level": "HIGH",
            "details": "Person loitering near vault for 8.2 seconds"
        }
        resp = zone_a_client.post("/api/v1/events/notify", json=payload)
        assert resp.status_code == 200
        assert resp.json()["status"] == "acknowledged"
