# Gate 3 Cross-Audit — Master Baseline Audit: Candidate A Only

**Audit role:** Context-Rich Master Auditor  
**Audit scope:** Candidate A only  
**Owned audit branch:** `audit/gate3-master-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Audited Candidate A implementation:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Candidate A freeze record:** `762d84fbf856d847993846a62ff7901433739f62`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  
**Disposition:** `NEEDS_TARGETED_REPAIR`

## 1. Scope, authority, and evidence discipline

This is the sealed **A-only** baseline audit. Findings were derived from Candidate A at the exact implementation SHA above and the governing Gate-3 authority at `50fa583...`: the immutable canonical contracts, the owner-approved Gate-3 design, the current Gate-3 implementation plan, and the durable B2/M-8 repair evidence that predates Candidate A.

Candidate B implementation/findings and Cold Auditor reports were **not accessed or used as evidence in this audit turn**. The Master session is intentionally context-rich at the orchestration level, but no A finding below is based on B or on another auditor's conclusion.

Audit evidence states used below:

- `STATIC_VERIFIED` — directly inspected at the exact Candidate A SHA.
- `AUTHORITY_MATCHED` — directly compared with a governing design/contract/plan requirement.
- `PREDECESSOR_EXECUTION_ONLY` — execution reported for the byte-equivalent disposable Linux predecessor, not freshly re-run by this auditor.
- `NOT_OBSERVED` — target macOS/Python 3.14.7/FFmpeg 9.0.1 execution or other evidence not available in this audit.

No canonical evidence class is upgraded by this report. In particular, predecessor GREEN does not become fresh runtime evidence for the target Mac.

## 2. Executive finding

Candidate A is **not a failed rewrite**. It durably materializes substantial prior Gate-3 work and correctly carries several previously load-bearing repairs, especially B2 byte remeasurement, M-8 ingress hardening, source-byte/stream/tail checks, synthetic-authority boundaries, the single-heavy-lease ceiling model, and the `TimeBase(1, media_timescale)` correction.

However, the frozen candidate also contains four load-bearing false-GREEN channels that prevent it from being accepted as-is for an M3 candidate, plus material conformance/integration defects. Most importantly, its source-frame path does not actually represent frame ordinals; its ISO-BMFF timing parser cannot establish presentation PTS for reordered streams; its receipt can become claimable without being bound to the exact candidate/suite run; and the required synthetic render/round-trip/end-to-end chain was materially reduced during materialization.

The disposable `79/79` / `38/38` GREEN result is therefore **real predecessor execution evidence for the implemented tests, but not proof that the governing Gate-3 requirements are satisfied**. Several normative tests from the plan were thinned or replaced, so the suite can be fully green while these defects remain.

## 3. Finding summary

| ID | Severity | Evidence state | Finding |
| --- | --- | --- | --- |
| A-BLK-1 | BLOCKER | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | `source_frame` refinement is represented and verified as PTS ticks, not 0-based presentation-order ordinals. |
| A-BLK-2 | BLOCKER | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Container timing labels cumulative `stts` decode/sample timing as presentation PTS and has no `ctts`/reorder/DTS evidence path. |
| A-BLK-3 | BLOCKER | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Receipt claimability is not bound to the exact candidate SHA or authoritative suite/run-manifest result; caller scalars can satisfy both fields. |
| A-BLK-4 | BLOCKER | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Tasks 35–36 were materially reduced: no normative rendered-output mapping round trip and no full candidate→placement→render→attested-consumption chain. |
| A-MAJ-1 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | T10 exactness uses zero residual alone; it does not require an exact-rational transform. |
| A-MAJ-2 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Normative Task-26 schema/conformance coverage was heavily thinned, and actual schemas drift from Appendix A. |
| A-MAJ-3 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Edit plans can pin a nominal Gate-3 refinement without proving binding eligibility and can pin a decision not actually keyed to that refinement. |
| A-MAJ-4 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Duplicate/overlap relations compare raw numeric endpoints without proving revision/stream/domain/time-base comparability. |
| A-MAJ-5 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Technical QC PASS requires only intersection between attested subjects and supporting refs, allowing additional unverified support refs. |
| A-MAJ-6 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Verifier/certification provenance is weaker than the frozen representation/plan: tool/runtime identity and the mandatory canonical-contract self-check are absent. |
| A-MAJ-7 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | Run-manifest/runner provenance is not a robust immutable attempt record and does not digest all load-bearing suite inputs/entry points. |
| A-MIN-1 | MINOR | `STATIC_VERIFIED` | No-overlap is a helper check rather than a plan-construction invariant; the end-to-end path does not prove it is always applied. |
| A-MIN-2 | MINOR | `STATIC_VERIFIED` | Pre-revision resolution accepts a caller-supplied `supersedes` value without checking that it names the record being resolved. |

**Counts:** 4 BLOCKER, 7 MAJOR, 2 MINOR.

---

# 4. Detailed findings

## A-BLK-1 — `source_frame` is not actually a frame-ordinal domain

**Authority.** Approved T2 defines `source_frame` as a **0-based presentation-order ordinal with duplicates retained**. Decode-order ordinals may never populate it. `source_pts` and `source_frame` have distinct validation requirements.

**Candidate.** `refine()` uses the same `(start, end)` tick-membership logic for both `source_pts` and `source_frame`. It emits `start_ticks`/`end_ticks` even when `time_domain == "source_frame"`; adding `frame_ordinal_basis={ordering:presentation,dedupe_policy:RETENTION}` does not convert those coordinates into ordinals. `is_binding_eligible()` can then accept this record. The verifier rechecks those values as **PTS members**, so verifier agreement can confirm the same semantic mistake. The refinement schema also models both domains with `start_ticks`/`end_ticks`.

`FrameOrdinalBasis` exists, but it is not integrated into C2 source-frame emission/verification. Moreover `PtsTable.ordinal_of()` returns the first duplicate occurrence for a repeated tick, so it cannot serve as an unambiguous inverse when duplicates are retained.

**False-GREEN channel.** Candidate tests exercise source-PTS refinement but do not exercise a true source-frame refinement with ordinal endpoints and duplicate PTS.

**Required repair.** Separate `source_pts` and `source_frame` coordinate representations. Source-frame C2 must emit ordinal endpoints over retained presentation enumeration, and the verifier must independently re-derive/validate those ordinals. A repeated PTS must remain distinguishable by presentation ordinal rather than being collapsed through a tick→first-ordinal lookup.

## A-BLK-2 — reordered ISO-BMFF streams cannot yield authoritative presentation PTS

**Authority.** T2 is presentation order. T8 requires DTS/reorder evidence when `has_b_frames > 0` or observed `pts != dts`. Exact boundaries must use source-native presentation timestamps.

**Candidate.** `parse_iso_bmff_timing()` reads `mdhd`, `stts`, and `elst`, then constructs `pts_ticks` by cumulatively summing `stts` sample durations. It does not parse composition offsets (`ctts`), DTS-vs-PTS evidence, `has_b_frames`, or any equivalent reorder signal. On reordered/B-frame media, cumulative `stts` timing alone is not presentation PTS. Yet the output is labelled `pts_ticks` and can feed binding refinement and verifier re-derivation.

The synthetic generator emits no reorder/`ctts` fixture, so the current test set cannot expose this class of error. The T8 helper exists in `ordinal.py` but is disconnected from measurement/refinement/verifier paths.

**Required repair.** Either implement presentation-time derivation for the admitted ISO-BMFF subset, including composition offsets/reorder evidence and the T8 rule, or fail closed on reordered/unsupported timing structures and keep source-frame binding unavailable for them. Add a real synthetic reorder fixture when the in-repo generator can produce one; if a mandatory failure mode cannot be generated in-repo, use the approved measured fallback trigger rather than fabricating evidence.

## A-BLK-3 — M3 receipt is not bound to the exact candidate or the actual suite result

**Authority.** Certification evidence must be attributable to exact inputs/config/runtime/attempts. The canonical run manifest separates attempt identity from idempotency and records failures/output digests. This sandbox additionally requires runtime evidence tied to the **exact frozen candidate SHA**.

**Candidate.** `build_receipt()` stores `candidate_sha`, `suite_command`, and numeric `passed`, but claimability only requires `passed > 0`; it does not verify the candidate SHA or derive suite success from a persisted authoritative run record. `scripts/make-gate3-receipt.py` defaults `--candidate-sha` to `UNBOUND` and accepts caller-supplied `--passed`. `tests/gate3/test_receipt.py` explicitly proves a claimable positive path with `candidate_sha='x'` and `passed=1`.

Therefore an otherwise valid evidence chain can report `m3_would_be_claimable=true` while not being tied to the exact candidate commit, and a caller scalar can stand in for authoritative suite success. The run manifest written by `run-gate3-suite.sh` is not consumed by the receipt.

**Required repair.** Make claimability consume a persisted authoritative suite/run manifest tied to the exact candidate commit/tree and run attempt. Derive pass counts/failures from that artifact rather than a caller scalar. Reject `UNBOUND`, arbitrary labels, SHA mismatches, or an absent/mismatched run manifest.

## A-BLK-4 — the required synthetic render/round-trip/end-to-end chain was reduced away

**Authority/plan.** Task 35 requires a synthetic-only adapter with rendered-output mapping, an exact mapping hop, reverse resolution from output frame to timeline/source, and canonical derived-artifact identity. Task 36 joins the full chain through refinement, editorial decision, plan, placement, synthetic render, verifier attestation, and attested technical consumption.

**Candidate.** `render_adapter.py` is instead a single `render_synthetic()` function that writes a custom blob containing a source digest plus JSON metadata. It produces no `MappingArtifact`, no rendered-output round-trip mapping, no reverse resolution API, and uses artifact type `synthetic_render` rather than the planned rendered-output shape. `test_render_roundtrip.py` checks only that a file exists and `production_eligible` is false.

Likewise `test_m3_end_to_end.py` ends after generate→measure→refine→verify→synthetic editorial decision→plan. It does not exercise timeline placement, render mapping, round-trip, QC/technical consumption, or the full planned chain.

This is a major reason the suite can report GREEN while M3 acceptance behavior is absent.

**Required repair.** Restore the Task-35/36 contract rather than merely adding assertions around the current blob writer. Preserve the synthetic-only boundary, but implement and test the rendered-output mapping/round-trip and full attested synthetic chain.

---

## A-MAJ-1 — T10 can declare a non-exact transform `exact`

Approved T10 permits `exact` only when **the transform is exact-rational and the sampled round-trip residual is zero**. Candidate `validate_hop()` returns `exact` whenever `residual == 0` and a sample exists, regardless of whether the method is `identity`, `affine`, `frame_list`, or `piecewise`. `may_support_binding()` is still looser.

A piecewise/frame-list transform that happens to match a small sample can therefore be labelled exact. Candidate mapping tests do not test this negative.

**Repair:** encode transform exact-rational eligibility independently from residual and require both. Sampling/residual zero cannot certify transform exactness by itself.

## A-MAJ-2 — normative schema/conformance surface was thinned and actual schema drift exists

Task 26 explicitly makes Appendix A.13 normative and calls for the strengthened 18-case schema test. Candidate `test_schemas.py` has only three compact tests. That loss of coverage is consequential:

- Candidate `qc_report.json` accepts any objects in `checks`; the normative A.9 schema constrains each item to exactly `check`, `result`, `evidence_class` with closed vocabularies.
- Candidate `mapping_artifact.json` omits Appendix-A.8-admitted properties such as `params`, `digest_algorithm`, `parent_artifact_digest`, `from_domain`, and `to_domain`; because `additionalProperties:false`, normative records containing those fields are rejected.
- Candidate `verifier_attestation.json` omits normative optional `residual` and `tool_and_runtime_identity`.
- The candidate test suite does not pin the exact required-key sets, canonical vocabularies, conditional requirements, or closed-world token registry required by Appendix A.13.

**Repair:** restore the normative Appendix-A schemas and strengthened schema tests rather than accepting the current simplified versions.

## A-MAJ-3 — edit-plan pinning does not prove a binding-eligible refinement/decision linkage

`EditPlanRevision` checks only that a pinned refinement dict has `produced_by_gate3_refinement_attempt`, then checks that a corresponding value is an `EditorialDecision` of an eligible principal type. It does not call/equivalently enforce `is_binding_eligible()` and does not verify `decision.decided_on_refinement == pinned refinement id` (or otherwise prove the decision addresses that exact revision).

Thus an object can be marked as a Gate-3 refinement but still be non-binding, or a valid editorial-decision object can concern another refinement, and the plan constructor can accept the pair.

**Repair:** consume the binding eligibility contract at the plan boundary and prove exact decision→refinement revision linkage before plan consumption.

## A-MAJ-4 — overlap/duplicate Match relations compare incomparable intervals

`determine_relations()` compares raw numeric `start`/`end` values and declares `DUPLICATE` or `OVERLAP` without first establishing common `source_revision_id`, stream, time domain, and compatible time base/mapping. Numerically equal coordinates from different sources/domains can therefore become a false Match relation.

**Repair:** define the canonical comparability precondition first; only compare intervals in the same attributable coordinate space, otherwise record non-comparability/no determination rather than a relation.

## A-MAJ-5 — technical QC can PASS with only partially attested support

`QCReport.status` requires at least one intersection between verifier `subject_assertion_refs` and `supporting_evidence_refs`. It does not require every evidence item consumed to support technical PASS to be covered by an admissible verifier attestation.

Approved §11 requires any consumed deterministic `MATCHED`/`MEASURED` evidence used for technical PASS to satisfy verifier requirements.

**Repair:** make the consumed support set explicit and require complete coverage (or per-check evidence binding), not a non-empty intersection.

## A-MAJ-6 — verifier/certification provenance is weaker than the frozen representation/plan

Candidate verifier does re-derive source bytes/stream/tail and computes structural entry-point distinctness, which is a strength. But its attestation omits the approved `tool_and_runtime_identity`, and its mandatory checks omit the implementation plan's `canonical_contract_blob_unchanged` self-check. Candidate contract tests also no longer verify the canonical contract blob identity.

The exact Candidate-A compare confirms the sandbox did not modify the canonical contract, so this is not evidence of an actual contract mutation. It is a **certification provenance gap**: the verifier artifact itself cannot carry all frozen runtime identity/self-check evidence expected by the approved representation/current plan.

**Repair:** restore the missing attestation/runtime identity and canonical-contract self-check fields/tests, tied to persisted evidence.

## A-MAJ-7 — run-manifest attempt/output traceability is too weak for repeated certification

`run-gate3-suite.sh` uses hard-coded `attempt_id='sandbox-linux'` and `idempotency_key='sandbox-linux'`, so retries are not represented as new attempts even though canonical contracts require retries to be distinct attempts and logical idempotency to be separate. The runner also builds `output_artifact_digests` only from direct files under `src/gate3`, `tests/gate3`, and `schemas/gate3`; nested fixture catalog data and the Gate-3 scripts driving certification are not included.

This does not invalidate the predecessor run, but it weakens exact rebuild/attribution and can overwrite evidence on repeated validation.

**Repair:** generate a distinct immutable run/attempt identity per execution, keep a separately derived idempotency key, and include all load-bearing candidate/test/schema/catalog/script artifacts (or a content-addressed tree/manifest covering them) in the run provenance.

---

## A-MIN-1 — no-overlap remains an optional helper, not a construction invariant

`check_no_overlap()` correctly detects overlap when called, but neither `TimelinePlacement` nor `EditPlanRevision` establishes that it is necessarily applied to a complete plan. The reduced end-to-end test does not exercise it. Initial scope forbids overlap.

**Repair:** enforce no-overlap at the aggregate plan/placement validation boundary and include it in the end-to-end chain.

## A-MIN-2 — pre-revision supersession link is caller-selected without identity check

`resolve_prerevision(record, ..., supersedes, ...)` accepts a supplied supersedes value but does not require `supersedes == record.record_id`. A caller can therefore resolve one occurrence while attributing supersession to another record.

**Repair:** derive the superseded id from the record argument or assert exact equality.

---

# 5. Six-Cycle audit

## Cycle 1 — Authority / state / traceability

**Result: PARTIAL / repair required.**

Strengths:

- Candidate is frozen at an exact implementation SHA with a separate documentation-only freeze child.
- Change surface is isolated to Gate-3 sandbox paths plus the declared `.gitignore` prerequisite.
- Canonical contracts and real Gate-3 controller are not mutated by Candidate A.
- Maturity stays `M1_CONTRACTED`; synthetic/protected-media non-claims are preserved.

Weaknesses:

- Runtime receipt/run-manifest cannot yet bind observed suite success to the exact candidate SHA strongly enough (A-BLK-3, A-MAJ-7).
- Some normative profile/schema surfaces drift from the frozen plan (A-MAJ-2).

## Cycle 2 — Implementation quality / correctness

**Result: NEEDS_TARGETED_REPAIR.**

Substantial implementation exists and several difficult prior repairs are represented correctly. The primary correctness blockers are domain semantics rather than syntax: `source_frame` is not actually an ordinal domain, reordered timing is not presentation-PTS-safe, T10 exactness is overclaimed, and plan consumption is insufficiently strict.

These are localized enough to repair without redesigning the whole Gate.

## Cycle 3 — Verification / adversarial evidence

**Result: predecessor GREEN is insufficient for acceptance.**

Strongly covered:

- B2 exact wrong-bytes/expected-classification attacks.
- reported-VFR tampering.
- invented digest rejection.
- absent B2 paths fail closed.
- M-8 malformed-field hardening.
- stale source digest and tail/stream mismatch paths.

Coverage gaps / false-GREEN sources:

- no true `source_frame` C2/verifier test;
- no reordered/`ctts` timing fixture;
- no test that receipt rejects an arbitrary/unbound candidate SHA or caller-supplied suite pass;
- Task-35/36 normative round-trip/full-chain tests were replaced by much smaller tests;
- Task-26 normative 18-case schema conformance suite was replaced by three compact tests;
- several plan task tests contain materially fewer cases than the current implementation plan.

The recorded disposable Linux/Python 3.13.5 GREEN remains `PREDECESSOR_EXECUTION_ONLY`. Target macOS/Python 3.14.7/FFmpeg 9.0.1 remains `NOT_OBSERVED`.

## Cycle 4 — Architecture / integration

**Result: architecture largely preserved; integration contracts are incomplete.**

Preserved:

- Gate-3-local namespace and no dependency on Gate-0 implementation modules;
- measurement-first direction;
- evidence-preserving ingress and original-claim retention;
- synthetic-human authority barrier;
- separate verifier entry point;
- technical/editorial QC separation;
- no protected/provider/model authorization widening.

Incomplete/inconsistent:

- source-frame and reordered presentation-timing semantics;
- mapping exactness;
- plan/refinement/decision linkage;
- Match comparability;
- rendered-output round-trip integration;
- complete attestation coverage for technical PASS.

## Cycle 5 — Repository / execution readiness

**Result: durable and auditable, but not target-runtime-ready for certification.**

The candidate is now real repository code rather than disposable rehearsal. Resource ceilings/lease are present and the authoritative runner is serial. However the schema suite, run-manifest provenance, receipt binding, and full M3 chain must be repaired before target-Mac validation can be treated as certification rather than exploratory execution.

## Cycle 6 — Strategic next frontier

**Result: preserve Candidate A and repair surgically.**

Do **not** throw away Candidate A and do **not** restart broad Gate-3 research. Its reusable surface is large. The efficient frontier is a bounded repair set:

1. fix presentation PTS/reorder + source-frame ordinal semantics together;
2. bind receipt/suite/run manifest to exact candidate/run evidence;
3. restore normative Task-26/35/36 verification surfaces;
4. tighten mapping, plan, QC and relation consumption rules;
5. restore verifier/run-manifest provenance;
6. only then spend target-Mac/FFmpeg validation budget.

The later A-vs-B comparison may identify already-developed alternative patches, but this A-only report makes no claim about Candidate B.

# 6. Reuse fidelity and known-repair coverage

## High-fidelity / strong surfaces

- B2 named-byte remeasurement and fail-closed path requirement.
- B2 mandatory discriminating fixture and exact adversarial wrong-bytes tests.
- `TimeBase(1, media_timescale)` seconds-per-tick correction.
- M-8 constrained ingress validation and preservation of the original claim on normalization/downgrade.
- source-content digest and measured stream/tail binding for the supported non-reordered timing subset.
- synthetic human/fixture non-authority boundaries.
- Gate-local ownership/import guard.
- single heavy lease and 300 s / 256 MiB / concurrency-1 ceilings.
- `M1_CONTRACTED` non-promotion discipline.

## Low-fidelity / materially reduced relative to current plan

- Task 10/17 source-frame integration.
- Task 12 T10 exactness semantics.
- Task 24 QC test/coverage strength.
- Task 26 Appendix-A schema and test conformance.
- Task 30 verifier provenance/self-check completeness.
- Task 31 reordered presentation timing capability.
- Tasks 35–36 synthetic render round trip and full end-to-end chain.
- Tasks 37–38 exact candidate/run receipt and run-manifest binding.

# 7. Runtime-dependent NOT_OBSERVED

This audit does not claim fresh execution of Candidate A. The following remain explicitly `NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED`:

- target macOS execution;
- Python 3.14.7 full suite;
- FFmpeg/ffprobe 9.0.1 target validation;
- exact selected-candidate full serial run after repair/reconciliation;
- target-runtime resource ceilings for the repaired selected candidate;
- protected/real media execution;
- provider/cloud/model execution;
- real human editorial QC and real-output eligibility.

# 8. Final disposition

## `NEEDS_TARGETED_REPAIR`

Candidate A is **not accepted as-is**, because four load-bearing defects can yield semantically wrong or insufficiently attributable evidence while the current suite remains green. It is also **not rejected for comparison**: the implementation is substantial, durable, strongly preserves several difficult prior repairs, and the identified defects are bounded enough to address through targeted changes rather than a Gate-3 redesign.

Gate-3 authoritative maturity remains exactly **`M1_CONTRACTED`**. This audit grants no promotion, production authority, protected-media authority, provider/model authority, or real-media editing/export authority.
