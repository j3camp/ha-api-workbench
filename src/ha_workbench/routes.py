"""Page and JSON API routes."""

from __future__ import annotations

import secrets
from functools import wraps

import httpx
from flask import Blueprint, current_app, jsonify, render_template, request, session

from .catalog import get_catalog
from .ha_client import HomeAssistantError
from .widgets import widget_manifest

pages = Blueprint("pages", __name__)
api = Blueprint("api", __name__)

STATE_CHANGING_WS_COMMANDS = frozenset({"call_service", "fire_event"})


def _client_id():
    if "workbench_client_id" not in session:
        session["workbench_client_id"] = secrets.token_urlsafe(24)
        session.permanent = True
    return session["workbench_client_id"]


def _manager():
    return current_app.extensions["ha_connections"]


def _json_error(message, status):
    return jsonify({"ok": False, "error": str(message)}), status


def _json_object():
    body = request.get_json(silent=True)
    if body is None:
        return {}
    if not isinstance(body, dict):
        raise ValueError("JSON request body must be an object")
    return body


def _with_connection(view):
    @wraps(view)
    def connected_view(*args, **kwargs):
        connection = _manager().get(_client_id())
        if connection is None:
            return _json_error("Connect to Home Assistant first.", 409)
        return view(connection, *args, **kwargs)

    return connected_view


def _require_confirmation(body, required, message):
    if required and body.get("confirm") is not True:
        raise ValueError(message)


@api.errorhandler(ValueError)
def _handle_validation_error(exc):
    return _json_error(exc, 400)


@api.errorhandler(HomeAssistantError)
@api.errorhandler(httpx.HTTPError)
@api.errorhandler(OSError)
def _handle_upstream_error(exc):
    return _json_error(exc, 502)


@pages.get("/")
def dashboard():
    _client_id()
    return render_template("dashboard.html")


@pages.get("/catalog")
def catalog_page():
    _client_id()
    return render_template("catalog.html")


@pages.get("/playground")
def playground():
    _client_id()
    return render_template("playground.html")


@pages.get("/healthz")
def healthz():
    return jsonify({"status": "ok", "service": "ha-api-workbench"})


@api.get("/catalog")
def catalog():
    return jsonify(get_catalog())


@api.get("/widgets")
def widgets():
    return jsonify(widget_manifest())


@api.post("/session/connect")
def connect():
    body = _json_object()
    connection = _manager().connect(
        _client_id(),
        body.get("base_url"),
        body.get("token"),
        verify_ssl=bool(body.get("verify_ssl", True)),
    )
    return jsonify({"ok": True, **connection.status()})


@api.post("/session/disconnect")
def disconnect():
    _manager().disconnect(_client_id())
    return jsonify({"ok": True, "connected": False})


@api.get("/session/status")
def status():
    connection = _manager().get(_client_id())
    if not connection:
        return jsonify({"ok": True, "connected": False})
    return jsonify({"ok": True, **connection.status()})


@api.post("/ha/rest")
@_with_connection
def rest_request(connection):
    body = _json_object()
    method = str(body.get("method") or "GET").upper()
    _require_confirmation(
        body,
        required=method != "GET",
        message="Write and execute requests require confirm=true",
    )
    result = connection.rest.request(
        method,
        body.get("path"),
        json_body=body.get("body"),
        params=body.get("params"),
    )
    return jsonify(result), (200 if result["ok"] else 502)


@api.post("/ha/ws")
@_with_connection
def ws_request(connection):
    body = _json_object()
    command = body.get("command")
    if not isinstance(command, dict):
        raise ValueError("WebSocket command must be an object")
    _require_confirmation(
        body,
        required=command.get("type") in STATE_CHANGING_WS_COMMANDS,
        message="Commands that can change state require confirm=true",
    )
    return jsonify({"ok": True, "response": connection.ws.command(command)})


@api.post("/ha/events/subscribe")
@_with_connection
def subscribe_events(connection):
    body = _json_object()
    event_type = str(body.get("event_type") or "").strip() or None
    response = connection.ws.subscribe_events(event_type)
    return jsonify({"ok": True, "event_type": event_type, "response": response})


@api.get("/ha/states")
@_with_connection
def states(connection):
    response = connection.ws.command({"type": "get_states"})
    return jsonify({"ok": True, "states": response.get("result", [])})
