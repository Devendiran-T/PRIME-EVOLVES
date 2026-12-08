"""Centralized WebSocket connection, subscription, and heartbeat manager."""

import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ConnectionEntry:
    """Tracked active WebSocket connection."""

    websocket: WebSocket
    connection_id: str
    user_id: str
    channel: str
    subscriptions: set[str] = field(default_factory=set)
    last_heartbeat_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class WebSocketManager:
    """Manages WebSocket lifecycle, per-user limits, and channel subscriptions."""

    def __init__(self) -> None:
        self._connections: dict[str, ConnectionEntry] = {}
        self._user_connections: dict[str, set[str]] = defaultdict(set)
        self._channel_subscribers: dict[str, set[str]] = defaultdict(set)

    async def connect(
        self,
        websocket: WebSocket,
        *,
        connection_id: str,
        user_id: str,
        channel: str,
    ) -> bool:
        """Accept and register a WebSocket connection if within limits."""
        max_conns = get_settings().ws_max_connections_per_user
        if len(self._user_connections[user_id]) >= max_conns:
            await websocket.close(code=1008, reason="Connection limit exceeded")
            logger.warning("WebSocket connection limit reached for user %s", user_id)
            return False

        await websocket.accept()
        entry = ConnectionEntry(
            websocket=websocket,
            connection_id=connection_id,
            user_id=user_id,
            channel=channel,
            subscriptions={channel},
        )
        self._connections[connection_id] = entry
        self._user_connections[user_id].add(connection_id)
        self._channel_subscribers[channel].add(connection_id)

        await self.send_json(
            connection_id,
            {
                "type": "connected",
                "channel": channel,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
        return True

    def disconnect(self, connection_id: str) -> None:
        """Remove a WebSocket connection and clean up all subscriptions."""
        entry = self._connections.pop(connection_id, None)
        if entry is None:
            return
        self._user_connections[entry.user_id].discard(connection_id)
        if not self._user_connections[entry.user_id]:
            self._user_connections.pop(entry.user_id, None)
        for ch in entry.subscriptions:
            self._channel_subscribers[ch].discard(connection_id)
            if not self._channel_subscribers[ch]:
                self._channel_subscribers.pop(ch, None)

    def subscribe(self, connection_id: str, channel: str) -> bool:
        """Subscribe an existing connection to an additional channel."""
        entry = self._connections.get(connection_id)
        if entry is None:
            return False
        entry.subscriptions.add(channel)
        self._channel_subscribers[channel].add(connection_id)
        return True

    def unsubscribe(self, connection_id: str, channel: str) -> bool:
        """Unsubscribe an existing connection from a channel."""
        entry = self._connections.get(connection_id)
        if entry is None:
            return False
        entry.subscriptions.discard(channel)
        self._channel_subscribers[channel].discard(connection_id)
        if not self._channel_subscribers[channel]:
            self._channel_subscribers.pop(channel, None)
        return True

    def unsubscribe_prefix(self, connection_id: str, prefix: str) -> list[str]:
        """Remove all subscriptions on a connection matching a channel prefix."""
        entry = self._connections.get(connection_id)
        if entry is None:
            return []
        removed = [ch for ch in list(entry.subscriptions) if ch.startswith(prefix)]
        for ch in removed:
            self.unsubscribe(connection_id, ch)
        return removed

    def list_active_channels(self, prefix: str = "") -> list[str]:
        """List channels that currently have at least one active subscriber."""
        return [
            ch
            for ch, subs in list(self._channel_subscribers.items())
            if subs and (not prefix or ch.startswith(prefix))
        ]

    async def handle_client_message(self, connection_id: str, raw_message: str) -> None:
        """Validate and dispatch incoming client WebSocket messages."""
        try:
            payload: Any = json.loads(raw_message)
        except json.JSONDecodeError:
            await self.send_json(
                connection_id,
                {"type": "error", "message": "Invalid JSON message"},
            )
            return

        if not isinstance(payload, dict) or not isinstance(payload.get("type"), str):
            await self.send_json(
                connection_id,
                {"type": "error", "message": "Message must include a string 'type' field"},
            )
            return

        msg_type = payload["type"]
        if msg_type == "ping":
            entry = self._connections.get(connection_id)
            if entry is not None:
                entry.last_heartbeat_at = datetime.now(timezone.utc)
            await self.send_json(
                connection_id,
                {"type": "pong", "timestamp": datetime.now(timezone.utc).isoformat()},
            )
        elif msg_type == "subscribe" and isinstance(payload.get("channel"), str):
            self.subscribe(connection_id, payload["channel"])
            await self.send_json(
                connection_id,
                {"type": "subscribed", "channel": payload["channel"]},
            )
        elif msg_type == "unsubscribe" and isinstance(payload.get("channel"), str):
            self.unsubscribe(connection_id, payload["channel"])
            await self.send_json(
                connection_id,
                {"type": "unsubscribed", "channel": payload["channel"]},
            )
        else:
            await self.send_json(
                connection_id,
                {"type": "error", "message": f"Unsupported message type: {msg_type}"},
            )

    async def send_json(self, connection_id: str, payload: dict[str, Any]) -> None:
        """Send JSON payload to a specific connection."""
        entry = self._connections.get(connection_id)
        if entry is None:
            return
        try:
            await entry.websocket.send_json(payload)
        except Exception as exc:  # noqa: BLE001
            logger.error("WebSocket send error for %s: %s", connection_id, exc)
            self.disconnect(connection_id)

    async def broadcast_channel(self, channel: str, payload: dict[str, Any]) -> None:
        """Broadcast a JSON message to all subscribers on a channel."""
        for conn_id in list(self._channel_subscribers.get(channel, set())):
            await self.send_json(conn_id, payload)

    def touch_heartbeat(self, connection_id: str) -> None:
        entry = self._connections.get(connection_id)
        if entry is not None:
            entry.last_heartbeat_at = datetime.now(timezone.utc)

    @property
    def active_connection_count(self) -> int:
        return len(self._connections)


ws_manager = WebSocketManager()
