import os
# pyrefly: ignore [missing-import]
import cv2
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Tuple, Dict, Optional, Any
from ultralytics import YOLO

@dataclass
class TrackedPerson:
    """Represents a tracked person in a video frame with a persistent track ID."""
    track_id: int
    box: List[int]  # [x1, y1, x2, y2]
    confidence: float
    camera_id: str = "Camera_01"
    timestamp: str = ""
    frame_id: int = 0
    trail: List[Tuple[int, int]] = field(default_factory=list)
    
    @property
    def x1(self) -> int:
        return self.box[0]
        
    @property
    def y1(self) -> int:
        return self.box[1]
        
    @property
    def x2(self) -> int:
        return self.box[2]
        
    @property
    def y2(self) -> int:
        return self.box[3]
        
    @property
    def width(self) -> int:
        return max(0, self.box[2] - self.box[0])
        
    @property
    def height(self) -> int:
        return max(0, self.box[3] - self.box[1])
        
    @property
    def center(self) -> Tuple[int, int]:
        return ((self.box[0] + self.box[2]) // 2, (self.box[1] + self.box[3]) // 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "track_id": self.track_id,
            "box": self.box,
            "confidence": self.confidence,
            "camera_id": self.camera_id,
            "timestamp": self.timestamp,
            "frame_id": self.frame_id,
            "x": self.x1,
            "y": self.y1,
            "width": self.width,
            "height": self.height,
            "center_x": self.center[0],
            "center_y": self.center[1],
        }

class PersonTracker:
    """
    Multi-Object Tracker for Person Detection using ByteTrack or BoT-SORT.
    Maintains track history, handles occlusion, and outputs continuous track IDs.
    """
    def __init__(
        self,
        model_path: str = "yolo26n.pt",
        tracker_type: str = "bytetrack",  # 'bytetrack' or 'botsort'
        conf_threshold: float = 0.35,
        camera_id: str = "Camera_01",
        base_timestamp: Optional[datetime] = None,
        fps: float = 30.0,
        trail_max_len: int = 30
    ):
        self.model_path = model_path
        self.tracker_type = tracker_type.lower()
        if self.tracker_type not in ["bytetrack", "botsort"]:
            raise ValueError(f"Unsupported tracker type '{tracker_type}'. Must be 'bytetrack' or 'botsort'.")
            
        self.tracker_config = f"{self.tracker_type}.yaml"
        self.conf_threshold = conf_threshold
        self.camera_id = camera_id
        self.base_timestamp = base_timestamp or datetime.now()
        self.fps = fps if fps > 0 else 30.0
        self.trail_max_len = trail_max_len
        
        # Load YOLO model
        self.model = YOLO(model_path)
        
        # History of track trails {track_id: [(cx, cy), ...]}
        self.track_history: Dict[int, List[Tuple[int, int]]] = {}
        
        # Color mapping for persistent track visualization
        self.colors: Dict[int, Tuple[int, int, int]] = {}

    def get_color_for_id(self, track_id: int) -> Tuple[int, int, int]:
        """Generates a distinct, deterministic RGB/BGR color for each track ID."""
        if track_id not in self.colors:
            np.random.seed(track_id * 37 + 101)
            color = tuple(int(c) for c in np.random.randint(50, 255, size=3))
            self.colors[track_id] = (color[0], color[1], color[2])
        return self.colors[track_id]

    def compute_timestamp(self, frame_id: int) -> str:
        """Computes human-readable timestamp from frame index and FPS."""
        delta = timedelta(seconds=frame_id / self.fps)
        ts = self.base_timestamp + delta
        return ts.strftime("%H:%M:%S.%f")[:-3]

    def update(
        self,
        frame: np.ndarray,
        frame_id: int = 0,
        timestamp: Optional[str] = None
    ) -> List[TrackedPerson]:
        """
        Processes a video frame and updates multi-object tracking.
        Returns a list of TrackedPerson objects with persistent track IDs.
        """
        if frame is None or frame.size == 0:
            return []

        current_ts = timestamp or self.compute_timestamp(frame_id)
        
        # Run tracking with YOLO
        results = self.model.track(
            source=frame,
            persist=True,
            tracker=self.tracker_config,
            conf=self.conf_threshold,
            classes=[0],  # class 0: person
            verbose=False
        )

        tracked_persons: List[TrackedPerson] = []
        if results and len(results) > 0 and results[0].boxes is not None:
            boxes = results[0].boxes
            if boxes.id is not None:
                track_ids = boxes.id.int().cpu().tolist()
                coords = boxes.xyxy.int().cpu().tolist()
                confs = boxes.conf.cpu().tolist()
                
                h, w = frame.shape[:2]
                for track_id, box, conf in zip(track_ids, coords, confs):
                    x1, y1, x2, y2 = box
                    # Clamp boundaries
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(w - 1, x2), min(h - 1, y2)
                    
                    if x2 > x1 and y2 > y1:
                        center = ((x1 + x2) // 2, (y1 + y2) // 2)
                        
                        # Update trail history
                        if track_id not in self.track_history:
                            self.track_history[track_id] = []
                        self.track_history[track_id].append(center)
                        if len(self.track_history[track_id]) > self.trail_max_len:
                            self.track_history[track_id].pop(0)
                            
                        tracked_persons.append(TrackedPerson(
                            track_id=track_id,
                            box=[x1, y1, x2, y2],
                            confidence=round(conf, 4),
                            camera_id=self.camera_id,
                            timestamp=current_ts,
                            frame_id=frame_id,
                            trail=list(self.track_history[track_id])
                        ))
        return tracked_persons

    def annotate_frame(
        self,
        frame: np.ndarray,
        tracks: List[TrackedPerson],
        draw_trails: bool = True
    ) -> np.ndarray:
        """
        Renders bounding boxes, Track IDs, and trajectory trails on the frame.
        """
        annotated = frame.copy()
        
        for track in tracks:
            color = self.get_color_for_id(track.track_id)
            x1, y1, x2, y2 = track.box
            
            # Draw bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            
            # Draw ID label badge
            label = f"Person #{track.track_id} ({track.confidence:.2f})"
            (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(
                annotated,
                (x1, max(0, y1 - th - baseline - 4)),
                (x1 + tw + 6, max(th + baseline + 4, y1)),
                color,
                -1
            )
            cv2.putText(
                annotated,
                label,
                (x1 + 3, max(th, y1 - baseline - 2)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )
            
            # Draw movement trajectory trail
            if draw_trails and len(track.trail) > 1:
                points = np.array(track.trail, dtype=np.int32).reshape((-1, 1, 2))
                cv2.polylines(annotated, [points], isClosed=False, color=color, thickness=2)
                # Draw small circles on path points
                for pt in track.trail[-5:]:
                    cv2.circle(annotated, pt, 3, color, -1)

        # Header info
        header_text = f"Tracker: {self.tracker_type.upper()} | {self.camera_id} | Active Tracks: {len(tracks)}"
        cv2.putText(annotated, header_text, (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        return annotated
