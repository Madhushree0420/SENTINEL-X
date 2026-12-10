import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import cv2
import json
import argparse
import numpy as np
import pandas as pd
from datetime import datetime
from tracking.tracker import PersonTracker
from tracking.trajectory import TrajectoryAnalyzer
from database.db_manager import DatabaseManager

def main():
    parser = argparse.ArgumentParser(description="Phase 4: Movement Trajectory & Spatial-Temporal Analytics")
    parser.add_argument("--input", type=str, default="data/videos/camera_01.mp4", help="Path to input video")
    parser.add_argument("--output", type=str, default="data/videos/camera_01_trajectory.mp4", help="Path to save output video")
    parser.add_argument("--camera-id", type=str, default="Camera_A1", help="Camera identifier")
    parser.add_argument("--tracker", type=str, default="bytetrack", choices=["bytetrack", "botsort"], help="Tracker algorithm")
    parser.add_argument("--db", type=str, default="data/surveillance.db", help="Path to SQLite database")
    parser.add_argument("--show", action="store_true", help="Display tracking GUI window")
    parser.add_argument("--export-csv", type=str, default="data/trajectory_camera_01.csv", help="Path to export trajectory CSV")
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output

    if not os.path.exists(input_path):
        print(f"Error: Input video not found at {input_path}")
        return

    print(f"=== [Phase 4] Movement Trajectory & Spatial Analytics ===")
    print(f"Camera ID: {args.camera_id}")
    print(f"Database: {args.db}")
    print(f"Input: {input_path}")

    # Initialize DB manager
    db = DatabaseManager(db_path=args.db)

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

    analyzer = TrajectoryAnalyzer(camera_id=args.camera_id, fps=fps, db_manager=db)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    frame_id = 0
    raw_points_list = []

    print(f"Processing trajectory analysis for {total_frames} frames...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_id += 1
        tracks = tracker.update(frame, frame_id=frame_id)
        annotated_frame = frame.copy()

        for t in tracks:
            pt = analyzer.update(
                track_id=t.track_id,
                x=t.x1,
                y=t.y1,
                width=t.width,
                height=t.height,
                confidence=t.confidence,
                timestamp=t.timestamp,
                frame_id=frame_id
            )

            raw_points_list.append({
                "person_id": f"P{t.track_id}",
                "camera_id": args.camera_id,
                "timestamp": t.timestamp,
                "frame_id": frame_id,
                "x": t.x1,
                "y": t.y1,
                "width": t.width,
                "height": t.height,
                "center_x": pt.center_x,
                "center_y": pt.center_y,
                "confidence": t.confidence,
                "speed": round(pt.speed, 2),
                "dwell_time": round(pt.dwell_time, 2),
                "heading": pt.heading
            })

            # Visualization
            color = tracker.get_color_for_id(t.track_id)
            cv2.rectangle(annotated_frame, (t.x1, t.y1), (t.x2, t.y2), color, 2)
            
            # Badge with speed and heading
            badge = f"P{t.track_id} | {pt.speed:.1f}px/s | {pt.heading}"
            if pt.dwell_time >= 2.0:
                badge += f" | STOPPED {pt.dwell_time:.1f}s"
                
            cv2.putText(
                annotated_frame,
                badge,
                (t.x1, max(20, t.y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                color,
                2
            )

            # Draw trail
            if len(t.trail) > 1:
                pts = np.array(t.trail, dtype=np.int32).reshape((-1, 1, 2))
                cv2.polylines(annotated_frame, [pts], isClosed=False, color=color, thickness=2)

        out.write(annotated_frame)

        if frame_id % 30 == 0 or frame_id == total_frames:
            print(f"[Frame {frame_id:04d}/{total_frames:04d}] Processed trajectories for {len(tracks)} active persons")

        if args.show:
            cv2.imshow("Trajectory Analysis", annotated_frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    out.release()
    if args.show:
        cv2.destroyAllWindows()

    # Export to CSV
    if args.export_csv and raw_points_list:
        os.makedirs(os.path.dirname(os.path.abspath(args.export_csv)), exist_ok=True)
        df = pd.DataFrame(raw_points_list)
        df.to_csv(args.export_csv, index=False)
        print(f"\nSaved trajectory points CSV to: {args.export_csv}")

    # Display sample trajectory output format as requested:
    # Example: P1 | Camera_A1 | 10:02:01 | 120 | 300
    print("\n--- Sample Trajectory Records Logged ---")
    for row in raw_points_list[:8]:
        print(f"{row['person_id']} | {row['camera_id']} | {row['timestamp']} | {row['x']} | {row['y']} | Speed: {row['speed']} px/s | Heading: {row['heading']}")

    # Print Summary Analysis
    summaries = analyzer.get_all_summaries()
    print("\n=== Trajectory Analytical Summaries ===")
    for s in summaries:
        print(f"Track #{s['track_id']}: Duration={s['duration_seconds']}s, Dist={s['total_distance_pixels']}px, AvgSpeed={s['avg_speed_px_per_sec']}px/s, Stops={s['stops_detected']}")

    print(f"\n[Phase 4 Complete] Video saved to: {output_path}")

if __name__ == "__main__":
    main()
