import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import cv2
import json
import argparse
import numpy as np
from datetime import datetime
from tracking.tracker import PersonTracker
from behaviour.feature_extractor import BehaviourFeatureExtractor
from behaviour.anomaly_detector import BehaviourAnomalyDetector
from risk.risk_scorer import RiskScorer
from xai.explainer import RiskExplainer
from xai.heatmap_generator import SpatialHeatmapGenerator

def draw_xai_panel(frame: np.ndarray, explanation, box: list):
    """Draws XAI feature attribution cards and narrative panel on the frame."""
    h, w = frame.shape[:2]
    
    # 1. Overlay semi-transparent bottom narrative card
    overlay = frame.copy()
    panel_h = 70
    cv2.rectangle(overlay, (10, h - panel_h - 10), (w - 10, h - 10), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
    cv2.rectangle(frame, (10, h - panel_h - 10), (w - 10, h - 10), (0, 180, 255), 1)

    # Narrative text
    driver_text = f"XAI PRIMARY DRIVER: {explanation.primary_threat_driver.upper()} (Risk: {explanation.risk_score:.0f}/100 - {explanation.risk_level})"
    cv2.putText(frame, driver_text, (20, h - panel_h + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
    
    action_text = f"ACTION: {explanation.recommended_action}"
    cv2.putText(frame, action_text, (20, h - panel_h + 38), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 255, 120), 1, cv2.LINE_AA)

    # 2. Draw Top Feature Attribution breakdown on right corner
    x1, y1, x2, y2 = box
    if explanation.contributions:
        top_contrib = max(explanation.contributions, key=lambda c: c.contribution_score)
        if top_contrib.contribution_score > 0:
            badge = f"{top_contrib.display_name}: +{top_contrib.percentage_weight:.0f}%"
            cv2.putText(frame, badge, (x1, max(20, y1 - 25)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)

def main():
    parser = argparse.ArgumentParser(description="Phase 8: Explainable AI (XAI) Attribution & Heatmap CLI")
    parser.add_argument("--input", type=str, default="data/videos/camera_01.mp4", help="Path to input video")
    parser.add_argument("--output", type=str, default="data/videos/camera_01_xai.mp4", help="Path to save XAI output video")
    parser.add_argument("--camera-id", type=str, default="Camera_A1", help="Camera identifier")
    parser.add_argument("--zone-id", type=str, default="zone_a", help="Zone identifier")
    parser.add_argument("--tracker", type=str, default="bytetrack", choices=["bytetrack", "botsort"], help="Tracker algorithm")
    parser.add_argument("--export-json", type=str, default="data/xai_explanations.json", help="Export path for XAI JSON report")
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output

    if not os.path.exists(input_path):
        print(f"Error: Input video not found at {input_path}")
        return

    print(f"=== [Phase 8] Explainable AI (XAI) Attribution Engine ===")
    print(f"Camera ID: {args.camera_id} | Zone ID: {args.zone_id}")
    print(f"Input: {input_path}")

    tracker = PersonTracker(
        model_path="yolo26n.pt",
        tracker_type=args.tracker,
        conf_threshold=0.35,
        camera_id=args.camera_id
    )

    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print(f"Error: Could not open video file {input_path}")
        return

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    tracker.fps = fps

    extractor = BehaviourFeatureExtractor(
        zone_id=args.zone_id,
        camera_id=args.camera_id,
        restricted_areas=[{"name": "Server_Rack_Perimeter", "box": [480, 200, 620, 420]}]
    )
    anomaly_detector = BehaviourAnomalyDetector()
    risk_scorer = RiskScorer()
    explainer = RiskExplainer()
    heatmap_gen = SpatialHeatmapGenerator()

    # Track histories: track_id -> list of (cx, cy)
    track_histories = {}
    xai_audit_logs = []

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    frame_idx = 0
    print(f"Processing {total_frames} frames with XAI Heatmaps...")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Detect and track
        tracks = tracker.update(frame, frame_id=frame_idx, timestamp=timestamp)

        # Collect all active trajectory coordinates for heatmap blending
        all_coords = []
        for t in tracks:
            tid = t.track_id
            cx, cy = t.center
            if tid not in track_histories:
                track_histories[tid] = []
            track_histories[tid].append((float(cx), float(cy)))
            all_coords.extend(track_histories[tid][-30:])

        # Apply spatial dwell heatmap
        if all_coords:
            frame = heatmap_gen.generate_trajectory_heatmap(frame, all_coords, kernel_radius=30)

        for track in tracks:
            tid = track.track_id
            x1, y1, x2, y2 = track.box

            # Extract features
            features = extractor.extract(
                person_id=f"P{tid}",
                x=x1,
                y=y1,
                width=x2 - x1,
                height=y2 - y1,
                timestamp=timestamp,
                frame_id=frame_idx,
                previous_events_count=0
            )

            # Anomaly & Risk
            anomaly = anomaly_detector.detect(features)
            risk = risk_scorer.compute_risk(features, anomaly, previous_events_count=0)

            # XAI Attribution Report
            explanation = explainer.explain(features, anomaly, risk, previous_events_count=0)

            # Draw visual focus rings & annotations
            frame = heatmap_gen.generate_feature_saliency_overlay(
                frame,
                box=[x1, y1, x2, y2],
                risk_score=risk.risk_score,
                primary_feature=explanation.primary_threat_driver
            )

            # Draw bounding box
            risk_colors = {
                "LOW": (0, 200, 0),
                "MEDIUM": (0, 215, 255),
                "HIGH": (0, 140, 255),
                "CRITICAL": (0, 0, 255)
            }
            color = risk_colors.get(risk.risk_level, (0, 255, 0))
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"P{tid} ({risk.risk_score:.0f})", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            # Draw bottom XAI narrative panel
            draw_xai_panel(frame, explanation, [x1, y1, x2, y2])

            # Export log periodically
            if frame_idx % 15 == 0 or anomaly.is_anomaly:
                xai_audit_logs.append({
                    "frame_id": frame_idx,
                    "person_id": f"P{tid}",
                    "camera_id": args.camera_id,
                    "timestamp": timestamp,
                    "risk_score": risk.risk_score,
                    "risk_level": risk.risk_level,
                    "primary_driver": explanation.primary_threat_driver,
                    "natural_language_summary": explanation.natural_language_summary,
                    "recommended_action": explanation.recommended_action,
                    "feature_contributions": [
                        {
                            "name": c.display_name,
                            "raw": f"{c.raw_value} {c.unit}",
                            "points": c.contribution_score,
                            "percentage": c.percentage_weight,
                            "severity": c.severity_level
                        }
                        for c in explanation.contributions
                    ]
                })

        out.write(frame)

    cap.release()
    out.release()

    if args.export_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.export_json)), exist_ok=True)
        with open(args.export_json, "w") as f:
            json.dump(xai_audit_logs, f, indent=2)
        print(f"Exported XAI audit logs to {args.export_json}")

    print(f"XAI Video saved to {output_path}")

if __name__ == "__main__":
    main()
