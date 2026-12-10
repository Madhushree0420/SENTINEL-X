import math
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
from datetime import datetime

@dataclass
class TrajectoryPoint:
    x: int
    y: int
    width: int
    height: int
    center_x: int
    center_y: int
    confidence: float
    timestamp: str
    frame_id: int
    speed: float = 0.0          # Pixels per second
    dwell_time: float = 0.0     # Accumulated seconds in stationary zone
    heading: str = "Stationary" # Heading direction

class PersonTrajectory:
    """
    Maintains and analyzes the trajectory history of an individual person.
    Calculates speed, dwell time, stop detection, and movement direction.
    """
    def __init__(
        self,
        track_id: int,
        camera_id: str,
        fps: float = 30.0,
        stationary_radius: float = 25.0,  # Max pixels movement to be considered stationary
        min_stop_duration: float = 2.0     # Seconds required to declare a "stop zone"
    ):
        self.track_id = track_id
        self.camera_id = camera_id
        self.fps = fps if fps > 0 else 30.0
        self.stationary_radius = stationary_radius
        self.min_stop_duration = min_stop_duration
        
        self.points: List[TrajectoryPoint] = []
        self.stop_zones: List[Dict[str, Any]] = []
        self.current_stationary_anchor: Optional[Tuple[int, int]] = None
        self.current_stationary_frames: int = 0
        self.total_distance_pixels: float = 0.0

    @staticmethod
    def compute_heading(dx: float, dy: float, threshold: float = 1.5) -> str:
        """Determines compass heading from displacement vector (dx, dy)."""
        dist = math.hypot(dx, dy)
        if dist < threshold:
            return "Stationary"
        
        # Angle in degrees (-180 to 180). Note: image y increases downwards.
        angle = math.degrees(math.atan2(-dy, dx))
        if -22.5 <= angle < 22.5:
            return "East"
        elif 22.5 <= angle < 67.5:
            return "North-East"
        elif 67.5 <= angle < 112.5:
            return "North"
        elif 112.5 <= angle < 157.5:
            return "North-West"
        elif angle >= 157.5 or angle < -157.5:
            return "West"
        elif -157.5 <= angle < -112.5:
            return "South-West"
        elif -112.5 <= angle < -67.5:
            return "South"
        elif -67.5 <= angle < -22.5:
            return "South-East"
        return "Stationary"

    def add_point(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        confidence: float,
        timestamp: str,
        frame_id: int
    ) -> TrajectoryPoint:
        """Adds a new coordinate point and computes spatial-temporal metrics."""
        cx = x + width // 2
        cy = y + height // 2
        
        speed = 0.0
        heading = "Stationary"
        dwell_time = 0.0

        if self.points:
            prev = self.points[-1]
            frame_diff = max(1, frame_id - prev.frame_id)
            time_diff = frame_diff / self.fps
            
            dx = cx - prev.center_x
            dy = cy - prev.center_y
            disp = math.hypot(dx, dy)
            self.total_distance_pixels += disp
            
            speed = disp / time_diff if time_diff > 0 else 0.0
            heading = self.compute_heading(dx, dy)

            # Dwell time and stationary detection
            if self.current_stationary_anchor is None:
                self.current_stationary_anchor = (cx, cy)
                self.current_stationary_frames = 1
            else:
                dist_from_anchor = math.hypot(
                    cx - self.current_stationary_anchor[0],
                    cy - self.current_stationary_anchor[1]
                )
                if dist_from_anchor <= self.stationary_radius:
                    self.current_stationary_frames += frame_diff
                    dwell_time = self.current_stationary_frames / self.fps
                    
                    if dwell_time >= self.min_stop_duration:
                        # Log or update stopping zone
                        if not self.stop_zones or self.stop_zones[-1].get("active") is False:
                            self.stop_zones.append({
                                "center": self.current_stationary_anchor,
                                "start_time": timestamp,
                                "duration_seconds": dwell_time,
                                "active": True
                            })
                        else:
                            self.stop_zones[-1]["duration_seconds"] = dwell_time
                else:
                    # Moved away from anchor -> reset anchor
                    if self.stop_zones and self.stop_zones[-1].get("active") is True:
                        self.stop_zones[-1]["active"] = False
                    self.current_stationary_anchor = (cx, cy)
                    self.current_stationary_frames = 1
                    dwell_time = 0.0
        else:
            self.current_stationary_anchor = (cx, cy)
            self.current_stationary_frames = 1

        point = TrajectoryPoint(
            x=x,
            y=y,
            width=width,
            height=height,
            center_x=cx,
            center_y=cy,
            confidence=confidence,
            timestamp=timestamp,
            frame_id=frame_id,
            speed=speed,
            dwell_time=dwell_time,
            heading=heading
        )
        self.points.append(point)
        return point

    def get_summary(self) -> Dict[str, Any]:
        """Generates analytical summary of movement trajectory."""
        if not self.points:
            return {}
        
        speeds = [p.speed for p in self.points]
        dwell_times = [p.dwell_time for p in self.points]
        first_pt = self.points[0]
        last_pt = self.points[-1]
        
        duration = len(self.points) / self.fps
        
        return {
            "track_id": self.track_id,
            "camera_id": self.camera_id,
            "start_time": first_pt.timestamp,
            "end_time": last_pt.timestamp,
            "duration_seconds": round(duration, 2),
            "start_position": (first_pt.center_x, first_pt.center_y),
            "end_position": (last_pt.center_x, last_pt.center_y),
            "total_distance_pixels": round(self.total_distance_pixels, 2),
            "avg_speed_px_per_sec": round(float(np.mean(speeds)), 2),
            "max_speed_px_per_sec": round(float(np.max(speeds)), 2),
            "max_dwell_time_sec": round(float(np.max(dwell_times)), 2),
            "stops_detected": len(self.stop_zones),
            "stop_details": self.stop_zones,
            "latest_heading": last_pt.heading
        }

class TrajectoryAnalyzer:
    """
    Coordinates trajectories for all active tracks in a camera feed.
    Integrates with SQLite DB for automated persistence.
    """
    def __init__(self, camera_id: str = "Camera_01", fps: float = 30.0, db_manager=None):
        self.camera_id = camera_id
        self.fps = fps
        self.db = db_manager
        self.trajectories: Dict[int, PersonTrajectory] = {}

    def update(
        self,
        track_id: int,
        x: int,
        y: int,
        width: int,
        height: int,
        confidence: float,
        timestamp: str,
        frame_id: int,
        global_person_id: Optional[str] = None
    ) -> TrajectoryPoint:
        """Updates trajectory point for a track ID and saves to DB."""
        if track_id not in self.trajectories:
            self.trajectories[track_id] = PersonTrajectory(
                track_id=track_id,
                camera_id=self.camera_id,
                fps=self.fps
            )
            
        traj = self.trajectories[track_id]
        pt = traj.add_point(x, y, width, height, confidence, timestamp, frame_id)
        
        # Persist to database if db_manager is present
        if self.db is not None:
            self.db.insert_trajectory_point(
                local_track_id=track_id,
                global_person_id=global_person_id,
                camera_id=self.camera_id,
                timestamp=timestamp,
                frame_id=frame_id,
                x=x,
                y=y,
                width=width,
                height=height,
                center_x=pt.center_x,
                center_y=pt.center_y,
                confidence=confidence,
                speed=pt.speed,
                dwell_time=pt.dwell_time,
                heading=pt.heading
            )
        return pt

    def get_all_summaries(self) -> List[Dict[str, Any]]:
        """Returns summaries for all recorded trajectories."""
        return [t.get_summary() for t in self.trajectories.values()]
