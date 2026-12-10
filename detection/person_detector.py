import os
import cv2
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Tuple, Optional, Dict, Any
from ultralytics import YOLO

@dataclass
class PersonDetection:
    """Represents a single detected person in a video frame."""
    box: List[int]  # [x1, y1, x2, y2]
    confidence: float
    class_id: int = 0
    class_name: str = "person"
    camera_id: str = "Camera_01"
    timestamp: str = ""
    frame_id: int = 0
    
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
        d = asdict(self)
        d["center_x"] = self.center[0]
        d["center_y"] = self.center[1]
        d["width"] = self.width
        d["height"] = self.height
        return d

class PersonDetector:
    """YOLO26-based person detector with camera metadata and timestamp tracking."""
    
    def __init__(
        self,
        model_path: str = "yolo26n.pt",
        conf_threshold: float = 0.35,
        camera_id: str = "Camera_01",
        base_timestamp: Optional[datetime] = None,
        fps: float = 30.0,
        device: Optional[str] = None
    ):
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.camera_id = camera_id
        self.base_timestamp = base_timestamp or datetime.now()
        self.fps = fps if fps > 0 else 30.0
        self.device = device
        
        # Load YOLO model
        self.model = YOLO(model_path)
        if device is not None:
            self.model.to(device)
            
    def compute_timestamp(self, frame_id: int) -> str:
        """Computes a realistic timestamp based on frame index and FPS."""
        delta = timedelta(seconds=frame_id / self.fps)
        ts = self.base_timestamp + delta
        return ts.strftime("%H:%M:%S.%f")[:-3]

    def detect(
        self,
        frame: np.ndarray,
        frame_id: int = 0,
        timestamp: Optional[str] = None
    ) -> List[PersonDetection]:
        """Runs YOLO inference and filters detections for the 'person' class (class ID 0)."""
        if frame is None or frame.size == 0:
            return []
            
        current_ts = timestamp or self.compute_timestamp(frame_id)
        results = self.model(frame, conf=self.conf_threshold, verbose=False)
        
        detections: List[PersonDetection] = []
        if results and len(results) > 0:
            boxes = results[0].boxes
            for box in boxes:
                cls_id = int(box.cls[0].item())
                if cls_id == 0:  # COCO class 0: person
                    conf = float(box.conf[0].item())
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    
                    # Clamp to image boundaries
                    h, w = frame.shape[:2]
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(w - 1, x2), min(h - 1, y2)
                    
                    if x2 > x1 and y2 > y1:
                        detections.append(PersonDetection(
                            box=[x1, y1, x2, y2],
                            confidence=round(conf, 4),
                            class_id=0,
                            class_name="person",
                            camera_id=self.camera_id,
                            timestamp=current_ts,
                            frame_id=frame_id
                        ))
        return detections

    def annotate_frame(
        self,
        frame: np.ndarray,
        detections: List[PersonDetection],
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2
    ) -> np.ndarray:
        """Draws bounding boxes, confidence scores, and metadata on the frame."""
        annotated = frame.copy()
        for det in detections:
            x1, y1, x2, y2 = det.box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness)
            
            # Badge label
            label = f"Person {det.confidence:.2f}"
            (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated, (x1, max(0, y1 - th - baseline - 4)), 
                          (x1 + tw + 6, max(th + baseline + 4, y1)), color, -1)
            cv2.putText(
                annotated,
                label,
                (x1 + 3, max(th, y1 - baseline - 2)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 0),
                1,
                cv2.LINE_AA
            )
            
        # Draw camera ID and frame info banner
        cam_banner = f"{self.camera_id} | Persons: {len(detections)}"
        cv2.putText(annotated, cam_banner, (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        return annotated
