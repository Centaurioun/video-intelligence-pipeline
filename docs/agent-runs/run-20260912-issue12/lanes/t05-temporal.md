# T05 temporal lane memo

- Run/lane: `run-20260912-issue12/t05-temporal`
- Base: `1868e5e6ff7056301a119a920f686c52d24d8b1d`
- Scope: rational temporal sampling, injectable synthetic decoder, extract seam,
  seven-entry fixture catalog and temporal golden.

## TDD evidence

- RED: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/media -q` failed during collection with missing `gate0.temporal` and `gate0.adapters` modules (expected before implementation).
- GREEN: same command passed `10 passed`.
- Regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit tests/gate0/integration tests/gate0/media -q` passed `82 passed`.
- `git diff --check` passed.

## Implementation

`Rational` reduces exact integer pairs; `normalized_pts` applies the selected
stream origin/time base; selection uses integer cross multiplication over
half-open four-second windows and exact `tick/2` targets. `SyntheticDecoder`
preserves declared presentation order and rejects a stream mismatch. Each
target emits one auditable `SampleTarget` row; mapping references are omitted
exactly when normalized PTS is absent. Equal-PTS selection uses decoder order
and requires tie evidence. Target-slot pooling retains repeated-frame
observations and sorts by window/tick.

## Limitations / NOT_OBSERVED

No real media, FFmpeg, archive, model, provider, or network access was used.
The decoder implementation is synthetic only; real FFmpeg behavior remains
`NOT_OBSERVED` under the Gate-0 boundary.

## Fix round 1

- Review findings addressed: `SampleTarget.to_dict()` now preserves selected
  stream, DTS, frame index, and source-frame identity provenance; missing PTS
  and mixed time bases have distinct named statuses; target conservation and
  repeated-slot ordering are directly tested; no blank-at-EOF selected-frame
  fields are serialized.
- Catalog now records generator/tool version, codec/container or synthetic
  source, exact time base and PTS sequence, duration, duplicate state, target
  schedule/outcome, check-in method, and checksum for all seven fixtures.
- Temporal golden now contains fixture-specific selected/failure oracles.
- RED: new provenance and mixed-time-base tests failed (`KeyError` and missing
  `MIXED_TIME_BASE` behavior) before the fix.
- GREEN: media suite `13 passed`.
- Regression: unit + integration + media suites `85 passed`; `git diff --check`
  passed.

## Fix round 2 (final bounded round)

- RED: the new executable-oracle test failed with `KeyError: expected_rows`
  before the golden update.
- GREEN: catalog checksum verification and exact serialized target-row
  comparison now pass for all seven fixtures.
- The golden compares tick, PTS/coverage status, selected frame, raw PTS, and
  normalized rational PTS for every target row, including explicit missing and
  boundary failures.
- Media suite: `14 passed`.
- Regression: unit + integration + media suites `86 passed`; `git diff --check`
  passed.
