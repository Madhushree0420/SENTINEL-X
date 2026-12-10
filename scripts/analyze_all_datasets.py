import os
import sys
from pathlib import Path
import argparse
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from detection.person_detector import PersonDetector
import cv2

def run_dataset_analysis(category_filter=None, max_videos=5, max_frames_per_video=150):
    videos_dir = Path(PROJECT_ROOT) / "data" / "videos"
    output_dir = Path(PROJECT_ROOT) / "data" / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    all_videos = sorted(videos_dir.glob("*.mp4"))
    
    if category_filter:
        all_videos = [v for v in all_videos if category_filter.lower() in v.name.lower()]
        
    all_videos = all_videos[:max_videos]
    
    print("="*70)
    print("        SENTINEL-X DATASET VIDEO BATCH AI ANALYZER")
    print("="*70)
    print(f"Total videos selected for analysis: {len(all_videos)}")
    print(f"Max frames per video: {max_frames_per_video}")
    print("="*70)

    detector = PersonDetector(model_path="yolo26n.pt", conf_threshold=0.35)

    results = []

    for idx, video_path in enumerate(all_videos, 1):
        print(f"\n[{idx}/{len(all_videos)}] Analyzing: {video_path.name}...")
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            print(f"  ❌ Error opening video {video_path.name}")
            continue

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        
        frames_processed = 0
        total_person_dets = 0
        
        while cap.isOpened() and frames_processed < max_frames_per_video:
            ret, frame = cap.read()
            if not ret:
                break
            dets = detector.detect(frame, frame_id=frames_processed)
            total_person_dets += len(dets)
            frames_processed += 1
            
        cap.release()
        
        print(f"  ✓ Processed {frames_processed} frames | Detected {total_person_dets} person instances")
        results.append({
            "video": video_path.name,
            "frames": frames_processed,
            "detections": total_person_dets
        })

    print("\n" + "="*70)
    print("                   ANALYSIS COMPLETED")
    print("="*70)
    for r in results:
        print(f"  • {r['video']:<35} -> {r['detections']:>4} detections in {r['frames']} frames")
    print("="*70)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch analyze surveillance dataset videos")
    parser.add_argument("--filter", type=str, default=None, help="Filter videos by name/type (e.g. assault, stealing, fighting)")
    parser.add_argument("--max-videos", type=int, default=5, help="Number of videos to process")
    parser.add_argument("--max-frames", type=int, default=100, help="Frames to process per video")
    args = parser.parse_args()

    run_dataset_analysis(category_filter=args.filter, max_videos=args.max_videos, max_frames_per_video=args.max_frames)
