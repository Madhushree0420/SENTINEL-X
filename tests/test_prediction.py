import os
import sys
import pytest
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from prediction.trajectory_predictor import (
    KalmanTrajectoryPredictor,
    TrajectoryPredictor,
    PredictedPoint,
    TrajectoryPredictionResult
)
from prediction.zone_forecaster import (
    ZoneGateway,
    ZoneTransitionForecaster,
    ZoneTransitionPrediction,
    MultiZoneForecastReport
)
from servers.zone_server import ZoneServer
from fastapi.testclient import TestClient

def test_kalman_trajectory_predictor():
    """Test 2D Kalman Filter state estimation and future projection."""
    kf = KalmanTrajectoryPredictor(dt=1.0 / 30.0)
    
    # Simulate constant velocity moving along X axis: (100, 200) -> (160, 200)
    for i in range(20):
        kf.update(100.0 + i * 3.0, 200.0)
        
    assert kf.initialized is True
    # Future predictions
    preds = kf.predict_future(steps=30)
    assert len(preds) == 30
    
    # Expected moving rightwards (x increasing, y stable around 200)
    last_x, last_y, unc = preds[-1]
    assert last_x > 157.0
    assert abs(last_y - 200.0) < 5.0
    assert unc > 0.0

def test_trajectory_predictor_linear_and_heading():
    """Test full TrajectoryPredictor with heading classification."""
    predictor = TrajectoryPredictor(fps=30.0, prediction_horizon_seconds=2.0)
    
    # Moving North-East: (x increases, y decreases in image coordinates)
    history = [(100.0 + i * 2.0, 300.0 - i * 2.0) for i in range(25)]
    
    result = predictor.predict(
        person_id="P1",
        camera_id="Camera_A1",
        history_coords=history
    )
    
    assert isinstance(result, TrajectoryPredictionResult)
    assert result.person_id == "P1"
    assert len(result.predicted_points) == 60  # 30 fps * 2.0s
    assert result.confidence_score > 0.5
    assert result.predicted_points[0].heading == "North-East"
    assert result.predicted_path_length > 0.0

def test_restricted_zone_early_warning():
    """Test that predictor flags impending breach into a restricted bounding box."""
    predictor = TrajectoryPredictor(fps=30.0, prediction_horizon_seconds=2.0)
    
    # Person at (200, 200) moving East towards restricted area at [260, 150, 350, 250]
    history = [(200.0 + i * 3.0, 200.0) for i in range(15)]
    restricted_zones = [
        {"name": "Server_Rack_Vault", "box": [260, 150, 350, 250]}
    ]
    
    result = predictor.predict(
        person_id="P2",
        camera_id="Camera_A1",
        history_coords=history,
        restricted_zones=restricted_zones
    )
    
    assert result.restricted_zone_warning is True
    assert result.warning_zone_name == "Server_Rack_Vault"
    assert result.time_to_breach is not None
    assert result.time_to_breach > 0.0

def test_zone_transition_forecaster_probabilities():
    """Test softmax normalized transition probabilities and ETA to downstream zones."""
    forecaster = ZoneTransitionForecaster()
    
    # In Zone A (Camera_A1), at (450, 300) moving rapidly East towards Zone B gateway at (600, 300)
    report = forecaster.forecast_transition(
        person_id="P1",
        current_zone="zone_a",
        current_camera="Camera_A1",
        timestamp="10:15:30",
        current_pos=(450.0, 300.0),
        velocity_vector=(45.0, 0.0)  # Moving East
    )
    
    assert isinstance(report, MultiZoneForecastReport)
    assert report.person_id == "P1"
    assert report.primary_next_zone == "zone_b"
    assert report.primary_next_camera == "Camera_B1"
    assert report.primary_probability >= 0.5
    assert report.primary_eta_seconds is not None
    assert report.primary_eta_seconds > 0.0
    assert "zone_b" in report.all_transition_probabilities

def test_zone_server_prediction_endpoint(tmp_path):
    """Test FastAPI ZoneServer prediction endpoint integration."""
    db_dir = str(tmp_path / "zone_test_db")
    server = ZoneServer(
        zone_id="zone_a",
        port=8001,
        peer_ports=[8002, 8003],
        camera_ids=["Camera_A1"],
        db_dir=db_dir
    )
    
    # Populate active trajectory for person P10
    server.active_person_trajectories["P10"] = [
        (100.0 + i * 4.0, 200.0) for i in range(20)
    ]
    
    client = TestClient(server.app)
    resp = client.get("/api/v1/persons/P10/prediction")
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["person_id"] == "P10"
    assert data["current_zone"] == "zone_a"
    assert "next_zone_forecast" in data
    assert "predicted_steps" in data
    assert len(data["predicted_steps"]) > 0
    assert "probability" in data["next_zone_forecast"]
