"""Per-browser-session Home Assistant connection registry."""

from __future__ import annotations

import threading

from .ha_client import (
    HomeAssistantConnection,
    HomeAssistantRestClient,
    HomeAssistantWebSocketClient,
)


class ConnectionManager:
    def __init__(self, socketio, request_timeout=15, ws_command_timeout=15):
        self.socketio = socketio
        self.request_timeout = request_timeout
        self.ws_command_timeout = ws_command_timeout
        self._connections = {}
        self._lock = threading.RLock()

    def connect(self, client_id, base_url, token, verify_ssl=True):
        self.disconnect(client_id)

        def on_event(message):
            self.socketio.emit("ha_event", message, to=client_id)

        rest = HomeAssistantRestClient(
            base_url, token, verify_ssl=verify_ssl, timeout=self.request_timeout
        )
        ws = HomeAssistantWebSocketClient(
            base_url,
            token,
            verify_ssl=verify_ssl,
            command_timeout=self.ws_command_timeout,
            event_callback=on_event,
        )
        try:
            ws.connect()
            ws.subscribe_events("state_changed")
        except Exception:
            ws.close()
            rest.close()
            raise
        connection = HomeAssistantConnection(base_url=rest.base_url, rest=rest, ws=ws)
        with self._lock:
            self._connections[client_id] = connection
        self.socketio.emit("ha_status", connection.status(), to=client_id)
        return connection

    def get(self, client_id):
        with self._lock:
            return self._connections.get(client_id)

    def disconnect(self, client_id):
        with self._lock:
            connection = self._connections.pop(client_id, None)
        if connection:
            connection.close()
        self.socketio.emit("ha_status", {"connected": False}, to=client_id)

    def close_all(self):
        with self._lock:
            ids = list(self._connections)
        for client_id in ids:
            self.disconnect(client_id)

