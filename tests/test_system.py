import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import cv2
import pytest
import numpy as np
from datetime import datetime

from detection.person_detector import PersonDetector, PersonDetection
from tracking.tracker import PersonTracker, TrackedPerson
from tracking.trajectory import PersonTrajectory, TrajectoryAnalyzer
from database.db_manager import DatabaseManager
from reid.extractor import ReIDExtractor
from reid.reid_manager import ReIDManager

def create_dummy_person_image(w=100, h=200, color=(200, 100, 50)):
    img = np.full((h, w, 3), 50, dtype=np.uint8)
    cv2.circle(img, (w // 2, 30), 20, (180, 200, 220), -1)
    cv2.rectangle(img, (10, 55), (w - 10, 130), color, -1)
    cv2.rectangle(img, (15, 130), (w // 2 - 5, h - 10), (40, 40, 40), -1)
    cv2.rectangle(img, (w // 2 + 5, 130), (w - 15, h - 10), (40, 40, 40), -1)
    return img

class TestPersonDetector:
    def test_detector_initialization(self):
        detector = PersonDetector(model_path="yolo26n.pt", camera_id="Camera_Test")
        assert detector.camera_id == "Camera_Test"
        assert detector.conf_threshold == 0.35

    def test_timestamp_computation(self):
        detector = PersonDetector(fps=25.0)
        ts0 = detector.compute_timestamp(0)
        ts25 = detector.compute_timestamp(25)
        assert ts0 != ""
        assert ts25 != ""

    def test_detection_dataclass(self):
        det = PersonDetection(
            box=[50, 100, 150, 300],
            confidence=0.88,
            class_id=0,
            camera_id="Cam_1",
            timestamp="10:00:00.000",
            frame_id=1
        )
        assert det.width == 100
        assert det.height == 200
        assert det.center == (100, 200)
        d = det.to_dict()
        assert d["center_x"] == 100
        assert d["center_y"] == 200

class TestPersonTracker:
    def test_tracker_initialization(self):
        tracker = PersonTracker(model_path="yolo26n.pt", tracker_type="bytetrack", camera_id="Cam_Track")
        assert tracker.tracker_type == "bytetrack"
        assert tracker.camera_id == "Cam_Track"

    def test_tracker_botsort(self):
        tracker = PersonTracker(model_path="yolo26n.pt", tracker_type="botsort", camera_id="Cam_Bot")
        assert tracker.tracker_type == "botsort"

    def test_tracked_person_dataclass(self):
        tp = TrackedPerson(
            track_id=7,
            box=[10, 20, 110, 220],
            confidence=0.92,
            camera_id="Cam_A",
            timestamp="10:02:01",
            frame_id=5
        )
        assert tp.track_id == 7
        assert tp.width == 100
        assert tp.height == 200
        assert tp.center == (60, 120)
        assert tp.to_dict()["track_id"] == 7

class TestTrajectoryAnalytics:
    def test_heading_computation(self):
        assert PersonTrajectory.compute_heading(0.5, 0.5) == "Stationary"
        assert PersonTrajectory.compute_heading(10.0, 0.0) == "East"
        assert PersonTrajectory.compute_heading(-10.0, 0.0) == "West"
        assert PersonTrajectory.compute_heading(0.0, -10.0) == "North"
        assert PersonTrajectory.compute_heading(0.0, 10.0) == "South"

    def test_speed_and_dwell_time(self):
        traj = PersonTrajectory(track_id=1, camera_id="Cam_A", fps=10.0, stationary_radius=20.0, min_stop_duration=0.5)
        # Point 1 (f=1)
        pt1 = traj.add_point(x=100, y=100, width=50, height=100, confidence=0.9, timestamp="10:00:00", frame_id=1)
        assert pt1.speed == 0.0

        # Point 2 (f=2, moving East by 20px in 0.1s -> speed = 200 px/s)
        pt2 = traj.add_point(x=120, y=100, width=50, height=100, confidence=0.9, timestamp="10:00:00.100", frame_id=2)
        assert pt2.speed > 100.0
        assert pt2.heading == "East"

        # Points 3-10 stationary at same spot -> dwell time accumulates
        for fid in range(3, 12):
            pt = traj.add_point(x=120, y=100, width=50, height=100, confidence=0.9, timestamp=f"10:00:0{fid/10:.1f}", frame_id=fid)

        assert pt.dwell_time >= 0.5
        summary = traj.get_summary()
        assert summary["track_id"] == 1
        assert summary["stops_detected"] >= 1

class TestDatabaseManager:
    @pytest.fixture
    def db(self, tmp_path):
        db_file = tmp_path / "test_surveillance.db"
        return DatabaseManager(db_path=str(db_file))

    def test_insert_and_retrieve_trajectories(self, db):
        row_id = db.insert_trajectory_point(
            local_track_id=7,
            global_person_id="P1",
            camera_id="Camera_A1",
            timestamp="10:02:01",
            frame_id=1,
            x=120,
            y=300,
            width=40,
            height=100,
            center_x=140,
            center_y=350,
            confidence=0.95,
            speed=15.2,
            dwell_time=0.0,
            heading="East"
        )
        assert row_id > 0

        trajs = db.get_trajectories_for_camera("Camera_A1")
        assert len(trajs) == 1
        assert trajs[0]["global_person_id"] == "P1"
        assert trajs[0]["speed"] == 15.2

    def test_cross_camera_timeline(self, db):
        db.insert_trajectory_point(1, "Camera_A", "10:02:00", 1, 50, 100, 40, 100, 70, 150, 0.9, global_person_id="P17")
        db.insert_trajectory_point(1, "Camera_A", "10:02:05", 5, 150, 100, 40, 100, 170, 150, 0.9, global_person_id="P17")
        db.insert_trajectory_point(2, "Camera_B", "10:07:00", 1, 50, 100, 40, 100, 70, 150, 0.9, global_person_id="P17")
        db.insert_trajectory_point(2, "Camera_B", "10:07:10", 10, 200, 100, 40, 100, 220, 150, 0.9, global_person_id="P17")

        timeline = db.get_cross_camera_timeline()
        assert len(timeline) == 2
        assert timeline[0]["global_person_id"] == "P17"
        assert timeline[0]["camera_id"] == "Camera_A"
        assert timeline[1]["camera_id"] == "Camera_B"

class TestReIDSystem:
    def test_extractor_output_shape_and_norm(self):
        extractor = ReIDExtractor(embedding_dim=512)
        crop = create_dummy_person_image()
        emb = extractor.extract_crop(crop)
        assert emb.shape == (512,)
        # Verify L2 normalization
        norm = np.linalg.norm(emb)
        assert np.isclose(norm, 1.0, atol=1e-3)

    def test_reid_manager_match_and_register(self, tmp_path):
        db_file = tmp_path / "reid_test.db"
        db = DatabaseManager(db_path=str(db_file))
        reid = ReIDManager(similarity_threshold=0.75, embedding_dim=512, db_manager=db)

        # First appearance: Blue person on Camera A -> should register new global ID P1
        crop_p1_a = create_dummy_person_image(color=(220, 100, 30))
        pid1, sim1, is_new1 = reid.match_or_register(crop_p1_a, "Camera_A", "10:02:00", local_track_id=1)
        assert is_new1 is True
        assert pid1 == "P1"

        # Second appearance: Same Blue person on Camera B -> should re-identify as P1 with high similarity
        crop_p1_b = create_dummy_person_image(color=(220, 100, 30))
        pid2, sim2, is_new2 = reid.match_or_register(crop_p1_b, "Camera_B", "10:07:00", local_track_id=4)
        assert is_new2 is False
        assert pid2 == "P1"
        assert sim2 >= 0.75

        # Third appearance: Completely different Red person on Camera B -> should register new global ID P2
        crop_p2 = create_dummy_person_image(color=(30, 30, 230))
        pid3, sim3, is_new3 = reid.match_or_register(crop_p2, "Camera_B", "10:07:05", local_track_id=5)
        # Verify P2 is created
        assert pid3 == "P2"
        assert is_new3 is True
