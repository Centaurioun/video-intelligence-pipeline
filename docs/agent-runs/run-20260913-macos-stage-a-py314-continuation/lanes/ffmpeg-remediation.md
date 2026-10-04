# FFmpeg remediation lane

## Mandatory preflight tuple

- run_id: `run-20260913-macos-stage-a-py314-continuation`
- lane_id: `ffmpeg-remediation`
- branch: `agent/run-20260913-macos-stage-a-py314-continuation/ffmpeg-remediation`
- base_sha: `4908ae37725e5e4428152db9fc77470424337e83`
- effective_model: `gpt-5.6-luna`
- reasoning_effort: `medium`
- write_scope: `src/gate0/adapters/ffmpeg_native.py`, `tests/gate0/unit/test_ffmpeg_native.py`, `tests/gate0/integration/test_ffmpeg_native_pts.py`, this memo

## Change and evidence

Finding 1 is closed by measuring each resolved executable with an explicit
`/usr/bin/file <path>` argv. The architecture fields are distinct for ffmpeg
and ffprobe and never use `platform.machine()`; unknown output remains
`NOT_OBSERVED`. The unit test supplies different measured architectures while
the old host-only value would have been identical.

Finding 2 is closed by the native synthetic integration test. It persists and
re-reads the exact generation argv, fixture SHA-256, selected stream index,
declared time-base and PTS oracle, and observed values. For this fixture argv
the oracle is stream `0`, time base `1/1000`, PTS `[0, 200, 400, 600]`. The
fixture digest is measured from the generated file per run (the Matroska
container includes run/path-dependent bytes, so a copied diagnostic digest is
not asserted).

## Verification

- `git diff --check`: PASS
- `/opt/homebrew/bin/python3` compileall for changed Python files: PASS
- direct native adapter identity probe: PASS; ffmpeg and ffprobe both observed
  as `arm64`, with resolved Cellar paths
- direct native synthetic probe: PASS; observed `(PTS,time_base)` values are
  `(0,1/1000), (200,1/1000), (400,1/1000), (600,1/1000)`
- pytest: NOT_OBSERVED; pytest is not installed in the lane interpreter (`No
  module named pytest`), and no lane-local environment was created.

## Disposition request

Candidate is ready for controller review. No model, media, runtime, cache, or
protected/archive path was added or modified.
