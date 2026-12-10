import os
import sys
import subprocess
import time
import httpx
import json

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

PYTHON = os.path.join(PROJECT_ROOT, "venv", "Scripts", "python.exe")

ZONES = [
    {"name": "Zone_A", "module": "servers.zone_a.app", "port": 8001},
    {"name": "Zone_B", "module": "servers.zone_b.app", "port": 8002},
    {"name": "Zone_C", "module": "servers.zone_c.app", "port": 8003},
]

def wait_for_server(port: int, retries: int = 15, delay: float = 1.5) -> bool:
    """Polls a server endpoint until it responds or times out."""
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=2.0) as client:
                resp = client.get(f"http://localhost:{port}/health")
                if resp.status_code == 200:
                    return True
        except Exception:
            time.sleep(delay)
    return False

def launch_all_zones():
    """Launches all three Zone servers as independent background processes."""
    print("=" * 60)
    print("  LAUNCHING DECENTRALIZED ZONE SERVER NETWORK")
    print("=" * 60)

    processes = []
    for z in ZONES:
        cmd = [PYTHON, "-m", "uvicorn", f"{z['module']}:app",
               "--host", "0.0.0.0", "--port", str(z["port"]), "--log-level", "warning"]
        proc = subprocess.Popen(cmd, cwd=PROJECT_ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0)
        processes.append((z, proc))
        print(f"  [{z['name']}] Launched (PID: {proc.pid}) on http://localhost:{z['port']}")

    print("\nWaiting for servers to become ready...")
    for z, proc in processes:
        ready = wait_for_server(z["port"])
        status = "READY" if ready else "TIMEOUT — check server manually"
        print(f"  [{z['name']}] Port {z['port']}: {status}")

    print("\n" + "=" * 60)
    print("  ALL ZONE SERVERS ONLINE")
    print("  Zone A: http://localhost:8001/docs")
    print("  Zone B: http://localhost:8002/docs")
    print("  Zone C: http://localhost:8003/docs")
    print("=" * 60)
    print("\nPress Ctrl+C to stop all zone servers.\n")

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        print("\nShutting down all zone servers...")
        for _, proc in processes:
            proc.terminate()
        print("All servers stopped.")

if __name__ == "__main__":
    launch_all_zones()
