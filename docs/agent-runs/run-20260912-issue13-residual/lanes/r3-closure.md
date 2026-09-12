# R3A-CLOSURE lane memo

- Run/lane: `run-20260912-issue13-residual` / `r3-closure`
- Base: `b4c7b724bc88344bc1d326cf82c23022e2e926c4` (`CONTRACT_FREEZE_SHA`)
- Effective model/reasoning: `gpt-5.6-luna` / `medium`
- Exclusive paths: validator, verifier script, verifier tests, semantic-closure fixtures, this memo.
- Scope: candidate-root loading plus semantic foreign-key/manifest closure; no CLI, launcher, lifecycle, schema, config, or handoff changes.

## Implementation

`scripts/verify-gate0.py` now requires `--candidate-root` for semantic `--foreign-keys` and `--manifest-closure`, loads exactly the 13 result owners with typed JSON/JSONL/text parsing, and reports contract-invalid errors with exit 30. `validate_artifact_set()` now enforces complete envelope ownership, unique IDs and exact typed dependency references, sorted membership digests, tombstone non-searchability, target-slot uniqueness (while permitting duplicate frame IDs), representation pooling/order and sampling digest binding, and the four-protocol child-network sentinel join.

The checked-in candidate contains exactly the 13 approved synthetic result files, two target slots intentionally selecting the same frame, one tombstone not consumed by ranking, and static sentinel evidence. It does not claim host kernel enforcement; host runtime remains `NOT_OBSERVED`.

## TDD / verification evidence

- Intended RED: the pre-change verifier emitted `foreign_keys=PASS (structural gate)` without a candidate root and had no semantic candidate path.
- GREEN/static command: `PYTHONPATH=src python3 scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13 --manifest-closure --synthetic-only --candidate-root tests/gate0/fixtures/semantic-closure` -> `synthetic_only=PASS`, `artifact_count=13`, `foreign_keys=PASS`, `manifest_closure=PASS`, `schemas=PASS`.
- Regression/static: `PYTHONPATH=src python3 -m py_compile src/gate0/contracts/validator.py scripts/verify-gate0.py`; `git diff --check`.
- `pytest` could not run because this lane host has no pytest module (`python3: No module named pytest`); no package installation was attempted.

## Handoff

- Candidate head SHA: recorded after commit below.
- Changed paths: `src/gate0/contracts/validator.py`, `scripts/verify-gate0.py`, `tests/gate0/integration/test_verifier.py` (unchanged), `tests/gate0/integration/test_verifier_semantic_closure.py`, `tests/gate0/fixtures/semantic-closure/*` (13 files).
- Blockers/NOT_OBSERVED: local pytest environment unavailable; actual `/usr/bin/bwrap`/`/usr/bin/python3.11` host boundary remains NOT_OBSERVED by policy.
