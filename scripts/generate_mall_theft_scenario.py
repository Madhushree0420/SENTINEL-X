import os
import sys
import json
import cv2
import numpy as np
from datetime import datetime, timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def generate_mall_theft_dataset(
    source_video: str = "data/videos/sample_raw_cctv.mp4",
    output_dir: str = "data/scenarios/mall_theft",
    fps: float = 15.0
):
    """
    Builds the 5 multi-camera video streams for the fictional Bengaluru Mall Theft Scenario:
      Cam 01: Central Shopping Concourse (Zone 1) - Pedestrians entering, suspect approaches victim
      Cam 02: Connecting Passage (Zone 2) - Cross-camera transit into corridor
      Cam 03: Escalator Junction (Zone 3) - Vertical transit hub
      Cam 04: Upper-Floor Corridor (Zone 4) - Rapid movement along concourse
      Cam 05: North Exit Corridor (Zone 5) - Movement toward exit portal
    Uses actual CCTV footage so YOLO26 person detection, ByteTrack tracking,
    and FAISS Re-ID extract genuine visual features and bounding boxes.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    if not os.path.exists(source_video):
        # Fallback to camera_01.mp4 if sample_raw_cctv is missing
        source_video = "data/videos/camera_01.mp4"
        
    cap = cv2.VideoCapture(source_video)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open source video: {source_video}")

    raw_frames = []
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        raw_frames.append(frame)
    cap.release()

    total_raw = len(raw_frames)
    print(f"Loaded {total_raw} frames from {source_video}")

    cam_segments = [
        {
            "id": "cam_blr_01",
            "name": "Central Shopping Concourse",
            "zone": "Zone 1 - Concourse",
            "start_frame": 0,
            "end_frame": min(120, total_raw),
            "filename": "camera_01_concourse.mp4",
            "title": "CAM 01: CENTRAL CONCOURSE [ZONE 1]",
            "incident_camera": True,
            "incident_interval": ["18:37:03", "18:37:07"],
            "incident_frames": [45, 95]
        },
        {
            "id": "cam_blr_02",
            "name": "Connecting Passage",
            "zone": "Zone 2 - Passage",
            "start_frame": min(100, max(0, total_raw - 150)),
            "end_frame": min(220, total_raw),
            "filename": "camera_02_passage.mp4",
            "title": "CAM 02: CONNECTING PASSAGE [ZONE 2]",
            "incident_camera": False
        },
        {
            "id": "cam_blr_03",
            "name": "Escalator Junction",
            "zone": "Zone 3 - Escalator",
            "start_frame": min(200, max(0, total_raw - 150)),
            "end_frame": min(320, total_raw),
            "filename": "camera_03_escalator.mp4",
            "title": "CAM 03: ESCALATOR JUNCTION [ZONE 3]",
            "incident_camera": False
        },
        {
            "id": "cam_blr_04",
            "name": "Upper-Floor Corridor",
            "zone": "Zone 4 - Upper Gallery",
            "start_frame": min(300, max(0, total_raw - 150)),
            "end_frame": min(420, total_raw),
            "filename": "camera_04_upper_corridor.mp4",
            "title": "CAM 04: UPPER-FLOOR CORRIDOR [ZONE 4]",
            "incident_camera": False
        },
        {
            "id": "cam_blr_05",
            "name": "North Exit Corridor",
            "zone": "Zone 5 - Exit",
            "start_frame": min(400, max(0, total_raw - 150)),
            "end_frame": min(520, total_raw),
            "filename": "camera_05_exit.mp4",
            "title": "CAM 05: NORTH EXIT PORTAL [ZONE 5]",
            "incident_camera": False
        }
    ]

    base_time = datetime.strptime("2026-10-14 18:37:00", "%Y-%m-%d %H:%M:%S")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')

    ground_truth = {
        "scenario_name": "Fictional Bengaluru Mall Incident Demonstration",
        "facility": "Garuda Orion Galleria, Bengaluru",
        "synthetic_generation_notice": "Synchronized CCTV scenario with annotated incident ground truth for research evaluation.",
        "start_time": base_time.isoformat(),
        "incident": {
            "incident_id": "SX-BLR-0042",
            "event_type": "SUSPECTED_THEFT_PHONE_SNATCH",
            "camera_incident_primary": "cam_blr_01",
            "zone_primary": "Zone 1 - Concourse",
            "snatch_frame_interval": [45, 95],
            "snatch_time_interval": ["18:37:03.000", "18:37:06.333"],
            "suspect_global_id": "P_SUSPECT",
            "victim_global_id": "P_VICTIM",
            "flight_path_cameras": ["cam_blr_01", "cam_blr_02", "cam_blr_03", "cam_blr_04", "cam_blr_05"],
            "expected_destination_zone": "Zone 5 - Exit (cam_blr_05)"
        },
        "camera_metadata": {}
    }

    for idx, seg in enumerate(cam_segments):
        out_path = os.path.join(output_dir, seg["filename"])
        slice_frames = raw_frames[seg["start_frame"]:seg["end_frame"]]
        if not slice_frames:
            slice_frames = raw_frames[:100]

        h, w = slice_frames[0].shape[:2]
        out = cv2.VideoWriter(out_path, fourcc, fps, (w, h))

        cam_start_time = base_time + timedelta(seconds=idx * 3.5)

        for f_idx, f in enumerate(slice_frames):
            frame = f.copy()
            cur_time = cam_start_time + timedelta(seconds=f_idx / fps)
            ts_str = cur_time.strftime("%H:%M:%S.%f")[:-3]

            # Professional CCTV HUD banner
            cv2.rectangle(frame, (0, 0), (w, 32), (15, 20, 25), -1)
            cv2.putText(frame, seg["title"], (12, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 2)
            cv2.putText(frame, f"{ts_str} IST", (w - 180, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 1)
            cv2.circle(frame, (w - 200, 18), 5, (0, 0, 255), -1)

            out.write(frame)

        out.release()
        print(f"Generated {seg['id']}: {out_path} ({len(slice_frames)} frames)")

        ground_truth["camera_metadata"][seg["id"]] = {
            "name": seg["name"],
            "zone": seg["zone"],
            "filename": seg["filename"],
            "path": out_path,
            "fps": fps,
            "resolution": [w, h],
            "total_frames": len(slice_frames),
            "start_time": cam_start_time.isoformat(),
            "incident_camera": seg["incident_camera"]
        }

    gt_path = os.path.join(output_dir, "scenario_ground_truth.json")
    with open(gt_path, "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, indent=2)

    print(f"Scenario configuration written to {gt_path}")
    return ground_truth

if __name__ == "__main__":
    generate_mall_theft_dataset()
