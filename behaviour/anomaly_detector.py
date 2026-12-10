import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
from sklearn.ensemble import IsolationForest
from behaviour.feature_extractor import BehaviourFeatures

@dataclass
class AnomalyResult:
    """Output of Behaviour Anomaly Detection Model."""
    event_type: str            # 'NORMAL', 'LOITERING', 'REPEATED_PACING', 'RESTRICTED_APPROACH', 'ROUTE_ANOMALY', 'ERRATIC_MOVEMENT'
    is_anomaly: bool
    confidence: float          # 0.0 to 1.0
    ml_anomaly_score: float    # -1 (anomalous) to +1 (normal)
    detected_traits: List[str] = field(default_factory=list)

class BehaviourAnomalyDetector:
    """
    Phase 9: Behaviour / Anomaly Detection.
    Uses a hybrid of Scikit-Learn Isolation Forest and heuristic behavioral classifiers
    to identify loitering, repeated pacing, restricted area approaches, and route anomalies.
    """
    def __init__(
        self,
        contamination: float = 0.15,
        loitering_threshold_sec: float = 4.0,
        restricted_proximity_px: float = 50.0
    ):
        self.loitering_threshold_sec = loitering_threshold_sec
        self.restricted_proximity_px = restricted_proximity_px
        
        # Isolation Forest for unsupervised spatial-temporal anomaly detection
        self.model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42
        )
        self._init_baseline_model()

    def _init_baseline_model(self):
        """Fits the Isolation Forest with representative synthetic baseline normal surveillance movements."""
        np.random.seed(42)
        # Normal transit features:
        # [loiter(0-1s), speed(80-140), dir_changes(0-1), path_dev(1.0-1.5), dist_restr(200-500), app_rate(0), pacing(0), time(2-8s)]
        n_samples = 200
        normal_samples = np.column_stack([
            np.random.uniform(0.0, 1.5, n_samples),     # loitering_duration
            np.random.uniform(70.0, 150.0, n_samples),   # movement_speed
            np.random.randint(0, 2, n_samples),          # direction_changes
            np.random.uniform(1.0, 1.6, n_samples),     # path_deviation
            np.random.uniform(180.0, 450.0, n_samples),  # distance_to_restricted_zone
            np.random.uniform(0.0, 5.0, n_samples),      # restricted_approach_rate
            np.zeros(n_samples),                         # pacing_count
            np.random.uniform(2.0, 8.0, n_samples)       # time_in_area
        ])
        self.model.fit(normal_samples)

    def detect(self, features: BehaviourFeatures) -> AnomalyResult:
        """
        Evaluates extracted behavioral features through the ML model and rules.
        Returns classified AnomalyResult.
        """
        vec = features.to_feature_vector().reshape(1, -1)
        
        # 1. ML Isolation Forest evaluation
        raw_pred = self.model.predict(vec)[0]  # -1 for anomaly, 1 for normal
        raw_score = float(self.model.decision_function(vec)[0]) # positive = normal, negative = anomaly

        # 2. Rule & heuristic behavioral classification
        traits = []
        is_anomaly = (raw_pred == -1)

        # Loitering Detection
        if features.loitering_duration >= self.loitering_threshold_sec:
            traits.append(f"Loitering for {features.loitering_duration:.1f}s")
            is_anomaly = True

        # Restricted Zone Approach Detection
        if features.distance_to_restricted_zone <= self.restricted_proximity_px:
            traits.append(f"Breached/Inside restricted perimeter ({features.distance_to_restricted_zone:.0f}px)")
            is_anomaly = True
        elif features.distance_to_restricted_zone <= 120.0 and features.restricted_approach_rate >= 15.0:
            traits.append(f"Fast approach towards restricted zone (rate: {features.restricted_approach_rate:.0f}px/s)")
            is_anomaly = True

        # Repeated Pacing Detection
        if features.pacing_count >= 2:
            traits.append(f"Repeated pacing pattern detected ({features.pacing_count} reversals)")
            is_anomaly = True

        # Route Anomaly / Wandering Detection
        if features.path_deviation >= 2.8 and features.time_in_area >= 5.0:
            traits.append(f"High path tortuosity / wandering (deviation: {features.path_deviation:.1f}x)")
            is_anomaly = True

        # Erratic Movement
        if features.direction_changes >= 4 and features.movement_speed > 120.0:
            traits.append(f"Erratic rapid direction changes ({features.direction_changes})")
            is_anomaly = True

        # Determine Primary Event Type
        event_type = "NORMAL"
        confidence = 0.85

        if "Breached/Inside restricted perimeter" in "".join(traits) or "Fast approach towards restricted zone" in "".join(traits):
            event_type = "RESTRICTED_APPROACH"
            confidence = min(0.98, 0.75 + (150.0 - features.distance_to_restricted_zone) / 200.0)
        elif "Loitering" in "".join(traits):
            event_type = "LOITERING"
            confidence = min(0.96, 0.70 + features.loitering_duration / 20.0)
        elif "Repeated pacing" in "".join(traits):
            event_type = "REPEATED_PACING"
            confidence = min(0.95, 0.70 + features.pacing_count * 0.1)
        elif "High path tortuosity" in "".join(traits):
            event_type = "ROUTE_ANOMALY"
            confidence = min(0.90, 0.65 + features.path_deviation * 0.08)
        elif "Erratic" in "".join(traits):
            event_type = "ERRATIC_MOVEMENT"
            confidence = 0.85
        elif is_anomaly:
            event_type = "STATISTICAL_ANOMALY"
            confidence = 0.80

        return AnomalyResult(
            event_type=event_type,
            is_anomaly=is_anomaly,
            confidence=round(confidence, 2),
            ml_anomaly_score=round(raw_score, 3),
            detected_traits=traits
        )
