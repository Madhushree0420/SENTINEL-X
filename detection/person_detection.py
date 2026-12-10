import os
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import cv2
import json
import argparse
from datetime import datetime
from detection.person_detector import PersonDetector

def main():
    parser = argparse.ArgumentParser(description="Phase 2: YOLO26 Person Detection")
    parser.add_argument("--input", type=str, default="data/videos/camera_01.mp4", help="Path to input video")
    parser.add_argument("--output", type=str, default="data/videos/camera_01_detected.mp4", help="Path to save output video")
    parser.add_argument("--camera-id", type=str, default="Camera_A1", help="Camera identifier")
    parser.add_argument("--conf", type=float, default=0.35, help="Detection confidence threshold")
    parser.add_argument("--show", action="store_true", help="Display video in a GUI window during processing")
    parser.add_argument("--log-json", type=str, default=None, help="Optional path to save JSON detection logs")
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output

    if not os.path.exists(input_path):
        print(f"Error: Input video not found at {input_path}")
        print("Please generate test videos first (e.g., python scripts/generate_multicam_dataset.py).")
        return

    print(f"=== [Phase 2] YOLO26 Person Detection ===")
    print(f"Camera ID: {args.camera_id}")
    print(f"Input: {input_path}")
    print(f"Confidence Threshold: {args.conf}")

    detector = PersonDetector(
        model_path="yolo26n.pt",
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
    detector.fps = fps

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    all_detections_log = []
    frame_id = 0
    total_detected_instances = 0

    print(f"Processing {total_frames} frames ({width}x{height} @ {fps:.1f} fps)...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_id += 1
        detections = detector.detect(frame, frame_id=frame_id)
        total_detected_instances += len(detections)

        # Log detections format: Person | Temp ID | Bounding Box | Confidence | Timestamp | Camera ID
        for det in detections:
            det_dict = det.to_dict()
            all_detections_log.append(det_dict)

        annotated_frame = detector.annotate_frame(frame, detections)
        out.write(annotated_frame)

        if frame_id % 30 == 0 or frame_id == total_frames:
            print(f"[Frame {frame_id:04d}/{total_frames:04d}] Detected: {len(detections)} person(s)")

        if args.show:
            cv2.imshow(f"Person Detection - {args.camera_id}", annotated_frame)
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
            json.dump(all_detections_log, f, indent=2)
        print(f"Detection logs saved to: {args.log_json}")

    print(f"\n[Phase 2 Complete]")
    print(f"Processed: {frame_id} frames")
    print(f"Total Person Detections: {total_detected_instances}")
    print(f"Output Video: {output_path}")

if __name__ == "__main__":
    main()
