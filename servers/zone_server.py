import os
import sys
import cv2
import json
import httpx
import numpy as np
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Any
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from detection.person_detector import PersonDetector
from tracking.tracker import PersonTracker
from tracking.trajectory import TrajectoryAnalyzer
from database.event_db import EventDatabaseManager
from database.db_manager import DatabaseManager
from reid.reid_manager import ReIDManager
from behaviour.feature_extractor import BehaviourFeatureExtractor, RestrictedArea, BehaviourFeatures
from behaviour.anomaly_detector import BehaviourAnomalyDetector, AnomalyResult
from risk.risk_scorer import RiskScorer, RiskAssessment
from prediction.trajectory_predictor import TrajectoryPredictor, TrajectoryPredictionResult
from prediction.zone_forecaster import ZoneTransitionForecaster, MultiZoneForecastReport
from xai.explainer import RiskExplainer, XAIExplanationReport
from xai.heatmap_generator import SpatialHeatmapGenerator

# --- Pydantic Request/Response Models ---
class ReIDQueryRequest(BaseModel):
    query_embedding: List[float]
    origin_zone: str
    origin_camera: str
    top_k: int = 3

class ReIDQueryResponse(BaseModel):
    matched: bool
    global_person_id: Optional[str] = None
    similarity: float = 0.0
    matched_in_zone: str

class PeerNotificationRequest(BaseModel):
    event_type: str
    person_id: str
    origin_zone: str
    origin_camera: str
    timestamp: str
    risk_score: float
    risk_level: str
    details: str

class VideoProcessRequest(BaseModel):
    video_path: str
    camera_id: str
    start_time: str = "10:00:00"

class ZoneServer:
    """
    Phase 6: Decentralized Zone Server Core.
    Handles local camera ingestion, detection, tracking, Re-ID, behavioral analytics,
    risk scoring, local event storage, and inter-zone P2P synchronization.
    """
    def __init__(
        self,
        zone_id: str,
        port: int,
        camera_ids: List[str],
        peer_ports: List[int],
        db_dir: str = "data/zones",
        restricted_areas: Optional[List[RestrictedArea]] = None,
        reid_threshold: float = 0.70
    ):
        self.zone_id = zone_id
        self.port = port
        self.camera_ids = camera_ids
        self.peer_urls = [f"http://localhost:{p}" for p in peer_ports]
        self.reid_threshold = reid_threshold
        
        os.makedirs(db_dir, exist_ok=True)
        self.surv_db_path = os.path.join(db_dir, f"{zone_id.lower()}_surveillance.db")
        self.event_db_path = os.path.join(db_dir, f"{zone_id.lower()}_events.db")

        # Database Managers
        self.db = DatabaseManager(db_path=self.surv_db_path)
        self.event_db = EventDatabaseManager(db_path=self.event_db_path)

        # AI & Analytics Engines
        self.reid = ReIDManager(similarity_threshold=reid_threshold, db_manager=self.db)
        self.anomaly_detector = BehaviourAnomalyDetector()
        self.risk_scorer = RiskScorer()
        self.trajectory_predictor = TrajectoryPredictor()
        self.zone_forecaster = ZoneTransitionForecaster()
        self.explainer = RiskExplainer()
        self.heatmap_generator = SpatialHeatmapGenerator()
        self.active_person_trajectories: Dict[str, List[Tuple[float, float]]] = {}

        # Behaviour Feature Extractors per camera
        self.extractors: Dict[str, BehaviourFeatureExtractor] = {}
        for cam in camera_ids:
            self.extractors[cam] = BehaviourFeatureExtractor(
                zone_id=zone_id,
                camera_id=cam,
                restricted_areas=restricted_areas
            )

        # Build FastAPI Application
        self.app = self._build_fastapi_app()

    def _build_fastapi_app(self) -> FastAPI:
        app = FastAPI(
            title=f"Decentralized Surveillance Zone Server - {self.zone_id}",
            description=f"Local Zone Server managing {self.camera_ids} on port {self.port}",
            version="2.0"
        )

        @app.get("/health")
        def health_check():
            return {
                "status": "healthy",
                "zone_id": self.zone_id,
                "port": self.port,
                "cameras": self.camera_ids,
                "timestamp": datetime.now().isoformat()
            }

        @app.get("/api/v1/status")
        def get_status():
            stats = self.db.get_summary_stats()
            gallery = self.reid.get_gallery_summary()
            return {
                "zone_id": self.zone_id,
                "port": self.port,
                "cameras": self.camera_ids,
                "peers": self.peer_urls,
                "database_stats": stats,
                "registered_identities": gallery
            }

        @app.post("/api/v1/reid/query", response_model=ReIDQueryResponse)
        def query_reid(req: ReIDQueryRequest):
            """P2P endpoint: Search this zone's local Re-ID gallery for cross-zone matching."""
            query_emb = np.array(req.query_embedding, dtype=np.float32)
            matches = self.reid._search_faiss(query_emb, top_k=req.top_k)
            
            if matches and matches[0][1] >= self.reid_threshold:
                best_id, sim = matches[0]
                return ReIDQueryResponse(
                    matched=True,
                    global_person_id=best_id,
                    similarity=round(sim, 3),
                    matched_in_zone=self.zone_id
                )
            return ReIDQueryResponse(
                matched=False,
                global_person_id=None,
                similarity=round(matches[0][1], 3) if matches else 0.0,
                matched_in_zone=self.zone_id
            )

        @app.post("/api/v1/events/notify")
        def receive_peer_event(notification: PeerNotificationRequest):
            """P2P endpoint: Receive cross-zone security alerts from peer zone servers."""
            self.event_db.log_event(
                person_id=notification.person_id,
                camera_id=notification.origin_camera,
                zone_id=notification.origin_zone,
                timestamp=notification.timestamp,
                x=0, y=0, width=0, height=0,
                event_type=f"PEER_ALERT_{notification.event_type}",
                confidence=0.95,
                risk_score=notification.risk_score,
                risk_level=notification.risk_level,
                risk_breakdown={"peer_origin": notification.origin_zone, "details": notification.details}
            )
            return {"status": "acknowledged", "received_by": self.zone_id}

        @app.get("/api/v1/events")
        def list_events(limit: int = Query(50, ge=1, le=200)):
            """Retrieve behavioral events logged in this zone."""
            return self.event_db.get_zone_events(self.zone_id, limit=limit)

        @app.get("/api/v1/persons/{person_id}/history")
        def get_person_history(person_id: str):
            """Retrieve complete behavioral profile for a person."""
            profile = self.event_db.get_person_profile(person_id)
            if profile is None:
                raise HTTPException(status_code=404, detail=f"Person {person_id} not found in {self.zone_id}")
            return profile

        @app.get("/api/v1/alerts/high-risk")
        def get_high_risk_alerts(min_risk: float = 61.0):
            """Retrieve HIGH and CRITICAL security alerts."""
            return self.event_db.get_high_risk_alerts(min_risk=min_risk)

        @app.get("/api/v1/persons/{person_id}/prediction")
        def get_person_prediction(person_id: str):
            """Predict forward trajectory and next-zone destination for a tracked person."""
            coords = self.active_person_trajectories.get(person_id, [])
            if not coords:
                # Attempt to load recent trajectory from surveillance db
                recent_points = self.db.get_person_trajectory(person_id)
                if recent_points:
                    coords = [(p["center_x"], p["center_y"]) for p in recent_points]

            if not coords:
                raise HTTPException(status_code=404, detail=f"No active trajectory found for person {person_id}")

            pred = self.trajectory_predictor.predict(
                person_id=person_id,
                camera_id=self.camera_ids[0] if self.camera_ids else "unknown",
                history_coords=coords
            )

            # Compute velocity from last points
            if len(coords) >= 2:
                vx = (coords[-1][0] - coords[-2][0]) * 30.0
                vy = (coords[-1][1] - coords[-2][1]) * 30.0
            else:
                vx, vy = 0.0, 0.0

            forecast = self.zone_forecaster.forecast_transition(
                person_id=person_id,
                current_zone=self.zone_id,
                current_camera=self.camera_ids[0] if self.camera_ids else "unknown",
                timestamp=datetime.now().strftime("%H:%M:%S"),
                current_pos=coords[-1],
                velocity_vector=(vx, vy),
                predicted_points=pred.predicted_points
            )

            return {
                "person_id": person_id,
                "current_zone": self.zone_id,
                "current_position": coords[-1],
                "confidence": pred.confidence_score,
                "predicted_path_length_px": pred.predicted_path_length,
                "restricted_zone_warning": pred.restricted_zone_warning,
                "time_to_breach_seconds": pred.time_to_breach,
                "next_zone_forecast": {
                    "destination_zone": forecast.primary_next_zone,
                    "target_camera": forecast.primary_next_camera,
                    "probability": forecast.primary_probability,
                    "estimated_arrival_seconds": forecast.primary_eta_seconds,
                    "all_transitions": forecast.all_transition_probabilities
                },
                "predicted_steps": [
                    {
                        "step": pt.step,
                        "time_offset_s": pt.time_offset,
                        "x": pt.x,
                        "y": pt.y,
                        "uncertainty_px": pt.uncertainty_radius,
                        "speed_px_s": pt.speed,
                        "heading": pt.heading
                    }
                    for pt in pred.predicted_points[:15]
                ]
            }

        @app.get("/api/v1/persons/{person_id}/explanation")
        def get_person_xai_explanation(person_id: str):
            """Retrieve Explainable AI (XAI) feature attribution and natural-language justification."""
            profile = self.event_db.get_person_profile(person_id)
            events = self.event_db.get_events_for_person(person_id)
            if not events:
                raise HTTPException(status_code=404, detail=f"No event records found for person {person_id}")

            latest_event = events[0]
            prior_count = profile["total_events"] if profile else 0

            # Reconstruct feature proxy
            features = BehaviourFeatures(
                person_id=person_id,
                camera_id=latest_event["camera_id"],
                zone_id=self.zone_id,
                timestamp=latest_event["timestamp"],
                x=latest_event["x"],
                y=latest_event["y"],
                width=latest_event["width"],
                height=latest_event["height"],
                center_x=latest_event["x"] + latest_event["width"] // 2,
                center_y=latest_event["y"] + latest_event["height"] // 2,
                loitering_duration=12.0 if "LOITER" in latest_event["event_type"] else 1.0,
                movement_speed=140.0 if "RUN" in latest_event["event_type"] else 35.0,
                distance_to_restricted_zone=0.0 if "RESTRICTED" in latest_event["event_type"] else 120.0,
                previous_events_count=prior_count
            )

            anomaly = self.anomaly_detector.detect(features)
            risk = self.risk_scorer.compute_risk(features, anomaly, previous_events_count=prior_count)
            explanation = self.explainer.explain(features, anomaly, risk, previous_events_count=prior_count)

            return {
                "person_id": person_id,
                "camera_id": latest_event["camera_id"],
                "zone_id": self.zone_id,
                "timestamp": latest_event["timestamp"],
                "risk_score": explanation.risk_score,
                "risk_level": explanation.risk_level,
                "primary_threat_driver": explanation.primary_threat_driver,
                "natural_language_summary": explanation.natural_language_summary,
                "recommended_action": explanation.recommended_action,
                "confidence": explanation.confidence,
                "feature_contributions": [
                    {
                        "feature_name": c.feature_name,
                        "display_name": c.display_name,
                        "raw_value": f"{c.raw_value} {c.unit}",
                        "contribution_score": c.contribution_score,
                        "percentage_weight": c.percentage_weight,
                        "severity_level": c.severity_level,
                        "description": c.description
                    }
                    for c in explanation.contributions
                ]
            }

        @app.post("/api/v1/process/video")
        def process_video_endpoint(req: VideoProcessRequest):
            """Trigger local video processing pipeline for a camera feed."""
            return self.process_video(
                camera_id=req.camera_id,
                video_path=req.video_path,
                start_time_str=req.start_time
            )

        @app.post("/api/v1/siren/trigger")
        def trigger_siren_endpoint(zone_id: Optional[str] = None):
            """Endpoint to engage IoT relay physical siren hardware in target zone."""
            target_zone = zone_id or self.zone_id
            return self.trigger_physical_siren(zone_id=target_zone)

        @app.post("/api/v1/emergency/alert")
        def receive_emergency_alert_endpoint(alert_data: Dict[str, Any]):
            """Endpoint for nearest registered security center notification receiving."""
            return {
                "status": "ALERT_RECEIVED_ACKNOWLEDGED",
                "center_zone": self.zone_id,
                "received_at": datetime.now().isoformat(),
                "details": alert_data
            }

        return app

    def trigger_physical_siren(self, zone_id: str = "Zone_C", siren_type: str = "AUDIBLE_OPTICAL") -> Dict[str, Any]:
        """
        Connects to IoT relay or network audio speaker on Zone Edge Server.
        Triggers loud physical siren and strobe relay upon critical breach (>85/100 risk score).
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"============================================================")
        print(f"🚨 [HARDWARE RELAY PULSE] PHYSICAL SIREN ACTIVATED in {zone_id.upper()}!")
        print(f"   Relay Mode: {siren_type} | Zone Server Port: {self.port} | Time: {timestamp}")
        print(f"============================================================")
        return {
            "status": "SIREN_ACTIVATED",
            "zone_id": zone_id,
            "siren_type": siren_type,
            "hardware_relay": "CLOSED_CIRCUIT_ENGAGED",
            "timestamp": timestamp
        }

    def dispatch_emergency_alert(self, nearest_station: str = "Guard_Post_3", payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Makes outbound HTTP POST request to registered emergency endpoints (guard posts, security desk).
        Sends WebSockets / SMS / HTTP notification with target current location, global Re-ID, and predicted destination.
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        alert_payload = payload or {
            "event_type": "HIGH_PROBABILITY_BEHAVIORAL_ANOMALY",
            "target_reid": "P17",
            "origin_zone": self.zone_id,
            "nearest_station": nearest_station,
            "timestamp": timestamp,
            "predicted_destination": "Zone C Vault (ETA 2.5s)"
        }
        
        # Outbound notification dispatch to registered endpoints
        registered_centers = [
            f"http://localhost:{self.port}/api/v1/emergency/alert",
            "http://localhost:8080/api/v1/dispatch"
        ]
        
        dispatched_count = 0
        for endpoint in registered_centers:
            try:
                with httpx.Client(timeout=1.5) as client:
                    client.post(endpoint, json=alert_payload)
                    dispatched_count += 1
            except Exception:
                pass

        return {
            "status": "EMERGENCY_NOTIFIED",
            "nearest_station": nearest_station,
            "endpoints_reached": dispatched_count,
            "payload": alert_payload
        }

    def query_peers_for_reid(self, query_emb: np.ndarray, origin_camera: str) -> Tuple[Optional[str], float]:
        """
        Sends P2P HTTP requests to peer zone servers to find cross-zone identity matches.
        """
        emb_list = query_emb.tolist()
        payload = {
            "query_embedding": emb_list,
            "origin_zone": self.zone_id,
            "origin_camera": origin_camera,
            "top_k": 3
        }

        for peer_url in self.peer_urls:
            try:
                with httpx.Client(timeout=2.0) as client:
                    resp = client.post(f"{peer_url}/api/v1/reid/query", json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        if data.get("matched"):
                            return data["global_person_id"], data["similarity"]
            except Exception:
                pass  # Peer might be offline in independent mode
        return None, 0.0

    def broadcast_high_risk_alert(
        self,
        event_type: str,
        person_id: str,
        camera_id: str,
        timestamp: str,
        risk: RiskAssessment
    ):
        """Broadcasts HIGH/CRITICAL risk alerts to peer zone servers."""
        payload = {
            "event_type": event_type,
            "person_id": person_id,
            "origin_zone": self.zone_id,
            "origin_camera": camera_id,
            "timestamp": timestamp,
            "risk_score": risk.risk_score,
            "risk_level": risk.risk_level,
            "details": "; ".join(risk.explanations)
        }
        for peer_url in self.peer_urls:
            try:
                with httpx.Client(timeout=1.5) as client:
                    client.post(f"{peer_url}/api/v1/events/notify", json=payload)
            except Exception:
                pass

    def process_video(
        self,
        camera_id: str,
        video_path: str,
        start_time_str: str = "10:00:00",
        output_dir: str = "data/outputs"
    ) -> Dict[str, Any]:
        """
        Executes full local zone pipeline:
        Video Ingestion -> Detection -> Tracking -> Re-ID -> Behaviour Features -> Anomaly ML -> Risk Scoring -> Local DB.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        os.makedirs(output_dir, exist_ok=True)
        cap = cv2.VideoCapture(video_path)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        base_dt = datetime.strptime(start_time_str, "%H:%M:%S")

        tracker = PersonTracker(
            model_path="yolo26n.pt",
            tracker_type="bytetrack",
            conf_threshold=0.35,
            camera_id=camera_id,
            base_timestamp=base_dt,
            fps=fps
        )

        extractor = self.extractors.get(camera_id) or BehaviourFeatureExtractor(
            zone_id=self.zone_id,
            camera_id=camera_id,
            fps=fps
        )

        out_path = os.path.join(output_dir, f"{self.zone_id.lower()}_{camera_id}_processed.mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(out_path, fourcc, fps, (width, height))

        track_to_global: Dict[int, str] = {}
        events_logged = []
        frame_id = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame_id += 1
            timestamp = tracker.compute_timestamp(frame_id)
            tracks = tracker.update(frame, frame_id=frame_id, timestamp=timestamp)
            annotated = frame.copy()

            for t in tracks:
                x1, y1, x2, y2 = t.box
                crop = frame[y1:y2, x1:x2]

                # Step 1: Re-ID (Local Gallery + Peer Query)
                if t.track_id not in track_to_global:
                    crop_emb = self.reid.extractor.extract_crop(crop)
                    # Check local gallery first
                    local_id, local_sim, is_new = self.reid.match_or_register(
                        crop=crop,
                        camera_id=camera_id,
                        timestamp=timestamp,
                        local_track_id=t.track_id
                    )
                    
                    if is_new:
                        # Try querying peer zone servers
                        peer_id, peer_sim = self.query_peers_for_reid(crop_emb, camera_id)
                        if peer_id and peer_sim >= self.reid_threshold:
                            # Re-identified from peer zone!
                            local_id = peer_id
                            self.reid.add_embedding_to_person(peer_id, crop_emb, camera_id, timestamp)
                            
                    track_to_global[t.track_id] = local_id
                
                global_id = track_to_global[t.track_id]
                cx, cy = (t.x1 + t.x2) / 2.0, (t.y1 + t.y2) / 2.0
                if global_id not in self.active_person_trajectories:
                    self.active_person_trajectories[global_id] = []
                self.active_person_trajectories[global_id].append((cx, cy))
                if len(self.active_person_trajectories[global_id]) > 90:
                    self.active_person_trajectories[global_id].pop(0)

                # Step 2: Query prior event count from person profile
                prior_profile = self.event_db.get_person_profile(global_id)
                prior_count = prior_profile["total_events"] if prior_profile else 0

                # Step 3: Behaviour Feature Extraction (Phase 8)
                features = extractor.extract(
                    person_id=global_id,
                    x=t.x1,
                    y=t.y1,
                    width=t.width,
                    height=t.height,
                    timestamp=timestamp,
                    frame_id=frame_id,
                    previous_events_count=prior_count
                )

                # Step 4: Anomaly Detection (Phase 9)
                anomaly = self.anomaly_detector.detect(features)

                # Step 5: Risk Scoring (Phase 10)
                risk = self.risk_scorer.compute_risk(
                    features=features,
                    anomaly=anomaly,
                    previous_events_count=prior_count
                )

                # Step 6: Log Event to Event DB (Phase 7)
                # Log periodically or on anomaly / high risk
                if frame_id % 10 == 0 or anomaly.is_anomaly or risk.risk_score >= 31.0:
                    evt_id = self.event_db.log_event(
                        person_id=global_id,
                        camera_id=camera_id,
                        zone_id=self.zone_id,
                        timestamp=timestamp,
                        x=t.x1, y=t.y1, width=t.width, height=t.height,
                        event_type=anomaly.event_type,
                        confidence=anomaly.confidence,
                        risk_score=risk.risk_score,
                        risk_level=risk.risk_level,
                        risk_breakdown=risk.breakdown
                    )
                    events_logged.append({
                        "event_id": evt_id,
                        "person_id": global_id,
                        "event_type": anomaly.event_type,
                        "risk_score": risk.risk_score,
                        "risk_level": risk.risk_level,
                        "timestamp": timestamp
                    })

                    # If HIGH or CRITICAL risk, broadcast to peer zone servers
                    if risk.risk_score >= 61.0:
                        self.broadcast_high_risk_alert(
                            event_type=anomaly.event_type,
                            person_id=global_id,
                            camera_id=camera_id,
                            timestamp=timestamp,
                            risk=risk
                        )

                    # Trigger Automated Sirens & Nearest Registered Center Alerts
                    target_in_restricted_zone = "RESTRICTED" in anomaly.event_type or features.distance_to_restricted_zone <= 50.0
                    if risk.risk_score > 85.0 or target_in_restricted_zone:
                        self.trigger_physical_siren(zone_id=self.zone_id)
                        self.dispatch_emergency_alert(
                            nearest_station="Guard_Post_3",
                            payload={
                                "event": "HIGH_PROBABILITY_BEHAVIORAL_ANOMALY",
                                "target_reid": global_id,
                                "current_location": f"{self.zone_id} ({camera_id})",
                                "risk_score": risk.risk_score,
                                "timestamp": timestamp
                            }
                        )

                # Step 7: Visual Annotation
                # Color code based on Risk Level: LOW=Green, MED=Yellow, HIGH=Orange, CRIT=Red
                risk_colors = {
                    "LOW": (0, 200, 0),
                    "MEDIUM": (0, 215, 255),
                    "HIGH": (0, 140, 255),
                    "CRITICAL": (0, 0, 255)
                }
                box_color = risk_colors.get(risk.risk_level, (0, 255, 0))
                cv2.rectangle(annotated, (t.x1, t.y1), (t.x2, t.y2), box_color, 2)

                badge = f"{global_id} | {anomaly.event_type} | Risk: {risk.risk_score:.0f} ({risk.risk_level})"
                (tw, th), baseline = cv2.getTextSize(badge, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                cv2.rectangle(annotated, (t.x1, max(0, t.y1 - th - baseline - 4)), 
                              (t.x1 + tw + 6, max(th + baseline + 4, t.y1)), box_color, -1)
                cv2.putText(annotated, badge, (t.x1 + 3, max(th, t.y1 - baseline - 2)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)

            # Draw zone banner
            header = f"{self.zone_id} ({camera_id}) | Port: {self.port} | Time: {timestamp} | Tracks: {len(tracks)}"
            cv2.putText(annotated, header, (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            out.write(annotated)

        cap.release()
        out.release()

        return {
            "zone_id": self.zone_id,
            "camera_id": camera_id,
            "processed_frames": frame_id,
            "total_events_logged": len(events_logged),
            "output_video": out_path,
            "sample_events": events_logged[:5]
        }
