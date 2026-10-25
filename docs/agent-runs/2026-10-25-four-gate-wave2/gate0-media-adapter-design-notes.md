# Gate 0 Wave 2 — Real-Tool Media Adapter Design Notes

Durable record of the interface contract frozen before parallel implementation and
of the empirical ffmpeg/ffprobe 9.0.2 facts the adapters were built against. The
scratch originals lived in `temp/wave2-design/` and `temp/wave2-lab/` (gitignored);
this file is the repository-durable equivalent.

## 1. Non-negotiable behaviours (both adapter lanes)

1. Never derive a source frame index from `seconds × nominal FPS`. Targets are
   matched only against measured integer presentation ticks.
2. Never substitute DTS for a presentation timestamp.
3. Explicit stream selection only; no implicit stream guessing.
4. Stable, fail-closed reason codes on missing/malformed/ambiguous evidence.
5. Every measurement is digest-bound (tool identity, raw output, source digest,
   argv) and the source is digested before and after each read.
6. No ambient environment, no network, no protected media, no committed media.
7. A semantic four-second window is never promoted to an exact edit boundary.

## 2. Frozen interfaces

`src/gate0/media/proc.py`
- `run_bounded(argv, *, timeout_seconds=20.0, max_stdout_bytes=16MiB,
  max_stderr_bytes=64KiB, env=None, cwd=None) -> ToolRun`
- `sanitized_environment(overrides=None)`; `resolve_executable(candidate)`
- `ToolError` / `ToolNotFound` / `ToolLaunchError`

`src/gate0/media/tool_identity.py`
- `measure_tool(role, executable, *, timeout_seconds=10.0) -> ToolIdentity`
- `ToolIdentity(role, executable, version, configuration, version_stdout_digest,
  identity_digest)`

`src/gate0/media/probe.py`
- `FfprobeAdapter(*, ffprobe_path="ffprobe", timeout_seconds=20.0,
  max_stdout_bytes=4MiB)`; `.tool`; `.probe(path, *, expected_digest=None,
  expected_byte_count=None, selected_stream_index=None) -> ProbeCapture`
- `ProbeCapture(evidence: ProbeEvidence, tool, source_path, source_byte_count,
  source_digest, raw_output_digest, exit_code, duration_ms, streams)`
- `ProbeStream(stream_index, stream_type, time_base, codec_name, start_time,
  duration_ts, nb_frames, has_b_frames)` — `nb_frames` stays the raw ffprobe
  string (provenance-faithful); only the selected stream's integer index,
  codec type and positive time base are fatal to create.
- `ProbeFailure(ValueError)` with `.reason`

`src/gate0/media/decode.py`
- `decode_frames(source, *, ffprobe_path="ffprobe", ffmpeg_path="ffmpeg",
  timeout_seconds=60.0, decode_pixels=False, expected_source_digest=None,
  allow_equal_pts_ties=False) -> FrameSequence`
- `FrameSequence(frames, stream_index, time_base, tool, raw_frames_digest,
  source_path, source_digest, frame_count, duration_ms, pix_fmt=None)`
- `FfprobeFrameDecoder(sequence).iter_frames(source, stream_index)` raises
  `ValueError("SELECTED_STREAM_MISMATCH")`
- `selected_frame_id = f"{stream_index}_{pts}_{ordinal:06d}"`
- `DecodeFailure(ValueError)` with `.reason`

`src/gate0/media_experiment.py`
- `load_media_corpus(path_or_document) -> MediaCorpus`
- `measure_revision(revision, *, input_root, ffprobe_path, ffmpeg_path,
  window_seconds=4, ...) -> MediaMeasurement`
- `measure_corpus(...)`; `MediaMeasurement.to_record()`, `.probe_evidence()`,
  `.revision_ref()`

## 3. Measured ffmpeg/ffprobe 9.0.2 behaviours the design depends on

1. `-show_frames` is **presentation order**; `-show_packets` is decode order.
   Frame-level `pkt_dts` is a PTS copy (98/100 frames) and absent for the 2
   EOF-flushed frames → never usable as DTS.
2. `pkt_duration` / `pkt_duration_time` no longer exist; use
   `frame=duration,duration_time`.
3. `-vsync` was removed in 9.x ("Unrecognized option 'vsync'"); use `-fps_mode`.
4. A truncated MP4 probes with **rc 0** and a valid partial JSON document, still
   claiming `nb_frames=100` while only 50 frames decode. `ffprobe` has no
   `-xerror`; `ffmpeg -xerror` (rc 183) or stderr/count reconciliation is needed.
   The decoder fail-closes on `partial file` / `Invalid NAL` stderr markers and on
   decoded-count vs declared-`nb_frames` mismatch.
5. `-select_streams <absolute index>` can silently select an audio stream (rc 0).
   Only `-select_streams v:<video ordinal>` plus `media_type`/`codec_type`
   validation is fail-closed; `ffmpeg -map 0:<absolute>` is fine.
6. Default `fps_mode` inflates VFR (10 → 21 frames). Byte-exact rawvideo decoding
   (`frames × W × H × 3`) requires `-fps_mode passthrough`.
7. `r_frame_rate` / `avg_frame_rate` are misleading for VFR (25/1 and 250/21 for
   an 11-frame 0.88 s stream). Only `time_base` + integer PTS are used.
8. `nb_frames`, `duration_ts`, format `duration` and `size` are hints: MKV emits
   `"N/A"`, truncated MP4 lies. Measured duration is derived from the selected
   stream's integer `duration_ts` with the stream time base, falling back only to
   an exact `Fraction(format.duration)` — never FPS arithmetic.
9. Repeated `-show_frames` runs are byte-identical, so the raw output digest is a
   stable measurement identity. Volatile fields (`pkt_pos`, `pkt_size`,
   `side_data_list`) are excluded from the canonical `probe_ref` input.
10. Zero-byte input yields rc 1 with a 5-byte valid-empty JSON body
    (`{\n\n}`) — the adapter distinguishes `SOURCE_UNREADABLE` (0 bytes) from
    `PROBE_TOOL_FAILED` (unparseable/no moov) before trusting output.
11. `side_data_list` breaks CSV parsing; all parsing is JSON-based.
12. Probe cost ≈ 23–39 ms (≈20 ms process startup); `-show_frames` reads ~96% of
    the media bytes, hence the larger decode timeout.

## 4. Media corpus contract (`gate0.media-corpus.v1`)

`media-corpus.json` (written by `tests/gate0/fixtures/generated-media/build_media_corpus.py`,
never committed) declares: `schema_version`, `corpus_mode: "media"`,
`corpus_kind: "generated_synthetic_media_not_experiment_evidence"`,
`window_seconds: 4`, `evaluation_revisions`, `development_revision`, `relations`,
`generation` (tool identities and generation parameters), and `revisions[]` with
`revision_id`, `occurrence_id`, `content_id`, relative `locator`, `relation_ids`,
`split` (`EVALUATION|DEVELOPMENT`), `window_count`, optional
`selected_stream_index` (null = unique-video-stream policy).

The corpus deliberately carries **no** declared frames, PTS, vectors or labels:
every frame-level fact is measured at run time, so the sampling path cannot
accidentally fall back to descriptor evidence. Labels/query vectors are reused
from the synthetic fixture set and remain `SYNTHETIC_FIXTURE`.
