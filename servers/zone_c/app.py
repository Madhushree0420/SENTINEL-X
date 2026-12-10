import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from servers.zone_server import ZoneServer
from behaviour.feature_extractor import RestrictedArea
import uvicorn

# Zone C: Exit & Loading Dock (Camera C5, C6)
restricted_areas = [
    RestrictedArea(name="Loading_Dock_Restricted", box=[500, 100, 640, 480]),
]

zone = ZoneServer(
    zone_id="Zone_C",
    port=8003,
    camera_ids=["Camera_C5", "Camera_C6"],
    peer_ports=[8001, 8002],
    db_dir="data/zones",
    restricted_areas=restricted_areas,
    reid_threshold=0.70
)

app = zone.app

if __name__ == "__main__":
    print("Starting Zone C Server — Exit & Loading Dock (Port 8003)")
    print("Cameras: Camera_C5, Camera_C6")
    print("Restricted Areas: Loading_Dock_Restricted")
    print("Peers: Zone_A (8001), Zone_B (8002)")
    uvicorn.run(app, host="0.0.0.0", port=8003, log_level="info")
