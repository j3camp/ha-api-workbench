"""HA API Workbench application factory."""

from __future__ import annotations

import atexit
import os

from flask import Flask
from flask_socketio import SocketIO

from .config import Config
from .connections import ConnectionManager

socketio = SocketIO(async_mode="threading", cors_allowed_origins=None)


def create_app(test_config=None):
    instance_path = os.path.abspath(os.getenv("HA_WORKBENCH_INSTANCE_PATH", "instance"))
    app = Flask(__name__, instance_relative_config=True, instance_path=instance_path)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    socketio.init_app(app)

    manager = ConnectionManager(
        socketio=socketio,
        request_timeout=app.config["HA_REQUEST_TIMEOUT"],
        ws_command_timeout=app.config["HA_WS_COMMAND_TIMEOUT"],
    )
    app.extensions["ha_connections"] = manager

    from .routes import api, pages
    from .socket_events import register_socket_events

    app.register_blueprint(pages)
    app.register_blueprint(api, url_prefix="/api")
    register_socket_events(socketio)
    if not app.config.get("TESTING"):
        atexit.register(manager.close_all)
    return app


__all__ = ["create_app", "socketio"]
