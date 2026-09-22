# R8-R2 — Independent Revision-8 Evidence-DAG / Predicates / Tier-1 Review

**Lane:** `R8-R2`  
**Role:** `EVIDENCE_DAG_PREDICATES_TIER1`  
**Review subject:** `e70b46aa3607d8719f06eecb0828f53b066ace0d`  
**Required specification blob:** `db7436be7e538fb2d1dc401db900109567c45cd7`  
**Owned branch:** `review/gate0-rev8-r2-evidence-tier1-v1`  
**Writable path:** this memo only  
**Review mode:** independent, static, falsification-oriented; no implementation and no runtime execution

## 1. Terminal lane verdict

`LANE_VERDICT = BLOCKED`

Material finding:

- `R8-R2-F01` — the normative N4a→N4b provenance law is stated correctly, but the declared Tier-1 / verification surface does not mechanically require proof that the four values serialized into the retained `S9.n4a_boundary_primitive` are the same four contemporaneous measurements produced by that generation's N4a boundary. A matching recomputation, replay, or injected matching scalar set can therefore satisfy the declared retained-evidence comparisons without establishing the historical event provenance that B+D1 requires.

Nonblocking findings: `NONE`.

Architecture-decision findings: `NONE`.

This is a blocker in the specification's verification/gate coverage, not a request for a new architecture. The governing successor ruling already mandates the missing provenance property. No new node, new retention mode, new reference class, weakened predicate, or additional security primitive is required by this finding.

## 2. Subject and authority verification

The review subject was verified directly before substantive analysis.

- The requested review-subject commit resolves exactly to
  `e70b46aa3607d8719f06eecb0828f53b066ace0d`.
- At that exact commit,
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to blob
  `db7436be7e538fb2d1dc401db900109567c45cd7`.
- That file identifies itself as **REVISION 8**.
- The certified semantic predecessor was resolved directly at
  `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, where the same specification path resolves to
  `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` (Revision 7).
- The governing successor ruling was resolved directly from the review subject at
  `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
  (blob `82f035fbe45f4af99a72174b7af7bdb54609789e`).
- The ruling's approved architecture token is `G0-N4A-OPTION-B-D1`.
- Before this memo write, the review branch compared **identical** to the required base: zero commits and zero changed paths.

The author-side Revision-8 verification memo was treated only as orientation. Its PASS statements were not used as proof of this lane's conclusions.

## 3. Governing B+D1 truth that this lane tested

The successor ruling requires all of the following simultaneously:

1. The existing verifier-owned `S9` remains the durable primitive home; no new DAG node is created.
2. N4a itself produces four measured values from the exact immutable byte objects the verifier hands onward:
   - `renderer_input_sha256`
   - `renderer_input_octets`
   - `signer_entitlements_sha256`
   - `signer_entitlements_octets`
3. Those values are not accepted from producer input, build output, runtime-adapter result metadata, caller-selected paths, ledger rows, or predicate results.
4. If measured bytes cannot be guaranteed to be the same immutable bytes actually consumed, including through a mutable-path/TOCTOU window, the event fails closed.
5. N4b durably retains those N4a event commitments in the closed five-field
   `S9.identity.json.n4a_boundary_primitive`.
6. Later repository-only verification does not physically re-observe N4a. It re-evaluates the durable binding from retained `S9` plus the exact preimages in `S9`'s parent `S7`.
7. `S11` predicate results are not primitive event evidence.
8. The truth conditions of `P3a`, `P3b`, and `P4` remain unchanged.

Revision 8 states each of those semantic laws in prose/predicate form. The blocker below concerns whether the declared machine gate can distinguish a conforming historical-event primitive from a nonconforming matching-value substitute.

## 4. Material finding R8-R2-F01

### 4.1 Finding

**The specification does not close the N4a-measurement → N4b-retention provenance link in the Tier-1 machine checks.**

Revision 8 normatively says that:

- N4a measures the exact immutable `S1` and `S2` objects passed onward;
- N4b serializes the **already-measured** four N4a values;
- N4b must not re-measure from scratch to fabricate historical event evidence.

Those are the correct B+D1 semantics.

However, the declared Tier-1 checks divide the proof into:

- row 2 pre-entry: demonstrate a verifier-owned exact renderer handoff, no re-discovery/mutable substitution, and a forced bypass failure;
- row 4 pre-entry: demonstrate verifier control of the exact signer-input measurement boundary and substitution failure;
- rows 2/4 generation/later: compare the retained primitive's values with exact `S1`/`S2` in parent `S7`;
- row 5: create/freeze `B` and re-read projection members;
- row 19: conjoin rows 1–18 phase-appropriately.

No named row requires the evaluator to establish that the scalar values written by N4b are the values emitted by the same invocation's N4a measurement boundary, or to reject a second source for those scalar values.

### 4.2 Falsifying counterexample

A candidate implementation can satisfy the checks as written while violating the event-evidence law:

1. The implementation contains a real verifier-owned N4a renderer boundary and signer boundary.
2. The pre-entry row-2 and row-4 tests exercise those boundaries successfully, including bypass/substitution failure.
3. During an actual generation, N4a computes the correct four measurements over the exact objects handed onward.
4. N4b then discards those four in-memory results and instead fills
   `n4a_boundary_primitive` by one of the following non-admissible routes:
   - recomputing SHA-256/octet count directly from the retained `S7` preimages;
   - replaying cached values from a prior generation with byte-identical `S1`/`S2`;
   - accepting matching scalar values through an unintended injection channel.
5. N4b commits `B` with the correct parent `S7`.
6. The generation/later row-2 and row-4 checks recompute from that parent `S7`; the substituted primitive values match exactly.
7. Row 5 can still verify the frozen bytes of `B`.
8. Row 19 can therefore observe all of its constituent rows as passing.

The retained primitive is content-consistent with `S1`/`S2`, yet it is not evidence that **those values were the contemporaneous N4a measurements from the historical handoff event**.

The later repository-only verifier cannot recover that lost provenance from digest equality, octet equality, output equality, reproducibility, or `S11` results. Those surfaces can all coincide with the expected values.

### 4.3 Why this is material

B+D1 was introduced specifically because Revision 7 lacked a durable primitive for independently re-evaluating the historical N4a event-level facts. If the retained scalar record can pass Tier-1 without proving its source continuity from N4a to N4b, the new record can collapse back into an equality statement about retained expected inputs rather than a retained contemporaneous event commitment.

That directly affects the lane's main question:

> Does Revision 8 provide a non-circular, generation-coherent retained evidence source for generation re-assertion and later repository-only verification?

For content and generation-parent coherence, yes. For the required **historical event provenance of the retained primitive**, the declared gate is incomplete.

This does **not** mean SHA-256 + octet count are insufficient as the approved content commitment. The ruling expressly selected that evidentiary model. The defect is the absence of a gate obligation proving that the retained values came from the governed N4a measurement path rather than from another source that happens to yield the same values.

### 4.4 Architecture classification

`R8-R2-F01` is **not** `NEEDS_ARCHITECTURE_DECISION`.

The missing property is already explicit in the approved successor ruling and in Revision 8's own N4a/N4b normative text. The finding does not require:

- a new DAG node;
- a new primitive field;
- a new `P19` reference class;
- a new `P20` retention mode;
- a changed or weakened `P3a`, `P3b`, or `P4` truth condition;
- whole-application retention;
- a new security truth beyond B+D1.

No remediation was performed in this lane.

## 5. DAG and artifact-model falsification results

### 5.1 Mechanical graph checks

Independent parsing of the exact Revision-8 subject produced:

- dependency edges: **29**;
- every edge has `CONSUMER_RANK > CONSUMED_RANK`: **yes**;
- duplicate ordered edge pairs: **none**;
- `S9 ⟸ S1 / RECORDS_IDENTITY`: **present**;
- `S9 ⟸ S2 / RECORDS_IDENTITY`: **present**;
- `S9 ⟸ S3`: **absent**;
- predicate rows: **29**;
- Tier-1 rows: **21**.

### 5.2 `S9 ⟸ S1`

The new edge is semantically necessary: `S9` now serializes a content commitment derived from the exact `S1` handoff, so its bytes depend on `S1`'s identity/content.

It is coherent with the rank model: `rank(S1)=1 < rank(S9)=4`.

No additional S1-related DAG node is required by B+D1.

### 5.3 Existing `S9 ⟸ S2`

Keeping the existing `S9 ⟸ S2 / RECORDS_IDENTITY` edge is coherent. Revision 8's signer-handoff commitment makes `S9` depend directly on exact `S2`, while the pre-existing sealed-payload relation also already made S2 relevant to S9.

No duplicate edge is required.

### 5.4 Omission of `S9 ⟸ S3`

The omission is coherent.

The closed primitive contains no S3-derived field. `P3b` later:

1. establishes the P3a binding to exact `S1`;
2. parses the effective write root from that `S1`;
3. reads `S3` from the same parent `S7`;
4. performs the existing unique-resolution / declared-root / provenance-token comparison.

That is predicate evaluation over two retained sibling preimages. It does not make S9's bytes depend on S3, so an artifact dependency edge `S9 ⟸ S3` would not describe the current schema.

## 6. Preservation of Revision-7 predicate truths

The Revision-7 predecessor defines:

- `P3a`: render input is frozen `S1` and nothing else;
- `P3b`: effective write root resolves uniquely and agrees with `S3`'s declared root and provenance token;
- `P4`: entitlement bytes handed to the signer equal `S2` byte-for-byte, and the render consumed frozen `S1`.

Revision 8 preserves those truths explicitly.

### 6.1 P3a

Revision 8 still requires the renderer to have consumed frozen `S1` and nothing else. It does not replace that truth with digest equality.

The later digest/octet comparison is presented only as re-evaluation of the retained event binding, and the specification explicitly says output equivalence alone is not evidence of what the renderer consumed.

Subject to `R8-R2-F01`, the semantic truth condition is preserved.

### 6.2 P3b

Revision 8 continues to require the effective root from the actual frozen `S1` to resolve uniquely and agree with `S3`.

The same-parent-`S7` rule prevents a caller from satisfying P3b with an unrelated S3. No duplicate root field in S9 is needed.

Subject to the P3a event-provenance blocker `R8-R2-F01`, the P3b truth is not weakened.

### 6.3 P4

Revision 8 continues to require exact signer-handoff bytes to equal frozen `S2` byte-for-byte and also requires the P3a frozen-S1 renderer clause.

It expressly refuses to infer signer input from final signed output.

Subject to `R8-R2-F01`, the P4 truth is not weakened.

## 7. Generation coherence and later repository-only evaluation

### 7.1 S9/S7 pairing

The retained primitive is not paired with a caller-selected preimage set.

`S9` is commit `B` with `parent(B)=S7`. Later rows 2 and 4 resolve **that parent** and read exact `S1`, `S2`, and — for P3b — `S3` from it.

Therefore an S9 from generation X cannot be combined with an unrelated S7 from generation Y merely by supplying a different path or argument.

If the preimages differ, the commitments fail.

A same-value replay where two generations have byte-identical S1/S2 is not an S9/S7 parent-substitution defect; it is the event-provenance case captured by `R8-R2-F01`.

### 7.2 Later evaluation is honestly retrospective

Revision 8 correctly states that later repository-only evaluation:

- reads the retained primitive;
- reads exact preimages from parent S7;
- recomputes SHA-256 and octet count;
- compares;
- does **not** claim to physically re-observe historical N4a.

That experimental-validity boundary is sound.

### 7.3 S11 is not primitive evidence

The primitive schema contains no predicate-result boolean.

N4a explicitly forbids obtaining the four measured values from a predicate result, and the successor ruling says a later verifier must not trust an S11 `SATISFIED`/`PASS` result as historical event evidence.

Revision 8 keeps S11 in its proper role as a later verification/result record.

## 8. Tier-1 phase and aggregate semantics

### 8.1 Rows 2 and 4

The phase split is conceptually correct:

- **pre-entry:** implementation capability only;
- **generation re-assertion / later repository audit:** retained event evidence plus parent-S7 exact preimages.

The specification expressly prohibits reporting a pre-entry capability PASS as observation of a future N4a event.

The material gap is not phase conflation; it is `R8-R2-F01`'s missing source-continuity proof between the runtime measurement and the retained primitive.

### 8.2 Row 19 / P22

Row 19 remains an aggregate over rows 1–18.

For pre-entry it uses the pre-entry arms of rows 2/4. For generation-specific re-assertion/later audit it uses the same row-1-through-row-18 conjunction while additionally requiring rows 2/4 retained-event arms.

That preserves the existing P22 conjunction rather than weakening it into a smaller generation-only test.

### 8.3 Row 21

Row 21 remains structurally distinct from row 19.

- Row 19 is the P22 aggregate over prerequisite rows 1–18.
- Row 21 is the pre-existing §8.7 / I-9 re-measurement requirement and names no §5.2 predicate.
- Row 21 is deliberately outside P22's capability domain.

Revision 8 does not improperly absorb row 21 into the new phase-aware aggregate.

### 8.4 P23

P23 remains the non-recursive predicate-to-gate coverage closure.

Its domain excludes P23 itself, row 20 names P23, and P22's conjunction excludes the aggregate/closure rows. The new phase wording does not make either predicate self-referential.

## 9. Fail-closed and privacy/reference/retention checks

The Revision-8 subject explicitly fails closed on:

- missing primitive evidence;
- malformed primitive evidence;
- mismatching primitive evidence;
- cross-generation retained evidence;
- mutable-path / TOCTOU inability at N4a;
- signer-input substitution;
- renderer bypass/re-discovery.

The primitive remains a closed five-field object. It adds no raw discovery, path, scratch reference, certificate identity, standalone team identifier, runtime selector, or predicate-result boolean.

The two SHA-256 commitments remain ordinary P20 Mode-A retained-object evidence because their exact S1/S2 preimages are retained in S7. The two octet counts and fixed format discriminator remain retained S9 scalar metadata. No fifth P19 reference class and no third P20 retention mode are introduced.

The complete signed application remains outside tracked retention.

## 10. Experimental-validity boundary

This lane performed only repository/document/static review.

It did **not** establish or claim that:

- N4a occurred;
- N4b occurred;
- a build occurred;
- signing occurred;
- a signed application existed;
- N5 executed;
- any future generation passed;
- any Tier-1 runtime capability exists today.

Revision 8 itself marks the relevant Tier-1 runtime rows `NO` / `NOT_OBSERVED` and states that document checks do not constitute runtime certification.

No runtime evidence is upgraded by this memo.

## 11. Final disposition

```
LANE=R8-R2
ROLE=EVIDENCE_DAG_PREDICATES_TIER1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=R8-R2-F01
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
RUNTIME_EVIDENCE_CLAIMED=NO
IMPLEMENTATION_AUTHORIZED=NO
LIVE_STAGE_B_AUTHORIZED=NO
```

The lane stops at review. No finding was remediated and no implementation/specification/plan/runtime path was modified.
