# Lane W2-fr010203-temporal

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `W2-fr010203-temporal` |
| Kind | GREEN — FR-01 + FR-02 + FR-03 (one coherent temporal-authority change) |
| Base SHA | `f6b4df2638273bcf10140551573fd90b5110b0b9` (RED freeze) |
| Branch | `green/W2-fr010203-temporal` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W2-fr010203-temporal` |
| Code commit (owned production/fixture paths) | `f2f53dca99e71c48612dc5d559ea5f7ad22adb62` (implementation) + the R-13 frozen-record commit (lane tip; SHA in the chat handoff) |
| Head SHA after this memo commit | the memo commit on top of `f2f53dc` (resolve with `git rev-parse HEAD`; this file cannot contain its own SHA) |
| Mode | GREEN production + fixture recipes + catalog; one permitted RED-module clarification; no delegation; no network. |

## 2. Scope and question answered

I implemented one coherent temporal-authority change satisfying the three integrated RED
modules: FR-01 named-byte-bound C2 source authority in `refine()`, FR-02 presentation-order
`source_frame` / explicit selected video stream / reorder safety (including `ctts`, `elst`,
multi-track, duplicate-PTS and T8 reachability), and FR-03 tail uncertainty/derivation state.
I did **not** edit any root-reserved pre-existing test module, `schemas/gate3/**`,
`src/gate3/verify.py`, `scripts/**`, or any other lane's memo. The only test-module edit is the
single root-permitted FR-02 `RED-2` clarification (§6.1). I added the fixture recipes and
catalog entries my packet assigned and did not touch real/protected media, the network, or any
provider/model surface.

## 3. Authority read

Read at base `f6b4df2638273bcf10140551573fd90b5110b0b9` (verbatim quotes below are from that SHA):

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (§2, §5, §6).
2. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2 (T1–T11), §3, §4 FR-01/02/03, §6, §8.
3. The three RED modules and their companion memos `lanes/R01-fr01-source-authority.md`,
   `lanes/R02-fr02-presentation-ordinal.md`, `lanes/R03-fr03-tail-state.md`.
4. `root/R-02-cross-fr-rulings.md` (R-02.c caller ownership + serialization, R-02.f.2),
   `root/R-07-fr03-tail-schema-and-a3-clarifications.md` (R-07.b/R-07.c/R-07.d),
   `root/R-03-fr10-sequencing-correction.md` (R-03.1/R-03.2).
5. `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` T1, T2, T3, T5, T7, T8, T9.
6. Root steering message delivering `R-11-fr01-root-reserved-edits.md` (R-11.a guard ordering,
   R-11.b pre-approved edit set). R-11 was committed after my base SHA and is not present as a
   file in this worktree; I honoured its three binding paragraphs as relayed by the root.

Binding acceptance sentences, VERBATIM:

> **FR-01 Required result:** binding-eligible C2 source coordinates/digest/stream derive from named bytes or a verified persisted measurement artifact. Caller-provided tables alone cannot create authority.
> **FR-01 Acceptance:** forged table/digest/stream against named bytes cannot bind; honest derivation can.
> **FR-02 Required result:** source-PTS and source-frame are separate; source-frame is retained presentation ordinal; selected video stream is explicit; unsupported `ctts`, edit-list origin mapping, or ambiguous timing tracks fail closed unless deterministic support is implemented.
> **FR-02 Acceptance:** duplicate PTS retain distinct ordinals; decode order cannot masquerade as source-frame; unsupported timing cannot become binding.
> **FR-03 Required result:** explicit tail marker, measured derivation, uncertainty/assertion state and measurement references remain distinct from last-frame extent.
> **FR-03 Acceptance:** tail records cannot silently upgrade to binding exactness without admissible measured end-boundary evidence.

Frozen invariants in scope (§2): `T2 source_frame = 0-based retained presentation-order ordinal,
duplicates retained`; `T5 duration=end-start, last-frame extent separate`; `T8 DTS evidence with
B-frames or PTS!=DTS`. §8: "Every behavior-changing repair begins with an authority-derived failing
test." / "Tests must not be weakened merely to make Candidate A pass."

R-02.c: FR-01 owns `refine()` **and** the caller updates its contract change requires, but
pre-existing `tests/gate3/test_*.py` modules are root-reserved, so the lane "raises each required
caller change to the root with the exact intended edit". R-07.b: `uncertainty` and
`validation_results` are already declared; `method` is `additionalProperties: false` and may not
gain keys; `extent_state`, `last_frame_extent`, `tail_measurement_ref` are W14's additive optional
properties. R-07.c: no new FR-01/FR-02 schema field. R-07.d: neither FR adds/removes/renames a
schema property or a `required` key. R-11.a: keep the domain guard reachable and earlier than — or
independent of — the byte-binding gate.

## 4. Observed facts

All commands from `<worktree>` with `PYTHONPATH=src`. Python 3.14.7, darwin/arm64.

**F1 — RED re-run before any edit (TDD gate).** Reproduced the RED wave exactly:

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr01_source_authority   -> Ran 6 tests  FAILED (failures=5)
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr02_presentation_ordinal -> Ran 13 tests FAILED (failures=12)
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr03_tail_state         -> Ran 8 tests  FAILED (failures=5)
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'   -> Ran 317 tests FAILED (failures=191, errors=4, skipped=1)
```

**F2 — `refine()` read no container bytes on the non-tail path** (`refinement.py:36-63` at base):
`container_path` appeared only inside the tail branch, and `source_content_digest`/`stream_index`
were written straight from caller arguments with an unconditional `evidence_class: MEASURED`.
`is_binding_eligible` (`refinement.py:65-69`) and `may_consume_for_binding` (`evidence.py:18`)
consulted only self-declared fields.

**F3 — `ctts` was never parsed** (`grep -rn "ctts" src/gate3` = 0 hits at base);
`parse_iso_bmff_timing` built `pts_ticks` from cumulative `stts` deltas, i.e. decode order.
`ordinal.dts_evidence_required` had no caller (`grep` definition only).

**F4 — `ordinal_of` collapsed duplicates** (`pts.py:21-22`, `bisect_left` single index), and
`source_frame` records emitted caller tick values (`refinement.py:57`).

**F5 — unsupported `elst`/multi-track shapes were silently accepted** (`container.py:31-34,50`):
`entry_count<1 -> 0`, `entry_count>1 -> first segment only`, `media_time<0` propagated;
ambiguity resolved to `timing[0]` with `stream_identity_derivation:"first_timing_bearing_trak_in_moov_order"`;
`hdlr` never inspected.

**F6 — FR-03 evidence was computed then dropped.** `tail_end` returned
`extent_state='DERIVED_NOT_OBSERVED'` and `recompute_tail` returned it, but `refine()` discarded
the detail; the emitted record had no `extent_state`, no `uncertainty`, no measurement reference
and no `last_frame_extent`, and `is_binding_eligible` accepted a tail whose only evidence was the
constant derivation string.

**F7 — post-change focused results (exact commands above, unchanged):**

```
tests.gate3.test_fr01_source_authority    -> Ran 6 tests   OK
tests.gate3.test_fr02_presentation_ordinal-> Ran 13 tests  OK
tests.gate3.test_fr03_tail_state          -> Ran 8 tests   OK
```

**F8 — full suite after change:**
`PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
→ `Ran 317 tests` / `FAILED (failures=146, errors=40, skipped=1)` on the first run (before the
authoritative runner had ever written evidence in this worktree); on the final run, after
`bash scripts/run-gate3-suite.sh` wrote `docs/gate3/evidence/lease-evidence.json`, the previously
skipped `test_suite_budget.test_persisted_evidence_if_present` executes and passes, so the final
summary is `FAILED (failures=146, errors=40)`. Per-module states are in §6.4.

**F9 — `bash scripts/run-gate3-suite.sh`** → exit `1`; `modules_executed=53`,
`modules_expected=53`, `complete_suite_wall_clock_seconds=2.938`,
`resource_failure=null`, 16 failure entries (module-level list in §6.5). None of
`test_fr01_source_authority`, `test_fr02_presentation_ordinal`, `test_fr03_tail_state` is in it.

**F10 — static certification gate:**

```
PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
  --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check scope,blob,schemas
[scope] PASS / [blob] PASS ... blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b / [schemas] PASS / OVERALL: PASS (exit 0)
```

**F12 — R-13 frozen-record tolerance (root integration finding).** FR-11 plans deep-freeze
pinned records (`plan.py:_freeze` -> `MappingProxyType`/`tuple`) and FR-11 itself calls
`is_binding_eligible(dict(ref))`. Concrete `dict`/`list` checks in my predicates returned the wrong
answer on a frozen record. After replacing them with `Mapping`/`(list, tuple)` (§6.2), a probe that
copies W4's actual `_freeze` and constructs W4's actual `EditPlanRevision` (`git show
green/W4-fr11-plan-chain:src/gate3/plan.py`) gives:

```
plain  non-tail source_pts: True    frozen non-tail source_pts: True   may_consume(frozen): True
plain  tail: True                   frozen tail: True
plain  source_frame: True           frozen source_frame: True
frozen evidence-free record (must be False): False
W4 EditPlanRevision constructed on a byte-bound refinement: P 47ecfef24246 (pinned record type mappingproxy)
frozen plan record binding-eligible: True
```

**F13 — W2+W4 integration tree.** My working tree plus W4's `plan.py`/`prerevision.py` (the only
two files in `git diff f6b4df26 green/W4-fr11-plan-chain`) run from a throwaway `/tmp` copy:

```
test_fr01_source_authority OK   test_fr02_presentation_ordinal OK   test_fr03_tail_state OK
test_editorial OK   test_prerevision OK
test_fr11_plan_chain  FAILED (errors=10)
test_plan             FAILED (errors=2)
test_schemas          FAILED (errors=1)
test_m3_end_to_end    FAILED (errors=1)
test_fr10_appendix_a_conformance FAILED (failures=33, errors=1)
```

Every one of those errors is `plan.py:42 ValueError: not a binding-eligible gate3 refinement` from a
**hand-crafted, non-byte-bound refinement fixture** — not from frozen types. Direct evidence:
`is_binding_eligible({"refinement_id":"r","produced_by_gate3_refinement_attempt":True,
"evidence_class":"MEASURED","time_domain":"source_pts","method":{"retained_enumeration":True},
"end_is_stream_tail":False})` is `False` on a **plain dict**. When I simulated byte-bound
`binding_ref()`/`REF` fixtures in the `/tmp` copy only, `test_fr11_plan_chain` and `test_plan`
both became `OK` — so the frozen fix is sufficient once those fixtures derive from named bytes.

**F14 — post-R-13 focused results in my own worktree:** `test_fr01/02/03` `OK`; `test_schemas`,
`test_plan`, `test_editorial`, `test_prerevision` `OK`; `test_refinement` (1 failure),
`test_verify` (3 errors), `test_receipt` (1 error), `test_m3_end_to_end` (1 error) — all four are
the pending R-11.b root edits. Full suite unchanged: `Ran 317 tests` /
`FAILED (failures=146, errors=40)`.

**F15 — fixture/parser probes** (throwaway, `/tmp` only): `ctts_reorder_signed` measures
`pts_ticks=(0,120,40,80)`, `presentation_pts_ticks=(0,40,80,120)`, `dts_ticks=(0,40,80,120)`,
`duration_consistency=MATCH`; `duplicate_pts_retained` measures `(0,5,5,10)`; the multi-video
recipe refuses with an `ambiguous …selected stream selector` reason; the audio-then-video recipe
measures `stream_index=1` with `stream_handler='vide'`; the three `elst` recipes refuse with
`unsupported edit list (elst)` reasons.

## 5. Analysis

OBSERVED vs INFER, per requirement:

1. **FR-01 / OBSERVED (F2, F7).** Binding eligibility and consumption now require a
   `C2_named_byte_binding` evidence item recorded only by `refine()` after it either re-measured
   `container_path` inside the module or validated a canonical persisted measurement artifact
   (`container.verified_measurement_artifact`). All five forged cases fail closed; the honest
   control still binds.
2. **FR-01 / INFER.** The artifact branch cannot be byte-verified without bytes; it is bound by
   the artifact's declared digest plus canonical-record validation. Residual risk recorded in §9.
3. **FR-02 ctts / OBSERVED (F15).** Signed version-1 offsets are parsed; `pts_ticks` is now the
   per-sample composition PTS (never the `stts` decode sum); `dts_ticks`, `composition_offsets`,
   `has_b_frames`, `pts_equals_dts` and `presentation_pts_ticks` are exposed. Unsupported forms
   (bad version, table not covering the samples, negative presentation PTS) refuse with a reason
   naming `ctts`.
4. **FR-02 elst / OBSERVED.** Refuse exactly `entry_count<1`, `entry_count>1`, `media_time<0`; a
   single non-negative `media_time` stays measurable and keeps reporting
   `media_time_offset`/`presentation_origin_ticks`. A non-zero origin is **explicitly refused**
   for binding (`EDIT_LIST_ORIGIN_NOT_APPLIED`), never ignored while binding. Blanket `edts`
   refusal (Candidate-B's posture) was not adopted, so `test_container_timing.py::T.test_origin`
   is untouched and still green.
5. **FR-02 selected stream / OBSERVED.** `parse_iso_bmff_timing(path, selected_stream_index=None)`
   selects a `vide` timing trak; more than one video timing trak without a selector refuses as
   ambiguous; `stream_index` is the `trak` ordinal and `stream_count` is the total `trak` count;
   `stream_identity_derivation` is `sole_timing_bearing_video_trak` or
   `explicitly_selected_trak_ordinal` (the old positional string is gone).
6. **FR-02 ordinals / OBSERVED.** `source_frame` `start_ticks`/`end_ticks` are 0-based retained
   presentation ordinals over a half-open ordinal interval; `end == retained count` is the only
   ordinal tail. `PtsTable.ordinals_of`/`is_ambiguous` were added and `ordinal_of` now raises for
   an ambiguous tick unless an `occurrence` is named, so duplicate PTS cannot silently collapse.
7. **FR-02 T8 / OBSERVED.** `refine()` calls `dts_evidence_required(...)` for every
   `source_frame` record and records a `T8_dts_reorder_evidence` item with the DTS/offset
   evidence; `is_binding_eligible` refuses a `source_frame` record whose binding evidence
   declares `dts_evidence_required: True` with no `dts_ticks`. The predicate is no longer dead code.
8. **FR-03 / OBSERVED (F7).** Tail records carry `extent_state`, a `tail_measurement_ref`, a
   distinct `last_frame_extent` (`null` at the tail) with an explicit `UNCERTAIN` uncertainty
   item, and `is_binding_eligible` requires the digests/derivation/container-facts reference, so
   the evidence-free crafted tail is refused.
9. **INFER (design choice).** When neither bytes nor a verified artifact are supplied, `refine()`
   returns a **blocked** record rather than a non-blocked `MEASURED` record with no measurement.
   A non-blocking alternative would avoid the collateral in §6.3 but would emit a `MEASURED`
   refinement derived from nothing and leave a path for an unmeasured record to reach
   `may_consume_for_pass` through a verifier attestation. Fail-closed is the contract posture.
10. **INFER.** The three new FR-03 top-level fields are not yet in `schemas/gate3/refinement.json`
    (W14's additive work per R-07.b), so a schema-conformance assertion over an emitted tail
    refinement record must wait for W14. The only such assertion today
    (`test_fr10_appendix_a_conformance.test_representative_RUNTIME_records_conform_to_their_schemas`)
    already errors at the FR-11 `PreRevisionRecord` signature defect before reaching the
    refinement record, so no currently-passing test newly fails for this reason (§6.4).
11. **R-13 / OBSERVED (F12).** The predicates are now `Mapping`/`Sequence`-tolerant, so FR-11's
    deep-frozen plan records are evaluated correctly; a frozen *evidence-free* record is still
    refused. Both directions are proved against W4's actual `_freeze` and `EditPlanRevision`.
12. **R-13 follow-on / OBSERVED (F13).** Once frozen tolerance is fixed, the residual integration
    errors in `test_fr11_plan_chain`, `test_plan` and `test_schemas` come from hand-crafted
    refinement fixtures (`binding_ref()`, `REF`, and the inline `ref` in
    `test_schemas.test_runtime_projections`) that carry no byte-derivation evidence at all, so
    FR-01's authority rule refuses them on a plain dict too. Updating those fixtures to derive from
    named bytes makes `test_fr11_plan_chain` and `test_plan` `OK` in the `/tmp` integration tree
    (F13). I did not relax the predicate to admit an unmeasured record: that is the exact pre-fix
    hole FR-01 exists to close, and FR-03 R5 already requires refusing an evidence-free record.

## 6. Deliverable detail

### 6.1 The one permitted RED-module edit — FR-02 `RED-2`

`tests/gate3/test_fr02_presentation_ordinal.py`, `test_source_frame_coordinates_are_retained_ordinals_not_pts_ticks`.
Before:

```
            self.assertIn(
                span, {(0, 3), (0, 4)},
                msg=("the retained-ordinal span for frames 0..3 over 4 retained frames must be (0,3) "
                     f"[last-frame ordinal] or (0,4) [half-open]; got {span!r}"),
            )
```

After (strictly more specific; half-open ordinal space is root-ruled):

```
            self.assertEqual(
                span, (0, 3),
                msg=("half-open ordinal space: the retained-ordinal interval (0,3) over 4 retained frames "
                     "covers ordinals {0,1,2} and must be reported as (0,3), never as (0,4) or a tick span; "
                     f"got {span!r} from " + json.dumps(r, sort_keys=True, default=str)),
            )
            self.assertFalse(
                r.get("end_is_stream_tail"),
                msg=("an ordinal interval whose end ordinal is below the retained-frame count is not a stream "
                     "tail and must not be tail-resolved: " + json.dumps(r, sort_keys=True, default=str)),
            )
```

The `(0,4)` alternative was removed (now pinned to `(0,3)`), and the non-tail requirement is
asserted explicitly. No other RED byte was changed.

### 6.2 Change made (owned production paths)

- `src/gate3/refinement.py` — `refine()` resolves byte authority first (`_resolve_byte_authority`:
  `container_path` re-measured in-module, else `verified_measurement_artifact`, else a blocked
  record), requires the caller table's ticks to be the measured enumeration (a `source_frame`
  basis must cover all retained frames), threads an explicit `selected_stream_index`, splits
  `source_frame` ordinals from `source_pts` ticks, refuses a non-zero edit-list origin, records the
  `C2_named_byte_binding` + `T8_dts_reorder_evidence` evidence, emits the FR-03 tail fields, and
  enforces all of it in `is_binding_eligible`. `recompute_tail` keeps its name and gains the
  artifact selector. R-13: every predicate that inspects a record or a record field uses
  `collections.abc.Mapping` / `(list, tuple)`, never concrete `dict`/`list`, so FR-11's
  `MappingProxyType`/`tuple`-frozen plan records evaluate correctly (the input-side
  `tool_identity` check and `container.verified_measurement_artifact` were made tolerant too).
- `src/gate3/container.py` — signed `ctts` parsing (both the synthetic one-offset-per-sample and
  the ISO run-pair layout), `dts_ticks`/`composition_offsets`/`has_b_frames`/`pts_equals_dts`/
  `presentation_pts_ticks`, `duration_consistency` from the last presentation PTS, strict `elst`
  validation, explicit video-stream selection with handler inspection and a deterministic
  ambiguity refusal, consistent `stream_index`/`stream_count`, and
  `verified_measurement_artifact()`.
- `src/gate3/pts.py` — `ordinals_of`, `is_ambiguous`, occurrence-aware `ordinal_of`.
- `src/gate3/ordinal.py` — bounded `ordinal_to_tick`, `ordinals_of`, `is_retained_ordinal`,
  `basis()`; `dts_evidence_required` unchanged.
- `src/gate3/evidence.py` — **only** `may_consume_for_binding`, now the same named-byte-bound
  authority predicate. `is_verifier_produced`, the frozen provenance tuples, `attestation_covers`
  and `may_consume_for_pass` are untouched.
- `src/gate3/fixturegen.py` + `tests/gate3/fixtures/catalog.json` — additive recipes
  `ctts_reorder_signed`, `duplicate_pts_retained`, `multitrack_video_ambiguous`,
  `audio_then_video`, `elst_empty`, `elst_multi_segment`, `elst_negative_origin` plus catalog
  entries. Existing recipes, `generate_fixture`'s return shape (no `pts_ticks` key) and
  `cfr_4s_shape` bytes are unchanged.

### 6.3 RED before/after

| Module | Before (base `f6b4df2`) | After (`f2f53dc`) |
| --- | --- | --- |
| FR-01 | `Ran 6`, `FAILED (failures=5)` | `OK` |
| FR-02 | `Ran 13`, `FAILED (failures=12)` | `OK` |
| FR-03 | `Ran 8`, `FAILED (failures=5)` | `OK` |

### 6.4 Full suite

Before: `Ran 317 tests`, `FAILED (failures=191, errors=4, skipped=1)`.
After: `Ran 317 tests`, `FAILED (failures=146, errors=40)` — on the first post-change run the
summary read `skipped=1`; once the runner had written `docs/gate3/evidence/lease-evidence.json`,
`test_suite_budget.test_persisted_evidence_if_present` stops skipping and passes (F8).

All failures/errors after the change are in other FRs' RED modules plus the five root-reserved
caller modules listed in §6.6. Module states that changed:

| Module | Before | After |
| --- | --- | --- |
| `test_fr01_source_authority` | 5 failures | OK |
| `test_fr02_presentation_ordinal` | 12 failures | OK |
| `test_fr03_tail_state` | 5 failures | OK |
| `test_fr06_verifier_attestation` | 10 failures | 11 failures |
| `test_fr07_receipt_claimability` | 7 failures | 10 errors |
| `test_fr09_resource_recovery` | 12 failures | 6 failures, 7 errors |
| `test_fr14_technical_qc_coverage` | 11 failures | 1 failure, 10 errors |
| `test_fr15_full_chain` | 11 failures | 9 failures, 4 errors |
| `test_m3_end_to_end` | OK | 1 error |
| `test_receipt` | OK | 1 error |
| `test_refinement` | OK | 1 failure |
| `test_verify` | OK | 3 errors |

Unchanged (same failure sets as base): `test_fr04`, `test_fr05`, `test_fr08`, `test_fr10`,
`test_fr11`, `test_fr12`, `test_fr13`. All other modules remain `OK`.

### 6.5 Runner

`bash scripts/run-gate3-suite.sh` → exit `1`; `modules_executed=53/53`;
`complete_suite_wall_clock_seconds=2.938`; `resource_failure=null`;
`observed_max_heavy_children=1`; 16 failing modules:
`test_fr04_mapping_authority`, `test_fr05_ingress_constrained`, `test_fr06_verifier_attestation`,
`test_fr07_receipt_claimability`, `test_fr08_run_manifest`, `test_fr09_resource_recovery`,
`test_fr10_appendix_a_conformance`, `test_fr11_plan_chain`, `test_fr12_match_comparability`,
`test_fr13_no_overlap_invariant`, `test_fr14_technical_qc_coverage`, `test_fr15_full_chain`,
`test_m3_end_to_end`, `test_receipt`, `test_refinement`, `test_verify`.
The runner's exit code is `1` because the RED wave is integrated; my three modules are green in it.

### 6.6 `ROOT_RESERVED_EDIT_REQUEST` list (R-02.c / R-11.b)

R-11.b confirms the pre-approved set is **exactly** these five, and my change needs exactly them
(verified by simulation: both a rebuilt measured table and the existing `setUp` prefix table bind
once `container_path` and the real digest are supplied):

1. `tests/gate3/test_refinement.py:8-9` `test_binding` — R-11.b item 1 replacement (real
   `cfr_4s_shape` fixture + `parse_iso_bmff_timing` + `container_path=o['path']` + `o['sha256']`),
   keeping `self.assertTrue(is_binding_eligible(r))` verbatim; leave `setUp`,
   `test_non_source`, `test_old_tail_channels_absent` untouched.
2. `tests/gate3/test_verify.py:11` `chain()` — current `refine(t,(0,50),...,source_content_digest=o['sha256'],stream_index=0)`;
   append `container_path=o['path']`. Assertions unchanged.
3. `tests/gate3/test_receipt.py:14` — current `refine(t,(0,50),...,source_content_digest=c['sha256'],stream_index=0)`;
   append `container_path=c['path']`. Assertions unchanged.
4. `tests/gate3/test_m3_end_to_end.py:14` — current `refine(t,(0,50),...,source_content_digest=o['sha256'],stream_index=0)`;
   append `container_path=o['path']`. Assertions unchanged.
5. `scripts/make-gate3-receipt.py:19` — current `refine(t,(0,50),...,source_content_digest=c['sha256'],stream_index=0)`;
   append `container_path=c['path']`.

**Additional requests (per R-11 "flag any additional one").** These are other FRs' root-reserved
RED modules that chain `refine(...)` output into `run_verification` with no bytes at hand; each
needs the same mechanical byte-bound input, otherwise FR-01's mandatory binding makes their
honest-control chaining raise (they were `FAILED`/`ok` and are now `ERROR`). No assertion is
weakened by any of them:

6. `tests/gate3/test_fr06_verifier_attestation.py:53` `chain()` — append `container_path=o['path']`.
7. `tests/gate3/test_fr07_receipt_claimability.py:155` `_build_honest_chain()` — append
   `container_path=selected["path"]`.
8. `tests/gate3/test_fr09_resource_recovery.py:244` — append `container_path=control["path"]`.
9. `tests/gate3/test_fr14_technical_qc_coverage.py:69` `_refine(t,o,...)` — append
   `container_path=o["path"]`.
10. `tests/gate3/test_fr15_full_chain.py:110` `_ChainFixture.build()` — append
    `container_path=generated["path"]`.
11. `tests/gate3/test_fr10_appendix_a_conformance.py:223` `test_representative_RUNTIME_records_conform_to_their_schemas`
    — needs a byte-bound input (fixture + `container_path`) for its refinement schema check; it
    currently errors earlier at its FR-11 `PreRevisionRecord` signature defect, so this is
    lower priority.

**Additional requests from the R-13 integration tree (F13).** These are *crafted recorded
fixtures*, not `refine()` calls. Each must derive its refinement record from named bytes (build the
record with `refine()` on a generated `cfr_4s_shape` fixture, or attach canonical
`C2_named_byte_binding` evidence with matching `source_content_digest`/`stream_index`/`start_ticks`/
`end_ticks`); otherwise FR-11's own "binding-eligible refinement consumption" refuses its own
fixture — on a plain dict, before any freezing. Updating them made `test_fr11_plan_chain` and
`test_plan` `OK` in the `/tmp` integration tree, so this is the only remaining cause there:

12. `tests/gate3/test_fr11_plan_chain.py:65-77` `binding_ref()` — return a byte-bound record; keep
    the `evidence_class`/`time_domain`/`retained_enumeration` parameters so the negative tests
    still assert rejection. Needed for the four `ALREADY_PASSES` controls plus the deep-immutability
    and digest tests.
13. `tests/gate3/test_plan.py:4` `REF` — byte-bound record literal.
14. `tests/gate3/test_schemas.py:16` `test_runtime_projections` inline `ref` — byte-bound record
    (the root already owns `test_schemas.py` per its R-11.b/R-12 note, recorded here for
    completeness).

**Confirmed NO edit needed** (root-verified, and my change respects them): `test_container_timing.py`
(`cfr_4s_shape` carries no `ctts`; `test_origin` still reports `media_time_offset == 125`),
`test_catalog.py`, `test_fixturegen.py`, `test_evidence.py`. I edited none of these.

### 6.7 Field names emitted for W14 (R-07.b)

- top-level `extent_state`: string, `"DERIVED_NOT_OBSERVED"` for an admissible derived tail
  (typed without `enum`/`const` per R-07.a).
- top-level `last_frame_extent`: `null` at a stream tail (W14's `["integer","null"]`). The T5
  `UNCERTAIN` state is carried by the uncertainty item below, not by a second top-level key.
- top-level `tail_measurement_ref`: string, `"C2_tail_measurement_reference:<sha256>"`.
- top-level `uncertainty`: array; for a tail it holds two items —
  `{check, scope:"tail", boundary:"interval_end", state:"DERIVED_NOT_OBSERVED", extent_state,
  derivation, measured_source_digest, tail_end_ticks, container_facts{nb_frames,duration_ts,duration_consistency}}`
  and `{check, scope:"tail", boundary:"last_frame_extent", state:"UNCERTAIN", derivation}`; empty
  for a non-tail record. Nothing is nested in `method` (R-07.b).
- `validation_results` gains `C2_named_byte_binding` and, for `source_frame`,
  `T8_dts_reorder_evidence` items (already-declared array; no schema change).
- `frame_ordinal_basis` is emitted exactly as `{"ordering":"presentation","dedupe_policy":"RETENTION"}`
  (A.3's consts; no extra keys).

## 7. Owned paths actually changed

Committed in `f2f53dc` (exactly the assigned writable set plus the one permitted RED edit):

1. `src/gate3/refinement.py`
2. `src/gate3/container.py`
3. `src/gate3/pts.py`
4. `src/gate3/ordinal.py`
5. `src/gate3/evidence.py` (byte-binding predicate only)
6. `src/gate3/fixturegen.py`
7. `tests/gate3/fixtures/catalog.json`
8. `tests/gate3/test_fr02_presentation_ordinal.py` (only the §6.1 clarification)
9. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W2-fr010203-temporal.md` (this memo)

Nothing else is staged or committed. `docs/gate3/**` is the runner's own generated output and is
left untracked (the static checker classifies it generated/local-only).

## 8. Candidate-B mapping

Per contract §5 and R-02.e, B contributes only posture/tests (no B source exists in this
worktree): fail-closed `ctts`, edit-list and ambiguous-multi-video-track behaviour — **ADAPT**
into A's canonical `container.py`/`refinement.py` with A's deterministic reason idiom; B's narrow
parser as a general stream authority — **REJECT**; B's blanket "any `edts` -> refuse" —
**REJECT** (it would regress `tests/gate3/test_container_timing.py::T.test_origin`). No B namespace file was created or read.

## 9. Risks / NOT_OBSERVED

1. **NOT_OBSERVED:** real/protected archive media, FFmpeg/ffprobe oracle comparison, provider or
   model execution, target-Mac runtime, production export. Only in-repo synthetic fixtures, offline.
2. **RISK (artifact branch):** a persisted measurement artifact cannot be byte-verified without
   the bytes; `verified_measurement_artifact` validates the canonical record shape, digest
   presence, integer/monotonic PTS enumeration, timescale/stream/count and a recomputable duration
   consistency, then binds the declared digest. A fabricated but internally consistent artifact
   could therefore bind. The FR-01 RED does not exercise this branch (its discriminating case
   uses `container_path`). Flagged for root/FR-06 review; the `container_path` path is strictly
   byte-bound and is what the pre-approved caller edits use.
3. **RISK (schema timing):** until W14 publishes `extent_state`, `last_frame_extent` and
   `tail_measurement_ref`, a refinement record emitted for a tail violates the current
   `additionalProperties: false` schema. No currently-passing schema test reaches that record
   (the one candidate errors earlier at the FR-11 signature defect).
4. **RISK (other RED modules):** §6.6 items 6-11 are the collateral of mandatory byte binding, not
   a weakened assertion; without them those modules' honest controls raise instead of chaining.
5. **RISK (FR-11 fixtures):** §6.6 items 12-14 are the R-13 residual. I did **not** relax
   `is_binding_eligible` to admit an unmeasured non-tail record; doing so would restore the pre-fix
   "caller-provided table/digest/stream alone can bind" hole and contradict FR-03 R5's
   evidence-free-tail refusal. If the root instead rules that a crafted non-tail record may be
   binding-eligible without byte evidence, that is a contract change and must be recorded as such.
6. **NOT_OBSERVED:** whether any certification lane will judge the `reference-check` placement
   inside `uncertainty` acceptable; R-07.b explicitly authorises it.
7. No fabricated timestamp, digest or measurement was used; no scratch file was left in the repo.

## 10. Handoff

- **Status:** GREEN complete plus the R-13 frozen-record fix (uncommitted at the time this section
  was first written; the R-13 commit is the lane tip and its SHA is in the chat handoff). The memo
  itself is committed on `green/W2-fr010203-temporal` in the two `docs(gate3): W2 ...` commits
  (`cdb4b16`, `a6bc50c`) plus the R-13 commit.
- **Verdict:** `GREEN_READY_FOR_ROOT_INTEGRATION` — my three modules stay green, the R-13 frozen
  predicates are verified against W4's actual `_freeze`/`EditPlanRevision`, and with the §6.6
  root-reserved edits applied no assertion is weakened.
- **Blockers:** none for this lane. Root decisions needed: §6.6 items 1-5 (pre-approved), 6-11
  (byte-bound `refine()` callers), 12-14 (byte-bound crafted fixtures, the R-13 residual); the §6.7
  field names must reach W14.
- **Recommended next action:** root applies §6.6, W14 publishes the three FR-03 properties, then
  re-run the full suite and the runner on the integrated selected branch.
