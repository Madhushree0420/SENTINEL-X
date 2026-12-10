import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import cv2
import json
import math
import argparse
import numpy as np
from datetime import datetime
from tracking.tracker import PersonTracker
from tracking.trajectory import TrajectoryAnalyzer
from prediction.trajectory_predictor import TrajectoryPredictor
from prediction.zone_forecaster import ZoneTransitionForecaster

def draw_prediction_overlay(frame: np.ndarray, current_pos: tuple, predicted_points: list, forecast_report, restricted_warning: bool, breach_zone: str):
    """Draws predicted trajectory spline, uncertainty radii, and next-zone destination banner."""
    cx, cy = int(current_pos[0]), int(current_pos[1])
    
    # 1. Draw future trajectory path line
    pts = [(cx, cy)]
    for pt in predicted_points:
        pts.append((int(pt.x), int(pt.y)))
        
    for i in range(len(pts) - 1):
        pt1 = pts[i]
        pt2 = pts[i + 1]
        
        # Color transition from Green to Yellow/Red if approaching restricted zone
        if restricted_warning:
            color = (0, 140, 255) if i < len(pts) // 2 else (0, 0, 255)
        else:
            color = (0, 255, 180)
            
        cv2.line(frame, pt1, pt2, color, 2, cv2.LINE_AA)
        
    # 2. Draw uncertainty radius at end step
    if predicted_points:
        end_pt = predicted_points[-1]
        cv2.circle(frame, (int(end_pt.x), int(end_pt.y)), int(max(4, end_pt.uncertainty_radius)), (0, 255, 255), 1, cv2.LINE_AA)
        cv2.circle(frame, (int(end_pt.x), int(end_pt.y)), 4, (0, 255, 255), -1)
        
    # 3. Destination banner
    if forecast_report and forecast_report.primary_next_zone:
        dest_text = f"Next: {forecast_report.primary_next_zone.upper()} ({int(forecast_report.primary_probability*100)}% | ETA {forecast_report.primary_eta_seconds}s)"
        cv2.putText(frame, dest_text, (cx - 40, cy - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 220, 0), 1, cv2.LINE_AA)
        
    # 4. Warning alert
    if restricted_warning:
        warn_text = f"ALERT: Impending breach -> {breach_zone}!"
        cv2.putText(frame, warn_text, (cx - 50, cy - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2, cv2.LINE_AA)

def main():
    parser = argparse.ArgumentParser(description="Phase 7: Trajectory & Destination Prediction CLI")
    parser.add_argument("--input", type=str, default="data/videos/camera_01.mp4", help="Path to input video")
    parser.add_argument("--output", type=str, default="data/videos/camera_01_predicted.mp4", help="Path to save output video")
    parser.add_argument("--camera-id", type=str, default="Camera_A1", help="Camera identifier")
    parser.add_argument("--zone-id", type=str, default="zone_a", help="Zone identifier")
    parser.add_argument("--tracker", type=str, default="bytetrack", choices=["bytetrack", "botsort"], help="Tracker algorithm")
    parser.add_argument("--horizon", type=float, default=2.0, help="Prediction horizon in seconds")
    parser.add_argument("--export-json", type=str, default="data/trajectory_predictions.json", help="Export path for predictions JSON")
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output

    if not os.path.exists(input_path):
        print(f"Error: Input video not found at {input_path}")
        return

    print(f"=== [Phase 7] Trajectory & Destination Prediction ===")
    print(f"Camera ID: {args.camera_id} | Zone ID: {args.zone_id}")
    print(f"Prediction Horizon: {args.horizon} seconds")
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

    predictor = TrajectoryPredictor(fps=fps, prediction_horizon_seconds=args.horizon)
    forecaster = ZoneTransitionForecaster()

    # Track histories: track_id -> list of (cx, cy)
    track_histories = {}
    prediction_logs = []

    # Example restricted zone in camera FOV
    restricted_zones = [
        {"name": "Server_Rack_Perimeter", "box": [480, 200, 620, 420]}
    ]

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    frame_idx = 0
    print(f"Processing {total_frames} frames...")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Draw restricted zone boundary
        for rz in restricted_zones:
            rx1, ry1, rx2, ry2 = rz["box"]
            cv2.rectangle(frame, (rx1, ry1), (rx2, ry2), (0, 0, 200), 2)
            cv2.putText(frame, f"RESTRICTED: {rz['name']}", (rx1, ry1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 220), 1)

        # Detect and track
        tracks = tracker.update(frame, frame_id=frame_idx, timestamp=timestamp)

        for track in tracks:
            tid = track.track_id
            cx, cy = track.center
            
            if tid not in track_histories:
                track_histories[tid] = []
            track_histories[tid].append((float(cx), float(cy)))

            # Draw current bounding box & ID
            x1, y1, x2, y2 = track.box
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 180, 0), 2)
            cv2.putText(frame, f"P{tid}", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 180, 0), 2)

            # Predict future trajectory
            history = track_histories[tid]
            pred_result = predictor.predict(
                person_id=f"P{tid}",
                camera_id=args.camera_id,
                history_coords=history,
                restricted_zones=restricted_zones
            )

            # Velocity vector (from last 5 frames)
            if len(history) >= 2:
                recent = history[-min(len(history), 6):]
                vx = (recent[-1][0] - recent[0][0]) * (fps / max(1, len(recent) - 1))
                vy = (recent[-1][1] - recent[0][1]) * (fps / max(1, len(recent) - 1))
            else:
                vx, vy = 0.0, 0.0

            # Destination forecast
            forecast = forecaster.forecast_transition(
                person_id=f"P{tid}",
                current_zone=args.zone_id,
                current_camera=args.camera_id,
                timestamp=timestamp,
                current_pos=(cx, cy),
                velocity_vector=(vx, vy),
                predicted_points=pred_result.predicted_points
            )

            # Render Visual Overlay
            draw_prediction_overlay(
                frame=frame,
                current_pos=(cx, cy),
                predicted_points=pred_result.predicted_points,
                forecast_report=forecast,
                restricted_warning=pred_result.restricted_zone_warning,
                breach_zone=pred_result.warning_zone_name or ""
            )

            # Log prediction sample periodically
            if frame_idx % 15 == 0:
                prediction_logs.append({
                    "frame_id": frame_idx,
                    "person_id": f"P{tid}",
                    "current_pos": [cx, cy],
                    "speed": round(math.hypot(vx, vy), 2),
                    "confidence": pred_result.confidence_score,
                    "predicted_horizon_s": args.horizon,
                    "predicted_path_len_px": pred_result.predicted_path_length,
                    "next_zone": forecast.primary_next_zone,
                    "next_zone_prob": forecast.primary_probability,
                    "eta_seconds": forecast.primary_eta_seconds,
                    "restricted_warning": pred_result.restricted_zone_warning
                })

        out.write(frame)

    cap.release()
    out.release()

    # Save JSON log
    if args.export_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.export_json)), exist_ok=True)
        with open(args.export_json, "w") as f:
            json.dump(prediction_logs, f, indent=2)
        print(f"Exported prediction logs to {args.export_json}")

    print(f"Prediction video saved to {output_path}")

if __name__ == "__main__":
    main()
