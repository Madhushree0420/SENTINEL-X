import math
import numpy as np
from dataclasses import dataclass, asdict, field
from typing import List, Tuple, Dict, Optional, Any

@dataclass
class RestrictedArea:
    """Represents a sensitive or off-limits zone in the camera FOV (e.g. Vault, Server Rack)."""
    name: str
    box: List[int]  # [x1, y1, x2, y2]
    
    def distance_to_point(self, cx: int, cy: int) -> float:
        """Computes minimum Euclidean distance from coordinate (cx, cy) to the restricted bounding box."""
        x1, y1, x2, y2 = self.box
        # Distance along X
        dx = max(0, x1 - cx, cx - x2)
        # Distance along Y
        dy = max(0, y1 - cy, cy - y2)
        return math.hypot(dx, dy)

@dataclass
class BehaviourFeatures:
    """Feature vector encapsulating human movement and behavioral metrics."""
    person_id: str
    camera_id: str
    zone_id: str
    timestamp: str
    x: int
    y: int
    width: int
    height: int
    center_x: int
    center_y: int
    
    loitering_duration: float = 0.0          # Seconds spent stationary in area
    movement_speed: float = 0.0              # Current speed (px/sec)
    avg_speed: float = 0.0                   # Average speed (px/sec)
    max_speed: float = 0.0                   # Max observed speed
    direction_changes: int = 0               # Number of sharp direction reversals
    distance_travelled: float = 0.0          # Cumulative path distance
    path_deviation: float = 1.0              # Tortuosity ratio: path_len / (displacement + 1)
    distance_to_restricted_zone: float = 999.0 # Distance in px to closest restricted area
    restricted_approach_rate: float = 0.0    # Closing speed towards restricted boundary
    pacing_count: int = 0                    # Repeated back-and-forth pacing oscillations
    time_in_area: float = 0.0                # Total duration seen in camera (seconds)
    previous_events_count: int = 0           # Prior security infractions

    def to_feature_vector(self) -> np.ndarray:
        """Returns 8-dimensional numerical feature vector for ML Anomaly Detection."""
        return np.array([
            self.loitering_duration,
            self.movement_speed,
            self.direction_changes,
            self.path_deviation,
            min(self.distance_to_restricted_zone, 500.0),
            self.restricted_approach_rate,
            self.pacing_count,
            self.time_in_area
        ], dtype=np.float32)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class BehaviourFeatureExtractor:
    """
    Phase 8: Behaviour Feature Extraction.
    Converts raw trajectory point sequences into spatial-temporal behavioral metrics:
    - Loitering dwell duration
    - Repeated pacing detection (A -> B -> A -> B)
    - Restricted area approach velocity & proximity
    - Path deviation / tortuosity
    """
    def __init__(
        self,
        zone_id: str = "Zone_A",
        camera_id: str = "Camera_01",
        fps: float = 25.0,
        restricted_areas: Optional[List[RestrictedArea]] = None,
        stationary_radius: float = 30.0,
        loitering_time_threshold: float = 3.0
    ):
        self.zone_id = zone_id
        self.camera_id = camera_id
        self.fps = fps if fps > 0 else 25.0
        self.restricted_areas = [
            ra if isinstance(ra, RestrictedArea) else RestrictedArea(name=ra.get("name", "Restricted"), box=ra.get("box", [0, 0, 0, 0]))
            for ra in (restricted_areas or [])
        ]
        self.stationary_radius = stationary_radius
        self.loitering_time_threshold = loitering_time_threshold

        # Trajectory buffer per person: {person_id: [dict(x, y, cx, cy, time, speed, heading), ...]}
        self.history: Dict[str, List[Dict[str, Any]]] = {}
        
        # Pacing tracker per person: {person_id: {"reversals": int, "headings": list, "last_extrema": tuple}}
        self.pacing_state: Dict[str, Dict[str, Any]] = {}

    def _detect_pacing(self, person_id: str, current_cx: int, current_cy: int, heading: str) -> int:
        """
        Detects back-and-forth oscillation along horizontal or vertical axis (A -> B -> A -> B).
        """
        if person_id not in self.pacing_state:
            self.pacing_state[person_id] = {
                "headings": [],
                "pacing_count": 0,
                "last_reversal_pos": (current_cx, current_cy),
                "last_reversal_time": 0
            }

        state = self.pacing_state[person_id]
        if heading in ["East", "West", "North", "South"]:
            if not state["headings"] or state["headings"][-1] != heading:
                state["headings"].append(heading)
                # Check for direct reversal (e.g. East -> West or North -> South)
                if len(state["headings"]) >= 2:
                    h1, h2 = state["headings"][-2], state["headings"][-1]
                    is_opp = (h1 == "East" and h2 == "West") or (h1 == "West" and h2 == "East") or \
                             (h1 == "North" and h2 == "South") or (h1 == "South" and h2 == "North")
                    if is_opp:
                        # Verify significant travel between reversals
                        dist = math.hypot(
                            current_cx - state["last_reversal_pos"][0],
                            current_cy - state["last_reversal_pos"][1]
                        )
                        if dist >= 40.0:
                            state["pacing_count"] += 1
                            state["last_reversal_pos"] = (current_cx, current_cy)

        return state["pacing_count"]

    def extract(
        self,
        person_id: str,
        x: int,
        y: int,
        width: int,
        height: int,
        timestamp: str,
        frame_id: int,
        previous_events_count: int = 0
    ) -> BehaviourFeatures:
        """
        Processes new detection coordinates and computes comprehensive behavioral features.
        """
        cx = x + width // 2
        cy = y + height // 2

        if person_id not in self.history:
            self.history[person_id] = []

        pts = self.history[person_id]
        
        # Calculate instantaneous speed & heading
        speed = 0.0
        heading = "Stationary"
        dwell_time = 0.0

        if pts:
            prev = pts[-1]
            frame_diff = max(1, frame_id - prev["frame_id"])
            time_diff = frame_diff / self.fps
            
            dx = cx - prev["cx"]
            dy = cy - prev["cy"]
            disp = math.hypot(dx, dy)
            speed = disp / time_diff if time_diff > 0 else 0.0

            if disp > 2.0:
                angle = math.degrees(math.atan2(-dy, dx))
                if -45 <= angle < 45:
                    heading = "East"
                elif 45 <= angle < 135:
                    heading = "North"
                elif angle >= 135 or angle < -135:
                    heading = "West"
                else:
                    heading = "South"

        # Record point in history
        pts.append({
            "frame_id": frame_id,
            "timestamp": timestamp,
            "x": x, "y": y, "w": width, "h": height,
            "cx": cx, "cy": cy,
            "speed": speed,
            "heading": heading
        })

        # Calculate metrics across history
        speeds = [p["speed"] for p in pts]
        avg_speed = float(np.mean(speeds))
        max_speed = float(np.max(speeds))

        # Total distance travelled
        total_dist = 0.0
        direction_changes = 0
        for i in range(1, len(pts)):
            d = math.hypot(pts[i]["cx"] - pts[i-1]["cx"], pts[i]["cy"] - pts[i-1]["cy"])
            total_dist += d
            if pts[i]["heading"] != pts[i-1]["heading"] and pts[i]["heading"] != "Stationary" and pts[i-1]["heading"] != "Stationary":
                direction_changes += 1

        # Path deviation / Tortuosity
        first_pt = pts[0]
        net_disp = math.hypot(cx - first_pt["cx"], cy - first_pt["cy"])
        path_deviation = total_dist / (net_disp + 1.0) if net_disp > 0 else 1.0

        # Loitering duration: Time spent within stationary radius of current position
        stationary_frames = 0
        for p in reversed(pts):
            if math.hypot(cx - p["cx"], cy - p["cy"]) <= self.stationary_radius:
                stationary_frames += 1
            else:
                break
        loitering_duration = stationary_frames / self.fps

        # Distance to closest restricted area
        min_restricted_dist = 999.0
        approach_rate = 0.0
        if self.restricted_areas:
            for ra in self.restricted_areas:
                dist = ra.distance_to_point(cx, cy)
                if dist < min_restricted_dist:
                    min_restricted_dist = dist

            # Approach rate (closing speed)
            if len(pts) >= 5:
                past_cx = pts[-5]["cx"]
                past_cy = pts[-5]["cy"]
                past_min_dist = min([ra.distance_to_point(past_cx, past_cy) for ra in self.restricted_areas])
                dt = 5.0 / self.fps
                # Positive approach rate means getting closer
                approach_rate = max(0.0, (past_min_dist - min_restricted_dist) / dt)

        # Pacing count
        pacing_count = self._detect_pacing(person_id, cx, cy, heading)

        # Time in area
        time_in_area = len(pts) / self.fps

        return BehaviourFeatures(
            person_id=person_id,
            camera_id=self.camera_id,
            zone_id=self.zone_id,
            timestamp=timestamp,
            x=x,
            y=y,
            width=width,
            height=height,
            center_x=cx,
            center_y=cy,
            loitering_duration=round(loitering_duration, 2),
            movement_speed=round(speed, 2),
            avg_speed=round(avg_speed, 2),
            max_speed=round(max_speed, 2),
            direction_changes=direction_changes,
            distance_travelled=round(total_dist, 2),
            path_deviation=round(path_deviation, 2),
            distance_to_restricted_zone=round(min_restricted_dist, 2),
            restricted_approach_rate=round(approach_rate, 2),
            pacing_count=pacing_count,
            time_in_area=round(time_in_area, 2),
            previous_events_count=previous_events_count
        )
