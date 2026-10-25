# Lane C — Stream-identity consumers + test/refusal inventory (A-7 positive mapping)

**Lane:** `lane-c-consumers` (task-3) · **Worktree:** `.g3a7-worktrees/positive-mapping`
**Base SHA:** `7b72e2b35716d4877d937c1eaff57cc160bc9c15` · **Branch:** `docs/gate3-a7-stream-namespace-positive-mapping-disposition-20261025`
**Scope:** documentation-only disposition evidence for Gate-3 authority item **A-7 = (c) PENDING** (`docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:29`). No source/test edits, no pytest execution, no ffprobe/ffmpeg on media.
**Authority anchors:** A-7 PENDING + "refusal only" interim rule (`authority-disposition-matrix.md:29`); design requires composed authority to refuse `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:158`, code table `:280`, gap row `:306`); IT-3 still blocked on A-7 (`authority-disposition-matrix.md:38`).

## Evidence-class legend (per AGENTS.md §6/§13)

| Tag | Meaning |
|---|---|
| `READ` | File read in this worktree; anchor is a literal `path:line`. |
| `GREP` | Located by content search; not further read at that anchor. |
| `CODE-STATE` | Status derived by reading the test/source code, **not** by executing it (this lane ran no pytest). |
| `NOT_OBSERVED` | Not present, not found, or not determinable from this worktree. |

Negative controls: no `python -m pytest` was executed by this lane → every "passing/xfail" statement below is `CODE-STATE`, never a measured run.

## 1. Stream identity downstream flow (question a)

The **only** identity value that ever leaves the container parser is `stream_index` = the *index of the selected `trak` inside `moov`* (all-trak ordinal), returned at `src/gate3/container.py:198`; the derivation provenance string is returned beside it at `src/gate3/container.py:200` (`sole_timing_bearing_video_trak` `:14` / `explicitly_selected_trak_ordinal` `:15`). No `tkhd`/`track_ID` is parsed anywhere in `src/gate3/container.py` (`GREP`, zero hits) — so the only cross-namespace evidence that could *positively* map an FFprobe global stream index to a trak does not exist in code today.

| Downstream artifact / record | Field(s) carrying identity | Producer (path:line) | Downstream validation | Verdict |
|---|---|---|---|---|
| Gate-3 binding refinement record | `stream_index` `:613`; C2 entry `measured_stream_index` `:582`; `byte_authority.selected_stream_index` `:590-593` | `src/gate3/refinement.py:612-622` `READ` | `is_binding_eligible` → `_byte_authority_covers` re-measures named bytes and requires `record.stream_index == facts.stream_index == entry.measured_stream_index` (`src/gate3/refinement.py:410-414`) | Validated, **but circular**: the re-measurement re-derives the same container ordinal, so it proves byte-consistency, not namespace correspondence. |
| Compact refinement artifact (`refinement/<id>.json`) | `selected_stream_index` | `src/vip_fvs/real_source_service.py:631-636` `READ` | scope check `:576-580` (`type is int` + `== probe.selected_stream_index`) | Copies the **FFprobe** value from `probe_real_source` (`:495`) into a field whose sibling `stream_index` came from the **container**; both are the same int (`:546-547`). |
| Review bundle (`source`, `refinement`, `_dependency_projection`) | `source.selected_stream_index`, `refinement.selected_stream_index` | `src/vip_fvs/real_source_service.py:662`; validated `src/vip_fvs/review_bundle.py:121-132` `READ` | shape-only `_integer` `:153`; equality `refinement != source` `:204-208`; request identity exact-int `:229`; persisted-artifact cross-check `artifact.get("stream_index") != refinement["selected_stream_index"]` `:360` | Three int equalities between values **all originating from the same probe call**; no range/namespace/FFprobe check in the bundle. |
| Plan (`EditPlanRevision.pinned_refinements`) | full pinned refinement incl. `selected_stream_index` added at `src/vip_fvs/real_plan.py:320` and `:528` `READ` | same plan | only `is_binding_eligible` (`src/gate3/plan.py:73`) — and the plan **digest** projects only `(refinement_id, evidence_digest)` (`src/gate3/plan.py:163`) | Stream identity is carried but **not digest-covered and not re-validated** at plan level; a same-digest substitution of `stream_index` is invisible to the plan digest. |
| Preview producer (source item list + ffprobe selection) | `source_items[].stream_index` from `refinement["selected_stream_index"]` `:694,:697`; compared to FFprobe `s["index"]` `:685`; to frame rows `:656` | `src/vip_fvs/local_preview.py:656,685,694-697` `READ` | none before use — equality is **assumed** | This is where the unproven mapping is actually *consumed*: a container trak ordinal is compared to an FFprobe global stream index with no proof step. |
| Preview verification artifact | `selected_stream_index` `:276`; checks `:375-376`, `:383-384`, `:385-386`, `:403-404` | `src/vip_fvs/real_preview_verifier.py` `READ` | `STREAM_MISMATCH`, `PRODUCER_STREAM_MISMATCH`, `SOURCE_STREAM_OR_TIMEBASE_MISMATCH` (`:299`), `SOURCE_STREAM_AMBIGUOUS` (`:158`) | Independent re-probe, but it re-probes **FFprobe with the same integer**, so it verifies producer/verifier agreement on one number, not trak↔stream identity. |
| Preview receipt | `source.selected_stream_index` `:277`, `:536`; required `:121`; lineage `:252` | `src/vip_fvs/real_preview_receipt.py` `READ` | non-negative int `:141-144`; `refinement.selected_stream_index == bp["source"]["selected_stream_index"]` `:252` → `UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH` `:255` | Same-int lineage only; the receipt never re-reads container bytes. |
| Gate-3 QC report (`src/gate3/qc.py`) | *not persisted* (`to_record` `:151-156` excludes stream_index) but consumed while validating | `src/gate3/qc.py` `READ` | `_named_bytes_stream_index` re-measures `named_inputs[0]` with `parse_iso_bmff_timing(inputs[0])` — **no** `selected_stream_index` `:17` (i.e. sole-video rule only) then `QC_NAMED_BYTES_STREAM_UNMEASURED` `:20`; equality `observation == record == named` with exact-int guards `:36-40` | The strongest independent downstream check in-tree, but it **fails closed on any multi-video container** (sole-video derivation is the only path) and compares container ordinal to container ordinal. |
| Preview technical QC (`src/vip_fvs/real_preview_qc.py`) | none (source identity absent) | `src/vip_fvs/real_preview_qc.py` `READ` | only output stream count `OUTPUT_STREAM_NOT_OBSERVED` `:48-51`; check name `output_stream_identity` `:61-67` | **Does not validate source stream identity at all.** |
| Gate-3 receipt | `stream_index` in `measurement_record` `:24`; `MEASUREMENT_STREAM_INDEX_MISMATCH` `:88-94`; passed from persisted measurement `:298-299` | `src/gate3/receipt.py` `READ` | `verifier_observation_errors` exact-int equality `:73-92`, `STREAM_IDENTITY_NOT_VERIFIED` `:81` | Compares attestation `measured_stream_index` to the persisted measurement's ordinal — again same namespace. |
| Coordinator synthetic chain | hardcoded `stream_index=0` (`src/vip_fvs/coordinator.py:333,360,362,417`) `READ` | — | none | The only end-to-end consumer path pins ordinal 0, i.e. no multi-stream path is exercised end-to-end. |

**Net answer (a):** `stream_index` is carried into plan, preview, verifier, QC, review bundle and receipts. Nothing downstream performs a *positive* FFprobe↔trak mapping. Every validator compares one container ordinal to another container ordinal, or one FFprobe index to another FFprobe index. The two namespaces meet without a proof at `src/vip_fvs/local_preview.py:685` (producer) and are only re-agreed at `src/vip_fvs/real_preview_verifier.py:383-386`.

## 2. Refusal surface for unproven stream identity (question b)

Runtime refusal is **only** in the adapter + container + snapshot layers; there is no composition-layer refusal because `IT-3 compose_temporal_authority` does not exist (`GREP`: `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` appears only in the design doc `:158,:280,:306` and in the test docstring, never in `src/`).

| # | Literal reason string (current) | Raiser (path:line) | Trigger | Pinned by |
|---|---|---|---|---|
| 1 | `stream identity is unproven: a container trak ordinal is not an FFprobe stream index` | `src/vip_fvs/refinement_adapter.py:215` (`RefinementRefusal`, block `:194-224`) | `stream_identity_derivation == explicitly_selected_trak_ordinal` **and** exact-int `stream_count > 1` (`:202-217`) | `tests/gate3/test_stream_namespace_safety.py:113` (**T1**), `:130` (**T2**) — substring assert |
| 2 | `measured stream does not match requested stream` | `src/vip_fvs/refinement_adapter.py:224` | measured ordinal ≠ `request.selected_stream_index` | no test found (`GREP` across `tests/`) |
| 3 | `candidate stream does not match selected refinement stream` | `src/vip_fvs/refinement_adapter.py:303` | compat wrapper got both `stream_index` and `selected_stream_index` and they differ | no test found |
| 4 | `named source timing could not be measured` | `src/vip_fvs/refinement_adapter.py:184` | wraps `OSError/ValueError` from `parse_iso_bmff_timing` (`:182-185`) | no test found |
| 5 | `selected stream {n} has no timing-bearing trak in these bytes` | `src/gate3/container.py:147` | explicit selector matches no timing trak | no direct pin found; reached indirectly via #7/#10 |
| 6 | `selected stream {n} is not a video (vide) timing trak` | `src/gate3/container.py:149` | explicit selector names a non-`vide` trak | `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:237` (via snapshot wrap, `:244-245` → `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED`) |
| 7 | `ambiguous container: {N} timing-bearing video traks require an explicit selected stream selector` | `src/gate3/container.py:154` | `selected_stream_index is None` and >1 video timing trak | no direct pin found (`GREP`) |
| 8 | `SNAPSHOT_TEMPORAL_STREAM_MISMATCH` | `src/vip_fvs/source_snapshot.py:678` (v1), `:786` (v2) | re-measured `stream_index` ≠ caller `selected_stream_index` | `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:248-259`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:355-362` |
| 9 | `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` | `src/vip_fvs/source_snapshot.py:674` (v1), `:782` (v2) | wraps parser `ValueError` (out-of-range/non-video/ambiguous) | `test_temporal_evidence_v1_matrix.py:208-214` (ordinal 1 on single trak), `:237-245` (audio-only, audio-then-video at ordinal 0) |
| 10 | `SNAPSHOT_TEMPORAL_DECLARATION_INVALID` | `src/vip_fvs/source_snapshot.py:662`, `:770` | `type(selected_stream_index) is not int` / `<0` (e.g. `True`) | `tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py:76-86` |
| 11 | `SNAPSHOT_TEMPORAL_FACTS_INVALID` | `src/vip_fvs/source_snapshot.py:694`, v2 `:815-816` | facts ill-typed, incl. `selected_stream_index >= stream_count` (`:691`, `:804`) | `test_source_snapshot_temporal_v2.py:345-352` |
| 12 | blocked `STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES` | `src/gate3/refinement.py:90-95` | `facts["stream_index"] != stream_index` | no test found; its named pin (`tests/gate3/test_gen2_r8_stream_index_type_authority.py`, cited `refinement.py:93`) **does not exist** |
| 13 | blocked `STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER` | `src/gate3/refinement.py:97-98`, `:503` | not `_exact_int` or `<0` | no test found (same missing file cited) |
| 14 | `AUTHORITATIVE_REFINEMENT_SOURCE_SCOPE_MISMATCH` | `src/vip_fvs/real_source_service.py:576-580` | refinement `stream_index` not exact int or ≠ `probe.selected_stream_index` | `tests/vip_fvs/unit/test_real_source_service.py` (module exists; specific case `NOT_OBSERVED` at this anchor) |
| 15 | `persisted refinement identity does not match bundle` | `src/vip_fvs/review_bundle.py:356-364` (stream term `:360`) | persisted artifact `stream_index` ≠ bundle `refinement.selected_stream_index` | `tests/vip_fvs/unit/test_review_bundle.py` (module exists; exact anchor `NOT_OBSERVED`) |
| 16 | `UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH` | `src/vip_fvs/real_preview_receipt.py:252-255` | plan refinement `selected_stream_index` ≠ bundle source `selected_stream_index` | `tests/vip_fvs/unit/test_real_preview_receipt.py` (module exists; exact anchor `NOT_OBSERVED`) |
| 17 | `MEASUREMENT_STREAM_INDEX_MISMATCH:{ref}` / `:SUBJECT_NOT_OBSERVED` | `src/gate3/receipt.py:88-94` | attestation `measured_stream_index` ≠ persisted measurement ordinal | no pin found (`GREP` `tests/` zero hits) |
| 18 | `ATTESTATION_OBSERVATION_INCONSISTENT:STREAM_IDENTITY_NOT_VERIFIED:{ref}` | `src/gate3/receipt.py:77-81`; sibling `src/gate3/verify.py:96-101` | summary flag false or claimed≠measured or non-exact-int | no pin found |
| 19 | `STREAM_MISMATCH`, `PRODUCER_STREAM_MISMATCH`, `SOURCE_STREAM_OR_TIMEBASE_MISMATCH`, `SOURCE_STREAM_AMBIGUOUS`, `OUTPUT_STREAM_AMBIGUOUS` | `src/vip_fvs/real_preview_verifier.py:376,384,386,299,158` | preview verifier re-probe disagreement / ambiguity | none pinned by literal string (`GREP`); `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py` exercises the module |
| 20 | `NO_VIDEO_STREAM`/`AMBIGUOUS_VIDEO_STREAM` → `NO_ELIGIBLE_VIDEO_STREAM`; frame/stream index selection by FFprobe `index` | `src/vip_fvs/real_source_probe.py:98-117` (map `:66`) | FFprobe payload has 0/>1 video streams without explicit selection | `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py:175-190` (selects index 1 from two fake video streams) |

**Net answer (b):** the single *stream-namespace* refusal is `src/vip_fvs/refinement_adapter.py:215`, pinned only by `tests/gate3/test_stream_namespace_safety.py:113` and `:130`. Everything else is either a same-namespace equality refusal (#2, #8, #12, #14-19) or a container-shape refusal (#5-7, #10-11). No refusal exists for "FFprobe reported index A but I cannot prove it is trak B" when the derivation is *not* `explicitly_selected_trak_ordinal` — i.e. the sole-video path is exempt from proof by construction (`test_stream_namespace_safety.py:148-158`).

## 3. Existing pinned assumptions / xfails (question c)

| Test (path:line) | What it pins | Status (code state) |
|---|---|---|
| `tests/gate3/test_stream_namespace_safety.py:98-113` (T1) | audio-then-video synthetic mp4; ordinal 1 is explicit; `stream_count==2`; adapter refuses with `"stream identity is unproven"` | plain assert, no xfail — `CODE-STATE` green expectation |
| `tests/gate3/test_stream_namespace_safety.py:116-130` (T2) | two-video-traks; parametrized `selected_stream_index ∈ [0,1]`; both refuse `"stream identity is unproven"`; "equal integers across namespaces are not identity" | plain, parametrized (2 cases) |
| `tests/gate3/test_stream_namespace_safety.py:133-145` (T3) | **single-trak** container + explicit ordinal 0 ⇒ `binding_eligible is True`, `evidence_class == MEASURED`, `stream_index == 0` | plain; pins the ordinal-0 escape hatch |
| `tests/gate3/test_stream_namespace_safety.py:148-158` (T4) | `selected_stream_index=None` on audio-then-video ⇒ `SOLE_VIDEO_DERIVATION`, `stream_index == 1`; **no refinement call at all** | plain; pins sole-video exemption without proving it can bind |
| `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:208-214` | ordinal 1 on a one-trak container ⇒ `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` | plain |
| `…v1_matrix.py:217-245` | audio-only and audio-then-video fixtures (built inline via `build_multi_trak_mp4` `:220,:225`), ordinal 0 ⇒ `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` | plain, ids `["audio-only","audio-then-video"]` |
| `…v1_matrix.py:248-259` | monkeypatched measured `stream_index=1` vs declared 0 ⇒ `SNAPSHOT_TEMPORAL_STREAM_MISMATCH` | plain |
| `…v1_matrix.py:376-399` | **strict xfail** `A-12/IT-6 PENDING`: duration-`MISMATCH` source must not bind | `@pytest.mark.xfail(strict=True)` `:376`, def `:383` — **tail policy, not stream namespace** |
| `…v1_matrix.py:342-375` | green counterpart pinning the current defect (MISMATCH still binds, v1 receipt hides it) | plain |
| `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py:29-40` | docstring records that former `xfail(strict=True)` assertions (IT-2) are now satisfied and "must stay satisfied" | no xfail remains in file (`GREP`) |
| `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:23-26` | **explicit scope exclusion**: v2 does not implement "A-7 stream-mapping acceptance" | docstring pin |
| `…temporal_v2.py:188-206` | echoes `stream_identity_derivation`/`stream_handler` into evidence, i.e. provenance preserved but not acted on | plain |
| `…temporal_v2.py:331-352` | fabricated `handler-non-video`/`derivation-absent`/`derivation-empty` ⇒ `SNAPSHOT_TEMPORAL_FACTS_INVALID` (`:810-811` requires `handler == "vide"` and non-empty derivation **string**) | plain; pins that *any* derivation string is admissible |
| `…temporal_v2.py:355-362` | v2 stream disagreement ⇒ `SNAPSHOT_TEMPORAL_STREAM_MISMATCH` | plain |
| `tests/vip_fvs/adversarial/test_source_snapshot_temporal_authority_successor.py:124-156` | snapshot binding composes with refinement; `byte_entry["measured_stream_index"] == binding.selected_stream_index == 0` | plain; **single-trak only** |
| `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py:175-190` | FFprobe side: two fake video streams (index 0,1) + `selected_stream_index=1` ⇒ binding index 1 | plain; monkeypatched FFprobe payload — never tied to a container trak |
| `tests/vip_fvs/unit/test_refinement_adapter.py:13-17` | monkeypatches `container.parse_iso_bmff_timing` to a lambda that **returns `stream_index = selected_stream_index`** | this module therefore cannot observe the A-7 refusal at all |
| `src/vip_fvs/coordinator.py:333,360,362,417` (source, not test) | end-to-end synthetic chain hardcodes ordinal 0 | pins the only exercised end-to-end identity |

No test in `tests/` pins a **multi-trak positive mapping**; no test asserts an FFprobe index and a trak ordinal are the same stream. `GREP` for `xfail` in `tests/` returns only the two A-12/IT-6-related sites (`tests/gate0/unit/evidence_dag_fixtures.py:591-601` are harness internals; `test_temporal_evidence_v1_matrix.py:376` is the single live strict xfail).

## 4. Fixture recipe inventory + gaps (question d)

Builders (`src/gate3/fixturegen.py` `READ`): `_tkhd(track,d)` `:21` (track_ID is a parameter), `_trak_bytes(*,media_timescale,sample_deltas,track=1,handler=b"vide",media_time_offset=0,edit_media_times=None,ctts_offsets=None,declared_duration=None)` `:54-65`, `build_mp4` `:66-72`, `build_multi_trak_mp4(*,media_timescale,traks)` `:73-77` — note `:76` `_trak_bytes(track=i+1,**t)`: **track_ID is forced to the enumeration index and cannot be overridden**; `generate_fixture` `:112-116`.

| Recipe (`RECIPES` :78-92) | Shape | Exercised by a test? |
|---|---|---|
| `cfr_4s_shape` `:79` | uniform CFR, 25 ts | yes (widely) |
| `cfr_30000_1001` `:80` | 30000/1001 timebase | `READ`-only here (`GREP` no direct use) |
| `vfr_nonuniform` `:81` | non-uniform deltas | yes |
| `revision_reencode` `:82` | `variant_tag` re-encode bytes | `GREP` none |
| `origin_nonzero` `:83` | `elst` media_time 125 | exercised via origin-refusal tests (built inline) |
| `ctts_reorder_signed` `:85` | signed composition offsets | yes (`test_temporal_vfr_basis_divergence.py`) |
| `duplicate_pts_retained` `:86` | duplicate presentation PTS | yes |
| `multitrack_video_ambiguous` `:87` | 2 video traks (1000 / 48000 ts) | **`NOT_OBSERVED` — no test consumes it**; tests build the same shape inline |
| `audio_then_video` `:88` | `soun` trak then `vide` trak | **`NOT_OBSERVED` as a recipe consumer**; shape re-created inline at `tests/gate3/test_stream_namespace_safety.py:38-46` |
| `elst_empty` `:89` / `elst_multi_segment` `:90` / `elst_negative_origin` `:91` | unsupported edit lists | `NOT_OBSERVED` as recipe consumers; shapes built inline in origin-refusal tests |

`RECIPES` is reachable only through `build_recipe`/`generate_fixture` (`src/gate3/fixturegen.py:103,112`), called from `src/gate3/functional_prototype.py:129-133` — and **no test imports `functional_prototype`** (`GREP`). So the recipe catalogue is effectively dead documentation; the tests hand-build containers.

**Missing shapes for a positive-mapping RED matrix** (all `NOT_OBSERVED` in `src/gate3/fixturegen.py`):

1. **Reordered track layout with audio between videos** (`vide`,`soun`,`vide`; or `vide`,`soun` with video at ordinal 0 and FFprobe index 2). Expressible as ad-hoc `build_multi_trak_mp4(traks=[vide,soun,vide])` but no recipe, no test, and `stream_count==3` would make the adapter's `>1` guard fire only if the derivation is explicit.
2. **Duplicate `tkhd` track_ID** — impossible via `build_multi_trak_mp4` (`:76` hardcodes `i+1`); requires a new builder or direct `_trak_bytes(track=...)` construction.
3. **Missing `tkhd`** — no parameter to omit it (`_trak_bytes :65` always emits it), so the "identifier absent" fail-closed case is unbuildable.
4. **Non-video-only container** — `build_multi_trak_mp4(traks=[{handler:b"soun"}])` is buildable inline (used at `test_temporal_evidence_v1_matrix.py:220`) but no recipe.
5. **Fragmented MP4** (`moof`/`mvex`/`mfhd`) — no builder, no `moov`-less variant, no `moof` interplay.
6. **Non-ISO-BMFF container** (MKV/AVI/transport stream) — no builder; the "unsupported container" surface is currently exercised only by truncated/garbage bytes.
7. **Trak with `tkhd` but no `stts`** (`stream_count` counts it, `_trak_timing` skips it, `container.py:167-169`) — no fixture exists to prove the count/ordinal skew.

## 5. Natural test homes + collection entrypoints (question e)

| New RED case | Natural home | Collected by CI? |
|---|---|---|
| A-7(c) refusal stays on reordered/audio-between-video layouts; A-7 positive mapping acceptance/refusal matrix | `tests/gate3/test_stream_namespace_safety.py` (already owns T1-T4; module docstring `:1-23` is the A-7 contract statement) | **YES** — `.github/workflows/python-synthetic-smoke.yml:46` |
| Container ordinal/`stream_count` skew from non-timing traks | `tests/gate3/test_stream_namespace_safety.py` or new `tests/gate3/test_container_stream_ordinal*.py` | `test_stream_namespace_safety.py` yes; a *new* file would be **NO** (workflow enumerates files explicitly) |
| Snapshot-layer explicit-ordinal acceptance (`source_snapshot.py:796,810-811` accepts any derivation string) | `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py` | **YES** — `python-synthetic-smoke.yml:48` |
| v1 snapshot ordinal/refusal matrix | `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py` | **NO** — not in either workflow |
| FFprobe probe-side selection/ambiguity | `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py` | **NO** |
| Preview producer cross-namespace equality (`local_preview.py:685`) | `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py` (needs real tools → not CI-safe) / `tests/vip_fvs/unit/test_local_preview.py` | **NO** |
| Preview verifier `STREAM_MISMATCH` family | `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py` | **NO** |
| Review-bundle/plan/receipt stream lineage | `tests/vip_fvs/unit/test_review_bundle.py`, `…/test_real_plan.py`, `…/test_real_preview_receipt.py` | **NO** |

Entrypoint facts (`READ`): `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:5-15` — three workflows, smoke subset is an **explicit file list**, CI matrix CPython 3.11/3.14, `PYTHONPATH=src:experiments:scripts` (`python-synthetic-smoke.yml:42-53`), broad Gate-0 workflow covers only `tests/gate0`. There is **no** `pytest.ini`/`pyproject.toml`/`tox.ini`/root `conftest.py` (`GREP`/`ls`); `scripts/` contains **no** pytest invocation (`GREP`), and `scripts/verify-workspace.sh` does not run pytest (`GREP`). Local-only entrypoint is therefore `PYTHONPATH=src:experiments:scripts python -m pytest <paths>`; `tests/gate3/` contains exactly `test_fvs_synthetic.py` and `test_stream_namespace_safety.py`.

## 6. Open / gaps (`NOT_OBSERVED`)

- **No test executed** by this lane: every status above is `CODE-STATE`, not a measured pass/xfail.
- `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` has **no implementation** in `src/` (`GREP` zero hits); it exists only in `docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:158,280,306` and the A-7 test docstring. The composition layer (`IT-3`) that would raise it is `(c) PENDING` (`authority-disposition-matrix.md:38`).
- `tests/gate3/test_gen2_r8_stream_index_type_authority.py`, cited as the pin for the stream-index type/mismatch ordering at `src/gate3/refinement.py:93` and `src/gate3/container.py:223`, **does not exist** in this worktree (`GREP`/`find` zero hits) → two source comments reference a nonexistent pin.
- Positive mapping evidence source: `tkhd`/`track_ID` is never parsed (`GREP` zero hits in `src/gate3/container.py`); no code currently records "FFprobe stream index → trak" as data, so no downstream record can carry the mapping even if A-7 were decided.
- Real-FFprobe index vs `moov` trak ordinal relationship is **not measured here** (lane D / `d-measured-ffprobe.md` owns the `/opt/homebrew/bin/ffprobe 9.0.2` experiment); this memo asserts only the code's *assumption*, not the runtime coincidence.
- Whether `tests/vip_fvs/unit/test_real_source_service.py`, `test_review_bundle.py`, `test_real_preview_receipt.py` contain case-level pins for reason strings #14-#16 was not resolved to an exact anchor in this lane → `NOT_OBSERVED`.
- Snapshot v2 accepting an `explicitly_selected_trak_ordinal` derivation (`src/vip_fvs/source_snapshot.py:796,810-811`) is read from code; whether any test asserts that acceptance (i.e. the layer-divergence with `refinement_adapter.py:215`) is `NOT_OBSERVED`.
- No plan/preview/QC/receipt digest covers `stream_index` (plan digest `src/gate3/plan.py:163`; QC `to_record` `src/gate3/qc.py:151-156`), so cross-artifact identity substitution is not digest-detectable — this is a read-code conclusion, not an executed attack.
