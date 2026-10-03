# FFmpeg lane memo

run_id=run-20260913-macos-stage-a
lane_id=ffmpeg
task=Implement pure native FFmpeg identity and source-native PTS adapter with TDD.
model=gpt-5.6-luna
reasoning=medium

## Mandatory preflight tuple

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/ffmpeg
branch=agent/run-20260913-macos-stage-a/ffmpeg
base_sha=4710eceb67fd42ee251077593989d6497d30ab30
head_sha=4710eceb67fd42ee251077593989d6497d30ab30
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/adapters/ffmpeg_native.py,tests/gate0/unit/test_ffmpeg_native.py,tests/gate0/integration/test_ffmpeg_native_pts.py,docs/agent-runs/run-20260913-macos-stage-a/lanes/ffmpeg.md

## Scope and evidence

Inspected `src/gate0/inventory.py` (`RevisionRef`) and
`src/gate0/adapters/decoder.py` (`DecodedFrame`, `DecoderAdapter`), plus the
Stage-A plan and controlling audit amendment. The implementation remains
limited to the four assigned paths.

## TDD record

RED attempt (required plan command):

```text
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_ffmpeg_native.py -q
```

Observed: `zsh: command not found: python` when invoked with `python`; the lane
does not contain `.venv-gate0`. The next bounded probe with `/opt/homebrew/bin/python3`
reported `No module named pytest`. No test failure was fabricated. The
unexpected environment failure was investigated by checking `python3`, `pytest`,
the historical venv paths, and available lane-local interpreters.

GREEN after the shared historical test environment was found at the existing
canonical read-only path:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_ffmpeg_native.py -q
7 passed in 0.05s
```

Focused regression/integration:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_ffmpeg_native.py tests/gate0/integration/test_ffmpeg_native_pts.py -q
8 passed in 0.06s
```

The native integration test skips when `ffmpeg`/`ffprobe` are unavailable; no
FFmpeg installation was attempted in this lane. `git diff --check` passed and
the adapter compiles with the available Python interpreter.

## Implementation summary

`ffmpeg_native.py` provides `FFmpegToolIdentity`, fail-closed executable
identity/version/digest observation, rational time-base validation, absolute
numeric selected-stream ffprobe argv construction, strict stream/video and
presentation-PTS parsing, and `FFmpegDecoderAdapter` subprocess execution with
`shell=False`. Frame IDs and raw timestamps are derived from source PTS and
time-base evidence; no nominal-FPS calculation is present.

Unit tests cover missing/non-executable tools, identity fields and digests,
invalid time bases, absolute stream-index argv, PTS/time-base retention, and
missing/ambiguous timestamp evidence. Integration coverage generates a tiny
`lavfi testsrc` synthetic fixture at test time and checks native PTS metadata
when tools are present.

## Limitations / NOT_OBSERVED

- Native FFmpeg/ffprobe execution and measured tool identity are
  `NOT_OBSERVED` in this lane because neither executable is available on PATH.
- The integration fixture's exact PTS oracle is therefore `NOT_OBSERVED` here;
  the test itself is deterministic and prerequisite-gated.
- No protected/archive media, model, provider, or cloud resource was accessed.

## Verdict

COMPLETE candidate implementation; awaiting controller review/integration.
