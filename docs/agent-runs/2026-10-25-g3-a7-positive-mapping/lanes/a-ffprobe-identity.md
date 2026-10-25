# Lane A — FFprobe-side stream-identity evidence map (A-7, route R1)

| Field | Value |
|---|---|
| Lane | A (READ-ONLY evidence) |
| Question | Can an FFprobe global stream index be *positively* mapped to an ISO-BMFF `trak` ordinal? |
| Base SHA | `7b72e2b35716d4877d937c1eaff57cc160bc9c15` |
| Worktree | `.g3a7-worktrees/positive-mapping` |
| Write path | `docs/agent-runs/2026-10-25-g3-a7-positive-mapping/lanes/a-ffprobe-identity.md` (only file written) |
| Evidence legend | **MEASURED** = read in code at the base SHA or observed by executing a command in this lane; **NOT_OBSERVED** = not available / not yet measured (availability status, not an evidence class per root `AGENTS.md`) |

## Verdict (short)

The repo never reads FFprobe's container track identity. FFprobe 9.0.2 exposes the MP4 `tkhd.track_ID` as `streams[i].id` (hex string), and the R1 probe argv already requests that field, but no code path parses or carries it: the FVS path carries `selected_stream_index` (FFprobe global index) and reuses it verbatim as the ISO-BMFF **all-trak ordinal** in `src/gate3/container.py:145`. Positive mapping therefore does **not** exist today; equality of the two integers is an assumption that happens to hold for the examined synthetic containers but is asserted by construction, not proven by identity.

## FFprobe invocations (MEASURED, all reads at base SHA)

| # | file:line | Command (argv before source path) | Owner / route |
|---|---|---|---|
| 1 | `src/vip_fvs/real_source_probe.py:163-167` | `ffprobe -v error -of json -show_streams -show_format -show_frames -show_packets <path>`; `subprocess.run(..., shell=False, capture_output=True, check=False, timeout=30.0)` (`:168-170`, default `:124`) | `probe_real_source` — R1 prepare route, called from `src/vip_fvs/real_source_service.py:493-499` and `src/vip_fvs/cli.py:247` |
| 2 | `src/vip_fvs/cli.py:169-171` | `ffprobe -v error -of json -show_streams -show_format -show_frames <source>`, timeout 60 (`:172`) | `_fixture_source_probe` — synthetic fixture command, called `cli.py:249`; result persisted to `source-probe.json` (`cli.py:250-253`) |
| 3 | `src/vip_fvs/local_preview.py:673` | `ffprobe -v error -of json -show_streams -show_format <source>` | `LocalPreviewAdapter` multi-placement (v2) verify/render path |
| 4 | `src/vip_fvs/local_preview.py:764` | same argv on the temp render (`<temp>`) | output probe, same path |
| 5 | `src/vip_fvs/local_preview.py:909` | `ffprobe -v error -of json -show_streams -show_format <source>` | `LocalPreviewAdapter` single-placement path |
| 6 | `src/vip_fvs/local_preview.py:956` | same argv on `<temp>` | output probe, same path |
| 7 | `src/vip_fvs/real_preview_verifier.py:148` | `ffprobe -v error -of json -show_streams -show_format <source>`, timeout 60 (`:150`) | `_probe_source` ← `verify_preview` (`:295-297`, `:382`) |
| 8 | `src/vip_fvs/real_preview_verifier.py:454` | same argv on `<output>` | independent output probe (`:452-477`) |
| 9 | `src/gate0/media/probe.py:56-66`, invoked `:268-269` | `ffprobe -v error -print_format json -show_streams -show_format -show_entries <stream=...:format=...> -i <resolved>`, timeout 20 (`:38`) | `FfprobeAdapter.probe` — Gate-0 D1 route |
| 10 | `src/gate0/media/decode.py:184-192` | `ffprobe -v error -print_format json -show_streams <path>` (`_JSON_ARGUMENTS` = `("-print_format","json")` `:61`) | frame-sequence discovery, Gate-0 decode route |
| 11 | `src/gate0/media/decode.py:236-244` | `... -show_streams -select_streams v:<video_ordinal> <path>` | selected-stream confirmation |
| 12 | `src/gate0/media/decode.py:286-300` | `... -select_streams v:<video_ordinal> -show_frames -show_entries <allowlist> <path>` | presentation-evidence frame listing |

Non-invocation declaration worth citing: `src/vip_fvs/local_preview.py:199-201` digests the ffprobe argv surface `["-v","error","-of","json","-show_streams","-show_format"]` into `tool_configuration_digest` (so a later argv change invalidates authorizations).

## FFprobe fields consumed (MEASURED unless noted)

| Field | file:line | Purpose |
|---|---|---|
| `streams[].index` | `real_source_probe.py:110,114`; `gate0/media/probe.py:158-166`; `gate0/inventory.py:65`; `gate0/media/decode.py:205,227,268`; `local_preview.py:685,915`; `real_preview_verifier.py:156,159`; `cli.py:190` | the *only* stream identity in use; selection, ambiguity refusal, evidence-row filtering |
| `streams[].codec_type` | `real_source_probe.py:102`; `probe.py:163-168`; `decode.py:215,224`; `inventory.py:65`; `local_preview.py:684,771`; `real_preview_verifier.py:154,460` | video/audio/data/subtitle classification, video ambiguity refusals |
| `streams[].time_base` | `real_source_probe.py:192` + `:80-95` (strict `num/den` or `{num,den}`); `probe.py:175`; `decode.py:270`; `local_preview.py:686,772`; `real_preview_verifier.py:159,464` | exact rational timebase binding/equality |
| `streams[].duration_ts` | `local_preview.py:772` (output), `real_preview_verifier.py:467` (output); Gate-0 source: `probe.py:44-53` allowlist, `media_experiment.py:916-920` | output duration check; Gate-0 source duration in seconds |
| `streams[].nb_frames` | `probe.py:49` (allowlist), `ProbeStream` `:94`, `decode.py:283` | container-declared count (never treated as measurement, `decode.py:502`) |
| `streams[].has_b_frames`, `codec_name`, `start_time` | `probe.py:44-53`, `:145-172` | Gate-0 provenance fields only |
| `streams[].id` | **not read anywhere** (grep `track_id`/`"id"` over `src/vip_fvs`,`src/gate0`,`src/gate3` yields only `coordinator.py:379` `"track_id":"V1"` = timeline track label) | — |
| `format.*` | Gate-0 only: `probe.py:54` `FORMAT_FIELDS=("format_name","duration","size","start_time","nb_streams")`; `media_experiment.py:918-925` falls back to `format.duration`. `src/vip_fvs` never reads `format` (grep empty) | Gate-0 duration fallback |
| frame/packet `stream_index` | `ffprobe_frame_rows.py:131-145`; `real_source_service.py:291,339-346`; `local_preview.py:656,886-889`; `real_preview_verifier.py:128-132`; `cli.py:190` | per-row identity filter for PTS evidence |
| `best_effort_timestamp` / `pts` / `pkt_pts` | `ffprobe_frame_rows.py:22-27`; `real_source_service.py:347-351`; `local_preview.py:653-654,877-890`; `real_preview_verifier.py:118-119,135-136` | first valid alias contributes exactly one tick per row |

`streams[].id` / any `track_id` is therefore **NOT read**: the expected "no" is confirmed.

## Stream-index lifecycle (probe → request → refine → refine_adapter → plan/preview/QC)

1. **Probe capture**: `real_source_service.py:493-499` calls `probe_real_source(..., selected_stream_index=request.selected_stream_index)`; index chosen at `real_source_probe.py:98-117` (explicit selector or sole-video only) and stored on `RealSourceProbeBinding.selected_stream_index` (`:33`, set `:217`). Full payload is persisted verbatim to `probe-raw.json` / `probe-canonical.json` (`:198-206`), so ordering and `id` are physically retained but unparsed.
2. **Scope validation**: `real_source_service.py:209-211` (`PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH`); binding/snapshot equality `:500-505`.
3. **Into the refinement request**: `real_source_service.py:542-552` passes the same value as *both* `stream_index` and `selected_stream_index`; `refinement_adapter.py:302-303` refuses disagreement; field defined `src/gate3/refinement_request.py:24`, type-validated `:50-54`.
4. **Refine**: `refinement_adapter.py:182-185` calls `parse_iso_bmff_timing(path, selected_stream_index=request.selected_stream_index)`; `src/gate3/container.py:140-154` matches it by integer equality against `traks_index` (`:145`), i.e. the ordinal among **all** `moov` traks (`:165-169`), and returns `"stream_index": traks_index` (`:172`, `:190-201`). `refinement_adapter.py:194-217` refuses only when the derivation is `explicitly_selected_trak_ordinal` **and** `stream_count > 1`; a sole-video-trak container bypasses even that. Then `:218-224` requires measured `stream_index == request.selected_stream_index`.
5. **Gate-3 refine internals**: `src/gate3/refinement.py:90` (`facts["stream_index"] != stream_index` → refusal), `:139-146`, `:203-209` (`request["selected_stream_index"]` identity match), `:475-593` emits `stream_index`, `measured_stream_index` and `request_identity.selected_stream_index`.
6. **Verify**: `real_preview_verifier.py:382-386` re-probes the source and compares `measured_stream` to the carried index plus `PRODUCER_STREAM_MISMATCH` on the producer field; Gate-3 verifier `src/gate3/verify.py:41-48` re-parses the container with **no** selector (`parse_iso_bmff_timing(container_path)`) and compares `claimed_stream_index == measured_stream_index`; `src/gate3/evidence.py:112-118` forbids bool/float equivalence.
7. **Plan**: `src/vip_fvs/real_plan.py:274` publishes `"stream_index": summary["selected_stream_index"]`; `:320`, `:528` carry it into evidence-ref records.
8. **Preview**: `local_preview.py:685-687` re-probes and matches `int(s["index"]) == refinement["selected_stream_index"]`; `:694-698`/`:703-709` publish `stream_index` into source items/composition; `:743` uses it as FFmpeg `-map 0:<stream_index>`.
9. **Receipt/QC**: `real_preview_receipt.py:121,141,252,277,377,379,536` require and re-publish `selected_stream_index`; `real_preview_qc.py` (74 lines) never touches stream identity (output stream **count** only), so QC adds no identity evidence.
10. **Synthetic coordinator**: `coordinator.py:352-364` hardcodes `stream_index=0`/`selected_stream_index=0`.

## Ordinal-equality assumptions (each is a namespace collision, not identity proof)

| site | assumption | why it is not identity proof |
|---|---|---|
| `src/gate3/container.py:145` | caller's FFprobe global index == ordinal among all `moov` traks | FFprobe's `index` is its own enumeration of **streams**; `traks_index` is an enumeration of **boxes**. Equal only if ffprobe emits exactly one stream per trak in moov order — an empirical property, not read or checked |
| `src/vip_fvs/refinement_adapter.py:218-224` | measured trak ordinal == requested FFprobe index | compares two integers produced by different enumerations; the only guard (`:207-217`) is skipped for sole-video-trak containers |
| `src/gate3/refinement.py:90` | record `stream_index` == measured `stream_index` | both sides descend from the same assumed namespace |
| `src/gate3/verify.py:41-48` | declared == measured trak ordinal | re-derives with no selector; equality inherits the same assumption |
| `src/vip_fvs/local_preview.py:685,915` and `:743` | FFprobe index usable as FFmpeg `-map 0:<n>` | FFmpeg stream numbering *is* FFprobe stream numbering (same demuxer enumeration) — consistent within one file, still not linked to trak identity |
| `src/vip_fvs/coordinator.py:360-362` | literal `0` | synthetic single-video assumption |

## `track_ID` availability

- **MEASURED (this lane, self-generated `/tmp` files only)**: with the repo's exact R1 argv, ffprobe 9.0.2 emits `streams[].id` for `mov,mp4` as a **hex string of `tkhd.track_ID`**: track_ID 1→`"0x1"`, 2→`"0x2"`, 17→`"0x11"`, 1000→`"0x3e8"`; `int(id,16)` returns the declared track_ID. `packets_and_frames` rows carry `"type"` plus `"stream_index"` only (no per-row id).
- **Present today**: the field already exists in R1 artifacts because `real_source_probe.py:163-167` uses bare `-show_streams`/`-show_format` (no `-show_entries`), and the whole payload is persisted (`:200-206`). Nothing parses it.
- **Gate-0 route would need code change**: `src/gate0/media/probe.py:43-56` allowlists stream fields (no `"id"`) and passes `-show_entries` (`:56`, `:66`), so `id` is suppressed in that JSON (MEASURED: re-running the Gate-0 argv on a synthetic MP4 omits `id`).
- **To make a positive mapping possible** a future lane must: (a) add `id` to the requested/allowlisted fields for the FVS route (no argv change needed there) and to Gate-0 (`probe.py:43-56`, `ProbeStream` `:84-95`, `_parse_stream` `:145-172`); (b) parse `tkhd.track_ID` from container bytes — `src/gate3/container.py` parses only `mdhd`/`hdlr`/`stts` (`_trak_timing` `:132-139`), no `tkhd` handling exists (`grep tkhd src/gate3` → only `fixturegen.py:21`); (c) add both values to `MEASUREMENT_ARTIFACT_FIELDS` (`container.py:16-17`) plus a derivation constant, and have `_select_stream` (`:140-154`) match on track_ID rather than ordinal. Note `src/gate3/fixturegen.py:21` writes a non-spec `tkhd` whose track_ID lands at 0, so repo-generated fixtures report `id:"0x0"` (MEASURED) and cannot discriminate tracks as-is.

## Measured command evidence (this lane)

- `ffprobe -version` → `ffprobe version 9.0.2` (`/opt/homebrew/bin/ffprobe`). No repo files were modified; all media were built byte-wise under `/tmp/a7-probe/` with `src/gate3/fixturegen.py` box helpers plus a spec-correct 80-byte v0 `tkhd` (fixture only; repo untouched).
- Constructions probed with the R1 argv: 1 video trak (tid 1, 2, 17, 1000); 2 video traks (tid 2, 9); audio(tid 3)+video(tid 7); video(tid 7)+audio(tid 3); unknown handler `zzzz`(tid 5)+video(tid 9); `tmcd`(tid 5)+video(tid 9). All rc=0.
- In every construction `streams[i].index` equalled the moov `trak` ordinal and `streams[i].id` equalled that trak's track_ID; audio/unknown/`tmcd` traks were emitted as audio/data streams rather than dropped, so ordering stayed aligned. `parse_iso_bmff_timing` on the same bytes returned `stream_index` equal to the trak ordinal and refused a non-video ordinal (`selected stream 1 is not a video (vide) timing trak`).
- No construction produced an FFprobe-index ≠ trak-ordinal divergence; the equality remains unproven rather than refuted.

## Open / NOT_OBSERVED

- NOT_OBSERVED: any repo rule, schema field, or test that asserts FFprobe stream order == moov trak order; no counterexample search beyond the constructions above.
- NOT_OBSERVED: behaviour for fragmented MP4 (`moof`-carried samples), chapter/text/hint traks, or containers where ffprobe might suppress a trak — no real/archive media was touched in this lane.
- NOT_OBSERVED: whether `id` is a stable discriminator outside `mov,mp4` (Matroska `id` is a different namespace); R1 only binds mp4-family refusals elsewhere.
- NOT_OBSERVED: `streams[].id` in any Gate-0 probe artifact, and any consumer that would need to change shape for `track_ID`; no schema in `src/gate3` currently carries track_ID.
- NOT_OBSERVED: independent confirmation that FFprobe's `id` is *always* the `tkhd.track_ID` (documented external behaviour was not fetched; only self-generated files measured).
