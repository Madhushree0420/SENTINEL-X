import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import cv2
import json
import argparse
from datetime import datetime
from tracking.tracker import PersonTracker

def main():
    parser = argparse.ArgumentParser(description="Phase 3: Multi-Object Tracking (ByteTrack / BoT-SORT)")
    parser.add_argument("--input", type=str, default="data/videos/camera_01.mp4", help="Path to input video")
    parser.add_argument("--output", type=str, default="data/videos/camera_01_tracked.mp4", help="Path to save tracked video")
    parser.add_argument("--tracker", type=str, default="bytetrack", choices=["bytetrack", "botsort"], help="Tracker type")
    parser.add_argument("--camera-id", type=str, default="Camera_A1", help="Camera identifier")
    parser.add_argument("--conf", type=float, default=0.35, help="Detection confidence threshold")
    parser.add_argument("--show", action="store_true", help="Display tracking video in a GUI window")
    parser.add_argument("--log-json", type=str, default=None, help="Optional path to save JSON tracking logs")
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output

    if not os.path.exists(input_path):
        print(f"Error: Input video not found at {input_path}")
        return

    print(f"=== [Phase 3] Multi-Object Tracking ===")
    print(f"Tracker: {args.tracker.upper()}")
    print(f"Camera ID: {args.camera_id}")
    print(f"Input: {input_path}")

    tracker = PersonTracker(
        model_path="yolo26n.pt",
        tracker_type=args.tracker,
        conf_threshold=args.conf,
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

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    all_tracks_log = []
    frame_id = 0
    unique_track_ids = set()

    print(f"Running Multi-Object Tracking on {total_frames} frames...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_id += 1
        tracks = tracker.update(frame, frame_id=frame_id)
        
        for t in tracks:
            unique_track_ids.add(t.track_id)
            all_tracks_log.append(t.to_dict())

        annotated_frame = tracker.annotate_frame(frame, tracks, draw_trails=True)
        out.write(annotated_frame)

        if frame_id % 30 == 0 or frame_id == total_frames:
            print(f"[Frame {frame_id:04d}/{total_frames:04d}] Active Tracks: {len(tracks)} (Total Unique IDs seen: {len(unique_track_ids)})")

        if args.show:
            cv2.imshow(f"Multi-Object Tracking - {args.camera_id}", annotated_frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("Interrupted by user.")
                break

    cap.release()
    out.release()
    if args.show:
        cv2.destroyAllWindows()

    if args.log_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.log_json)), exist_ok=True)
        with open(args.log_json, "w") as f:
            json.dump(all_tracks_log, f, indent=2)
        print(f"Tracking logs saved to: {args.log_json}")

    print(f"\n[Phase 3 Complete]")
    print(f"Processed Frames: {frame_id}")
    print(f"Total Unique Track IDs: {len(unique_track_ids)} (IDs: {sorted(list(unique_track_ids))})")
    print(f"Output Video: {output_path}")

if __name__ == "__main__":
    main()
