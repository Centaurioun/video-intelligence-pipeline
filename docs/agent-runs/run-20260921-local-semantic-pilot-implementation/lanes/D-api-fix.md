# Lane D-api-fix — compatibility implementation

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=D-api-fix
task=bounded remediation of local model loader API mismatch
model=VERIFIED EFFECTIVE gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/D-api-fix
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/D-api-fix
branch=agent/run-20260921-local-semantic-pilot-implementation/D-api-fix
base_sha=12bc6ba994253b59159c437ae2fa334b25dd9c3a
write_mode=CANDIDATE_WRITE
allowed_write_paths=experiments/persistent_local_index/local_model.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/D-api-fix.md
```

## Change

Added the requested compatibility wrapper while retaining the strict
`LocalModelSpec`/`open_local_model` contract. `load_local_model` now performs
offline, absolute-root, weights, complete processor-asset, and revision checks
before calling the injectable `_load_runtime` seam. It passes
`local_files_only=True`, exposes processor and model identity through
`LocalModelHandle` properties, revalidates after runtime open, and provides
`revalidate_local_model`. Requested MPS fails with
`MPS_REQUESTED_BUT_UNAVAILABLE`; it is never changed to CPU. The compatibility
wrapper accepts the fixture revision strings used by the RED tests while the
newer strict validator continues to require a 40-hex frozen revision.

## Verification

`git diff --check` passed. The worktree has neither `python` nor `pytest`, so
the focused test suite could not be executed (`zsh: command not found: python`);
no dependency installation, model acquisition, media access, or network access
was attempted. The existing RED tests remain the focused verification target:

```text
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_local_model.py
```

## Handoff

status=COMPLETE
verdict=CANDIDATE
blockers=python/pytest unavailable in lane environment
changed_paths=experiments/persistent_local_index/local_model.py
