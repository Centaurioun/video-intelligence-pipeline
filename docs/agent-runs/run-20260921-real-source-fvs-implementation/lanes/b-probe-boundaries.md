# Lane b-probe-boundaries

run_id=run-20260921-real-source-fvs-implementation
lane_id=b-probe-boundaries
task=Task 1 adversarial RED tests for real-source probe boundaries
model=gpt-5.6-luna
reasoning=medium

## Preflight

repository_root=/Users/yusuf/.codex/worktrees/real-fvs-b-probe-boundaries/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-b-probe-boundaries/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/b-probe-boundaries
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=CANDIDATE_WRITE
allowed_write_paths=tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py,docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/b-probe-boundaries.md

Preflight passed: isolated non-main worktree and exact expected base SHA observed; no pre-existing tracked or untracked changes observed.

## Scope

Implement only synthetic-fixture/injected-subprocess adversarial RED tests for Task 1. No real media, provider, model download, cloud egress, or production implementation changes.

## Evidence and commands

Inspected `docs/INDEX.md`, the approved Task 1 implementation-plan contract
(commit `cc55653e`), the approved real-source design (commit `20e7630b`), and
existing FVS adversarial-test style. The tests use only `tmp_path` synthetic
bytes and an injected `subprocess.run`; no real media, provider, model, or
network path is exercised.

- `PYTHONPATH=src:experiments .../python -m py_compile tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py` — PASS.
- `git diff --check` — PASS.
- `PYTHONPATH=src:experiments .../python -m pytest tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q` — expected RED collection failure: `ModuleNotFoundError: No module named 'vip_fvs.real_source_probe'`.
- Initial focused invocation with `PYTHONPATH=src` was blocked by the existing
  package import path (`persistent_local_index` unavailable); rerun with the
  repository's required `src:experiments` path produced the intended missing
  module RED.

## Findings

Added six adversarial cases covering: explicit argv/no-shell invocation and
raw/canonical probe artifacts; URL-like source refusal before subprocess;
non-zero/invalid JSON/no-video/ambiguous-stream/invalid-timebase fail-closed
refusals; explicit stream disambiguation; and post-probe source mutation
quarantine via `SOURCE_DIGEST_MISMATCH`.

## Candidate changes

`tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py` only.

## Blockers

None observed at preflight.

## Candidate commit

Initial candidate commit: `1f24789755002b196e0f14a5c3ec88658f87b599`.
This memo update is amended into the final candidate commit below.

## Verdict

COMPLETE — Task 1 adversarial RED tests are syntactically valid and fail at
collection solely because the planned `vip_fvs.real_source_probe` module is not
yet implemented.
