# Lane D-local-model

run_id=run-20260921-local-semantic-pilot-implementation
lane_id=D-local-model
task=Implement fail-closed local model boundary with offline validation and runtime-open revalidation.
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/D-local-model
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/D-local-model
branch=agent/run-20260921-local-semantic-pilot-implementation/D-local-model
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=aa5b9c5e03fbe947ee8a1ec1969e30d093c19d22
write_mode=CANDIDATE_WRITE
allowed_write_paths=experiments/persistent_local_index/local_model.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/D-local-model.md

## Preflight

Observed branch, worktree, and starting SHA match the assigned isolated lane. No pre-existing dirty state was observed.

## Evidence/read scope

- `docs/INDEX.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/plans/2026-09-12-gate0-implementation.md` (T06 local offline semantic boundary)
- `experiments/persistent_local_index/model_space.py` and existing embedding tests

## Implementation log

- Added `experiments/persistent_local_index/local_model.py` as a dependency-light boundary.
- `LocalModelSpec` requires an absolute canonical root, lower-case SHA-256 weights and processor digests, a 40-hex frozen revision, `cpu`/`mps`, and `offline_only=True`.
- `validate_local_model` verifies exact weights bytes, all approved processor assets, and an on-disk revision (`revision.txt`, `revision`, `model_revision`, or manifest revision key) before any loader call.
- `open_local_model` accepts an injected loader stub only and revalidates the complete identity after the loader returns; mutations fail with `MODEL_IDENTITY_CHANGED_DURING_OPEN`.
- No Torch/Transformers/model acquisition path is imported or executed by this module.

## Checks

- `python3 -m py_compile experiments/persistent_local_index/local_model.py` — PASS.
- A temporary all-asset synthetic fixture with a 40-hex revision and injected loader — PASS (identity and runtime returned).
- `git diff --check` — PASS.
- `python -m ...` could not run because `python` is not on PATH; no full project suite was claimed.

## Candidate files

- `experiments/persistent_local_index/local_model.py`
- This lane memo

Unresolved: integration with the separate embedding/session implementation is intentionally left to the main integrator; no model weights or real runtime were used.

candidate_head_sha=aa5b9c5e03fbe947ee8a1ec1969e30d093c19d22
memo_commit_sha=43905f6f79948e5ec1901262850e9de00591b378
verdict=COMPLETE: fail-closed local model identity boundary implemented and stub-verified.
