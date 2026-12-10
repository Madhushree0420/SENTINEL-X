import os
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Any

class EventDatabaseManager:
    """
    Phase 7: Event Metadata Database.
    Stores lightweight behavioral event metadata rather than raw video frames.
    Maintains persistent cross-zone behavioral histories for risk analysis.
    """
    def __init__(self, db_path: str = "data/events.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Behaviour events table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS behaviour_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT NOT NULL,
                camera_id TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                x INTEGER NOT NULL,
                y INTEGER NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                confidence REAL NOT NULL,
                risk_score REAL NOT NULL,
                risk_level TEXT NOT NULL,
                risk_breakdown TEXT NOT NULL
            );
            """)

            # Person cumulative behavioral profile table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS person_history (
                person_id TEXT PRIMARY KEY,
                total_events INTEGER DEFAULT 1,
                max_risk_score REAL DEFAULT 0.0,
                last_event_type TEXT NOT NULL,
                last_seen_zone TEXT NOT NULL,
                last_seen_timestamp TEXT NOT NULL,
                cumulative_risk REAL DEFAULT 0.0,
                history_json TEXT NOT NULL
            );
            """)

            # Indexes for high performance querying
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evt_person ON behaviour_events (person_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evt_zone ON behaviour_events (zone_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evt_time ON behaviour_events (timestamp);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evt_type ON behaviour_events (event_type);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evt_risk ON behaviour_events (risk_score);")
            
            conn.commit()

    def log_event(
        self,
        person_id: str,
        camera_id: str,
        zone_id: str,
        timestamp: str,
        x: int,
        y: int,
        width: int,
        height: int,
        event_type: str,
        confidence: float,
        risk_score: float,
        risk_level: str,
        risk_breakdown: Optional[Dict[str, Any]] = None
    ) -> int:
        """Logs a behavioral event and updates the person's profile."""
        breakdown_str = json.dumps(risk_breakdown or {})
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO behaviour_events (
                person_id, camera_id, zone_id, timestamp,
                x, y, width, height, event_type, confidence,
                risk_score, risk_level, risk_breakdown
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                person_id, camera_id, zone_id, timestamp,
                x, y, width, height, event_type, confidence,
                round(risk_score, 2), risk_level, breakdown_str
            ))
            event_id = cursor.lastrowid

            # Update person cumulative history profile
            cursor.execute("SELECT * FROM person_history WHERE person_id = ?", (person_id,))
            row = cursor.fetchone()
            event_entry = {
                "event_id": event_id,
                "timestamp": timestamp,
                "zone_id": zone_id,
                "camera_id": camera_id,
                "event_type": event_type,
                "risk_score": risk_score,
                "risk_level": risk_level
            }

            if row is None:
                history_list = [event_entry]
                cursor.execute("""
                INSERT INTO person_history (
                    person_id, total_events, max_risk_score,
                    last_event_type, last_seen_zone, last_seen_timestamp,
                    cumulative_risk, history_json
                ) VALUES (?, 1, ?, ?, ?, ?, ?, ?)
                """, (
                    person_id, risk_score, event_type, zone_id,
                    timestamp, risk_score, json.dumps(history_list)
                ))
            else:
                try:
                    history_list = json.loads(row["history_json"])
                except Exception:
                    history_list = []
                history_list.append(event_entry)
                if len(history_list) > 50:
                    history_list.pop(0)

                new_max = max(row["max_risk_score"], risk_score)
                new_cumulative = row["cumulative_risk"] + risk_score

                cursor.execute("""
                UPDATE person_history SET
                    total_events = total_events + 1,
                    max_risk_score = ?,
                    last_event_type = ?,
                    last_seen_zone = ?,
                    last_seen_timestamp = ?,
                    cumulative_risk = ?,
                    history_json = ?
                WHERE person_id = ?
                """, (
                    new_max, event_type, zone_id, timestamp,
                    new_cumulative, json.dumps(history_list), person_id
                ))

            conn.commit()
            return event_id

    def get_events_for_person(self, person_id: str) -> List[Dict[str, Any]]:
        """Retrieves all behavioral event records for a given person ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM behaviour_events WHERE person_id = ? ORDER BY id ASC
            """, (person_id,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_person_profile(self, person_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves person's cumulative behavioral profile."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM person_history WHERE person_id = ?", (person_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            res = dict(row)
            try:
                res["history"] = json.loads(res["history_json"])
            except Exception:
                res["history"] = []
            return res

    def get_zone_events(self, zone_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves latest events recorded in a specific zone."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM behaviour_events WHERE zone_id = ? ORDER BY id DESC LIMIT ?
            """, (zone_id, limit))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_high_risk_alerts(self, min_risk: float = 61.0, limit: int = 20) -> List[Dict[str, Any]]:
        """Returns high and critical risk alerts across the system."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM behaviour_events WHERE risk_score >= ? ORDER BY id DESC LIMIT ?
            """, (min_risk, limit))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def clear(self):
        """Clears events database for fresh test runs."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM behaviour_events")
            cursor.execute("DELETE FROM person_history")
            conn.commit()
