# T05 re-review lane memo

run_id=run-20260912-issue12
lane_id=t05-rereview
task=T05 temporal provenance fix re-review
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/issue12-t05-rereview
branch=agent/run-20260912-issue12/t05-rereview
base_sha=0ef389c
head_sha=bbc2a09b10f6b41f86c082b5d0ee2c8c3db808cf
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue12/lanes/t05-rereview.md

## Scope

Re-review only the fix range `0ef389c..bbc2a09` for prior T05 blockers:
sample provenance fields; explicit missing/mixed PTS statuses; complete seven fixture metadata/checksums/outcomes; fixture-specific golden oracles; equal-PTS/timebase/repeated-slot/conservation tests; and new breakage.

## Evidence

- Fix diff adds `stream_index`, `dts_ticks`, `frame_index`, and
  `source_frame_identity` to `SampleTarget.to_dict()`. Selected rows carry
  these values; failed rows retain the selected stream only. This addresses
  the requested sample provenance fields.
- `sample_targets()` now emits named `MISSING_PTS` and `MIXED_TIME_BASE`
  statuses, and tests cover both. The existing equal-PTS/missing-tie test,
  repeated-slot/conservation test, and new mixed-time-base test all pass.
- `catalog.json` contains exactly the seven required IDs. Each entry has the
  added generation/check-in/source metadata, time base, PTS sequence, duration,
  duplicate state, target schedule, expected outcome, and a 64-hex checksum.
- `golden/temporal.json` now has an entry for each of the seven fixture IDs,
  with selected/failure expectations. However, no media test loads this file,
  and its selected values are descriptive strings rather than exact selected
  frame IDs/rows. Consequently these are declarative annotations, not
  executable fixture-specific golden oracles; a future implementation could
  disagree while all current tests still pass.
- Required absolute-environment checks:
  `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/media -q`
  -> `13 passed`; full Gate-0 suite -> `85 passed`.
- `git diff --check 0ef389c..bbc2a09` passed. The requested verifier flags
  (`--sampling --target-conservation --selected-stream`) are not supported by
  the current verifier (argparse exit 2); this is pre-existing verifier scope,
  not introduced by the fix range.

## Findings

🔴 **Fixture-specific temporal golden is not an executable oracle.**
`tests/gate0/fixtures/golden/temporal.json` uses generic prose such as
`"presentation-order first frame per target"` and
`"exact non-unit time-base rational comparison"`, rather than exact expected
selected frame identities, statuses per tick, provenance, or normalized PTS
values. No test reads this file, so it cannot detect a regression in any of
the seven fixture behaviors. The catalog's `expected_outcome` is similarly
not wired to behavior. Add exact per-fixture expected rows and a test that
constructs the synthetic fixture inputs, runs sampling, and compares the
serialized output to this golden.

No additional production breakage was observed in the scoped diff; the media
and Gate-0 suites are green.

## Verdict

SPEC: FAIL — provenance/status/test additions and seven-entry metadata are
present, but the prior fixture-specific golden-oracle blocker remains open
because the golden is descriptive and unused. CODE QUALITY: no new breakage
found in the fix range. Re-review should be repeated after the oracle is made
exact and executable.
