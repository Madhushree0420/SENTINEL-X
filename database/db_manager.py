import os
import sqlite3
import json
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any

class DatabaseManager:
    """
    SQLite Database Manager for Surveillance & Multi-Camera Trajectory Tracking.
    Stores trajectories, spatial-temporal metrics, global person identities, and cross-camera events.
    """
    def __init__(self, db_path: str = "data/surveillance.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initializes database schema and indexes."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 1. Trajectories table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS trajectories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_track_id INTEGER NOT NULL,
                global_person_id TEXT,
                camera_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                frame_id INTEGER NOT NULL,
                x INTEGER NOT NULL,
                y INTEGER NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                center_x INTEGER NOT NULL,
                center_y INTEGER NOT NULL,
                confidence REAL NOT NULL,
                speed REAL DEFAULT 0.0,
                dwell_time REAL DEFAULT 0.0,
                heading TEXT DEFAULT 'Stationary'
            );
            """)

            # 2. Global Persons registry table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS global_persons (
                global_person_id TEXT PRIMARY KEY,
                first_seen_timestamp TEXT NOT NULL,
                last_seen_timestamp TEXT NOT NULL,
                first_camera_id TEXT NOT NULL,
                last_camera_id TEXT NOT NULL,
                total_detections INTEGER DEFAULT 1,
                created_at TEXT NOT NULL
            );
            """)

            # 3. Cross-camera and behavioral events table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS camera_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                global_person_id TEXT,
                local_track_id INTEGER,
                camera_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                details TEXT
            );
            """)

            # 4. Re-ID embeddings store
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS reid_embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                global_person_id TEXT NOT NULL,
                camera_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                embedding_blob BLOB NOT NULL
            );
            """)

            # 5. Background Video Processing Jobs table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS processing_jobs (
                job_id TEXT PRIMARY KEY,
                camera_id TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                sampling_rate INTEGER DEFAULT 2,
                status TEXT NOT NULL,
                current_stage TEXT NOT NULL,
                progress INTEGER DEFAULT 0,
                error_message TEXT DEFAULT '',
                summary_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)

            # 6. Incidents table with Human Resolution lifecycle
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                event_type TEXT NOT NULL,
                camera_id TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                global_person_id TEXT NOT NULL,
                local_track_id INTEGER,
                timestamp TEXT NOT NULL,
                video_interval TEXT DEFAULT '',
                severity TEXT NOT NULL,
                risk_score REAL NOT NULL,
                evidence_confidence REAL NOT NULL,
                prediction_confidence REAL DEFAULT 0.0,
                status TEXT NOT NULL,
                operator_notes TEXT DEFAULT '',
                resolution_action TEXT DEFAULT '',
                evidence_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)

            # 7. Security Alerts table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                severity TEXT NOT NULL,
                camera_id TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                global_person_id TEXT NOT NULL,
                message TEXT NOT NULL,
                evidence_summary TEXT NOT NULL,
                status TEXT NOT NULL,
                acknowledged_by TEXT DEFAULT '',
                acknowledged_at TEXT DEFAULT '',
                recommended_action TEXT DEFAULT ''
            );
            """)

            # 8. Operator Audit Logs table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT,
                operator TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT,
                timestamp TEXT NOT NULL
            );
            """)

            # 9. Cross-Camera Evidence Fusion Records table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS evidence_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                global_person_id TEXT NOT NULL,
                evidence_type TEXT NOT NULL,
                category TEXT NOT NULL,
                camera_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                confidence REAL NOT NULL,
                summary TEXT NOT NULL,
                details_json TEXT DEFAULT '{}'
            );
            """)

            # 10. Cameras Registry table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS cameras (
                camera_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                zone_name TEXT DEFAULT '',
                location TEXT DEFAULT 'Unknown',
                fov_description TEXT DEFAULT '',
                fps REAL DEFAULT 30.0,
                status TEXT DEFAULT 'ACTIVE',
                video_path TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)

            # 11. Zones Registry table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS zones (
                zone_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            """)

            # 12. Zone Gateways / Topology Graph table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS zone_gateways (
                gateway_id TEXT PRIMARY KEY,
                source_zone TEXT NOT NULL,
                target_zone TEXT NOT NULL,
                source_camera TEXT NOT NULL,
                target_camera TEXT NOT NULL,
                boundary_json TEXT NOT NULL,
                normal_vector_json TEXT NOT NULL,
                expected_transit_sec REAL DEFAULT 3.0
            );
            """)

            # Create Indexes for fast querying
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_traj_global ON trajectories (global_person_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_traj_camera ON trajectories (camera_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_traj_time ON trajectories (timestamp);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_global ON camera_events (global_person_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON processing_jobs (status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents (status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_incident ON alerts (incident_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evidence_global ON evidence_records (global_person_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_cameras_zone ON cameras (zone_id);")
            
            conn.commit()

    def insert_trajectory_point(
        self,
        local_track_id: int,
        camera_id: str,
        timestamp: str,
        frame_id: int,
        x: int,
        y: int,
        width: int,
        height: int,
        center_x: int,
        center_y: int,
        confidence: float,
        global_person_id: Optional[str] = None,
        speed: float = 0.0,
        dwell_time: float = 0.0,
        heading: str = "Stationary"
    ) -> int:
        """Inserts a single trajectory point into the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO trajectories (
                local_track_id, global_person_id, camera_id, timestamp, frame_id,
                x, y, width, height, center_x, center_y, confidence,
                speed, dwell_time, heading
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                local_track_id, global_person_id or f"Local_{local_track_id}", camera_id,
                timestamp, frame_id, x, y, width, height, center_x, center_y,
                confidence, round(speed, 2), round(dwell_time, 2), heading
            ))
            conn.commit()
            return cursor.lastrowid

    def insert_trajectory_batch(self, points: List[Dict[str, Any]]) -> int:
        """Batch inserts multiple trajectory records efficiently."""
        if not points:
            return 0
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
            INSERT INTO trajectories (
                local_track_id, global_person_id, camera_id, timestamp, frame_id,
                x, y, width, height, center_x, center_y, confidence,
                speed, dwell_time, heading
            ) VALUES (
                :local_track_id, :global_person_id, :camera_id, :timestamp, :frame_id,
                :x, :y, :width, :height, :center_x, :center_y, :confidence,
                :speed, :dwell_time, :heading
            )
            """, points)
            conn.commit()
            return len(points)

    def register_or_update_person(
        self,
        global_person_id: str,
        camera_id: str,
        timestamp: str
    ):
        """Registers a newly seen person or updates their last seen location and timestamp."""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM global_persons WHERE global_person_id = ?", (global_person_id,))
            row = cursor.fetchone()
            if row is None:
                cursor.execute("""
                INSERT INTO global_persons (
                    global_person_id, first_seen_timestamp, last_seen_timestamp,
                    first_camera_id, last_camera_id, total_detections, created_at
                ) VALUES (?, ?, ?, ?, ?, 1, ?)
                """, (global_person_id, timestamp, timestamp, camera_id, camera_id, now))
            else:
                cursor.execute("""
                UPDATE global_persons SET
                    last_seen_timestamp = ?,
                    last_camera_id = ?,
                    total_detections = total_detections + 1
                WHERE global_person_id = ?
                """, (timestamp, camera_id, global_person_id))
            conn.commit()

    def log_event(
        self,
        event_type: str,
        camera_id: str,
        timestamp: str,
        global_person_id: Optional[str] = None,
        local_track_id: Optional[int] = None,
        details: Optional[str] = None
    ):
        """Logs a system, tracking, or cross-camera event."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO camera_events (
                event_type, global_person_id, local_track_id, camera_id, timestamp, details
            ) VALUES (?, ?, ?, ?, ?, ?)
            """, (event_type, global_person_id, local_track_id, camera_id, timestamp, details or ""))
            conn.commit()

    def store_embedding(
        self,
        global_person_id: str,
        camera_id: str,
        timestamp: str,
        embedding: np.ndarray
    ):
        """Stores a serialized Re-ID feature embedding."""
        blob = embedding.astype(np.float32).tobytes()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO reid_embeddings (
                global_person_id, camera_id, timestamp, embedding_blob
            ) VALUES (?, ?, ?, ?)
            """, (global_person_id, camera_id, timestamp, blob))
            conn.commit()

    def get_person_journey(self, global_person_id: str) -> List[Dict[str, Any]]:
        """Retrieves chronological cross-camera movement history for a person."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT camera_id, MIN(timestamp) as enter_time, MAX(timestamp) as exit_time,
                   COUNT(*) as point_count, AVG(speed) as avg_speed, MAX(dwell_time) as max_dwell
            FROM trajectories
            WHERE global_person_id = ?
            GROUP BY camera_id
            ORDER BY enter_time ASC
            """, (global_person_id,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_cross_camera_timeline(self) -> List[Dict[str, Any]]:
        """Retrieves full cross-camera sighting timeline for all global persons."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT 
                global_person_id,
                camera_id,
                MIN(timestamp) as start_time,
                MAX(timestamp) as end_time,
                COUNT(*) as frames_present,
                AVG(speed) as avg_speed
            FROM trajectories
            WHERE global_person_id IS NOT NULL AND global_person_id NOT LIKE 'Local_%'
            GROUP BY global_person_id, camera_id
            ORDER BY global_person_id, start_time ASC
            """)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_trajectories_for_camera(self, camera_id: str) -> List[Dict[str, Any]]:
        """Returns all trajectory points for a given camera."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM trajectories WHERE camera_id = ? ORDER BY frame_id ASC
            """, (camera_id,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_summary_stats(self) -> Dict[str, Any]:
        """Returns aggregate metrics across the surveillance database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM trajectories")
            total_points = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT camera_id) FROM trajectories")
            total_cameras = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM global_persons")
            total_persons = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM camera_events")
            total_events = cursor.fetchone()[0]
            
            return {
                "total_trajectory_points": total_points,
                "total_cameras": total_cameras,
                "total_unique_global_persons": total_persons,
                "total_events_logged": total_events
            }

    # ==========================================
    # Background Processing Jobs Management
    # ==========================================
    def create_job(
        self,
        job_id: str,
        camera_id: str,
        zone_id: str,
        filename: str,
        file_path: str,
        sampling_rate: int = 2
    ) -> Dict[str, Any]:
        """Creates a new video processing job record."""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO processing_jobs (
                job_id, camera_id, zone_id, filename, file_path,
                sampling_rate, status, current_stage, progress,
                error_message, summary_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'UPLOADED', 'UPLOADED', 0, '', '{}', ?, ?)
            """, (job_id, camera_id, zone_id, filename, file_path, sampling_rate, now, now))
            conn.commit()
        return self.get_job(job_id)

    def update_job_status(
        self,
        job_id: str,
        status: str,
        stage: str,
        progress: int = 0,
        error_message: str = "",
        summary: Optional[Dict[str, Any]] = None
    ):
        """Updates status, stage, progress and summary of a processing job."""
        now = datetime.now().isoformat()
        summary_str = json.dumps(summary or {}) if summary is not None else None
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if summary_str is not None:
                cursor.execute("""
                UPDATE processing_jobs SET
                    status = ?, current_stage = ?, progress = ?,
                    error_message = ?, summary_json = ?, updated_at = ?
                WHERE job_id = ?
                """, (status, stage, progress, error_message, summary_str, now, job_id))
            else:
                cursor.execute("""
                UPDATE processing_jobs SET
                    status = ?, current_stage = ?, progress = ?,
                    error_message = ?, updated_at = ?
                WHERE job_id = ?
                """, (status, stage, progress, error_message, now, job_id))
            conn.commit()

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a processing job by its ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM processing_jobs WHERE job_id = ?", (job_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            d = dict(row)
            try:
                d["summary"] = json.loads(d.get("summary_json") or "{}")
            except Exception:
                d["summary"] = {}
            return d

    def list_jobs(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Lists recent processing jobs."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM processing_jobs ORDER BY created_at DESC LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                try:
                    d["summary"] = json.loads(d.get("summary_json") or "{}")
                except Exception:
                    d["summary"] = {}
                results.append(d)
            return results

    def cancel_job(self, job_id: str) -> bool:
        """Cancels a processing job if it is still running."""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE processing_jobs SET
                status = 'CANCELLED', current_stage = 'CANCELLED',
                error_message = 'Job cancelled by operator', updated_at = ?
            WHERE job_id = ? AND status NOT IN ('COMPLETED', 'FAILED')
            """, (now, job_id))
            conn.commit()
            return cursor.rowcount > 0

    # ==========================================
    # Incident & Human Resolution Management
    # ==========================================
    def create_or_update_incident(
        self,
        incident_id: str,
        title: str,
        event_type: str,
        camera_id: str,
        zone_id: str,
        global_person_id: str,
        severity: str,
        risk_score: float,
        evidence_confidence: float,
        timestamp: str,
        local_track_id: Optional[int] = None,
        video_interval: str = "",
        prediction_confidence: float = 0.0,
        status: str = "NEW",
        operator_notes: str = "",
        evidence_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Creates or updates an incident record, ensuring deduplication by incident_id."""
        now = datetime.now().isoformat()
        evidence_str = json.dumps(evidence_data or {})
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT incident_id, status, operator_notes FROM incidents WHERE incident_id = ?", (incident_id,))
            row = cursor.fetchone()
            if row is None:
                cursor.execute("""
                INSERT INTO incidents (
                    incident_id, title, event_type, camera_id, zone_id,
                    global_person_id, local_track_id, timestamp, video_interval,
                    severity, risk_score, evidence_confidence, prediction_confidence,
                    status, operator_notes, evidence_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    incident_id, title, event_type, camera_id, zone_id,
                    global_person_id, local_track_id, timestamp, video_interval,
                    severity, round(risk_score, 1), round(evidence_confidence, 2),
                    round(prediction_confidence, 2), status, operator_notes,
                    evidence_str, now, now
                ))
            else:
                # Update without overwriting human verified status unless specified
                cur_status = row["status"]
                new_status = status if cur_status == "NEW" else cur_status
                cursor.execute("""
                UPDATE incidents SET
                    title = ?, event_type = ?, camera_id = ?, zone_id = ?,
                    severity = ?, risk_score = ?, evidence_confidence = ?,
                    prediction_confidence = ?, status = ?, evidence_json = ?, updated_at = ?
                WHERE incident_id = ?
                """, (
                    title, event_type, camera_id, zone_id, severity,
                    round(risk_score, 1), round(evidence_confidence, 2),
                    round(prediction_confidence, 2), new_status, evidence_str, now, incident_id
                ))
            conn.commit()
        return self.get_incident(incident_id)

    def get_incident(self, incident_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves an incident by its ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            d = dict(row)
            try:
                d["evidence"] = json.loads(d.get("evidence_json") or "{}")
            except Exception:
                d["evidence"] = {}
            return d

    def list_incidents(
        self,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Lists incidents with optional status and severity filtering."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM incidents WHERE 1=1"
            params: List[Any] = []
            if status:
                query += " AND status = ?"
                params.append(status)
            if severity:
                query += " AND severity = ?"
                params.append(severity)
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            cursor.execute(query, params)
            rows = cursor.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                try:
                    d["evidence"] = json.loads(d.get("evidence_json") or "{}")
                except Exception:
                    d["evidence"] = {}
                results.append(d)
            return results

    def update_incident_status(
        self,
        incident_id: str,
        status: str,
        operator: str,
        notes: str = "",
        action_taken: str = ""
    ) -> Optional[Dict[str, Any]]:
        """
        Updates human resolution lifecycle state:
        NEW, UNDER REVIEW, ACKNOWLEDGED, SECURITY DISPATCHED, RESOLVED, FALSE ALARM, INCONCLUSIVE.
        Also records an audit log entry.
        """
        valid_statuses = [
            "NEW", "UNDER REVIEW", "ACKNOWLEDGED", "SECURITY DISPATCHED",
            "RESOLVED", "FALSE ALARM", "INCONCLUSIVE"
        ]
        if status not in valid_statuses:
            raise ValueError(f"Invalid incident status '{status}'. Must be one of {valid_statuses}")
            
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE incidents SET
                status = ?, operator_notes = ?, resolution_action = ?, updated_at = ?
            WHERE incident_id = ?
            """, (status, notes, action_taken, now, incident_id))
            
            # Log audit entry
            cursor.execute("""
            INSERT INTO audit_logs (incident_id, operator, action, details, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """, (incident_id, operator, f"STATUS_CHANGE_{status}", f"Notes: {notes} | Action: {action_taken}", now))
            
            conn.commit()
        return self.get_incident(incident_id)

    # ==========================================
    # Alert Centre Management
    # ==========================================
    def create_alert(
        self,
        alert_id: str,
        incident_id: str,
        timestamp: str,
        severity: str,
        camera_id: str,
        zone_id: str,
        global_person_id: str,
        message: str,
        evidence_summary: str,
        recommended_action: str = ""
    ) -> Dict[str, Any]:
        """Creates or deduplicates an alert."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,))
            if cursor.fetchone() is None:
                cursor.execute("""
                INSERT INTO alerts (
                    alert_id, incident_id, timestamp, severity,
                    camera_id, zone_id, global_person_id, message,
                    evidence_summary, status, recommended_action
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?)
                """, (
                    alert_id, incident_id, timestamp, severity,
                    camera_id, zone_id, global_person_id, message,
                    evidence_summary, recommended_action
                ))
                conn.commit()
        return self.get_alert(alert_id)

    def get_alert(self, alert_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single alert by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def list_alerts(self, severity: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Lists active or historical alerts."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM alerts WHERE 1=1"
            params: List[Any] = []
            if severity and severity != "ALL":
                query += " AND severity = ?"
                params.append(severity)
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    def acknowledge_alert(self, alert_id: str, operator: str) -> Optional[Dict[str, Any]]:
        """Acknowledges an alert by an operator."""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE alerts SET
                status = 'ACKNOWLEDGED', acknowledged_by = ?, acknowledged_at = ?
            WHERE alert_id = ?
            """, (operator, now, alert_id))
            conn.commit()
        return self.get_alert(alert_id)

    # ==========================================
    # Cross-Camera Evidence Records
    # ==========================================
    def save_evidence_record(
        self,
        global_person_id: str,
        evidence_type: str,
        category: str,
        camera_id: str,
        timestamp: str,
        confidence: float,
        summary: str,
        details: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Saves a person-centric evidence record with one of 4 formal categories:
        OBSERVED, INFERRED, PREDICTED, HUMAN-VERIFIED.
        """
        details_str = json.dumps(details or {})
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO evidence_records (
                global_person_id, evidence_type, category, camera_id,
                timestamp, confidence, summary, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                global_person_id, evidence_type, category, camera_id,
                timestamp, round(confidence, 2), summary, details_str
            ))
            conn.commit()
            return cursor.lastrowid

    def get_person_evidence_records(self, global_person_id: str) -> List[Dict[str, Any]]:
        """Retrieves all evidence records for a person grouped by category."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM evidence_records
            WHERE global_person_id = ?
            ORDER BY timestamp ASC
            """, (global_person_id,))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                try:
                    d["details"] = json.loads(d.get("details_json") or "{}")
                except Exception:
                    d["details"] = {}
                results.append(d)
            return results

    def add_audit_log(
        self,
        event_type: str,
        operator: str = "system",
        details: dict = None,
        incident_id: str = None
    ) -> int:
        """Adds a general audit log entry."""
        import json as json_mod
        details_str = json_mod.dumps(details or {})
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO audit_logs (incident_id, operator, action, details, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """, (incident_id or "", operator, event_type, details_str, now))
            conn.commit()
            return cursor.lastrowid

    # ========================================================
    # CAMERA & ZONE TOPOLOGY CONFIGURATION (PHASE 9)
    # ========================================================

    def upsert_camera(
        self,
        camera_id: str,
        name: str = "",
        zone_id: str = "Unassigned",
        zone_name: str = "",
        location: str = "Unknown",
        fov_description: str = "",
        fps: float = 30.0,
        status: str = "ACTIVE",
        video_path: str = ""
    ) -> Dict[str, Any]:
        """Creates or updates a camera configuration."""
        now = datetime.now().isoformat()
        if not name:
            name = f"Camera {camera_id}"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO cameras (
                camera_id, name, zone_id, zone_name, location, fov_description, fps, status, video_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(camera_id) DO UPDATE SET
                name=excluded.name,
                zone_id=excluded.zone_id,
                zone_name=excluded.zone_name,
                location=excluded.location,
                fov_description=excluded.fov_description,
                fps=excluded.fps,
                status=excluded.status,
                video_path=CASE WHEN excluded.video_path != '' THEN excluded.video_path ELSE cameras.video_path END,
                updated_at=excluded.updated_at
            """, (camera_id, name, zone_id, zone_name, location, fov_description, fps, status, video_path, now, now))
            conn.commit()
        return self.get_camera(camera_id)

    def get_camera(self, camera_id: str) -> Dict[str, Any]:
        """
        Retrieves camera configuration. If not configured, returns safe unassigned defaults:
        Camera 01 / Location: Unknown / Zone: Unassigned without inferring location.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cameras WHERE camera_id = ?", (camera_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            # Default unconfigured camera per Phase 9 rules
            return {
                "camera_id": camera_id,
                "name": f"Camera {camera_id}",
                "zone_id": "Unassigned",
                "zone_name": "Unassigned",
                "location": "Unknown",
                "fov_description": "Unconfigured video stream",
                "fps": 30.0,
                "status": "ACTIVE",
                "video_path": "",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }

    def list_cameras(self) -> List[Dict[str, Any]]:
        """Returns all configured cameras."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cameras ORDER BY camera_id ASC")
            return [dict(r) for r in cursor.fetchall()]

    def upsert_zone(self, zone_id: str, name: str, description: str = "") -> Dict[str, Any]:
        """Creates or updates a physical/logical surveillance zone."""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO zones (zone_id, name, description, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(zone_id) DO UPDATE SET
                name=excluded.name,
                description=excluded.description
            """, (zone_id, name, description, now))
            conn.commit()
        return {"zone_id": zone_id, "name": name, "description": description}

    def list_zones(self) -> List[Dict[str, Any]]:
        """Returns all registered zones."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM zones ORDER BY zone_id ASC")
            return [dict(r) for r in cursor.fetchall()]

    def upsert_gateway(
        self,
        gateway_id: str,
        source_zone: str,
        target_zone: str,
        source_camera: str,
        target_camera: str,
        boundary: List[List[float]],
        normal_vector: List[float] = None,
        expected_transit_sec: float = 3.0
    ) -> Dict[str, Any]:
        """Registers a transition gateway between cameras/zones in the zone graph."""
        normal_vector = normal_vector or [1.0, 0.0]
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO zone_gateways (
                gateway_id, source_zone, target_zone, source_camera, target_camera,
                boundary_json, normal_vector_json, expected_transit_sec
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(gateway_id) DO UPDATE SET
                source_zone=excluded.source_zone,
                target_zone=excluded.target_zone,
                source_camera=excluded.source_camera,
                target_camera=excluded.target_camera,
                boundary_json=excluded.boundary_json,
                normal_vector_json=excluded.normal_vector_json,
                expected_transit_sec=excluded.expected_transit_sec
            """, (
                gateway_id, source_zone, target_zone, source_camera, target_camera,
                json.dumps(boundary), json.dumps(normal_vector), expected_transit_sec
            ))
            conn.commit()
        return {
            "gateway_id": gateway_id,
            "source_zone": source_zone,
            "target_zone": target_zone,
            "source_camera": source_camera,
            "target_camera": target_camera,
            "expected_transit_sec": expected_transit_sec
        }

    def list_gateways(self, source_camera: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns registered zone gateways, optionally filtered by source camera."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if source_camera:
                cursor.execute("SELECT * FROM zone_gateways WHERE source_camera = ?", (source_camera,))
            else:
                cursor.execute("SELECT * FROM zone_gateways")
            results = []
            for r in cursor.fetchall():
                d = dict(r)
                try:
                    d["boundary"] = json.loads(d.get("boundary_json") or "[]")
                    d["normal_vector"] = json.loads(d.get("normal_vector_json") or "[1.0, 0.0]")
                except Exception:
                    d["boundary"] = []
                    d["normal_vector"] = [1.0, 0.0]
                results.append(d)
            return results

    def seed_network_topology(self, network_data: Dict[str, Any]):
        """Populates database cameras, zones, and gateways from camera_network.json."""
        cameras = network_data.get("cameras", [])
        for cam in cameras:
            cid = cam.get("camera_id")
            zid = cam.get("zone_id", "Unassigned")
            zname = cam.get("zone_name", zid)
            self.upsert_zone(zone_id=zid, name=zname, description=cam.get("location", ""))
            self.upsert_camera(
                camera_id=cid,
                name=cam.get("name", cid),
                zone_id=zid,
                zone_name=zname,
                location=cam.get("location", "Unknown"),
                fov_description=cam.get("fov_description", ""),
                fps=cam.get("fps", 30.0),
                status="ACTIVE"
            )
            for gw in cam.get("gateways", []):
                self.upsert_gateway(
                    gateway_id=gw.get("gateway_id"),
                    source_zone=zid,
                    target_zone=gw.get("target_zone"),
                    source_camera=cid,
                    target_camera=gw.get("target_camera"),
                    boundary=gw.get("boundary", []),
                    normal_vector=gw.get("normal_vector", [1.0, 0.0]),
                    expected_transit_sec=gw.get("expected_transit_sec", 3.0)
                )

    def clear_database(self):
        """Clears all records for clean testing runs."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM trajectories")
            cursor.execute("DELETE FROM global_persons")
            cursor.execute("DELETE FROM camera_events")
            cursor.execute("DELETE FROM reid_embeddings")
            cursor.execute("DELETE FROM processing_jobs")
            cursor.execute("DELETE FROM incidents")
            cursor.execute("DELETE FROM alerts")
            cursor.execute("DELETE FROM audit_logs")
            cursor.execute("DELETE FROM evidence_records")
            cursor.execute("DELETE FROM cameras")
            cursor.execute("DELETE FROM zones")
            cursor.execute("DELETE FROM zone_gateways")
            conn.commit()

