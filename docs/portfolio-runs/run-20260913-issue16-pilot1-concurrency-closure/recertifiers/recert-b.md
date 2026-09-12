# Issue 16 fresh recertification — lane B

## Preflight

- run/lane: `run-20260913-issue16-concurrency-closure/recert-b`
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline`
- worktree_path: `/Users/yusuf/.codex/worktrees/issue16-recert-b`
- branch: `agent/run-20260913-issue16-concurrency-closure/recert-b`
- base_sha: `a833667d4a541849bd4fad6be027281d21632bd3`
- head_sha at preflight: `a833667d4a541849bd4fad6be027281d21632bd3`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/recertifiers/recert-b.md`
- effective model/reasoning: `gpt-5.6-luna` / `medium` (per lane assignment)

## Reviewed target

Reviewed exact candidate/certification target `a833667d4a541849bd4fad6be027281d21632bd3`.
The target changes only the committed Controller-B fixture relative to its parent
(`git show --stat HEAD` reports the single fixture path). The historical Issue #15
evidence tree was not modified.

## Commands and observed results

Executed from this worktree, using the checked-in fixture itself:

- `python3 docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py --mode single` — exit 0; emitted three unique `B-B-01..03` records with `start_ns`/`end_ns`, completed statuses, interval-derived overlap, and checkpoint recovery.
- The same checked-in fixture with `--mode two`, twice — both exit 0; each emitted exactly six unique IDs (`A-B-01..03`, `B-B-01..03`), six completed terminal statuses, explicit positive intervals, non-empty `overlap_pairs`, `overlap_observed: true`, and `synthetic_checkpoint_restore` recovery.
- `ISSUE16_FIXTURE_FAIL_MODE=worker ... --mode two` — exit 1; fail-closed JSON status `failed` with worker/barrier failure, no successful accounting result.
- `ISSUE16_FIXTURE_FAIL_MODE=barrier ... --mode two` — exit 1; fail-closed JSON status `failed` with barrier failure.
- `ISSUE16_FIXTURE_FAIL_MODE=duplicate ... --mode two` — exit 1; fail-closed JSON status `failed` with `duplicate or missing task accounting`.
- `python3 -m py_compile <fixture> <focused test>` — PASS.
- `git diff --check HEAD^ HEAD` — PASS.
- `uv run pytest <focused test>` was attempted because `uv` is installed, but the repository has no pytest environment/project configuration and uv returned `Failed to spawn: pytest`; direct `python3 -m pytest` likewise reports pytest is unavailable. Focused pytest result is therefore `NOT_OBSERVED` in this lane; no fixture failure was inferred from that environment limitation.

## Contract inspection

The committed fixture's normal path constructs one barrier for
`len(controller_ids) * len(TASKS)` and every normal child invokes
`barrier.wait(timeout=2.0)` before recording its interval. The Controller-B
worker-injection path intentionally fails closed; the other workers observe a
broken barrier and the run returns failure. `overlap_observed` is computed only
from interval relationships (`max(start) < min(end)`), not from wall-clock
duration. IDs are sorted against the deterministic expected list, and duplicate
or missing records, non-completed statuses, worker/barrier failures, and join
timeouts fail closed. Recovery evidence is deterministic in structure and binds
to the second expected task.

## Verdict

`PASS` for this recertification lane. No blocker was found in the checked-in
fixture's six-child accounting, interval-derived concurrency evidence,
deterministic IDs/statuses, recovery evidence, or fail-closed failure modes.

Remaining `NOT_OBSERVED`: pytest-focused test execution in this worktree due to
the absent pytest environment; real/protected media, provider/cloud, model,
and production execution remain outside the authorized scope and were not run.
