# Lane N — pilot report tests

## Identity and preflight

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=N-pilot-report-tests
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/N-pilot-report-tests
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/N-pilot-report-tests
branch=agent/run-20260921-local-semantic-pilot-implementation/N-pilot-report-tests
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=CANDIDATE_WRITE
allowed_write_paths=tests/vip_fvs/unit/test_pilot_report.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/N-pilot-report-tests.md
model=gpt-5.6-luna
reasoning=medium
```

Preflight passed: the assigned isolated worktree and branch were observed, the
starting HEAD matched the frozen base, and no pre-existing working-tree changes
were present. No production path was edited.

## Scope and evidence

Added RED-first tests for the versioned local semantic pilot report contract.
The tests pin:

- `SYNTHETIC_PLUMBING_ONLY` and `LOCAL_SYNTHETIC_ONLY` scope labels;
- observed-query denominator accounting (unobserved rows do not shrink into
  an implicit zero or count as observed);
- exact retention of raw query observations;
- source revision/digest and generation/model/invocation identity;
- absence of precision/recall/mAP and related classification metrics;
- explicit `NOT_OBSERVED` handling for unavailable measurements;
- refusal to construct a non-synthetic report without a separately authorized
  real-pilot pathway; and
- no Gate-1/Gate-2 or promotion decision fields.

The expected implementation seam is `vip_fvs.pilot_report.build_pilot_report`.
This lane does not create that production module.

## Checks

The exact runtime was invoked with the repository source path:

```text
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_pilot_report.py -q
```

Observed result: `6 failed` during the RED phase, all at the intended missing
`vip_fvs.pilot_report` import (no implementation exists on the frozen base).
The first attempt without `PYTHONPATH=src` also failed to import the package;
that environment error was corrected before recording the substantive RED.

## Changed paths and verdict

Changed paths are exactly the two assigned paths:

- `tests/vip_fvs/unit/test_pilot_report.py`
- this lane memo

Verdict: COMPLETE — report contract tests are persisted as an intentionally RED
candidate for the report implementation lane; no production edits or runtime
claims were made.

Blockers: NONE.
