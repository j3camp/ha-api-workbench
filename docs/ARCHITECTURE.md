# Architecture

## Boundaries

HA API Workbench is an external application. It does not import Home Assistant Core and does not install code into a Home Assistant instance.

```text
Browser
  ├─ Flask pages and JSON API
  ├─ Socket.IO event channel
  └─ sandboxed widget iframe
          │
          ▼
Per-session ConnectionManager
  ├─ HomeAssistantRestClient ──────► /api/*
  └─ HomeAssistantWebSocketClient ─► /api/websocket
```

## Backend modules

- `ha_client.py`: URL validation, authenticated REST requests, WebSocket authentication, command correlation, and event reader thread.
- `connections.py`: owns one HA connection per Workbench browser session. Tokens remain inside these objects.
- `catalog.py`: curated public Home Assistant API examples and risk metadata.
- `widgets.py`: server-side widget manifest and default dashboard layout.
- `routes.py`: HTML routes plus the guarded API proxy.
- `socket_events.py`: joins the browser to its private Socket.IO room.

## Event flow

1. `POST /api/session/connect` creates REST and WebSocket clients.
2. The WebSocket client authenticates and subscribes to `state_changed`.
3. Its reader thread emits incoming HA messages only to the matching browser room.
4. Browser widgets consume the DOM-level `ha:event` custom event.
5. Additional event subscriptions can be requested explicitly.

## Command flow

1. A widget sends a command to the Flask API.
2. The route verifies connection scope and write confirmation.
3. The HA WebSocket client assigns a monotonic command ID.
4. The reader thread correlates the HA `result` message with the waiting request.
5. The result, including Home Assistant context information, is returned to the widget.

## Scaling notes

The alpha release uses an in-memory connection registry and therefore runs one Gunicorn worker. A multi-user hosted edition should introduce:

- OAuth/IndieAuth and encrypted refresh-token storage
- Redis for Socket.IO fan-out and connection ownership
- a dedicated async HA connection service
- user/workspace authorization and audit persistence
- outbound destination allowlists and rate limits

