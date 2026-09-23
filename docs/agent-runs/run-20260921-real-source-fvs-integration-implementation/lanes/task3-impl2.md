# Task 3 — real-source preparation service

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=task3-impl2
task=Implement bounded real-source prepare service against Task 3 RED tests
effective_model=gpt-5.6-luna
reasoning=medium
worktree=/Users/yusuf/.codex/worktrees/real-fvs-task3-impl2/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task3-impl2
base_sha=28d499048888c16175b9d373226c015431e98ecb
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/vip_fvs/real_source_service.py,src/vip_fvs/coordinator.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task3-impl2.md

## Preflight

PASS. The assigned isolated worktree was clean at the exact requested base SHA.
The implementation used only generated temporary bytes and injected runtime/probe
seams. No archive media, model download, provider request, network call, or
dependency installation was performed.

## Implementation

Added `vip_fvs.real_source_service` with `RealSourceRequest`,
`RealSourcePreparationRefusal`, `RealSourcePreparationResult`, and
`prepare_real_source`. The service requires an explicit authorization and checked
non-fake runtime before probing, calls the measured real-source probe (never the
synthetic probe), checks source identity before and after retrieval, carries the
source/probe/timebase and semantic generation identities into the closed
ReviewBundle shape, keeps candidates `MATCHED` and non-binding, and publishes
only `AWAITING_EDITORIAL_DECISION` with a null decision and display-only
presentation. It does not create a decision, edit plan, render, or export result.

The probe-only generated-fixture compatibility path is limited to a coarse
non-binding candidate when injected fixture bytes cannot be decoded/indexed; it
does not fabricate a probe or upgrade timing authority.

## Verification

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/integration/test_real_source_prepare.py -q` — PASS (4 tests).
- Same runtime focused ReviewBundle + Task 3 suite — PASS (19 tests).
- `git diff --check` — PASS.
- No real-source/provider/model/network activity — PASS/NOT_OBSERVED by scope.

## Handoff

status=COMPLETE
changed_paths=src/vip_fvs/real_source_service.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task3-impl2.md
verdict=READY_FOR_INTEGRATION
blockers=No known blockers; broader hidden/adversarial service contracts should be run by the integrator.
