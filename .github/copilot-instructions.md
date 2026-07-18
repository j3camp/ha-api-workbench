# GitHub Copilot Repository Instructions

Follow the Spec-Driven Development workflow in [../docs/sdd/README.md](../docs/sdd/README.md). Use
[../docs/sdd/requirements.md](../docs/sdd/requirements.md) and
[../docs/sdd/design.md](../docs/sdd/design.md) as the authoritative behavior and design baseline.
Before implementing a change, identify the affected `FR-*` and `NFR-*` requirements. For non-trivial
work, fill in [../docs/sdd/change-template.md](../docs/sdd/change-template.md) before coding.

Read [../AGENTS.md](../AGENTS.md) for repository workflow, module ownership, safety invariants,
conventions, and validation commands.

## Project context

This is a Python 3.9+ Flask and Flask-SocketIO application that proxies documented Home Assistant
REST and WebSocket APIs. Backend code is under `src/ha_workbench`, browser code is plain JavaScript
under `src/ha_workbench/static`, and tests use pytest. Connections are in memory and production is
currently limited to one application worker.

## Suggestions and edits must preserve

- Access tokens stay only in server memory and are never logged, persisted, rendered, or returned.
- Home Assistant URLs accept only HTTP(S) without embedded credentials; REST proxy paths stay under
  `/api`, supported methods remain allowlisted, and upstream redirects remain disabled.
- Server routes require literal `confirm: true` for REST writes and state-changing WebSocket
  commands. Never rely only on a client-side warning.
- Connection state and Socket.IO delivery remain isolated by the signed session's opaque client ID.
- Home Assistant and user data are untrusted; prefer `textContent` or safe DOM construction.
- Playground code remains sandboxed and never receives the token or session cookie.
- Production remains at one worker while connections live in process memory.

Follow existing component ownership and patterns. Make the smallest coherent change, add focused
tests, and update affected SDD artifacts with the code. Before considering work complete, run
`ruff check .` and `pytest --cov=ha_workbench`.
