# Change Specification: <short title>

Use this template for a non-trivial feature or behavior change. Keep it in the issue/task when the
work is short-lived, or copy it to `docs/sdd/changes/<date>-<slug>.md` when the decision should remain
with the repository.

## Status

- Owner: <name or agent>
- State: proposed | approved | in progress | complete
- Related requirements: <FR-* / NFR-* IDs>
- Last updated: YYYY-MM-DD

## Problem and outcome

Describe the user problem, why it matters, and the observable outcome. State non-goals so the scope
does not expand silently.

## Acceptance scenarios

1. **Given** <starting state>, **when** <action>, **then** <observable result>.
2. **Given** <error or edge state>, **when** <action>, **then** <safe failure>.

## Requirement impact

- Existing requirements preserved: <IDs>
- Existing requirements changed: <IDs and exact change>
- New requirements: <proposed IDs and wording>

## Design

- Owning components:
- Interface or data-flow changes:
- Security and privacy impact:
- Compatibility and migration:
- Alternatives considered:

Use `Not applicable` rather than leaving a section ambiguous.

## Tasks

- [ ] Update the requirement/design baseline if needed.
- [ ] Implement the smallest complete behavior change.
- [ ] Add focused success, error, and safety tests.
- [ ] Update relevant README, architecture, or SDK documentation.
- [ ] Run `ruff check .`.
- [ ] Run `pytest --cov=ha_workbench`.
- [ ] Perform required script, API, or browser smoke checks.

## Verification evidence

Record test commands, results, and any manual checks. Map each acceptance scenario to evidence and
note residual risks or intentionally deferred work.
