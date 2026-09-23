# Lane G-test-fix — subprocess CLI test repair

run_id=run-20260921-local-semantic-pilot-implementation
lane_id=G-test-fix
task=fix the invalid os.pathsep.join call in the added synthetic CLI subprocess test
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/G-test-fix
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/G-test-fix
branch=agent/run-20260921-local-semantic-pilot-implementation/G-test-fix
base_sha=12bc6ba994253b59159c437ae2fa334b25dd9c3a
write_mode=CANDIDATE_WRITE
allowed_write_paths=experiments/persistent_local_index/tests/test_cli_e2e.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/G-test-fix.md

## Change

Repaired the subprocess test’s `os.pathsep.join` invocation to pass a tuple of
path components. This removes the runtime `TypeError` while retaining the
documented synthetic `python -m persistent_local_index.cli index --input ...
--fake-embedder` acceptance contract.

## Checks

- `python3 -m py_compile experiments/persistent_local_index/tests/test_cli_e2e.py` — passed.
- `git diff --check` — passed.
- `PYTHONPATH=experiments python3 -m pytest -q experiments/persistent_local_index/tests/test_cli_e2e.py::test_cli_module_index_accepts_input_and_fake_embedder` — NOT_OBSERVED: this lane’s Python 3.14 environment has no `pytest` module.

## Handoff

status=COMPLETE
head_sha=see compact handoff; commit is the final lane HEAD
changed_paths=experiments/persistent_local_index/tests/test_cli_e2e.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/G-test-fix.md
verdict=CANDIDATE_READY
blockers=focused pytest unavailable because pytest is not installed in the lane runtime
