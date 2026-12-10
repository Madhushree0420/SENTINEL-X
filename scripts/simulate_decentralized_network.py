import os
import sys
import json
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from behaviour.feature_extractor import BehaviourFeatureExtractor, RestrictedArea, BehaviourFeatures
from behaviour.anomaly_detector import BehaviourAnomalyDetector
from risk.risk_scorer import RiskScorer
from database.event_db import EventDatabaseManager
from reid.extractor import ReIDExtractor
from reid.reid_manager import ReIDManager
from database.db_manager import DatabaseManager
from tracking.tracker import PersonTracker, TrackedPerson

import cv2
import numpy as np
from datetime import datetime

def simulate_zone_pipeline(
    zone_id: str,
    port: int,
    camera_id: str,
    video_path: str,
    start_time: str,
    peer_zone_ids: list,
    db_dir: str = "data/zones",
    output_dir: str = "data/outputs",
    restricted_boxes: list = None
):
    """Simulates a complete decentralized zone server pipeline without HTTP (offline demo)."""
    os.makedirs(db_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    print(f"\n{'=' * 60}")
    print(f"  [{zone_id}] Starting on Port {port}")
    print(f"  Camera: {camera_id} | Peers: {peer_zone_ids}")
    print(f"{'=' * 60}")

    if not os.path.exists(video_path):
        print(f"  [{zone_id}] Video not found: {video_path}")
        return

    # Initialize local components
    db = DatabaseManager(db_path=os.path.join(db_dir, f"{zone_id.lower()}_surv.db"))
    event_db = EventDatabaseManager(db_path=os.path.join(db_dir, f"{zone_id.lower()}_events.db"))
    reid = ReIDManager(similarity_threshold=0.70, db_manager=db)
    anomaly_detector = BehaviourAnomalyDetector()
    risk_scorer = RiskScorer()

    restricted_areas = []
    for box_def in (restricted_boxes or []):
        restricted_areas.append(RestrictedArea(name=box_def["name"], box=box_def["box"]))

    extractor = BehaviourFeatureExtractor(
        zone_id=zone_id,
        camera_id=camera_id,
        restricted_areas=restricted_areas
    )

    cap = cv2.VideoCapture(video_path)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    base_dt = datetime.strptime(start_time, "%H:%M:%S")
    tracker = PersonTracker(
        model_path="yolo26n.pt",
        tracker_type="bytetrack",
        conf_threshold=0.35,
        camera_id=camera_id,
        base_timestamp=base_dt,
        fps=fps
    )

    out_path = os.path.join(output_dir, f"{zone_id}_{camera_id}_decentralized.mp4")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(out_path, fourcc, fps, (width, height))

    track_to_global: dict = {}
    all_events = []
    frame_id = 0

    # Draw restricted area overlay on frames
    def draw_restricted_zones(frame):
        for ra in restricted_areas:
            x1, y1, x2, y2 = ra.box
            overlay = frame.copy()
            cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 0, 180), -1)
            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.putText(frame, f"RESTRICTED: {ra.name}", (x1 + 4, y1 + 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
        return frame

    print(f"  [{zone_id}] Processing {total_frames} frames...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        frame_id += 1
        timestamp = tracker.compute_timestamp(frame_id)
        tracks = tracker.update(frame, frame_id=frame_id, timestamp=timestamp)
        annotated = frame.copy()

        # Draw restricted zones
        annotated = draw_restricted_zones(annotated)

        for t in tracks:
            x1, y1, x2, y2 = t.box
            crop = frame[y1:y2, x1:x2]

            # Re-ID
            if t.track_id not in track_to_global:
                global_id, sim, is_new = reid.match_or_register(
                    crop=crop, camera_id=camera_id, timestamp=timestamp, local_track_id=t.track_id
                )
                track_to_global[t.track_id] = global_id
            global_id = track_to_global[t.track_id]

            prior = event_db.get_person_profile(global_id)
            prior_count = prior["total_events"] if prior else 0

            # Phase 8: Feature Extraction
            features = extractor.extract(
                person_id=global_id,
                x=t.x1, y=t.y1,
                width=t.width, height=t.height,
                timestamp=timestamp,
                frame_id=frame_id,
                previous_events_count=prior_count
            )

            # Phase 9: Anomaly Detection
            anomaly = anomaly_detector.detect(features)

            # Phase 10: Risk Scoring
            risk = risk_scorer.compute_risk(features=features, anomaly=anomaly, previous_events_count=prior_count)

            # Phase 7: Log Event Metadata
            if frame_id % 8 == 0 or anomaly.is_anomaly:
                event_db.log_event(
                    person_id=global_id, camera_id=camera_id,
                    zone_id=zone_id, timestamp=timestamp,
                    x=t.x1, y=t.y1, width=t.width, height=t.height,
                    event_type=anomaly.event_type,
                    confidence=anomaly.confidence,
                    risk_score=risk.risk_score,
                    risk_level=risk.risk_level,
                    risk_breakdown=risk.breakdown
                )
                all_events.append({
                    "person_id": global_id, "zone_id": zone_id,
                    "camera_id": camera_id, "timestamp": timestamp,
                    "event_type": anomaly.event_type,
                    "risk_score": risk.risk_score, "risk_level": risk.risk_level
                })

            # Visual annotation
            colors = {"LOW": (0, 200, 0), "MEDIUM": (0, 215, 255), "HIGH": (0, 140, 255), "CRITICAL": (0, 0, 255)}
            color = colors.get(risk.risk_level, (0, 200, 0))
            cv2.rectangle(annotated, (t.x1, t.y1), (t.x2, t.y2), color, 2)
            badge = f"{global_id} | {anomaly.event_type} | {risk.risk_score:.0f} ({risk.risk_level})"
            (tw, th), bl = cv2.getTextSize(badge, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
            cv2.rectangle(annotated, (t.x1, max(0, t.y1 - th - bl - 4)),
                          (t.x1 + tw + 6, max(th + bl + 4, t.y1)), color, -1)
            cv2.putText(annotated, badge, (t.x1 + 3, max(th, t.y1 - bl - 2)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)

            if len(t.trail) > 1:
                pts = np.array(t.trail, dtype=np.int32).reshape((-1, 1, 2))
                cv2.polylines(annotated, [pts], False, color, 2)

        header = f"{zone_id} (Port:{port}) | {camera_id} | {timestamp} | Tracks: {len(tracks)}"
        cv2.putText(annotated, header, (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        out.write(annotated)

    cap.release()
    out.release()

    print(f"  [{zone_id}] Done. Events logged: {len(all_events)} | Output: {out_path}")

    # Print risk summary
    high_risk = [e for e in all_events if e["risk_score"] >= 61.0]
    if high_risk:
        print(f"\n  [{zone_id}] ⚠️  HIGH/CRITICAL ALERTS DETECTED:")
        for e in high_risk[:3]:
            print(f"    Person {e['person_id']} | {e['event_type']} | Risk: {e['risk_score']:.0f} ({e['risk_level']}) @ {e['timestamp']}")

    return all_events


def main():
    print("=" * 60)
    print("  DECENTRALIZED SURVEILLANCE NETWORK SIMULATION")
    print("  Phases 6 to 10 — Offline Integrated Demo")
    print("=" * 60)

    cam_a = "data/videos/camera_01.mp4"
    cam_b = "data/videos/camera_02.mp4"
    cam_c = "data/videos/camera_03.mp4"

    # Check if videos exist
    if not all(os.path.exists(v) for v in [cam_a, cam_b, cam_c]):
        print("Generating multi-camera test videos...")
        from scripts.generate_multicam_dataset import generate_multi_camera_videos
        generate_multi_camera_videos("data/videos")

    # Process Zone A — Lobby/Entrance (no restricted areas)
    events_a = simulate_zone_pipeline(
        zone_id="Zone_A", port=8001,
        camera_id="Camera_C1", video_path=cam_a,
        start_time="10:02:00",
        peer_zone_ids=["Zone_B (8002)", "Zone_C (8003)"],
        restricted_boxes=[]
    )

    # Process Zone B — Hallway & Vault (restricted areas active)
    events_b = simulate_zone_pipeline(
        zone_id="Zone_B", port=8002,
        camera_id="Camera_C3", video_path=cam_b,
        start_time="10:07:00",
        peer_zone_ids=["Zone_A (8001)", "Zone_C (8003)"],
        restricted_boxes=[
            {"name": "Server_Vault", "box": [450, 150, 640, 380]},
            {"name": "Cash_Office", "box": [0, 200, 120, 320]}
        ]
    )

    # Process Zone C — Exit / Loading Dock
    events_c = simulate_zone_pipeline(
        zone_id="Zone_C", port=8003,
        camera_id="Camera_C5", video_path=cam_c,
        start_time="10:12:00",
        peer_zone_ids=["Zone_A (8001)", "Zone_B (8002)"],
        restricted_boxes=[
            {"name": "Loading_Dock_Restricted", "box": [500, 100, 640, 480]}
        ]
    )

    # Aggregate Report
    all_events = (events_a or []) + (events_b or []) + (events_c or [])
    critical_events = [e for e in all_events if e["risk_score"] >= 81.0]
    high_events = [e for e in all_events if 61.0 <= e["risk_score"] < 81.0]

    print("\n" + "=" * 60)
    print("  NETWORK-WIDE SECURITY INTELLIGENCE REPORT")
    print("=" * 60)
    print(f"  Total Events Logged:    {len(all_events)}")
    print(f"  CRITICAL Alerts (81-100): {len(critical_events)}")
    print(f"  HIGH Alerts (61-80):    {len(high_events)}")
    print(f"  MEDIUM/LOW:            {len(all_events) - len(critical_events) - len(high_events)}")
    print()
    print("  Decentralized Zone Architecture:")
    print("    Zone A (Port 8001) ←→ Zone B (Port 8002) ←→ Zone C (Port 8003)")
    print()
    print("  Output videos saved to data/outputs/")
    print("  Event databases saved to data/zones/")
    print("=" * 60)


if __name__ == "__main__":
    main()
