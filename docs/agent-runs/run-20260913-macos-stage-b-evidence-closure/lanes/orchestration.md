# Orchestration lane memo

run_id=run-20260913-macos-stage-b-evidence-closure
lane_id=orchestration
task=Task 6 signed immutable-app controller and repeatability wrapper
model=gpt-5.6-luna
reasoning=medium

## Mandatory preflight tuple

repository_root=/private/tmp/vip-stage-b-evidence-closure-lanes/orchestration
worktree_path=/private/tmp/vip-stage-b-evidence-closure-lanes/orchestration
branch=agent/run-20260913-macos-stage-b-evidence-closure/orchestration
base_sha=a0f2d0c49e5a6f42cb93206184b5fee695de6622
head_sha=a0f2d0c49e5a6f42cb93206184b5fee695de6622
write_mode=CANDIDATE_WRITE
allowed_write_paths=scripts/stage-b-signed-controller.py,scripts/run-stage-b-feasibility.sh,scripts/stage-b-loopback-sentinel.py,tests/gate0/integration/test_macos_stage_b_sandbox.py,tests/gate0/integration/test_macos_stage_b_repeatability.py,docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/lanes/orchestration.md

## Scope

The controller consumes one pre-built, pre-signed app bundle, runs it twice
with fresh absolute output roots and dynamically allocated sentinel ports,
hashes the same app before and after execution, assembles two schema receipts,
and invokes the existing fail-closed verifier wrapper. It must never invoke a
build or signing command.

## Candidate implementation and checks

Added `scripts/stage-b-signed-controller.py` and focused repeatability tests.
The controller validates absolute paths, resolves the bundle executable,
observes (without mutating) codesign metadata, starts the existing sentinel
for dynamic ports, creates `repeat-1` and `repeat-2` roots, executes the same
app executable, assembles receipts through the existing receipt module, checks
the app tree digest before/after, and invokes `scripts/run-stage-b-feasibility.sh`.
It contains no SwiftPM build or `codesign --force` operation.

Checks:

- `python3 -m py_compile scripts/stage-b-signed-controller.py scripts/stage-b-loopback-sentinel.py` — PASS
- `git diff --check` — PASS
- Focused pytest was unavailable because the system Python 3.14 environment has no `pytest` module (`No module named pytest`); no alternate environment was manufactured.

The real signed-app execution is intentionally not performed by this lane;
that requires the controller/environment lane and an already-built signed app.

## Handoff

candidate_head_sha=67e23a1765c365d821ca6268e8b4fc761da9fc44
memo_commit_sha=67e23a1765c365d821ca6268e8b4fc761da9fc44
verdict=CANDIDATE_COMPLETE
blockers=pytest unavailable in system Python; real macOS signed execution not run in this isolated lane
