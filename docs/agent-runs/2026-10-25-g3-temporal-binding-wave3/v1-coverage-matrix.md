# Gate-3 temporal evidence — v1 12-case coverage matrix (wave 3)

- Status: `TEST_EVIDENCE_WORK` (one new test module + this doc; no source change, no commit).
- Worktree: `.worktrees/g3-temporal-binding-wave3`
- Branch: `implementation/g3-temporal-binding-wave3-20261025`
- HEAD at first measurement: `6b186644d` (`b790488aa` + `gate3(docs): audit what v1 snapshot temporal evidence actually proves`); base `5439bfcc0`. The branch advanced to `dc9d44eab` (`+ gate3(docs): A-3 decision request, alternatives analysis, IT-8 provenance handoff`, docs-only, no source/test delta) while this wave ran; the full suite was re-run on `dc9d44eab` with the identical result line below.
- New test module: `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py` (29 collected nodes: 28 passing + 1 strict `xfail`).
- Inputs read: `docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/v1-evidence-baseline.md` (measured case matrix, refusal codes, line numbers).
- Every fixture below is synthetic ISO-BMFF from `gate3.fixturegen.build_mp4` / `build_multi_trak_mp4`, captured through `SourceSnapshotStore.capture` under pytest `tmp_path`. No real media, network, model, ffmpeg, provider, or archive access.
- Node ids below were obtained with `pytest --collect-only -q`; none are invented. Refusal codes were obtained by executing the tests on this HEAD, not read off the source by inspection alone.

## 1. Required 12-case matrix

Legend: `COVERED` = evidence exists and is green; `GAP-NOW-FILLED` = authorized v1 gap filled by this wave's new module; `BLOCKED-PENDING-A3` = must not be written yet.

| # | Required case | Classification | Concrete test node ids | Measured result / notes |
|---|---|---|---|---|
| 1 | Valid legacy v1 evidence | `COVERED` | `tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py::test_zero_origin_binding_succeeds_with_unchanged_v1_evidence`; `.../test_zero_origin_evidence_survives_verify_temporal_authority`; `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py::test_temporal_binding_remeasures_snapshot_identity_and_declared_constraints`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py::test_snapshot_binds_only_measured_pts_and_media_timebase` | `schema_version == 1`, exact 14-field set asserted; `bind -> as_evidence -> verify_temporal_authority` round-trips. Pre-existing. |
| 2 | Valid v2 evidence | `BLOCKED-PENDING-A3` | **no node id — no test written** | A-3 (evidence-schema/contract owner) is `PENDING`; IT-1 is blocked on A-3 (baseline §10.3). The v1 verifier's exact-set gate refuses any added v2 fact and its binding-equality gate refuses `schema_version=2` (baseline §7; measured again in this wave under case 11). Writing a v2 test now would encode an invented contract and a fake green. |
| 3 | Tampered digest / source / revision | `GAP-NOW-FILLED` | new: `test_temporal_evidence_v1_matrix.py::test_tampered_retained_source_bytes_refuse_temporal_verification`, `::test_tampered_manifest_body_refuses_temporal_verification`, `::test_tampered_evidence_provenance_fact_refuses_verification[revision]`, `::…[source-digest]`, `::…[manifest-digest]`, `::…[snapshot-id]`; pre-existing overlap: `tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py::test_verify_temporal_authority_refuses_after_store_mutation_and_tamper`, `tests/vip_fvs/integration/…successor.py::test_temporal_binding_refuses_forged_pts_even_with_recomputed_digest` | Measured codes: retained-byte truncation/rewrite -> `SNAPSHOT_DIGEST_MISMATCH` (verify **and** re-bind); rewritten-but-internally-consistent manifest -> `SNAPSHOT_MANIFEST_DIGEST_MISMATCH`; evidence field edit (`source_revision_id`, `source_sha256`, `snapshot_manifest_sha256`, `snapshot_id`) -> `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`. |
| 4 | Incorrect selected stream | `GAP-NOW-FILLED` | new: `::test_selected_stream_index_out_of_range_refuses_binding`, `::test_selected_stream_index_pointing_at_non_video_trak_refuses_binding[audio-only]`, `::…[audio-then-video]`, `::test_measured_stream_index_disagreement_refuses_binding`; pre-existing overlap: `tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py::test_temporal_declaration_refusal_covers_unmeasured_stream_index` (bool selector only) | Out-of-range ordinal (`0..stream_count-1` violated) and a timing-bearing non-`vide` `trak` both refuse `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` (parser fail-closed). The measured-ordinal disagreement gate (`measured["stream_index"] != selected`) was exercised by patching only the measured ordinal after a real parse -> `SNAPSHOT_TEMPORAL_STREAM_MISMATCH`. Negative selector stays `SNAPSHOT_TEMPORAL_DECLARATION_INVALID` (pre-existing). |
| 5 | Missing or conflicting timescale | `GAP-NOW-FILLED` | new: `::test_missing_measured_media_timescale_fails_closed`, `::test_wrong_typed_measured_media_timescale_fails_closed[string-1000]`, `::…[bool-True]`, `::…[zero-0]`, `::…[negative--1000]`, `::test_r3_route_blocks_time_base_that_does_not_match_named_bytes`; pre-existing overlap: `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py::test_timebase_mutation_in_retained_snapshot_refuses_verify_and_bind`, `::test_mutated_evidence_timebase_refuses_temporal_verification`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py::test_refine_requires_canonical_source_native_timebase_at_byte_admission` | Missing `media_timescale` and any non-exact-positive-int value (`string`, `bool`, `0`, negative) refuse `SNAPSHOT_TEMPORAL_FACTS_INVALID` (parser-result patched after a real measurement, same technique as the origin-refusal test). R3 was cheaply callable: canonical `(1, 25)` table binds the measured tail (`tail_end_ticks=50`, `derivation="duration_ts - last_pts"`), while `(2, 25)` is blocked `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES` via `src/gate3/refinement.py::recompute_tail` -> `_resolve_byte_authority`. |
| 6 | CFR presentation timestamps | `COVERED` | `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py::test_control_plain_cfr_bases_agree_and_binding_accepts_cfr`; `::test_control_agreeing_declarations_bind_and_persist_declaration[cfr]`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py::test_snapshot_binds_only_measured_pts_and_media_timebase` (CFR controls) | Uniform decode == presentation intervals; `declared_vfr=False` accepted; exact integer ticks asserted. Pre-existing. |
| 7 | Nonuniform VFR timestamps | `COVERED` | `test_temporal_vfr_basis_divergence.py::test_control_plain_vfr_bases_agree`; `::test_control_agreeing_declarations_bind_and_persist_declaration[vfr]`; `test_source_snapshot_temporal_safety.py::test_nominal_25fps_frame_times_disagree_with_measured_vfr_timing` | Non-uniform spacing measured from bytes, `declared_vfr=True` accepted, nominal-FPS arithmetic refused as an endpoint basis. The presentation-basis *correction* remains a strict-xfail in the same module (A-3/IT-2), which is the intended RED capture, not coverage of case 7. |
| 8 | B-frame presentation/decode reordering | `COVERED` | `test_source_snapshot_temporal_safety.py::test_snapshot_binds_measured_decode_order_separately_from_presentation`; `test_temporal_vfr_basis_divergence.py::test_case_i_decode_basis_cfr_presentation_basis_vfr_exact_integers`; `::test_case_ii_decode_basis_vfr_presentation_basis_cfr_exact_integers` | `pts_ticks != dts_ticks` measured, both orders retained separately, `declared_reordering=True` accepted; the v1 predicate's false-positive/false-negative behaviour is captured (Dv-3). |
| 9 | Unsupported / nonzero `elst` origin | `COVERED` | `tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py::test_nonzero_edit_list_media_time_refuses_binding`, `::test_verify_temporal_authority_refuses_nonzero_origin_snapshot`, `::test_absent_edit_list_measures_zero_origin_and_binds`, `::test_missing_measured_origin_fails_closed`, `::test_boolean_measured_origin_fails_closed`; `tests/vip_fvs/integration/…successor.py::test_temporal_binding_refuses_truncated_timing_tables_with_typed_error[elst]` | Nonzero origin refuses `EDIT_LIST_ORIGIN_NOT_APPLIED` on bind and verify; never normalized or subtracted; a missing/ill-typed measured origin fails closed `SNAPSHOT_TEMPORAL_FACTS_INVALID`. Multi-segment/negative/empty edit lists refuse at parse time (`SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED`). |
| 10 | Missing or inconsistent duration / tail | `GAP-NOW-FILLED` (defect pinned) | new: `test_temporal_evidence_v1_matrix.py::test_duration_inconsistent_source_currently_binds_and_issues_v1_evidence` (green, pins current behaviour), `::test_duration_inconsistent_source_must_not_bind` (`strict xfail`, corrected expectation) | **Measured defect.** `build_mp4(declared_duration=999)` with `sample_deltas=(40,40,40,40)` measures `duration_ts=999`, `presentation[-1]+tail=160`, `duration_consistency="MISMATCH"`. `bind_temporal_authority` never reads `duration_consistency`, so the source still binds and issues `schema_version: 1` evidence with the frozen 14-field set (no `duration_ts`/`duration_consistency` carried). This is a real v1 gap against the still-undecided tail policy A-12/IT-6; pinned green so it cannot be blurred, and the corrected expectation is `@pytest.mark.xfail(strict=True, reason="A-12/IT-6 PENDING: duration/tail policy undecided; v1 binding ignores duration_consistency")`. |
| 11 | Missing or contradictory provenance facts | `GAP-NOW-FILLED` | new: `::test_removed_required_evidence_field_is_refused[schema_version]`, `::…[source_revision_id]`, `::…[timebase]`, `::…[evidence_sha256]`, `::test_added_v2_style_evidence_field_is_refused[composition-offsets]`, `::…[presentation-origin]`, `::…[duration-consistency]`, `::test_contradictory_snapshot_manifest_sha256_refuses_verification`; pre-existing overlap: `tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py::test_temporal_evidence_field_layer_is_refused` | Removed required field -> `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`; added v2-style fact (`composition_offsets`, `presentation_origin_ticks`, `duration_consistency`) -> `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`; digest-shaped but contradictory `snapshot_manifest_sha256` (`"0"*64`) passes the type layer (which does not validate that digest) and is caught by canonical rebinding -> `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`. |
| 12 | Independent verification after serialization | `GAP-NOW-FILLED` | new: `::test_json_round_trip_preserves_canonical_form_and_still_verifies`, `::test_byte_flipped_evidence_digest_refuses_verification`, `::test_tuple_encoded_ticks_are_not_the_canonical_serialized_form`; pre-existing overlap: `test_source_snapshot_temporal_refusals.py::test_valid_temporal_evidence_still_round_trips` | Measured: the canonical body is already JSON-native (lists); `json.loads(json.dumps(evidence))` preserves it and `verify_temporal_authority` still succeeds (independent re-verification against retained bytes). A byte-flipped but digest-shaped `evidence_sha256` refuses `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`. Measured finding: a Python object copy that *restores tuples* (`pts_ticks`/`dts_ticks` as tuple) refuses `SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID`; the normalizing round-trip must therefore be canonical JSON, and the test records this instead of claiming generic round-trip success. |

## 2. Blocked / pending summary

| Case | State | Reason | Authority reference |
|---|---|---|---|
| 2 — valid v2 evidence | `BLOCKED-PENDING-A3` | v2 evidence schema undecided; no v2 test may be written. v1 verifier structurally refuses v2 (`FIELDS_INVALID` for any added field, `BINDING_MISMATCH` for `schema_version=2`). | baseline §7, §10.3; design A-3; IT-1 blocked on A-3 |
| 10 — corrected tail/duration refusal | `PENDING` (defect captured) | Corrected expectation recorded as strict xfail; the fix is A-12/IT-6, not authorized in this wave. | `docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/`; baseline §10 |
| 7 — presentation-basis VFR predicate | `PENDING` (separate RED already captured) | Not a gap of the 12-case list; the predicate correction (A-2/IT-2) is a strict xfail in `test_temporal_vfr_basis_divergence.py`. This wave did not touch it. | design §8.6; baseline §4, §10.1 |

`NOT_OBSERVED`: no product caller of `bind_temporal_authority`/`verify_temporal_authority` in `src/` (baseline §1); no real-media origin/duration distribution measured here (all fixtures synthetic); the R3 evidence above is module-level `recompute_tail` behaviour, not the full `refine()` pipeline (which has separate pre-existing coverage).

## 3. Measured refusal codes introduced/confirmed by the new module

| Scenario | Exact refusal code | Layer |
|---|---|---|
| retained snapshot bytes truncated after capture (verify and re-bind) | `SNAPSHOT_DIGEST_MISMATCH` | store `verify()` |
| on-disk manifest body rewritten with only internal self-digest recomputed | `SNAPSHOT_MANIFEST_DIGEST_MISMATCH` | store `verify()` |
| evidence identity field edited without canonical-digest recompute | `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` | `verify_temporal_authority` |
| selected stream ordinal out of range / non-video `trak` | `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` | measurement wrapper |
| measured stream ordinal disagrees with the selected ordinal | `SNAPSHOT_TEMPORAL_STREAM_MISMATCH` | bind fact guard |
| `media_timescale` missing or not an exact positive `int` | `SNAPSHOT_TEMPORAL_FACTS_INVALID` | bind fact guard |
| required evidence field removed / any v2-style field added | `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` | evidence field-set gate |
| contradictory `snapshot_manifest_sha256` or flipped `evidence_sha256` | `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` | canonical rebinding |
| tuple-encoded tick arrays after a non-JSON copy | `SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID` | evidence type gate |
| R3 named-bytes route with a non-matching declared timebase | `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES` | `gate3/refinement.py` blocked record |

## 4. Commands and exact result lines

Run from the worktree root with `PYTHONPATH=src:experiments:scripts ../../.venv/bin/python`:

```
python -m pytest tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py -q -p no:cacheprovider
29 tests collected (28 passing + 1 strict xfail):
28 passed, 1 xfailed in 0.13s

python -m pytest tests/gate3 tests/vip_fvs -q -p no:cacheprovider
1150 passed, 3 xfailed in 5.74s
```

Numbering, stated explicitly so the figures are not misread:

- **Wave base** `5439bfcc` (pristine): `1109 passed`, **0 xfailed**.
- **`1122 passed, 2 xfailed`** is the state after the three evidence-only commits that precede this module in the
  integration branch (`3779cad05` A-9 +7 nodes → 1116, `b790488aa` IT-2 +6 green/+2 xfail → 1122/2). It is *not*
  the wave base.
- **`1150 passed, 3 xfailed`** is the **integration branch** figure (`dc9d44eab` + this module). The figures above
  were obtained with this module present in the working tree before it was committed, so they name a state that
  never existed as a commit on that branch. Committed-tree figures, measured per PR branch:

| Tree | `tests/gate3 tests/vip_fvs` |
|---|---|
| `implementation/g3-a9-origin-enforcement-20261025` (PR #176) | `1116 passed` |
| `implementation/g3-temporal-binding-evidence-20261025` (PR #177, this module) | `1143 passed, 3 xfailed` |
| integration `implementation/g3-temporal-binding-wave3-20261025` | `1150 passed, 3 xfailed` |

Delta attributable to this module in every tree above: `+28 passed`, `+1 xfailed` — exactly its 28 green nodes and
its one intended strict-xfail tripwire. Existing assertions were not modified or weakened.
