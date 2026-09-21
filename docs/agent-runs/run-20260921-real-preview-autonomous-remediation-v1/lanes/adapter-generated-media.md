# Lane adapter-generated-media — adapter-bound generated-media RED audit

## Identity and scope

- Run: `run-20260921-real-preview-autonomous-remediation-v1`
- Lane: `adapter-generated-media`
- Branch: `agent/run-20260921-real-preview-autonomous-remediation-v1/adapter-generated-media`
- Base SHA: `e31db3e1a88d5e97ca77e3f48166ee9611d2182a`
- Worktree: `/private/tmp/remediation-adapter-generated-media`
- Effective model/reasoning: `gpt-5.6-luna / medium`
- Write mode: `REVIEW_ONLY`; this memo is the only assigned path.
- Scope: generated local media and the local `/opt/homebrew/bin/ffmpeg` /
  `/opt/homebrew/bin/ffprobe` pair only. No protected/owner media, provider,
  cloud, model download, or real preview execution.

## Files/audit surface

Read the repository and lane instructions, `src/vip_fvs/local_preview.py`,
`tests/vip_fvs/unit/test_local_preview.py`,
`tests/vip_fvs/integration/test_exact_interval_generated_media.py`,
`tests/vip_fvs/integration/test_real_preview_cli.py`, the generated-fixture
README, and the prior diagnostic lanes for filesystem lifecycle and FFmpeg
temporal semantics.

The adapter's real-tool path is:

1. source digest and pinned source-PTS evidence checks;
2. source ffprobe;
3. `mkstemp(dir=output_root)` followed by ffmpeg into that path;
4. output ffprobe (timebase and `duration_ts` check);
5. source rehash;
6. non-overwriting `os.link(temp, final)` and `finally` cleanup.

The existing unit tests use an in-memory runner. The existing generated-media
test invokes ffmpeg/ffprobe directly and does **not** invoke
`LocalPreviewAdapter`. The generated CLI chain reaches the adapter but uses
fake executable scripts that write arbitrary bytes and emit fabricated probe
JSON.

## Preflight and focused test results

Commands:

```text
git status --short --branch
git rev-parse HEAD
command -v ffmpeg; command -v ffprobe
ffmpeg -version | head -2
ffprobe -version | head -2
PYTHONPATH=src:experiments:. uv run --with pytest --with numpy --with Pillow \
  python -m pytest -q tests/vip_fvs/unit/test_local_preview.py \
  tests/vip_fvs/integration/test_exact_interval_generated_media.py
```

Observed:

- clean lane at the declared base, `HEAD=e31db3e1a88d5e97ca77e3f48166ee9611d2182a`;
- `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`, both version
  `9.0.1`;
- focused suite: **5 passed in 0.24s**;
- plain `pytest`/`python` are not on PATH; the repository's available `uv`
  runner was used for the focused result.

## Direct adapter reproduction with real local tools (RED)

I generated a small local MP4 with lavfi/testsrc and constructed a sealed
`RealPlanArtifacts`/`PreviewAuthorization` using the existing unit helper,
then called the actual adapter with the real tools:

```text
PYTHONPATH=src:experiments:. uv run --with pytest --with numpy --with Pillow \
  python - <<'PY'
  # _plan(...), real generated source, real tool byte digests,
  # LocalPreviewAdapter().render_preview(...)
  PY
```

Observed result:

```text
PreviewRefusal RENDER_FAILED: returncode=234: ...
  Decoding requested, but no decoder found for: none
  Error opening output file .../.plan-preview.preview.mp4.<random>.tmp
  Error opening output files: Invalid argument
outputs []
```

This is a **MEASURED** generated-media failure of the actual adapter/tool
boundary. The existing unit runner passes because it writes bytes to the
already-existing path without implementing ffmpeg's output-file semantics.
The causal filesystem experiment is also established in the prior diagnostic
lane: an existing output path is refused by ffmpeg with `-nostdin` and no
`-y`, while an otherwise identical non-existing path succeeds. Therefore the
minimal implementation RED is a real-tool adapter integration test that must
fail at this base, not another fake-runner assertion.

## Required RED coverage for the implementation lane

Recommended exclusive implementation path:

- `src/vip_fvs/local_preview.py` only: preserve authorization, source
  rehash, output probe, hard-link publication, and cleanup semantics while
  changing temporary-output ownership so ffmpeg receives a **non-existing**
  path (prefer a private temporary directory, not `-y` on a pre-created
  file). Do not overwrite the final authoritative preview.

Recommended exclusive test path:

- add `tests/vip_fvs/integration/test_local_preview_generated_media.py`;
  do not weaken the current fake-runner tests or replace the standalone exact
  interval test.

The test should build disposable generated media under pytest `tmp_path`, use
the actual `LocalPreviewAdapter`, and skip only when the explicitly required
local ffmpeg/ffprobe binaries are unavailable. It should independently probe
the published output with ffprobe and assert:

1. **CFR success / decodability:** generated CFR input, real ffmpeg and
   ffprobe, one video stream, nonzero frame count, decodable output, final path
   exactly `<authorized-root>/<plan_id>.preview.mp4`.
2. **VFR success / source-native timing:** generated nonuniform presentation
   PTS at a non-unit timebase (the established local control uses timebase
   `1/600` and PTS such as `0,20,50,90`); use a half-open source interval whose
   endpoints are observed in pinned evidence. Assert passthrough output keeps
   irregular retained PTS after `setpts=PTS-STARTPTS`, and never infer frame
   identity from nominal FPS. Do not classify this as visual evidence.
3. **Timebase/duration:** assert output has exactly one video stream, expected
   measured output timebase (for the current contract, source denominator via
   `-video_track_timescale`), first output PTS zero, and duration ticks based
   on measured output evidence. Reject a parseable header-only MP4 with zero
   streams/frames; ffmpeg can return success for that state.
4. **Source immutability:** hash and byte-count source before and after; assert
   both are unchanged and equal to the artifact's recorded values.
5. **Temporary cleanup:** after success, render failure, output-probe failure,
   source-recheck failure, and publication collision, assert no private
   `.tmp` remains in the output root and no final output is published on the
   failure path. Failure injection may use a runner only for the failure cases;
   the success path must use real tools.
6. **Rerun/publication behavior:** first render succeeds; a second render with
   the same authorized final path fails closed as `OUTPUT_EXISTS`, does not
   overwrite the first bytes, and cleans its private temporary state. A changed
   authorization/plan remains `STALE` and must not invoke tools.
7. **Tool/stream identity:** real executable byte digests are bound into the
   authorization. The test must verify the selected source stream and output
   stream are the measured video stream; no audio or unrelated stream should be
   silently published by this adapter.

The test's success assertions should inspect the actual final bytes, not only
the adapter's returned metadata or a fabricated probe response. Receipt/CLI
path binding is a useful follow-on test, but it is not a substitute for this
adapter-owned seam.

## Temporal guardrails and known local observations

The existing direct generated-media control demonstrates that the intended
decode/trim/re-encode shape can produce a one-frame output at `1/600`,
`duration_ts=10`, first PTS zero for a CFR `[10,20)` interval. Prior local
FFmpeg measurements also show:

- `-fps_mode passthrough` retains irregular VFR spacing;
- forcing CFR inserts/regularizes frames and is unsuitable for this contract;
- a zero-frame trim can produce a parseable ~261-byte MP4 with zero streams;
- omitting `-video_track_timescale` changes the output integer timebase;
- exact output duration must be independently measured, not assumed solely
  from interval width.

These are synthetic/local observations only (`MEASURED` for the named local
FFmpeg build), not owner-source or production claims.

## Verdict, blockers, and handoff

- Verdict: **TEST_GAP_CONFIRMED + IMPLEMENTATION_RED_REPRODUCED**.
- Load-bearing blocker: the current adapter cannot publish a real generated
  preview because it passes ffmpeg a pre-created temporary output path.
- Coverage blocker: no current test binds actual generated media to the
  adapter success path; fake tools can certify arbitrary bytes.
- No source or implementation change was made in this lane.
- The parent implementation lane should own the exclusive source fix and new
  adapter-bound integration test paths listed above, then rerun this memo's
  focused command plus the new generated CFR/VFR tests.

