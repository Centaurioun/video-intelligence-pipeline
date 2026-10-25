# Lane 1 — Source trace: stream-tail / container-duration custody and refusal

- Packet: Gate-3 A-12 tail-duration disposition, Lane 1 (documentation only).
- Base: `docs/gate3-a12-tail-duration-disposition-20261025` @ `1cf13a3ff7ad4f9e5af5527fe8d19063a001cec0` (`origin/main`).
- All `file:line` citations are repo-relative at this exact base.
- Evidence classes used: **MEASURED** (code/test text read at this base), **DERIVED** (explicit inference from measured code), **NOT_OBSERVED**, **EDITORIAL_INFERENCE**. `VERIFIED` is not used. No tests were executed and no media was probed in this lane; statements about what tests assert are readings of test source, not execution results. No frame counts are inferred from seconds × nominal FPS; every temporal value cited is an integer tick.

## 0. One-line verdict

The tail fact set is **produced and sealed by Gate-3** (`container.py` measurement dict; `source_snapshot.py` V2 evidence) but is **not consumed by any product path**: V1 evidence drops it, the only temporal-evidence consumers are the producer's own verify methods and tests, and the FVS preview verifier never reads duration/consistency/tail and refuses every interval whose end is not a strictly following measured PTS (`real_preview_verifier.py:392-400`). A genuine `MISMATCH` is therefore *sealed* at bind, *never refused* at temporal verification, but *does* refuse downstream tail binding (`refinement.py:446-449`), receipt claimability (`receipt.py:300`), and Gate-3 tail agreement (`verify.py:55-59`).

---

## 1. Behaviour matrix

`V1` = `VerifiedSourceTemporalBinding` / `bind_temporal_authority` / `_verify_temporal_evidence_v1`. `V2` = `VerifiedSourceTemporalBindingV2` / `bind_temporal_authority_v2` / `_verify_temporal_evidence_v2`.

| # | Stage | Input state | Current outcome | Citation | Class |
|---|-------|-------------|-----------------|----------|-------|
| 1 | Container measurement (producer) | Any ISO-BMFF with selected video trak | `duration_consistency = "MATCH" iff duration_ts == presentation[-1] + tail_duration_ticks` where `tail = deltas[-1]`; no elst-origin subtraction in the comparison | `src/gate3/container.py:173-190` (esp. `:187`, `:190`) | MEASURED |
| 2 | Measurement-artifact validation | Persisted measurement whose `duration_ts/consistency/tail` do not recompute | `MEASUREMENT_ARTIFACT_DURATION_CONSISTENCY_DOES_NOT_RECOMPUTE` | `src/gate3/container.py:245-258` | MEASURED |
| 3 | V1 bind | Consistent (`MATCH`) source, zero elst origin | Binds; reads only `pts_ticks`, `dts_ticks`, `media_timescale`, `stream_count`, `tail_duration_ticks`, `presentation_origin_ticks` (+ digest/stream/index cross-checks); evidence body = 14 keys with **no** duration/tail/origin/consistency/handler/identity/offset fields | `src/vip_fvs/source_snapshot.py:679-684`, body `:707-721`, `as_evidence` `:73-90` | MEASURED |
| 4 | V1 bind | `duration_consistency == "MISMATCH"` source | **Succeeds identically to #3** — the label is never read (`duration_ts`/`duration_consistency` are absent from the V1 fact reads at `:679-684`; contrast V2 `:793-794`). No V1 refusal code exists for this state. The only indirect trace is that `tail_duration_ticks` participates in the decode-delta VFR classification | `src/vip_fvs/source_snapshot.py:679-705`; indirect path `:699-700` | MEASURED (outcome); DERIVED (conditional VFR side-effect) |
| 5 | V1 bind | Nonzero `presentation_origin_ticks` | `EDIT_LIST_ORIGIN_NOT_APPLIED` | `src/vip_fvs/source_snapshot.py:695-696` | MEASURED |
| 6 | V2 bind | `MISMATCH` source with a *truthful* label | Recomputes expected label, accepts, and **seals** `duration_ts`, `duration_consistency="MISMATCH"`, `tail_duration_ticks`, `presentation_origin_ticks`, `stream_handler`, `stream_identity_derivation`, `composition_offsets` into a 20-key body (+ digest = 21) | `src/vip_fvs/source_snapshot.py:815-819`, body `:837-858`, `as_evidence` `:127-151` | MEASURED |
| 7 | V2 bind | Label contradicts the measured recompute | `SNAPSHOT_TEMPORAL_FACTS_INVALID` — only a **lying label** is refused; a genuine MISMATCH passes | `src/vip_fvs/source_snapshot.py:815-819` | MEASURED |
| 8 | V2 bind | Nonzero elst origin | `EDIT_LIST_ORIGIN_NOT_APPLIED` (same policy as V1) | `src/vip_fvs/source_snapshot.py:825-826` | MEASURED |
| 9 | V2 bind | B-frame composition: `sorted(dts + composition_offsets) != pts` | `SNAPSHOT_TEMPORAL_FACTS_INVALID` | `src/vip_fvs/source_snapshot.py:820-824` | MEASURED |
| 10 | V1 verify (`verify_temporal_authority` → `_verify_temporal_evidence_v1`) | Valid V1 evidence produced from a MISMATCH source | Round-trips: field-set/type gates, then re-runs `bind_temporal_authority`, which re-measures and (again) never reads the label | `src/vip_fvs/source_snapshot.py:915-940` (rebind `:935-940`), dispatch `:900-910`, equality `:911-912` | MEASURED (code path); DERIVED (success) |
| 11 | V2 verify (`_verify_temporal_evidence_v2`) | Valid V2 evidence carrying `MISMATCH` | Round-trips: the rebind at `:972-977` re-measures the same bytes, recomputes the same `MISMATCH`, and the canonical `as_evidence()` equality at `:911-912` holds. No refusal token for MISMATCH exists anywhere in the module | `src/vip_fvs/source_snapshot.py:942-977`, `:911-912`; grep of `MATCH`/`MISMATCH` in module shows only `:180`, `:817`, `:703/:705/:833/:835`, plus digest/stream binding-mismatch errors | MEASURED |
| 12 | Version-confusion guard | V1 key set supplied under `schema_version: 2`, or V2 key set under `1` | Rejected structurally (`SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` / `FIELDS_INVALID`), not on duration grounds | `src/vip_fvs/source_snapshot.py:900-910`, `:894-899` | MEASURED |
| 13 | Refinement byte authority | Nonzero origin in a re-measured container/artifact | Blocked `EDIT_LIST_ORIGIN_NOT_APPLIED` | `src/gate3/refinement.py:116-119` | MEASURED |
| 14 | Refinement tail request | Tail endpoint requested with `measurement_artifact_path`/dict but **no** live `container_path` | `TAIL_REQUIRES_MEASURED_CONTAINER` — the gate tests only the `container_path` argument, so the persisted-artifact authority route cannot produce a tail | `src/gate3/refinement.py:531-534` | MEASURED |
| 15 | Refinement tail state | Facts lack `nb_frames` or `duration_ts` | `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS` | `src/gate3/refinement.py:125-126` | MEASURED |
| 16 | Refinement tail state | `nb_frames != len(pts)` or `duration_ts <= last_pts` (tail_end raises) | `TAIL_FACTS_INCONSISTENT` (+ `detail` = exception text) | `src/gate3/refinement.py:127-130`; raises at `src/gate3/temporal.py:42`, `:45` | MEASURED |
| 17 | Refinement tail state | `duration_consistency == "MISMATCH"` | `tail_end` returns `TailEnd(None, True, "UNCERTAIN", False, None)`; refinement blocks `TAIL_NOT_BINDING_ELIGIBLE` (with `extent_state`) **before** any end comparison, so `TAIL_RECOMPUTED_END_DIFFERS` can never fire on a MISMATCH | `src/gate3/temporal.py:43-44`; `src/gate3/refinement.py:131-132` (ordering before `:133-134`) | MEASURED |
| 18 | Refinement tail state | `MATCH` facts but requested end != recomputed `duration_ts` | `TAIL_RECOMPUTED_END_DIFFERS` (`requested`, `recomputed`) — source_pts only; source_frame passes `compare_end=None` | `src/gate3/refinement.py:133-134`, `:561-563` | MEASURED |
| 19 | Refinement tail production (success) | `MATCH`, `end == duration_ts`, enumerated table consistent | Record with `end_is_stream_tail: True`, `end_ticks = duration_ts`, `extent_state = "DERIVED_NOT_OBSERVED"`, `tail_measurement_ref`, and an uncertainty item carrying `container_facts` including `duration_consistency: "MATCH"`; second uncertainty item marks `last_frame_extent` `UNCERTAIN` ("unobservable at a stream tail: no next presentation PTS") | `src/gate3/refinement.py:561-563`, `:623-634`; constants `:37-46` | MEASURED |
| 20 | Refinement binding re-check | Hand-crafted / rewritten tail record | `is_structurally_eligible` requires `_tail_evidence_ok` (evidence digest match **and** `container_facts.duration_consistency == "MATCH"` **and** derivation containing `duration_ts`), and `is_binding_eligible` re-measures bytes and requires `facts["duration_consistency"] == "MATCH"` | `src/gate3/refinement.py:291-305`, `:322`, `:446-449`, `:461-472` | MEASURED |
| 21 | Gate-3 receipt | Persisted container measurement with `duration_consistency != "MATCH"` | Error `DURATION_CONSISTENCY_NOT_MATCH` added to the receipt error list; gate list includes that error, so the receipt is not claimable | `src/gate3/receipt.py:24`, `:300`, `:336-337`, `:348` | MEASURED |
| 22 | Gate-3 re-derivation/verifier (`verify.py`) | Record asserts `end_is_stream_tail`, measurement is MISMATCH | `tail_end` → non-binding → `derived_tail = None` → `tail_match = False` → not `ok` → agreement `DISAGREE` | `src/gate3/verify.py:55-59`, `:119-123`, `:186` | MEASURED (expressions); DERIVED (verdict) |
| 23 | Gate-3 re-derivation/verifier | Tail interval with MATCH measurement | `tail_match` requires recomputed end == asserted end; any mismatch degrades to `DISAGREE` | `src/gate3/verify.py:56-59` | MEASURED |
| 24 | FVS preview verification | Plan interval whose `end` has **no strictly following** measured PTS (terminal interval, including a valid MATCH `duration_ts` tail starting at the last enumerated PTS) | Unconditional `STREAM_TAIL_NOT_SUPPORTED`, regardless of any duration facts or `end_is_stream_tail` flag | `src/vip_fvs/real_preview_verifier.py:392-400` | MEASURED |
| 25 | FVS preview verification | Tail interval starting **before** the last measured PTS (end = `duration_ts` tick, not an enumerated PTS) | Refused earlier as `PTS_NOT_MEASURED`, because the requested end is compared to the next enumerated PTS rather than to duration | `src/vip_fvs/real_preview_verifier.py:389-395` | MEASURED (code); DERIVED (reachability) |
| 26 | FVS source probe | Any source | Runs ffprobe `-show_streams -show_format` but returns only `(stream_index, time_base)`; discards `format.duration`, per-stream durations, nb_frames and every other field | `src/vip_fvs/real_preview_verifier.py:147-163`, `:382-388` | MEASURED |
| 27 | FVS source evidence | Sealed source-probe artifact | Reads only PTS ticks plus `source_bytes_sha256`, `stream_index`, `media_timescale` for cross-checks; even if duration fields were present in the payload, no code reads them on this path | `src/vip_fvs/real_preview_verifier.py:95-144`, `:372-378` | MEASURED |
| 28 | FVS verifier input | `refinement` mapping from the plan | The verifier receives the whole plan refinement (`ref = {**full_ref, ...}`), which can carry `end_is_stream_tail` / tail uncertainty, but the verifier never references that key; grep of `end_is_stream_tail|binding_eligible` in `real_preview_verifier.py` and `local_preview.py` returns **nothing** | `src/vip_fvs/real_plan.py:316-323`; grep at base (empty) | MEASURED |
| 29 | Tail synthesis alternative | Caller supplies `last_delta_ticks` + `rate_regime="uniform"` | `tail_end` synthesizes `last_pts + last_delta_ticks` and marks it `DERIVED_NOT_OBSERVED`, `binding_eligible=True`, with no container facts, no consistency check, no positivity/end-order check; caller-asserted `rate_regime` is the only gate | `src/gate3/temporal.py:47-49` | MEASURED |
| 30 | Tail synthesis reachability | Any in-repo caller | **No caller passes `last_delta_ticks`/`rate_regime`.** Only two call sites exist: `refinement.py:128` and `verify.py:57`, both `container_facts=` only; no test calls `tail_end` directly | grep at base; `src/gate3/refinement.py:128`, `src/gate3/verify.py:57` | MEASURED |

---

## 2. V1 vs V2 fact custody (item 1 / item 2)

### V1 `bind_temporal_authority` (`src/vip_fvs/source_snapshot.py:640-740`)

- **Read**: `pts_ticks`, `dts_ticks`, `media_timescale`, `stream_count`, `tail_duration_ticks`, `presentation_origin_ticks` (`:679-684`); also digest, stream index and source byte count externally (`:663-678`).
- **Validated**: exact ints/positives including `tail` int > 0 and `origin` exact int (`:685-694`); origin == 0 (`:695-696`); strictly increasing DTS (`:697-698`); declared VFR vs decode-delta classification (`:699-703`); declared reordering vs `pts != dts` (`:701`, `:704-705`); digest/stream identity (`:675-678`).
- **Dropped from evidence**: `duration_ts`, `duration_consistency`, `tail_duration_ticks`, `presentation_origin_ticks`, `stream_handler`, `stream_identity_derivation`, `composition_offsets`, `nb_frames`, `media_time_offset`, `has_b_frames`, `pts_equals_dts`, `derivation`, `source_bytes_sha256` — the 14-key body at `:707-721` is source identity + timebase + PTS/DTS + two declarations only.
- **Effective consequence of `MISMATCH`**: none by label. A MISMATCH source binds and its evidence verifies. The only way the disagreement can affect V1 is *indirect and conditional*: `tail_duration_ticks` is appended as the last decode duration at `:699`, so if the bad tail is what makes the final duration differ, `observed_vfr` (`:700`) can flip to `True` and a `declared_vfr=False` snapshot is refused as `SNAPSHOT_VFR_DECLARATION_MISMATCH` (`:702-703`). If the container's mdhd duration is the wrong side of the disagreement (tail consistent with PTS deltas), V1 sees nothing at all. (MEASURED lines; DERIVED conditionality.)

### V2 `bind_temporal_authority_v2` (`src/vip_fvs/source_snapshot.py:742-882`) — validation order

1. `self.verify(snapshot)` (`:764`), declaration-type gate (`:765-770`).
2. Parse bytes via `parse_iso_bmff_timing_bytes` (`:771-782`); digest (`:783-784`), stream (`:785-786`).
3. Read facts (`:787-797`): pts, dts, timescale, stream_count, tail, origin, **duration**, **consistency**, handler, identity, offsets.
4. Validate types/domains (`:798-814`); duration int ≥ 0; consistency ∈ `("MATCH","MISMATCH")`; handler == `"vide"`; identity non-empty str; offsets length == len(dts).
5. **Recompute** (`:815-819`): `expected_consistency = "MATCH" if duration == pts[-1] + tail else "MISMATCH"`; if supplied consistency != expected → `SNAPSHOT_TEMPORAL_FACTS_INVALID`.
6. Composition consistency (`:820-824`), origin refusal (`:825-826`), DTS strictness (`:827-828`).
7. VFR classification from **presentation** deltas (`:829-835`), declaration gates.
8. Seal 20-key body incl. all seven additional facts (`:837-858`), `evidence_sha256` (`:859`).
- **Confirmed: sealed, not refused.** The docstring states the policy split verbatim: "The duration/presentation disagreement is sealed as a measured fact; deciding it is the separately authorized A-12 policy and is not implemented here." (`:750-762`, quote at `:760-762`). No comparison rejects `MISMATCH`; only an inconsistent *label* is refused at `:818-819`.

---

## 3. Why a MISMATCH can never be refused at temporal verification (item 3)

Proof from measured code:

1. `verify_temporal_authority` dispatches on `schema_version` **before** any version-specific field gates (`src/vip_fvs/source_snapshot.py:894-910`), so V2's richer body cannot be validated by V1 rules or vice versa.
2. `_verify_temporal_evidence_v1` (`:915-940`) checks field set, types and declaration booleans, then calls `self.bind_temporal_authority(...)` (`:935-940`). That function never reads `duration_ts` or `duration_consistency` (fact reads `:679-684`), so there is nothing in V1's verification path that could compare them.
3. `_verify_temporal_evidence_v2` (`:942-977`) checks set/types incl. `duration_ts` int and `duration_consistency` str (`:952-969`), then calls `self.bind_temporal_authority_v2(...)` (`:972-977`). The rebind re-measures the same bytes from the same snapshot: it recomputes the same expected label (`:817`), the supplied label equals it (otherwise `:818-819` would already have refused at bind time), and it re-seals the same value.
4. The final canonical equality gate (`:911-912`) compares the canonical `as_evidence()` with the supplied mapping; since the rebind deterministically reproduces the same 21-key body, equality holds.
5. Grep of the module shows no `!= "MATCH"`-style refusal and no `DURATION_*` error token; `_DURATION_CONSISTENCY_STATES` (`:180`) is used only as a domain gate, and `"MATCH"`/`"MISMATCH"` literals appear only at `:180`, `:817`, and the declaration-mismatch errors (`:703`, `:705`, `:833`, `:835`) which are unrelated to duration.

**Corollary (DERIVED):** refusal of a MISMATCH can only be implemented *downstream* of the evidence, and today that is exactly what happens (refinement tail binding, receipt claimability, Gate-3 verifier agreement) — not in temporal evidence custody.

---

## 4. Tail predicates and refusal codes in `src/gate3/refinement.py` (item 4)

Entry points: `refine()` (`:496-636`), `recompute_tail()` (`:139-150`), and binding predicates `is_structurally_eligible()` (`:307-330`) / `is_binding_eligible()` (`:461-472`).

`_tail_state(table, facts, *, compare_end)` (`:122-137`):

| Order | Predicate | Code | Citation |
|---|---|---|---|
| 1 | `nb_frames is None or duration_ts is None` | `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS` | `:125-126` |
| 2 | `tail_end(...)` raises `ValueError` | `TAIL_FACTS_INCONSISTENT` (+ `detail`) | `:127-130` |
| 3 | `not computed.binding_eligible` (MISMATCH → `UNCERTAIN`) | `TAIL_NOT_BINDING_ELIGIBLE` (+ `extent_state`) | `:131-132` |
| 4 | `compare_end is not None and computed.end_ticks != compare_end` | `TAIL_RECOMPUTED_END_DIFFERS` (+ requested/recomputed) | `:133-134` |
| — | success | dict with `derivation`, `extent_state`, `measured_source_digest`, `tail_end_ticks`, `container_facts` | `:135-137` |

`TAIL_REQUIRES_MEASURED_CONTAINER` fires **before** byte authority resolution: `if end_tail and not container_path: return {"blocked":"TAIL_REQUIRES_MEASURED_CONTAINER"}` (`:531-534`). Consequence (MEASURED): a tail refinement cannot be produced from `measurement_artifact_path`/measurement-dict authority even though `_resolve_byte_authority` supports it (`:56-120`); the live container path is mandatory.

Additional tail gates outside `_tail_state`:
- Structural: `_tail_evidence_ok` (`:291-305`) requires `method.derivation == TAIL_DERIVATION`, `extent_state` in `("DERIVED_NOT_OBSERVED",)`, a non-empty `tail_measurement_ref`, and an uncertainty item whose `measured_source_digest` equals the record's `source_content_digest`, whose `container_facts["duration_consistency"] == "MATCH"`, and whose derivation contains `"duration_ts"`; enforced from `is_structurally_eligible` at `:322`.
- Binding: `_byte_authority_covers` requires `facts["duration_consistency"] == "MATCH"` for `end_is_stream_tail` (`:446-449`), then `source_frame` end == `len(pts)` or `source_pts` end == `facts["duration_ts"]` (`:455-458`). `_binding_covers` requires a tail end to be non-enumerated only when `end_is_stream_tail` is set (`:256-258`), and source_frame tail end == retained (`:259-266`).
- Production success writes `end_ticks = duration_ts` plus the two uncertainty items (`:561-563`, `:623-634`).
- No other `TAIL_*` refusal code exists in `src/` (grep), and none of the five codes is referenced by any test today.

---

## 5. `tail_end` reachability and public-API hazard (item 5)

Call sites (repo-wide grep, `*.py`, `.venv` excluded):

| Caller | Call | Facts supplied |
|---|---|---|
| `src/gate3/refinement.py:128` (inside `_tail_state`) | `tail_end(table, container_facts=container_facts)` | only the three container keys |
| `src/gate3/verify.py:57` | `tail_end(t, container_facts=facts)` with `facts = {k: m.get(k) for k in ("nb_frames","duration_ts","duration_consistency")}` (`:56`) | only the three container keys |
| tests | none call `tail_end`; the only textual reference is `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:324` (`assert detail["tail_end_ticks"] == 50`, a refinement-produced value) | — |

Therefore the `last_delta_ticks` route (`src/gate3/temporal.py:47-49`) is **not reachable** from the refinement tail path or the Gate-3 verifier tail path, and is not exercised by tests.

**Public-API hazard (DERIVED from measured code).** `tail_end` is a public module function with no underscore prefix and is importable as `from gate3.temporal import tail_end`. Its alternative route:
- requires only a caller-asserted `rate_regime == "uniform"` string (`:48`) — there is no measured VFR/regime evidence argument and no cross-check against container facts;
- synthesizes `last + last_delta_ticks` with no positivity, monotonicity, or `duration_ts` upper-bound check (`:49`);
- returns `extent_state="DERIVED_NOT_OBSERVED"` and **`binding_eligible=True`**, i.e. the same flag that `_tail_state` treats as authorization to mint a tail record (`refinement.py:131`), while bypassing every `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS` and MISMATCH predicate.
Today no in-repo caller exploits it, so it is a latent hazard rather than an observed defect: any future wiring that passes `last_delta_ticks` would let a caller mint a binding-eligible stream-tail end without container duration custody. Also note `gate3.temporal` is not re-exported through `src/gate3/__init__.py` (grep: no `tail_end`), so exposure is at module import level, not package surface.

---

## 6. Consumer inventory (item 6)

Question asked: does **any product consumer today** read `duration_ts`, `tail_duration_ticks`, `duration_consistency`, `presentation_origin_ticks`, or `stream_identity_derivation` **from V2 evidence**?

**Answer: no.** The V2 evidence mapping (20 keys + `evidence_sha256`, `src/vip_fvs/source_snapshot.py:837-859`) is read only by `verify_temporal_authority`/`_verify_temporal_evidence_v2` (the same class, `:942-977`) and by tests. No `src/` module outside `source_snapshot.py` imports or inspects the V2 body; grep finds no `_V2_EVIDENCE_FIELDS`/`duration_consistency` reader outside `source_snapshot.py` except modules that read the **container measurement dict** or their own facts. `verify_temporal_authority` itself has **zero** call sites in `src/` outside its definition (`:884`) — all call sites are tests. `snapshot.as_evidence()` used by `coordinator.py:166`/`:630` is the 11-key `VerifiedSourceSnapshot` identity, not temporal evidence.

All references at this base, separated:

### 6.1 `duration_ts`

- `src/`: `src/gate0/media_experiment.py:589,606,616,915,917,927` (separate ffprobe experiment path); `src/gate0/media/probe.py:49,93,174`; `src/vip_fvs/local_preview.py:772,971,972,974` (output/media probe duration); `src/vip_fvs/real_preview_verifier.py:399,467` (399 is the terminal-interval comment; 467 is the **output** probe's duration); `src/vip_fvs/source_snapshot.py:118,142,169,793,851,874,962` (V2 dataclass/evidence/verify only); `src/gate3/temporal.py:40,41,45,46`; `src/gate3/discriminating.py:18` (naive-25 comparator target, comment states nominal arithmetic never supplies a source-frame binding); `src/gate3/refinement.py:37,53,125,303,458`; `src/gate3/container.py:16,190,245,260,273`; `src/gate3/receipt.py:24`; `src/gate3/verify.py:56`.
- `tests/` (63 hits): `tests/gate0/media/test_authorized_local_d1_declaration.py:535,541,554,559,566-569`; `tests/vip_fvs/unit/test_local_preview.py:117`; `tests/vip_fvs/unit/test_real_source_probe.py:46`; `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:45`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:11,65,194,279,286,317-320,540,555,556`; `tests/vip_fvs/unit/test_real_source_temporal_authority.py:731`; `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py:100,101,103,144,157,169,181,195`; `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:356,370`; `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:139`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:54,598,613,620,621,627,629,639-642,658,661,671,674,676,682,694,698,704,723,729,732,770`; `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py:361`; `tests/vip_fvs/integration/test_real_preview_cli.py:129`; `tests/vip_fvs/integration/test_exact_interval_generated_media.py:43`; `tests/vip_fvs/integration/test_preview_fixture_cli.py:134`.

### 6.2 `tail_duration_ticks`

- `src/`: `src/vip_fvs/source_snapshot.py:120,144,171,683,791,853,876,964`; `src/vip_fvs/synthetic_recipe.py:91`; `src/gate3/container.py:197,248,261`; `src/gate3/fixturegen.py:79,80,81,82,83,89,90,91,99`; `src/gate3/temporal.py:40`; `src/gate3/refinement.py:53`.
- `tests/` (26 hits): `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:60`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:11,65,196,280,325-328,541`; `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py:90,98,100,106,143,157,168,181,195`; `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:357`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:56,494,628,665,725,729`; plus fixtures `tests/vip_fvs/fixtures/cfr_4s_shape.json:20` and `vfr_nonuniform.json:20` (the only non-Python references outside docs, along with `fixtures/README.md:12`).

### 6.3 `duration_consistency`

- `src/`: `src/vip_fvs/source_snapshot.py:119,143,170,794,852,875,963`; `src/gate3/temporal.py:43`; `src/gate3/refinement.py:54,302,449`; `src/gate3/container.py:17,190,245,260,274`; `src/gate3/receipt.py:24,300`; `src/gate3/verify.py:56`.
- `tests/` (26 hits): `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:44`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:11,65,195,281,287,321-324,557`; `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py:145,170`; `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:28,348,358,369,380,394,430`; `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:139`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:55,727,731`; `tests/gate3/test_fvs_synthetic.py:25,35`.

### 6.4 `presentation_origin_ticks`

- `src/`: `src/vip_fvs/source_snapshot.py:121,145,172,684,792,854,877,965`; `src/gate3/refinement.py:116,119`; `src/gate3/container.py:198,282`.
- `tests/` (14 hits): `tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py:109,157,185,199`; `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:50`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:12,66,197,232,261,329,330`; `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:429`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:57`.

### 6.5 `stream_identity_derivation`

- `src/`: `src/vip_fvs/source_snapshot.py:123,147,174,796,856,879,967`; `src/vip_fvs/refinement_adapter.py:196,209`; `src/gate3/container.py:200`.
- `tests/` (13 hits): `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:58`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:12,66,199,334,335,336`; `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:59,623`; `tests/gate3/test_stream_namespace_safety.py:108,126,140,157`.

**Counting (MEASURED grep):** five fields, 101 `src/` references vs 142 test references. The `src/` references split into: (a) V2 evidence custody inside `source_snapshot.py` (23), (b) container measurement production/validation (`container.py`, 17), (c) Gate-3 tail/evidence consumers of the **container dict** (`temporal.py`, `refinement.py`, `receipt.py`, `verify.py`, `discriminating.py`, 17), (d) unrelated Gate-0 / FVS output-probe paths (~26), (e) fixtures/probe helpers. Only group (a) touches V2 evidence, and its only non-test reader is the class's own verifier.

---

## 7. Where the capability is missing (item 7)

Layer-by-layer verdict:

1. **Producer — PRESENT in Gate-3, ABSENT in FVS.** `gate3.container.parse_iso_bmff_timing_bytes` measures exact tick facts (`:155-201`), and `bind_temporal_authority_v2` seals them (`source_snapshot.py:837-859`). The FVS path never obtains an exact container duration: its source probe returns only `(index, time_base)` and drops `format.duration`/stream durations (`real_preview_verifier.py:147-163`), and its sealed evidence payload is PTS-oriented (`:95-144`; `real_source_service.py:308-328` states packets/top-level `pts_ticks` are never endpoint authority). `refinement_adapter.py:160-229` does re-measure bytes through the Gate-3 parser at plan-production time, so a tail refinement can exist — but that measurement is not carried into the preview verifier.
2. **Plumbing — ABSENT.** V2 evidence has zero product consumers (§6). At the FVS seam the plan refinement mapping does flow to the verifier (`real_plan.py:316-323` spreads the full record, so `end_is_stream_tail`, `extent_state`, `tail_measurement_ref` are present in the mapping), yet `verify_preview` never reads them (grep empty); it re-infers terminality from the absence of a following PTS (`:389-400`). No container facts (`nb_frames`/`duration_ts`/`duration_consistency`) are passed to the verifier at all.
3. **Policy — ABSENT/chosen-closed.** Three explicit refusals encode today's policy: FVS `STREAM_TAIL_NOT_SUPPORTED` (`real_preview_verifier.py:396-400`), Gate-3 refinement `TAIL_NOT_BINDING_ELIGIBLE` on MISMATCH (`refinement.py:131-132`) and `_byte_authority_covers` MATCH requirement (`:446-449`), and receipt `DURATION_CONSISTENCY_NOT_MATCH` (`receipt.py:300`). V1 bind's silence (`source_snapshot.py:679-684`, body `:707-721`) is a *contract* gap, not a runtime refusal.

**Single boundary that drops the facts.** On the v1 temporal-evidence path the boundary is `src/vip_fvs/source_snapshot.py:679-684` (facts never read) plus the 14-key evidence construction at `:707-721` (facts could not be represented if read) and `as_evidence` at `:73-90`; V2 is the counter-example that adds the seven keys (`:168-176`, `:837-858`, `:127-151`). On the **product** path the boundary is `src/vip_fvs/real_preview_verifier.py:147-163` (probe discards duration) with the policy gate at `:392-400`; no duration fact ever crosses the FVS seam.

**Correction to the packet's suspected lines (MEASURED at this base).** The ranges `source_snapshot.py ~:587-594` vs `~:608-620` are inside `SourceSnapshotStore.verify()` (`:585-638`, snapshot-byte/manifest/permission integrity) and are **not** temporal-evidence body construction. The actual v1 evidence body is `:707-721`; the V2 body is `:837-858`; the `as_evidence` projections are `:73-90` and `:127-151`. The packet's substantive claim ("V1 drops, V2 carries") is confirmed; only the line numbers have drifted.

**Precise seam statement (DERIVED).** A `MATCH` tail refinement *can* be produced and bound by `gate3.refinement.refine` (row 19/20) and can satisfy the plan's `is_binding_eligible` gate (`real_plan.py:268-269`), but FVS preview verification cannot accept the resulting terminal interval (row 24/25). So the missing capability is not "no tail producer"; it is "**no accepted tail verifier on the product path**": end-to-end tail acceptance fails at the preview consumer, not at measurement or binding.

---

## 8. VFR vs CFR differences (item 8)

| Aspect | CFR source | VFR (and/or reordered) source | Citation | Class |
|---|---|---|---|---|
| V1 VFR basis | decode deltas + tail | same — decode deltas + tail | `source_snapshot.py:699-700` | MEASURED |
| V2 VFR basis | presentation deltas | presentation deltas (may differ from decode if `pts != dts`) | `source_snapshot.py:829-835` | MEASURED |
| V1 vs V2 classification agreement | usually identical | can diverge: a reordered source can have uniform decode deltas but non-uniform presentation deltas, so V1 and V2 can disagree on `observed_vfr` for the same bytes/declarations | `:699-700` vs `:829-835` | DERIVED |
| `duration_consistency` formula | `duration_ts == presentation[-1] + deltas[-1]` | same formula, but `deltas[-1]` is the **decode-order** last sample's delta; for reordered sources the sample holding max presentation PTS may not be the last decode sample, so a spurious MISMATCH is more likely | `container.py:173-190` (`:187`) | DERIVED (from measured formula) |
| Tail-binding gate | `MATCH` required | identical `MATCH` requirement — no VFR-specific predicate exists in the tail gates | `refinement.py:302`, `:449`; `temporal.py:43-44` | MEASURED |
| Tail eligibility vs uniformity | eligible when `duration_ts == last_pts + tail` (BMFF sample-sum identity, independent of uniformity) | same; eligibility does not require uniform deltas | `container.py:190`; `temporal.py:40-46` | MEASURED |
| `last_delta_ticks` route | would be structurally admissible (`uniform` regime) | explicitly refused (`rate_regime != "uniform"` → ValueError) | `temporal.py:47-49` | MEASURED |
| Reorder evidence | not required | binding requires DTS evidence (`_dts_evidence_ok`, applied to both domains) | `refinement.py:271-289`, `:329` | MEASURED |
| FVS tail refusal | unconditional | unconditional — FVS does not classify VFR at all on this path | `real_preview_verifier.py:392-400` | MEASURED |

No code path converts nominal FPS to frames; the only rate-based arithmetic is `last_delta_ticks` synthesis (`temporal.py:49`), which is unreachable today (row 30).

---

## 9. What this means for policy choice (layers that would change; no approval recommendation)

**Option A — strict refusal at bind.** Only `src/vip_fvs/source_snapshot.py` changes: V1 must begin reading `duration_ts`/`duration_consistency` and refuse `MISMATCH` (after `:684`), and V2 must convert its deliberate seal (`:815-819`, docstring `:760-762`) into a refusal token. Verifiers would then need corresponding refusal handling, and every V1/V2 evidence fixture/test that expects a successful MISMATCH round-trip changes. No `container.py` change: the measurement already distinguishes MATCH/MISMATCH. Downstream refinement/receipt/verify refusals (rows 17/20/21/22) stay as defence in depth.

**Option B — bounded acceptance with predicates.** Layers: (1) *plumbing* — carry the Gate-3 tail fact bundle (or the V2 evidence/`tail_measurement_ref`) into the FVS preview input: either add `duration_ts`/`duration_consistency`/`tail_duration_ticks`/`end_is_stream_tail` to the plan refinement → verifier contract (`real_plan.py:316-323`, `real_preview_verifier.py:340-400`), or have the verifier resolve the container itself; (2) *producer* — either extend the FVS source probe to capture an exact tick duration (must stay source-native; ffprobe `format.duration` is seconds and would need timescale conversion, which is itself a policy decision) or require a Gate-3 measurement-artifact reference; (3) *policy* — replace the unconditional `:396-400` refusal with a predicate chain: verify `duration_consistency == "MATCH"`, recompute the tail end with `gate3.temporal.tail_end(container_facts=...)`, require it to equal the requested end, and require the interval start to be an enumerated PTS. Layers touched: `source_snapshot` (only if evidence must be carried), `real_plan`/plan schema, `real_preview_verifier`, and the tail caveat in `refinement.py:531-534` if persisted-artifact authority must also produce tails. `container.py`/`temporal.py` need no change; note the `last_delta_ticks` route must be left unreachable (or gated) rather than used.

**Option C — deferred/unsupported tail.** No code change: today's behaviour is already this policy. What changes is documentation/contracts only — record `STREAM_TAIL_NOT_SUPPORTED` (`real_preview_verifier.py:400`), the refinement `TAIL_*` codes (`refinement.py:125-134`, `:534`), the receipt `DURATION_CONSISTENCY_NOT_MATCH` (`receipt.py:300`), and the V2 seal-not-decide stance (`source_snapshot.py:750-762`) as the current boundary, and record that V1 evidence cannot represent duration facts at all (`:707-721`).

Cross-cutting for all options: `src/gate3/temporal.py:37-50` and `src/gate3/container.py:155-201` are the only places a tail end can be derived, and both are already frozen; `_tail_state` is the single Gate-3 tail policy point (`refinement.py:122-137`).

---

## 10. Limits of this lane

- NOT_OBSERVED: no media probe, no ffprobe run, no pytest run, no Git history/blame analysis in this lane; therefore no statement about test pass/fail, runtime behaviour, or historical intent is made.
- Freeze/provenance constraints (`src/gate3/AGENTS.md`: T1–T11 frozen; no evidence upgrades; source media immutable) were treated as read-only context.
- No `src/`, `tests/`, or other docs were modified; this memo is the only write.
