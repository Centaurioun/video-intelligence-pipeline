# Lane G-A — GREEN remediation: FR-01/FR-02 byte authority, DTS re-derivation, ordinal bounds, type-aware identity

- **Lane:** G-A (GREEN writer lane, selected-candidate remediation generation 2)
- **Branch:** `gen2/G-A`
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/writers/G-A`
- **Base SHA:** `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (verified clean: `git rev-parse HEAD` == base, `git status --short` empty)
- **Remediation commit SHA (carries `refinement.py`, `container.py`, both owned gen2 test modules and this memo):** `3ddfe243a8a793ca95c2e40ce88d2f7d6e2fdf1d`
- **Head SHA:** the lane head is the backfilled form of the same commit — identical tree except this
  header line (a commit cannot contain its own hash). `git rev-parse HEAD` at handoff is reported in
  the lane handoff message to the root; verify with `git log -1 --format=%H gen2/G-A`.
- **Changed paths:** `src/gate3/refinement.py`, `src/gate3/container.py`,
  `tests/gate3/test_gen2_r1_source_temporal_authority.py`,
  `tests/gate3/test_gen2_r8_stream_index_type_authority.py`,
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/G-A.md`
- **Verdict:** `GREEN_PARTIAL` — every defect in the G-A assignment is closed; **2 of 61** gen2 assertions remain RED because they exercise a file outside this lane's write ownership (`src/gate3/evidence.py`, lane G-C).

## 0. BASE-STATE DEPARTURE (reported to root; action likely required)

The two RED acceptance modules were **not present at the assigned base SHA**. They were authored on
sibling lanes that branched from the same base:

| Module | Authoring branch | Commit |
| --- | --- | --- |
| `tests/gate3/test_gen2_r1_source_temporal_authority.py` | `gen2/R1-source-temporal` | `7c19165` |
| `tests/gate3/test_gen2_r8_stream_index_type_authority.py` | `gen2/R8-schema-conformance` | `071104c` |

They were imported into this worktree as **untracked** working-tree files
(`git show <branch>:<path> > <path>`) and left byte-identical to the authoring branches. Identity was
confirmed against the failure counts stated in the lane brief **before any production edit**:

| Module | Brief states | Observed at base | Match |
| --- | --- | --- | --- |
| R1 | Ran 18 / failures 15 | Ran 18 / failures 15 | yes |
| R8 | Ran 43 / failures 31 | Ran 43 / failures 31 | yes |
| combined | — | Ran 61 / failures 46 | yes |

The root must decide whether the final gen2 base carries these modules via this commit or via a
separate R1/R8 integration; the production diff applies cleanly either way. No test assertion,
fixture or helper was modified — the files are verbatim other-lane artifacts.

## 1. TDD evidence

### 1.1 Intended RED observed on the unfixed base (before any production edit)

Command:

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r1_source_temporal_authority tests.gate3.test_gen2_r8_stream_index_type_authority -v
```

Verbatim tail of that output:

```
----------------------------------------------------------------------
Ran 61 tests in 0.028s

FAILED (failures=46)
```

Per-module on the same base:

```
tests.gate3.test_gen2_r1_source_temporal_authority: Ran 18 tests ... FAILED (failures=15)
tests.gate3.test_gen2_r8_stream_index_type_authority: Ran 43 tests ... FAILED (failures=31)
```

Representative RED assertions (verbatim `FAIL:` headers):

```
FAIL: test_alias_digest_with_contradicting_declared_measurement_cannot_bind (...ArtifactByteResolutionT...)
FAIL: test_fabricated_artifact_cannot_authorize_tail_recomputation (...ArtifactByteResolutionT...)
FAIL: test_fabricated_artifact_with_nonempty_but_wrong_file_list_cannot_bind (...ArtifactByteResolutionT...)
FAIL: test_fabricated_persisted_artifact_digest_naming_no_bytes_cannot_bind (...ArtifactByteResolutionT...)
FAIL: test_masked_dts_evidence_flag_cannot_bind_against_reordered_bytes (...DtsRederivationT...)
FAIL: test_masked_reorder_facts_cannot_bind_against_reordered_bytes (...DtsRederivationT...)
```

Baseline full suite at the same base (before any production edit):

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 547 tests in 2.755s
FAILED (failures=46, skipped=1)
```

All 46 failures were the two gen2 modules; **0** non-gen2 (pre-existing) failures at base. This is the
regression baseline used in §4.

### 1.2 Observed GREEN

Command (identical to 1.1):

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r1_source_temporal_authority tests.gate3.test_gen2_r8_stream_index_type_authority
```

Observed:

```
Ran 61 tests in 0.015s

FAILED (failures=2)
```

- R1 module: **18/18 pass** (was 18 with 15 failures).
- R8 module: **41/43 pass** (was 43 with 31 failures).
- The 2 residual failures are §5 (cross-lane).

### 1.3 Full suite after the change

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 547 tests in 2.666s
FAILED (failures=2, skipped=1)
```

547 ran before and after; pre-existing failures **46 → 0** (the 46 were the gen2 RED modules);
the only remaining 2 failures are the cross-lane `evidence.py` seam (§5).

## 2. Per-defect changes (exact file:line before → after)

### BLOCKER-1 (FR-01) — persisted measurement artifact creates authority without resolving bytes

**Root-reproduced defect.** `refine(..., measurement_artifact_path=<JSON declaring digest "b"*64 with
no file hashing to it>)` produced `is_structurally_eligible=True`, `is_binding_eligible=True`,
`derivation="persisted_measurement_artifact"`; `recompute_tail(..., measurement_artifact=<same>)`
authorized tail end 130. The inline `measurement_artifact=<dict>` form was already refused via
`BINDING_ENTRY_NAMES_NO_PERSISTED_ARTIFACT_PATH` (the literal original claim is REFUTED; not chased).

**`src/gate3/container.py`**

- `:16-25` (new) declared the byte-source field vocabulary (`BYTE_SOURCE_PATH_FIELDS`,
  `BYTE_SOURCE_LIST_FIELDS`) and `_exact_int`; `:33-59` (new) added `_resolved_byte_source_path`,
  which opens and **re-hashes** every declared candidate (no directory search, no digest trust).
- `:183` `def verified_measurement_artifact(artifact):` →
  `def verified_measurement_artifact(artifact,*,require_resolved_bytes=False):`
- `:242-257` (new) when `require_resolved_bytes` is true: resolve the declared digest to a real file
  whose bytes hash to it, re-measure those bytes with `parse_iso_bmff_timing(..., selected_stream_index=si)`,
  and require the declared `pts_ticks`/`media_timescale`/`nb_frames`/`duration_ts`/
  `duration_consistency`/`stream_count` to **equal** the re-measurement. Failure modes are named:
  `MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED`,
  `MEASUREMENT_ARTIFACT_NAMED_BYTES_UNMEASURABLE:<exc>`,
  `MEASUREMENT_ARTIFACT_FACTS_DO_NOT_MATCH_NAMED_BYTES`.
- `:259-263` (new) carry the re-measured `has_b_frames`/`pts_equals_dts`/`dts_ticks`/
  `composition_offsets`/`presentation_origin_ticks` into the returned facts, so the downstream T8
  predicate re-derives from the named bytes (BLOCKER-2).

**`src/gate3/refinement.py`**

- `:76` `verified_measurement_artifact(artifact)` → `...(artifact,require_resolved_bytes=True)`
- `:80` same for the inline artifact branch (so `recompute_tail`'s fabricated-artifact path fails closed).
- `:285` `_remeasured_facts` persisted-artifact branch → `require_resolved_bytes=True` (this is the
  authoritative-predicate consumer; the record-level attack is closed here).

**Anti-forgery rule honoured.** Naming a byte source is not sufficient: `_resolved_byte_source_path`
reads the file and compares a **computed** SHA-256, and the facts are then recompute-verified against a
fresh measurement of those bytes. A self-asserted digest string, or a
`files_hashing_to_declared_digest` listing that is false, resolves to nothing and fails closed
(observed: `MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED`).

**Honest path preserved.** `verified_measurement_artifact` keeps its shape-only default because
`tests/gate3/test_gen2_r8_stream_index_type_authority.py:546` pins that a path-less canonical artifact
still validates; the FR-01 authority switch is requested explicitly by all three binding consumers.
`container_path` byte-derivation is untouched.

**Producer compatibility.** `gate3.receipt.measurement_record` and `scripts/make-gate3-receipt.py` were
**not modified** (forbidden). They are not consumers of `verified_measurement_artifact` (verified by
grep: the only callers are `refinement.py:76,80,285`), so the receipt path is unaffected. Neither
producer emits `tail_duration_ticks`, which the validator already handles.

### BLOCKER-2 (FR-02 / frozen T8) — reorder/DTS requirement trusted from the record

- `refinement.py:191-211` `_dts_evidence_ok`: trigger changed from
  `entry.get("dts_evidence_required") is True` to the **re-derived**
  `dts_evidence_required(has_b_frames=entry[...], pts_equals_dts=entry[...])` at `:204`; absent or
  ill-typed reorder facts now fail closed instead of defaulting to "not required"; `dts_ticks` must be
  exact integers.
- `refinement.py:314-327` `_byte_authority_covers`: the DTS branch is now driven by the **measured**
  bytes — `has_b_frames`/`pts_equals_dts` are taken from the re-measured `facts` (`:317-318`), the
  record's `dts_evidence_required=False` masking is refused (`:322`), the entry's declared reorder facts
  must equal the measured ones (`:323-324`), and a `source_frame` record must carry the measured DTS
  enumeration (`:325-327`). `dts_ticks`, when present, must be exact integers (`:320-321`).

### BLOCKER-3 (FR-02 / frozen T2) — `source_frame` endpoints unbounded

- `refinement.py:156-189` `_binding_covers`: endpoints are now required to be exact integers in
  every domain (`:174-175`); `source_pts` keeps enumeration membership; **`source_frame` is newly
  bounded at `:180-188`** — `retained = len(enumerated)` and `0 <= start < end <= retained`, with
  `end_is_stream_tail` semantics preserved (`end == retained` when the tail flag is set, plus the
  existing measured-`duration_ts` recomputation at `:328-332`). The authoritative predicate now
  re-derives the bound `refine()` applies at production time, so a post-`refine()` rewrite cannot
  escape it. No nominal-FPS inference is used anywhere; the source-native retained enumeration governs.

### MAJOR-B (FR-02 / FR-10) — type-aware integer stream/index identity

Every enumerated authoritative admission in the two owned files is now type-aware, using the in-repo
pattern `isinstance(v,int) and not isinstance(v,bool)` (helper `_exact_int`, `refinement.py:46-48`,
`container.py:28-30`); `gate3/ordinal.py` and `gate3/pts.py` remain the normative style references.

| Site (before) | After |
| --- | --- |
| `refinement.py:83-85` `recompute_tail` stream_index (no guard at all) | `:96` named `STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER`, after the mismatch check so cross-stream coercions keep `STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES` |
| `:147` `measured_stream_index != stream_index` | `:163-166` both sides exact-int guarded |
| `:152` `nb_frames != len(enumerated)` | `:172` exact-int + equality |
| `:154-155` `source_pts` endpoints | `:174-179` exact-int precondition |
| `:95-97` `time_base.den` | `:108-112` exact-int both sides |
| `:98-100` `presentation_origin_ticks` (`int(... or 0)`) | `:113-116` exact-int, no coercion |
| `:250-252` facts/entry stream identity | `:297-302` exact-int both sides |
| `:256` entry `media_timescale` | `:305-307` exact-int + equality |
| `:258` `time_base.den` | `:309-312` exact-int `num`/`den` + equality |
| `:260` `dts_ticks` | `:320-321` exact-int elements |
| `:265` tail `duration_ts` vs `end_ticks` | `:328-332`, `end_ticks` exact-int via `_binding_covers` |
| `:285`/`:302-304` `refine()` requested start/end | `:386-392` named `REQUESTED_ENDPOINTS_NOT_EXACT_INTEGERS` |
| `:296-300` float ordinal crashed with `TypeError: slice indices must be integers` | `:386-392` fails closed **before** any comparison/slice; never raises `TypeError` |
| `:317`/`:334` `refinement_id` inputs | `:363-364`/`:438` canonical exact-int spelling |
| `container.py:162` `nb_frames` in `verified_measurement_artifact` (the one unguarded integer field) | `container.py:217` `MEASUREMENT_ARTIFACT_NB_FRAMES_NOT_AN_EXACT_INTEGER` |

The `refine()` endpoint refusal returns the FR-15 a3 **named non-binding record** shape (new
`_non_binding_record`, `refinement.py:350-369`, also now reused by the FR-01 refusal at `:415-422`)
rather than a bare blocked dict, so a downstream verifier can still identify the subject and reach
`DISAGREE` instead of raising — and so `tests/gate3/test_gen2_r8_stream_index_type_authority.py:574`
can read `refinement_id` off the refused record. The bare `blocked` key is preserved.

`schema_subset.py` was **not** touched (it is already type-aware for `"type":"integer"`); the unsound
side was the producer.

### BLOCKER-4 — content-addressed `refinement_id`

Preimage **before** (both sites):

```
f"{attempt_id}:{source_revision_id}:{stream_index}:{start}:{end}:{time_domain}"
```

Preimage **after** (`refinement.py:438` success path uses the resolved digest; the refusal path at
`:363-364` uses the declared digest, which is all that is available before byte resolution):

```
f"{attempt_id}:{source_revision_id}:{stream_index}:{start}:{end}:{time_domain}:{facts['source_bytes_sha256']}"
```

Because the endpoint guard makes the spelling canonical, `(0,50)`/`(0.0,50)` can no longer mint two
identities (the float spelling is refused outright). Verified safe: no frozen test pins a literal
`ref_<hex>` value (grep over `tests/ src/ scripts/` finds only hand-authored fixture ids `ref_1`,
`ref_contra`, `ref_absent`, `ref_r8`, none derived from `refinement_id`).

## 3. Anti-over-rejection evidence

Named controls from the lane brief all pass (91 tests across the referenced modules, `OK`):

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_fx02_authoritative_binding \
  tests.gate3.test_fr01_source_authority tests.gate3.test_fr02_presentation_ordinal \
  tests.gate3.test_fx01_absent_typed_fields tests.gate3.test_refinement \
  tests.gate3.test_container_timing tests.gate3.test_evidence \
  tests.gate3.test_fr11_plan_chain tests.gate3.test_fx08_ingress_boolean_identity
Ran 91 tests in 0.258s
OK
```

including `test_fx02_authoritative_binding.py:218` (honest byte-bound record stays authoritative and
pinnable), `test_fr01_source_authority.py:171` (honest byte-derived derivation can bind),
`test_fr02_presentation_ordinal.py:433/:448/:460` (honest CFR binding, duplicate-PTS retention,
single non-negative `elst` origin), and `test_fx01_absent_typed_fields.py:222` (honest bound chain
claimable).

Direct synthetic end-to-end probe (all synthetic in-repo fixtures, no network/provider/model/archive):

```
PASS  honest container_path source_pts binds
PASS  honest container_path source_frame binds
PASS  honest persisted artifact naming real bytes binds
PASS  honest recompute_tail over named bytes
PASS  honest DTS evidence over reorder bytes binds
PASS  forged digest + real byte ref REFUSED :: MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED
PASS  recompute_tail forged artifact REFUSED :: MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED
PASS  masked dts_evidence_required REFUSED
PASS  source_frame end ordinal 10**9 REFUSED
PASS  float endpoints (0.0, 63) fail closed, no TypeError :: REQUESTED_ENDPOINTS_NOT_EXACT_INTEGERS
PASS  float endpoints (0, 63.0) fail closed, no TypeError :: REQUESTED_ENDPOINTS_NOT_EXACT_INTEGERS
PASS  same interval over DIFFERENT bytes -> different refinement_id   (ref_46a675447f48d336 vs ref_2f0ce5ccc72683db)
PASS  same bytes+interval -> stable refinement_id
```

`recompute_tail` coercion controls: the permanent `TestCoercionNeverAuthorizesADifferentStream` guards
in the R8 module pass unchanged, because the stream type guard is deliberately ordered **after** the
`facts["stream_index"] != stream_index` mismatch check.

R-11 ordering constraints (all three verified by direct probe):

```
R-11 may_consume(MEASURED/source_pts): False
R-11 non_source blocked: UNSUPPORTED_BINDING_DOMAIN
R-11 tail kwarg raises TypeError: OK
```

`refine()`'s `time_domain not in BINDING_DOMAINS` guard remains the first statement (`:377`) and is
independent of / earlier than the byte-binding gate. No parameter or keyword named `tail` was
introduced.

## 4. Pre-existing tests broken by this change

**None.** The full suite ran 547 tests both before and after. At base all 46 failures were the two
gen2 RED modules (0 non-gen2 failures); after the change the only 2 failures are the cross-lane
`evidence.py` seam (§5). Therefore the (a)/(b) list is empty — there is no pre-existing test to
adjudicate. `tests/gate3/test_refinement.py::test_non_source` and `::test_old_tail_channels_absent`
still pass, as do `test_fx02_authoritative_binding`, `test_fr01_source_authority`,
`test_fr02_presentation_ordinal`, `test_fx01_absent_typed_fields`, `test_evidence`,
`test_container_timing` and `test_fr11_plan_chain`.

## 5. CROSS-LANE BLOCKER — 2 residual R8 failures outside G-A ownership

`tests/gate3/test_gen2_r8_stream_index_type_authority.py` `TestVerifierStreamIdentitySeamIsTypeAware`
exercises **`src/gate3/evidence.py::_stream_binding_ok` (line 52)**, which belongs to lane G-C
(`evidence.py`/`qc.py`) and is **not** in G-A's exclusive write paths. G-A did not touch it.

- `:621 test_evidence_stream_binding_refuses_a_float_stream_index`
- `:630 test_evidence_stream_binding_refuses_a_boolean_stream_index`

Observed failure (verbatim):

```
AssertionError: True is not false : evidence._stream_binding_ok (evidence.py:52) admitted a float
stream identity, so may_consume_for_pass could consume a record whose stream identity is not an
exact integer
```

Cause: `o.get("measured_stream_index") != r.get("stream_index")` is a bare `!=`, so `0.0 != 0` /
`False != 0` compare equal and the function returns `True`. Required (G-C scope): reject unless both
sides satisfy `isinstance(v,int) and not isinstance(v,bool)`, matching `container.py:93-94`,
`ordinal.py:14`, and now `refinement.py:46-48`. **Disposition: NOT_CLOSED in G-A; routed to G-C.**

## 6. Risk review against the frozen temporal guarantees (T1–T11)

- **T1 half-open interval/tail rule** — unchanged; the tail end is still recomputed from measured
  `duration_ts` (`refinement.py:328-332`) and `_binding_covers` only *adds* the ordinal-space bound.
- **T2 `source_frame` = 0-based retained presentation order, duplicates retained** — strengthened:
  `_binding_covers` now re-derives `0 <= start < end <= len(retained)` and requires
  `end == retained` when `end_is_stream_tail` is set. No dedupe was introduced; the retained
  enumeration still comes from the byte measurement (`entries["pts_ticks"] == facts["pts_ticks"]`).
- **T3 first PTS >= start / > end** — untouched (no change to `pts.py` or the `source_pts` boundary logic).
- **T4 exact rational arithmetic** — untouched; no float arithmetic added anywhere. The change removes
  float *admission*, never introduces it.
- **T5 duration = end − start; last-frame extent separate** — untouched.
- **T6 typed precision-token domains** — untouched.
- **T7 measured-span-primary VFR classification** — untouched (`classify_vfr` call unchanged).
- **T8 DTS evidence with B-frames or PTS != DTS** — strengthened to the frozen rule: the requirement is
  now re-derived from measured bytes via `gate3.ordinal.dts_evidence_required`, and self-declared
  masking is refused. Scope of *mandatory presence* remains `source_frame` (as at base); for both
  domains the declared reorder facts must now match the measured bytes and `dts_ticks` must be exact
  integers.
- **T9 no refinement across PTS discontinuity** — untouched.
- **T10 sampled round-trip exactness** — untouched (`mapping.py` not in scope).
- **T11 exact-rational integer timeline ticks** — strengthened by the type-aware endpoint guard.
- **source-native-PTS primacy / no seconds × nominal FPS** — untouched; the new `source_frame` bound
  uses only the byte-measured retained enumeration count. No nominal-FPS inference was added.
- **duplicates retained** — untouched; `enumerated` is compared as a sequence, never as a set.
- **no refinement across discontinuity** — untouched.
- **tail rules** — the FR-03 tail path (`_tail_state`, `TAIL_DERIVATION`, `uncertainty`) is unchanged.

## 7. NOT_CLOSED / NOT_OBSERVED

1. **`source_frame` stream-tail ordinal (`end == retained`) is not binding-eligible — PRE-EXISTING,
   not introduced, not in this lane's defect set.** Reproduced on **both** the base SHA (via
   `git stash` of the two production files) and after the change:

   ```
   BASE honest source_frame tail (0,8): structural= True binding= False
   AFTER honest source_frame tail (0,8): structural= True binding= False
   end_ticks=8 end_is_stream_tail=True ; remeasured duration_ts=100
   ```

   Cause: `refinement.py:328-332` compares the measured `facts["duration_ts"]` (a **PTS tick**, 100) with
   `record["end_ticks"]` (an **ordinal**, 8) — a cross-domain comparison. No test in either gen2 module
   or the pre-existing suite requires this record to bind (R1's
   `test_source_frame_tail_record_with_tick_end_cannot_bind` is documented ALREADY_SATISFIED and expects
   refusal). G-A did **not** change it: doing so would be an unmandated semantic change to the T1/T5
   tail rule with no test authority behind it. **Reported for root adjudication.**
2. **`evidence.py::_stream_binding_ok` type-awareness** — §5, cross-lane, NOT_CLOSED in G-A.
3. **`effective child model/reasoning identity` — NOT_OBSERVED.** The G-A lane could not verify from
   inside this session which model/reasoning effort was effectively used for its own execution (no
   reliable runtime/config surface exposed to the child). Repository policy AGENTS.md §21 requires
   VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`; this child is `deepseek-flash`-backed per its harness
   identity, so the policy requirement is **NOT_OBSERVED/NOT_SATISFIED** and is escalated to the root.
   No per-call `model`/`reasoning_effort` override surface was available to this session.
4. **Real archive / provider / model / network / production export** — NOT_OBSERVED (and not attempted);
   all fixtures are synthetic in-repo ISO-BMFF built by `gate3.fixturegen` under `/tmp` scratch dirs.
5. **Whether the root integrates the two RED modules from this commit or from R1/R8 separately** —
   NOT_OBSERVED; see §0.

## 8. Exact commands

```bash
# base verification
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/writers/G-A
git rev-parse HEAD            # 6a38c5522ccac6c385bbcd567aa08633c4d94f26
git status --short            # (clean)

# import the assigned RED modules (owned paths), identity-checked against the brief's counts
git show gen2/R1-source-temporal:tests/gate3/test_gen2_r1_source_temporal_authority.py \
  > tests/gate3/test_gen2_r1_source_temporal_authority.py
git show gen2/R8-schema-conformance:tests/gate3/test_gen2_r8_stream_index_type_authority.py \
  > tests/gate3/test_gen2_r8_stream_index_type_authority.py

# RED (before production edits) -> Ran 61 / failures=46
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r1_source_temporal_authority \
  tests.gate3.test_gen2_r8_stream_index_type_authority -v

# GREEN -> Ran 61 / failures=2 (both cross-lane, see section 5)
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r1_source_temporal_authority \
  tests.gate3.test_gen2_r8_stream_index_type_authority -v

# full suite -> Ran 547 / failures=2 / skipped=1 (0 pre-existing failures)
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```

Durable evidence files used while producing this memo (ephemeral, not committed):
`/tmp/ga_base_red.txt`, `/tmp/ga_base_full.txt`, `/tmp/ga_green1.txt`, `/tmp/ga_green2.txt`,
`/tmp/ga_full_after.txt`.
