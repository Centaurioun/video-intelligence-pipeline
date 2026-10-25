# Lane 2 — A-12 tail/duration test inventory and falsifiable synthetic RED matrix

- Lane: `a12-test-matrix` (task-2, docs-only). Worktree branch `docs/gate3-a12-tail-duration-disposition-20261025`, base `1cf13a3ff7ad4f9e5af5527fe8d19063a001cec0`.
- Write scope: this file only. No `src/`, no `tests/`, no git writes. This memo **designs** tests; it does not add or edit any test.
- Evidence labels: `MEASURED` (read from source/tests at this base, or executed), `DERIVED` (inference from measured code + cited lines), `NOT_OBSERVED` (cannot be established in this lane), `EDITORIAL_INFERENCE` (policy judgement, explicitly not evidence).
- Execution limits measured in this lane: `python3.14` has **no pytest** (`No module named pytest`), and `import vip_fvs.source_snapshot` fails at package `__init__` with `ModuleNotFoundError: No module named 'persistent_local_index'`. Therefore every `vip_fvs` bind outcome cited below is `DERIVED` from source + existing pins; only `gate3.*` behaviour was executed (`PYTHONPATH=src`, synthetic bytes only, labelled **PROBE**). No pytest RED state was produced (`NOT_OBSERVED`).

Policies under disposition (as assigned):
- **P1 strict refusal** — a MISMATCH duration never binds (v1 or v2); only MATCH sources may bind.
- **P2 bounded acceptance with predicates** — bind + seal allowed (MISMATCH sealed, not normalized), tail endpoint only when the frozen §8.7 predicates hold, extent `DERIVED_NOT_OBSERVED`, consumers must refuse.
- **P3 deferred / unsupported tail** — bind/seal unchanged; tail endpoint stays refused (status quo).

Frozen §8.7 admissible-tail predicates (design §8.7): `nb_frames == len(pts)`, `duration_consistency == "MATCH"`, `duration_ts > pts[-1]`, requested end `== duration_ts`, extent_state `DERIVED_NOT_OBSERVED`; otherwise `TEMPORAL_AUTHORITY_TAIL_NOT_MEASURED`; never synthesize a following tick; never nominal FPS.

---

## Part 1 — Inventory

### 1(a) The two Case-10 tests, quoted

Both live in `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py`, consume the same module bytes constant, and use the same `_capture` + `_bind` helpers.

Fixture (:54, :57-61):

```python
CFR_BYTES = build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=UNIFORM_DELTAS)
DURATION_INCONSISTENT_BYTES = build_mp4(
    media_timescale=MEDIA_TIMESCALE, sample_deltas=UNIFORM_DELTAS, declared_duration=999,
)
```

Helpers (:84-95, :97-102) — `_capture` writes the bytes to `tmp_path`, `SourceSnapshotStore.capture(... expected_sha256, authorization_id="authorization:synthetic", source_revision_id="revision:synthetic")`; `_bind` calls `store.bind_temporal_authority(snapshot, selected_stream_index=0, declared_vfr=False, declared_reordering=False)`.

**PIN (GREEN, :343-373)** — `test_duration_inconsistent_source_currently_binds_and_issues_v1_evidence`:

```python
facts = parse_iso_bmff_timing_bytes(DURATION_INCONSISTENT_BYTES)
assert facts["duration_ts"] == 999
assert facts["pts_ticks"][-1] + facts["tail_duration_ticks"] == 160
assert facts["duration_consistency"] == "MISMATCH"
store, _source, snapshot = _capture(tmp_path, DURATION_INCONSISTENT_BYTES, name="duration-mismatch")
binding = _bind(store, snapshot)
evidence = binding.as_evidence()
assert evidence["schema_version"] == 1
assert set(evidence) == _V1_EVIDENCE_FIELDS
# The measured MISMATCH never survives into the receipt.
assert "duration_consistency" not in evidence
assert "duration_ts" not in evidence
rebound = store.verify_temporal_authority(snapshot, evidence)
assert rebound.as_evidence() == evidence
```

Its docstring (:346-355) states: "PINNED CURRENT BEHAVIOUR (defect) … This test is deliberately GREEN so the defect is pinned rather than blurred; the corrected expectation lives in the strict-xfail tripwire below."

**XFAIL (strict, marker :376-382, body :383-400)** — `test_duration_inconsistent_source_must_not_bind`:

```python
@pytest.mark.xfail(strict=True, reason=(
    "A-12/IT-6 PENDING: duration/tail policy undecided; v1 binding ignores "
    "duration_consistency"))
def test_duration_inconsistent_source_must_not_bind(tmp_path: Path) -> None:
    facts = parse_iso_bmff_timing_bytes(DURATION_INCONSISTENT_BYTES)
    assert facts["duration_consistency"] == "MISMATCH"
    store, _source, snapshot = _capture(tmp_path, DURATION_INCONSISTENT_BYTES, name="duration-must-refuse")
    with pytest.raises(SourceSnapshotError):
        _bind(store, snapshot)
```

Docstring (:384-393): "becomes `XPASS(strict)` (a real failure) the moment the tail policy is implemented and the refusal appears -- the intended tripwire."

`MEASURED` census: this is the **only** `xfail` marker under `tests/vip_fvs` or `tests/gate3` (all other skips are environment/tool gates: `test_vip_fvs_schema_conformance.py:582,1268`; `test_ffprobe_frame_rows.py:280,297`; `integration/test_local_preview_real_tools_generated.py:254`; `integration/test_preview_fixture_cli.py:21`).

**Precision cost of the xfail predicate** (`DERIVED` from the literal body):
1. `pytest.raises(SourceSnapshotError)` has **no `match=` and no refusal-code assertion**, so *any* `SourceSnapshotError` satisfies it — `SNAPSHOT_DIGEST_MISMATCH`, `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED`, `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`, `EDIT_LIST_ORIGIN_NOT_APPLIED`, `SNAPSHOT_VFR_DECLARATION_MISMATCH`, … A corrupted fixture, a manifest race, or an unrelated regression that refuses during capture/binding would make the tripwire `XPASS` and appear to "confirm" the A-12 policy while proving nothing about duration.
2. Because it accepts any code, a P1 implementation can raise a semantically wrong refusal (e.g. reusing `SNAPSHOT_TEMPORAL_FACTS_INVALID`) and the tripwire still greens; nothing pins *which* authority decision was taken. The eventual slice must add a typed code and `match=` (see Part 2 rows R4/R5/R6), otherwise the A-12 decision is unfalsifiable at the receipt boundary.
3. The tripwire also cannot distinguish v1 from v2 refusal paths: `_bind` is v1-only, so a P1 implementation that only changes `bind_temporal_authority_v2` would leave the tripwire `xfail`-ing (correct for v1, but silently unverified for v2), and vice versa it would green from a v2-only change only if `_bind` itself refused.
4. `strict=True` means once P1 lands, the suite goes **red** until the pin test and marker are updated in the same change — the two are a single atomic edit, not independent tests.

### 1(b) Mutual-exclusion proof

Claim: the two tests cannot both pass under any policy.

1. **Identical input.** Both call the same constructor with identical kwargs (`media_timescale=MEDIA_TIMESCALE=1000`, `sample_deltas=UNIFORM_DELTAS=(40,40,40,40)`, `declared_duration=999`), so they observe byte-identical media (`DURATION_INCONSISTENT_BYTES`, module-level constant, :57-61). Capture is byte-deterministic under the same `tmp_path` recipe (`_capture`, :84-95); the only differing capture argument is `name` ("duration-mismatch" vs "duration-must-refuse"), which is a directory label, not source content.
2. **Identical binding call.** Both call `_bind(store, snapshot)` with the default `stream_index=0`, `declared_vfr=False`, `declared_reordering=False` (:97-102). There is no flag, monkeypatch, environment, or injection distinguishing the two runs.
3. **Incompatible outcomes.** Pin asserts `_bind` **returns** and that `verify_temporal_authority` round-trips. Xfail asserts `_bind` **raises** `SourceSnapshotError`. Return-value vs raise on the same pure function with the same argument is a contradiction: one of the two assertions must be false.
4. **Therefore exactly one test must change** under any policy that touches this decision. `strict=True` makes an XPASS a failure, so the two tests also cannot coexist as written *even before* the policy is implemented — they encode "current" and "correct" simultaneously.
5. The `verify_temporal_authority` clause makes the pin strictly stronger than "binding returns": `derived` from `verify_temporal_authority` (:884-913) the v1 verify route re-binds and compares evidence, so if `_bind` starts raising, the pin fails at its **first** binding assertion, not at verification.

What changes under each policy:

| Policy | Pin test (v1 binds MISMATCH) | Xfail (v1 must refuse) | Legitimacy question |
|---|---|---|---|
| P1 | Breaks immediately (`_bind` raises). Must be replaced by a refusal-with-code test; the assertion set is **inverted**, not loosened. | `XPASS(strict)` → must be rewritten as a plain GREEN test asserting the refusal code. | Legitimate: resolves an explicitly undecided authority question; no evidence claim is weakened — the *stronger* claim (MISMATCH is not authority) replaces the weaker one. |
| P2 | Breaks iff v1 is required to refuse a MISMATCH it cannot seal (v1's frozen 14-field set cannot carry `duration_consistency`; see 1(c) rows 3/12). Survives only if v1 is explicitly allowed to keep issuing "A-frame-only" authority for a MISMATCH source. | Same fork. | If the pin survives, the xfail must be **retired by an explicit policy record** — deleting a strict defect tripwire because policy now endorses the defect is a *decision*, and must be documented, never quietly removed. |
| P3 | Survives verbatim (bind/seal unchanged). | Survivors cannot be strict-XPASSing; the marker must be re-scoped to "deferred", and the *tail-refusal* obligation must be pinned elsewhere (it already is: `real_preview_verifier.py:392-401` + `test_real_preview_verifier_qc.py:341-361`, and gate3 `tail_end` MISMATCH refusal). | Retiring the tripwire is legitimate **only** with a replacement pin that the endpoint stays refused for MISMATCH; otherwise A-12 becomes undetectable. |

None of these options requires weakening an assertion: P1 inverts the pin, P2/P3 must add an explicit policy-level pin where the defect tripwire is retired.

### 1(c) Every other test touching the A-12 surface

`MEASURED` by grep over `tests/vip_fvs/**` and `tests/gate3/**` for `duration_consistency|duration_ts|tail_duration_ticks|presentation_origin_ticks|STREAM_TAIL_NOT_SUPPORTED|TAIL_|xfail`. Legend for breakage: **B** = test breaks (assertion false / marker XPASSes), **C** = test constrains the implementation (breaks if policy is implemented the lazy way), **—** = unaffected. "Policy" columns assume the *intended* implementation shape, and notes flag the fork.

| # | Site | What it pins | P1 | P2 | P3 | Note |
|---|---|---|---|---|---|---|
| 1 | `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:343-373` | v1 MISMATCH binds, 14 fields, round-trips | **B** | **B/C** | — | The pin; see 1(b). |
| 2 | `…/test_temporal_evidence_v1_matrix.py:376-400` | v1 MISMATCH must refuse (any `SourceSnapshotError`) | **B** (XPASS strict) | **B/C** | **C** | Only xfail in the tree. |
| 3 | `…/test_temporal_evidence_v1_matrix.py:425-446` (ids `composition-offsets`, `presentation-origin`, `duration-consistency`, line :430) | Adding any v2 fact to a **v1** receipt → `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` | — | **C** — forbids fixing P2 by appending `duration_consistency`/`duration_ts` to v1 evidence; P2 must refuse-on-v1 or emit v2 | — | The 14-field v1 set is frozen; this is the structural reason P2 needs a v1/v2 routing decision. |
| 4 | `…/test_temporal_evidence_v1_matrix.py:303-335` | `recompute_tail` on MATCH bytes (ts 25, deltas 13/12/13/12): end 50 admitted, wrong timebase blocked `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES` | — | **C** | — | Positive MATCH-tail control; must stay green under P2 (and is the only positive tail admission pin in `tests/`). |
| 5 | `…/test_temporal_evidence_v1_matrix.py:214,245` | `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` for unparsable/patched parser | — | **C** | — | Row R10's code anchor. |
| 6 | `…/test_temporal_evidence_v1_matrix.py:275,300` | `SNAPSHOT_TEMPORAL_FACTS_INVALID` for missing/ill-typed measured facts | — | **C** | — | Rows R6/R7. |
| 7 | `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:273-290` | v2 binds **and seals** MISMATCH (`duration_ts 999`, `duration_consistency "MISMATCH"` in evidence) | **B** (P1 forbids any binding) | — | — | The other load-bearing pin; P1 must turn this into a refusal test. |
| 8 | `…/test_source_snapshot_temporal_v2.py:256-265` (+`origin_refusal.py`) | Nonzero elst origin refused as `EDIT_LIST_ORIGIN_NOT_APPLIED` for v2 and v1 | — | — | — | A-9 frozen; R8; no policy may normalize origin. |
| 9 | `…/test_source_snapshot_temporal_v2.py:314-352` (~26 cases) | Absent/ill-typed measured facts → `SNAPSHOT_TEMPORAL_FACTS_INVALID`, incl. `duration_ts` pop/str/bool/negative, consistency `"match"`/`"PARTIAL"`/forged `"MISMATCH"`/non-str | — | **C** | — | P2 must not relax fact typing; R6/R7. |
| 10 | `…/test_source_snapshot_temporal_v2.py:540-557` | Forged `duration_ts=999` + `duration_consistency="MATCH"` refused on re-verify | — | **C** | — | P2's "sealed, not normalized" guarantee: verifier must keep recomputing consistency. |
| 11 | `…/test_source_snapshot_temporal_v2.py:194-197, :232` | MATCH sealed facts: `duration_ts`, `duration_consistency "MATCH"`, `tail`, `presentation_origin_ticks 0` | — | — | — | Control. |
| 12 | `tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py:100-115` | Zero origin binds v1, `"presentation_origin_ticks" not in evidence`, pts `[0,40,80,120]` | **C** | **C** | — | Same bytes as CFR control; any v1 payload extension breaks this and #3. |
| 13 | `…/test_source_snapshot_temporal_origin_refusal.py:85-92, :133-144, :152-162, :181-206` | Nonzero origin refused on bind **and** verify (exact string equality); absent elst measures origin 0 and binds; monkeypatched origin → `SNAPSHOT_TEMPORAL_FACTS_INVALID` | — | — | — | R8 regression pins; the monkeypatch helper (`_patched_parse` :170-178) is the reuse pattern for R6/R7. |
| 14 | `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:44` (`_FROZEN_PARSE` :40-61: MISMATCH, `duration_ts 240`, pts `(0,40,120,120)`, tail 80) + six successful `_bind` call sites (:131, :151, :180, :213, :264, :343; `_bind` :99-105 → v1 `declared_vfr=True, declared_reordering=True`) | v1 binding of a MISMATCH source, six times, plus symlink/quota/`os.readinto`/malformed-bytes behaviour | **B** ×6 | **B ×6 if v1 must refuse**, else — | — | **Largest single cost of P1**; also the only place where a MISMATCH bind path is exercised for reordering+duplicate-PTS sources. |
| 15 | `…/test_source_snapshot_temporal_single_read.py:302-326` | Malformed bytes / inflated `stts` → `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` with cause `SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID` | — | — | — | R10. |
| 16 | `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py:145, :170` | Exact integer measurement: `has_b_frames`, `nb_frames==4`, `duration_consistency=="MATCH"`, `pts[-1]+tail==duration_ts` | — | **C** | — | VFR MATCH controls (R2/R3). |
| 17 | `…/test_temporal_vfr_basis_divergence.py:248-313, :321-354` | v2 presentation-basis VFR declaration; legacy v1 VFR predicate/`SNAPSHOT_VFR_DECLARATION_MISMATCH` | — | **C** | — | Policy must not alter the VFR predicate while touching duration. |
| 18 | `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:583-700` | Structural gate: `nb_frames` must not appear in `vip_fvs.source_snapshot`, `vip_fvs.real_source_probe`, `vip_fvs.refinement_adapter` ("excluded from the approved v2 payload; derivable as `len(pts_ticks)`"); no `r_frame_rate`/`avg_frame_rate` anywhere; gate3.refinement duration/`nb_frames` lines need provenance markers | — | **C** | — | **Blocks a literal P2**: §8.7 predicate 1 says `nb_frames == len(pts)`, but the sealed v2 payload excludes `nb_frames`; implementing it in `vip_fvs.source_snapshot` would fail this test. P2 must express predicate 1 as `len(pts_ticks)` (tautological) or move it into gate3 — a real design finding, see R7. |
| 19 | `…/test_source_snapshot_temporal_safety.py:713-750` | Only allowed consistency shape `expected = "MATCH" if duration == pts[-1] + tail else "MISMATCH"`; bans `duration_ts * nominal_rate`, `tail_duration_ticks // computed_fps`, aliasing/dynamic keys | — | **C** | — | P2 tail logic must stay inside this shape. |
| 20 | `…/test_source_snapshot_temporal_safety.py:754-782, :784-799, :918-944, :947-959` | Aliased int `duration_ts` refused; post-seal byte mutation → digest mismatch; truncated `ctts`/inflated `stts` → measurement refused; duplicate dts → `SNAPSHOT_DECODE_TIMESTAMPS_INVALID` | — | — | — | R10/R15 regression pins. |
| 21 | `…/test_source_snapshot_temporal_safety.py:530-575` | Nominal 25 fps ticks rejected as endpoint: `{"blocked":"ENDPOINT_NOT_A_PTS_MEMBER"}` + `RefinementRefusal`; measured control (400,600) admitted | **C** | **C** | **C** | The anti-nominal-FPS pin (R15). |
| 22 | `…/test_source_snapshot_temporal_safety.py:821-881` | Semantic candidate: `evidence_class MATCHED`, `binding_eligible False`, `refinement_eligibility NOT_ELIGIBLE`; semantic tick → `UNSUPPORTED_BINDING_DOMAIN` / `semantic_seconds` | — | — | — | R14. |
| 23 | `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:134-165, :341-361` | MATCH evidence artifact (`nb_frames 3`, `duration_ts 191`, consistency MATCH); verifier raises `ValueError("STREAM_TAIL_NOT_SUPPORTED")` for a tail interval → tail refusal is INTENDED today | — | **C** | **C** | P2's "consumers must refuse" is pinned exactly here; do not turn this into a tail-admitting verifier. |
| 24 | `tests/vip_fvs/unit/test_real_source_temporal_authority.py:727-732` | `real_source_service` must not consult `r_frame_rate`, `avg_frame_rate`, `nb_frames`, `duration_ts` | — | **C** | — | P2 endpoint consumption must live in gate3 refine, not the service layer. |
| 25 | `tests/vip_fvs/unit/test_synthetic_recipe.py:118-121` (+`src/vip_fvs/synthetic_recipe.py:91-94`) | Descriptor layer refuses `duration_ticks != pts[-1] + tail_ticks` (`SYNTHETIC_RECIPE_DURATION_INCONSISTENT`) | — | **C** | — | If P2 admits MISMATCH sources, the recipe/descriptor layer still refuses them; fixtures must be built via `gate3.fixturegen`, not `synthetic_recipe`. |
| 26 | `tests/gate3/test_fvs_synthetic.py:25, :35` | `duration_consistency == "MATCH"` in Gate-3 synthetic FVS output; determinism | — | — | — | Control only (MATCH fixture ts 25). |
| 27 | `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py:97,124,163,195,214,237,251,279` | Identity re-measure, compose-with-refinement, truncated mdhd/timing tables, leaf-boundary fields, conflicting declarations, stale identity, forged pts | — | — | — | No duration/tail case; truncation pins reused for R10. |
| 28 | `src/gate3/receipt.py:24, :300` | `measurement_record` carries `duration_ts`/`duration_consistency` but **no** `tail_duration_ticks`; `DURATION_CONSISTENCY_NOT_MATCH` appended whenever consistency ≠ MATCH | — | — | — | `DERIVED`: repo-wide grep shows **no test** references `DURATION_CONSISTENCY_NOT_MATCH` → the receipt-level MISMATCH refusal is currently unpinned (a cheap A-12 hook, and an easy place for a silent regression). |

Also `MEASURED`: `duration_ts` occurrences outside this set are ffprobe-stub/preview JSON only (`tests/gate0_*` :535-569, `tests/vip_fvs/unit/test_local_preview.py:117`, `integration/…` :43,:134,:361) and carry no temporal-policy pins; `presentation_origin_ticks` appears only in the origin-refusal test and `test_source_snapshot_temporal_v2.py`. No test anywhere references `TAIL_*` codes or `TEMPORAL_AUTHORITY_TAIL_NOT_MEASURED` — those codes do not exist in `src/` today (`DERIVED` from the same grep; `src/gate3/refinement.py` has `TAIL_DERIVATION`/`TAIL_REFERENCE_CHECK`/`TAIL_EXTENT_STATES` constants but the `blocked` strings are `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS`, `TAIL_FACTS_INCONSISTENT`, `TAIL_NOT_BINDING_ELIGIBLE`, `TAIL_RECOMPUTED_END_DIFFERS`, `TAIL_REQUIRES_MEASURED_CONTAINER`), and `tail_end`'s MISMATCH state is `UNCERTAIN`, not a typed code.

### 1(d) Fixture-builder capability proof

`MEASURED` from `src/gate3/fixturegen.py` (116 lines) plus execution probes on this base.

Signatures (verbatim):
- `src/gate3/fixturegen.py:66-67` — `build_mp4(*, media_timescale, sample_deltas, media_time_offset=0, variant_tag=b"", declared_duration=None, ctts_offsets=None, handler=b"vide", edit_media_times=None)`.
- `src/gate3/fixturegen.py:54-55` — `_trak_bytes(*, media_timescale, sample_deltas, track=1, handler=b"vide", media_time_offset=0, edit_media_times=None, ctts_offsets=None, declared_duration=None)`.
- `src/gate3/fixturegen.py:73-77` — `build_multi_trak_mp4(*, media_timescale, traks)`; each trak dict supplies `_trak_bytes` kwargs **except** `track` (passing `track` raises `TypeError: … multiple values for keyword argument 'track'` — `MEASURED`).
- `src/gate3/fixturegen.py:38-44` — `_ctts(offsets)` writes signed composition offsets; parser recomputes `pts[i] = dts[i] + offset[i]` (B-frame reorder capable).
- `src/gate3/fixturegen.py:22, :23-26, :27` — `_elst(media_time)`, `_elst_entries(entries)`, `_mdhd(timescale, duration)`.
- `src/gate3/fixturegen.py:49-53` — `sample_deltas_from_pts(pts, tail)`.
- `src/gate3/fixturegen.py:78-92` — `RECIPES` table; `:103-111` `build_recipe`; `:112-116` `generate_fixture(recipe_name, out_dir, *, out_name)` returning `{fixture, path, sha256, container_sha256_of_stts, byte_count}`.

Capability matrix (all `MEASURED` by `PYTHONPATH=src python3.14` probe on this base; every recipe parses through `gate3.container.parse_iso_bmff_timing_bytes`):

| Capability | Buildable? | Exact recipe / measured result |
|---|---|---|
| Declared duration arbitrary (trailing); mismatch | **yes** | `declared_duration=999` on CFR → `duration_ts 999`, `pts[-1]+tail 160`, `MISMATCH`. |
| `duration_ts == last_pts` | **yes** | `sample_deltas=(40,40,80,80), declared_duration=160` → pts `(0,40,80,160)`, dur 160, `MISMATCH`, tail 80. |
| `duration_ts < last_pts` | **yes** | same deltas, `declared_duration=120` → dur 120, `MISMATCH`. |
| `duration_ts == 0` | **yes** | `declared_duration=0` → dur 0, `MISMATCH` (`_mdhd` writes `d` unconditionally, `:27`; duration is never absent at byte level). |
| Reordered / B-frame PTS **with** MATCH | **yes** | `build_mp4(media_timescale=1000, sample_deltas=(40,40,80,80), ctts_offsets=(0,80,-40,-40), declared_duration=200)` → pts `(0,40,120,120)`, dts `(0,40,80,160)`, dur 200, `MATCH`, tail 80, `has_b_frames 1`. (Same bytes with `declared_duration=160` → `MISMATCH`.) |
| Reordered with duplicate PTS, MATCH | yes (recipe) | `ctts_reorder_signed` → pts `(0,40,80,120)`, dur 160, `MATCH`, `has_b_frames 1`. |
| VFR MATCH | **yes** | `sample_deltas=(30,50,40,40)` → pts `(0,30,80,120)`, dur 160, `MATCH`, tail 40. Recipe `vfr_nonuniform` → pts `(0,40,80,160,280)`, dur 780, `MATCH`, tail 500. |
| Nonzero elst presentation origin | **yes** | `media_time_offset=100` → origin 100, `MATCH`; recipe `origin_nonzero` → origin 125. |
| Multi-`trak` video ambiguity | **yes** | `build_multi_trak_mp4(media_timescale=1000, traks=[dict(media_timescale=1000, sample_deltas=(40,40,40)), dict(media_timescale=1000, sample_deltas=(30,50,40), declared_duration=999)])`: no selector → `ValueError "ambiguous container: 2 timing-bearing video traks require an explicit selected stream selector"`; selector 0 → pts `(0,40,80)`, dur 120, `MATCH`, `stream_count 2`; selector 1 → pts `(0,30,80)`, dur **999**, `MISMATCH`, `stream_count 2`. **A container whose two video traks disagree on consistency is buildable today** (R9). |
| audio-before-video trak ordering | **yes** | recipe `audio_then_video`: selector 0 → `ValueError "selected stream 0 is not a video (vide) timing trak"`; selector 1 → pts `(0,50,100)`, dur 150, `MATCH`, `stream_index 1`, `stream_count 2`. |
| Malformed / truncated ISO-BMFF | **yes, by bytes surgery** | No builder exists; tests already slice/patch: safety `_truncate_leaf(blob, b"ctts", remove=4)`, `_inflate_stts_entry_count` (`test_source_snapshot_temporal_safety.py:463-470`), and CFG truncation e.g. `CFR_BYTES[:-40]`. Probe: truncated parse raises `ValueError`. |
| `elst` empty / multi-segment / negative origin | **bytes buildable but permanently unparseable** | `build_recipe` raises `ValueError "unsupported edit list (elst): … has no deterministic origin mapping"` for all three (`elst_empty`, `elst_multi_segment`, `elst_negative_origin`). `MEASURED`; do not design rows that need these to bind. |
| Absent `duration_ts` fact | **NOT byte-buildable** | `_mdhd` always writes a duration; absence exists only as a **fact-layer** mutation (monkeypatch `container_module.parse_iso_bmff_timing_bytes`, precedent `_patched_parse` in `test_source_snapshot_temporal_origin_refusal.py:170-178` and `test_temporal_evidence_v1_matrix.py:127-139`), or as unparsable bytes → measurement refusal. |
| `nb_frames` absent / `!= len(pts)` | **NOT byte-buildable** | Parser sets `nb_frames = len(pts)` (`src/gate3/container.py:197`); only a monkeypatched parse or a hand-built **measurement artifact dict** can express it (`src/gate3/container.py:205-283`). |
| Container-level `mdhd` truncation/absence | yes | bytes truncation → measurement-refused path (successor test :163, :195). |

Conclusion: **every matrix row below is constructible today from synthetic bytes only**, with two exceptions expressed at the fact/artifact layer instead of bytes (R6 absent duration, R7 `nb_frames` mismatch) and one expressed as a caller-level API call (R15 last-delta route). No new fixture builder is strictly required, but a `declared_duration`-on-`ctts` helper would improve R3 readability (nice-to-have, not blocking).

---

## Part 2 — Falsifiable synthetic RED acceptance matrix (design only)

Column key — **L**: layer under test (`v1` = `SourceSnapshotStore.bind_temporal_authority`, `v2` = `…_v2`, `art` = `gate3.container.verified_measurement_artifact`, `tail` = `gate3.temporal.tail_end`, `rt` = `gate3.refinement.recompute_tail`, `refine` = `gate3.refinement.refine`, `fvs` = `vip_fvs.real_preview_verifier.verify_preview`). **Cur**: current outcome at base `1cf13a3ff`. **F**: requires touching a frozen module (`src/gate3/**` or the v1 14-field evidence set). Every "Cur" is `MEASURED` (source/test citation or PROBE) except cells marked `NOT_OBSERVED`.

Compact overview (15 rows):

| R | Scenario | Decisive layer | P1 | P2 | P3 |
|---|---|---|---|---|---|
| 1 | CFR MATCH control | v1/v2/art/tail/refine | admit | admit + tail | admit, tail refused downstream |
| 2 | VFR MATCH | v1/v2/tail | admit (`declared_vfr=True`) | admit + tail | admit, tail refused |
| 3 | Reordered/B-frame MATCH | v1/v2/tail | admit (`reordering=True`) | admit + tail | admit, tail refused |
| 4 | mdhd 999 vs last_pts+tail 160 | v1 + v2 + tail | **refuse bind** | v2 seal (v1 fork), endpoint refused | unchanged (bind/seal), endpoint refused |
| 5 | `duration_ts <= last_pts` | art/tail/refine | refuse bind | seal + endpoint refused | unchanged bind, endpoint refused |
| 6 | absent/unparsable `duration_ts` | v2/tail/refine | refuse bind | seal?, endpoint refused (`MISSING_CONTAINER_FACTS`) | unchanged bind, endpoint refused |
| 7 | `nb_frames` absent/≠`len(pts)` | art (+§8.7 shape) | refuse bind | endpoint predicate only via `len(pts)` | unchanged |
| 8 | nonzero elst origin (A-9) | v1/v2 | refuse (`EDIT_LIST_ORIGIN_NOT_APPLIED`) | same | same |
| 9 | multi-trak / stream ambiguity | parse/v1/v2/tail | per-stream policy | per-stream policy | per-stream policy |
| 10 | malformed/truncated ISO-BMFF | v1/v2 | measurement refusal | same | same |
| 11 | tail end exactly `== duration_ts` | rt/refine | MATCH-only admission | admission + §8.7 | gate3 rt admits / FVS refuses |
| 12 | requested end `!= duration_ts` | rt/refine | refuse | refuse | refuse |
| 13 | tail request, no measured container facts | refine/fvs | refuse | refuse (consumer duty) | refuse |
| 14 | semantic timestamp as endpoint | refine/adapter | never frame-accurate | same | same |
| 15 | nominal-FPS / `last_delta_ticks` derivation | tail | **refuse** | **refuse** | **refuse** |

### R1 — CFR MATCH control
- **L**: v1, v2, art, tail, rt, refine. **Fixture**: `build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40))` (= `CFR_BYTES`). Facts (PROBE): pts `(0,40,80,120)`, dts equal, `duration_ts 160`, `MATCH`, `tail 40`, origin 0, `nb_frames 4`.
- **Cur**: v1 binds with exactly the 14 fields (`test_source_snapshot_temporal_origin_refusal.py:100-115`, same bytes); v2 seals duration facts (`test_source_snapshot_temporal_v2.py:194-197`); art accepts; `rt(end=None)` → `(True, {derivation "duration_ts - last_pts", extent_state "DERIVED_NOT_OBSERVED", tail_end_ticks 160})`; `rt(end=160)` admits (PROBE; cf. sibling timescale pin `test_temporal_evidence_v1_matrix.py:303-335`).
- **P1/P2**: binds; endpoint 160 admissible. **P3**: binds; gate3 `rt`/`refine` currently admit (measured) but policy says deferred → decision required at the consumer boundary; FVS verifier continues `STREAM_TAIL_NOT_SUPPORTED`.
- **RED**: `test_cfr_match_control_binds_and_only_admits_duration_ts_tail_end` — asserts schema 1 + `set(evidence)==14`, v2 sealed pair `(160,"MATCH")`, art ok, `rt(end=160).ok` and `tail_end_ticks==160`, and (P3 variant) no consumer promotes it.
- **F**: no (control). Breaks if v1 field set is extended.

### R2 — VFR MATCH
- **L**: v1, v2, tail. **Fixture**: `build_mp4(media_timescale=1000, sample_deltas=(30,50,40,40))` (PROBE: pts `(0,30,80,120)`, dur 160, `MATCH`, tail 40, dts equal → observed VFR from decode deltas `{30,50,40}`+tail). `declared_vfr=True` required by v1 predicate (`src/vip_fvs/source_snapshot.py:699-705`).
- **Cur**: no test binds this exact byte shape; shape is covered by `test_temporal_vfr_basis_divergence.py:215-240` (control binds CFR/VFR) and `:248-313` (v2 presentation-basis) — exact pt set `NOT_OBSERVED` as a test, facts `MEASURED` by PROBE.
- **P1/P2**: binds (`declared_vfr=True`), tail admissible. **P3**: binds; endpoint refused.
- **RED**: `test_vfr_match_binds_only_with_measured_vfr_declaration_and_admits_tail_end` — asserts bind with `declared_vfr=True`, `SNAPSHOT_VFR_DECLARATION_MISMATCH` with `False`, `tail_end_ticks==160` only from `duration_ts`.
- **F**: no.

### R3 — Reordered/B-frame PTS with MATCH
- **L**: v1, v2, tail. **Fixture**: `build_mp4(media_timescale=1000, sample_deltas=(40,40,80,80), ctts_offsets=(0,80,-40,-40), declared_duration=200)` (PROBE: pts `(0,40,120,120)`, dts `(0,40,80,160)`, dur 200, `MATCH`, tail 80, `has_b_frames 1`, duplicate pts). Sibling bytes `declared_duration=160` → `MISMATCH` (this is `single_read._REORDER_BYTES`-adjacent shape).
- **Cur**: MISMATCH sibling binds six times at `test_source_snapshot_temporal_single_read.py:131,151,180,213,264,343`; MATCH variant has **no** test (`NOT_OBSERVED`), facts PROBE-measured.
- **P1/P2**: binds with `declared_reordering=True`, tail 200 admissible (dur 200 > last pts 120). **P3**: bind, endpoint refused.
- **RED**: `test_reordered_pts_match_binds_and_admits_tail_end_only_at_duration_ts` — asserts `has_b_frames==1`, `duration_consistency=="MATCH"`, bind ok with reordering declared, `tail_end_ticks==200`, and that a request at `dts[-1]=160` is refused (end≠duration_ts) — this proves the tail is measured from **presentation**, not decode order.
- **F**: no (new test only).

### R4 — Trailing-duration MISMATCH (mdhd 999 vs last_pts+tail 160) — the load-bearing row
- **L**: v1 (`bind_temporal_authority`), v2, tail, rt, refine, receipt QC. **Fixture**: `build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40), declared_duration=999)` (= `DURATION_INCONSISTENT_BYTES`).
- **Cur** `MEASURED`: parser `MISMATCH`; v1 binds and emits exactly 14 fields (`test_temporal_evidence_v1_matrix.py:343-373`); v2 binds and seals `duration_ts 999` + `"MISMATCH"` (`test_source_snapshot_temporal_v2.py:273-290`); `tail_end` → `TailEnd(None,True,"UNCERTAIN",False,None)` (PROBE); `rt(999)` and `rt(None)` → `(False, {"blocked":"TAIL_NOT_BINDING_ELIGIBLE","extent_state":"UNCERTAIN"})` (PROBE); `refine` maps that to `blocked: TAIL_NOT_BINDING_ELIGIBLE` (`src/gate3/refinement.py:122-137`); receipt QC would append `DURATION_CONSISTENCY_NOT_MATCH` (`src/gate3/receipt.py:300`, unpinned).
- **P1**: v1 **and** v2 refuse with a **dedicated** code (design a new typed code, e.g. `SNAPSHOT_TEMPORAL_DURATION_INCONSISTENT`; do not reuse `…FACTS_INVALID`). Pin test (:343-373) must be replaced by a refusal test; xfail becomes a plain GREEN code-pinned test; xfail marker deleted **as part of the policy change**.
- **P2**: v2 keeps binding+sealing; v1 fork: refuse (recommended by coherence — v1 cannot carry the MISMATCH, see 1(b)) or keep but then the pin survives and the tripwire must be explicitly retired. Endpoint stays refused (`TAIL_NOT_BINDING_ELIGIBLE`/`UNCERTAIN`); consumers must refuse (`fvs` keeps `STREAM_TAIL_NOT_SUPPORTED`). Optional **named** refusal surface: a typed `TEMPORAL_AUTHORITY_TAIL_NOT_MEASURED` status instead of bare `UNCERTAIN` (row-level test asserts the code, not just falsiness — current `extent_state` string is the only signal).
- **P3**: bind/seal unchanged; the xfail must be re-scoped to "deferred" and replaced by the endpoint-refusal pin below.
- **RED** (three candidate tests — only one family is selected by the policy):
  - P1: `test_duration_mismatch_refuses_temporal_binding_with_typed_duration_code` — `pytest.raises(SourceSnapshotError, match="SNAPSHOT_TEMPORAL_DURATION_INCONSISTENT")` for **both** v1 and v2, and absence of any evidence artifact.
  - P2: `test_duration_mismatch_seals_mismatch_but_never_measures_tail` — v2 evidence contains `duration_ts==999`, `duration_consistency=="MISMATCH"`; `tail_end` returns `binding_eligible False`; `recompute_tail(999)` and `recompute_tail(None)` return `TAIL_NOT_BINDING_ELIGIBLE`; `verified_measurement_artifact` without tail rejects (`MEASUREMENT_ARTIFACT_DURATION_CONSISTENCY_DOES_NOT_RECOMPUTE`); `verify_preview` tail interval still `STREAM_TAIL_NOT_SUPPORTED`.
  - P3: `test_mismatch_binding_unchanged_and_tail_still_refused` — v1 14-field evidence + v2 sealed MISMATCH + endpoint refusal pinned; additionally pin `DURATION_CONSISTENCY_NOT_MATCH` in the receipt QC path (currently untested) so "deferred" is observable rather than silent.
- **F**: **yes** — `src/vip_fvs/source_snapshot.py` binders (and/or the frozen v1 14-field set if any receipt change is contemplated; adding a v2 fact to v1 is forbidden by `test_temporal_evidence_v1_matrix.py:425-446`). P2-unmodified-v1 variant touches no frozen module.

### R5 — `duration_ts <= last_pts`
- **L**: art, tail, rt, refine. **Fixture**: `build_mp4(media_timescale=1000, sample_deltas=(40,40,80,80), declared_duration=160)` → dur **160 == last_pts 160**, `MISMATCH`; and `declared_duration=120` → dur **120 < last_pts 160**, `MISMATCH` (both PROBE). **Structural finding (`DERIVED`)**: the parser defines consistency as `dur == presentation[-1]+tail` (`src/gate3/container.py:190`), so a *MATCH* source with `duration_ts <= last_pts` is impossible **for measured bytes**; the §8.7 clause `duration_ts > pts[-1]` therefore only bites on (a) `dur > last_pts` but `< last_pts+tail` (a MISMATCH subtype, cf. dur 160 vs 160+80), or (b) forged/patched facts and manually built artifacts.
- **Cur**: no test covers these bytes (`NOT_OBSERVED` in tests). `tail_end`: MISMATCH guard fires first → `UNCERTAIN`/not-binding (PROBE); if the guard is bypassed with `consistency="MATCH"` and `dur<=last`, ValueError `"duration_ts does not extend beyond the last PTS"` (PROBE with dur 120/100 and MATCH). `rt` → `TAIL_NOT_BINDING_ELIGIBLE` (consistency gate precedes the `dur<=last` gate — **ordering measured**). `art` with `tail is None` requires `dur>pts[-1] and consistency=="MATCH"`, else `MEASUREMENT_ARTIFACT_DURATION_CONSISTENCY_DOES_NOT_RECOMPUTE` (`src/gate3/container.py:249-253`).
- **P1**: refuse bind (same code family as R4). **P2**: seal; endpoint refused; add a test that a *forged* MATCH/`dur<=last` artifact is rejected (artifact layer already does). **P3**: unchanged.
- **RED**: `test_duration_not_beyond_last_pts_never_yields_tail_end` — parameterized over `declared_duration` 160/120 and over a hand-built artifact with `duration_ts 120`, `consistency "MATCH"`, `tail None`: asserts `art` raises `MEASUREMENT_ARTIFACT_DURATION_CONSISTENCY_DOES_NOT_RECOMPUTE`, `tail_end` raises the `does not extend beyond` ValueError, `refine` blocks. This row is the only one that proves the §8.7 clause is enforced beyond parser-implied MISMATCH.
- **F**: no for the test; a P1 typed-code change touches `src/vip_fvs/source_snapshot.py`.

### R6 — Absent / unparsable `duration_ts`
- **L**: v2, tail, refine, art. **Fixture**: bytes cannot omit `duration_ts` (`_mdhd` writes it, `src/gate3/fixturegen.py:27`) → two sub-fixtures: (i) **fact-layer absence** by monkeypatching `container_module.parse_iso_bmff_timing_bytes` to `facts.pop("duration_ts")` (precedent: `test_source_snapshot_temporal_origin_refusal.py:170-178`, `test_temporal_evidence_v1_matrix.py:127-139`); (ii) **unparsable** bytes `CFR_BYTES[:-40]` / truncated `mdhd`.
- **Cur**: (i) v2 binder requires exact non-negative int (`src/vip_fvs/source_snapshot.py:807`) → `SNAPSHOT_TEMPORAL_FACTS_INVALID` (pinned for `pop` in `test_source_snapshot_temporal_v2.py:314-352`); v1 binder never reads `duration_ts` → binds (`DERIVED` from `:707-721` + grep: no `duration_ts` token in v1 body). (ii) `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` (pinned successor :163,:195; safety :918-944). `tail_end` without `duration_ts` → ValueError `"container facts must include nb_frames and duration_ts"` (PROBE) → refine `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS` (`:126`).
- **P1**: v1 must refuse too (today it does not — **gap**). **P2**: seal not possible without the fact → binding must refuse or seal a "not measured" state; endpoint refused via `MISSING_CONTAINER_FACTS`. **P3**: unchanged (v1 bind, endpoint refused).
- **RED**: `test_binding_refuses_source_without_measured_duration_fact` (monkeypatch; v1 **and** v2 → typed `SNAPSHOT_TEMPORAL_FACTS_INVALID`/duration code) + `test_tail_request_without_duration_fact_blocks_measurement_missing`.
- **F**: yes for P1 (v1 binder); no if policy only constrains v2.

### R7 — `nb_frames` absent or `!= len(pts)`
- **L**: art, plus §8.7 predicate observability. **Fixture**: bytes cannot express it (parser sets `nb_frames=len(pts)`, `src/gate3/container.py:197`) → hand-built measurement artifact dict (`MEASUREMENT_ARTIFACT_FIELDS`) with `nb_frames` popped, `nb_frames=5`, or `nb_frames=True`.
- **Cur**: `art` refuses with `MEASUREMENT_ARTIFACT_NB_FRAMES_INCONSISTENT_WITH_PTS` (`src/gate3/container.py:240-243`, `DERIVED` — **no test references this code**, grep); v1/v2 binders never read `nb_frames` (`grep nb_frames src/vip_fvs/source_snapshot.py` → **0 hits**, `MEASURED`), and the v2 payload deliberately excludes it (`test_source_snapshot_temporal_safety.py:583-700`: `"nb_frames" not in` source_snapshot/real_source_probe/refinement_adapter).
- **P1**: v1 refusal requires deciding whether `len(pts)` suffices (it is always consistent) — otherwise this row is **vacuous at bind**; meaningful only at `art`. **P2**: §8.7 predicate 1 is **unexpressible literally** at the receipt layer; it must be restated as `nb_frames == len(pts)` at the *measurement artifact* boundary (already enforced) and recorded as `DERIVED` in the v2 receipt (facts excluded). Adding the token `nb_frames` to `vip_fvs.source_snapshot` would **break** `test_source_snapshot_temporal_safety.py:583-700`. **P3**: unchanged.
- **RED**: `test_measurement_artifact_nb_frames_mismatch_is_refused` (art, 3 cases: pop/5/True → `MEASUREMENT_ARTIFACT_NB_FRAMES_INCONSISTENT_WITH_PTS` or `…_NOT_RECOMPUTABLE`) + `test_v2_tail_predicate_uses_len_pts_not_nb_frames` (asserts the v2 receipt has no `nb_frames`, and that the §8.7 audit text records the predicate as `DERIVED` from `len(pts_ticks)` — documentation-shape assertion, not a new fact).
- **F**: no source change; policy text must accept the `len(pts)` restatement (`EDITORIAL_INFERENCE` is that this is the only coherent reading given the sealed payload).

### R8 — Nonzero `elst` presentation origin (A-9 refusal path)
- **L**: v1, v2. **Fixture**: `build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40), media_time_offset=100)` (PROBE: origin 100, `MATCH`); `media_time_offset=125` recipe `origin_nonzero`.
- **Cur**: both v1 and v2 refuse with the exact string `EDIT_LIST_ORIGIN_NOT_APPLIED` (`test_source_snapshot_temporal_origin_refusal.py:85-92` bind, `:133-144` verify; `test_source_snapshot_temporal_v2.py:256-265` parametrized over v2 **and** v1). Absent `elst` measures origin 0 and binds (`:152-162`); origin 0 is sealed in v2 (`:232`).
- **P1/P2/P3**: all refuse identically — no policy may normalize origin, and the tail policy must not run on an origin-shifted base. **Ordering question (`NOT_OBSERVED`)**: the refusal order for "nonzero origin **and** MISMATCH" (origin100 + `declared_duration=999`) is unmeasured; if ordering is unspecified the P1 code choice is ambiguous.
- **RED**: `test_nonzero_origin_is_refused_before_any_tail_decision` — origin100+999 bytes → exact `EDIT_LIST_ORIGIN_NOT_APPLIED` (pins ordering) + control origin0 binds; plus a guard that no tail endpoint is ever reported for origin≠0.
- **F**: no.

### R9 — Multi-trak / stream ambiguity
- **L**: parse, v1, v2, tail. **Fixture** (PROBE): `build_multi_trak_mp4(media_timescale=1000, traks=[dict(media_timescale=1000, sample_deltas=(40,40,40)), dict(media_timescale=1000, sample_deltas=(30,50,40), declared_duration=999)])` — one trak `MATCH`, the other `MISMATCH`.
- **Cur**: no selector → `ValueError "ambiguous container: 2 timing-bearing video traks require an explicit selected stream selector"` (`src/gate3/container.py:140-154`; recipe `multitrack_video_ambiguous`); selector 0 → `MATCH` stream_count 2; selector 1 → `MISMATCH` with `duration_ts 999`. No test covers multi-trak **binding/tail** (`NOT_OBSERVED`; probe only parses).
- **P1/P2/P3**: policy is evaluated **per selected stream**; a MISMATCH in a non-selected trak must not block the selected MATCH stream, and a MATCH in a non-selected trak must never lend authority to a selected MISMATCH stream. `tail_end` consumes facts only (no container), so the invariant must be enforced at fact selection.
- **RED**: `test_multitrak_tail_authority_is_scoped_to_the_selected_stream` — selector 0 binds + tail 120; selector 1 (P1) refuses / (P2) seals 999 MISMATCH + endpoint refused; unselected-stream duration never appears in evidence; no-selector parse refuses. Also `test_multi_trak_ambiguity_is_refused_not_resolved_by_nominal_rate`.
- **F**: no.

### R10 — Malformed / truncated ISO-BMFF
- **L**: v1, v2. **Fixture**: `CFR_BYTES[:-40]`, `_truncate_leaf(blob, b"ctts", remove=4)`, `_inflate_stts_entry_count` (+1 entry), empty `b""`, non-BMFF junk.
- **Cur**: `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` with a cause (successor :163,:195; safety :918-944 for ValueError/struct.error; v1 matrix :214/:245 with patched parser). Empty/junk bytes: `DERIVED` same wrapper (`NOT_OBSERVED` by execution for the exact byte shapes).
- **P1/P2/P3**: identical refusal; the tail path must never be reachable, and no fallback to nominal rate or synthesized tail.
- **RED**: `test_truncated_media_cannot_be_reinterpreted_as_a_tail_extent` — parameterized over 5 truncations, asserts `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` + non-empty cause + no evidence object + `tail_end` never called with fabricated facts (assert via a sentinel `container_facts=None` → `binding_eligible False`).
- **F**: no.

### R11 — Tail endpoint exactly `== duration_ts`
- **L**: rt, refine, fvs. **Fixture**: `CFR_BYTES`; `t=PtsTable(TimeBase(1,1000), (0,40,80,120))`; `recompute_tail(end=160)`.
- **Cur**: `(True, {derivation:"duration_ts - last_pts", extent_state:"DERIVED_NOT_OBSERVED", binding_eligible True, tail_end_ticks 160})` (PROBE); positive pin at other timescale `test_temporal_evidence_v1_matrix.py:303-335`; `refine(..., end_tail=True, container_path=…)` produces `extent_state DERIVED_NOT_OBSERVED` + `TAIL_REFERENCE_CHECK` uncertainty (`src/gate3/refinement.py:612-635`); `fvs` verifier refuses tail intervals altogether (`test_real_preview_verifier_qc.py:341-361`).
- **P1**: admission only for MATCH sources (this fixture is MATCH) — P1 does not remove MATCH endpoints. **P2**: exactly this endpoint is admissible, with all five §8.7 predicates and `DERIVED_NOT_OBSERVED`; no other end. **P3**: **status-quo split must be stated explicitly** — gate3 `rt`/`refine` today admit this endpoint while the FVS verifier refuses tails; "deferred/unsupported-tail" must decide whether the gate3 admission is frozen-in (then P3 ≠ "no endpoint anywhere") or gated off.
- **RED**: `test_tail_end_equal_to_duration_ts_is_the_only_admissible_end` — asserts `rt(160).ok`, `tail_end_ticks==160`, `extent_state=="DERIVED_NOT_OBSERVED"`, `derivation=="duration_ts - last_pts"`; negative controls 159/161/120/`None`; and (P3) `verify_preview` still raises `STREAM_TAIL_NOT_SUPPORTED`.
- **F**: no.

### R12 — Requested end `!= duration_ts`
- **L**: rt, refine. **Fixture**: `CFR_BYTES`, `rt(end=120)`, `rt(end=161)`, `rt(end=0)`.
- **Cur**: `rt(120)` → `(False, {"blocked":"TAIL_RECOMPUTED_END_DIFFERS","requested":120,"recomputed":160})` (PROBE); refine maps to `TAIL_RECOMPUTED_END_DIFFERS` (`src/gate3/refinement.py:134`).
- **P1/P2/P3**: all refuse (a MATCH source does not loosen endpoint equality).
- **RED**: `test_tail_request_short_of_or_beyond_duration_ts_is_refused` — parameterized ends, exact blocked code + `requested`/`recomputed` detail preserved.
- **F**: no.

### R13 — Tail request with no measured container facts
- **L**: refine, fvs. **Fixture**: `refine(table, start=0, end=None, end_tail=True)` with `container_path=None` and `source_content_digest` present; also `tail_end(table)` with no facts.
- **Cur**: `{"blocked":"TAIL_REQUIRES_MEASURED_CONTAINER"}` (`src/gate3/refinement.py:534`); `tail_end` no-facts → `TailEnd(None,True,"UNCERTAIN",False,None)` (PROBE); FVS verifier → `ValueError("STREAM_TAIL_NOT_SUPPORTED")` (`src/vip_fvs/real_preview_verifier.py:392-401`).
- **P1/P2/P3**: all refuse (this **is** the P2 "consumers must refuse" obligation and the P3 default).
- **RED**: `test_tail_requires_measured_container_facts_and_consumer_refuses` — pins the blocked code, the non-binding `TailEnd`, and the FVS refusal string; asserts no endpoint can be produced from refinement bookkeeping alone.
- **F**: no.

### R14 — Semantic timestamp candidate used as an endpoint
- **L**: refinement adapter / refine. **Fixture**: existing semantic-candidate evidence shape from `test_source_snapshot_temporal_safety.py:821-849` (MATCHED candidate) and :852-881 (semantic tick 500).
- **Cur**: semantic candidate stays `evidence_class MATCHED`, `binding_eligible False`, `refinement_eligibility NOT_ELIGIBLE`; a semantic tick as a binding domain → `{"blocked":"UNSUPPORTED_BINDING_DOMAIN","time_domain":"semantic_seconds"}`.
- **P1/P2/P3**: invariant — a semantic timestamp may only **identify candidates**, never become a frame-accurate cut or a tail endpoint; no policy may promote semantic seconds into ticks.
- **RED**: `test_semantic_candidate_identifies_but_never_cuts_the_tail` — asserts candidate is non-binding/non-refinable, semantic tick 500 refused with `UNSUPPORTED_BINDING_DOMAIN`, and no tail endpoint can be constructed from a semantic value even when its rounded tick equals `duration_ts`.
- **F**: no.

### R15 — Nominal-FPS / `last_delta_ticks` derivation attempt
- **L**: tail (public API), refine, fvs. **Fixture**: `t=PtsTable(TimeBase(1,1000),(0,40,80,120))`.
- **Cur** (PROBE): `tail_end(t, last_delta_ticks=40, rate_regime="uniform")` → `TailEnd(160,True,"DERIVED_NOT_OBSERVED",True,"last_pts + uniform_delta")` — a **synthesized** tick that claims tail authority from `last_pts + delta`, with `binding_eligible True` (`src/gate3/temporal.py:47-49`). `rate_regime="variable"/None` → ValueError `"last-delta tail extent requires recorded uniform regime"`; no-facts → not eligible; **consistency key absent with `nb_frames`+`duration_ts` present → still derives** `TailEnd(160,…,True)` (`DERIVED` from PROBE: predicate hole vs §8.7's mandatory `MATCH`).
- **Policies**: all three must refuse this derivation (§8.7 "never synthesize a following tick", "never nominal FPS"); P2 in particular must make `binding_eligible` achievable **only** through measured `duration_ts`. Existing nominal-FPS pin `test_source_snapshot_temporal_safety.py:530-575` (`ENDPOINT_NOT_A_PTS_MEMBER`) and the structural bans (`:583-700`, `:713-750`, `test_real_source_temporal_authority.py:727-732`) must stay green; `src/gate3/discriminating.py`'s nominal-25 comparator may remain only as an explicitly labelled adversarial comparator.
- **RED**: `test_last_delta_derivation_is_not_tail_authority` — asserts `tail_end(..., last_delta_ticks=40, rate_regime="uniform")` is **not** binding-eligible / raises with a typed code, that `refine` never supplies `last_delta_ticks` (`inspect.signature`/keyword-capture), and that a facts dict lacking `duration_consistency` cannot produce a binding-eligible tail (closes the measured predicate hole); plus `test_missing_consistency_fact_cannot_measure_tail`.
- **F**: **yes** — `src/gate3/temporal.py` (`tail_end` public signature/behaviour). No test currently pins the `last_delta_ticks` branch (grep `last_delta_ticks` in tests → only refinement internals), so this is the lowest-conflict, highest-value RED slice.

---

## Required rows per policy (falsifiability minimum)

- **P1 (strict refusal)** — R4 (v1 **and** v2 refuse, typed code), R5 (dur≤last additional clause), R6 (absent duration → v1 must stop binding), R15 (no synthesized authority), plus controls R1/R2/R3 to prove refusal is not over-broad (MATCH sources must still bind) and R8/R9/R10 to prove the refusal is the duration decision, not an accidental parse/origin/stream refusal (the precision gap in the current xfail). Optional hardening: R11/R12/R13 to show endpoints stay exact.
- **P2 (bounded acceptance with predicates)** — R1/R2/R3 (admission controls), R4 (v2 seals, endpoint refused, consumers refuse), R5 + R7 (predicate 3 and the `nb_frames`→`len(pts)` restatement), R6 (missing fact → endpoint unavailable), R8 (origin gate precedes tail), R9 (per-stream scoping), R11/R12/R13 (endpoint equality / inequality / consumer duty), R14 (semantic never cuts), R15 (no fallback). P2 is unfalsifiable without R4 + R7 + R15.
- **P3 (deferred / unsupported tail)** — R4 (bind/seal unchanged + receipt-level `DURATION_CONSISTENCY_NOT_MATCH` observed), R11 (explicitly resolve the gate3-admits-vs-FVS-refuses split), R13 (consumer refusal), R15 (no synthesis), R8/R9/R10 (unrelated refusals unchanged), and R1/R2/R3 as controls. P3 additionally requires the A-12 "deferred" record to replace the strict-xfail tripwire, otherwise deferral is indistinguishable from regression.

## Reusable fixture bytes (no new builder needed)

| Existing bytes / helper | Where | Reused by |
|---|---|---|
| `CFR_BYTES` (`build_mp4(1000,(40,40,40,40))`) | `test_temporal_evidence_v1_matrix.py:54`; `origin_refusal.py:30-38` | R1, R8 control, R11, R12, R13, R15 |
| `DURATION_INCONSISTENT_BYTES` (`declared_duration=999`) | `test_temporal_evidence_v1_matrix.py:57-61`; `test_source_snapshot_temporal_v2.py:273-290` | R4 |
| `declared_duration=160/120/0` variants of deltas `(40,40,80,80)`/`(40,40,40,40)` | new kwargs only (`build_mp4`) | R5, R6(ii) |
| Reorder bytes `(40,40,80,80)+(0,80,-40,-40)` (`_REORDER_BYTES`) | `test_source_snapshot_temporal_single_read.py:32-36` | R3 (add `declared_duration=200` for MATCH), R4-family |
| `media_time_offset=100` origin bytes | `origin_refusal.py:36-38`; v2 :256-265 | R8 |
| multi-trak + audio-then-video recipes | `fixturegen.RECIPES` (`:78-92`) | R9 |
| `_truncate_leaf` / `_inflate_stts_entry_count` | `test_source_snapshot_temporal_safety.py:463-470` | R10, R6(ii) |
| `_patched_parse` monkeypatch pattern | `origin_refusal.py:170-178`; v1 matrix :127-139 | R6(i), R7 |
| VFR `(30,50,40,40)` / `vfr_nonuniform` | `build_mp4` / `fixturegen.RECIPES` | R2 |
| MATCH measurement artifact dict | `test_real_preview_verifier_qc.py:134-165` | R1, R7, R11 |
| semantic-candidate evidence shape | `test_source_snapshot_temporal_safety.py:821-881` | R14 |

## Gaps / non-claims

- `NOT_OBSERVED`: no pytest execution in this lane (pytest absent for `python3.14`; `vip_fvs` unimportable without `persistent_local_index`), so no RED was produced and no current-green claim is execution-verified. All `vip_fvs`-layer rows are `DERIVED` from cited source/tests; `gate3` rows are PROBE-measured.
- `NOT_OBSERVED`: refusal ordering for combined origin+MISMATCH fixture (R8), multi-trak **binding** behaviour (R9), and empty/junk-byte refusal code (R10) — all executable once pytest is available in the project environment.
- Missing fixture capability: absent-`duration_ts` and `nb_frames`-mismatch are not byte-expressible (`fixturegen._mdhd` always writes duration; parser derives `nb_frames`), so those rows must be expressed at the fact/artifact layer; that is the only capability gap and it needs no new builder.
- `EDITORIAL_INFERENCE`: the P2 predicate-1 restatement (`nb_frames == len(pts)` → derived from sealed `pts_ticks`) and the P2 v1-refusal recommendation are policy judgements, not measured facts; both are flagged in 1(b)/R4/R7.
