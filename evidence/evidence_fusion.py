import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Any
from enum import Enum

class EvidenceCategory(str, Enum):
    OBSERVED = "OBSERVED"
    INFERRED = "INFERRED"
    PREDICTED = "PREDICTED"
    HUMAN_VERIFIED = "HUMAN-VERIFIED"

class ReIDMatchStatus(str, Enum):
    MATCHED = "MATCHED"
    MATCH_ACCEPTED = "MATCH ACCEPTED"
    MATCH_CANDIDATE = "MATCH CANDIDATE"
    MATCH_INCONCLUSIVE = "MATCH INCONCLUSIVE"
    AMBIGUOUS = "AMBIGUOUS"
    UNMATCHED = "UNMATCHED"
    NEW_IDENTITY = "NEW_IDENTITY"
    WITHIN_CAMERA_ONLY = "WITHIN_CAMERA_ONLY"

@dataclass
class EvidenceItem:
    evidence_id: str
    category: str              # OBSERVED, INFERRED, PREDICTED, HUMAN-VERIFIED
    evidence_type: str         # e.g., 'CAMERA_DETECTION', 'TRACK_TRANSITION', 'REID_MATCH', 'BEHAVIOUR_ANOMALY', 'THEFT_CANDIDATE', 'TRAJECTORY_PREDICTION', 'OPERATOR_ACTION'
    camera_id: str
    zone_id: str
    timestamp: str
    confidence: float          # 0.0 to 1.0 (actual model or measurement confidence)
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)
    video_interval: Optional[Tuple[str, str]] = None
    frame_indices: List[int] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d

@dataclass
class PersonEvidenceRecord:
    global_person_id: str
    created_at: str
    last_updated: str
    active_camera_id: str
    active_zone_id: str
    local_tracks: Dict[str, int] = field(default_factory=dict) # camera_id -> local_track_id
    reid_associations: List[Dict[str, Any]] = field(default_factory=list)
    zone_transitions: List[Dict[str, Any]] = field(default_factory=list)
    evidence_items: List[EvidenceItem] = field(default_factory=list)
    contextual_risk_score: float = 0.0
    evidence_confidence: float = 0.0
    prediction_confidence: float = 0.0
    highest_severity: str = "LOW"
    theft_candidate_flag: bool = False
    theft_evidence_source: Optional[str] = None
    incident_ids: List[str] = field(default_factory=list)
    latest_prediction: Optional[Dict[str, Any]] = None
    xai_explanation: Optional[Dict[str, Any]] = None

    def add_evidence(self, item: EvidenceItem):
        self.evidence_items.append(item)
        self.last_updated = item.timestamp
        self.active_camera_id = item.camera_id
        self.active_zone_id = item.zone_id

    def get_categorized_evidence(self) -> Dict[str, List[Dict[str, Any]]]:
        result = {
            EvidenceCategory.OBSERVED.value: [],
            EvidenceCategory.INFERRED.value: [],
            EvidenceCategory.PREDICTED.value: [],
            EvidenceCategory.HUMAN_VERIFIED.value: []
        }
        for item in self.evidence_items:
            cat = item.category
            if cat in result:
                result[cat].append(item.to_dict())
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "global_person_id": self.global_person_id,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
            "active_camera_id": self.active_camera_id,
            "active_zone_id": self.active_zone_id,
            "local_tracks": self.local_tracks,
            "reid_associations": self.reid_associations,
            "zone_transitions": self.zone_transitions,
            "contextual_risk_score": round(self.contextual_risk_score, 1),
            "evidence_confidence": round(self.evidence_confidence, 2),
            "prediction_confidence": round(self.prediction_confidence, 2),
            "highest_severity": self.highest_severity,
            "theft_candidate_flag": self.theft_candidate_flag,
            "theft_evidence_source": self.theft_evidence_source,
            "incident_ids": self.incident_ids,
            "latest_prediction": self.latest_prediction,
            "xai_explanation": self.xai_explanation,
            "categorized_evidence": self.get_categorized_evidence(),
            "total_evidence_count": len(self.evidence_items)
        }

class EvidenceFusionEngine:
    """
    Context-Aware Cross-Camera Evidence Fusion Engine.
    Maintains person-centric evidence records fusing:
    - Camera observations (OBSERVED)
    - Re-ID matches & track histories (INFERRED)
    - Behaviour anomalies & candidate incident events (INFERRED)
    - Forward movement & gateway destination forecasts (PREDICTED)
    - Operator acknowledgements, dispatches, resolutions (HUMAN-VERIFIED)
    """
    def __init__(self, db_manager=None):
        self.db = db_manager
        self.person_records: Dict[str, PersonEvidenceRecord] = {}

    def get_or_create_record(
        self,
        global_person_id: str,
        camera_id: str,
        zone_id: str,
        timestamp: str
    ) -> PersonEvidenceRecord:
        if global_person_id not in self.person_records:
            self.person_records[global_person_id] = PersonEvidenceRecord(
                global_person_id=global_person_id,
                created_at=timestamp,
                last_updated=timestamp,
                active_camera_id=camera_id,
                active_zone_id=zone_id
            )
        return self.person_records[global_person_id]

    def record_observation(
        self,
        global_person_id: str,
        local_track_id: int,
        camera_id: str,
        zone_id: str,
        timestamp: str,
        frame_id: int,
        bbox: List[int],
        speed: float,
        dwell_time: float,
        heading: str,
        confidence: float
    ) -> EvidenceItem:
        record = self.get_or_create_record(global_person_id, camera_id, zone_id, timestamp)
        record.local_tracks[camera_id] = local_track_id

        item = EvidenceItem(
            evidence_id=f"EV-OBS-{camera_id}-{frame_id}-{local_track_id}",
            category=EvidenceCategory.OBSERVED.value,
            evidence_type="CAMERA_OBSERVATION",
            camera_id=camera_id,
            zone_id=zone_id,
            timestamp=timestamp,
            confidence=confidence,
            summary=f"Tracked in {camera_id} ({zone_id}) at {speed:.1f}px/s heading {heading}",
            details={
                "local_track_id": local_track_id,
                "bbox": bbox,
                "speed": round(speed, 1),
                "dwell_time": round(dwell_time, 1),
                "heading": heading,
                "frame_id": frame_id
            },
            frame_indices=[frame_id]
        )
        record.add_evidence(item)

        if self.db:
            self.db.save_evidence_record(
                global_person_id=global_person_id,
                evidence_type="CAMERA_OBSERVATION",
                category=EvidenceCategory.OBSERVED.value,
                camera_id=camera_id,
                timestamp=timestamp,
                confidence=confidence,
                summary=item.summary,
                details=item.details
            )
        return item

    def record_reid_match(
        self,
        global_person_id: str,
        local_track_id: int,
        camera_id: str,
        zone_id: str,
        timestamp: str,
        similarity: float,
        status: ReIDMatchStatus,
        candidate_matches: Optional[List[Tuple[str, float]]] = None
    ) -> EvidenceItem:
        record = self.get_or_create_record(global_person_id, camera_id, zone_id, timestamp)
        assoc = {
            "camera_id": camera_id,
            "zone_id": zone_id,
            "local_track_id": local_track_id,
            "similarity": round(similarity, 3),
            "status": status.value,
            "timestamp": timestamp,
            "top_candidates": [
                {"person_id": p, "similarity": round(s, 3)} for p, s in (candidate_matches or [])[:3]
            ]
        }
        record.reid_associations.append(assoc)

        summary = f"Re-ID {status.value}: Local Trk #{local_track_id} associated with {global_person_id} (Cosine Sim: {similarity:.2f})"
        if status == ReIDMatchStatus.AMBIGUOUS:
            summary += " [Preserving uncertainty - multiple candidates within ambiguity margin]"

        item = EvidenceItem(
            evidence_id=f"EV-REID-{camera_id}-{local_track_id}-{len(record.evidence_items)}",
            category=EvidenceCategory.INFERRED.value,
            evidence_type="REID_ASSOCIATION",
            camera_id=camera_id,
            zone_id=zone_id,
            timestamp=timestamp,
            confidence=similarity,
            summary=summary,
            details=assoc
        )
        record.add_evidence(item)

        if self.db:
            self.db.save_evidence_record(
                global_person_id=global_person_id,
                evidence_type="REID_ASSOCIATION",
                category=EvidenceCategory.INFERRED.value,
                camera_id=camera_id,
                timestamp=timestamp,
                confidence=similarity,
                summary=summary,
                details=assoc
            )
        return item

    def record_zone_transition(
        self,
        global_person_id: str,
        from_camera: str,
        to_camera: str,
        from_zone: str,
        to_zone: str,
        timestamp: str,
        time_elapsed_sec: float
    ) -> EvidenceItem:
        record = self.get_or_create_record(global_person_id, to_camera, to_zone, timestamp)
        trans = {
            "from_camera": from_camera,
            "to_camera": to_camera,
            "from_zone": from_zone,
            "to_zone": to_zone,
            "timestamp": timestamp,
            "time_elapsed_sec": round(time_elapsed_sec, 1)
        }
        record.zone_transitions.append(trans)

        summary = f"Zone Transition: {from_zone} ({from_camera}) -> {to_zone} ({to_camera}) in {time_elapsed_sec:.1f}s"
        item = EvidenceItem(
            evidence_id=f"EV-ZONE-{len(record.zone_transitions)}",
            category=EvidenceCategory.OBSERVED.value,
            evidence_type="ZONE_TRANSITION",
            camera_id=to_camera,
            zone_id=to_zone,
            timestamp=timestamp,
            confidence=1.0,
            summary=summary,
            details=trans
        )
        record.add_evidence(item)
        return item

    def record_theft_candidate_event(
        self,
        global_person_id: str,
        camera_id: str,
        zone_id: str,
        timestamp: str,
        video_interval: Tuple[str, str],
        confidence: float,
        evidence_source: str, # 'INTERACTION_HEURISTIC', 'GROUND_TRUTH_ANNOTATION', 'OBJECT_SNATCH_EVENT'
        victim_id: Optional[str] = None,
        interaction_distance_px: float = 0.0,
        acceleration_spike: float = 0.0,
        details: Optional[Dict[str, Any]] = None
    ) -> EvidenceItem:
        """
        Records a candidate theft event with strict transparency on evidence source.
        Does not declare guilty without human verification.
        """
        record = self.get_or_create_record(global_person_id, camera_id, zone_id, timestamp)
        record.theft_candidate_flag = True
        record.theft_evidence_source = evidence_source
        record.highest_severity = "CRITICAL"

        incident_id = f"SX-{datetime.now().strftime('%y%m%d%H%M')}-{camera_id.split('_')[-1].upper()}"
        if incident_id not in record.incident_ids:
            record.incident_ids.append(incident_id)

        ev_details = {
            "incident_id": incident_id,
            "evidence_source": evidence_source,
            "victim_id": victim_id,
            "interaction_distance_px": round(interaction_distance_px, 1),
            "acceleration_spike": round(acceleration_spike, 1),
            "video_interval": video_interval,
            **(details or {})
        }

        summary = f"Candidate Theft Event [{evidence_source}]: Target approached victim ({victim_id or 'Unknown'}) in {camera_id} at {timestamp}; rapid departure."
        item = EvidenceItem(
            evidence_id=f"EV-THEFT-{incident_id}",
            category=EvidenceCategory.INFERRED.value,
            evidence_type="THEFT_CANDIDATE_EVENT",
            camera_id=camera_id,
            zone_id=zone_id,
            timestamp=timestamp,
            confidence=confidence,
            summary=summary,
            details=ev_details,
            video_interval=video_interval
        )
        record.add_evidence(item)

        if self.db:
            self.db.create_or_update_incident(
                incident_id=incident_id,
                title=f"Suspected Snatching Event in {zone_id}",
                event_type="SUSPECTED_THEFT",
                camera_id=camera_id,
                zone_id=zone_id,
                global_person_id=global_person_id,
                local_track_id=record.local_tracks.get(camera_id),
                timestamp=timestamp,
                video_interval=f"{video_interval[0]} - {video_interval[1]}",
                severity="CRITICAL",
                risk_score=92.0,
                evidence_confidence=confidence,
                prediction_confidence=record.prediction_confidence,
                status="NEW",
                operator_notes="",
                evidence_data=ev_details
            )
            # Create alert
            self.db.create_alert(
                alert_id=f"ALT-{incident_id}",
                incident_id=incident_id,
                timestamp=timestamp,
                severity="CRITICAL",
                camera_id=camera_id,
                zone_id=zone_id,
                global_person_id=global_person_id,
                message=f"Suspected phone snatching event detected in {zone_id} ({camera_id})",
                evidence_summary=summary,
                recommended_action=f"Review source clip and prioritize monitoring of connecting exit portals"
            )
        return item

    def record_prediction(
        self,
        global_person_id: str,
        camera_id: str,
        zone_id: str,
        timestamp: str,
        predicted_next_zone: str,
        predicted_camera: str,
        probability: float,
        eta_seconds: float,
        confidence: float,
        top_k_candidates: List[Dict[str, Any]],
        uncertainty_radius_px: float = 35.0
    ) -> EvidenceItem:
        record = self.get_or_create_record(global_person_id, camera_id, zone_id, timestamp)
        record.prediction_confidence = confidence

        pred_info = {
            "predicted_next_zone": predicted_next_zone,
            "predicted_camera": predicted_camera,
            "probability": round(probability, 2),
            "eta_seconds": round(eta_seconds, 1),
            "prediction_confidence": round(confidence, 2),
            "uncertainty_radius_px": round(uncertainty_radius_px, 1),
            "top_k_candidates": top_k_candidates,
            "prediction_timestamp": timestamp
        }
        record.latest_prediction = pred_info

        summary = f"Movement Forecast: Next destination -> {predicted_next_zone} ({predicted_camera}) [Prob: {probability*100:.0f}%, ETA: {eta_seconds:.1f}s, Conf: {confidence:.2f}]"
        item = EvidenceItem(
            evidence_id=f"EV-PRED-{timestamp}",
            category=EvidenceCategory.PREDICTED.value,
            evidence_type="TRAJECTORY_PREDICTION",
            camera_id=camera_id,
            zone_id=zone_id,
            timestamp=timestamp,
            confidence=confidence,
            summary=summary,
            details=pred_info
        )
        record.add_evidence(item)
        return item

    def record_human_resolution(
        self,
        incident_id: str,
        global_person_id: str,
        operator: str,
        status: str, # 'UNDER REVIEW', 'ACKNOWLEDGED', 'SECURITY DISPATCHED', 'RESOLVED', 'FALSE ALARM', 'INCONCLUSIVE'
        timestamp: str,
        notes: str,
        action_taken: str = ""
    ) -> EvidenceItem:
        record = self.get_or_create_record(global_person_id, "OPERATOR_DESK", "COMMAND_CENTER", timestamp)
        
        details = {
            "incident_id": incident_id,
            "operator": operator,
            "status": status,
            "notes": notes,
            "action_taken": action_taken,
            "timestamp": timestamp
        }
        summary = f"Operator {operator} updated incident {incident_id} to {status}. Notes: {notes}"
        item = EvidenceItem(
            evidence_id=f"EV-HUMAN-{incident_id}-{status}",
            category=EvidenceCategory.HUMAN_VERIFIED.value,
            evidence_type="HUMAN_VERIFICATION_DECISION",
            camera_id=record.active_camera_id,
            zone_id=record.active_zone_id,
            timestamp=timestamp,
            confidence=1.0,
            summary=summary,
            details=details
        )
        record.add_evidence(item)

        if self.db:
            self.db.update_incident_status(
                incident_id=incident_id,
                status=status,
                operator=operator,
                notes=notes,
                action_taken=action_taken
            )
        return item

    def get_evidence_report(self, global_person_id: str) -> Optional[Dict[str, Any]]:
        record = self.person_records.get(global_person_id)
        if not record:
            return None
        return record.to_dict()
