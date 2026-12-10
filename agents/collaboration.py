import os
import json
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
from datetime import datetime

@dataclass
class CollaborativeThreatAlert:
    """Inter-agent threat broadcast packet shared between peer zone agents."""
    alert_id: str
    origin_zone: str
    origin_agent: str
    timestamp: str
    person_id: str
    aggregated_risk_score: float
    threat_trajectory: List[str]  # e.g. ['zone_a', 'zone_b']
    consensus_level: str          # 'UNANIMOUS_CRITICAL', 'ELEVATED', 'MONITORING'
    lockdown_active: bool = False

class InterZoneCollaborativeProtocol:
    """
    Multi-Agent Consensus & Collaborative Threat Arbitration Protocol.
    Aggregates localized risk evidence from decentralized edge nodes to reach network-wide threat consensus.
    """
    def __init__(self, consensus_threshold: float = 65.0):
        self.consensus_threshold = consensus_threshold
        self.peer_threat_registry: Dict[str, List[Dict[str, Any]]] = {}

    def register_peer_observation(
        self,
        zone_id: str,
        person_id: str,
        risk_score: float,
        event_type: str,
        timestamp: str
    ) -> CollaborativeThreatAlert:
        """
        Receives peer node observation and computes cross-zone aggregated threat consensus.
        """
        if person_id not in self.peer_threat_registry:
            self.peer_threat_registry[person_id] = []

        self.peer_threat_registry[person_id].append({
            "zone_id": zone_id,
            "risk_score": risk_score,
            "event_type": event_type,
            "timestamp": timestamp
        })

        obs_list = self.peer_threat_registry[person_id]
        zones_seen = list(set([o["zone_id"] for o in obs_list]))
        max_score = max(o["risk_score"] for o in obs_list)
        avg_score = sum(o["risk_score"] for o in obs_list) / len(obs_list)

        # Multi-zone multiplier: If seen acting suspiciously across multiple zones, escalate score!
        zone_multiplier = 1.0 + (len(zones_seen) - 1) * 0.15
        aggregated_score = min(100.0, max_score * zone_multiplier)

        # Determine consensus
        if aggregated_score >= 80.0:
            consensus = "UNANIMOUS_CRITICAL"
            lockdown = True
        elif aggregated_score >= 60.0:
            consensus = "ELEVATED"
            lockdown = False
        else:
            consensus = "MONITORING"
            lockdown = False

        alert = CollaborativeThreatAlert(
            alert_id=f"COLLAB-{person_id}-{datetime.now().strftime('%H%M%S')}",
            origin_zone=zone_id,
            origin_agent=f"Agent-{zone_id}",
            timestamp=timestamp,
            person_id=person_id,
            aggregated_risk_score=round(aggregated_score, 1),
            threat_trajectory=zones_seen,
            consensus_level=consensus,
            lockdown_active=lockdown
        )

        return alert
