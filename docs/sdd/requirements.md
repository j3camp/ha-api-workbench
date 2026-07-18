# Product Requirements

## Document status

- Product: HA API Workbench
- Baseline: `0.1.0-alpha`
- Status: implemented
- Last reviewed: 2026-07-18

## Purpose

HA API Workbench is a standalone Flask application for exploring, testing, and visualizing
documented Home Assistant REST and WebSocket APIs. It gives a developer useful GUI tools without
installing a Home Assistant custom component or exposing the access token to browser-side tools.

## Users and outcomes

The primary user is a Home Assistant developer or advanced operator working locally. They need to:

- connect to one Home Assistant instance with a long-lived access token;
- inspect documented APIs, entity states, and live events;
- run templates and deliberately confirmed actions;
- compose a reusable dashboard from independent widgets;
- prototype widget code in a constrained preview;
- run the Workbench locally with or without Docker.

## Scope boundaries

The current release is single-user-oriented and stores connections only in server memory. It does
not provide hosted tenancy, accounts, roles, audit persistence, OAuth, token persistence, entity or
event history storage, Home Assistant Core integration, or a general-purpose network proxy.

## Functional requirements

### Application and discovery

- **FR-001**: The server MUST render the dashboard at `/`, API catalog at `/catalog`, and widget
  playground at `/playground`.
- **FR-002**: `GET /api/catalog` MUST return curated, documented REST and WebSocket examples with
  stable unique IDs and risk metadata.
- **FR-003**: `GET /api/widgets` MUST return the registered widget manifest and a valid default
  dashboard layout.
- **FR-004**: `GET /healthz` MUST return HTTP 200 with the service identity and healthy status
  without requiring a Home Assistant connection.

### Connection lifecycle

- **FR-010**: Connecting MUST require a Home Assistant base URL and access token, create REST and
  WebSocket clients, authenticate the WebSocket, and subscribe to `state_changed` before reporting
  success.
- **FR-011**: A base URL MUST use HTTP or HTTPS, include a network location, exclude embedded
  username/password credentials, and discard query strings and fragments.
- **FR-012**: Each signed Workbench browser session MUST own at most one active Home Assistant
  connection. Reconnecting MUST close and replace the previous connection.
- **FR-013**: Disconnecting MUST close and remove the caller's connection. Status MUST report either
  disconnected state or the base URL and Home Assistant version, never the token.
- **FR-014**: Home Assistant operations without a connection MUST return HTTP 409 with an actionable
  error.

### Guarded Home Assistant access

- **FR-020**: The REST client MUST accept only `GET`, `POST`, and `DELETE`, and only paths equal to
  `/api` or beginning with `/api/`. It MUST NOT follow redirects.
- **FR-021**: Every REST method other than `GET` MUST require the literal JSON boolean
  `confirm: true` at the server route.
- **FR-022**: REST results MUST contain success, status, content type, allowlisted response headers,
  and a parsed or bounded body. They MUST NOT expose authorization headers.
- **FR-023**: WebSocket `call_service` and `fire_event` commands MUST require the literal JSON
  boolean `confirm: true` at the server route.
- **FR-024**: WebSocket commands MUST receive server-assigned monotonic IDs, correlate pending
  results, and fail within the configured timeout.
- **FR-025**: Users MUST be able to subscribe to a named event type or all events. `state_changed`
  MUST be subscribed automatically after connecting.
- **FR-026**: Users MUST be able to retrieve entity states through the Home Assistant `get_states`
  WebSocket command.

### Realtime UI and extensibility

- **FR-030**: Home Assistant status and events MUST be delivered only to the Socket.IO room for the
  owning signed browser session.
- **FR-031**: The shared browser API MUST expose connection, state, guarded REST/WebSocket, and event
  subscription operations. It MUST publish `ha:status` and `ha:event` DOM events for widgets.
- **FR-032**: Dashboard layout MAY be stored in `localStorage`. Access tokens and Home Assistant
  response data MUST NOT be stored there.
- **FR-033**: Every dashboard widget MUST have one manifest entry and one ES module exporting
  `mount(root, context)`. Stateful widgets SHOULD return cleanup logic.
- **FR-034**: Playground code MUST run in an iframe using `sandbox="allow-scripts"`. Its message
  bridge MAY expose guarded API operations but MUST NOT expose the token or session cookie.

### Local operation

- **FR-040**: The application MUST run on Python 3.9 or newer.
- **FR-041**: `start-local.bat` and `start-local.sh` MUST support no-Docker setup and startup. They
  MUST create `.venv` when absent, install missing runtime dependencies, create `.env` from the
  example when absent, and support `--setup-only` and `--reinstall`.
- **FR-042**: The application entry point MUST load `.env` before application configuration is
  imported.

## Non-functional requirements

- **NFR-001 - Secret handling**: Real access tokens MUST remain only in an in-memory server
  connection. They MUST NOT be logged, serialized, persisted, rendered, or returned. Tests and
  documentation MUST use fake token values.
- **NFR-002 - Write safety**: Confirmation checks MUST remain server-side. New state-changing
  transports or command types MUST define a backend guard and regression test.
- **NFR-003 - Session isolation**: One session MUST NOT observe another session's connection,
  status, or Home Assistant events.
- **NFR-004 - Untrusted data**: Home Assistant data and user input MUST be treated as untrusted.
  Browser code SHOULD use `textContent` or safe DOM construction for dynamic values.
- **NFR-005 - Bounded operations**: Network calls MUST use configurable timeouts. Non-JSON or
  malformed JSON response bodies MUST be bounded to 1,000,000 characters.
- **NFR-006 - Compatibility**: CI MUST lint and test Python 3.9, 3.11, and 3.13.
- **NFR-007 - Deployment**: Production MUST use one application worker while connection ownership
  remains in process memory.
- **NFR-008 - Maintainability**: Changes SHOULD stay within the component that owns the behavior,
  and focused tests SHOULD be added at that layer.

## Acceptance baseline

| Requirement area | Acceptance evidence |
| --- | --- |
| Pages, health, disconnected behavior | `tests/test_pages.py` |
| Catalog and widget manifest | `tests/test_catalog.py` |
| URL/path restrictions and REST behavior | `tests/test_ha_client.py` |
| Server-side write confirmation | `tests/test_write_guards.py` |
| Local startup and `.env` loading | Script syntax/setup smoke test plus `GET /healthz` |
| Full compatibility gate | `ruff check .` and `pytest --cov=ha_workbench` in CI |

Connection concurrency, cross-session isolation, the playground bridge, and local startup currently
have limited automated coverage. Changes in those areas SHOULD add focused regression tests.
