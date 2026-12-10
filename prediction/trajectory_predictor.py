import math
import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional, Any

@dataclass
class PredictedPoint:
    """Represents a forecasted trajectory point at a future time step."""
    step: int                      # Step index (1, 2, ..., N)
    time_offset: float             # Seconds into the future
    x: float                       # Predicted X coordinate
    y: float                       # Predicted Y coordinate
    uncertainty_radius: float      # Standard deviation / confidence circle radius in pixels
    speed: float                   # Expected instantaneous speed at predicted step
    heading: str                   # Predicted heading direction

@dataclass
class TrajectoryPredictionResult:
    """Encapsulates multi-step forecasted trajectory points, confidence, and early warnings."""
    person_id: str
    camera_id: str
    current_pos: Tuple[float, float]
    predicted_points: List[PredictedPoint]
    prediction_horizon_seconds: float
    confidence_score: float
    predicted_path_length: float
    restricted_zone_warning: bool = False
    warning_zone_name: Optional[str] = None
    time_to_breach: Optional[float] = None


class KalmanTrajectoryPredictor:
    """
    State-space 2D Kalman Filter for trajectory estimation and future position forecasting.
    State vector: [x, y, vx, vy]^T
    """
    def __init__(self, dt: float = 1.0 / 30.0, process_noise: float = 8.0, measurement_noise: float = 0.5):
        self.dt = dt
        
        # State Transition Matrix F
        self.F = np.array([
            [1.0, 0.0, dt,  0.0],
            [0.0, 1.0, 0.0, dt ],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0]
        ], dtype=np.float64)
        
        # Measurement Matrix H (we observe x and y)
        self.H = np.array([
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0]
        ], dtype=np.float64)
        
        # Process Covariance Matrix Q
        q = process_noise
        self.Q = np.array([
            [(dt**4)/4 * q, 0,             (dt**3)/2 * q, 0],
            [0,             (dt**4)/4 * q, 0,             (dt**3)/2 * q],
            [(dt**3)/2 * q, 0,             (dt**2) * q,   0],
            [0,             (dt**3)/2 * q, 0,             (dt**2) * q]
        ], dtype=np.float64)
        
        # Measurement Covariance Matrix R
        r = measurement_noise
        self.R = np.eye(2, dtype=np.float64) * (r ** 2)
        
        # State Estimate x and Covariance P
        self.x = np.zeros((4, 1), dtype=np.float64)
        self.P = np.eye(4, dtype=np.float64) * 10.0
        self.initialized = False

    def initialize(self, x: float, y: float, vx: float = 0.0, vy: float = 0.0):
        self.x = np.array([[x], [y], [vx], [vy]], dtype=np.float64)
        self.P = np.eye(4, dtype=np.float64) * 5.0
        self.initialized = True

    def update(self, z_x: float, z_y: float):
        """Update Kalman filter state with new measurement (z_x, z_y)."""
        if not self.initialized:
            self.initialize(z_x, z_y)
            return

        # 1. Predict Step
        x_pred = self.F @ self.x
        P_pred = self.F @ self.P @ self.F.T + self.Q

        # 2. Measurement Update Step
        z = np.array([[z_x], [z_y]], dtype=np.float64)
        y = z - (self.H @ x_pred)  # Residual
        S = self.H @ P_pred @ self.H.T + self.R  # Residual covariance
        K = P_pred @ self.H.T @ np.linalg.inv(S)  # Kalman Gain

        self.x = x_pred + (K @ y)
        self.P = (np.eye(4) - (K @ self.H)) @ P_pred

    def predict_future(self, steps: int = 30, damping: float = 0.98) -> List[Tuple[float, float, float]]:
        """
        Forecasts `steps` frames into the future using the current Kalman state.
        Applies a natural velocity damping factor to prevent unbounded drift.
        Returns: List of (x, y, uncertainty_radius)
        """
        if not self.initialized:
            return []

        x_fut = self.x.copy()
        P_fut = self.P.copy()
        predictions = []

        # Modified state transition matrix with velocity damping
        F_damp = self.F.copy()
        F_damp[0:2, 2:4] *= damping
        F_damp[2:4, 2:4] *= damping

        for _ in range(steps):
            x_fut = F_damp @ x_fut
            P_fut = F_damp @ P_fut @ F_damp.T + self.Q
            
            px = float(x_fut[0, 0])
            py = float(x_fut[1, 0])
            
            # Positional uncertainty radius from trace of position sub-covariance
            pos_variance = float(P_fut[0, 0] + P_fut[1, 1])
            uncertainty = math.sqrt(max(0.1, pos_variance))
            
            predictions.append((px, py, uncertainty))

        return predictions


class TrajectoryPredictor:
    """
    Comprehensive Spatial-Temporal Path Predictor.
    Combines:
      1. Kalman Filter state-space prediction
      2. 2nd-order Polynomial curve fitting for non-linear directional intent
      3. Velocity & inertia momentum blending
      4. Early collision / Restricted Area boundary intersection forecasting
    """
    def __init__(
        self,
        fps: float = 30.0,
        prediction_horizon_seconds: float = 2.0,
        history_window_size: int = 45,
        polynomial_order: int = 2
    ):
        self.fps = fps if fps > 0 else 30.0
        self.horizon_seconds = prediction_horizon_seconds
        self.horizon_steps = int(self.fps * self.horizon_seconds)
        self.history_window = history_window_size
        self.poly_order = polynomial_order

    def _fit_polynomial_prediction(
        self,
        history_coords: List[Tuple[float, float]],
        steps: int
    ) -> Optional[List[Tuple[float, float]]]:
        """Fits parametric polynomial curves x(t) and y(t) over recent trajectory history."""
        if len(history_coords) < 5:
            return None

        recent = history_coords[-min(len(history_coords), self.history_window):]
        n = len(recent)
        t_hist = np.arange(n, dtype=np.float64)
        xs = np.array([p[0] for p in recent], dtype=np.float64)
        ys = np.array([p[1] for p in recent], dtype=np.float64)

        try:
            # Order 1 (linear) for short sequences, Order 2 (quadratic) for curved paths
            order = min(self.poly_order, max(1, n // 6))
            poly_x = np.polyfit(t_hist, xs, deg=order)
            poly_y = np.polyfit(t_hist, ys, deg=order)

            t_fut = np.arange(n, n + steps, dtype=np.float64)
            pred_x = np.polyval(poly_x, t_fut)
            pred_y = np.polyval(poly_y, t_fut)

            return [(float(x), float(y)) for x, y in zip(pred_x, pred_y)]
        except Exception:
            return None

    @staticmethod
    def _compute_heading(dx: float, dy: float, threshold: float = 1.0) -> str:
        dist = math.hypot(dx, dy)
        if dist < threshold:
            return "Stationary"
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

    def predict(
        self,
        person_id: str,
        camera_id: str,
        history_coords: List[Tuple[float, float]],
        restricted_zones: Optional[List[Dict[str, Any]]] = None
    ) -> TrajectoryPredictionResult:
        """
        Generates forward trajectory predictions from historical coordinate points.
        
        Args:
            person_id: Identifier of the tracked subject (e.g. 'P1')
            camera_id: Camera identifier
            history_coords: Sequential list of past (center_x, center_y) coordinates
            restricted_zones: Optional list of restricted zones [{'name': str, 'box': [x1, y1, x2, y2]}]
            
        Returns:
            TrajectoryPredictionResult with forecasted coordinates, uncertainty, and early warnings.
        """
        if not history_coords:
            return TrajectoryPredictionResult(
                person_id=person_id,
                camera_id=camera_id,
                current_pos=(0.0, 0.0),
                predicted_points=[],
                prediction_horizon_seconds=self.horizon_seconds,
                confidence_score=0.0,
                predicted_path_length=0.0
            )

        cur_x, cur_y = history_coords[-1]
        
        # 1. Kalman Model Prediction
        kf = KalmanTrajectoryPredictor(dt=1.0 / self.fps)
        if len(history_coords) >= 2:
            init_vx = (history_coords[1][0] - history_coords[0][0]) * self.fps
            init_vy = (history_coords[1][1] - history_coords[0][1]) * self.fps
            kf.initialize(history_coords[0][0], history_coords[0][1], init_vx, init_vy)
            
        for pt in history_coords[-min(len(history_coords), self.history_window):]:
            kf.update(pt[0], pt[1])
            
        kalman_preds = kf.predict_future(steps=self.horizon_steps)
        
        # 2. Polynomial Curve Prediction
        poly_preds = self._fit_polynomial_prediction(history_coords, steps=self.horizon_steps)

        # 3. Fuse Kalman (physics/inertia) and Polynomial (curvature) models
        # Weighting: 60% Kalman, 40% Polynomial when polynomial is available
        predicted_points: List[PredictedPoint] = []
        prev_pt = (cur_x, cur_y)
        total_pred_path_len = 0.0

        for i in range(self.horizon_steps):
            t_offset = (i + 1) / self.fps
            kx, ky, unc = kalman_preds[i]

            if poly_preds is not None and i < len(poly_preds):
                px, py = poly_preds[i]
                # Smooth fusion
                fx = 0.65 * kx + 0.35 * px
                fy = 0.65 * ky + 0.35 * py
            else:
                fx, fy = kx, ky

            # Kinematics at step
            step_disp = math.hypot(fx - prev_pt[0], fy - prev_pt[1])
            step_speed = step_disp * self.fps
            step_heading = self._compute_heading(fx - prev_pt[0], fy - prev_pt[1])
            total_pred_path_len += step_disp

            predicted_points.append(PredictedPoint(
                step=i + 1,
                time_offset=round(t_offset, 3),
                x=round(fx, 2),
                y=round(fy, 2),
                uncertainty_radius=round(unc + (i * 0.4), 2),  # Uncertainty expands with horizon
                speed=round(step_speed, 2),
                heading=step_heading
            ))
            prev_pt = (fx, fy)

        # 4. Check early restricted zone boundary intersections
        breach_warning = False
        breach_zone_name = None
        time_to_breach = None

        if restricted_zones:
            for pt in predicted_points:
                for zone in restricted_zones:
                    box = zone.get("box", [0, 0, 0, 0])
                    z_name = zone.get("name", "Restricted_Zone")
                    x1, y1, x2, y2 = box
                    # Check if predicted point falls within or near the restricted boundary
                    if (x1 <= pt.x <= x2) and (y1 <= pt.y <= y2):
                        breach_warning = True
                        breach_zone_name = z_name
                        time_to_breach = pt.time_offset
                        break
                if breach_warning:
                    break

        # Trajectory confidence decreases if history is short or motion is erratic
        history_len = len(history_coords)
        confidence = min(0.95, 0.4 + (history_len / 50.0) * 0.55)

        return TrajectoryPredictionResult(
            person_id=person_id,
            camera_id=camera_id,
            current_pos=(round(cur_x, 2), round(cur_y, 2)),
            predicted_points=predicted_points,
            prediction_horizon_seconds=self.horizon_seconds,
            confidence_score=round(confidence, 2),
            predicted_path_length=round(total_pred_path_len, 2),
            restricted_zone_warning=breach_warning,
            warning_zone_name=breach_zone_name,
            time_to_breach=round(time_to_breach, 2) if time_to_breach is not None else None
        )
