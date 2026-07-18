"""Home Assistant REST and WebSocket clients."""

from __future__ import annotations

import json
import queue
import ssl
import threading
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlparse, urlunparse

import httpx
import websocket


class HomeAssistantError(RuntimeError):
    """Raised when a Home Assistant request cannot be completed."""


def normalize_base_url(value: str) -> str:
    raw = str(value or "").strip().rstrip("/")
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Home Assistant URL must start with http:// or https://")
    if parsed.username or parsed.password:
        raise ValueError("Credentials must not be embedded in the Home Assistant URL")
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", "", ""))


def websocket_url(base_url: str) -> str:
    parsed = urlparse(normalize_base_url(base_url))
    scheme = "wss" if parsed.scheme == "https" else "ws"
    path = f"{parsed.path.rstrip('/')}/api/websocket"
    return urlunparse((scheme, parsed.netloc, path, "", "", ""))


class HomeAssistantRestClient:
    def __init__(self, base_url, token, verify_ssl=True, timeout=15, transport=None):
        self.base_url = normalize_base_url(base_url)
        self.token = str(token or "").strip()
        if not self.token:
            raise ValueError("A Home Assistant access token is required")
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"},
            verify=verify_ssl,
            timeout=timeout,
            transport=transport,
            follow_redirects=False,
        )

    def close(self):
        self.client.close()

    def request(self, method, path, json_body=None, params=None):
        method = str(method or "GET").upper()
        if method not in {"GET", "POST", "DELETE"}:
            raise ValueError("Only GET, POST, and DELETE are supported")
        path = str(path or "").strip()
        if not (path == "/api" or path.startswith("/api/")):
            raise ValueError("Only Home Assistant /api paths are allowed")

        response = self.client.request(method, path, json=json_body, params=params)
        content_type = response.headers.get("content-type", "")
        if "json" in content_type:
            try:
                body: Any = response.json()
            except ValueError:
                body = response.text[:1_000_000]
        else:
            body = response.text[:1_000_000]
        return {
            "ok": response.is_success,
            "status": response.status_code,
            "content_type": content_type,
            "headers": {
                key: value
                for key, value in response.headers.items()
                if key.lower() in {"content-type", "content-length", "location"}
            },
            "body": body,
        }


class HomeAssistantWebSocketClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        verify_ssl: bool = True,
        command_timeout: float = 15,
        event_callback: Callable[[dict[str, Any]], None] | None = None,
    ):
        self.base_url = normalize_base_url(base_url)
        self.token = str(token or "").strip()
        self.verify_ssl = verify_ssl
        self.command_timeout = command_timeout
        self.event_callback = event_callback
        self._ws = None
        self._reader = None
        self._send_lock = threading.Lock()
        self._pending: dict[int, queue.Queue] = {}
        self._pending_lock = threading.Lock()
        self._next_id = 1
        self._connected = threading.Event()
        self._closed = threading.Event()
        self.server_version = None

    @property
    def connected(self):
        return self._connected.is_set() and not self._closed.is_set()

    def connect(self):
        if self.connected:
            return
        sslopt = {"cert_reqs": ssl.CERT_REQUIRED if self.verify_ssl else ssl.CERT_NONE}
        self._ws = websocket.create_connection(
            websocket_url(self.base_url), timeout=self.command_timeout, sslopt=sslopt
        )
        hello = self._receive_json()
        if hello.get("type") != "auth_required":
            self.close()
            raise HomeAssistantError("Unexpected WebSocket authentication handshake")
        self._ws.send(json.dumps({"type": "auth", "access_token": self.token}))
        auth = self._receive_json()
        if auth.get("type") != "auth_ok":
            self.close()
            message = auth.get("message") or "Home Assistant authentication failed"
            raise HomeAssistantError(str(message))
        self.server_version = auth.get("ha_version")
        self._closed.clear()
        self._connected.set()
        self._reader = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader.start()

    def _receive_json(self):
        raw = self._ws.recv()
        if not raw:
            raise HomeAssistantError("Home Assistant closed the WebSocket connection")
        return json.loads(raw)

    def _reader_loop(self):
        try:
            while not self._closed.is_set():
                message = self._receive_json()
                message_id = message.get("id")
                delivered = False
                if message_id is not None:
                    with self._pending_lock:
                        waiter = self._pending.get(message_id)
                    if waiter is not None and message.get("type") in {"result", "pong"}:
                        waiter.put(message)
                        delivered = True
                if not delivered and self.event_callback:
                    self.event_callback(message)
        except Exception as exc:  # network shutdown path
            if not self._closed.is_set() and self.event_callback:
                self.event_callback({"type": "workbench_connection_error", "message": str(exc)})
        finally:
            self._connected.clear()
            self._fail_pending("WebSocket connection closed")

    def _fail_pending(self, message):
        with self._pending_lock:
            pending = list(self._pending.values())
            self._pending.clear()
        for waiter in pending:
            waiter.put({"type": "result", "success": False, "error": {"message": message}})

    def command(self, payload):
        if not self.connected:
            raise HomeAssistantError("Home Assistant WebSocket is not connected")
        command = dict(payload or {})
        if not command.get("type"):
            raise ValueError("WebSocket command requires a type")
        with self._pending_lock:
            command_id = self._next_id
            self._next_id += 1
            waiter: queue.Queue = queue.Queue(maxsize=1)
            self._pending[command_id] = waiter
        command["id"] = command_id
        try:
            with self._send_lock:
                self._ws.send(json.dumps(command))
            try:
                response = waiter.get(timeout=self.command_timeout)
            except queue.Empty as exc:
                raise HomeAssistantError("Home Assistant WebSocket command timed out") from exc
            if response.get("type") == "result" and not response.get("success", False):
                error = response.get("error") or {}
                raise HomeAssistantError(str(error.get("message") or "WebSocket command failed"))
            return response
        finally:
            with self._pending_lock:
                self._pending.pop(command_id, None)

    def subscribe_events(self, event_type=None):
        payload = {"type": "subscribe_events"}
        if event_type:
            payload["event_type"] = event_type
        return self.command(payload)

    def close(self):
        self._closed.set()
        self._connected.clear()
        if self._ws is not None:
            try:
                self._ws.close()
            except Exception:
                pass
        self._fail_pending("WebSocket connection closed")


@dataclass
class HomeAssistantConnection:
    base_url: str
    rest: HomeAssistantRestClient
    ws: HomeAssistantWebSocketClient

    def status(self):
        return {
            "connected": self.ws.connected,
            "base_url": self.base_url,
            "ha_version": self.ws.server_version,
        }

    def close(self):
        self.ws.close()
        self.rest.close()
