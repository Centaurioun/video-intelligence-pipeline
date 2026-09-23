# Lane pts-representability — exact interval preflight

Run: `run-20260921-real-preview-autonomous-remediation-v1`
Lane: `pts-representability`
Worktree: `/private/tmp/remediation-pts-representability`
Branch: `agent/run-20260921-real-preview-autonomous-remediation-v1/pts-representability`
Base SHA: `e31db3e1a88d5e97ca77e3f48166ee9611d2182a`
Intended effective model/reasoning: `gpt-5.6-luna / medium`
Write mode: `REVIEW_ONLY`; this memo is the only changed path.

## Scope and safety boundary

This lane inspected source-native PTS selection, the `EXACT_REPRESENTABILITY`
authority envelope, and synthetic fixture/test behavior. It did not open,
probe, decode, or otherwise access the protected source
`/Users/yusuf/Movies/kolaj-1-uzun.mp4`, and it did not run the real preview.
No provider, network, cloud, model download, export, or production action was
attempted. All runtime measurements below use generated media in a temporary
directory and local FFmpeg 9.0.1.

## Authority preflight

The current run ledger binds the requested source interval as:

```text
source=/Users/yusuf/Movies/kolaj-1-uzun.mp4
source_sha256=3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
stream=0
interval=[35110,35120) @ 1/600
exact_policy=EXACT_REPRESENTABILITY
production_eligible=false
export_eligible=false
```

The interval is a sealed source-PTS half-open interval. No evidence inspected
in this lane authorizes changing either endpoint, padding the interval, or
rounding it to a neighboring observed PTS. In particular, a semantic or
technical-window timestamp cannot be substituted for source PTS.

## Implementation contract inspected

`LocalPreviewAdapter.render_preview()` (`src/vip_fvs/local_preview.py`):

* Reads the refinement's `source_pts_interval`, requiring integer `start` and
  `end`, `time_domain=source_pts`, and `endpoint_semantics=half_open`.
* Reads the sealed source-probe artifact and extracts integer presentation PTS
  from `pts_ticks`, frame `best_effort_timestamp`/`pts`/`pkt_pts`, and packet
  `pts`, restricted to the selected stream.
* Requires both exact endpoints to occur in the measured evidence. Otherwise
  it refuses with `SOURCE_PTS_NOT_OBSERVED` before invoking FFmpeg.
* Uses the parser-safe decode/filter shape
  `trim=start_pts=<start>:end_pts=<end>,setpts=PTS-STARTPTS`, re-encodes, and
  independently probes output stream/timebase/duration. It does not widen or
  round the interval.

`verify_preview()` (`src/vip_fvs/real_preview_verifier.py`) independently
re-reads the pinned evidence and requires `start` to be measured and `end` to
equal the first measured PTS strictly greater than `start`. Therefore the
current verifier admits a frame/PTS-aligned interval whose end is the immediate
next observed presentation PTS; it refuses an absent/non-next endpoint with
`PTS_NOT_MEASURED`. A terminal source interval is explicitly refused as
`STREAM_TAIL_NOT_SUPPORTED` because no following PTS establishes its duration.

`real_source_service._source_pts_interval()` applies the same next-observed-PTS
rule when deriving a source refinement. This means the current producer,
preparation service, and independent verifier are conservative and mutually
consistent for exact representability; they do not silently turn a requested
non-frame-aligned interval into an observed-neighbor interval.

## Synthetic measured evidence

I generated a local 1/600-timebase CFR MP4 with four presentation frames at
PTS `35100, 35130, 35160, 35190` (20 fps; the PTS shift was applied only to
the generated fixture). `ffprobe -show_streams -show_frames` measured:

```text
time_base=1/600
presentation PTS=[35100,35130,35160,35190]
```

The exact requested interval `[35110,35120)` contains no measured frame and
neither endpoint is an observed PTS. Running the current decode/filter shape
against this generated source returned exit code 0 but produced a header-only
MP4: `ffprobe` reported zero streams and zero frames. This is a measured
synthetic demonstration that FFmpeg success and positive file creation do not
establish representability or a usable preview. The adapter's output probe
would refuse this state as `OUTPUT_PROBE_FAILED`; its earlier evidence gate
would also refuse the same interval as `SOURCE_PTS_NOT_OBSERVED` when supplied
with the sealed probe artifact.

As a control, `[35100,35130)` selected one observed frame and the same filter /
re-encode shape produced one video stream at `1/600`, one output frame at PTS
`0`, and `duration_ts=30`. This confirms the implementation's intended
frame-aligned path, but does not establish that the protected source contains
PTS `35110` or `35120`.

The commands used were equivalent to:

```text
ffmpeg -v error -f lavfi -i testsrc=size=64x64:rate=20 -frames:v 4 \
  -vf 'setpts=PTS+1170' -c:v libx264 -g 1 -pix_fmt yuv420p \
  -video_track_timescale 600 synthetic.mp4

ffmpeg -v error -nostdin -copyts -i synthetic.mp4 -map 0:0 \
  -vf 'trim=start_pts=35110:end_pts=35120,setpts=PTS-STARTPTS' \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p \
  -fps_mode passthrough -video_track_timescale 600 -an -f mp4 empty.mp4
```

No test files or product code were changed. Existing synthetic tests cover the
positive sparse-VFR next-PTS case (`100..137`) and explicit terminal-tail
refusal, but there is no checked-in test specifically naming the target
`35110..35120` or asserting the non-representable empty-selection refusal at
the adapter boundary. This is a coverage gap, not evidence that the target is
representable.

## Representability decision

**Current code cannot safely certify `[35110,35120)` without widening.** It can
evaluate it fail-closed if an owner-authorized probe artifact proves both
endpoints and the next-PTS relationship, but no such protected-source
measurement was made here. If either endpoint is absent, or if `35120` is not
the immediate measured PTS following `35110`, the correct result under
`EXACT_REPRESENTABILITY` is refusal (`SOURCE_PTS_NOT_OBSERVED` at preparation /
materialization or `PTS_NOT_MEASURED` at independent verification). The
correct behavior is not to substitute a nearby PTS, pad frames, or infer from
nominal FPS.

The unresolved owner boundary is the policy for a non-frame-aligned request if
the future measured source does not contain both exact endpoints. Candidates
such as boundary rounding, selecting the first frame in the interval, or
preserving source-coordinate PTS would require an explicit new policy,
receipt fields, and authorization/configuration digest. They are not
authorized by the current exact policy and must not be introduced as a local
remediation.

## Verdict

`PREFLIGHT_COMPLETE; EXACT_REPRESENTABILITY_FAILS_CLOSED; TARGET_SOURCE_PTS_NOT_OBSERVED_IN_THIS_LANE; NO_WIDENING_AUTHORIZED; OWNER_DECISION_REQUIRED_ONLY_IF_POLICY_IS_TO_CHANGE`

The current implementation is appropriately conservative for this question,
but a successful real preview remains `NOT_OBSERVED`. A future owner-authorized
run must first retain the source-probe frame/PTS evidence and then apply the
existing exact endpoint/next-PTS checks before any render output is considered.
