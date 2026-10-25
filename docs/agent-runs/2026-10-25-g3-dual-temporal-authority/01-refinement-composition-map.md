# Lane A — Gate-3 refinement composition map: semantic candidate → measured source-native range

- Run: `2026-10-25-g3-dual-temporal-authority`
- Lane: `lane-refine`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-dual-temporal`
- Branch: `design/g3-dual-temporal-authority-20261025`
- Base SHA: `4144733cc3de04e928bff0c862693474a0a04c11`
- Mode: read-only analysis of `src/**` + one governing spec; no source/test edits, no commits, no network, no media executed.
- Conventions: **PATH A** = ffprobe/ffmpeg external demuxer evidence (`RealSourceProbeBinding.ffprobe_json` + caller-local PTS loops). **PATH B** = in-tree ISO-BMFF box parser (`src/gate3/container.py`). Every claim cites `path:line`. `NOT_OBSERVED` = not found by inspection (not a claim that no test covers it).

Headline composition gaps (details in §§1–5):

1. Coverage is only checked in isolation. PATH A and PATH B are handled by two independent parsers over the same bytes, but they are compared in exactly **two** places: the media timescale (`src/vip_fvs/real_source_service.py:584-587`, `src/vip_fvs/refinement_adapter.py:201-211`) and the interval endpoints (`:576-578`). No other measured fact is compared between the two paths.
2. PATH A enumerates interval endpoints from `frames[]` while PATH B defines frame order from `stts`/`ctts` (`src/vip_fvs/real_source_service.py:301-344`, `src/gate3/container.py:174-196`). The end of an interval is "next greater observed presentation tick" (`real_source_service.py:364-375`); refinement then interprets a non-boundary end as **stream tail** (`src/gate3/refinement.py:532`). The two interpretations are never reconciled.
3. The snapshot's own temporal binding (`src/vip_fvs/source_snapshot.py:547-628`) records `pts_ticks`, `dts_ticks` and the declarations, but **no `src/**` caller** invokes `bind_temporal_authority` or `verify_temporal_authority` (grep: only `source_snapshot.py`). The binding also drops `composition_offsets`, `has_b_frames`, `pts_equals_dts`, `presentation_origin_ticks`, `duration_ts`, `nb_frames`, `duration_consistency`, `tail_duration_ticks`, `stream_handler`, `derivation` (`source_snapshot.py:619-628`).
4. `gate3/container.py` parses `elst.media_time` into `presentation_origin_ticks` (`:189,198`) but never adds it to `pts_ticks`; `refinement.py:118` refuses non-zero origins rather than composing them. A non-zero edit list therefore cannot reach a plan, but the refusal is generic (no attribution to "edit-list interpretation").
5. `composition_offsets`, `dts_ticks`, `has_b_frames`, `pts_equals_dts` are recorded only inside the Gate-3 binding (`src/gate3/refinement.py:577-593`) and copied into the plan's pinned refinement; grep finds **no `src/vip_fvs` consumer** of `dts_ticks`/`composition_offsets` outside `source_snapshot.py`. Reordering evidence is sealed but never re-verified downstream.
6. The preview renderer and the independent verifier each build their own PATH A tick set as `tuple(sorted(set(...)))` over frame aliases **and packet `pts`** (`src/vip_fvs/local_preview.py:874-889`, `src/vip_fvs/real_preview_verifier.py:112-129`) — precisely the collapse and packet admission the spec forbids (`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md:131-132,141`).

---

## 1) End-to-end call chain (as-is)

Legend: **[A]** ffprobe-derived, **[B]** ISO-BMFF-derived, **[A≈B]** compared, **[—]** identity/provenance only.

**Step 0 — authorization (path-independent precondition).**
`src/vip_fvs/cli.py:709-767` (`_prepare_real`) loads a pilot authorization and calls `require_prepare_authorization(..., verify_source_digest=False)` twice (`:727-741`); `src/vip_fvs/real_source_service.py:134` (`_validate_prepare_authorization`) re-validates the envelope against `source` before any measurement. No temporal field is checked here.

**Step 1 — snapshot capture [B-only byte source].**
`SourceSnapshotStore.capture` (`src/vip_fvs/source_snapshot.py:337`) copies the source to `<root>/snapshots/<snapshot_id>/` and records `source_sha256`, `source_byte_count`, `source_revision_id` in a manifest; `verify` (`:437-540`) re-hashes bytes + manifest. The temporal binding (`bind_temporal_authority`, `:547-628`) is **never called** in this chain; the snapshot preserves the source bytes but no temporal binding is produced from them at this point.

**Step 2 — probe [A] over the snapshot copy.**
`prepare_real_source` (`src/vip_fvs/real_source_service.py:445`) calls `probe_real_source(snapshot.snapshot_path, source_locator=str(source), snapshot_evidence=snapshot.as_evidence(), selected_stream_index=..., source_revision_id=..., policy_identity=..., run_dir=..., executable=..., runner=...)` (`:485-491`).
`probe_real_source` (`src/vip_fvs/real_source_probe.py:120`) runs `ffprobe -v error -of json -show_streams -show_format -show_frames -show_packets <snapshot_path>` (`:163-167`), selects the video stream by exact index (`_select_stream`, `:98`), takes `timebase_num/den` from `stream["time_base"]` (`:192`), hashes bytes before/after (`:158,194-196`), canonicalises the whole payload to `probe-canonical.json`, `probe_digest = sha256(canonical)` (`:198-206`), and binds `source_path/sha256/byte_count/selected_stream_index/timebase/storage refs/snapshot_evidence` (`:213-227`).

**Step 3 — probe↔snapshot identity binding [—].**
`real_source_service.py:492-497`: requires `probe.source_path == snapshot.snapshot_path`, `probe.source_sha256 == snapshot.sha256`, `probe.source_byte_count == snapshot.byte_count`, `probe.source_locator == str(source)`, `dict(probe.snapshot_evidence) == snapshot.as_evidence()`; otherwise `SOURCE_PROBE_SNAPSHOT_BINDING_MISMATCH`. **No temporal fact is compared here** (the snapshot evidence dict has no PTS/timescale: `source_snapshot.py:38-48`).

**Step 4 — retrieval hit → PATH A interval.**
`retrieve_local_semantic` (`:502-512`) returns hits; `_candidate_from_hit` (`:527`) validates `RETRIEVAL_SOURCE_IDENTITY_MISMATCH` (`:237`) and records the semantic interval in seconds (`:242-243`). `_source_pts_interval(hits[0], probe)` (`:531` → `:364-375`) builds the interval:
- locator timebase admissibility `_locator_timebase` (`:347-361`): `SOURCE_LOCATOR_TIMEBASE_INVALID`, `SOURCE_LOCATOR_TIMEBASE_MISMATCH`;
- observed = `_frame_presentation_pts(probe)` (`:301-344`): per frame, first valid of `best_effort_timestamp` → `pts` → `pkt_pts`, preserving order and duplicate multiplicity, packets never consulted;
- refusals `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` (`:368`), `SOURCE_PTS_NOT_OBSERVED` (`:371`), `SOURCE_PTS_INTERVAL_NOT_OBSERVED` (`:374`);
- `end = min(tick for tick in observed if tick > start)` (`:373`) — an **ffprobe** value, not `stts` next-PTS.

**Step 5 — adapter [B] measurement over the same path.**
`refine_retrieval_candidate` (`src/vip_fvs/refinement_adapter.py:256` → `:302`) calls `refine_requested_candidate` (`:144`):
- `path = Path(request.source_locator)` (`:162`), digest before (`:163`) must equal `expected_source_sha256` (`:164-165`);
- `gate3.ingress.validate_candidate` admission (`:168-179`);
- **`parse_iso_bmff_timing(path, selected_stream_index=request.selected_stream_index)` (`:181-184`)** — a direct whole-file read at a caller path, not the snapshot binding;
- digest/stream/timescale cross-checks (`:185-207`), `expected_timebase` cross-multiply (`:208-211`), `PtsTable(TimeBase(1, media_timescale), measured_pts)` (`:219`), start must be a table boundary member (`:223-224`);
- `gate3.refinement.refine(...)` (`:226-242`) with `time_domain="source_pts"`, `precision="source-pts"`, `container_path=str(path)`, `selected_stream_index`, `request_identity`, `snapshot_evidence`;
- post-digest recheck (`:243-245`), `is_binding_eligible` gate (`:246-250`) else `"Gate-3 refinement is not binding-eligible: ..."`.

**Step 6 — Gate-3 `refine()` [B], with two more full-file re-reads.**
`src/gate3/refinement.py:496-636`:
- domain/precision/stream/exact-int/degenerate checks, `TOOL_IDENTITY_REQUIRED`, `REQUESTED_ENDPOINTS_NOT_EXACT_INTEGERS`, `DEGENERATE_INTERVAL`;
- source_pts: start must be boundary (`:531` `ENDPOINT_NOT_A_PTS_MEMBER`); **`end_tail = not table.is_boundary_member(end)` (`:532`)**; `TAIL_REQUIRES_MEASURED_CONTAINER` if tail without `container_path` (`:534`);
- `_resolve_byte_authority` (`:56`) re-parses `container_path` (`:68`, second read) or a verified artifact, and enforces: `CONTAINER_UNMEASURABLE` (`:70`), `PERSISTED_MEASUREMENT_ARTIFACT_UNREADABLE`, `BYTE_BOUND_SOURCE_AUTHORITY_REQUIRED` (`:86`), `SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES` (`:88`), `STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES` (`:94`), `STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER` (`:98`), `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES` (`:106`), `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES` (`:113`), `EDIT_LIST_ORIGIN_NOT_APPLIED` (`:118`);
- tail derivation `_tail_state` (`:340-360`): `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS`, `TAIL_FACTS_INCONSISTENT`, `TAIL_NOT_BINDING_ELIGIBLE`, `TAIL_RECOMPUTED_END_DIFFERS`; needs `duration_consistency == "MATCH"` and `end_ticks == duration_ts`;
- `classify_vfr` (`:569`), discontinuity checks, `request_identity` C2 match (`REFINEMENT_REQUEST_C2_MISMATCH`);
- binding entry `:581-593` records `derivation`, `source_bytes_sha256`, `measured_stream_index`, `media_timescale`, `nb_frames`, `pts_ticks`, `ordinal_space`, `has_b_frames`, `pts_equals_dts`, `dts_evidence_required`, `composition_offsets`, `dts_ticks`, `byte_authority{container_path, measurement_artifact_path, selected_stream_index, snapshot_evidence}`, `request_identity`, `origin`;
- record `:612-632`: `start_ticks`/`end_ticks` are the **requested PATH A values unchanged**, `end_is_stream_tail`, `time_base={num:table.num,den:table.den}`, `method{derivation: TAIL_DERIVATION|PTS_DERIVATION|ORDINAL_DERIVATION}`, `validation_results` (`T7_vfr_classification` + `C2_named_byte_binding`, `T8_dts_reorder_evidence` for ordinal), `uncertainty`, `produced_by_gate3_refinement_attempt True`, `evidence_digest`.

**Step 7 — binding eligibility [B re-measure].**
`is_binding_eligible` (`:461`) = `is_structurally_eligible` (`:307`) + `_byte_authority_covers` (`:377`). `_byte_authority_covers` re-parses the named bytes (`:353-355`), compares digest, and when `snapshot_evidence` is present calls `vip_fvs.source_snapshot.verify_snapshot_evidence` and requires `container_path.resolve(strict=True) == snapshot_evidence["snapshot_path"].resolve(strict=True)` and `snapshot_sha256 == digest` (`:385-396`). This is the **only** place the refinement's path is tied to the snapshot's environment, and it is a digest/path tie, not a temporal one.

**Step 8 — prepare-time composition (the narrow A↔B junction).**
`src/vip_fvs/real_source_service.py:546-645`:
- `AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE` (`:549`), exact `MEASURED` evidence class (`:557-560`), `AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH`;
- `SOURCE_SCOPE_MISMATCH` on revision/stream (`:568-572`), `SOURCE_DIGEST_MISMATCH` (`:573-575`), `INTERVAL_MISMATCH` on `(start_ticks,end_ticks) == PATH A source_pts` (`:576-578`);
- `_measured_timebase` normalisation (`:378-409`, `AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`) and **`tuple(measured_tb) == (probe.timebase_num, probe.timebase_den)` else `AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH` (`:584-587`)** — the only numeric A↔B timebase comparison;
- `_gate3_authority.assert_evidence_digest` (`:614-621`), refinement artifact written to `output_root/refinement/<refinement_id>.json` (`:633-640`), bundle payload published (`:650-672`) with `source.timebase = tb` (the **PATH B** value), `probe_artifact_ref`, `probe_digest`, `snapshot` (V3).

**Step 9 — human decision [—].**
`create_human_decision` (`src/vip_fvs/human_decision.py:130-156`) requires `bundle.current_e01_validated` (`:137-138`); payload pins `refinement_id`, `refinement_evidence_digest`, `source_revision_id`, `source_sha256`, `target_plan_revision`, `accepted_sub_interval_ref == reviewed refinement_id` (`:95-96`). No CLI/product writer exists (grep: no `src/**` caller); `load_human_decision` (`:263-280`) only re-validates pins. A decision carries **no temporal coordinates at all**.

**Step 10 — plan [B authority copied, one re-check].**
`cli.py:770-786` → `build_real_edit_plan` (`src/vip_fvs/real_plan.py:284-366`) → `_load_authoritative_refinement` (`:252-282`): re-hashes the persisted refinement artifact, requires `is_binding_eligible(record)` True (`:269-270`), requires `record.source_probe_artifact_ref/probe_digest == source.probe_artifact_ref/probe_digest` (`:265-266`), and interval/timebase equality with the bundle summary. `SourceTimelineMapping` (`:55-115`) hardcodes `offset_ticks = -source_start_pts` and `scale_num/den = 1/1` (`:87-88`), i.e. timeline composition is a pure translation anchored at interval start; any non-zero presentation origin or scale would be unrepresentable. The plan's `pinned_refinements` carry the whole PATH B record (`pts_ticks`, `dts_ticks`, `composition_offsets`, `validation_results`) plus the PATH A probe refs.

**Step 11 — preview authorization [—] and render.**
`_load_preview_authorization` (`src/vip_fvs/cli.py:23-37`) instantiates `PreviewAuthorization(**json)` from a caller file — no issuer/signature verification; digest self-consistency and cross-links are only checked later. Render (`src/vip_fvs/local_preview.py:794-997`):
- pinned refinement lookup (`:843-844`), revision match (`:846-847`), interval must be `source_pts`/half-open/exact ints (`:848-852`), timebase equality with mapping (`:854-856`);
- evidence = `refinement["source_probe_artifact_ref"] or refinement["evidence_artifact_ref"]` (`:857-858`); digest re-hash (`:862-866`, `SOURCE_PTS_EVIDENCE_INVALID`); tick set = every alias tick over `frames` **and packets**, then `tuple(sorted(set(...)))` (`:874-889`); `SOURCE_PTS_NOT_OBSERVED` unless both `start` and `end` are members (`:890-891`);
- source digest (`:904-906`), ffprobe re-probe and timebase-string equality (`:907-922`, `PROBE_MISMATCH`), ffmpeg `trim=start_pts:end_pts` + `-copyts` + `setpts=PTS-STARTPTS` + `-video_track_timescale <tb.den>` (`:926-931`);
- output re-probe: one video stream, same timebase string, `duration_ts == end - start` (`:961-970`, `OUTPUT_PROBE_FAILED`); source re-hash (`:973-975`); `PreviewArtifact` carries `measured_pts` (`:983-989`).

**Step 12 — independent verification.**
`verify_preview` (`src/vip_fvs/real_preview_verifier.py:188-477`), called from `cli.py:38-97` with `plan_artifacts`/`authorization` only (no `source_evidence_path`, no `measured_source_pts`):
- `_authority_from_plan` (`:48-87`): digest-link plan/placement/mapping/authorization and `MAPPING_INTERVAL_MISMATCH`; **does not re-run `is_binding_eligible` and does not re-measure container bytes**;
- `_evidence_facts` (`:90-132`): digest re-hash, then a fresh PATH A tick set from `frames` **and packets**, `tuple(sorted(set(...)))` (`:129`);
- endpoint rule: `start in pts` and `following[0] == end` else `PTS_NOT_MEASURED`; no following → `STREAM_TAIL_NOT_SUPPORTED` `:379-388` (a tail interval produced by `refine()`'s `end_is_stream_tail` path can therefore never be previewed — the G-4 gap);
- `SOURCE_REVISION_MISMATCH` (`:346`), `PTS_INTERVAL_MISMATCH` (`:352`), `TIMEBASE_MISMATCH` (`:354`), evidence provenance checks against `evidence.get("source_bytes_sha256"/"stream_index"/"media_timescale")` (`:361-365`) — keys that the canonical probe payload does not contain (`real_source_probe.py:198-206`), so these three checks are inert;
- ffprobe re-probe (`:368-376`, `STREAM_MISMATCH`, `PRODUCER_STREAM_MISMATCH`, `TIMEBASE_MISMATCH`), source/output digests (`:399-428`), output re-probe and `duration_ts` (`:440-465`).

**Step 13 — QC + receipt.**
`TechnicalQC.evaluate` (`src/vip_fvs/real_preview_qc.py:33-69`) requires observed output timing (`:52`) and refuses contradiction (`:56`). `build_real_preview_receipt` (`src/vip_fvs/real_preview_receipt.py:212`) re-loads sealed plan/decision/bundle and enforces lifecycle digest lineage, refinement evidence digest equality, source revision/sha and timebase equality with the bundle source. `RealPreviewReceipt.create` (`:108-210`) publishes `source.timebase` and `preview.source_start_pts/source_end_pts`; there is **no** origin/offset, decode-order, declaration, duration or tail field in the receipt.

**Where PATH A and PATH B never meet.**

- No comparison of PATH A per-frame ticks (order, multiplicity, set) with PATH B `pts_ticks`; only `start`/`end` membership is ever evaluated — and `end` in PATH B non-membership is re-interpreted as tail (`refinement.py:532`).
- No comparison of PATH A `frames[]` order with PATH B `dts_ticks`; decode order never leaves the Gate-3 binding.
- No comparison of `ffprobe` selective facts (`start_time`, `duration`, `r_frame_rate`, `avg_frame_rate`, `nb_frames`, `streams[].index` count) with container `elst`/`mdhd`/`stts` facts; only `time_base` is compared (`real_source_service.py:584-587`).
- No comparison of the snapshot temporal binding with the probe or the refinement (no caller of `bind_temporal_authority` / `verify_temporal_authority`).
- No PATH B measurement at consumption time: plan/preview/verifier trust the sealed refinement record; the verifier re-derives only PATH A facts and output facts.

---

## 2) Measured-fact composition table

Columns: fact | measured by | in snapshot temporal binding (`source_snapshot.py:619-628`)? | in refinement `PtsTable`/record (`refinement.py:496-636`)? | in plan / receipt? | independently verified at consumption?

| Measured fact | Measured by | Snapshot binding | Refinement table/record | Plan / receipt | Verified at consumption |
|---|---|---|---|---|---|
| media timescale `mdhd.timescale` | `gate3/container.py:181-183` | yes (`timebase.den`) | yes (`TimeBase(1,ts)`, `record.time_base`) | plan pinned refinement; both receipts `source.timebase` | yes — ffprobe string equality `local_preview.py:914-922`, `real_preview_verifier.py:375-376`; service tuple equality `real_source_service.py:584-587` |
| presentation PTS enumeration (`pts_ticks`, sorted) | `container.py:180-194` | yes | yes (`PtsTable`; `validation_results`) | plan pinned record only | **no** — verifier re-derives a PATH A set, never PATH B |
| decode-order `dts_ticks` | `container.py:174-196` | yes | yes (binding entry) | plan pinned record only; receipt no | **no** — grep: no `src/vip_fvs` consumer outside `source_snapshot.py` |
| composition offsets (`ctts`) | `container.py:180-196` | **no** (dropped) | yes (binding entry) | plan pinned record only | **no** |
| `has_b_frames`, `pts_equals_dts` | `container.py:195` | **no** (dropped) | yes (binding entry) | plan pinned record only | **no** (re-derived only inside `is_binding_eligible`) |
| edit-list `elst.media_time` → `presentation_origin_ticks` | `container.py:124-131,188-189,198` | **no** | never applied; non-zero → refused (`refinement.py:118`) | no field anywhere | **no** (also no A/B disagreement check) |
| `duration_ts`, `duration_consistency`, `tail_duration_ticks` | `container.py:187,190,194` | **no** | tail path only (`refinement.py:340-360`) | tail uncertainty block in pinned record | **no** after refinement |
| `nb_frames` | `container.py:194` | **no** | yes (binding entry) | plan pinned record only | only inside `_binding_covers` at plan-build time |
| `stream_count`, `stream_handler`, `derivation` | `container.py:194-201` | `stream_count` only | no | no | **no** |
| ffprobe frame presentation ticks (order + multiplicity) | `real_source_service.py:301-344` | n/a (PATH A) | no (only via interval endpoints) | interval endpoints pinned in plan; `source_start_pts/end_pts` in preview receipt | partially — a fresh **collapsed** PATH A set at preview/verify (`local_preview.py:889`, `real_preview_verifier.py:129`) |
| ffprobe packet `pts` | `real_source_service.py:252-298` (diagnostics only) | n/a | no | no | **yes, as authority** — packets are admitted to the endpoint set at preview (`:875`) and verify (`:121`), contra spec `:131,141` |
| ffprobe stream index | `real_source_probe.py:98-118,192` | n/a | used as container selector (`refinement_adapter.py:182`) | selected_stream_index in plan receipts | index-space equivalence never asserted (see `gate3/container.py:166-171`) |
| ffprobe `time_base` | `real_source_probe.py:192` | n/a | compared to PATH B at `real_source_service.py:584-587` | bundle/receipt `source.timebase` = **PATH B** value | yes — ffprobe re-probe equality |
| raw ffprobe payload digest (`probe_digest`) | `real_source_probe.py:198-206` | n/a | `source_probe_digest` on record | plan pinned refs; both receipts | yes — digest re-hash (`local_preview.py:862-866`, `real_preview_verifier.py:96-97`) |
| snapshot manifest/evidence (bytes, sha, revision) | `source_snapshot.py:337,437-540,691-756` | is the binding's carrier | path+digest tie only (`refinement.py:385-396`) | bundle V3 `source.snapshot`; `real_receipt` V2 | bundle create/load + receipt create (`review_bundle.py`, `real_receipt.py:116-123`); temporal fields never |

---

## 3) Silently assumed temporal identities / offsets

`spec:` below abbreviates `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`.

- **S1 — PATH B authority is a seal-time fact.** `real_preview_verifier._authority_from_plan` (`src/vip_fvs/real_preview_verifier.py:48-87`) and `local_preview.render_preview` (`:843-858`) consume the pinned refinement without re-running `gate3.refinement.is_binding_eligible` and without re-measuring container bytes; `real_plan.load_real_plan` (`src/vip_fvs/real_plan.py:729-808`) likewise never re-checks binding eligibility. A plan sealed against a container is trusted forever as PATH B truth.
- **S2 — three independent whole-file reads of the same path.** Adapter (`src/vip_fvs/refinement_adapter.py:181-184`), `refine()` (`src/gate3/refinement.py:66-68`) and `_byte_authority_covers` (`:353-355`). Digest equality closes the TOCTOU window, but the named bytes are `container_path` (the snapshot copy) and the anchor is a path string, not the snapshot id (`refinement.py:594-595`). The refinement record's provenance is therefore "a file at path P with sha X", and only `_byte_authority_covers` (`:385-396`) re-establishes P is the snapshot dir file.
- **S3 — index-space equivalence.** `gate3/container.py` returns `stream_index = traks_index`, the ordinal among **all** `moov/trak` boxes (`:166-171`), while ffprobe `selected_stream_index` is the container-global stream index (`real_source_probe.py:98`). The two spaces coincide for ordinary files and diverge for files with untimed traks (e.g. `tmcd`, chapter tracks). No code asserts or records the equivalence; a divergence surfaces only as a parse failure (`CONTAINER_UNMEASURABLE` / `AUTHORITATIVE_REFINEMENT_FAILED`), not as a stream-identity refusal.
- **S4 — end-of-interval semantics swap.** PATH A computes `end = next measured frame tick` (`real_source_service.py:373`). `refine()` converts a non-member `end` into `end_is_stream_tail=True` (`refinement.py:532`) and then validates it against `duration_ts` from `mdhd` (`:340-360`, `:449-458`). Two different notions of "end" are equated by a membership test, with no record that this happened beyond the tail uncertainty entry.
- **S5 — start/end are recorded as requested.** `record.start_ticks/end_ticks` are the PATH A request values (unchanged, `refinement.py:612-622`) even though PATH B is the declared measurement authority; only membership (and tail) is checked, never re-derivation from `pts_ticks`.
- **S6 — preview admission ≠ verifier admission.** Preview skips frame/packet rows with no `stream_index` (`local_preview.py:880-881`) and coerces with `int(...)` (`:882-883`); the verifier raises `SOURCE_PTS_EVIDENCE_INVALID` for a frame row that carries a tick but no `stream_index` (`real_preview_verifier.py:122-126`) and compares without coercion. The same evidence can therefore be admitted by the producer and refused by the independent verifier (or accepted by both with different tick sets when `stream_index` is a string).
- **S7 — set collapse at both consumption sites.** `local_preview.py:889` and `real_preview_verifier.py:129` both do `tuple(sorted(set(values)))` over frames **and** packets; multiplicity and evidence-class provenance are destroyed, contradicting `spec:131-132,141` and the rejected alternative at `spec:459`.
- **S8 — inert evidence-provenance checks.** The canonical probe artifact is exactly the ffprobe payload (`real_source_probe.py:198-206`), so `evidence.get("source_bytes_sha256"/"stream_index"/"media_timescale")` (`real_preview_verifier.py:361-365`) are always `None` for the real shape; those three checks never fire. Provenance relies solely on `probe_digest` equality.
- **S9 — packet ticks are endpoint authority at consumption, not at production.** `_frame_presentation_pts` excludes packets (`real_source_service.py:301-344`) but both downstream sets include them, so a packet-only tick can satisfy `end` membership at preview/verify even though the interval was produced from frame evidence. This is exactly D-PROV-1.B (`spec:82`) reappearing after the fix in the service.
- **S10 — plan mapping is a hardcoded pure translation.** `SourceTimelineMapping` (`real_plan.py:55-115`) forces `offset_ticks = -source_start_pts` and `scale = 1/1` (`:87-88`); no origin, no per-frame composition, no VFR rate. Any future non-zero `elst` origin would have to be refused upstream (it is, via `refinement.py:118`) — but there is no record that "no origin offset was applied", so the plan cannot distinguish "origin 0" from "origin intentionally ignored".
- **S11 — snapshot temporal binding is a parallel, uncalled authority.** `bind_temporal_authority`/`verify_temporal_authority` (`source_snapshot.py:547-676`) produce/re-verify PTS/DTS/declarations against the snapshot bytes; they are covered by tests (`tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py:1`, `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py`, `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`) but **no `src/**` caller** invokes them (grep: only `source_snapshot.py`). The chain therefore has **three** potential PATH B statements of the same facts (snapshot binding, refinement record, pinned plan record) and composes none of them.
- **S12 — declarations have no carrier.** `declared_vfr`/`declared_reordering` exist only in the snapshot binding body (`source_snapshot.py:69-70,619-620`) and its refusal codes (`:602,604`); grep finds no other `src/**` reference. Neither `ReviewBundle`, `EditPlanRevision`, `PreviewAuthorization`, nor any receipt carries a declaration, so the VFR and reordering disagreement classes are structurally unrepresentable in the real chain.
- **S13 — T8/reordering evidence never consumed.** `dts_evidence_required`, `dts_ticks`, `composition_offsets` are sealed at `refinement.py:577-593`; grep shows no consumer outside `source_snapshot.py`. `is_binding_eligible` re-derives them from PATH B, but the pre-existing decode order is never compared to the new measurement at any later step.
- **S14 — output timing asserted from interval arithmetic.** Preview asserts output `duration_ts == end - start` after `-copyts` + `setpts=PTS-STARTPTS` + `-fps_mode passthrough` (`local_preview.py:961-970`), assuming the encoder preserves tick deltas exactly; the verifier repeats the expectation from `end-start` (`real_preview_verifier.py:436-439`) rather than from measured segment duration. This is an unstated composition of renderer behaviour with source ticks (it does fail closed on mismatch, `OUTPUT_TIMING_MISMATCH`).

---

## 4) Existing refusal codes vs. the six required disagreement classes

Existing **temporal-mismatch** codes (not a full refusal inventory):

| Code | Site | What it actually compares |
|---|---|---|
| `SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES` | `src/gate3/refinement.py:88` | declared digest vs container re-hash |
| `STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES` | `refinement.py:94` | declared stream index vs container trak ordinal |
| `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES` | `refinement.py:113` | `PtsTable` timebase vs container timescale |
| `EDIT_LIST_ORIGIN_NOT_APPLIED` | `refinement.py:118` | container `presentation_origin_ticks != 0` (fail-closed, no composition) |
| `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES` | `refinement.py:106` | table ticks vs container `pts_ticks` (same parser, same file) |
| `ENDPOINT_NOT_A_PTS_MEMBER` | `refinement.py:531` | start membership only |
| `TAIL_REQUIRES_MEASURED_CONTAINER` | `refinement.py:534` | tail without byte authority |
| `TAIL_RECOMPUTED_END_DIFFERS` | `refinement.py:340-360` | tail `end` vs `duration_ts` |
| `CONTAINER_UNMEASURABLE` | `refinement.py:70` | container parser refused (multi-segment/negative `elst`, missing boxes) |
| `PTS_INTERVAL_MISMATCH` | `real_preview_verifier.py:352` | artifact interval vs pinned refinement interval (same values) |
| `TIMEBASE_MISMATCH` | `real_preview_verifier.py:354,365,375-376` | artifact/pinned vs ffprobe re-probe |
| `PRODUCER_STREAM_MISMATCH`, `STREAM_MISMATCH` | `real_preview_verifier.py:374,363` | selected stream identity |
| `PTS_NOT_MEASURED`, `SOURCE_PTS_EVIDENCE_REQUIRED`, `STREAM_TAIL_NOT_SUPPORTED` | `real_preview_verifier.py:275-277,379-390` | endpoint membership in PATH A set |
| `SOURCE_SCOPE_MISMATCH` | `real_source_service.py:568-572` | refinement revision+stream vs probe |
| `INTERVAL_MISMATCH` | `real_source_service.py:576-578` | refinement interval vs PATH A interval |
| `AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH` | `real_source_service.py:584-587` | PATH B timebase vs PATH A timebase |
| `PROBE_MISMATCH` | `local_preview.py:914-922` | pinned timebase vs ffprobe re-probe |
| `OUTPUT_TIMING_MISMATCH`, `OUTPUT_TIMEBASE_MISMATCH` | `real_preview_verifier.py:315,454` | output vs interval/source timebase |
| `SOURCE_LOCATOR_TIMEBASE_INVALID/MISMATCH` | `real_source_service.py:347-361` | SearchHit locator timebase vs probe |
| `SNAPSHOT_VFR_DECLARATION_MISMATCH` | `src/vip_fvs/source_snapshot.py:602` | declared vs measured VFR — **no `src/**` caller** |
| `SNAPSHOT_REORDERING_DECLARATION_MISMATCH` | `source_snapshot.py:604` | declared vs measured reordering — **no `src/**` caller** |

Required disagreement classes:

| # | Required class | Attributable refusal exists? |
|---|---|---|
| 1 | Differing source revision | **Yes** — `PREVERIFIED_SNAPSHOT_AUTHORIZATION_BINDING_MISMATCH` (`real_source_service.py:475-483`), `SOURCE_SCOPE_MISMATCH` (`:568-572`), `SOURCE_REVISION_MISMATCH` (`real_preview_verifier.py:346`), human-decision/bundle pins (`human_decision.py:59-61`, `review_bundle.py` validation) |
| 2 | Stream identity | **Partially** — index-level codes exist (`refinement.py:94`, `real_preview_verifier.py:363,374`, `real_source_service.py:568-572`), but nothing asserts that the **ffprobe global stream index** and the **moov trak ordinal** are the same identity; a divergence produces a generic parse refusal (`CONTAINER_UNMEASURABLE` → `AUTHORITATIVE_REFINEMENT_FAILED`), not a stream-identity refusal. Also `stream_count` (traks) is bound but never compared to ffprobe's stream count. |
| 3 | Edit-list interpretation | **No attributable refusal.** `EDIT_LIST_ORIGIN_NOT_APPLIED` (`refinement.py:118`) fires only after the parser reports a non-zero `media_time`; multi-segment/negative `elst` collapses to `CONTAINER_UNMEASURABLE` (`container.py:124-131`, `refinement.py:70`). There is no code that detects a *disagreement* between ffprobe's presentation origin (`start_time`-derived) and the container's `elst` interpretation — the file is either refused generically or passes with the origin ignored. |
| 4 | Unexplained timing offset | **No attributable refusal.** No code computes a constant offset between PATH A ticks and PATH B ticks; `start_time`, first-frame offset and `elst` origin are never compared across paths. A shifted-but-member interval silently passes endpoint membership. |
| 5 | VFR declaration | **No product refusal.** `SNAPSHOT_VFR_DECLARATION_MISMATCH` exists (`source_snapshot.py:602`) but has no caller; `classify_vfr` output is sealed in `validation_results` (`refinement.py:569,~600`) and never compared to a declaration downstream; no bundle/authorization/plan/receipt field carries a VFR declaration. |
| 6 | Reordering declaration | **No product refusal.** `SNAPSHOT_REORDERING_DECLARATION_MISMATCH` (`source_snapshot.py:604`) is uncalled; `dts_ticks`/`has_b_frames`/`pts_equals_dts` are sealed and never consumed (`grep`); no downstream declaration field exists. |

---

## 5) Governing-contract statements already on record

Quoted from `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md` (485 lines):

- **Forbids a second container parser in Root G**: "No second container parser. The measured timebase MUST come from the already-produced authoritative Gate-3 refinement output. Root G MUST NOT call `parse_iso_bmff_timing` (or any other container parser) inside `real_source_service.py` to recreate a measurement the authoritative refinement path already produced." — `:155`. As-is: the adapter (Root-G-adjacent) calls it (`refinement_adapter.py:181-184`) and `refine()` re-parses (`refinement.py:66-68,353-355`); §12 rejects "A second `parse_iso_bmff_timing` call in Root G" (`:446`).
- **Bounds endpoint evidence to frame presentation ticks only**: "Exact half-open [start, end) source-PTS endpoint candidates MUST be derived only from measured frame presentation evidence of the selected stream." — `:124`; "No alias is read from packets, and no tick is read from a top-level `pts_ticks` key under any payload shape" — `:131`; "Packet pts is corroborative/diagnostic provenance only. A packet-only tick can never be a hit or an endpoint" — `:141`. As-is: preview (`local_preview.py:874-889`) and verifier (`real_preview_verifier.py:112-129`) read packets and top-level `pts_ticks`; §12 rejects "Top-level `pts_ticks` as REAL exact-boundary authority" (`:455`) and "set()-collapsing duplicate presentation evidence" (`:459`).
- **Requires multiplicity preservation**: "Duplicate presentation ticks are preserved in the ordered measured evidence with their multiplicity. Multiplicity is evidence and MUST NOT be collapsed away." — `:132`; required test `(40,40,80) → (40,40,80)` and not `(40,80)` — `:402`. As-is: both consumers collapse to a set (`local_preview.py:889`, `real_preview_verifier.py:129`).
- **Requires the pre-publication timebase cross-check**: after the authoritative refinement and before the bundle is written, compare timebases by "exact tuple equality on both integer components" — `:150`; mismatch/missing must refuse, no silent degradation — `:151-152`; on success publish "the authoritative measured representation as the bundle's source/refinement timebase" — `:153`. As-is: implemented at `real_source_service.py:584-587`; note the bundle publishes PATH B `tb` (`:587,650-672`), as required.
- **Forbids rate reconstruction / decode-order authority**: "No predicate in this spec may compute or compare a time value using floating point, `r_frame_rate`, `avg_frame_rate`, `nb_frames`, container duration, a nominal frame rate, or a seconds × FPS reconstruction" — `:102`; "seconds × nominal FPS is forbidden everywhere in the Root-G closure. Reordering (B-frames) is handled by presentation-order fields only; decode-order values are never endpoint authority." — `:161`. As-is: maintained in `real_source_service.py` (`_source_pts_interval`), but `nb_frames`/duration are container facts used for tail validation (`refinement.py:449-458`) and not compared to PATH A.
- **Requires attributable provenance**: every published interval attributable to source revision, selected stream, timebase, measured evidence artifact — `:163-167`. As-is: revision/stream/timebase/evidence refs are pinned; but the receiving side cannot distinguish packet-only, set-collapsed, edit-list-ignored, or reordered evidence at the interval level.
- **Scope limits**: the spec authorizes only `real_source_service.py` and `real_plan.py` product surfaces (`:44-53`) and explicitly excludes "Gate-3 changes (`src/gate3/**`)" (`:53`) — i.e. any composition change inside `src/gate3/**` (e.g. applying `elst` origin, carrying declarations) needs separate authorization, while the Root-G side changes (packet exclusion, multiplicity, a second-parser ban) are already contemplated and only unimplemented in `local_preview.py`/`real_preview_verifier.py`.
- **Implementation is not authorized**: `IMPLEMENTATION_AUTHORIZED=false` (`:8-9`), preconditions `:410-421`.

---

## 6) Open questions for the Lead (≤10 lines)

1. Is the intended fix a single composed authority (snapshot binding consumed by refine, refine consumed by plan/preview) or continued dual measurement with cross-checks? The spec forbids a second parser but the snapshot binding is not on the chain.
2. Should `refine()`'s non-member `end → end_is_stream_tail` reinterpretation be allowed to remain? It is the seam where PATH A's "next frame" becomes PATH B's "stream duration".
3. Do the six disagreement classes need new refusal *codes* (attributable) or is generic fail-closed (`CONTAINER_UNMEASURABLE`, `EDIT_LIST_ORIGIN_NOT_APPLIED`) considered sufficient authority?
4. Should `bind_temporal_authority`/`verify_temporal_authority` be wired into the chain (they are tested — `tests/vip_fvs/{unit,adversarial,integration}/test_source_snapshot_temporal*` — but have no `src/**` caller), or retired to avoid a third PATH B statement?
5. Are `local_preview.py`/`real_preview_verifier.py` in scope for the packet/multiplicity fix, or is that a separate lane? Both currently violate spec `:131-132,141,459`.
6. Is the ffprobe global-index vs `moov` trak-ordinal identity assumption acceptable as an unrecorded invariant (S3)?
7. Should VFR/reordering declarations be added to `ReviewBundle`/plan/receipt (no carrier today), or stay snapshot-only?
8. Confirm S13 (decode-order/composition offsets sealed but unconsumed) is intended as "evidence of record" rather than consumed authority.
9. Whose lane owns the smoke test that currently would fail if `end` is a packet-only tick? It would need a synthetic VFR/reordered fixture, not a real archive.
