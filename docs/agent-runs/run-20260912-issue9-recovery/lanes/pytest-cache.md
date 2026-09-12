# Pytest-cache recovery lane

run_id=run-20260912-issue9-recovery
lane_id=pytest-cache
model=gpt-5.6-luna
reasoning=medium
task=local-only pytest/cache/container inventory for Issue #10 recovery

## Preflight tuple

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue10-recovery/pytest-cache
branch=agent/run-20260912-issue9-recovery/pytest-cache
base_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
head_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue9-recovery/lanes/pytest-cache.md

The tuple was recorded before substantive inspection or memo content was written. The
starting branch/worktree and SHA match the assignment.

## Scope and restrictions

Only pre-existing local interpreters, virtual environments, package caches/wheels, and
already-present container images were inspected. No network access, package-index
access, package download, or container pull was attempted. No repository production,
configuration, or test behavior was changed.

## Contract evidence inspected

- `docs/audits/ISSUE9_RECOVERY_AND_T01_UNBLOCK_TASK.md` requires a supported offline
  pytest environment and says to stop with `PYTEST_ENVIRONMENT_BLOCKED` if one cannot
  be established.
- The recoverable Issue #9 worktree at
  `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue9` contains
  `requirements/gate0.lock` with the exact declaration `pytest==8.3.3`.
- The candidate T00/T01 unit tests import only pytest plus Python standard-library
  modules in the inspected files (`test_canonical_json.py`, `test_config.py`,
  `test_identity.py`, and `test_schemas.py`). This does not relax the exact lock
  requirement.

## Local runtime and cache inventory

Observed commands/results:

1. `command -v -a python python3 pytest uv pyenv conda brew docker podman`:
   `python` and standalone `pytest` were absent; `/opt/homebrew/bin/python3`,
   Homebrew `uv 0.12.10`, Homebrew, and Docker CLI were present. `pyenv`, `conda`,
   and `podman` were absent.
2. `/opt/homebrew/bin/python3 --version`:
   `Python 3.14.7`; `python3 -m pytest --version` failed with
   `No module named pytest`.
3. Existing local venvs were found in other repositories. In particular:
   - `/Users/yusuf/Repos/manuscript-forge/.venv/bin/pytest` imports as pytest 9.1.1
     under Python 3.14.7.
   - `/Users/yusuf/Repos/manuscript-journal-adapter/.venv/bin/pytest` imports as
     pytest 9.1.1 under Python 3.14.7.
   Several other local venvs had no pytest executable. These venvs are not the
   repository's declared exact lock environment.
4. `python3 -m pip cache info` reported a 299.2 MB HTTP cache and one locally built
   wheel, `watchdog-6.0.0-cp314-cp314-macosx_26_0_arm64.whl` (89 kB total built-wheel
   cache). `python3 -m pip cache list` reported no pytest wheel. HTTP cache entries
   are not treated as installable wheels or as permission to contact an index.
5. `uv cache dir` returned `/Users/yusuf/.cache/uv`; `uv cache size` reported
   `45673951232` bytes. Cache size alone is not evidence that the locked artifact is
   present.
6. Strict-offline resolver probe against each existing pytest venv:

   `uv pip install --offline --dry-run --no-python-downloads --python <venv>/bin/python 'pytest==8.3.3'`

   returned exit 1 for both venvs with:
   `pytest==8.3.3 needs to be downloaded from a registry` and
   `No solution found ... packages were unavailable because the network was disabled`.
   The non-versioned probe for `pytest` returned exit 0 only because pytest 9.1.1 is
   already installed in those venvs; it does not satisfy `pytest==8.3.3`.
7. Container inventory was attempted with the local Docker CLI only:
   `docker images --no-trunc` failed before inventory because the Docker daemon socket
   `/Users/yusuf/.docker/run/docker.sock` does not exist. No pull or network operation
   was attempted. `podman` is not installed.

## Finding

`PYTEST_ENVIRONMENT_BLOCKED` is the appropriate recovery disposition at this lane's
scope. A pytest-capable environment exists locally, but no strictly offline
environment satisfying the repository's declared exact `pytest==8.3.3` lock was
established. The local cache contains no listed pytest wheel, and the offline uv
resolver explicitly confirms that pytest 8.3.3 is unavailable. Existing pytest 9.1.1
venvs must not be substituted for the locked version.

## NOT_OBSERVED / handoff

- Presence of a usable local container image is `NOT_OBSERVED` because the Docker
  daemon is unavailable; no image listing could be obtained.
- Whether another lane discovers an exact pytest 8.3.3 wheel or a recoverable locked
  environment is outside this cache-only lane and should be reconciled by the main
  agent before finalizing the task verdict.
- No candidate files were changed. This memo is the only intended lane artifact.

Final lane verdict: `PYTEST_ENVIRONMENT_BLOCKED` pending any contrary evidence from
the python-runtime lane or a recoverable exact-version environment.

candidate_head_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
evidence_memo_commit_sha=TO_BE_FILLED_AFTER_COMMIT
