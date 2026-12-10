import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import argparse
from reid.cross_camera_pipeline import CrossCameraPipeline
from scripts.generate_multicam_dataset import generate_multi_camera_videos

def main():
    parser = argparse.ArgumentParser(description="End-to-End Decentralized Multi-Camera Surveillance & Re-ID System")
    parser.add_argument("--tracker", type=str, default="bytetrack", choices=["bytetrack", "botsort"], help="Tracking algorithm")
    parser.add_argument("--reid-threshold", type=float, default=0.70, help="Re-ID similarity matching threshold")
    parser.add_argument("--conf", type=float, default=0.35, help="YOLO detection confidence threshold")
    parser.add_argument("--db", type=str, default="data/surveillance.db", help="SQLite database path")
    parser.add_argument("--output-dir", type=str, default="data/outputs", help="Output directory for processed videos")
    parser.add_argument("--generate-data", action="store_true", help="Generate synthetic multi-camera dataset before running")
    parser.add_argument("--show", action="store_true", help="Display visual GUI window during processing")
    args = parser.parse_args()

    print("==================================================================")
    print("      DECENTRALIZED SURVEILLANCE & RE-ID SYSTEM (PHASES 2-5)      ")
    print("==================================================================")
    print(f"Tracker: {args.tracker.upper()}")
    print(f"Re-ID Cosine Threshold: {args.reid_threshold}")
    print(f"Detection Confidence: {args.conf}")
    print(f"Database: {args.db}")

    # Check or generate test video data
    cam_a = "data/videos/camera_01.mp4"
    cam_b = "data/videos/camera_02.mp4"
    cam_c = "data/videos/camera_03.mp4"

    if args.generate_data or not (os.path.exists(cam_a) and os.path.exists(cam_b) and os.path.exists(cam_c)):
        print("\nMulti-camera videos missing or generation requested. Generating test feeds...")
        generate_multi_camera_videos("data/videos")

    # Define multi-camera feeds with chronological timestamps
    camera_feeds = [
        {"camera_id": "Camera_A", "video_path": cam_a, "start_time": "10:02:00"},
        {"camera_id": "Camera_B", "video_path": cam_b, "start_time": "10:07:00"},
        {"camera_id": "Camera_C", "video_path": cam_c, "start_time": "10:12:00"}
    ]

    pipeline = CrossCameraPipeline(
        db_path=args.db,
        reid_similarity_threshold=args.reid_threshold,
        tracker_type=args.tracker,
        output_dir=args.output_dir,
        conf_threshold=args.conf
    )

    results = pipeline.process_multi_camera_network(camera_feeds, show=args.show)

    print("\n==================================================================")
    print("                    SYSTEM EXECUTION COMPLETED                    ")
    print("==================================================================")
    print(f"Summary Statistics:")
    for k, v in results["stats"].items():
        print(f"  - {k}: {v}")
    print(f"\nAll processed videos saved to: {args.output_dir}")
    print(f"Database saved to: {args.db}")

if __name__ == "__main__":
    main()
