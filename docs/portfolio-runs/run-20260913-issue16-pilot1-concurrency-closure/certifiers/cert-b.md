# Issue 16 Pilot-1 certifier B

- verdict: `PASS`
- reviewed SHA: `381cc0ce48c6e1b5140a425bc6db8f60eb83bf84`
- lane: `REVIEW_ONLY`
- scope: checked-in Controller-B fixture and its focused test source; no fixture or shared-contract edits

## Commands and observations

Canonical fixture (executed directly from this worktree, not an inline script or copied fixture):

```text
python3 docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py --mode single
python3 docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py --mode two
```

Each mode was run twice. All four invocations exited 0 and emitted one JSON object. Single mode emitted three completed `B-B-01` through `B-B-03` tasks. Two mode emitted exactly six completed tasks, sorted deterministically as `A-B-01`, `A-B-02`, `A-B-03`, `B-B-01`, `B-B-02`, `B-B-03`; the repeated runs had the same task-ID projection and terminal statuses.

Every record contained explicit monotonic `start_ns` and `end_ns` values with `start_ns < end_ns`. `overlap_observed` was `true` and `overlap_pairs` was populated. The implementation derives each pair by testing `max(start_i, start_j) < min(end_i, end_j)`; therefore the concurrency conclusion is interval-based. Start/end spans were treated as supplemental timing only.

Both two-controller runs emitted recovery evidence with event `synthetic_checkpoint_restore`, checkpoint task `A-B-02`, `recovered: true`, and non-negative `recovery_seconds`. Accounting was complete: `useful_child_count` was 6, expected IDs equaled completed IDs, and the six IDs were unique.

Failure-mode commands were run directly against the checked-in fixture:

```text
ISSUE16_FIXTURE_FAIL_MODE=worker   python3 .../synthetic_characterization.py --mode two  # exit 1; structured status=failed
ISSUE16_FIXTURE_FAIL_MODE=barrier  python3 .../synthetic_characterization.py --mode two  # exit 1; structured status=failed
ISSUE16_FIXTURE_FAIL_MODE=duplicate python3 .../synthetic_characterization.py --mode two # exit 1; structured status=failed
```

Worker failure emitted the structured `worker failure; worker failure` error (plus the expected Python thread traceback); barrier failure emitted `start barrier failure; start barrier failure`; duplicate injection emitted `duplicate or missing task accounting`. No partial JSON result was emitted as a successful result.

`python3 -m py_compile` passed for both the fixture and focused test source.

## Testability and blockers

Attempted focused test command: `uv run pytest -q docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/test_synthetic_characterization.py`. The local `uv` executable is present (`0.12.10`), but it failed before test collection because `pytest` is not installed in the environment (`Failed to spawn: pytest: No such file or directory`). Direct `python3 -m pytest` likewise reported `No module named pytest`. This is `NOT_OBSERVED`, not a fixture failure; no dependency installation or network access was attempted.

No model, provider, cloud, media, archive, or external runtime network path was used. Controller A was not rerun as a historical controller; the two-mode synthetic fixture necessarily emits its fixed A/B accounting IDs.

