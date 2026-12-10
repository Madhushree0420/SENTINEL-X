import math
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any

@dataclass
class ZoneGateway:
    """Represents a spatial transition portal/doorway leading to another camera or zone."""
    gateway_id: str
    source_zone: str
    target_zone: str
    target_camera: str
    boundary_segment: Tuple[Tuple[float, float], Tuple[float, float]]  # ((x1, y1), (x2, y2))
    normal_vector: Tuple[float, float]  # Unit vector pointing outward through the doorway
    expected_transit_time_seconds: float = 3.0
    source_camera: str = ""

    @property
    def midpoint(self) -> Tuple[float, float]:
        (x1, y1), (x2, y2) = self.boundary_segment
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

@dataclass
class ZoneTransitionPrediction:
    """Forecasted transition probability to a connected zone."""
    target_zone: str
    target_camera: str
    gateway_id: str
    probability: float               # Transition likelihood (0.0 to 1.0)
    estimated_arrival_seconds: float  # ETA to boundary (seconds)
    distance_to_gateway_pixels: float # Distance in pixels
    alignment_score: float           # Motion vector alignment (-1.0 to 1.0)

@dataclass
class MultiZoneForecastReport:
    """Comprehensive next-zone destination forecast for a tracked person."""
    person_id: str
    current_zone: str
    current_camera: str
    timestamp: str
    primary_next_zone: Optional[str]
    primary_next_camera: Optional[str]
    primary_probability: float
    primary_eta_seconds: Optional[float]
    all_transition_probabilities: Dict[str, float]
    candidate_transitions: List[ZoneTransitionPrediction]


class ZoneTransitionForecaster:
    """
    Forecasting engine to predict which neighboring zone/camera a person is traveling towards.
    Utilizes spatial gateway geometry, forward trajectory ray intersection, and directional alignment.
    """
    def __init__(self, zone_gateways: Optional[List[ZoneGateway]] = None):
        self.gateways: List[ZoneGateway] = zone_gateways or self._get_default_gateways()

    def load_network_config(self, network_data: Dict[str, Any]):
        """Registers spatial gateways from camera_network.json config."""
        cameras = network_data.get("cameras", [])
        loaded_gateways = []
        for cam in cameras:
            cid = cam.get("camera_id", "")
            zid = cam.get("zone_id", "")
            for gw in cam.get("gateways", []):
                boundary_raw = gw.get("boundary", [[0, 0], [0, 0]])
                if len(boundary_raw) >= 2:
                    p1 = (float(boundary_raw[0][0]), float(boundary_raw[0][1]))
                    p2 = (float(boundary_raw[1][0]), float(boundary_raw[1][1]))
                else:
                    p1, p2 = (0.0, 0.0), (0.0, 0.0)
                norm_raw = gw.get("normal_vector", [1.0, 0.0])
                loaded_gateways.append(
                    ZoneGateway(
                        gateway_id=gw.get("gateway_id", f"GW_{cid}"),
                        source_zone=zid,
                        target_zone=gw.get("target_zone", ""),
                        target_camera=gw.get("target_camera", ""),
                        boundary_segment=(p1, p2),
                        normal_vector=(float(norm_raw[0]), float(norm_raw[1])),
                        expected_transit_time_seconds=float(gw.get("expected_transit_sec", 3.5)),
                        source_camera=cid
                    )
                )
        if loaded_gateways:
            self.gateways = loaded_gateways

    @staticmethod
    def _get_default_gateways() -> List[ZoneGateway]:
        """Provides default gateway topologies between Zone A, Zone B, and Zone C."""
        return [
            # Zone A (Camera_A1) -> Zone B (Camera_B1) via East Doorway [x ≈ 600, y ≈ 200-400]
            ZoneGateway(
                gateway_id="GW_A_TO_B",
                source_zone="zone_a",
                target_zone="zone_b",
                target_camera="Camera_B1",
                boundary_segment=((600.0, 150.0), (600.0, 450.0)),
                normal_vector=(1.0, 0.0),
                expected_transit_time_seconds=3.5,
                source_camera="Camera_A1"
            ),
            # Zone B (Camera_B1) -> Zone A (Camera_A1) via West Entrance [x ≈ 40, y ≈ 200-400]
            ZoneGateway(
                gateway_id="GW_B_TO_A",
                source_zone="zone_b",
                target_zone="zone_a",
                target_camera="Camera_A1",
                boundary_segment=((40.0, 150.0), (40.0, 450.0)),
                normal_vector=(-1.0, 0.0),
                expected_transit_time_seconds=3.5,
                source_camera="Camera_B1"
            ),
            # Zone B (Camera_B1) -> Zone C (Camera_C1) via East Exit [x ≈ 600, y ≈ 200-400]
            ZoneGateway(
                gateway_id="GW_B_TO_C",
                source_zone="zone_b",
                target_zone="zone_c",
                target_camera="Camera_C1",
                boundary_segment=((600.0, 150.0), (600.0, 450.0)),
                normal_vector=(1.0, 0.0),
                expected_transit_time_seconds=4.0,
                source_camera="Camera_B1"
            ),
            # Zone C (Camera_C1) -> Zone B (Camera_B1) via West Corridor [x ≈ 40, y ≈ 200-400]
            ZoneGateway(
                gateway_id="GW_C_TO_B",
                source_zone="zone_c",
                target_zone="zone_b",
                target_camera="Camera_B1",
                boundary_segment=((40.0, 150.0), (40.0, 450.0)),
                normal_vector=(-1.0, 0.0),
                expected_transit_time_seconds=4.0,
                source_camera="Camera_C1"
            ),
            # Zone C (Camera_C1) -> Vault / Server Exit [y ≈ 450, x ≈ 250-450]
            ZoneGateway(
                gateway_id="GW_C_TO_RESTRICTED",
                source_zone="zone_c",
                target_zone="zone_c_vault",
                target_camera="Camera_C2_Vault",
                boundary_segment=((250.0, 450.0), (450.0, 450.0)),
                normal_vector=(0.0, 1.0),
                expected_transit_time_seconds=2.0,
                source_camera="Camera_C1"
            )
        ]

    def register_gateway(self, gateway: ZoneGateway):
        """Adds a custom spatial gateway definition."""
        self.gateways.append(gateway)

    def forecast_transition(
        self,
        person_id: str,
        current_zone: str,
        current_camera: str,
        timestamp: str,
        current_pos: Tuple[float, float],
        velocity_vector: Tuple[float, float],
        predicted_points: Optional[List[Any]] = None
    ) -> MultiZoneForecastReport:
        """
        Forecasts next-zone destination transition probabilities.
        """
        cur_x, cur_y = current_pos
        vx, vy = velocity_vector
        speed = math.hypot(vx, vy)

        # Filter gateways originating from current zone or camera
        cz = (current_zone or "").lower()
        cc = (current_camera or "").lower()
        valid_gateways = [
            gw for gw in self.gateways
            if (gw.source_zone.lower() == cz or
                (gw.source_camera and gw.source_camera.lower() == cc) or
                (cz != "unassigned" and cz in gw.source_zone.lower()) or
                (gw.source_zone.lower() in cz and cz != "unassigned"))
        ]

        if not valid_gateways:
            return MultiZoneForecastReport(
                person_id=person_id,
                current_zone=current_zone,
                current_camera=current_camera,
                timestamp=timestamp,
                primary_next_zone=None,
                primary_next_camera=None,
                primary_probability=0.0,
                primary_eta_seconds=None,
                all_transition_probabilities={},
                candidate_transitions=[]
            )

        candidates: List[ZoneTransitionPrediction] = []
        raw_scores: List[float] = []

        for gw in valid_gateways:
            gx, gy = gw.midpoint
            dx = gx - cur_x
            dy = gy - cur_y
            dist = math.hypot(dx, dy)

            # Vector to gateway
            if dist > 1e-4:
                dir_x = dx / dist
                dir_y = dy / dist
            else:
                dir_x, dir_y = 0.0, 0.0

            # Alignment between velocity vector and gateway direction
            if speed > 2.0:
                vel_dir_x = vx / speed
                vel_dir_y = vy / speed
                alignment = (vel_dir_x * dir_x) + (vel_dir_y * dir_y)
            else:
                alignment = 0.0  # Stationary subject has neutral alignment

            # Additional boost if predicted trajectory intersects near the gateway
            traj_bonus = 0.0
            if predicted_points:
                for pt in predicted_points:
                    pt_x = getattr(pt, 'x', pt[0] if isinstance(pt, (list, tuple)) else cur_x)
                    pt_y = getattr(pt, 'y', pt[1] if isinstance(pt, (list, tuple)) else cur_y)
                    pt_dist = math.hypot(pt_x - gx, pt_y - gy)
                    if pt_dist < 40.0:
                        traj_bonus = 0.5
                        break

            # Distance decay score
            dist_factor = 1.0 / (1.0 + (dist / 150.0))
            # Alignment score scaled from [-1, 1] to [0, 1]
            aligned_factor = max(0.0, (alignment + 1.0) / 2.0)

            # Combined unnormalized transition score
            raw_score = (aligned_factor * 1.5) + (dist_factor * 1.0) + traj_bonus
            # If moving directly away from gateway, heavily penalize
            if alignment < -0.3 and speed > 10.0:
                raw_score *= 0.15

            raw_scores.append(raw_score)

            # ETA calculation
            effective_speed = max(speed * max(0.1, alignment), 15.0)  # Min effective speed
            eta = (dist / effective_speed) + gw.expected_transit_time_seconds

            candidates.append(ZoneTransitionPrediction(
                target_zone=gw.target_zone,
                target_camera=gw.target_camera,
                gateway_id=gw.gateway_id,
                probability=0.0,  # Computed after softmax/normalization
                estimated_arrival_seconds=round(eta, 1),
                distance_to_gateway_pixels=round(dist, 1),
                alignment_score=round(alignment, 2)
            ))

        # Softmax / Normalized probability distribution
        if raw_scores:
            exp_scores = np.exp(np.array(raw_scores) - np.max(raw_scores))
            probs = exp_scores / np.sum(exp_scores)
            
            for i, p in enumerate(probs):
                candidates[i].probability = round(float(p), 3)

        # Sort candidates descending by probability
        candidates.sort(key=lambda c: c.probability, reverse=True)

        prob_dict = {c.target_zone: c.probability for c in candidates}
        primary = candidates[0] if candidates else None

        # Lower threshold to 0.2 so topology-matched gateways always surface a prediction
        primary_threshold = 0.2
        return MultiZoneForecastReport(
            person_id=person_id,
            current_zone=current_zone,
            current_camera=current_camera,
            timestamp=timestamp,
            primary_next_zone=primary.target_zone if primary and primary.probability >= primary_threshold else None,
            primary_next_camera=primary.target_camera if primary and primary.probability >= primary_threshold else None,
            primary_probability=primary.probability if primary else 0.0,
            primary_eta_seconds=primary.estimated_arrival_seconds if primary else None,
            all_transition_probabilities=prob_dict,
            candidate_transitions=candidates
        )
