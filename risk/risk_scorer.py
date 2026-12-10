from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any
from behaviour.feature_extractor import BehaviourFeatures
from behaviour.anomaly_detector import AnomalyResult

@dataclass
class RiskAssessment:
    """Detailed explainable risk assessment output."""
    risk_score: float              # 0.0 to 100.0
    risk_level: str                # 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    breakdown: Dict[str, float]    # Factor contributions
    explanations: List[str]        # Plain-English human-readable rationale
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_score": round(self.risk_score, 1),
            "risk_level": self.risk_level,
            "breakdown": {k: round(v, 1) for k, v in self.breakdown.items()},
            "explanations": self.explanations
        }

class RiskScorer:
    """
    Phase 10: Explainable Risk Scoring Engine.
    Computes a policy-based security risk score (0 to 100) by aggregating
    explainable behavioral penalty factors:
    - Loitering: up to +25
    - Restricted approach: up to +25
    - Repeated pacing: up to +15
    - Route anomaly: up to +12
    - Previous events history: up to +8 (scaled)
    
    Categorization Policy:
      0–30   : LOW (Green - Normal surveillance activity)
      31–60  : MEDIUM (Yellow - Advisory / Heightened monitoring)
      61–80  : HIGH (Orange - Security alert / Supervisor review)
      81–100 : CRITICAL (Red - Immediate intervention required)
    """
    def __init__(
        self,
        max_loiter_penalty: float = 25.0,
        max_restricted_penalty: float = 25.0,
        max_pacing_penalty: float = 15.0,
        max_route_penalty: float = 12.0,
        max_history_penalty: float = 23.0
    ):
        self.max_loiter_penalty = max_loiter_penalty
        self.max_restricted_penalty = max_restricted_penalty
        self.max_pacing_penalty = max_pacing_penalty
        self.max_route_penalty = max_route_penalty
        self.max_history_penalty = max_history_penalty

    @staticmethod
    def get_risk_level(score: float) -> str:
        """Assigns 4-tier risk classification according to system policy."""
        if score <= 30.0:
            return "LOW"
        elif score <= 60.0:
            return "MEDIUM"
        elif score <= 80.0:
            return "HIGH"
        else:
            return "CRITICAL"

    def compute_risk(
        self,
        features: BehaviourFeatures,
        anomaly: Optional[AnomalyResult] = None,
        previous_events_count: int = 0
    ) -> RiskAssessment:
        """
        Calculates composite risk score and generates transparent factor explanations.
        """
        breakdown: Dict[str, float] = {
            "loitering": 0.0,
            "restricted_approach": 0.0,
            "repeated_pacing": 0.0,
            "route_anomaly": 0.0,
            "previous_events": 0.0
        }
        explanations: List[str] = []

        # 1. Loitering Factor (Up to +25)
        if features.loitering_duration >= 3.0:
            # Scale from 3s (10 pts) to 8s+ (25 pts)
            scale = min(1.0, (features.loitering_duration - 3.0) / 5.0)
            pts = 10.0 + scale * (self.max_loiter_penalty - 10.0)
            breakdown["loitering"] = min(self.max_loiter_penalty, pts)
            explanations.append(f"Loitering (+{breakdown['loitering']:.1f}): Dwell duration of {features.loitering_duration:.1f}s exceeded threshold")
        elif features.loitering_duration >= 1.5:
            breakdown["loitering"] = 5.0
            explanations.append(f"Minor dwell (+5.0): Stopped for {features.loitering_duration:.1f}s")

        # 2. Restricted Zone Approach Factor (Up to +25)
        if features.distance_to_restricted_zone <= 50.0:
            # Inside or at boundary
            breakdown["restricted_approach"] = self.max_restricted_penalty
            explanations.append(f"Restricted zone breach (+{self.max_restricted_penalty:.1f}): Proximity {features.distance_to_restricted_zone:.0f}px to restricted area")
        elif features.distance_to_restricted_zone <= 150.0:
            # Near boundary
            dist_ratio = (150.0 - features.distance_to_restricted_zone) / 100.0
            pts = 10.0 + dist_ratio * 15.0
            breakdown["restricted_approach"] = pts
            explanations.append(f"Restricted approach (+{pts:.1f}): Within {features.distance_to_restricted_zone:.0f}px of restricted boundary")
        elif features.restricted_approach_rate >= 15.0 and features.distance_to_restricted_zone <= 250.0:
            breakdown["restricted_approach"] = 12.0
            explanations.append(f"Rapid approach (+12.0): Closing speed {features.restricted_approach_rate:.0f}px/s towards restricted zone")

        # 3. Repeated Pacing Factor (Up to +15)
        if features.pacing_count >= 2:
            breakdown["repeated_pacing"] = self.max_pacing_penalty
            explanations.append(f"Repeated pacing (+{self.max_pacing_penalty:.1f}): Detected {features.pacing_count} direction reversals")
        elif features.pacing_count == 1:
            breakdown["repeated_pacing"] = 8.0
            explanations.append("Direction reversal (+8.0): 1 pacing reversal observed")

        # 4. Route Anomaly / Wandering Factor (Up to +12)
        if features.path_deviation >= 2.5:
            scale = min(1.0, (features.path_deviation - 2.5) / 2.5)
            pts = 6.0 + scale * (self.max_route_penalty - 6.0)
            breakdown["route_anomaly"] = pts
            explanations.append(f"Route anomaly (+{pts:.1f}): Path tortuosity {features.path_deviation:.1f}x higher than linear transit")
        elif anomaly and anomaly.event_type == "ERRATIC_MOVEMENT":
            breakdown["route_anomaly"] = 8.0
            explanations.append("Erratic movement (+8.0): Multiple abrupt direction shifts")

        # 5. Previous Security Event History (Up to +8 / +23)
        hist_count = max(previous_events_count, features.previous_events_count)
        if hist_count > 0:
            pts = min(self.max_history_penalty, hist_count * 8.0)
            breakdown["previous_events"] = pts
            explanations.append(f"Previous history (+{pts:.1f}): {hist_count} prior security alerts on record for {features.person_id}")

        # Compute total clamped score (0 to 100)
        total_score = sum(breakdown.values())
        total_score = max(0.0, min(100.0, total_score))
        risk_level = self.get_risk_level(total_score)

        if not explanations:
            explanations.append("Normal movement (+0.0): No risk indicators detected")

        return RiskAssessment(
            risk_score=round(total_score, 1),
            risk_level=risk_level,
            breakdown=breakdown,
            explanations=explanations
        )
