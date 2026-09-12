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

