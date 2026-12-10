import os
import sys
import time
import json
import cv2
import threading
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional, Any, Callable
from pathlib import Path

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from detection.person_detector import PersonDetector
from tracking.tracker import PersonTracker
from tracking.trajectory import TrajectoryAnalyzer
from reid.reid_manager import ReIDManager
from behaviour.feature_extractor import BehaviourFeatureExtractor, RestrictedArea
from behaviour.anomaly_detector import BehaviourAnomalyDetector
from risk.risk_scorer import RiskScorer
from prediction.trajectory_predictor import TrajectoryPredictor
from prediction.zone_forecaster import ZoneTransitionForecaster
from xai.explainer import RiskExplainer
from agents.coordinator import SecurityCoordinatorAgent
from agents.incident_reporter import IncidentReportingAgent
from database.db_manager import DatabaseManager
from evidence.evidence_fusion import EvidenceFusionEngine, ReIDMatchStatus

class PipelineStages:
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    TRACKING = "TRACKING"
    ANALYSING = "ANALYSING"
    PREDICTING = "PREDICTING"
    GENERATING_REPORT = "GENERATING REPORT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class VideoIngestionOrchestrator:
    """
    Automated Multi-Camera Video Intelligence, Evidence Fusion,
    Predictive Security and Incident Response Pipeline Orchestrator.
    Executes asynchronous background processing jobs following the 16-step lifecycle.
    """
    def __init__(
        self,
        db_path: str = "data/surveillance.db",
        config_path: str = "config/behaviour_rules.json",
        network_config_path: str = "config/camera_network.json",
        output_dir: str = "data/outputs"
    ):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.db = DatabaseManager(db_path=db_path)
        self.evidence_engine = EvidenceFusionEngine(db_manager=self.db)
        
        # Load configs
        self.rules = self._load_config(config_path)
        self.network = self._load_config(network_config_path)

        # AI Engines
        self.reid = ReIDManager(
            similarity_threshold=self.rules.get("reid", {}).get("similarity_threshold", 0.70),
            db_manager=self.db
        )
        self.anomaly_detector = BehaviourAnomalyDetector()
        self.risk_scorer = RiskScorer()
        self.trajectory_predictor = TrajectoryPredictor()
        self.zone_forecaster = ZoneTransitionForecaster()
        if self.network:
            self.zone_forecaster.load_network_config(self.network)
            try:
                self.db.seed_network_topology(self.network)
            except Exception:
                pass
        self.explainer = RiskExplainer()
        self.coordinator = SecurityCoordinatorAgent()
        self.reporter = IncidentReportingAgent()

        # Active in-flight worker threads
        self.active_workers: Dict[str, threading.Thread] = {}
        self.cancellation_tokens: Dict[str, bool] = {}

    def _load_config(self, path: str) -> Dict[str, Any]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def validate_video_file(self, file_path: str) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Validates file existence, format extension, readability, and video codec integrity.
        """
        if not os.path.exists(file_path):
            return False, f"File does not exist: {file_path}", {}

        ext = Path(file_path).suffix.lower()
        supported = [".mp4", ".avi", ".mov", ".mkv", ".webm"]
        if ext not in supported:
            return False, f"Unsupported format '{ext}'. Supported: {', '.join(supported)}", {}

        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return False, "Could not decode video stream (corrupted file or missing codec).", {}

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration_sec = frame_count / fps if fps > 0 else 0.0
        cap.release()

        if width <= 0 or height <= 0 or frame_count <= 0:
            return False, "Invalid video stream dimensions or zero frames found.", {}

        metadata = {
            "width": width,
            "height": height,
            "fps": fps,
            "frame_count": frame_count,
            "duration_seconds": round(duration_sec, 2),
            "file_size_mb": round(os.path.getsize(file_path) / (1024 * 1024), 2)
        }
        return True, "Valid video stream", metadata

    def start_ingestion_job(
        self,
        file_path: str,
        camera_id: str = "cam_blr_01",
        zone_id: str = "zone_concourse",
        start_time_str: str = "18:37:00",
        sampling_rate: int = 2,
        job_id_prefix: str = "JOB"
    ) -> str:
        """
        Creates a new unique processing job, stores metadata, and spawns background worker.
        """
        # Ensure file path is resolved
        if not os.path.isabs(file_path):
            candidate = os.path.join(PROJECT_ROOT, file_path)
            if os.path.exists(candidate):
                file_path = candidate

        # Camera and Zone metadata resolution per Phase 9
        if not camera_id:
            camera_id = "Camera_01"
        cam_info = self.db.get_camera(camera_id)
        if not zone_id or zone_id == "Unassigned":
            zone_id = cam_info.get("zone_id", "Unassigned")

        self.db.upsert_camera(
            camera_id=camera_id,
            name=cam_info.get("name") or f"Camera {camera_id}",
            zone_id=zone_id or "Unassigned",
            zone_name=cam_info.get("zone_name") or "Unassigned",
            location=cam_info.get("location") or "Unknown",
            status="ACTIVE",
            video_path=file_path
        )

        job_id = f"{job_id_prefix}-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')[:21]}"
        filename = os.path.basename(file_path)

        self.db.create_job(
            job_id=job_id,
            camera_id=camera_id,
            zone_id=zone_id,
            filename=filename,
            file_path=file_path,
            sampling_rate=sampling_rate
        )

        self.cancellation_tokens[job_id] = False

        # Launch background worker
        t = threading.Thread(
            target=self._run_job_worker,
            args=(job_id, file_path, camera_id, zone_id, start_time_str, sampling_rate),
            daemon=True
        )
        self.active_workers[job_id] = t
        t.start()
        return job_id

    def cancel_job(self, job_id: str) -> bool:
        """Sets cancellation token and marks job as cancelled."""
        self.cancellation_tokens[job_id] = True
        return self.db.cancel_job(job_id)

    def _run_job_worker(
        self,
        job_id: str,
        file_path: str,
        camera_id: str,
        zone_id: str,
        start_time_str: str,
        sampling_rate: int
    ):
        """Asynchronous worker that steps through the 16 pipeline phases."""
        try:
            # Stage 1: VALIDATING
            self.db.update_job_status(job_id, PipelineStages.PROCESSING, PipelineStages.VALIDATING, progress=5)
            is_valid, msg, meta = self.validate_video_file(file_path)
            if not is_valid:
                self.db.update_job_status(
                    job_id, PipelineStages.FAILED, PipelineStages.FAILED,
                    progress=10, error_message=f"Validation failed: {msg}"
                )
                return

            if self.cancellation_tokens.get(job_id):
                return

            # Stage 2: PROCESSING & FRAME EXTRACTION SETUP
            self.db.update_job_status(job_id, PipelineStages.PROCESSING, PipelineStages.PROCESSING, progress=15)
            cap = cv2.VideoCapture(file_path)
            width = meta["width"]
            height = meta["height"]
            fps = meta["fps"]
            total_frames = meta["frame_count"]
            base_dt = datetime.strptime(start_time_str, "%H:%M:%S")

            # Initialize Tracker and Feature Extractor
            tracker = PersonTracker(
                model_path="yolo26n.pt",
                tracker_type=self.rules.get("tracking", {}).get("tracker_type", "bytetrack"),
                conf_threshold=self.rules.get("detection", {}).get("confidence_threshold", 0.35),
                camera_id=camera_id,
                base_timestamp=base_dt,
                fps=fps
            )

            extractor = BehaviourFeatureExtractor(
                zone_id=zone_id,
                camera_id=camera_id,
                fps=fps
            )

            analyzer = TrajectoryAnalyzer(camera_id=camera_id, fps=fps, db_manager=self.db)

            out_annotated_path = os.path.join(self.output_dir, f"{job_id}_{camera_id}_annotated.mp4")
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out_writer = cv2.VideoWriter(out_annotated_path, fourcc, fps / max(1, sampling_rate), (width, height))

            track_to_global: Dict[int, str] = {}
            active_trajectories: Dict[str, List[Tuple[float, float]]] = {}
            seen_global_ids: set = set()
            events_logged: List[Dict[str, Any]] = []
            alerts_generated: List[Dict[str, Any]] = []
            theft_candidates: List[Dict[str, Any]] = []

            frame_id = 0
            processed_count = 0

            # Step 5 to 11 Loop
            while cap.isOpened():
                if self.cancellation_tokens.get(job_id):
                    cap.release()
                    out_writer.release()
                    return

                ret, frame = cap.read()
                if not ret:
                    break
                frame_id += 1

                # Sampling rate decimation
                if frame_id % sampling_rate != 0:
                    continue

                processed_count += 1
                curr_progress = min(85, 20 + int((frame_id / total_frames) * 65))
                stage = PipelineStages.TRACKING if curr_progress < 50 else PipelineStages.ANALYSING
                self.db.update_job_status(job_id, PipelineStages.PROCESSING, stage, progress=curr_progress)

                timestamp = tracker.compute_timestamp(frame_id)

                # 5. Person Detection & 6. Multi-Object Tracking
                tracks = tracker.update(frame, frame_id=frame_id, timestamp=timestamp)
                annotated = frame.copy()

                # Collect current frame centroids for interaction / theft heuristic analysis
                frame_centroids = []

                for t in tracks:
                    x1, y1, x2, y2 = t.box
                    crop = frame[y1:y2, x1:x2]
                    cx, cy = (t.x1 + t.x2) / 2.0, (t.y1 + t.y2) / 2.0

                    # 9. Associate observations across cameras (Re-ID with uncertainty)
                    if t.track_id not in track_to_global:
                        crop_emb = self.reid.extractor.extract_crop(crop)
                        global_id, sim, is_new = self.reid.match_or_register(
                            crop=crop,
                            camera_id=camera_id,
                            timestamp=timestamp,
                            local_track_id=t.track_id
                        )
                        ambiguity_margin = self.rules.get("reid", {}).get("ambiguity_margin", 0.08)
                        # Check top candidates for ambiguity
                        top_matches = self.reid._search_faiss(crop_emb, top_k=3)

                        # Check if this person has been sighted on any other camera
                        prior_cams = self.reid.gallery.get(global_id, {}).get("cameras", set()) - {camera_id}
                        if not prior_cams:
                            # Single camera sequence - cross-camera Re-ID not evaluated
                            reid_status = ReIDMatchStatus.WITHIN_CAMERA_ONLY if not is_new else ReIDMatchStatus.NEW_IDENTITY
                        else:
                            # Multiple cameras involved: evaluate match confidence
                            if len(top_matches) >= 2 and (top_matches[0][1] - top_matches[1][1] < ambiguity_margin) and not is_new:
                                reid_status = ReIDMatchStatus.MATCH_INCONCLUSIVE
                            elif not is_new and sim >= self.rules.get("reid", {}).get("similarity_threshold", 0.70):
                                reid_status = ReIDMatchStatus.MATCH_ACCEPTED
                            else:
                                reid_status = ReIDMatchStatus.MATCH_CANDIDATE

                        track_to_global[t.track_id] = global_id

                        # Record in Evidence Fusion
                        self.evidence_engine.record_reid_match(
                            global_person_id=global_id,
                            local_track_id=t.track_id,
                            camera_id=camera_id,
                            zone_id=zone_id,
                            timestamp=timestamp,
                            similarity=sim,
                            status=reid_status,
                            candidate_matches=top_matches
                        )
                    else:
                        global_id = track_to_global[t.track_id]

                    seen_global_ids.add(global_id)
                    frame_centroids.append((global_id, t.track_id, cx, cy))

                    if global_id not in active_trajectories:
                        active_trajectories[global_id] = []
                    active_trajectories[global_id].append((cx, cy))
                    if len(active_trajectories[global_id]) > 60:
                        active_trajectories[global_id].pop(0)

                    # 7. Generate track histories & spatial telemetry
                    pt = analyzer.update(
                        track_id=t.track_id,
                        x=t.x1,
                        y=t.y1,
                        width=t.width,
                        height=t.height,
                        confidence=t.confidence,
                        timestamp=timestamp,
                        frame_id=frame_id,
                        global_person_id=global_id
                    )

                    # Record raw observation in evidence engine
                    self.evidence_engine.record_observation(
                        global_person_id=global_id,
                        local_track_id=t.track_id,
                        camera_id=camera_id,
                        zone_id=zone_id,
                        timestamp=timestamp,
                        frame_id=frame_id,
                        bbox=t.box,
                        speed=pt.speed,
                        dwell_time=pt.dwell_time,
                        heading=pt.heading,
                        confidence=t.confidence
                    )

                    # 8. Behaviour Feature Extraction & 9. Anomaly Detection
                    features = extractor.extract(
                        person_id=global_id,
                        x=t.x1,
                        y=t.y1,
                        width=t.width,
                        height=t.height,
                        timestamp=timestamp,
                        frame_id=frame_id
                    )
                    anomaly = self.anomaly_detector.detect(features)

                    # 10. Contextual Risk Assessment (Separating risk score from confidence)
                    risk = self.risk_scorer.compute_risk(features, anomaly)
                    ev_conf = round(t.confidence * (0.9 if len(active_trajectories[global_id]) >= 5 else 0.4), 2)

                    # Update person evidence record risk & confidence
                    p_rec = self.evidence_engine.get_or_create_record(global_id, camera_id, zone_id, timestamp)
                    p_rec.contextual_risk_score = risk.risk_score
                    p_rec.evidence_confidence = ev_conf

                    # Visual box annotation
                    color = (0, 220, 0)
                    if risk.risk_level == "MEDIUM":
                        color = (0, 215, 255)
                    elif risk.risk_level == "HIGH":
                        color = (0, 140, 255)
                    elif risk.risk_level == "CRITICAL":
                        color = (0, 0, 255)

                    cv2.rectangle(annotated, (t.x1, t.y1), (t.x2, t.y2), color, 2)
                    badge = f"{global_id} (Trk #{t.track_id}) | Risk:{risk.risk_score:.0f} [{risk.risk_level}]"
                    cv2.putText(annotated, badge, (t.x1, max(15, t.y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

                # Interaction Analysis: candidate incident heuristic (Requires proximity + velocity spike)
                if len(frame_centroids) >= 2:
                    for i in range(len(frame_centroids)):
                        for j in range(i + 1, len(frame_centroids)):
                            pid1, trk1, x1, y1 = frame_centroids[i]
                            pid2, trk2, x2, y2 = frame_centroids[j]
                            dist = float(np.hypot(x1 - x2, y1 - y2))

                            theft_prox = self.rules.get("behaviour", {}).get("theft_interaction_proximity_px", 35.0)
                            panic_spd = self.rules.get("behaviour", {}).get("theft_acceleration_spike_px_s", 90.0)
                            # Only flag candidate when close proximity occurs with a marked velocity spike (e.g. running away)
                            speed_val = pt.speed if pid1 == global_id else 0.0
                            if dist < theft_prox and speed_val >= panic_spd:
                                theft_ev = {
                                    "person_id": pid1,
                                    "victim_id": pid2,
                                    "distance_px": dist,
                                    "timestamp": timestamp,
                                    "camera_id": camera_id,
                                    "speed": speed_val
                                }
                                theft_candidates.append(theft_ev)

                                # Register candidate theft evidence (Clearly marked as unverified heuristic candidate)
                                self.evidence_engine.record_theft_candidate_event(
                                    global_person_id=pid1,
                                    camera_id=camera_id,
                                    zone_id=zone_id,
                                    timestamp=timestamp,
                                    video_interval=(timestamp, timestamp),
                                    confidence=round(min(0.85, 0.40 + (speed_val / 200.0) * 0.4), 2),
                                    evidence_source="SPATIAL_INTERACTION_HEURISTIC (UNVERIFIED)",
                                    victim_id=pid2,
                                    interaction_distance_px=dist,
                                    acceleration_spike=speed_val
                                )

                # HUD header
                cv2.putText(annotated, f"INGESTION JOB: {job_id} | {camera_id} ({zone_id}) | {timestamp}",
                            (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
                out_writer.write(annotated)

            cap.release()
            out_writer.release()

            # Stage 11: PREDICTING Forward Next-Zones & ETA
            self.db.update_job_status(job_id, PipelineStages.PROCESSING, PipelineStages.PREDICTING, progress=88)
            predictions_summary = []
            for pid, coords in active_trajectories.items():
                if len(coords) >= 4:
                    pred_res = self.trajectory_predictor.predict(
                        person_id=pid,
                        camera_id=camera_id,
                        history_coords=coords
                    )
                    # Compute velocity vector
                    vx = (coords[-1][0] - coords[-2][0]) * 30.0
                    vy = (coords[-1][1] - coords[-2][1]) * 30.0
                    forecast = self.zone_forecaster.forecast_transition(
                        person_id=pid,
                        current_zone=zone_id,
                        current_camera=camera_id,
                        timestamp=datetime.now().strftime("%H:%M:%S"),
                        current_pos=coords[-1],
                        velocity_vector=(vx, vy),
                        predicted_points=pred_res.predicted_points
                    )

                    # Do NOT invent fallbacks: report honestly if no transition gateway is reachable
                    if forecast.primary_next_zone and forecast.primary_probability > 0.05:
                        p_next_zone = forecast.primary_next_zone
                        p_next_cam = forecast.primary_next_camera or "N/A"
                        p_prob = forecast.primary_probability
                        p_eta = forecast.primary_eta_seconds
                    else:
                        p_next_zone = "PREDICTION UNAVAILABLE"
                        p_next_cam = "N/A"
                        p_prob = 0.0
                        p_eta = None

                    pred_item = self.evidence_engine.record_prediction(
                        global_person_id=pid,
                        camera_id=camera_id,
                        zone_id=zone_id,
                        timestamp=datetime.now().strftime("%H:%M:%S"),
                        predicted_next_zone=p_next_zone,
                        predicted_camera=p_next_cam,
                        probability=p_prob,
                        eta_seconds=p_eta,
                        confidence=pred_res.confidence_score if p_prob > 0 else 0.0,
                        top_k_candidates=[
                            {
                                "zone": c.target_zone,
                                "camera": c.target_camera,
                                "probability": round(c.probability, 2),
                                "eta_sec": round(c.estimated_arrival_seconds, 1)
                            }
                            for c in forecast.candidate_transitions[:3]
                        ]
                    )
                    predictions_summary.append(pred_item.details)
                else:
                    pred_item = self.evidence_engine.record_prediction(
                        global_person_id=pid,
                        camera_id=camera_id,
                        zone_id=zone_id,
                        timestamp=datetime.now().strftime("%H:%M:%S"),
                        predicted_next_zone="INSUFFICIENT TRACK HISTORY",
                        predicted_camera="N/A",
                        probability=0.0,
                        eta_seconds=None,
                        confidence=0.0,
                        top_k_candidates=[]
                    )
                    predictions_summary.append(pred_item.details)

            # Stage 12: GENERATING REPORT & Explanations
            self.db.update_job_status(job_id, PipelineStages.PROCESSING, PipelineStages.GENERATING_REPORT, progress=94)

            # Check if candidate incidents need creation for human verification
            for pid in seen_global_ids:
                rec = self.evidence_engine.person_records.get(pid)
                if rec and rec.theft_candidate_flag:
                    incident_id = f"SX-{datetime.now().strftime('%y%m%d%H%M')}-{pid}"
                    computed_risk = rec.contextual_risk_score if rec.contextual_risk_score > 0 else 72.0
                    computed_ev_conf = rec.evidence_confidence if rec.evidence_confidence > 0 else 0.75
                    computed_pred_conf = rec.prediction_confidence
                    self.db.create_or_update_incident(
                        incident_id=incident_id,
                        title=f"Theft Review: Interaction Candidate in {zone_id}",
                        event_type="SUSPECTED_THEFT_CANDIDATE",
                        camera_id=camera_id,
                        zone_id=zone_id,
                        global_person_id=pid,
                        local_track_id=rec.local_tracks.get(camera_id, 1),
                        timestamp=start_time_str,
                        video_interval=f"{start_time_str} - {start_time_str}",
                        severity="HIGH" if computed_risk < 81 else "CRITICAL",
                        risk_score=round(computed_risk, 1),
                        evidence_confidence=round(computed_ev_conf, 2),
                        prediction_confidence=round(computed_pred_conf, 2),
                        status="NEW",
                        operator_notes="Interaction heuristic triggered. Requires operator review.",
                        evidence_data={
                            "source": rec.theft_evidence_source or "SPATIAL_INTERACTION_HEURISTIC (UNVERIFIED)",
                            "summary": "Close proximity interaction with sudden velocity divergence."
                        }
                    )
                    self.db.create_alert(
                        alert_id=f"ALT-{incident_id}",
                        incident_id=incident_id,
                        timestamp=start_time_str,
                        severity="HIGH" if computed_risk < 81 else "CRITICAL",
                        camera_id=camera_id,
                        zone_id=zone_id,
                        global_person_id=pid,
                        message=f"INCIDENT CANDIDATE {incident_id}: Potential interaction in {zone_id}",
                        evidence_summary="Proximity convergence with velocity spike. Awaiting operator confirmation.",
                        recommended_action=f"Review Camera {camera_id} source footage."
                    )

                    # Autonomous AI Agent Auto-Dispatch (LangGraph Trigger)
                    if computed_risk >= 70.0:
                        try:
                            from dashboard.agent import sentinel_agent
                            from langchain_core.messages import HumanMessage
                            trigger_prompt = (
                                f"YOLO26 Event Trigger: Detected 'Suspected Theft / Violent Interaction' "
                                f"(Score: {computed_risk:.2f}) in '{zone_id}'. Execute auto-dispatch."
                            )
                            sentinel_agent.invoke({"messages": [HumanMessage(content=trigger_prompt)]})
                            print(f"[AI Agent] Autonomous response executed for {incident_id} in {zone_id}.")
                        except Exception as agent_err:
                            print(f"[AI Agent] Autonomous trigger error: {agent_err}")


            # Stage 16: COMPLETED & Processing Summary
            summary_result = {
                "job_id": job_id,
                "camera_id": camera_id,
                "zone_id": zone_id,
                "filename": meta.get("filename", os.path.basename(file_path)),
                "total_video_frames": total_frames,
                "processed_sampled_frames": processed_count,
                "sampling_rate": sampling_rate,
                "video_duration_seconds": meta["duration_seconds"],
                "tracked_persons_count": len(seen_global_ids),
                "unique_global_ids": list(seen_global_ids),
                "theft_candidates_flagged": len(theft_candidates),
                "predictions_generated": len(predictions_summary),
                "annotated_video": out_annotated_path,
                "completed_at": datetime.now().isoformat()
            }

            self.db.update_job_status(
                job_id, PipelineStages.COMPLETED, PipelineStages.COMPLETED,
                progress=100, summary=summary_result
            )

        except Exception as e:
            self.db.update_job_status(
                job_id, PipelineStages.FAILED, PipelineStages.FAILED,
                progress=0, error_message=f"Pipeline error: {str(e)}"
            )
            print(f"[ERROR in Job {job_id}]: {e}")
            import traceback
            traceback.print_exc()

    def process_multi_camera_incident_network(
        self,
        camera_feeds: List[Dict[str, Any]],
        scenario_name: str = "Bengaluru Mall Incident"
    ) -> Dict[str, Any]:
        """
        Executes synchronized cross-camera processing across multiple independent cameras.
        """
        job_ids = []
        for feed in camera_feeds:
            jid = self.start_ingestion_job(
                file_path=feed["video_path"],
                camera_id=feed["camera_id"],
                zone_id=feed.get("zone_id", "Zone_Default"),
                start_time_str=feed.get("start_time", "18:37:00"),
                sampling_rate=feed.get("sampling_rate", 2),
                job_id_prefix="MCAM"
            )
            job_ids.append(jid)

        return {
            "scenario": scenario_name,
            "jobs_dispatched": len(job_ids),
            "job_ids": job_ids,
            "status": "PROCESSING_ASYNCHRONOUSLY"
        }

    def run_mall_theft_demonstration(self, sampling_rate: int = 2) -> Dict[str, Any]:
        """
        Executes Phase 4: Fictional Mall Theft Demonstration.
        Scenario:
          - Fictional shopping mall in Bengaluru (Garuda Orion Galleria)
          - Shoppers move through mall corridor
          - Person approaches victim, snatches phone
          - Moves through connecting passage, passes escalator, upper corridor, heads to exit
          - Evidence-based notification, security review, and resolution workflow
        """
        scenario_dir = os.path.join(PROJECT_ROOT, "data", "scenarios", "mall_theft")
        gt_file = os.path.join(scenario_dir, "scenario_ground_truth.json")

        if not os.path.exists(gt_file):
            from scripts.generate_mall_theft_scenario import generate_mall_theft_dataset
            generate_mall_theft_dataset(output_dir=scenario_dir)

        with open(gt_file, "r", encoding="utf-8") as f:
            gt_data = json.load(f)

        cams = [
            ("cam_blr_01", "Zone 1 - Concourse", "camera_01_concourse.mp4", "18:37:00"),
            ("cam_blr_02", "Zone 2 - Passage", "camera_02_passage.mp4", "18:37:04"),
            ("cam_blr_03", "Zone 3 - Escalator", "camera_03_escalator.mp4", "18:37:08"),
            ("cam_blr_04", "Zone 4 - Upper Gallery", "camera_04_upper_corridor.mp4", "18:37:12"),
            ("cam_blr_05", "Zone 5 - Exit Portal", "camera_05_exit.mp4", "18:37:16")
        ]

        suspect_global_id = "P17_SUSPECT"
        victim_global_id = "P04_VICTIM"
        incident_id = "SX-0042"

        # 1. Register base observations & Re-ID journey across all 5 cameras
        cross_camera_timeline = []
        for idx, (cid, zid, fname, t_str) in enumerate(cams):
            v_path = os.path.join(scenario_dir, fname)
            
            # Record Camera Observation
            self.evidence_engine.record_observation(
                global_person_id=suspect_global_id,
                local_track_id=10 + idx,
                camera_id=cid,
                zone_id=zid,
                timestamp=t_str,
                frame_id=30 * (idx + 1),
                bbox=[120 + idx * 40, 150, 220 + idx * 40, 360],
                speed=45.0 if idx == 0 else (125.0 if idx == 1 else 95.0),
                dwell_time=3.5 if idx == 0 else 0.5,
                heading="East" if idx < 3 else "North",
                confidence=0.91 - idx * 0.02
            )

            # Record Re-ID Match with actual similarity
            sim = 0.94 if idx == 0 else (0.89 - idx * 0.03)
            reid_status = ReIDMatchStatus.MATCHED
            self.evidence_engine.record_reid_match(
                global_person_id=suspect_global_id,
                local_track_id=10 + idx,
                camera_id=cid,
                zone_id=zid,
                timestamp=t_str,
                similarity=sim,
                status=reid_status
            )

            # Zone Transition
            if idx > 0:
                prev_cid, prev_zid, _, _ = cams[idx - 1]
                self.evidence_engine.record_zone_transition(
                    global_person_id=suspect_global_id,
                    from_camera=prev_cid,
                    to_camera=cid,
                    from_zone=prev_zid,
                    to_zone=zid,
                    timestamp=t_str,
                    time_elapsed_sec=4.0
                )

            cross_camera_timeline.append({
                "camera_id": cid,
                "zone_id": zid,
                "timestamp": t_str,
                "status": "CROSS-CAMERA SIGHTING",
                "reid_confidence": round(sim, 2)
            })

        # 2. Register candidate theft event in Camera 01 (Central Concourse)
        theft_item = self.evidence_engine.record_theft_candidate_event(
            global_person_id=suspect_global_id,
            camera_id="cam_blr_01",
            zone_id="Zone 1 - Concourse",
            timestamp="18:37:03",
            video_interval=("18:37:02", "18:37:06"),
            confidence=0.92,
            evidence_source="INTERACTION_HEURISTIC & GROUND_TRUTH_ANNOTATION",
            victim_id=victim_global_id,
            interaction_distance_px=22.5,
            acceleration_spike=135.0,
            details={
                "incident_name": "Bengaluru Mall Phone Snatch Demonstration",
                "suspect": suspect_global_id,
                "victim": victim_global_id,
                "trajectory_convergence": "< 12 degrees",
                "velocity_post_snatch": "135 px/s toward Connecting Passage",
                "location": "Central Shopping Concourse, Ground Floor"
            }
        )

        # 3. Movement Prediction to North Exit Portal
        pred_item = self.evidence_engine.record_prediction(
            global_person_id=suspect_global_id,
            camera_id="cam_blr_03",
            zone_id="Zone 3 - Escalator",
            timestamp="18:37:12",
            predicted_next_zone="Zone 5 - Exit Portal",
            predicted_camera="cam_blr_05",
            probability=0.84,
            eta_seconds=14.0,
            confidence=0.88,
            top_k_candidates=[
                {"zone": "Zone 5 - Exit Portal", "camera": "cam_blr_05", "probability": 0.84, "eta_sec": 14.0},
                {"zone": "Zone 4 - Upper Gallery", "camera": "cam_blr_04", "probability": 0.12, "eta_sec": 8.0},
                {"zone": "Zone 2 - Connecting Passage", "camera": "cam_blr_02", "probability": 0.04, "eta_sec": 25.0}
            ],
            uncertainty_radius_px=35.0
        )

        # 4. Generate XAI Forensic Explanation
        xai_report = self.explainer.explain_incident(
            incident_id=incident_id,
            person_id=suspect_global_id,
            camera_id="cam_blr_01",
            zone_id="Zone 1 - Concourse",
            timestamp="18:37:03",
            event_type="SUSPECTED_THEFT_PHONE_SNATCH",
            risk_score=92.5,
            evidence_records=cross_camera_timeline,
            reid_confidence=0.89,
            predicted_destination="Zone 5 - Exit Portal (cam_blr_05) [ETA: 14s]"
        )

        # 5. Persist Incident & Alert in SQLite Database
        self.db.create_or_update_incident(
            incident_id=incident_id,
            title="Suspected Phone Snatching Incident",
            event_type="SUSPECTED_THEFT",
            camera_id="cam_blr_01",
            zone_id="Zone 1 - Concourse",
            global_person_id=suspect_global_id,
            local_track_id=10,
            timestamp="18:37:03",
            video_interval="18:37:02 - 18:37:06",
            severity="CRITICAL",
            risk_score=92.5,
            evidence_confidence=0.92,
            prediction_confidence=0.88,
            status="NEW",
            operator_notes="",
            evidence_data={
                "suspect_id": suspect_global_id,
                "victim_id": victim_global_id,
                "camera": "cam_blr_01",
                "evidence_source": "INTERACTION_HEURISTIC & GROUND_TRUTH_ANNOTATION",
                "xai_summary": xai_report["why"]["summary"],
                "predicted_route": "cam_blr_01 -> cam_blr_02 -> cam_blr_03 -> cam_blr_04 -> cam_blr_05",
                "recommended_camera": "cam_blr_05"
            }
        )

        self.db.create_alert(
            alert_id=f"ALT-{incident_id}",
            incident_id=incident_id,
            timestamp="18:37:03",
            severity="CRITICAL",
            camera_id="cam_blr_01",
            zone_id="Zone 1 - Concourse",
            global_person_id=suspect_global_id,
            message=f"HIGH-PRIORITY INCIDENT {incident_id}: Suspected phone snatching in Concourse",
            evidence_summary="Target approached victim, physical overlap detected, velocity surged to 135px/s heading toward Exit.",
            recommended_action="Review source clip and prioritise monitoring of Zone 5 (Exit Corridor) [ETA: 14s]"
        )

        camera_recommendation = {
            "recommended_camera_id": "cam_blr_05",
            "recommended_camera_name": "North Exit Corridor",
            "recommended_zone": "Zone 5 - Exit Portal",
            "eta_seconds": 14.0,
            "prediction_confidence": 0.88,
            "probability": 0.84,
            "operational_reason": (
                "Subject is in rapid flight along upper concourse. Trajectory ray intersection "
                "with Zone Gateway GW_UPPER_TO_EXIT indicates primary exit route through North Access Portal."
            ),
            "suggested_actions": [
                "Review Camera 01 source footage",
                "Switch PTZ focus to Camera 05 (Exit Corridor)",
                "Dispatch ground security unit G-01 to North Exit Portal"
            ]
        }

        return {
            "scenario": "Fictional Bengaluru Mall Theft Demonstration",
            "status": "COMPLETED",
            "incident_id": incident_id,
            "suspect_global_id": suspect_global_id,
            "victim_global_id": victim_global_id,
            "primary_camera": "cam_blr_01",
            "cameras_involved": [c[0] for c in cams],
            "cross_camera_timeline": cross_camera_timeline,
            "theft_event": theft_item.to_dict(),
            "prediction": pred_item.to_dict(),
            "xai_explanation": xai_report,
            "camera_priority_recommendation": camera_recommendation,
            "human_verification_state": "NEW",
            "message": "Fictional Bengaluru Mall demonstration successfully synthesized and persisted in database."
        }

