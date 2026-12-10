# SENTINEL-X: Decentralized Surveillance, XAI & Autonomous Threat Response Platform

A production-grade, decentralized multi-camera security intelligence and behavioral analytics platform implementing real-time deep learning person detection, multi-object tracking (MOT), spatial-temporal trajectory analytics, FAISS-powered cross-camera person re-identification (Re-ID), suspect focus tracking with exit/escape route prediction, plain-language Explainable AI (XAI) feature attribution, 130dB decentralized IoT siren relays, multi-agent security orchestration, and an interactive dark-mode web command center.

---

## 📑 Table of Contents
1. [System Architecture Pipeline](#system-architecture-pipeline)
2. [Key Capabilities & Innovations](#key-capabilities--innovations)
3. [8-Camera Multi-Zone Surveillance Matrix](#8-camera-multi-zone-surveillance-matrix)
4. [Installation & Setup](#installation--setup)
5. [Comprehensive Project Phases (1 to 10)](#comprehensive-project-phases-1-to-10)
   - [Phase 1 & 2: Person Detection (YOLO26)](#phase-1--2--person-detection)
   - [Phase 3: Multi-Object Tracking (ByteTrack / BoT-SORT)](#phase-3--multi-object-tracking)
   - [Phase 4: Movement Trajectory & Spatial Analytics](#phase-4--movement-trajectory--spatial-analytics)
   - [Phase 5: Person Re-ID & Cross-Camera Tracking (FAISS)](#phase-5--person-re-id--cross-camera-tracking)
   - [Phase 6: Decentralized Multi-Zone P2P Edge Servers & 130dB Sirens](#phase-6--decentralized-multi-zone-p2p-edge-servers--130db-sirens)
   - [Phase 7: Trajectory, Heading & Exit Route Prediction](#phase-7--trajectory-heading--exit-route-prediction)
   - [Phase 8: Plain-Language Explainable AI (XAI) Engine](#phase-8--plain-language-explainable-ai-xai-engine)
   - [Phase 9: Multi-Agent Security Intelligence & LangGraph Agent](#phase-9--multi-agent-security-intelligence)
   - [Phase 10: Web Command Center & Real-Time Guard WebSocket Dashboard](#phase-10--sentinel-x-interactive-web-dashboard)
6. [Visual Technical Report & PDF Generation](#visual-technical-report--pdf-generation)
7. [Database & Audit Log Schema](#database--audit-log-schema)
8. [Running Automated Tests (53/53 Passed)](#running-automated-tests)
9. [Quickstart Command Cheat Sheet](#quickstart-command-cheat-sheet)

---

## System Architecture Pipeline

```
 Video Stream (8 Distributed CCTV Zones)
       │
       ▼
┌────────────────────────────────────────────────────────┐
│ Phase 2: Person Detection (YOLO26-Nano)                │
│ Filters person class (cls=0) with confidence scoring   │
│ Bounding Box [x1, y1, x2, y2], Camera ID, Timestamp    │
└────────────────────────┬───────────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────────┐
│ Phase 3: Multi-Object Tracking (ByteTrack / BoT-SORT)  │
│ Associates detections across consecutive frames        │
│ Outputs: Persistent Track IDs & Kinematic Trails       │
└────────────────────────┬───────────────────────────────┘
                         │
        ┌────────────────┴────────────────┐
        ▼                                 ▼
┌──────────────────────────────┐ ┌──────────────────────────────┐
│ Phase 4: Movement Trajectory │ │ Phase 5: Person Re-ID        │
│ & Spatial-Temporal Analytics │ │ & Cross-Camera Tracking      │
│ ├─ Coordinates (x, y, w, h)  │ │ ├─ Person Bounding Box Crop  │
│ ├─ Speed (pixels/sec)        │ │ ├─ MobileNetV3 Extractor     │
│ ├─ Dwell Time & Stop Zones   │ │ ├─ 512-dim Normalized Embed  │
│ ├─ 8-Cardinal Heading Vectors│ │ ├─ FAISS IndexFlatIP Cosine  │
│ └─ Path Curvature & Pacing   │ │ └─ Global Person ID (P17/P22)│
└──────────────┬───────────────┘ └──────────────┬───────────────┘
               │                                │
               └───────────────┬────────────────┘
                               ▼
┌────────────────────────────────────────────────────────┐
│ Phase 6: Decentralized P2P Zone Servers (FastAPI)      │
│ Local Edge Inference, SQLite Sync, REST P2P Queries    │
│ Physical 130dB IoT Siren Relays (30s Scoped Pulses)    │
└────────────────────────┬───────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
┌────────────────┐ ┌────────────────┐ ┌────────────────┐
│ Phase 7:       │ │ Phase 8:       │ │ Phase 9:       │
│ Trajectory &   │ │ Plain-Language │ │ Multi-Agent    │
│ Exit Prediction│ │ Explainable AI │ │ Intelligence   │
│ ├─ 2D Kalman   │ │ ├─ Attribution │ │ ├─ Coordinator │
│ ├─ Escape Exits│ │ ├─ Plain Reason│ │ ├─ Guard Disp  │
│ └─ Gateway ETA │ │ └─ Dwell Heatmp│ │ └─ Incident MD │
└───────┬────────┘ └───────┬────────┘ └───────┬────────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           ▼
┌────────────────────────────────────────────────────────┐
│ Phase 10: SENTINEL-X Interactive Web Dashboard (UI)    │
│ 8-Cam Matrix, Suspect Focus, Exit Cones, 130dB Sirens  │
└────────────────────────────────────────────────────────┘
```

---

## Key Capabilities & Innovations

1. **Human-Centric Explainable AI (XAI):**
   * Eliminates obscure mathematical formulas like $Threat(t) = w_{dwell} \cdot D(t) + \dots$.
   * Replaces them with clear, plain-language root-cause operational explanations: *"Person P22 observed aggressively chasing a secondary individual at 135 px/s with sustained bounding box overlap; cross-matched from Zone D entrance 4 minutes prior."*
2. **Predictive Exit & Escape Route Modeling:**
   * When focusing on a target, kinematic velocity rays are projected against known facility portals to calculate real-time escape exit probabilities (e.g. *South Fire Door: 68% probability, ETA 4.2s* vs. *East Plaza: 24% probability*) for proactive containment.
3. **Cross-Camera Person Re-Identification (Re-ID Gallery):**
   * Real-time query matching across camera galleries using 512-dimensional MobileNetV3 embeddings indexed in a high-speed FAISS vector space.
4. **Decentralized 130dB IoT Siren Hardware Relays:**
   * High-intensity **130dB acoustic pressure** (increased from 110dB) paired with synchronized optical strobes.
   * Extended **30-second pulse duration** (increased from 15s).
   * **Strict Scoped Zone Actuation:** Clicking any zone's trigger activates strictly that zone's relay and turns only that zone card active, while preserving a master facility-wide lockdown button.
   * Full Unicode / Mojibake immunity using universal HTML numeric entities.

---

## 8-Camera Multi-Zone Surveillance Matrix

| Camera ID | Zone Identifier | Location & Sector | Stream File | Baseline Threat Level | Monitored Activity / Anomaly |
|---|---|---|---|---|---|
| **CAM-01** | **Zone A** | Office (HQ & Server Vault) | `Burglary001_x264A.mp4` | 🔴 **CRITICAL (88.5)** | Restricted vault breach, lingering stationary dwell (Target P17). |
| **CAM-02** | **Zone B** | Park (Greenway & Plaza) | `Normal_Videos005_x264.mp4` | 🟢 **LOW (14.0)** | Nominal pedestrian transit and recreation. |
| **CAM-03** | **Zone C** | Parking Lot (Sub-Level B1/B2) | `Stealing004_x264.mp4` | 🟠 **HIGH (76.0)** | Vehicle tampering, vehicle proximity loitering. |
| **CAM-04** | **Zone D** | Pedestrian Street (Commercial Corridor) | `Normal_Videos043_x264.mp4` | 🟢 **LOW (18.5)** | Dense public transit crowd progression. |
| **CAM-05** | **Zone E** | Indoor Mall (Dining Concourse L2) | `Assault025_x264.mp4` | 🔴 **CRITICAL (92.0)** | Violent altercation, physical assault pursuit (Target P22). |
| **CAM-06** | **Zone F** | Road (Main Intersection North) | `RoadAccidents018_x264.mp4` | 🟠 **HIGH (72.0)** | Sudden traffic stoppage, active lane obstruction. |
| **CAM-07** | **Zone G** | Retail Shop (Front Entrance) | `Stealing020_x264.mp4` | 🟠 **HIGH (68.0)** | Shoplifting concealment, high-velocity exit vector. |
| **CAM-08** | **Zone H** | Sidewalk (East Arterial) | `Normal_Videos004_x264.mp4` | 🟢 **LOW (12.0)** | Smooth linear pedestrian flow. |

---

## Installation & Setup

1. **Navigate to the workspace:**
   ```powershell
   cd d:\agy2-projects\PWP\decentralized-surveillance
   ```

2. **Activate the virtual environment:**
   ```powershell
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Launch the web command center:**
   ```powershell
   python -m uvicorn dashboard.app:app --host 127.0.0.1 --port 8080
   ```
   👉 Access dashboard: **`http://127.0.0.1:8080`**

---

## Comprehensive Project Phases (1 to 10)

### Phase 1 & 2 — Person Detection (YOLO26)
Filters Class 0 (`person`) bounding coordinates `[x1, y1, x2, y2]`, confidence scores, camera IDs, and synchronized timestamps into structured telemetry records.
* **Key Files:** [`detection/person_detector.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/detection/person_detector.py), [`detection/person_detection.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/detection/person_detection.py)

### Phase 3 — Multi-Object Tracking (ByteTrack / BoT-SORT)
Maintains persistent track IDs across consecutive video frames during visual occlusions and camera jitter.
* **Key Files:** [`tracking/tracker.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/tracking/tracker.py), [`tracking/run_tracking.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/tracking/run_tracking.py)

### Phase 4 — Movement Trajectory & Spatial Analytics
Extracts real-time kinematic velocity ($px/s$), accumulated stationary dwell time ($>2.0s$), path tortuosity, and 8-cardinal compass headings (`North`, `North-East`, `East`, etc.).
* **Key Files:** [`tracking/trajectory.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/tracking/trajectory.py), [`tracking/run_trajectory_analysis.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/tracking/run_trajectory_analysis.py)

### Phase 5 — Person Re-ID & Cross-Camera Tracking (FAISS)
Crops detected pedestrian bounding boxes, passes them through a MobileNetV3 CNN to extract 512-dimensional L2-normalized embeddings, and indexes them into a FAISS Cosine index (`IndexFlatIP`) for sub-millisecond global identity matching.
* **Key Files:** [`reid/extractor.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/reid/extractor.py), [`reid/reid_manager.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/reid/reid_manager.py)

### Phase 6 — Decentralized Multi-Zone P2P Edge Servers & 130dB Sirens
Independent FastAPI edge nodes per zone with local SQLite databases and P2P synchronization without a single point of failure:
* **Acoustic Pressure:** Industrial-grade **130dB output** across dry-contact relays, horn strobes, and IoT speakers.
* **Pulse Duration:** 30 seconds of high-visibility optical flash and audible siren alarm.
* **Scoped Actuation:** Individual button triggers activate only that specific zone's hardware relay; master button triggers facility-wide lockdown.
* **Key Files:** [`servers/zone_server.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/servers/zone_server.py), [`dashboard/app.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/dashboard/app.py)

### Phase 7 — Trajectory, Heading & Exit Route Prediction
Propagates 2D Kalman filter state vectors $[x, y, v_x, v_y]^T$ up to 2.0s ahead, calculating dynamic covariance uncertainty ellipses, doorway forward ray intersections, and escape exit probabilities (e.g. *South Fire Door: 68% probability, ETA 4.2s*).
* **Key Files:** [`prediction/trajectory_predictor.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/prediction/trajectory_predictor.py), [`prediction/zone_forecaster.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/prediction/zone_forecaster.py)

### Phase 8 — Plain-Language Explainable AI (XAI) Engine
Translates behavioral anomalies into human-understandable audit justifications. Breaks down threat scores into 5 behavioral factors:
1. **Loitering Dwell Time**
2. **Restricted Boundary Proximity**
3. **Erratic Direction Reversals**
4. **Velocity Acceleration Spikes**
5. **Prior Infraction History**
* **Key Files:** [`xai/explainer.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/xai/explainer.py), [`xai/heatmap_generator.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/xai/heatmap_generator.py)

### Phase 9 — Multi-Agent Security Intelligence & LangGraph Autonomous Agent
Autonomous agent coordination executing **Contextual Behavioral Threat Assessment** rules:
* Classifies $>85/100$ risk scores as **High-Probability Behavioral Anomalies**.
* **LangGraph Autonomous Dispatch Controller (`dashboard/agent.py`):**
  * StateGraph pipeline compiled with tools `find_nearest_guard` and `emit_socketio_dispatch`.
  * Triggered automatically via `POST /api/yolo_threat_event` when YOLO26 confidence and risk exceed thresholds.
  * Resolves nearest officer coordinates and broadcasts tactical directive over WebSockets without requiring manual intervention.
* Compiles standardized Incident Briefings (`INC-2026-XAI`) with complete JSON telemetry.
* **Key Files:** [`dashboard/agent.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/dashboard/agent.py), [`agents/coordinator.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/agents/coordinator.py), [`agents/incident_reporter.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/agents/incident_reporter.py)

### Phase 10 — Web Command Center & Real-Time Guard WebSocket Dashboard
A modern, glassmorphic dark-mode web command center with distributed operational interfaces:
* **8-Camera Live Matrix (`/`):** Canvas-rendered overlays, risk badges, YOLO26 Class 0 detections, and direct action triggers.
* **Dedicated Tactical Guard Alert Dashboard (`/guard`):** Separate mobile-responsive UI communicating via **Socket.IO** (`python-socketio` ASGI layer).
  * Automatically receives real-time tactical dispatch directives (`new_dispatch` & `new_guard_alert`).
  * Unit selector filter for officers (`G-01` through `G-05`).
  * Two-way tactical acknowledgment: Officer clicks **✓ Acknowledge & En Route**, streaming status back to Command.
  * Direct launcher button in Main Command top bar (**Guard Tab ↗**).
* **Suspect Focus Mode:** Live targeted tracking with heading vector and exit probability prediction.
* **Person Re-ID Gallery:** Visual gallery showing similarity matching across cameras.
* **Siren Control Center:** Independent 130dB zone pulse cards, master pulse button, and alarm silence controls.
* **Key Files:** [`dashboard/app.py`](file:///d:/agy2-projects/PWP/decentralized-surveillance/dashboard/app.py), [`dashboard/static/guard.html`](file:///d:/agy2-projects/PWP/decentralized-surveillance/dashboard/static/guard.html), [`dashboard/static/index.html`](file:///d:/agy2-projects/PWP/decentralized-surveillance/dashboard/static/index.html), [`dashboard/static/app.js`](file:///d:/agy2-projects/PWP/decentralized-surveillance/dashboard/static/app.js)


---

## Visual Technical Report & PDF Generation

An updated 5-page publication-ready PDF report containing high-resolution system screenshots, empirical vision findings, and analytical charts is automatically generated via ReportLab:

📄 **Generated Document:** [`SENTINEL_X_Project_Report.pdf`](file:///d:/agy2-projects/PWP/decentralized-surveillance/SENTINEL_X_Project_Report.pdf)

To regenerate the technical report at any time:
```powershell
python scripts/generate_pdf_report.py
```

### Report Contents
* **Page 1:** Executive Summary & Full Technology Breakdown Table.
* **Page 2:** Neural Network Architectures, Plain-Language XAI Diagnostics & 8-Zone Matrix.
* **Page 3 (Visual Gallery):** Real CCTV video result frames illustrating YOLO26 Person Detection, ByteTrack Persistent MOT, Kinematic Trajectory Trails, and XAI Dwell Heatmaps.
* **Page 4 (Analytical Charts):** Explainable AI 5-factor risk decomposition across high-risk zones, predictive exit route probability distribution with ETAs, and FAISS cross-camera Re-ID cosine similarity heatmap.
* **Page 5:** 130dB Decentralized Siren Relays Specification Table, Scoped Actuation Enhancements, and the 53-test verification suite summary.

---

## Database & Audit Log Schema

* **Surveillance DB (`data/surveillance.db`):**
  * `detections`: Bounding boxes, confidence scores, camera IDs, timestamps.
  * `trajectories`: Coordinate points, velocity ($px/s$), dwell accumulation, 8-cardinal headings.
  * `sightings`: Cross-camera sightings and Re-ID similarity metrics.
  * `persons`: Global person IDs, first/last seen timestamps, 512-dim feature vectors.
* **Event DB (`data/events.db`):**
  * `behaviour_events`: Audit log of anomalous events, threat scores, risk breakdowns, and siren triggers.
  * `person_history`: Multi-zone risk profiles and accumulated infraction records.

---

## Running Automated Tests

Run the complete 53-test automated Pytest verification suite:

```powershell
pytest tests/ -v
```

### Test Suite Summary:
* `tests/test_system.py`: 10 Tests passed (YOLO26, ByteTrack MOT, Trajectory Analytics, Re-ID).
* `tests/test_decentralized_system.py`: 28 Tests passed (Behavior Extractor, Anomaly Classifier, Risk Scorer, Zone Server REST APIs).
* `tests/test_prediction.py`: 5 Tests passed (Kalman Filter, Heading Resolution, Restricted Early Warning, Zone Forecaster).
* `tests/test_xai.py`: 3 Tests passed (Risk Explainer, Heatmap Splatting, Saliency Overlays).
* `tests/test_agents.py`: 3 Tests passed (Security Coordinator, Protocols, Incident Briefings).
* `tests/test_dashboard.py`: 2 Tests passed (Static Assets, Telemetry, Dispatch Endpoints).
* **Total:** **53 / 53 Tests Passed (100% Pass Rate)**

---

## Quickstart Command Cheat Sheet

| Task | Command |
|---|---|
| **Run Web Dashboard Server (with Socket.IO)** | `python dashboard/app.py` *(or `python -m uvicorn dashboard.app:socket_app --host 127.0.0.1 --port 8080`)* |
| **Open Guard Alert Dashboard** | Browser: `http://127.0.0.1:8080/guard` |
| **Trigger LangGraph Agent Auto-Dispatch** | `curl -X POST http://127.0.0.1:8080/api/yolo_threat_event -H "Content-Type: application/json" -d "{\"zone\":\"CAM-01 ATM\",\"threat_type\":\"Unauthorized Intruder\",\"threat_score\":0.91}"` |
| **Generate Visual PDF Report** | `python scripts/generate_pdf_report.py` |
| **Trigger Hardware Siren (Zone C)** | `curl -X POST http://localhost:8080/api/v1/siren/trigger -H "Content-Type: application/json" -d "{\"zone_id\":\"Parking (Zone C)\",\"duration_seconds\":30}"` |
| **Run Trajectory Prediction** | `python prediction/run_prediction.py --input data/videos/camera_01.mp4 --camera-id Camera_A1 --zone-id zone_a` |
| **Run Explainable AI (XAI)** | `python xai/run_xai_analysis.py --input data/videos/camera_01.mp4 --camera-id Camera_A1 --zone-id zone_a` |
| **Run Multi-Agent Simulation** | `python agents/run_agent_system.py --person-id P17` |
| **Run Full Automated Test Suite** | `pytest tests/ -v` |

