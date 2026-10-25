# d-demux-verify — independent re-verification of disputed demux facts

Lane: `demux-verify`. Base: `813f1982416fda7cb5619c903a607df148df2140` (= origin/main at
worktree HEAD). Parent packet measured at `7b72e2b3`; this memo re-verifies only the
load-bearing facts the new cross-contract packet depends on, at the new base.
Scope: READ-ONLY synthetic experiments under `/tmp`; no tracked-file edits, no network, no
real/protected media, no commits. Only writable file: this memo.

## Environment

| item | observed |
|---|---|
| worktree | `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/worktrees/docs/g3-a7-cross-contract-integration-readiness-20261025` |
| HEAD | `813f1982416fda7cb5619c903a607df148df2140`; `git status --short` shows only the new untracked run dir |
| ffprobe | `/opt/homebrew/bin/ffprobe`, version `9.0.2`, libavformat `mov,mp4,m4a,3gp,3g2,mj2`, Apple clang 21.0.0 |
| interpreter | `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` = CPython **3.14.9**, numpy 2.5.3, pytest 8.3.3 |
| alt interpreter | `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` = 3.11.9, numpy 2.4.6, pytest 8.3.3 |
| unusable | `/usr/bin/python3` = 3.9.6 (no numpy); `/opt/homebrew/bin/python3` absent |
| fixtures | every MP4 built by the repo's `src/gate3/fixturegen.py` builders; never real media |

Scratch dir `/tmp/demux-verify/`: `bmff.py` (header-aware box find/patch: handles
`size == 1` 64-bit largesize with `header = 16`), `exp.py` → `results_e1_e4.json`,
`exp2.py` → `results_r24_e24.json`, `exp3.py` → `results_handlers.json`,
`exp4.py` → `results_adapter.json`. `ffprobe` invoked as
`/opt/homebrew/bin/ffprobe -v error -of json -show_streams <file>` (plus
`-show_format -show_frames -show_packets` only for the B-10 key inventory).

## Reproduction table

| # | disputed fact | command | observed | verdict |
|---|---|---|---|---|
| 1 | **E-1 positional id identity** | build 2-trak fixture (`build_multi_trak_mp4`, traks audio+video), patch each trak's `tkhd.track_ID` field with `bmff.py` (offset derivation below), then ffprobe | patched ids `[2,1]` in trak order → `streams[0].id="0x2"` (audio), `streams[1].id="0x1"` (video); forward `[1,2]` → `"0x1","0x2"`; single-trak patched `0x1234abcd` → `id="0x1234abcd"`; `0x1` → `"0x1"`; `0xffffffff` → `"0xffffffff"`; exit 0 | **MEASURED** |
| 2 | **E-3 fixture defect** | `ffprobe` the unpatched `build_mp4(media_timescale=1000, sample_deltas=(40,40,40))` | `streams[{index:0,id:"0x0",codec_type:"video",codec_tag_string:"synt",nb_frames:"3"}]`, exit 0, stderr `[mov,mp4,m4a,3gp,3g2,mj2 @ …] Sample size 1937007471 is too large`; tkhd payload hex `00000003 00000000 00000001 00000000 00000078 00000000` (version/flags=3, creation=0, modification=1, track_ID=0, reserved=120, duration=0); file 482 bytes, sha256 `5aa2b56e3adf43ad1a64296b6a8a4f44a00bcbfb2f13ca3d2ceaed8e9f327149` | **MEASURED** |
| 3 | **R-24 large-size tkhd** | `tkhd` box rewritten with `size == 1`, 64-bit `largesize = 100` (header 16), `creation=0xdeadbeef`, `modification=0`, `track_ID=0x2a`, `reserved=0`, `duration=120`; ffprobe; raw byte reads at box+20 vs header-aware payload+12 | ffprobe exit 0, `id="0x2a"`, `time_base="1/1000"`, `nb_frames="3"`; naive box-relative `+20` (abs. offset 172) reads `0xdeadbeef` = creation_time (WRONG); header-aware `payload+12` (abs. offset 180) reads `0x2a` (CORRECT); file 490 bytes | **MEASURED** |
| 4 | **E-4/E-23 one stream per trak** | ffprobe 4 shapes: audio+video, 2×video, video/soun/video, empty middle trak (trak with `tkhd` only) | all exit 0; one stream per `moov/trak` in box order; `streams[i].index == i`; empty middle trak still emitted (`codec_type:"data"`, `codec_tag_string:"[0][0][0][0]"`, `nb_frames:null`) | **MEASURED** |
| 5 | **E-24 fMP4** | minimal fMP4 `ftyp + moov[mvhd, trak(tkhd track_ID=7, mdia/mdhd/hdlr vide/minf/stbl with empty stts), mvex/trex] + moof[mfhd, traf[tfhd,trun]] + mdat` (558 B); then `gate3.container.parse_iso_bmff_timing` on it and on a non-fragmented control | ffprobe exit 0, `streams[{index:0,id:"0x7",codec_type:"video",time_base:"1/1000",nb_frames:null}]`; repo parser raises `ValueError("no timing-bearing trak")` (moov `stts` empty); control parses `nb_frames=3`, `stream_count=1`, pts `(0,40,80)` | **MEASURED** |
| 6 | **`review_bundle.py:~360` gate** | code read + run the real `vip_fvs.refinement_adapter.refine_retrieval_candidate` on the synthetic shapes (single trak; audio-then-video with correct video index 1; video/soun/video) | see "Gate" below; correct audio-then-video mapping `selected_stream_index=1` → `RefinementRefusal("stream identity is unproven: a container trak ordinal is not an FFprobe stream index")`; single trak → OK (`measured stream_index=0`, `MEASURED`, `binding_eligible=True`) | **MEASURED (code + upstream refusal); gate-level misjudgement NOT_OBSERVED** |
| 7 | **B-10 demuxer build identity** | ffprobe JSON key inventory; code read of `real_source_probe.py`, `real_source_service.py`, `local_preview.py`, `real_preview_receipt.py` | see "B-10" below | **(a) MEASURED absent; (b) NOT_REPRODUCED / impossible; (c) MEASURED partial mechanism** |
| 8 | **current suite state** | see "Suite state" | `5 passed`; `1223 passed, 1 xfailed` | **MEASURED** |
| 9 | **demuxer attribution assumption** | one demuxer build only; repo parser never reads `tkhd.track_ID` | a `streams[i].id` attribution to "the i-th trak of the same file" is an observed property of the one libavformat build, not independently confirmed | **LIMITATION** |

### Header-aware offset derivation (E-1 / E-3 / R-24)

Locate the `tkhd` box inside `moov/trak` by walking boxes (never a fixed offset):
`payload = box_start + (16 if size == 1 else 8)`; `version = payload[0]`;
for version 0, `track_ID` sits at `payload + 4 (version/flags) + 4 (creation) + 4
(modification) = payload + 12` (= `box_start + 20` for an 8-byte header). In the canonical
single-trak fixture `box_start = 152`, `payload = 160`, `track_ID` slot at 172; the observed
tkhd v0 payload is `00000003 00000000 00000001 00000000 00000000 0078 00000000`, i.e.
creation=0, modification=1, **track_ID=0**, reserved=0x78, duration=0. For version 1 (64-bit
creation/modification) `track_ID` moves to `payload + 20`.

## Corrections / non-reproductions

- No listed fact failed to reproduce. E-1, E-3, R-24, E-4/E-23, E-24 all reproduced at
  `813f1982` exactly as described for the prior packet.
- **E-3 is a fixture-generator defect, not a demuxer observation.** `src/gate3/fixturegen.py:21`
  is `def _tkhd(track,d):return _full(b"tkhd",0,3,struct.pack(">II",0,track)+b"\0"*4+struct.pack(">I",d)+b"\0"*64)`:
  the `track` argument lands in **modification_time**, so `track_ID` is always 0 and the
  declared-duration argument lands in `reserved` while `duration` stays 0. Consequently every
  `fixturegen`-built file reports `"0x0"`, and the E-1/E-4 fixtures had to be byte-patched to
  carry nonzero ids. ffprobe tolerates the displacement but warns
  `Sample size 1937007471 is too large`.
- **R-24 nuance.** A naive box-relative `+20` read is correct only for a version-0 box with an
  8-byte header; under `size == 1`/largesize it silently reads `creation_time` (observed:
  `0xdeadbeef` instead of `0x2a`). `src/gate3/container.py` `_boxes` already sets
  `header = 16` for largesize boxes and the repo's parser never reads `tkhd.track_ID`, so the
  repo parser is immune; the hazard is for third-party/naive readers of the offset.
- `streams[i].id` is lowercase hex with no zero padding (`0x0`, `0x1`, `0x1234abcd`).
- The reversed-ids case (`[2,1]`) proves `id` is a position-wise witness: ffprobe reports ids
  in trak order and does not sort by `track_ID`.
- `-show_frames -show_packets` JSON is nested under the single top-level key
  `packets_and_frames` (not `frames`/`packets`) in this build; this did not affect any claim.

## Gate at `src/vip_fvs/review_bundle.py:360`

Exact comparison, inside `_resolve_artifact_identity`:

```python
if artifact.get("stream_index") != refinement["selected_stream_index"]:
```

It is one conjunct in an identity chain that also compares the artifact's
`source_revision_id`, `source_content_digest` (against the payload source sha256), `time_domain`,
`start_ticks` and `end_ticks`; only the `stream_index` term crosses namespaces.

The two namespaces it equates:

- `artifact["stream_index"]` — written by the Gate-3 container measurement as the **0-based
  ordinal among all `moov/trak` boxes** (`src/gate3/container.py:172`
  `stream_index = selected["traks_index"]`).
- `refinement["selected_stream_index"]` — the **libavformat global stream index**, taken by
  `src/vip_fvs/real_source_probe.py` `_select_stream` as `int(stream["index"])` from ffprobe.

They are distinct namespaces and no mapping rule is authorized:
`src/vip_fvs/refinement_adapter.py:185-211` says "A-7 is (c) PENDING: the FFprobe global
stream index and the ISO-BMFF all-trak ordinal are distinct namespaces, and no mapping rule has
been authorized … any preceding non-video trak (or a second video trak) shifts one namespace
against the other. Interim rule is refusal only", and refuses a non-single-trak source when the
parser's derivation is the explicit ordinal. Behavioural result from the *real* adapter on a
synthetic audio-then-video file where the numerically correct mapping is video index 1 = trak
ordinal 1: `RefinementRefusal("stream identity is unproven: a container trak ordinal is not an
FFprobe stream index")`. Therefore a correct mapping with a preceding non-video stream is
**refused upstream** (the adapter runs before any authoritative refinement artifact exists),
not misjudged at line 360; the gate is only reachable for artifacts that survive that refusal
(single-trak, or a sole-video derivation that the adapter still refuses when
`stream_count > 1`). What line 360 itself does is accept numerically equal values without any
mapping proof; a coincidental equality could pass, but that misjudged accept was **NOT
OBSERVED** on the current real path because construction is blocked earlier. Also note
`_validate_payload` (`review_bundle.py:~205`) independently requires
`refinement["selected_stream_index"] == source["selected_stream_index"]` (both FFprobe
namespace).

## B-10 — demuxer build identity (facts only)

- **(a) ffprobe JSON carries no program/build/version field.** With the production argv
  (`-v error -of json -show_streams -show_format -show_frames -show_packets`) the top-level
  keys are exactly `["format", "packets_and_frames", "streams"]`. `streams[]` keys are
  `avg_frame_rate, codec_tag, codec_tag_string, codec_type, disposition, duration,
  duration_ts, has_b_frames, height, id, index, level, nb_frames, nb_read_packets,
  r_frame_rate, side_data_list, start_pts, start_time, tags, time_base, width` — no
  version/build/program key. `format` keys contain no build identity; `format.tags` for the
  synthetic files only `major_brand=isom`, `minor_version=512`,
  `compatible_brands=isomiso2mp41`. (`-show_programs` was not used and the production argv
  does not request it.) **MEASURED.**
- **(b) The persisted probe artifact cannot prove which build produced `streams[].id`.**
  `real_source_probe.py` runs `[executable, "-v", "error", "-of", "json", "-show_streams",
  "-show_format", "-show_frames", "-show_packets", path]`, canonicalizes only the stdout
  payload, sets `probe_digest = sha256(canonical payload)`, and writes `probe-raw.json` +
  `probe-canonical.json` under `<run>/probe/<digest>/`. `RealSourceProbeBinding` persists:
  source_path/revision/sha256/byte_count, selected_stream_index, timebase, ffprobe_json,
  probe_digest, raw/canonical artifact refs, policy_identity, source_locator,
  snapshot_evidence — **no executable path, hash, or version**. Two different ffprobe builds
  producing byte-identical payloads would yield the same digest and the same artifact path, so
  build attribution is not recoverable. **NOT_REPRODUCED (impossible from the artifact).**
- **(c) Existing repo mechanism.** `src/vip_fvs/local_preview.py:177` has
  `_tool_identity(path, label)` returning `{"path": str(path), "sha256": sha256(executable
  bytes), "version": "INJECTED_OR_NOT_OBSERVED"}`; it is used at `:584`/`:835`, its digest is
  compared against authorization (`ffprobe_tool_digest`) and persisted in the preview receipt
  `tooling` block as `{ffprobe_digest, ffmpeg_digest, configuration_digest}`
  (`real_preview_receipt.py:313`, `:592`), and the preview verifier consumes
  `artifact.ffprobe_tool["path"]` (`real_preview_verifier.py:296`, `:382`). The FVS probe path
  does **not** use it: `probe_real_source` receives `probe_executable` as a caller argument
  (`real_source_service.py:56-57` comment "must provide the executable identity"; CLI
  `--probe-executable` required at `cli.py:466`) but persists nothing about it; the
  `tool_identity` passed to the refinement adapter is the code label
  `{"name": "vip_fvs.real_source_service", "version": "v3"}`, not a build identity. So the
  repo has a tool-content-hash mechanism for the local-preview lane only, and its `version`
  field is explicitly *not observed*. **MEASURED.**

## Suite state

Interpreter used: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
(CPython 3.14.9, numpy 2.5.3, pytest 8.3.3). No installs, no network.

```
PYTHONPATH=experiments:src:. .venv/bin/python -m pytest tests/gate3/test_stream_namespace_safety.py -q
→ 5 passed in 0.14s

PYTHONPATH=experiments:src:. .venv/bin/python -m pytest tests/gate3 tests/vip_fvs -q
→ 1223 passed, 1 xfailed in 7.98s
```

No environment-caused failures, no collection/import errors, no skips; `vip_fvs` imports
require both `experiments` and `src` on `PYTHONPATH` (`persistent_local_index` lives under
`experiments/`). The `xfail` is expected.

## NOT_OBSERVED

- Any second demuxer or libavformat build: only `/opt/homebrew/bin/ffprobe` 9.0.2 was
  exercised. No independent demuxer (e.g. a different libavformat/ffmpeg, GStreamer, or a
  second parser) was run, so the E-1/E-4 identity behaviour is a single-build observation.
- Whether a numerically equal but semantically wrong stream mapping can pass
  `review_bundle.py:360` on the real path (blocked earlier by the adapter's A-7 refusal).
- Real/archive/edts/multi-`mdhd` media, codec-specific behaviour, or v1 (64-bit) `tkhd`
  fixtures: v0 only here.
- Fragmented MP4 with real samples/timing in `moof`/`trun`: the fMP4 probe had an empty
  `stts` and ffprobe reported `nb_frames: null`; the repo parser's fMP4 refusal was measured.
- The full prior 14-case / 24-case matrices: intentionally not repeated.

## Risks

- **Most dangerous for the packet if assumed rather than measured:** that
  `streams[i].index`/`streams[i].id` from ffprobe is interchangeable with the ISO-BMFF
  all-trak ordinal used by the Gate-3 parser (`stream_index`). The repo's own adapter treats
  this as *unproven* (A-7 pending) and refuses any multi-trak source with an explicit ordinal
  — including a correct mapping with a preceding non-video stream — while
  `review_bundle.py:360` directly compares the two namespaces. A packet that assumes the
  probe's video index identifies the i-th `trak` overstates what the pipeline can currently
  bind and could mark cross-contract integration ready on an unauthorized mapping.
- E-3 makes every `fixturegen` fixture report `id="0x0"`; any test or packet claim relying on
  fixture ids without a byte patch is vacuous, and the "Sample size … too large" warning
  indicates displaced tkhd fields that real demuxers may interpret differently.
- B-10: no probe/receipt provenance ties `streams[].id` semantics to a libavformat build; the
  identity rule (`id` = lowercase hex of `tkhd.track_ID`) is a build-specific implementation
  property and only one build was observed. The preview lane's executable SHA-256 mechanism is
  not wired into the FVS probe path.
- All fixtures are synthetic (`codec_tag_string "synt"`, no real samples); media with real
  codecs, `edts`, or multiple `mdhd` may expose different ffprobe stream/id behaviour.
