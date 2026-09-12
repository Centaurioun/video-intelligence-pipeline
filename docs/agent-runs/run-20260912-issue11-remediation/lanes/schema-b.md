# Schema-B remediation lane

## Handoff

- Run/lane: `run-20260912-issue11-remediation` / `schema-b`
- Branch: `agent/run-20260912-issue11-remediation/schema-b`
- Base: `c4aa220ba1b56e976771059d725f7ffedc963410`
- Effective model: VERIFIED `gpt-5.6-luna` / `medium`
- Write set: the four assigned Gate-0 JSON Schemas and this memo only

## Implementation

Added closed JSON Schema Draft 2020-12 definitions for `query`, `gold_event`,
`window_judgment`, and `sample_target` record envelopes. Each schema closes
the record and payload objects, fixes record type/version literals, validates
opaque IDs and lowercase SHA-256 digests, and declares required fields,
omission-only optional fields, enum domains, non-negative integer constraints,
typed rational/PTS objects, and the `normalized_pts`/`mapping_ref`
conditional. Gold assertions include the canonical typed interval envelope;
judgments remain post-ranking/blinded records.

## Verification / TDD evidence

- RED attempt: `python -m pytest tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_schemas.py -q` could not start because `python` is not installed in this lane.
- Follow-up attempt: `python3 -m pytest -q tests/gate0` could not start because the lane Python 3.14 environment has no `pytest` module (`No module named pytest`). This is recorded as an exact-environment/TDD tooling blocker; no test pass is claimed.
- GREEN-adjacent static check: `python3` successfully parsed all five schemas in `schemas/gate0`; `git diff --check` passed.

## Scope / blockers

No shared registry, types, validator, tests, or verifier files were changed.
Runtime JSON Schema validation and the authoritative RED→GREEN→REFACTOR
sequence remain `NOT_OBSERVED` pending the repository's locked Python 3.11.9
and pytest 8.3.3 environment.
