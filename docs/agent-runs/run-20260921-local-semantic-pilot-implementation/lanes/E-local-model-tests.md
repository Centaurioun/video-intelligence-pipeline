# Lane E — local model contract tests

## Identity and preflight

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=E-local-model-tests
task=RED-first fail-closed local model contract tests
model=VERIFIED EFFECTIVE gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/E-local-model-tests
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/E-local-model-tests
branch=agent/run-20260921-local-semantic-pilot-implementation/E-local-model-tests
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=CANDIDATE_WRITE
allowed_write_paths=experiments/persistent_local_index/tests/test_local_model.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/E-local-model-tests.md
```

Preflight was clean: non-main isolated branch, expected base SHA, and no
pre-existing tracked or untracked changes.

## Scope and evidence

Added `test_local_model.py` as a RED-first executable contract for the future
local model loader seam. The tests cover absolute-root enforcement, weights
digest and frozen-revision checks before runtime delegation, required processor
asset presence and digest exposure, mutation revalidation, explicit device
selection with no MPS-to-CPU fallback, explicit offline mode with no network
fallback, and missing weights fail-closed behavior. Runtime/model loading is
stubbed; no weights or media are created.

The tests define the candidate API as `persistent_local_index.local_model` with
`load_local_model`, `revalidate_local_model`, `_load_runtime`, and
`_mps_available`; the returned loaded object exposes `model_root`,
`frozen_revision`, `weights_sha256`, and `processor_digest`. The implementation
lane may adapt names only with an explicit contract-equivalent integration.

## Checks

```text
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_local_model.py
```

Result: `zsh: command not found: pytest` (the assigned worktree has no pytest
executable and no `.venv-gate0`/`.venv` directory). The suite is therefore
preserved as RED by import/API absence and environment availability is
`NOT_OBSERVED`; no dependency installation or network access was attempted.

## Candidate files and verdict

- `experiments/persistent_local_index/tests/test_local_model.py`
- this lane memo

Verdict: COMPLETE — contract tests are committed as a candidate for the
implementation lane; runtime GREEN verification remains pending the local
model implementation and the repository's locked pytest environment.

candidate_head_sha=c3cdc6fe327df02a1425d28777c3291ce5be1d4c
evidence_commit_sha=c3cdc6fe327df02a1425d28777c3291ce5be1d4c
blockers=pytest executable unavailable in this worktree
