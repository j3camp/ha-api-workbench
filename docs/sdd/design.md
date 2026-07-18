# Technical Design

## System context

HA API Workbench is external to Home Assistant. The browser talks only to the Flask application;
the Flask process owns authenticated REST and WebSocket clients.

```text
Browser
  |-- Flask pages and JSON API
  |-- Socket.IO channel in a private session room
  `-- sandboxed playground iframe
                 |
                 v
       ConnectionManager (in memory)
          |-- HomeAssistantRestClient ------> Home Assistant /api/*
          `-- HomeAssistantWebSocketClient -> Home Assistant /api/websocket
```

## Component ownership

| Component | Responsibility |
| --- | --- |
| `src/ha_workbench/__init__.py` | Application factory, Socket.IO setup, connection manager lifetime |
| `config.py` | Environment-backed Flask and client configuration |
| `ha_client.py` | URL validation, REST transport, WebSocket authentication and correlation |
| `connections.py` | Per-session connection ownership and targeted status/event delivery |
| `routes.py` | Page/API contracts, connection checks, and server-side write guards |
| `socket_events.py` | Signed-session Socket.IO room membership |
| `catalog.py` | Curated public Home Assistant API examples and risk metadata |
| `widgets.py` | Widget definitions and default dashboard layout |
| `static/js/app.js` | Shared browser API and DOM event bridge |
| `static/js/dashboard.js` | Widget lifecycle and layout persistence |
| `static/js/playground.js` | Sandboxed preview and `postMessage` bridge |
| `static/widgets/` | Independently mounted dashboard tools |

Keep validation and credentials in backend-owned components. UI controls may explain or duplicate a
guard for usability, but they do not own authorization or write safety.

## Connection and event flow

1. Rendering an application page creates an opaque `workbench_client_id` in the signed Flask
   session if needed.
2. `POST /api/session/connect` validates inputs and replaces any existing connection for that ID.
3. The WebSocket client authenticates and subscribes to `state_changed`.
4. The browser emits `join_workbench` and joins only the Socket.IO room matching its session ID.
5. The Home Assistant reader thread sends events to that room as `ha_event`.
6. Browser code republishes status and events as `ha:status` and `ha:event` DOM custom events.
7. Disconnect or process shutdown closes REST and WebSocket resources and releases pending callers.

## Command flow and concurrency

The WebSocket client owns a monotonic command ID. Each caller receives a bounded queue registered in
`_pending`. Sending is serialized with `_send_lock`; the reader thread correlates `result` and `pong`
messages by ID. A timeout or connection close fails the pending request. Uncorrelated messages flow
to the session event callback.

The connection registry uses a re-entrant lock. It is process-local, so Gunicorn uses exactly one
worker with threaded request handling. Moving to multiple workers requires external connection
ownership and Socket.IO fan-out, such as a dedicated service plus Redis.

## Trust boundaries

### Secrets

The token enters once in the connect request and is copied into REST and WebSocket client objects.
No status, proxy response, Socket.IO event, browser storage, HTML, log, or persisted file may contain
it. `.env` is ignored by Git and is for service configuration, not Home Assistant access tokens.

### Outbound destinations

Base URLs allow only HTTP(S), reject embedded credentials, and drop query/fragment data. REST calls
accept only `/api` paths and do not follow redirects. These checks prevent user payloads from
turning the REST endpoint into an arbitrary URL proxy. A hosted edition should additionally enforce
a destination allowlist and stronger SSRF controls.

### Writes

`routes.py` requires the literal boolean `confirm: true` for non-GET REST requests and the supported
state-changing WebSocket commands `call_service` and `fire_event`. This check stays at the server
boundary even when the UI also displays a confirmation control.

### Browser and playground

Home Assistant responses are untrusted display data. Dynamic values should use `textContent`. The
playground iframe has `sandbox="allow-scripts"`, communicates through request IDs over
`postMessage`, and receives only the result of the same guarded browser API used by widgets.

## HTTP contracts

| Method and path | HA connection | Confirmation | Result |
| --- | --- | --- | --- |
| `GET /healthz` | No | No | Service health JSON |
| `GET /api/catalog` | No | No | Catalog JSON |
| `GET /api/widgets` | No | No | Widget manifest JSON |
| `POST /api/session/connect` | No | No | Connection status |
| `POST /api/session/disconnect` | No | No | Disconnected status |
| `GET /api/session/status` | No | No | Session connection status |
| `POST /api/ha/rest` | Yes | All non-GET | Wrapped HA response |
| `POST /api/ha/ws` | Yes | `call_service`, `fire_event` | Wrapped HA response |
| `POST /api/ha/events/subscribe` | Yes | No | Subscription response |
| `GET /api/ha/states` | Yes | No | Entity state array |

Errors use `{"ok": false, "error": "message"}`. Input and validation failures normally return
400, disconnected access returns 409, and upstream failures return 502.

## Socket.IO contracts

| Event | Direction | Purpose |
| --- | --- | --- |
| `join_workbench` | Browser to server | Join the signed session's room |
| `workbench_joined` | Server to browser | Acknowledge room membership |
| `ha_status` | Server to browser | Deliver connection status |
| `ha_event` | Server to browser | Deliver HA events and connection errors |

## Configuration and runtime

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLASK_SECRET_KEY` | `dev-only-change-me` | Session signing; change before exposure |
| `HA_WORKBENCH_HOST` | `0.0.0.0` | Bind host |
| `HA_WORKBENCH_PORT` | `8080` | Bind port |
| `HA_WORKBENCH_INSTANCE_PATH` | `instance` | Flask instance directory |
| `HA_REQUEST_TIMEOUT` | `15` | REST timeout in seconds |
| `HA_WS_COMMAND_TIMEOUT` | `15` | WebSocket timeout in seconds |
| `HA_VERIFY_SSL` | `true` | Flask config value; connection requests currently choose TLS verification |
| `SESSION_COOKIE_SECURE` | `false` | Require HTTPS for the Flask session cookie |

Local execution uses `start-local.bat` or `start-local.sh`, which bootstrap `.venv` and `.env`.
Container execution uses one Gunicorn `gthread` worker with eight threads. Both modes instantiate the
same `wsgi:app` and preserve the same security boundaries.

## Design change rules

- Update [requirements.md](requirements.md) when a contract or constraint changes.
- Update this document for component, interface, data-flow, trust-boundary, or deployment changes.
- Update [../ARCHITECTURE.md](../ARCHITECTURE.md) for detailed runtime flow changes.
- Update [../WIDGET_SDK.md](../WIDGET_SDK.md) for widget or playground API changes.
- Add focused tests at the component that owns the changed behavior, then run the full validation
  gate defined in [README.md](README.md).
