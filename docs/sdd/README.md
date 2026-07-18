# Spec-Driven Development

This directory is the source of truth for product behavior and technical constraints. GitHub
Copilot, Codex, maintainers, and contributors should use these artifacts before changing code.

## Baseline artifacts

| Artifact | Purpose | Update when |
| --- | --- | --- |
| [requirements.md](requirements.md) | Product scope, functional requirements, quality attributes, acceptance criteria | User-visible behavior or constraints change |
| [design.md](design.md) | Architecture, trust boundaries, interfaces, component ownership, deployment model | Implementation contracts or system structure change |
| [change-template.md](change-template.md) | A lightweight spec, plan, and task checklist for one change | Starting a non-trivial feature or behavior change |

Supporting contracts live in [../ARCHITECTURE.md](../ARCHITECTURE.md) and
[../WIDGET_SDK.md](../WIDGET_SDK.md).

## Workflow

1. **Specify**: describe the problem and acceptance scenarios. Identify affected `FR-*` and
   `NFR-*` requirements; add or revise requirements when the baseline does not cover the change.
2. **Design**: record interface, data-flow, security, compatibility, and migration decisions before
   implementation when the change crosses a component boundary.
3. **Plan**: split work into small, ordered tasks with explicit validation. Use
   [change-template.md](change-template.md) for non-trivial work.
4. **Implement**: follow the owning module and preserve all unaffected requirements.
5. **Verify**: map tests and manual checks back to acceptance scenarios, then run the full quality
   gate.
6. **Synchronize**: update requirements, design, architecture, SDK, and user documentation in the
   same change as the code.

Tiny fixes may keep the specification in the issue or task description, but they still must obey
the baseline requirements and validation gate.

## Requirement language and IDs

- **MUST** is mandatory behavior.
- **SHOULD** is expected unless a documented tradeoff justifies otherwise.
- **MAY** is optional behavior.
- `FR-*` identifies functional requirements.
- `NFR-*` identifies quality, security, and operational requirements.

Requirement IDs are stable. Do not reuse a retired ID for a different behavior.

## Definition of done

A change is complete when:

- its acceptance scenarios pass;
- affected safety and compatibility requirements remain satisfied;
- focused regression tests cover changed backend behavior;
- `ruff check .` and `pytest --cov=ha_workbench` pass;
- relevant SDD and user-facing documentation is synchronized;
- no token, `.env`, instance data, or generated development output is committed.
