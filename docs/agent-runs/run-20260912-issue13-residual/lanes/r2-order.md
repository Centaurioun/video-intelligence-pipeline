# R2A-ORDER lane memo

run_id=run-20260912-issue13-residual
lane_id=r2-order
task=Implement the pure durable stage-order/predecessor decision API from the approved Issue #13 plan.
model=gpt-5.6-luna
reasoning=medium

## Preflight

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue13-r2-order
branch=agent/run-20260912-issue13-residual/r2-order
base_sha=b4c7b724bc88344bc1d326cf82c23022e2e926c4
head_sha_at_start=b4c7b724bc88344bc1d326cf82c23022e2e926c4
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/run_state.py,src/gate0/stages/lifecycle.py,tests/gate0/unit/test_run_state.py,docs/agent-runs/run-20260912-issue13-residual/lanes/r2-order.md

## Scope and implementation

Added the single `STAGE_ORDER`/`STAGE_PREDECESSOR` authority to lifecycle and
implemented `StageOrderDecision` plus `stage_order_decision()` in a pure
run-state module. The checker validates the manifest and every transition row,
rejects cross-run/duplicate/malformed rows, requires immediate predecessor
success, blocks terminal re-entry, and keeps `prepare` restricted to empty
history. `repeat` is not a stage in the authority.

## TDD evidence

RED was observed before implementation as collection failure:
`ModuleNotFoundError: No module named 'gate0.run_state'`.
The plan's relative `.venv-gate0` path is not present in this worktree; the
repository-local interpreter at `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`
was used, so host-local environment availability is `NOT_OBSERVED` for the
assigned relative path and no dependency was changed.

Commands and results:

* `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_run_state.py -q` — **11 passed**.
* scoped lifecycle regression (run-state, failure-retention, rollback,
  CLI-repeatability) — **31 passed**.
* `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — **158 passed**.
* `git diff --check` — clean.

No external/provider calls, model downloads, source/media execution, schema,
CLI, launcher, verifier, config, or global handoff changes were made.

## Candidate

candidate_head_sha=c5600c438cb89f7d801635bd51cd33c83a9986eb
memo_commit_sha=c5600c438cb89f7d801635bd51cd33c83a9986eb
verdict=COMPLETE — R2 pure stage-order contract implemented and regression-green.
blockers=NONE (host `.venv-gate0` relative path unavailable; absolute repository-local interpreter used)
