# Lane b — code-interface (read-only trace for Gate-3 A-7 / policy P2)

Lane: `code-interface` · Base SHA `813f1982416fda7cb5619c903a607df148df2140` (= origin/main at trace time)
Scope: read-only. No source/test/schema edits, no commits, no merge. All anchors re-verified at this base
(the disposition packet cites `7b72e2b3`; line numbers match at this base except where marked).
Namespaces: **TR** = ISO-BMFF container namespace (all-trak ordinal, `traks_index`, `tkhd.track_ID`);
**FF** = FFprobe/ffmpeg demuxer namespace (global `streams[].index`, `streams[].id`, `-map 0:N`);
**IX** = adapter/interchange layer; **B** = source bytes.

## 0. Bottom line (CODE-STATE unless marked)
1. **The equality checks that look like mapping proof are tautological today.** `refinement_adapter.py:183` parses with
   `selected_stream_index=j`, and `container.py:140-154` selects the trak whose `traks_index==j` and publishes
   `stream_index=traks_index` (`container.py:186`). So the later `measured_stream != request.selected_stream_index`
   guard (`refinement_adapter.py:218-224`) cannot fail in named-bytes mode; same for `refinement.py:65`+`:92`.
   They are conflation assertions, not identity evidence.
2. **The only thing preventing displacement from binding is the count guard** at `refinement_adapter.py:194-217`
   (explicit derivation AND `stream_count>1` ⇒ refuse). Real path always passes an explicit selector
   (`real_source_service.py:540-552`), so every multi-trak real container already refuses; only single-trak
   containers bind. Relaxing that guard without a proof would let a displaced (k≠j) multi-trak artifact bind.
3. **No code anywhere reads `streams[].id` or `tkhd.track_ID`.** `grep -rn "tkhd" src tests` returns only
   `src/gate3/fixturegen.py:21,65`. The `id` string is persisted (`real_source_probe.py:198-206` writes the whole
   ffprobe JSON) and never consumed. So P2 requires new code; it can be added without editing any frozen file.
4. **Re-derivation is feasible with zero schema change** because the persisted refinement artifact already carries
   `source_probe_artifact_ref` + `source_probe_digest` (`real_source_service.py:609-610`, outside the digest
   projection) and the bundle carries `source.probe_artifact_ref`/`probe_digest` (`schemas/vip_fvs/review_bundle.v3.json`
   requires both). Storing a proof is a closed-contract break (see B-3).
5. **B-7 is cheap in authority and cheap in blast radius**: `_tkhd` already emits a spec-sized 92-byte box; only
   field positions are shifted, so the fix keeps payload 84 / box 92. No test pins fixturegen bytes.

## 1. Interface map

| Symbol | path:line | Exact signature / behavior | NS |
|---|---|---|---|
| `_boxes` | `src/gate3/container.py:60` | `_boxes(raw,start=0,end=None)`; yields `(typ,payload_start,box_end,box_start)`; header-aware: `size==1`→`>Q` at pos+8, `header=16`; `size==0`→end-pos; rejects `size<header`/overflow. Private, **no `__all__` in module** ⇒ importable. | B/TR |
| `_find`, `_find_path` | `container.py:75,79` | `_find(raw,typ,start,end)->(a,b,pos)|None`; `_find_path(raw,path,...)` nested lookup. | TR |
| `_select_stream` | `container.py:140` | explicit `selected_stream_index` must be exact non-negative int (bool rejected), must equal a `traks_index`, target `handler==vide`, else `ValueError("selected stream N …")`; returns `(trak, EXPLICIT_SELECTION_DERIVATION)`. `None` selector: exactly one timing-bearing vide trak → `(trak, SOLE_VIDEO_DERIVATION)`, else ValueError ambiguous/none. | TR |
| `parse_iso_bmff_timing_bytes` | `container.py:155` | `(raw,*,selected_stream_index=None)`; builds `traks=[direct moov/trak children]` (`:165`), assigns `traks_index=idx` **before** `_trak_timing` filter (`:167-169`), `stream_count=len(traks)` (`:199`). | TR |
| parser key set | `container.py:190-201` | 20 keys: `media_timescale,duration_ts,duration_consistency,pts_ticks,presentation_pts_ticks,dts_ticks,composition_offsets,has_b_frames,pts_equals_dts,tail_duration_ticks,nb_frames,media_time_offset,presentation_origin_ticks,stream_index,stream_count,stream_handler,stream_identity_derivation,selected_stream_index,derivation,source_bytes_sha256`. **No `tkhd`/`track_ID`.** | TR |
| `parse_iso_bmff_timing` | `container.py:202` | `(path,*,selected_stream_index=None)` → `read_bytes()` then bytes entry point. | TR |
| `verified_measurement_artifact` | `container.py:205` | `(artifact,*,require_resolved_bytes=False)`; validates `MEASUREMENT_ARTIFACT_FIELDS` (`:16-17`), resolves declared byte source (`source_path`/`container_path`/`files_hashing_to_declared_digest`) and re-parses at `:268`, compares pts/timescale/nb_frames/duration/consistency/count `:272-275`. | TR/B |
| constants | `container.py:13-15` | `VIDEO_HANDLER=b"vide"`, `SOLE_VIDEO_DERIVATION="sole_timing_bearing_video_trak"`, `EXPLICIT_SELECTION_DERIVATION="explicitly_selected_trak_ordinal"`. | IX |
| `_tkhd` | `src/gate3/fixturegen.py:21` | `_full(b"tkhd",0,3,struct.pack(">II",0,track)+b"\0"*4+struct.pack(">I",d)+b"\0"*64)`; payload 84 / box 92; fields shifted: creation_time=0, modification_time=`track`, track_ID=0, reserved=`d`, duration=0. | B |
| `_box`/`_full` | `fixturegen.py:17,18` | `_box(k,p)=len+8 header`; `_full(k,v,f,p)=_box(k, version+flags3+p)`. | B |
| `_trak_bytes` | `fixturegen.py:54` | `(*,media_timescale,sample_deltas,track=1,handler=b"vide",media_time_offset=0,edit_media_times=None,ctts_offsets=None,declared_duration=None)`; calls `_tkhd(track,declared)` at `:65`. | B |
| `build_mp4` | `fixturegen.py:66` | `(*,media_timescale,sample_deltas,media_time_offset=0,variant_tag=b"",declared_duration=None,ctts_offsets=None,handler=b"vide",edit_media_times=None)`; one trak, `track=1` default. | B |
| `build_multi_trak_mp4` | `fixturegen.py:73` | `(*,media_timescale,traks)`; `:76` `_trak_bytes(track=i+1,**t)` ⇒ ordinal only in modification_time; every `track_ID=0`. | B |
| `RECIPES` / consumer | `fixturegen.py:78-92` | 12 recipes; only consumers are `build_recipe`/`generate_fixture` (`:103,:112`) — no test reads `RECIPES` directly (grep). | B |
| `RefinementResult` / `RefinementRefusal` | `src/vip_fvs/refinement_adapter.py:19,28` | frozen dataclass `(candidate,measured_refinement,binding_eligible,source_digest_before,source_digest_after)`; `Refusal(ValueError)` message-only, no typed code. | IX |
| `refine_requested_candidate` | `refinement_adapter.py:144-151` | `(request, candidate_provenance, *, tool_identity=None, declared_rate=None, snapshot_evidence=None)`. Digest check `:165`; parse `:183`; refusal sites `:194-217` (explicit AND count>1) and `:218-224` (int equality); media timescale `:226`; `:251-267` calls `refine(..., stream_index=request.selected_stream_index)` (FF value used as container selector); digest before/after `:268-270`. **No probe-artifact parameter.** | IX |
| `refine_retrieval_candidate` | `refinement_adapter.py:281-294` | compat wrapper, `stream_index=0`, `selected_stream_index=None`; delegates. `src/gate3/refinement_request.py:24` makes selector a required int in the request record. | IX |
| `_resolve_byte_authority` | `src/gate3/refinement.py:56-59` | `(*,table,source_content_digest,stream_index,container_path,measurement_artifact,selected_stream_index,ordinal_space=False,measurement_artifact_path=None)`; container mode `:65` `parse_iso_bmff_timing(container_path,selected_stream_index=...)`; digest `:83`; **`:92` `if facts["stream_index"]!=stream_index: blocked STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES`** (vacuous in named-bytes mode). | TR/IX |
| refinement record | `refinement.py:612-635` | `stream_index=facts["stream_index"]` (`:617`), `source_content_digest=facts["source_bytes_sha256"]`, `evidence_digest=authority.evidence_digest(...)` (`:634`). | TR |
| `VerifiedSourceTemporalBindingV2` / evidence sets | `src/vip_fvs/source_snapshot.py:158-178` | `_V1_EVIDENCE_FIELDS` (13) + `_V2_ADDITIONAL_EVIDENCE_FIELDS` (7) = 20; `stream_count`/`selected_stream_index` in v1, `stream_handler`+`stream_identity_derivation` in v2. **Not mirrored in any JSON Schema** (grep: no `stream_identity_derivation` under `schemas/`). | IX |
| `bind_temporal_authority` (v1) | `source_snapshot.py:640` | `(snapshot,*,selected_stream_index,declared_vfr,declared_reordering)`; re-parses snapshot bytes; body built `:707-721`; no probe input. | B |
| `bind_temporal_authority_v2` | `source_snapshot.py:742` | same signature; digest check `:783`, `stream_index` check `:785`, `:796` reads derivation, validation `:798-814` incl. `:810` handler must be `vide`, `:811` derivation any non-empty string; body `:837-858`. | B |
| `verify_temporal_authority` | `source_snapshot.py:884` | version dispatch `:896-908`; v1 set exact `:903`; identity type check `:967`. **Zero production callers** (grep: only tests). | B |
| `_resolve_artifact_identity` / bundle gate | `src/vip_fvs/review_bundle.py:330-365` | checks artifact canonical JSON, `evidence_digest`, `authority.assert_evidence_digest` `:340`, `is_binding_eligible` `:342`, snapshot identity `:348-352`, **`:360` `artifact.get("stream_index") != refinement["selected_stream_index"]`** ⇒ "persisted refinement identity does not match bundle". | IX: TR vs FF |
| `ReviewBundle.create` | `review_bundle.py:376` | requires persisted artifact, v3 iff `source.snapshot` present `:388`, `_validate_payload` `:389`, dependency digest `:390-393`. | IX |
| `RealSourceProbeBinding` | `src/vip_fvs/real_source_probe.py:28-43` | fields incl. `selected_stream_index:int`, `ffprobe_json:Mapping`, `probe_digest`, `probe_artifact_ref`, `*_probe_artifact_ref`, `snapshot_evidence`. **No executable/build field.** | FF |
| `probe_real_source` | `real_source_probe.py:120-132` | `(source_path,*,executable,timeout_seconds=30.0,selected_stream_index=None,source_revision_id,policy_identity,run_dir=None,runner=None,source_locator=None,snapshot_evidence=None)`. argv `:163-167` = `-v error -of json -show_streams -show_format -show_frames -show_packets <path>` (includes `id`). Persists raw+canonical JSON `:198-206`; digest = sha256(canonical). | FF |
| `_select_stream` (probe) | `real_source_probe.py:98-117` | filters `codec_type=="video"`, matches `index`; `AMBIGUOUS_VIDEO_STREAM` / `NO_VIDEO_STREAM`. Ignores `id`. | FF |
| `_evidence_facts` | `src/vip_fvs/real_preview_verifier.py:95` | `(path,expected_digest,selected_stream=None)`; accepts either probe frames (`best_effort_timestamp`) or a container-measurement payload (`pts_ticks`+`stream_index`); `:113` `payload.get("stream_index")!=selected_stream` ⇒ `SOURCE_PTS_EVIDENCE_INVALID`; `:143` requires PTS set. | FF/TR mixed |
| `_probe_source` | `real_preview_verifier.py:147-159` | `(*,source,executable,runner,selected_stream=None)`; argv `-v error -of json -show_streams -show_format`; `SOURCE_STREAM_AMBIGUOUS`; returns FF index+time_base. | FF |
| `verify_preview` | `real_preview_verifier.py:200` | compares artifact vs refinement: revision `:358`, interval `:364`, timebase `:366`; evidence path `:370-372` (`SOURCE_PTS_EVIDENCE_REQUIRED` `:373`); **`:374-376` STREAM_MISMATCH (evidence `stream_index` vs FF selector)**; digest `:377-378`; timescale `:379-380`; `_probe_source` `:382`; **`:384` STREAM_MISMATCH (FF vs FF)**; **`:386` PRODUCER_STREAM_MISMATCH** (declared FF vs measured FF); timebase `:388`; PTS membership `:391-402`; tail `:402`; `expected_stream_index` fallback `:403-404`. `__all__` `:479`. | FF (+TR at :374) |
| `_tool_identity` | `src/vip_fvs/local_preview.py:177-184` | returns `{"path","sha256","version":"INJECTED_OR_NOT_OBSERVED"}` — executable digest only. | tooling |
| preview source probe | `local_preview.py:673-689` | re-runs ffprobe on each source, selects `codec_type=="video"` and `int(s["index"])==refinement["selected_stream_index"]`, requires 1 match + equal time_base, else `PROBE_MISMATCH`. | FF |
| render mapping | `local_preview.py:739-745` | `["-map", f"0:{stream_index}"]` where `stream_index=record["stream_index"]` from `refinement["selected_stream_index"]` (`:694,:706`) ⇒ render consumes the **FF** index as an ffmpeg stream specifier. | FF |
| QC re-measure | `src/gate3/qc.py:17-20` | independent `parse_iso_bmff_timing(inputs[0])` with **no selector**; multi-video ValueError caught `:18` as `QC_NAMED_BYTES_UNMEASURABLE`; `:20` handles non-integer stream_index. | TR |
| plan digest | `src/gate3/plan.py:163` | projects `refinement_id` + `evidence_digest` only; stream identity excluded (`:73` is `is_binding_eligible`). | IX |
| coordinator fixture path | `src/vip_fvs/coordinator.py:333,352-364,417` | hardcodes `stream_index=0`; synthetic `tool_identity={"name":"gate3.synthetic","version":"v1"}` `:361`. | B/IX |

## 2. Ownership & freeze

| Path | Status | Evidence |
|---|---|---|
| `src/gate3/container.py` | **FROZEN by decision + packet**; no `__all__`, private names importable but editing = delta | packet §9 S3 frozen list; A′-7 decision "No edits under `src/gate3/**`"; `src/gate3/AGENTS.md` (no explicit no-delta clause of its own) |
| `src/gate3/**` | red-tape: T1–T11 frozen; RED→GREEN required; exact writable ownership only | `src/gate3/AGENTS.md:1-17` |
| `src/gate3/fixturegen.py` | ordinary code but under `src/gate3/**` ⇒ needs explicit delta grant (S2) | packet §9 S2/S3; A′-7 boundary |
| `src/vip_fvs/source_snapshot.py` | **FROZEN** (packet S3 + A′-7) | packet §9; A′-7 "no change to v1 historical evidence contracts" |
| `src/vip_fvs/real_source_probe.py` | **FROZEN** (packet S3) | packet §9 S3 |
| `src/vip_fvs/review_bundle.py`, `local_preview.py`, `real_preview_verifier.py` | ordinary; S1 write scope includes verifier only; A′-7 boundary says no edits to "shared preview/verifier" **in that scope** | packet §9 S1 |
| `schemas/**` | closed contracts (`additionalProperties:false`; `review_bundle.v3.json:6` and source block `:47-105`) | grep |
| `src/gate3/stream_identity_mapping.py` (proposed) | does not exist; new file needs B-9 + A-6 reopen | packet §1/§9 S3 |
| nested AGENTS.md | only `./AGENTS.md` and `./src/gate3/AGENTS.md`; **no** `src/vip_fvs/AGENTS.md`, no `tests/AGENTS.md` | `find -name AGENTS.md` |
| provider/archive/frozen surfaces | production export, real media, Gate promotion excluded | root `AGENTS.md` (unchanged) |

## 3. B-2 / B-9 — where the `tkhd` facts live

| Option | Consequence | Decision needed |
|---|---|---|
| **O-A new `src/gate3/stream_identity_mapping.py`** | imports `_boxes`, `VIDEO_HANDLER`, `*_DERIVATION`, `parse_iso_bmff_timing` from frozen `container.py` with no edit; single ISO-BMFF reader; testable against `fixturegen`; cleanest authority line | **B-9** (second Gate-3 container module) + A-6 matrix reopen; packet S3 already contemplates it |
| **O-B new `src/vip_fvs/stream_identity_mapping.py`** | avoids Gate-3 module decision, but either imports a private symbol across packages or duplicates a box reader ⇒ second parser (packet S3 explicitly rejects this) | B-2 decision accepting a cross-package private import (documented) *or* rejecting |
| **O-C extend `container.py`** — new key in `parse_iso_bmff_timing` | key would flow into sealed v2 body key set (closed 20 keys) and digest-bound receipts ⇒ schema/evidence delta + digest break | B-9 + evidence-contract delta |
| **O-C′ extend `container.py`** — new *separate* function `parse_tkhd_track_ids(raw)` (no change to existing parser dict) | no schema change, no digest change; but edits a frozen file | explicit `container.py` edit delta (packet global STOP currently forbids) |

Recommendation-space: O-A if a second container module is cheaper to authorize than a frozen edit (it is: one
decision, no schema/digest risk); O-C′ only if the owner prefers zero new modules, at the price of touching the
frozen parser file. O-B is the weakest (second parser or private cross-package import). O-C is the most expensive.

## 4. B-3 — store vs re-derive

**Store** requires: (a) a new key in the temporal evidence body ⇒ `source_snapshot.py:158-178` set + `:707-721`/`:837-858`
body + `:147` `as_evidence` + `:942-974` verify (frozen file, code-closed contract, **no JSON Schema to fall back on**);
(b) if carried on the refinement record ⇒ `authority.evidence_digest` projection changes ⇒ every existing artifact's
`evidence_digest` stops revalidating (`review_bundle.py:340-345`); (c) if carried on the bundle/receipt ⇒
`schemas/vip_fvs/review_bundle.v3.json:6` + `real_receipt.v2.json` `additionalProperties:false` ⇒ schema v4.
Authority: new owner decision + evidence-contract version bump. Cost: high; migration of any archived artifact.

**Re-derive** inputs already available, no schema change:
- `real_source_service.py:540-552`: `probe` object in scope (`probe.canonical_probe_artifact_ref`, `probe_digest`,
  `source_path`, `selected_stream_index`) *before* publication ⇒ can refuse pre-persist; adapter would need a new kwarg.
- `refinement_adapter.py:183-194`: `path` + `request.expected_source_sha256` + `measured["source_bytes_sha256"]`
  (declared digest available and already checked at `:165`), but **no probe ids** ⇒ new parameter.
- `review_bundle.py:330-365`: refinement artifact references both namespaces (`source_probe_artifact_ref`/`_digest`
  at `real_source_service.py:609-610`; `source_content_digest` at `refinement.py:617`; bundle `source.probe_artifact_ref`
  + `probe_digest` + `source_sha256` + v3 `snapshot.snapshot_path`) ⇒ both re-derivable here, no shape change.
- `real_preview_verifier.py:370-386`: `refinement["source_probe_artifact_ref"]` + `source_path` + evidence path ⇒
  same, no shape change.
Sufficiency: re-derive **at the consumers** (bundle validation + verifier) keeps `review_bundle`/preview truthful for
artifacts that reach those consumers. Re-derive **only in the adapter is not sufficient**: a bundle can be created
from a persisted refinement artifact produced by another producer, which never passed this adapter. Storing is not
needed for truth, only for offline/portable proof; if the owner requires a self-contained artifact claim, that is a
separate evidence-contract decision, not a code-placement choice.

## 5. B-5 — preview/verifier refusal scope

Every comparison/refusal surface in scope, with domain pairing and today's detection ability (all **NO** for the P2 target):

| Surface | path:line | Compares | Pairing | Detects namespace divergence? |
|---|---|---|---|---|
| `SOURCE_PTS_EVIDENCE_INVALID` | `real_preview_verifier.py:100,104,114,122,143` | payload digest/shape; `:113` payload `stream_index` vs FF selector | FF↔FF if probe-shaped; **FF↔TR if container-measurement-shaped** | No — equality of integers is not identity; a displaced payload that happens to carry the FF number passes |
| `SOURCE_PTS_EVIDENCE_REQUIRED` | `:371-373` | absence of evidence path | — | No |
| `STREAM_MISMATCH` | `:374-376` | evidence `stream_index` vs refinement FF selector | FF↔TR (mixed) | No |
| `STREAM_MISMATCH` | `:384` | measured FF vs refinement FF selector | FF↔FF | No |
| `PRODUCER_STREAM_MISMATCH` | `:386` | declared `artifact.selected_stream_index` vs measured FF | FF↔FF | No |
| `TIMEBASE_MISMATCH` | `:366,379-380,388` | timebase pairs | FF↔FF / B | No |
| `PTS_NOT_MEASURED`, `STREAM_TAIL_NOT_SUPPORTED` | `:391-402` | interval membership in measured FF PTS | FF↔FF | No |
| `expected_stream_index` | `:403-404` | declared FF vs expected FF | FF↔FF | No |
| `OUTPUT_*` | `:450-478` | rendered output streams/timebase/duration | FF | No |
| `PROBE_MISMATCH` | `local_preview.py:685-689` | source ffprobe video stream by `index==selected` + timebase | FF↔FF | No |
| render `-map 0:{stream_index}` | `local_preview.py:739-745` | FF index consumed as ffmpeg selector | FF (both demuxer namespace) | No — it *requires* the FF index; substituting TR ordinal would mis-map |
| evidence rows | `local_preview.py:886` | rows `stream_index` vs refinement FF | FF↔FF | No |
| `SOURCE_PTS_EVIDENCE_INVALID`/`NOT_OBSERVED` | `local_preview.py:664,871,896,900` | digest/row PTS | FF↔B | No |
| `_evidence_facts` selector | `real_preview_verifier.py:113` | as above | mixed | No |
| `review_bundle` gate | `review_bundle.py:360` | artifact `stream_index` (TR all-trak ordinal, `refinement.py:617`) vs refinement `selected_stream_index` (FF) | **TR↔FF** | Not detection: it *enforces* numeric equality, so it refuses a producer-declared displacement, but cannot see `tkhd`/`id` |
| byte-authority gate | `refinement.py:92` | facts `stream_index` (TR) vs caller selector (FF) | TR↔FF | No — tautological in named-bytes mode; meaningful only for persisted measurement artifacts |
| adapter count guard | `refinement_adapter.py:194-217` | derivation label + `stream_count` | IX | Not detection; it refuses *all* multi-trak explicit-selection artifacts |

Minimal truthful hardening that changes no artifact shape: (i) tighten the seal vocabulary at `source_snapshot.py:811`
to accept only the two parser constants instead of any non-empty string — today **zero** artifacts that bind would be
refused (all `stream_identity_derivation` values originate at `container.py:14-15`; grep), it is a pure scope reduction
but edits a frozen file; (ii) label the evidence shape in `_evidence_facts` and refuse a container-measurement payload
as cross-namespace evidence for the selector unless a mapping proof is present — this **would refuse artifacts that
validate today**, namely synthetic/one-probe payloads used at `real_preview_verifier.py:374`: tests building mixed
payloads (`tests/vip_fvs/unit/test_real_preview_verifier_qc.py`, `tests/vip_fvs/unit/test_real_preview_qc.py`,
`tests/vip_fvs/unit/test_real_plan.py:39-49`) and, in principle, any bundle whose `source_probe_artifact_ref` names a
container measurement rather than a probe JSON. (iii) `review_bundle.py:360` and render `-map` must not be relaxed:
they are the only places that keep the TR/FF conflation from being silently taken as identity, and under P2 positional
identity forces k==j so they remain true.

## 6. B-7 — fixture generator fix + blast radius

Exact fix (payload stays 84, box stays 92):
`_tkhd(track,d)` → `_full(b"tkhd",0,3,struct.pack(">IIIII",0,0,track,0,d)+b"\0"*60)` i.e. creation_time=0,
modification_time=0, track_ID=`track`, reserved=0, duration=`d`, then 60 reserved bytes. Optional `track_id=None`
parameter defaulting to `track`; `_trak_bytes`/`build_mp4`/`build_multi_trak_mp4` pass ids 1..n (distinct as a
by-product of `track=i+1`; independent `track_id` needed only for duplicate/reversed matrices).

New builders the RED matrix needs (`R-10,R-11,R-13,R-24` and explicit controls): `build_no_tkhd_mp4`,
`build_short_tkhd_mp4` (tkhd size 8 / truncated payload), `build_large_size_tkhd_mp4` (`size==1` + 64-bit size),
`build_duplicate_track_id_mp4`, `build_missing_timing_trak_mp4` (a `trak` with no timing ⇒ `stream_count>len(timing)`),
`build_reversed_track_ids_mp4`. `RECIPES`/`generate_fixture` must gain at least one consuming test (`E-12`: `RECIPES` is
dead today).

Blast radius — files importing `build_mp4`/`build_multi_trak_mp4`/`build_recipe` at this base:
`src/vip_fvs/coordinator.py`; `tests/gate3/test_fvs_synthetic.py`; `tests/gate3/test_stream_namespace_safety.py`;
`tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`;
`tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py`;
`tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py`;
`tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py`;
`tests/vip_fvs/integration/test_real_preview_cli.py`; `tests/vip_fvs/integration/test_real_source_prepare.py`;
`tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`;
`tests/vip_fvs/unit/test_real_plan.py`; `tests/vip_fvs/unit/test_real_source_temporal_authority.py`;
`tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py`;
`tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py`;
`tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py`;
`tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py`;
`tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py`
(plus `src/gate3/fixturegen.py` itself; `src/gate3/functional_prototype.py:129-133` consumes `RECIPES`).
Every constructed fixture's sha256/digest changes; **no committed pin of fixturegen bytes exists** — the 64-hex
constants in tests are Gate-0 signature fixtures, snapshot evidence dicts and legacy bundle digests, none derived from
`fixturegen` output (verified by grep). None of the importers executes a real ffprobe binary (no `shutil.which`/skip
guards in the two integration importers; they inject runners), so ffprobe-visible changes (nonzero tkhd duration ⇒
different `format.duration`/`duration_time`) are not asserted by those tests — CODE-STATE; confirm at S2 RED.
**Stop-and-report guard:** stop and report base SHA + failing test if (a) any pin/golden digest or exact `byte_count`
outside the documented R-01..R-04 flips changes, (b) any real-ffprobe-derived duration/timing assertion changes, or
(c) any test asserts a value that is not recomputed from the measured dict.

## 7. B-10 — demuxer-build identity

What the artifact can prove today: (i) exact source bytes (`source_sha256`, `probe_digest` over canonical ffprobe JSON);
(ii) the retried FFprobe JSON including `streams[].id` (`real_source_probe.py:198-206`); (iii) at preview/verify only,
the ffprobe **executable** sha256 (`local_preview.py:177-184` → receipt `tooling.ffprobe_digest`,
`real_preview_receipt.py:313`, schema `real_preview_receipt.v1.json`; verifier `artifact.ffprobe_tool`). It cannot
prove: the libavformat/demuxer build, `ffprobe -version` banner, or that the demuxer that produced the persisted JSON
is the demuxer in use now — and the probe persist path records no tool identity at all. Gate-0 has a version/arch/
executable triple (`src/gate0/feasibility/macos_stage_b_evidence_authority.py:92,140`) but that is a different
subsystem and route.

| Option | Cost | Authority |
|---|---|---|
| O1 record at probe persist (hash `executable_path.read_bytes()`; optionally a separate `-version` invocation or a same-dir `tool.json` sidecar; leave canonical JSON/digest untouched) | small delta in `real_source_probe.py` + one test; no downstream digest change if stored outside the canonical artifact | **frozen-file delta grant** (packet S3 lists it frozen); a `-version` subprocess is a probe-boundary change, not an argv change — separate ack |
| O2 record at bind (`source_snapshot`) | executable absent; frozen | reject |
| O3 refuse-if-unrecorded at adapter | refuses every artifact on today's bind path (no recorded build anywhere) ⇒ breaks current binds; needs O1 + migration | high; only after O1 |
| O4 status quo: compare preview-receipt `ffprobe_digest` with the current binary at verify | zero code; artifact-local only | none (already in force) |

Recommendation-space: O1-sidecar + O4 comparison; until O1 lands, P2 reports demuxer-build currency as
`NOT_OBSERVED`/`BLOCKED_ON_B10` rather than `VERIFIED`. Binary digest is a build **proxy**, not demuxer version.

## 8. Source-native timing protection (what P2 must not weaken)

Timing facts are container-native: `media_timescale` from `mdhd` (`container.py:187`), `pts_ticks`/`dts_ticks`/
`composition_offsets` from `stts`/`ctts` (`container.py:188-196`), `duration_ts`/`tail`/`presentation_origin_ticks`
from `mdhd`+`elst` (`:197-199`). Refinement authority is the container re-measure (`refinement_adapter.py:183`,
`refinement.py:65`), not probe-reported timestamps; `_resolve_byte_authority` additionally binds the caller's PTS table
to the retained enumeration (`refinement.py:97-99`). P2 must therefore: (1) keep `selected_stream_index` = FF index as
the API selector and never reinterpret it as an ordinal (the parser selects on `traks_index`, so an FF index is only
valid where k==j — which the proof must establish); (2) keep the timing authority bound to the *same physical trak*
the probe stream named — currently guaranteed only by the constructor tautology, so the proof replaces an assumption
that is already load-bearing; (3) never derive frames/timing from `seconds × nominal FPS` (root `AGENTS.md`,
`src/gate3/AGENTS.md`); (4) never re-render/normalize/remux the source (read-only digest checks at
`refinement_adapter.py:268-270`); (5) not shrink `pts_ticks` to a summary (full enumeration is compared at
`refinement.py:97-99` and `:272-275`).

## 9. Hazards

H-1 tautological equality at `refinement_adapter.py:218-224` and `refinement.py:92` — any "proof" that leans on these
gates proves nothing; the proof must read `tkhd.track_ID` and `streams[].id` explicitly.
H-2 `_boxes` is private-but-importable; importing it couples a new module to a frozen file's private name (acceptable,
record it) — duplicating it creates the second parser packet S3 rejects.
H-3 large-size boxes: payload start must come from `_boxes` (`pos+header`, header 16) — box-relative `+20` lands on
creation_time for `size==1` (R-24); P2 should refuse `size==1` tkhd.
H-4 the count guard at `refinement_adapter.py:194-217` is currently doing the safety work; any relaxation must ship
the proof in the same slice, otherwise displacement binds.
H-5 ffprobe emission order is a demuxer implementation property (packet E-5: reversed ids still emit in trak order);
id-based correspondence (`id==k`) is wrong — the predicate is positional.
H-6 `streams[].id` is a lowercase `0x…` **string**; `0xffffffff` is both a missing-tkhd sentinel and a legal bound
(E-7); malformed tkhd yields garbage ids with exit 0 (E-8) ⇒ structural validation is mandatory, not optional.
H-7 `_tkhd` duration slot change makes real ffprobe report nonzero durations; verify no downstream duration assertion
depends on zero (B-7 stop-and-report).
H-8 the v2 temporal evidence body is closed in **code** (`source_snapshot.py`), not in JSON Schema — a key addition is
invisible to schema validation and breaks digest-bound artifacts; easy to under-budget.
H-9 stale comments cite a non-existent test (`refinement.py:93` → `tests/gate3/test_gen2_r8_stream_index_type_authority.py`);
do not anchor new work to it.
H-10 the probe-argv prohibition means `id` must be consumed from persisted JSON (it is already there); do not add
`-select_streams`/`-show_entries`.

## 10. NOT_OBSERVED / unexecuted
- No ffprobe run against the fixed fixtures; no assertion about which tests flip from real-ffprobe output.
- No demuxer build strings, no `ffprobe -version` output, no library versions.
- No run of the test suite at this base; prior-run evidence (1223 passed / 1 xfailed) is from the packet's base, not re-run here.
- Whether any archived (non-fixture) artifact in this checkout binds with `stream_count>1` under the current guard: not enumerated.
- Matroska and fragmented-MP4 behavior not tested here (packet records them as NOT_OBSERVED/refused-by-parser).
- Whether tightening `_evidence_facts` or the seal would flip currently-passing tests: reasoned from code, not executed.
