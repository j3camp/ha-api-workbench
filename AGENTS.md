# Repository Instructions

These instructions apply to the entire repository and are intended for Codex and other coding
agents.

## Follow the SDD baseline

Before changing behavior, read [docs/sdd/README.md](docs/sdd/README.md),
[docs/sdd/requirements.md](docs/sdd/requirements.md), and
[docs/sdd/design.md](docs/sdd/design.md). Treat `FR-*` and `NFR-*` items as the current contract.
Also read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for runtime flows and
[docs/WIDGET_SDK.md](docs/WIDGET_SDK.md) when touching widgets or the playground bridge.

For a non-trivial change, use [docs/sdd/change-template.md](docs/sdd/change-template.md) to specify
acceptance scenarios, design impact, tasks, and verification before implementation. A small fix may
keep this material in the task description, but it must still identify affected requirements.

If an intentional change conflicts with the SDD baseline, update requirements, design,
implementation, tests, and relevant user documentation together. Do not silently let code and
specification diverge.

## Repository map

- `src/ha_workbench/`: Flask backend, Home Assistant clients, and browser assets
- `src/ha_workbench/static/widgets/`: ES module dashboard widgets
- `src/ha_workbench/templates/`: Jinja page templates
- `tests/`: pytest coverage for routes, clients, catalog, and write guards
- `docs/sdd/`: requirements, technical design, and change workflow
- `docs/ARCHITECTURE.md`: runtime boundaries and flows
- `docs/WIDGET_SDK.md`: widget and playground contracts
- `wsgi.py`: application entry point
- `start-local.bat`, `start-local.sh`: no-Docker local setup and startup

Follow the component ownership table in `docs/sdd/design.md`. Avoid moving behavior between modules
without a contract-level reason.

## Required safety invariants

- Never persist, log, render, or return a Home Assistant access token. It belongs only in the
  in-memory server connection object.
- Keep URL validation and the `/api` path allowlist in the backend client. Do not turn the app into
  an unrestricted proxy or enable upstream redirects.
- Preserve literal `confirm: true` server checks for REST writes and state-changing WebSocket
  commands. UI confirmation is an additional safeguard, never a replacement.
- Keep connections and Socket.IO messages scoped to the signed session's opaque client ID.
- Treat Home Assistant responses and user input as untrusted. Prefer `textContent` over interpolated
  HTML and do not expose credentials through the playground bridge.
- Keep the one-worker production model until connection ownership and Socket.IO fan-out are moved
  out of process.

## Implementation conventions

- Support Python 3.9 and follow the existing Ruff configuration and 100-character line length.
- Prefer the existing Flask blueprints, application factory, dataclasses, and small module-local
  helpers over new frameworks or broad abstractions.
- Keep public API errors in the `{"ok": false, "error": "message"}` shape.
- Register widgets in `widgets.py` and implement the matching ES module `mount(root, context)`.
- Clean up DOM listeners, timers, Socket.IO handlers, and charts when a widget is removed.
- Keep edits tightly scoped and preserve unrelated work in a dirty worktree.
- Do not edit or commit `.env`, `instance/`, `.venv/`, coverage output, or access tokens.

## Validation

Install development dependencies once:

```bash
python -m pip install -e ".[dev]"
```

Run before finishing:

```bash
ruff check .
pytest --cov=ha_workbench
```

Add focused tests for the affected requirement IDs. For startup changes, smoke-test the appropriate
local script and `GET /healthz`. For UI changes, exercise the changed page in a browser and verify
the dashboard at desktop and narrow viewports.

## Documentation ownership

- Product behavior or acceptance criteria: `docs/sdd/requirements.md`
- Component boundaries, interfaces, trust boundaries, or deployment: `docs/sdd/design.md`
- Detailed event and command flows: `docs/ARCHITECTURE.md`
- Widget or playground APIs: `docs/WIDGET_SDK.md`
- Installation and user workflow: `README.md`
