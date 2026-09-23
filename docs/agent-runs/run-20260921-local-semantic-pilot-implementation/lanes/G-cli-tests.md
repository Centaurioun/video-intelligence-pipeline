# Lane G — persistent local-index CLI tests

run_id=run-20260921-local-semantic-pilot-implementation
lane_id=G-cli-tests
task=restore/adapt the historical synthetic CLI end-to-end tests, retaining fake acceptance and --input coverage
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/G-cli-tests
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/G-cli-tests
branch=agent/run-20260921-local-semantic-pilot-implementation/G-cli-tests
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=CANDIDATE_WRITE
allowed_write_paths=experiments/persistent_local_index/tests/test_cli_e2e.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/G-cli-tests.md

## Preflight

- Starting status was clean on the assigned lane branch.
- Observed starting SHA exactly matched the assigned base SHA.
- No canonical `main` worktree or branch was used.

## Scope and evidence

The existing historical test module already contained the synthetic library-surface
coverage and 10 CLI behavior checks, including `--input`, `--fake-embedder`, source
immutability, per-source failure accounting, pinned sampling policy, and the MPS
fail-closed path. I added one subprocess-level acceptance test to prove the public
module invocation preserves the same `index --input ... --fake-embedder` contract;
the test is synthetic-only and does not download models or use network access.

## Checks

`PYTHONPATH=experiments python3 -m pytest -q
experiments/persistent_local_index/tests/test_cli_e2e.py` was not runnable because
this lane's Python 3.14 environment has no `pytest` module; additionally the assigned
production CLI and embedding module are supplied by the separate implementation lane
and are absent from this frozen starting tree. `python3 -m py_compile
experiments/persistent_local_index/tests/test_cli_e2e.py` and `git diff --check`
passed. The test is intended to run after the implementation lane is integrated.

## Candidate changes

- `experiments/persistent_local_index/tests/test_cli_e2e.py`: subprocess acceptance
  coverage for `python -m persistent_local_index.cli index` with `--input` and the
  hidden synthetic `--fake-embedder` seam.

## Unresolved / NOT_OBSERVED

- Focused runtime pass after CLI implementation integration: NOT_OBSERVED in this
  isolated lane.

## Verdict

PENDING focused runtime execution after the CLI implementation lane lands and a test
runtime is available; candidate test change is limited to the assigned test path.
