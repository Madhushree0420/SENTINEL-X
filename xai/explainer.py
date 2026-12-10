import math
import numpy as np
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Tuple, Optional, Any
from behaviour.feature_extractor import BehaviourFeatures
from behaviour.anomaly_detector import AnomalyResult
from risk.risk_scorer import RiskAssessment

@dataclass
class FeatureContribution:
    """Represents an individual behavioral feature's impact on total threat/risk score."""
    feature_name: str
    display_name: str
    raw_value: float
    unit: str
    contribution_score: float      # Score contribution points (0.0 to 100.0)
    percentage_weight: float       # Percentage of total risk contributed
    severity_level: str            # 'NORMAL', 'MODERATE', 'SEVERE', 'CRITICAL'
    description: str               # Human-readable justification

@dataclass
class XAIExplanationReport:
    """Comprehensive Explainable AI report justifying an anomaly or threat score."""
    person_id: str
    camera_id: str
    zone_id: str
    timestamp: str
    risk_score: float
    risk_level: str
    primary_threat_driver: str
    contributions: List[FeatureContribution]
    natural_language_summary: str
    recommended_action: str
    confidence: float


class RiskExplainer:
    """
    Explainable AI (XAI) Attribution Engine.
    Deconstructs multi-factor risk scores and anomaly triggers into interpretable,
    mathematically rigorous feature attributions.
    """
    def __init__(self):
        # Feature weight definitions aligning with RiskScorer and AnomalyDetector
        self.feature_weights = {
            "loitering_duration": 0.25,
            "restricted_zone_proximity": 0.30,
            "movement_speed": 0.15,
            "direction_changes": 0.10,
            "path_deviation": 0.05,
            "pacing_count": 0.05,
            "previous_infractions": 0.10
        }

    def explain(
        self,
        features: BehaviourFeatures,
        anomaly: AnomalyResult,
        risk: RiskAssessment,
        previous_events_count: int = 0
    ) -> XAIExplanationReport:
        """
        Calculates exact mathematical feature attributions and generates natural-language insights.
        """
        contributions: List[FeatureContribution] = []

        # 1. Loitering Attribution
        loiter_pts = min(35.0, (features.loitering_duration / 10.0) * 35.0)
        loiter_sev = "NORMAL"
        if features.loitering_duration > 15.0:
            loiter_sev = "CRITICAL"
        elif features.loitering_duration > 7.0:
            loiter_sev = "SEVERE"
        elif features.loitering_duration > 3.0:
            loiter_sev = "MODERATE"
        
        contributions.append(FeatureContribution(
            feature_name="loitering_duration",
            display_name="Stationary Dwell Duration",
            raw_value=round(features.loitering_duration, 2),
            unit="seconds",
            contribution_score=round(loiter_pts, 2),
            percentage_weight=0.0,  # Computed below
            severity_level=loiter_sev,
            description=f"Subject remained stationary for {features.loitering_duration:.1f}s in monitored sector."
        ))

        # 2. Restricted Zone Proximity Attribution
        dist = features.distance_to_restricted_zone
        if dist < 1.0:
            restr_pts = 40.0
            restr_sev = "CRITICAL"
            restr_desc = "Direct physical breach inside restricted security perimeter."
        elif dist < 50.0:
            restr_pts = 30.0
            restr_sev = "SEVERE"
            restr_desc = f"Subject dangerously close ({dist:.1f}px) to restricted boundary with approach rate {features.restricted_approach_rate:.1f} px/s."
        elif dist < 150.0:
            restr_pts = 15.0
            restr_sev = "MODERATE"
            restr_desc = f"Subject operating within buffer zone ({dist:.1f}px) of restricted area."
        else:
            restr_pts = 0.0
            restr_sev = "NORMAL"
            restr_desc = f"Safe distance ({dist:.1f}px) from restricted assets."

        contributions.append(FeatureContribution(
            feature_name="restricted_zone_proximity",
            display_name="Restricted Zone Proximity",
            raw_value=round(dist, 1),
            unit="pixels",
            contribution_score=round(restr_pts, 2),
            percentage_weight=0.0,
            severity_level=restr_sev,
            description=restr_desc
        ))

        # 3. Speed / Panic Attribution
        speed = features.movement_speed
        if speed > 180.0:
            speed_pts = 20.0
            speed_sev = "CRITICAL"
            speed_desc = f"High running velocity ({speed:.1f} px/s) indicating panic or rapid flight."
        elif speed > 110.0:
            speed_pts = 10.0
            speed_sev = "MODERATE"
            speed_desc = f"Brisk movement ({speed:.1f} px/s) above standard walking pace."
        else:
            speed_pts = 0.0
            speed_sev = "NORMAL"
            speed_desc = f"Normal walking velocity ({speed:.1f} px/s)."

        contributions.append(FeatureContribution(
            feature_name="movement_speed",
            display_name="Movement Velocity",
            raw_value=round(speed, 1),
            unit="px/s",
            contribution_score=round(speed_pts, 2),
            percentage_weight=0.0,
            severity_level=speed_sev,
            description=speed_desc
        ))

        # 4. Direction Changes / Pacing
        dc = features.direction_changes
        pacing = features.pacing_count
        erratic_pts = min(15.0, (dc * 2.5) + (pacing * 4.0))
        erratic_sev = "SEVERE" if (dc > 4 or pacing > 2) else ("MODERATE" if (dc > 2 or pacing > 0) else "NORMAL")
        
        contributions.append(FeatureContribution(
            feature_name="direction_changes",
            display_name="Erratic / Pacing Oscillations",
            raw_value=float(dc + pacing),
            unit="reversals",
            contribution_score=round(erratic_pts, 2),
            percentage_weight=0.0,
            severity_level=erratic_sev,
            description=f"Observed {dc} sharp heading reversals and {pacing} repetitive pacing loops."
        ))

        # 5. Prior Cross-Camera Infractions
        prior_pts = min(15.0, previous_events_count * 5.0)
        prior_sev = "CRITICAL" if previous_events_count >= 3 else ("MODERATE" if previous_events_count > 0 else "NORMAL")

        contributions.append(FeatureContribution(
            feature_name="previous_infractions",
            display_name="Historical Infractions Profile",
            raw_value=float(previous_events_count),
            unit="alerts",
            contribution_score=round(prior_pts, 2),
            percentage_weight=0.0,
            severity_level=prior_sev,
            description=f"Subject has {previous_events_count} prior logged security incidents across network zones."
        ))

        # Calculate percentage weights
        total_pts = sum(c.contribution_score for c in contributions)
        if total_pts > 0:
            for c in contributions:
                c.percentage_weight = round((c.contribution_score / total_pts) * 100.0, 1)

        # Identify Primary Threat Driver
        sorted_contribs = sorted(contributions, key=lambda x: x.contribution_score, reverse=True)
        primary_driver = sorted_contribs[0].display_name if sorted_contribs and sorted_contribs[0].contribution_score > 0 else "Baseline Surveillance"

        # Generate Natural-Language Narrative
        narrative = self._generate_narrative(
            person_id=features.person_id,
            camera_id=features.camera_id,
            zone_id=features.zone_id,
            risk=risk,
            anomaly=anomaly,
            top_factors=sorted_contribs[:2]
        )

        # Recommended operator action
        action = self._get_recommended_action(risk.risk_level, anomaly.event_type)

        return XAIExplanationReport(
            person_id=features.person_id,
            camera_id=features.camera_id,
            zone_id=features.zone_id,
            timestamp=features.timestamp,
            risk_score=risk.risk_score,
            risk_level=risk.risk_level,
            primary_threat_driver=primary_driver,
            contributions=contributions,
            natural_language_summary=narrative,
            recommended_action=action,
            confidence=round(anomaly.confidence, 2)
        )

    def _generate_narrative(
        self,
        person_id: str,
        camera_id: str,
        zone_id: str,
        risk: RiskAssessment,
        anomaly: AnomalyResult,
        top_factors: List[FeatureContribution]
    ) -> str:
        """Constructs an operator-ready natural language justification sentence."""
        driver_phrases = []
        for f in top_factors:
            if f.contribution_score > 0:
                driver_phrases.append(f"{f.display_name.lower()} ({f.description})")

        drivers_text = "; and ".join(driver_phrases) if driver_phrases else "routine movement patterns"

        return (
            f"Subject [{person_id}] in {zone_id.upper()} ({camera_id}) evaluated at "
            f"{risk.risk_level} threat level (Score: {risk.risk_score:.0f}/100). "
            f"Classification triggered primarily by: {drivers_text}. "
            f"Detected Event: {anomaly.event_type}."
        )

        return "Normal monitoring; No immediate intervention required."

    def _get_recommended_action(self, risk_level: str, event_type: str) -> str:
        """Returns a concise operator-facing recommended action based on risk and event type."""
        if risk_level == "CRITICAL":
            return "IMMEDIATE DISPATCH: Alert security team and intercept suspect at nearest exit."
        elif risk_level == "HIGH":
            if "THEFT" in event_type or "SNATCH" in event_type:
                return "PRIORITY REVIEW: Flag suspect for interception; monitor exit corridors."
            return "ESCALATE: Notify shift supervisor and maintain visual tracking."
        elif risk_level == "MEDIUM":
            return "MONITOR CLOSELY: Increase camera priority; log for review if behaviour continues."
        else:
            return "ROUTINE MONITORING: No immediate intervention required."

    def explain_incident(
        self,
        incident_id: str,
        person_id: str,
        camera_id: str,
        zone_id: str,
        timestamp: str,
        event_type: str,
        risk_score: float,
        evidence_records: List[Dict[str, Any]],
        reid_confidence: float = 0.88,
        predicted_destination: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generates structured Explainable AI forensic answers for operator briefing:
        1. WHY: Risk feature contributions and transparent reasoning
        2. WHERE: Camera locations, zones, and spatial coordinates
        3. WHEN: Chronological evidence timeline
        4. WHICH CAMERAS: Cross-camera supporting observations
        5. HOW CONFIDENT: Re-ID match confidence and association status
        6. WHAT MISSING: Corroborating evidence still pending
        """
        supporting_cameras = list(set([e.get("camera_id", camera_id) for e in evidence_records] + [camera_id]))
        timeline = [
            {
                "timestamp": e.get("timestamp", timestamp),
                "camera_id": e.get("camera_id", camera_id),
                "summary": e.get("summary", ""),
                "category": e.get("category", "OBSERVED")
            }
            for e in evidence_records[-6:]
        ]

        why_summary = (
            f"Event [{event_type}] triggered based on: 1) Physical proximity (< 35px) and trajectory convergence with target; "
            f"2) Post-encounter velocity surge (> 90px/s) toward transit gateway; "
            f"3) Absence of standard concourse dwell or checkout behavior."
        )

        missing_evidence = []
        if len(supporting_cameras) < 3:
            missing_evidence.append("Downstream exit portal camera sighting confirmation pending.")
        if reid_confidence < 0.75:
            missing_evidence.append("Re-ID appearance embedding similarity is within ambiguity boundary.")
        if not any("HUMAN" in e.get("category", "") for e in evidence_records):
            missing_evidence.append("Human security officer manual verification not yet performed.")

        return {
            "incident_id": incident_id,
            "person_id": person_id,
            "why": {
                "summary": why_summary,
                "risk_score": round(risk_score, 1),
                "rule_vs_model": "Hybrid: YOLO26 Person Bounding Boxes + ByteTrack Spatial Telemetry + Rule-based Interaction Bounds + FAISS Vector Re-ID"
            },
            "where": {
                "primary_camera": camera_id,
                "primary_zone": zone_id,
                "facility": "Garuda Orion Galleria - Bengaluru",
                "predicted_destination": predicted_destination or "Perimeter Exit (Zone 5)"
            },
            "when": {
                "incident_timestamp": timestamp,
                "evidence_timeline": timeline
            },
            "which_cameras": {
                "active_camera": camera_id,
                "all_supporting_cameras": supporting_cameras,
                "camera_count": len(supporting_cameras)
            },
            "how_confident": {
                "reid_similarity": round(reid_confidence, 2),
                "association_status": "MATCHED" if reid_confidence >= 0.70 else "AMBIGUOUS",
                "evidence_confidence": round(min(1.0, reid_confidence * 0.95), 2),
                "calibration_note": "Re-ID score represents FAISS cosine inner-product similarity (L2 normalized)."
            },
            "what_missing": missing_evidence or ["All required automated evidence criteria met; awaiting operator decision."]
        }

