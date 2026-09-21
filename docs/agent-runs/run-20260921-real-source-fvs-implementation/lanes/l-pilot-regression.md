# Lane l-pilot-regression — pilot/Gate-3 regression baseline

## Identity and preflight

- run_id: `run-20260921-real-source-fvs-implementation`
- lane_id: `l-pilot-regression`
- task: run lightweight existing Gate-3/pilot regression checks, inspect pilot-fix presence, and report the observed baseline.
- effective model/reasoning: `gpt-5.6-luna` / `medium` (assigned executor policy).
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline`
- worktree_path: `/Users/yusuf/.codex/worktrees/real-fvs-l-pilot-regression/video-intelligence-pipeline`
- branch: `agent/run-20260921-real-source-fvs-implementation/l-pilot-regression`
- base_sha: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- head_sha (starting): `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/l-pilot-regression.md`
- preflight: PASS; isolated non-main worktree and exact expected base observed; no pre-existing changes observed.

## Scope and constraints

This was a read-only regression lane apart from this memo. No real source media,
local model, provider, cloud service, model download, or egress path was used.
The approved Python runtime was the existing Stage-A continuation environment:
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python` (Python 3.14.7).

## Observed checks

Commands and results:

1. `PYTHONPATH=src:experiments:. <approved-runtime> -m pytest tests/gate3/test_fvs_synthetic.py tests/vip_fvs -q`
   - **PASS: 84 passed in 1.31s.**
   - This is synthetic/unit/integration/adversarial coverage only.
2. `PYTHONPATH=experiments:src:. <approved-runtime> -m pytest experiments/persistent_local_index/tests -q`
   - **PASS: 179 passed, 10 skipped in 8.19s.**
   - The suite uses test fixtures/mocks; no real pilot source or model was executed.
3. `PYTHONPATH=src:experiments:. <approved-runtime> -m compileall -q src/gate3 src/vip_fvs experiments/persistent_local_index`
   - **PASS (exit 0).**

## Pilot fix presence

The bounded pilot fixes are present at this base:

- `src/gate3/container.py` `_boxes()` accepts ISO-BMFF large-size (`size == 1`)
  and zero-size boxes (lines 60–73), and `parse_iso_bmff_timing()` sorts
  presentation PTS while retaining decode-order evidence (lines 170–180).
- `experiments/persistent_local_index/local_model.py` accepts an immutable model
  root whose basename exactly equals the frozen revision when no sidecar revision
  is available (validation lines 136–147; compatibility validation lines 211–220).
- `git show 0a1c1a02` identifies the bounded change as `fix: support approved
  model roots and large BMFF timing`; the current base contains that commit.

## Baseline and disposition

The observed synthetic/fixture regression baseline is **GREEN**: 84 FVS/Gate-3
tests and 179 persistent-index tests passed, with 10 expected skips, and the
implementation compiles. This confirms the prior pilot fix presence and retains
the documented baseline for integration review. Real-media post-fix execution is
**NOT_OBSERVED** in this lane by scope; the prior real-pilot report remains an
evidence artifact, not a new run here. No regression blocker was observed.

candidate_files_changed=NONE (canonical source/test files untouched)
verdict=PASS — fixture-only Gate-3/pilot regression baseline is green; no real-media or model claim.
blockers=NONE

