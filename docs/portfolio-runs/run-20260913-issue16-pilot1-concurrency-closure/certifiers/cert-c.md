# Issue 16 Pilot-1 Certifier C

- reviewed SHA: `381cc0ce48c6e1b5140a425bc6db8f60eb83bf84`
- continuation base: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- review mode: `REVIEW_ONLY`
- allowed write path: this memo only

## Commands

- `python3 -m pytest -q docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/test_synthetic_characterization.py` — **NOT RUN: pytest is not installed in the available Python environment** (`No module named pytest`).
- `uv run pytest -q .../test_synthetic_characterization.py` — **NOT RUN: uv could not spawn pytest** (`No such file or directory`).
- `python3 -m py_compile .../synthetic_characterization.py .../test_synthetic_characterization.py` — PASS.
- Canonical checked-in fixture, `--mode single` and `--mode two`, repeated twice — PASS; two-controller output had six unique IDs, completed statuses, interval records, and interval-derived overlap pairs.
- Failure injections `worker`, `barrier`, and `duplicate` — PASS fail-closed behavior (non-zero exit and structured terminal failure JSON on the final stderr line).
- `git diff --check` — PASS (before this memo).
- `git diff --name-only da0eaa57e453a953bfdc2353288b1f032f875ba6..HEAD` — only run-scoped Issue 16 ledger/evidence paths; no production/runtime or shared-contract path.
- Historical Issue #15 path diff from `da0eaa57e453a953bfdc2353288b1f032f875ba6` — empty; no historical tree mutation in the Issue 16 cone.

## Findings

1. **BLOCKER — synchronization contract is not implemented as specified.** `synthetic_characterization.py` starts all three task threads inside `_run_controller`, then the coordinator thread calls `barrier.wait()`. The task worker function `child()` never waits on the barrier. The approved plan requires each worker to wait on a start barrier before synthetic work; the lane memo also claims that behavior. Therefore the committed fixture does not establish the required synchronized child-start semantics, even though its interval overlap predicate and six-child accounting are present.
2. The interval overlap predicate is derived from `start_ns`/`end_ns` interval intersections and is not based solely on wall-clock spans; this portion is adequate.
3. IDs, sorted task projection, terminal statuses, duplicate/missing accounting, and injected fail-closed paths are covered by the checked-in tests and manual command checks.
4. Recovery output is machine-readable and bounded, but the review did not observe an actual successful checkpoint interruption/recovery transition; the fixture emits the checkpoint event unconditionally after successful work.

## NOT_OBSERVED

- pytest test-suite execution in this environment (pytest unavailable).
- Real archive/media execution, provider/cloud calls, model downloads, external egress, production runtime behavior, Gate 1–3 behavior, real process-boundary contention, and canonical-main integration.
- Independent remote durability for this certification lane.

## Verdict

`NEEDS_WORK`

The barrier placement must be corrected in one bounded remediation before Pilot-1 can receive a passing certification disposition. No fixture or production files were modified by this lane.
