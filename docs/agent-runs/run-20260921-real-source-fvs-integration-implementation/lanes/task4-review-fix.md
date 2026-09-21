# Task 4 review remediation

## Preflight

- run_id: `run-20260921-real-source-fvs-integration-implementation`
- lane_id: `task4-review-fix`
- worktree: `/Users/yusuf/.codex/worktrees/real-fvs-task4-review-fix/video-intelligence-pipeline`
- branch: `agent/run-20260921-real-source-fvs-implementation/task4-review-fix`
- exact base SHA: `0da80c5c`
- effective executor: Codex `gpt-5.6-luna`, reasoning `medium`
- write mode: candidate-write; exclusive paths are `src/vip_fvs/human_decision.py`,
  Task 4 tests, and this lane memo
- working tree at preflight: clean
- real media/provider/model/network activity: `NO`

## Remediation

Addressed the Task 4 review blocker and supersession gap:

1. `accepted_sub_interval_ref` is now checked against the sealed bundle's exact
   reviewed `refinement.refinement_id` during construction and bundle-bound
   readback. Raw source-PTS strings, semantic intervals, and alternate
   refinement references fail closed.
2. A changed decision cannot replace an existing artifact path unless its
   `supersedes` field explicitly names the existing decision digest. The path
   remains immutable; a changed decision is persisted as a new artifact path
   with the prior digest retained as supersession provenance.

Added focused unit coverage for reviewed-ref acceptance, three unreviewed
reference forms, immutable new-artifact supersession, and replacement-path
supersession enforcement.

## Verification

- `git diff --check` — PASS
- `PYTHONPATH=src:experiments:. /opt/homebrew/bin/python3 -m py_compile src/vip_fvs/human_decision.py tests/vip_fvs/unit/test_human_decision.py` — PASS
- static scan for `real_plan`, `build_edit_plan`, and `editorial_plan` in the
  reviewed module — PASS (no matches)
- focused pytest command — BLOCKED: `/opt/homebrew/opt/python@3.14/bin/python3.14:
  No module named pytest`

## Handoff

Status: `REMEDIATED_PENDING_INTEGRATION`

Changed paths: `src/vip_fvs/human_decision.py`,
`tests/vip_fvs/unit/test_human_decision.py`, this memo.
