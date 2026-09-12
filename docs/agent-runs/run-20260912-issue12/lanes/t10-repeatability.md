# T10 repeatability and verifier lane

- Run/lane: `run-20260912-issue12/t10-repeatability`
- Base SHA: `91ab6074d39ba5ef0f195a2f5e6f1450e6fb6005`
- Head SHA: `6fe982a5b0972734d565a3f560e4dc2bef8b2ecc`
- Branch/worktree: `agent/run-20260912-issue12/t10`, `/private/tmp/issue12-t10`
- Model/reasoning: `gpt-5.6-luna`, medium
- Write scope: T10 repeatability, CLI, verifier, integration tests, replay fixture, this memo

## Implemented

- Added recursive identity-bearing replay projection and first-difference
  comparison. Host/runtime/RSS/timing/thermal observations are excluded;
  source/window/candidate/score/vector and failure/metric identity remains in
  the projection.
- Added the ordered T10 frozen-input digest over mode, source revisions,
  sampling, representation, ranking, metrics, and config digests.
- Added `python -m gate0.cli repeat` with exact required option set, duplicate
  option rejection, predecessor/run-directory/status binding, digest binding,
  and read-only replay behavior except append-only `repeat_comparisons` in the
  existing run manifest. Same terminal digest is idempotent.
- Extended `scripts/verify-gate0.py` with repeatability, comparison-closure,
  synthetic/no-egress/provider, security, and operational flag surfaces while
  retaining the exact 13-artifact/schema checks.

## TDD evidence

RED (expected collection failure before implementation):

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q
ImportError: cannot import name 'compare_replays' from 'gate0.repeat'
```

GREEN and regression:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q
6 passed

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
126 passed

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider
PASS: synthetic/no-network/security flags; artifact_count=13; foreign_keys=PASS; schemas=PASS
```

`git diff --check` passed before commit. No dependencies, network/provider/model
access, real media, or additional runtime artifacts were used.

## Handoff

Status: DONE. Commit `6fe982a5b0972734d565a3f560e4dc2bef8b2ecc` is scoped to the
assigned T10 paths. No blockers.

## Fix round 1

Addressed review blockers in commit `PENDING`:

- `repeat` now appends an immutable `AttemptRecord`, two legal lifecycle
  transitions, and an append-only comparison atomically through a same-directory
  fsync plus replace. Same-terminal replay remains idempotent.
- Only `REPORTED` predecessor runs are accepted. The manifest must carry a
  frozen-input provenance snapshot; top-level source/sampling/representation/
  ranking/metrics/config identities are checked against that snapshot before
  digest validation. Tampering exits 20.
- Verifier flags inspect checked-in fixture, launcher, source, tracked-file,
  and prohibited-directory evidence; they are no longer unconditional passes.

Fix-round verification:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q
8 passed

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
128 passed

python scripts/verify-gate0.py --repeatability --repeat-comparison-closure --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts --no-provider
all requested evidence flags PASS
```

## Fix round 2 (final bounded round)

Commit: `PENDING`.

- Frozen-input provenance is now mode-neutral at the manifest level and the
  canonical digest is mode-bound at comparison time. A single `REPORTED`
  manifest can therefore execute both `frozen-index` and `full-pipeline`
  repeats with distinct canonical digests while preserving the same source,
  sampling, representation, ranking, metrics, and config identities.
- Repeat comparison records are type-checked before attribute access; malformed
  records return exit 20 rather than raising an operational exception.
- Added tests for both modes, lifecycle/comparison append behavior, and malformed
  comparison records.

Verification:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q
10 passed

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
130 passed

git diff --check
passed
```
