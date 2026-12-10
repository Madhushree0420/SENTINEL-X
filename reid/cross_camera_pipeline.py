import os
import cv2
import json
import argparse
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional, Any
from datetime import datetime, timedelta

from tracking.tracker import PersonTracker
from tracking.trajectory import TrajectoryAnalyzer
from database.db_manager import DatabaseManager
from reid.reid_manager import ReIDManager

class CrossCameraPipeline:
    """
    End-to-end multi-camera surveillance and Re-ID pipeline.
    Connects Detection, Tracking, Trajectory Analytics, and FAISS Re-ID across multiple cameras.
    """
    def __init__(
        self,
        db_path: str = "data/surveillance.db",
        reid_similarity_threshold: float = 0.70,
        tracker_type: str = "bytetrack",
        output_dir: str = "data/outputs",
        conf_threshold: float = 0.35
    ):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.db = DatabaseManager(db_path=db_path)
        self.reid = ReIDManager(similarity_threshold=reid_similarity_threshold, db_manager=self.db)
        self.tracker_type = tracker_type
        self.conf_threshold = conf_threshold
        
        # Mapping: {(camera_id, local_track_id): global_person_id}
        self.track_to_global_map: Dict[Tuple[str, int], str] = {}
        
        # Color mapping for global IDs for consistent cross-camera visualization
        self.global_colors: Dict[str, Tuple[int, int, int]] = {}

    def get_color_for_global_id(self, global_id: str) -> Tuple[int, int, int]:
        """Provides a consistent color for each global identity across all cameras."""
        if global_id not in self.global_colors:
            # Deterministic color generation based on hash
            h = abs(hash(global_id))
            np.random.seed(h % 1000000)
            color = tuple(int(c) for c in np.random.randint(50, 255, size=3))
            self.global_colors[global_id] = (color[0], color[1], color[2])
        return self.global_colors[global_id]

    def process_camera_stream(
        self,
        camera_id: str,
        video_path: str,
        start_time_str: str = "10:00:00",
        show: bool = False
    ) -> Dict[str, Any]:
        """
        Processes a single camera video feed through the full pipeline:
        Detection -> Tracking -> Re-ID -> Trajectory Analytics -> Database.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video not found at {video_path}")

        print(f"\n--- Processing Stream: {camera_id} ({video_path}) ---")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video at {video_path}")

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        base_dt = datetime.strptime(start_time_str, "%H:%M:%S")

        tracker = PersonTracker(
            model_path="yolo26n.pt",
            tracker_type=self.tracker_type,
            conf_threshold=self.conf_threshold,
            camera_id=camera_id,
            base_timestamp=base_dt,
            fps=fps
        )
        
        analyzer = TrajectoryAnalyzer(camera_id=camera_id, fps=fps, db_manager=self.db)

        out_path = os.path.join(self.output_dir, f"{camera_id}_processed.mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(out_path, fourcc, fps, (width, height))

        frame_id = 0
        camera_detections_count = 0
        seen_global_ids = set()

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame_id += 1
            timestamp = tracker.compute_timestamp(frame_id)
            
            # Step 1 & 2: Detection & Tracking
            tracks = tracker.update(frame, frame_id=frame_id, timestamp=timestamp)
            annotated_frame = frame.copy()

            for t in tracks:
                camera_detections_count += 1
                map_key = (camera_id, t.track_id)
                
                # Extract person crop
                x1, y1, x2, y2 = t.box
                crop = frame[y1:y2, x1:x2]
                
                # Step 3: Re-ID Matching or Registration
                if map_key not in self.track_to_global_map:
                    global_id, sim, is_new = self.reid.match_or_register(
                        crop=crop,
                        camera_id=camera_id,
                        timestamp=timestamp,
                        local_track_id=t.track_id
                    )
                    self.track_to_global_map[map_key] = global_id
                    status_str = "NEW PERSON" if is_new else f"RE-IDENTIFIED (sim: {sim:.2f})"
                    print(f"  [{camera_id} @ {timestamp}] Track #{t.track_id} -> Assigned Global ID {global_id} [{status_str}]")
                else:
                    global_id = self.track_to_global_map[map_key]
                    # Periodically update embedding for moving person
                    if frame_id % 15 == 0 and crop.size > 0:
                        emb = self.reid.extractor.extract_crop(crop)
                        self.reid.add_embedding_to_person(global_id, emb, camera_id, timestamp)

                seen_global_ids.add(global_id)

                # Step 4: Trajectory & Spatial-Temporal Analytics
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

                # Visualization with Global ID and Trajectory
                color = self.get_color_for_global_id(global_id)
                cv2.rectangle(annotated_frame, (t.x1, t.y1), (t.x2, t.y2), color, 2)
                
                label = f"{global_id} (Trk #{t.track_id}) | {pt.speed:.0f}px/s | {pt.heading}"
                if pt.dwell_time >= 2.0:
                    label += f" | DWELL {pt.dwell_time:.1f}s"
                    
                (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                cv2.rectangle(annotated_frame, (t.x1, max(0, t.y1 - th - baseline - 4)), 
                              (t.x1 + tw + 6, max(th + baseline + 4, t.y1)), color, -1)
                cv2.putText(
                    annotated_frame,
                    label,
                    (t.x1 + 3, max(th, t.y1 - baseline - 2)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 0, 0),
                    1,
                    cv2.LINE_AA
                )

                # Draw trail
                if len(t.trail) > 1:
                    pts = np.array(t.trail, dtype=np.int32).reshape((-1, 1, 2))
                    cv2.polylines(annotated_frame, [pts], isClosed=False, color=color, thickness=2)

            # Camera Header
            header = f"{camera_id} | Time: {timestamp} | Active: {len(tracks)} | Global IDs: {list(seen_global_ids)}"
            cv2.putText(annotated_frame, header, (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            out.write(annotated_frame)
            
            if show:
                cv2.imshow(f"Feed: {camera_id}", annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        cap.release()
        out.release()
        if show:
            cv2.destroyAllWindows()

        return {
            "camera_id": camera_id,
            "processed_frames": frame_id,
            "detections_count": camera_detections_count,
            "global_ids_seen": list(seen_global_ids),
            "output_video": out_path,
            "trajectories": analyzer.get_all_summaries()
        }

    def process_multi_camera_network(
        self,
        camera_feeds: List[Dict[str, str]],
        show: bool = False
    ) -> Dict[str, Any]:
        """
        Executes cross-camera surveillance across multiple feeds.
        camera_feeds example: [
            {"camera_id": "Camera_A", "video_path": "data/videos/cam_A.mp4", "start_time": "10:02:00"},
            {"camera_id": "Camera_B", "video_path": "data/videos/cam_B.mp4", "start_time": "10:07:00"},
            {"camera_id": "Camera_C", "video_path": "data/videos/cam_C.mp4", "start_time": "10:12:00"}
        ]
        """
        results = []
        print("\n=======================================================")
        print("   STARTING MULTI-CAMERA RE-ID & SURVEILLANCE PIPELINE ")
        print("=======================================================")
        
        for feed in camera_feeds:
            res = self.process_camera_stream(
                camera_id=feed["camera_id"],
                video_path=feed["video_path"],
                start_time_str=feed.get("start_time", "10:00:00"),
                show=show
            )
            results.append(res)

        # Build cross-camera history report
        timeline = self.db.get_cross_camera_timeline()
        summary_stats = self.db.get_summary_stats()

        print("\n=======================================================")
        print("           CROSS-CAMERA RE-ID JOURNEY REPORT           ")
        print("=======================================================")
        
        # Group sightings by global person ID
        journeys: Dict[str, List[Dict[str, Any]]] = {}
        for entry in timeline:
            pid = entry["global_person_id"]
            if pid not in journeys:
                journeys[pid] = []
            journeys[pid].append(entry)

        for pid, sightings in journeys.items():
            print(f"\nPerson ID: {pid}")
            cam_path_str = " -> ".join([f"{s['camera_id']} ({s['start_time']} - {s['end_time']})" for s in sightings])
            print(f"  Journey Path: {cam_path_str}")
            for s in sightings:
                print(f"    - {s['camera_id']}: Enter @ {s['start_time']}, Exit @ {s['end_time']}, Frames: {s['frames_present']}, AvgSpeed: {s['avg_speed']:.1f}px/s")

        return {
            "camera_results": results,
            "cross_camera_timeline": timeline,
            "journeys": journeys,
            "stats": summary_stats
        }
