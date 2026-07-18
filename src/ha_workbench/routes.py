"""Page and JSON API routes."""

from __future__ import annotations

import secrets

import httpx
from flask import Blueprint, current_app, jsonify, render_template, request, session

from .catalog import get_catalog
from .ha_client import HomeAssistantError
from .widgets import widget_manifest

pages = Blueprint("pages", __name__)
api = Blueprint("api", __name__)


def _client_id():
    if "workbench_client_id" not in session:
        session["workbench_client_id"] = secrets.token_urlsafe(24)
        session.permanent = True
    return session["workbench_client_id"]


def _manager():
    return current_app.extensions["ha_connections"]


def _connection_or_error():
    connection = _manager().get(_client_id())
    if not connection:
        return None, (jsonify({"ok": False, "error": "Connect to Home Assistant first."}), 409)
    return connection, None


def _json_error(exc, status=400):
    return jsonify({"ok": False, "error": str(exc)}), status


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
    body = request.get_json(silent=True) or {}
    try:
        connection = _manager().connect(
            _client_id(),
            body.get("base_url"),
            body.get("token"),
            verify_ssl=bool(body.get("verify_ssl", True)),
        )
        return jsonify({"ok": True, **connection.status()})
    except (ValueError, HomeAssistantError, OSError) as exc:
        return _json_error(exc, 400)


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
def rest_request():
    connection, error = _connection_or_error()
    if error:
        return error
    body = request.get_json(silent=True) or {}
    method = str(body.get("method") or "GET").upper()
    if method != "GET" and body.get("confirm") is not True:
        return _json_error("Write and execute requests require confirm=true", 400)
    try:
        result = connection.rest.request(
            method,
            body.get("path"),
            json_body=body.get("body"),
            params=body.get("params"),
        )
        return jsonify(result), (200 if result["ok"] else 502)
    except (ValueError, HomeAssistantError, httpx.HTTPError) as exc:
        return _json_error(exc, 502)


@api.post("/ha/ws")
def ws_request():
    connection, error = _connection_or_error()
    if error:
        return error
    body = request.get_json(silent=True) or {}
    command = body.get("command") if isinstance(body.get("command"), dict) else {}
    if command.get("type") in {"call_service", "fire_event"} and body.get("confirm") is not True:
        return _json_error("Commands that can change state require confirm=true", 400)
    try:
        return jsonify({"ok": True, "response": connection.ws.command(command)})
    except (ValueError, HomeAssistantError) as exc:
        return _json_error(exc, 502)


@api.post("/ha/events/subscribe")
def subscribe_events():
    connection, error = _connection_or_error()
    if error:
        return error
    body = request.get_json(silent=True) or {}
    event_type = str(body.get("event_type") or "").strip() or None
    try:
        response = connection.ws.subscribe_events(event_type)
        return jsonify({"ok": True, "event_type": event_type, "response": response})
    except HomeAssistantError as exc:
        return _json_error(exc, 502)


@api.get("/ha/states")
def states():
    connection, error = _connection_or_error()
    if error:
        return error
    try:
        response = connection.ws.command({"type": "get_states"})
        return jsonify({"ok": True, "states": response.get("result", [])})
    except HomeAssistantError as exc:
        return _json_error(exc, 502)
