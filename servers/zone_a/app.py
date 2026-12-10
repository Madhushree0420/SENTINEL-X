import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from servers.zone_server import ZoneServer
from behaviour.feature_extractor import RestrictedArea
import uvicorn

# Zone A: Lobby / Main Entrance (Camera C1, C2)
# No restricted areas in Zone A (public space)
zone = ZoneServer(
    zone_id="Zone_A",
    port=8001,
    camera_ids=["Camera_C1", "Camera_C2"],
    peer_ports=[8002, 8003],
    db_dir="data/zones",
    restricted_areas=[],
    reid_threshold=0.70
)

app = zone.app

if __name__ == "__main__":
    print("Starting Zone A Server — Lobby/Entrance (Port 8001)")
    print("Cameras: Camera_C1, Camera_C2")
    print("Peers: Zone_B (8002), Zone_C (8003)")
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
