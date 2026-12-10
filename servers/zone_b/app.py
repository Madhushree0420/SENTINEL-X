import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from servers.zone_server import ZoneServer
from behaviour.feature_extractor import RestrictedArea
import uvicorn

# Zone B: Hallway & Vault (Camera C3, C4)
# Contains a restricted server vault area — a key security hotspot
restricted_areas = [
    RestrictedArea(name="Server_Vault", box=[450, 150, 640, 380]),
    RestrictedArea(name="Cash_Office", box=[0, 200, 120, 320]),
]

zone = ZoneServer(
    zone_id="Zone_B",
    port=8002,
    camera_ids=["Camera_C3", "Camera_C4"],
    peer_ports=[8001, 8003],
    db_dir="data/zones",
    restricted_areas=restricted_areas,
    reid_threshold=0.70
)

app = zone.app

if __name__ == "__main__":
    print("Starting Zone B Server — Hallway & Restricted Vault (Port 8002)")
    print("Cameras: Camera_C3, Camera_C4")
    print("Restricted Areas: Server_Vault, Cash_Office")
    print("Peers: Zone_A (8001), Zone_C (8003)")
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="info")
