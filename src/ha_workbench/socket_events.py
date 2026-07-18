"""Browser Socket.IO events."""

from __future__ import annotations

from flask import session
from flask_socketio import emit, join_room


def register_socket_events(socketio):
    @socketio.on("join_workbench")
    def join_workbench():
        client_id = session.get("workbench_client_id")
        if not client_id:
            emit("ha_status", {"connected": False, "error": "Open the dashboard first."})
            return
        join_room(client_id)
        emit("workbench_joined", {"ok": True})

