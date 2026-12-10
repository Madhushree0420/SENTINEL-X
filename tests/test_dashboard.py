import os
import sys
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from dashboard.app import app

def test_dashboard_static_and_root():
    """Test dashboard index and static assets."""
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "SENTINEL-X" in resp.text

    resp_css = client.get("/static/style.css")
    assert resp_css.status_code == 200
    assert "--bg-primary" in resp_css.text

    resp_js = client.get("/static/app.js")
    assert resp_js.status_code == 200
    assert "SENTINEL-X" in resp_js.text

def test_dashboard_api_endpoints():
    """Test dashboard REST API endpoints."""
    client = TestClient(app)
    
    # 1. Overview
    resp_over = client.get("/api/v1/overview")
    assert resp_over.status_code == 200
    data = resp_over.json()
    assert data["status"] == "ONLINE"
    assert len(data["active_zones"]) == 3

    # 2. Targets
    resp_targets = client.get("/api/v1/targets")
    assert resp_targets.status_code == 200
    targets = resp_targets.json()
    assert len(targets) >= 3
    assert any(t["person_id"] == "P17" for t in targets)

    # 3. Action Dispatch
    dispatch_payload = {
        "action_type": "DISPATCH_GUARD",
        "target_zone": "zone_c",
        "person_id": "P17",
        "instruction": "Intercept subject at Server Vault."
    }
    resp_disp = client.post("/api/v1/dispatch", json=dispatch_payload)
    assert resp_disp.status_code == 200
    disp_data = resp_disp.json()
    assert disp_data["status"] == "DISPATCHED"
    assert "action_id" in disp_data


def test_live_socketio_dispatch_and_acknowledgement():
    """
    Phase 2 Integration Test: Start live Uvicorn + Socket.IO server and verify
    real-time delivery between a Main Command Center client and a Guard client.
    """
    import asyncio
    import socket
    import threading
    import time
    import httpx
    import socketio
    import uvicorn
    from dashboard.app import socket_app

    # Find an available ephemeral port on localhost
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    config = uvicorn.Config(socket_app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server to start accepting connections
    base_url = f"http://127.0.0.1:{port}"
    for _ in range(40):
        try:
            r = httpx.get(f"{base_url}/api/v1/overview", timeout=0.5)
            if r.status_code == 200:
                break
        except Exception:
            time.sleep(0.1)

    async def _run_clients():
        main_client = socketio.AsyncClient()
        guard_client = socketio.AsyncClient()
        guard_received = []
        main_ack_received = []
        guard_event = asyncio.Event()
        ack_event = asyncio.Event()

        @guard_client.on("new_dispatch")
        async def on_new_dispatch(data):
            guard_received.append(data)
            guard_event.set()

        @main_client.on("dispatch_acknowledged")
        async def on_dispatch_ack(data):
            main_ack_received.append(data)
            ack_event.set()

        await main_client.connect(base_url)
        await guard_client.connect(base_url)

        async with httpx.AsyncClient() as http:
            resp = await http.post(
                f"{base_url}/api/v1/dispatch",
                json={
                    "action_type": "INTERCEPT",
                    "target_zone": "CAM-05 Perimeter Exit",
                    "person_id": "P22_SUSPECT",
                    "instruction": "Verify perimeter exit.",
                    "guard_id": "G-01",
                },
            )
            assert resp.status_code == 200
            disp_data = resp.json()
            assert disp_data["mode"] == "SIMULATED_DISPATCH"
            assert disp_data["delivery_status"] == "SIMULATED_REALTIME_WS"

        await asyncio.wait_for(guard_event.wait(), timeout=5.0)
        assert len(guard_received) == 1
        assert guard_received[0]["action_id"] == disp_data["action_id"]

        await guard_client.emit(
            "guard_acknowledge",
            {"action_id": disp_data["action_id"], "timestamp": "2026-12-08T13:05:00Z"},
        )
        await asyncio.wait_for(ack_event.wait(), timeout=5.0)
        assert len(main_ack_received) == 1
        assert main_ack_received[0]["action_id"] == disp_data["action_id"]

        await guard_client.disconnect()
        await main_client.disconnect()

    try:
        asyncio.run(_run_clients())
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)
