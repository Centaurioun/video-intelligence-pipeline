# T09 lifecycle lane handoff

## Handoff identity

- Run/lane: `run-20260912-issue12` / `t09-lifecycle`
- Branch: `agent/run-20260912-issue12/t09`
- Base SHA: `df3b03d534ce6fc129c773a98455dd952aae2921`
- Head SHA: `ce11603c1249249d0bb9e2908c1e88b2c6bd3518`
- Effective model: `gpt-5.6-luna` / `medium` (verified by parent handoff)
- Write mode: candidate implementation, exclusive T09 surfaces

## Status

`HANDOFF_READY`

## Implemented

- `src/gate0/failure.py`: immutable attempt records, failure/invalidation events, sorted closed membership digests, target conservation, source-preservation guard, five retention classes, idempotent rollback state machine, and privacy-preserving tombstones.
- `src/gate0/repeat.py`: deterministic length-prefixed joined-byte idempotency key and one unchanged transient-I/O retry predicate.
- `src/gate0/stages/lifecycle.py`: fail-closed `PLANNED -> RUNNING -> terminal` transition controller with typed transition records.
- T09 unit tests and lifecycle golden fixture.

## TDD evidence

1. RED observed with the exact required command: test collection failed because `gate0.failure` was absent (`ModuleNotFoundError`), proving the new behavior was not already present.
2. GREEN: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_failure_retention.py tests/gate0/unit/test_rollback.py -q` → `5 passed`.
3. REFACTOR/regression: full `tests/gate0` suite with the same interpreter → `115 passed`; `git diff --check` passed; `compileall` passed before commit.

## Verification notes

- Source bytes are never accepted as mutable lifecycle state; `preserve_source` rejects changed bytes.
- Invalidation membership is sorted, unique, LF-joined, and SHA-256 digested.
- Cleanup failure remains `CLEANUP_PENDING`; cleanup succeeds to `CLEANED` for rebuildable artifacts or `TOMBSTONED` otherwise.
- Tombstones reject raw media and locators and serialize no searchable/raw payload fields.
- The verifier command was not run in this lane because its T09 flags are integrated/owned by the main branch's verifier workflow; parent should run it after canonical integration.

## Changed paths

`src/gate0/failure.py`, `src/gate0/repeat.py`, `src/gate0/stages/__init__.py`, `src/gate0/stages/lifecycle.py`, `tests/gate0/unit/test_failure_retention.py`, `tests/gate0/unit/test_rollback.py`, `tests/gate0/fixtures/golden/lifecycle.json`

## Commit

`ce11603c1249249d0bb9e2908c1e88b2c6bd3518` — `gate0: seal lifecycle and rollback semantics`

## Blockers

None for the scoped synthetic unit behavior. Runtime/model/archive/no-egress enforcement remains outside this lane and `NOT_OBSERVED` by repository boundary.

## Fix round 1

- RED: focused collection failed because `rollback_event` and the new lifecycle assertions were not implemented.
- GREEN: focused suite `6 passed`.
- Regression: full `tests/gate0` suite `116 passed`; `git diff --check` passed.
- Review fixes: retry IDs now include `retry_of` while preserving idempotency; `StageLifecycle` rejects duplicate terminal transitions and duplicate IDs; invalidation/rollback events carry trigger, actor, quarantine destination, errors, membership digest, and idempotency key; tombstones carry schema/provenance/policy-permitted fields and reject unauthorized locators/raw media.
- Fix commit: `1e0c8150ded5408bf60f9501a6f8508e11d595a2` — `gate0: close T09 lifecycle review gaps`.

## Fix round 2 (final bounded round)

- RED: new focused assertions failed for illegal rollback transitions and unsafe provenance input.
- GREEN: focused suite `10 passed`.
- Regression: full `tests/gate0` suite `120 passed`; `git diff --check` passed.
- Review fixes: rollback events now accept only the four exact adjacent state transitions; all other pairs fail with `illegal rollback transition`. Added strict provenance sanitizer accepting only declared reference/digest/parent-reference fields, rejecting paths, query/credential-like strings, and undeclared fields; tombstone locator/raw-media policy gates remain enforced.
- Fix commit: `8cb2a4e13fe7a49bc49e0e9477ebc3f371013c3b` — `gate0: enforce T09 rollback and provenance gates`.
