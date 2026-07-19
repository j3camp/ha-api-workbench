# Change Specification: Clean API route contracts with BDD

## Status

- Owner: Codex
- State: complete
- Related requirements: FR-014, FR-020, FR-021, FR-022, FR-023, NFR-002, NFR-008
- Last updated: 2026-07-19

## Problem and outcome

API routes repeat connection lookup, error conversion, request-body handling, and confirmation
checks. The duplication makes it easy for similar endpoints to return different status codes. In
particular, caller validation errors raised by the Home Assistant clients are currently reported as
upstream failures.

The outcome is a small route orchestration layer with one connection decorator, one JSON-object
parser, and centralized exception-to-HTTP mappings. Scenario-focused tests describe the observable
contracts before and after the refactor.

Non-goals are changing endpoint URLs or response schemas, moving URL/path validation out of the
backend client, changing connection ownership, changing token handling, adding transports, or
changing the one-worker deployment model.

## Acceptance scenarios

1. **Given** a JSON array or scalar payload, **when** it is sent to an endpoint that expects an
   object, **then** the API returns HTTP 400 using the public error envelope.
2. **Given** an invalid REST path or WebSocket command, **when** backend validation rejects it,
   **then** the API returns HTTP 400 rather than classifying it as an upstream outage.
3. **Given** a Home Assistant or HTTP transport failure, **when** an operation fails upstream,
   **then** the API returns HTTP 502 using the public error envelope.
4. **Given** a REST write or state-changing WebSocket command, **when** `confirm` is anything other
   than the literal JSON boolean `true`, **then** the API rejects the operation without calling Home
   Assistant.
5. **Given** an established session connection, **when** status, REST, WebSocket, subscription, or
   state operations succeed, **then** their existing success response contracts remain unchanged.

## Requirement impact

- Existing requirements preserved: FR-014, FR-020, FR-021, FR-022, FR-023, NFR-002, NFR-008
- Existing requirements changed: None
- New requirements: None

## Design

- Owning components: `routes.py`, route-level tests, and `README.md`
- Interface or data-flow changes: Route-local helpers centralize object-body parsing, connection
  injection, and error mapping. Public endpoints and response shapes do not change.
- Security and privacy impact: Literal confirmation remains at the server route. URL and path
  validation remains in `ha_client.py`; no token is added to a response or log.
- Compatibility and migration: No migration. Python 3.9 syntax remains supported.
- Alternatives considered: Splitting routes into service classes was rejected because the current
  application is small and repository conventions prefer small module-local helpers.

## Tasks

- [x] Update the requirement/design baseline if needed (no baseline wording change required).
- [x] Implement the smallest complete behavior change.
- [x] Add focused success, error, and safety tests.
- [x] Update relevant README, architecture, or SDK documentation (README diagrams and BDD workflow
  updated; architecture and SDK boundaries do not change).
- [x] Run `ruff check .`.
- [x] Run `pytest --cov=ha_workbench`.
- [x] Perform required script, API, or browser smoke checks (not applicable to backend-only routes;
  Flask test clients cover the changed endpoints).

## Verification evidence

- Scenario 1: `tests/test_api_routes.py` covers arrays, scalars, and strings; all return the stable
  HTTP 400 error envelope.
- Scenario 2: route tests cover REST and WebSocket `ValueError` mapping to HTTP 400.
- Scenario 3: route tests cover `HomeAssistantError`, `httpx.ConnectError`, and `OSError` mapping to
  HTTP 502.
- Scenario 4: `tests/test_write_guards.py` covers missing, false, string, and numeric confirmation
  values plus literal-true success paths.
- Scenario 5: route tests cover connect, disconnect, status, REST, WebSocket, subscription, and state
  success responses, including an assertion that the token is absent from the connect response.
- `ruff check .`: passed.
- `pytest --cov=ha_workbench`: 44 passed; total coverage 64%, route coverage 97%.
- `git diff --check`: passed.

Residual risk: WebSocket reader concurrency and browser widget lifecycle remain intentionally
deferred to issues #6/#9 and #7/#10 under epic #4.
