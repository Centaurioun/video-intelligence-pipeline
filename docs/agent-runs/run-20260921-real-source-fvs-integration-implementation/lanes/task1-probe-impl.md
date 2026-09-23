# Task 1 measured real-source probe implementation

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=task1-probe-impl
task=Implement the bounded measured local ffprobe/source-identity probe
model=gpt-5.6-luna
reasoning=medium

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task1-probe-impl/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task1-probe-impl
base_sha=bdb9c42079c9d45a8757e3bde1b95a250b4474da
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/vip_fvs/real_source_probe.py,src/vip_fvs/source_adapter.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task1-probe-impl.md

## Preflight

Observed the assigned isolated worktree and exact base SHA. The worktree was
clean before implementation. Existing RED tests were already present for the
unit and adversarial probe contracts. No real media, model, provider, or
network operation was performed.

## Implementation

Added `vip_fvs.real_source_probe` with a frozen measured binding, explicit
argv-only `ffprobe` invocation (`shell=False`), local/protocol locator refusal,
source SHA-256 and byte-count capture, post-probe mutation detection, strict
video-stream/time-base selection, and raw plus canonical probe evidence files.
The `ProbeFailure` and `probe_real_source` names are minimally re-exported by
`source_adapter` for the existing unit contract. Synthetic Gate-0 probing is
unchanged and is not reachable through this module.

## Verification

- `python3 -m py_compile src/vip_fvs/real_source_probe.py src/vip_fvs/source_adapter.py tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py` — PASS.
- Direct injected-runner smoke (synthetic bytes only) — PASS: explicit
  no-shell invocation, selected stream/timebase, artifact persistence, and
  post-probe digest refusal.
- `PYTHONPATH=src:experiments python3 -m pytest ...` — NOT_OBSERVED/blocked in
  this runtime because pytest is not installed; package import also exposes an
  existing optional `PIL` dependency when bypassing the test runner.
- `git diff --check` — PASS.

## Handoff

status=COMPLETE
changed_paths=src/vip_fvs/real_source_probe.py,src/vip_fvs/source_adapter.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task1-probe-impl.md
verdict=READY_FOR_INTEGRATION
blockers=pytest unavailable in lane runtime; no real-source execution authorized
