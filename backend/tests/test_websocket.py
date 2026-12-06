"""WebSocket manager foundation tests."""

from fastapi.testclient import TestClient


def test_websocket_connect_heartbeat_and_validation(client: TestClient) -> None:
    with client.websocket_connect("/ws/market/1?client_id=test-user") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "connected"
        assert connected["channel"] == "market:1"

        ws.send_json({"type": "ping"})
        pong = ws.receive_json()
        assert pong["type"] == "pong"

        ws.send_json({"type": "subscribe", "channel": "market:2"})
        sub = ws.receive_json()
        assert sub == {"type": "subscribed", "channel": "market:2"}

        ws.send_text("not-valid-json")
        err = ws.receive_json()
        assert err["type"] == "error"
