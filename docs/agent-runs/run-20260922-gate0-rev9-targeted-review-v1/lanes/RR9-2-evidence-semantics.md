# RR9-2 — Independent Evidence-Semantics Review — FINAL

**Lane:** `RR9-2`  
**Role:** `N4A_N4B_N5_S8_EVIDENCE_SEMANTICS`  
**Review subject:** `44efd6276193590f21ad17620ed8e33111ee579a`  
**Review subject spec blob:** `b241a73a80a51ab2bc477dae0730e62beaf8c65f`  
**Branch:** `review/gate0-rev9-r2-evidence-semantics-v1`  
**Verdict:** `BLOCKED`

This is a static, independent review only. It does not implement or remediate the candidate, modify the
specification or a plan, build/sign, run Generation B, run live Stage B, make a provider/model call, or
process protected media. No runtime evidence is claimed.

## 1. Frozen subject and authority verification

Independent GitHub resolution established:

- review subject commit:
  `44efd6276193590f21ad17620ed8e33111ee579a`;
- governed specification blob at that exact subject:
  `b241a73a80a51ab2bc477dae0730e62beaf8c65f`;
- convergence ruling
  `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`:
  blob `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
- owner-delegated direction at
  `review/gate0-rev8-moderator-convergence-v1@94809512f5ff9f4d34d0869a3e25ad6efe75786d`:
  blob `8f1120cca42e3391219b0f221f540823f2a90700`;
- historical B+D1 ruling
  `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`:
  blob `82f035fbe45f4af99a72174b7af7bdb54609789e`.

The lane branch was created from the exact subject. The required in-progress checkpoint was committed after
the first substantive falsification at
`9f1e2894d0009038220f6bf5d4412cdd2bcbd32b`.

## 2. Findings

### RR9-2-F01 — CR-01 continuity gate does not mechanically distinguish measurement origin

**Proposed class:** `MATERIAL_BLOCKER`

**Challenged claim**

CR-01 is closed by the ephemeral
`N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` capability plus Tier-1 row 5.

**Exact repository evidence**

The convergence ruling §4 requires the successor to **mechanically prove same-invocation
N4a-measurement → N4b-serialization continuity**, rejecting recomputation, prior-generation replay,
matching-value injection, and alternate producer/build/runtime sources.

The specification:

- §4.2 states that N4a measures SHA-256 and octet count over the exact immutable S1/S2 objects actually
  handed onward and says the four results are returned only through the verifier-private, single-use,
  current-invocation handle;
- §8.1 says the handle contains exactly those four measurement results, is bound internally to the
  current verifier invocation/generation, has no alternate scalar-input API, and is not retained or a DAG
  node;
- Tier-1 rows 2 and 4 prove that verifier-owned renderer/signer handoff measurement boundaries exist and
  reject substituted handoff objects;
- Tier-1 row 5 requires N4b to accept only the fresh opaque handle, tests S7 recomputation **in N4b**,
  prior-generation handle replay, injected matching scalars/forged handles, and
  producer/build/runtime-adapter sourcing;
- V-10 statically checks that row 5 names the capability and enumerates those four source classes. It does
  not itself observe the causal origin of handle contents.

**Adversarial counterexample / deterministic reasoning**

A candidate implementation can satisfy the written Tier-1 checks while violating the intended historical
source law:

1. N4a performs the real measurements over the exact S1/S2 handoff objects, so rows 2 and 4 pass.
2. N4a discards those four measurement-result scalars.
3. Still inside the same N4a invocation, an internal helper re-reads the same S1/S2 from parent S7, or
   copies values from prior matching retained evidence, and recomputes/obtains equal SHA-256 and octet
   scalars.
4. N4a wraps those replacement scalars in a **fresh**, verifier-private, current-invocation opaque handle.
5. N4b exposes no scalar API, does no S7 recomputation itself, rejects old handle objects and external
   forged handles, consumes the fresh handle once, and serializes it.
6. Because the preimages are equal, the retained primitive also passes later row-2/row-4 equality checks.

The implementation therefore has the required handle **shape, freshness, lifetime and N4b-only input
surface**, yet the serialized scalars are not the actual measurement-operation results whose continuity
CR-01 requires. The normative prose forbids this implementation, but the claimed **mechanical gate** does
not distinguish it from the intended dataflow. That distinction is the point of CR-01.

**Mandatory Target-1 answers**

1. The intended same-measurement requirement is stated normatively, but is **not fully mechanically
   testable by the declared Tier-1 method**.
2. **Yes.** A fresh-looking current-invocation handle can wrap recomputed/replayed equal scalars.
3. Row 5 tests handle/API freshness and N4b source substitution; it does **not mechanically establish the
   origin of the four scalars inside N4a**.
4. Direct producer/build/runtime-adapter channels are forbidden and adversarially named. An **indirect
   internal N4a helper/channel** that repopulates the handle is not distinguished.
5. The handle itself is a legitimate ephemeral control-flow capability. It need not become a sixth
   primitive field or a DAG evidence node.
6. Direct prior-generation **handle-object** replay is tested. Fresh-wrapper replay of identical prior
   scalar values is not mechanically distinguished when S1/S2 are identical.
7. **Yes.** An N4a helper can silently recompute the four values and still present a fresh required handle
   to N4b while satisfying the written row-5 N4b interface checks.
8. No declared Tier-1 test demonstrably distinguishes that fake dataflow from direct construction of the
   handle from the actual measurement-operation results.

**Consequence**

CR-01 is not closed. Because P3a/P3b/P4 later rely on the retained N4a primitive as contemporaneous
event-binding evidence, the spec may not claim that the primitive's **measurement provenance** has been
mechanically gated even though the predicate truth conditions themselves remain unchanged.

**Repair authority**

Repair appears to lie **inside current convergence authority**: CR-01 expressly authorizes mechanical
closure of this exact measurement→serialization continuity problem and expressly forbids requiring a new
DAG node. No new owner architecture decision is identified by this lane. This review does not prescribe
the repair.

---

### RR9-2-F02 — P7 points to the wrong internal section for the B1 normative constant

**Proposed class:** `NONBLOCKING`

**Challenged claim**

The Revision-9 candidate has fully repaired its internal normative references around P7/B1.

**Exact repository evidence**

- Predicate P7 at subject-spec line 486 says
  `sha256(S8_VERIFIER_EXTRACTION_BYTES)` equals “the normative constant of §10.3”.
- The B1 model and literal normative constant are under
  **§10.2, “B1 model and the shape-versus-provenance limit”** (heading at line 1102).
- §10.3 is instead **“The supported owner-binding claim”** (heading at line 1115) and does not define the
  B1 constant.
- §8.4 correctly points its B1 equality to §10.2.

**Adversarial counterexample / deterministic reasoning**

This is a deterministic stale cross-reference, not a semantic alternative B1. A literal section-local
resolver following P7 lands on a section with no B1 constant.

**Consequence**

The pointer is wrong, but the B1 truth condition is still uniquely and explicitly frozen in §10.2 and
Tier-1 row 7 still requires digest equality on retained S8. The defect does not create a demonstrated
false-PASS path or weaken the two-surface evidence law, so this lane classifies it nonblocking.

**Repair authority**

This appears inside the already-authorized CR-02 stale-reference closure scope. No new architecture
decision appears necessary. This review does not edit it.

## 3. CR-05 / AD-R8-01 — N5/S8 two-surface review

**Result: `CLOSED` on static specification semantics.**

The joins are internally coherent:

- execution ordering is `N4a ≺ N4b ≺ N5`;
- §4.2 explicitly keeps the verifier-owned sealed signed application alive and under verifier control
  through N5;
- N4b's creation of durable commit B does not replace or consume that transient application;
- P6 names exactly one lawful event-time operational subject: the verifier-owned, generation-scoped
  transient signed application produced by the current N4a lifecycle;
- P6 and Tier-1 row 6 reject caller/producer selection, alternate bundle substitution, and B-path
  reconstruction as an operational subject;
- B is consistently described as the durable privacy-reduced projection / identity anchor, **not** an
  operational `codesign` subject;
- P7 evaluates B1 on exact S8 captured from the lawful transient subject; later B1 re-measurement hashes
  the retained exact S8 bytes in S13 with no `codesign` re-execution;
- P8 and §8.4 require exact S8 byte retention into S13 and keep parsed S8↔embedded-payload equality
  separate from byte identity;
- §9.6 makes S8 an explicit added path in S13;
- the payload→S8 transform remains explicitly OPTIONAL / EXTRA / NON_LOAD_BEARING and is not a gate;
- full signed-application tracked retention remains prohibited; the transient app may be discarded after
  N5 completes its required observations.

No reviewed prose still claims that operational `codesign` runs against B alone.

## 4. P3a / P3b / P4 and P5a/P5b/P6/P7/P8 truth preservation

### P3a / P3b / P4

**Result: `PRESERVED` as predicate truth conditions.**

- P3a still requires that the renderer consumed exact frozen S1 and nothing else.
- P3b still starts from the bound exact S1 and requires its effective write root to agree with S3 from the
  same parent S7 under the unique-resolution / provenance-token law.
- P4 still requires the exact signer-handoff entitlement bytes to equal S2 byte-for-byte **and** requires
  the P3a renderer-input binding.
- Later repository equality is explicitly described as re-evaluation of retained contemporaneous
  evidence, **not** physical re-observation of historical N4a.
- Final-output equality is explicitly insufficient as handoff evidence.
- S11 predicate results remain result records, not primitive evidence.

F01 does not mean these truth conditions were textually weakened; it means their newly claimed
measurement-provenance enforcement is not yet mechanically closed.

### P5a/P5b/P6/P7/P8 interaction

Apart from F02's stale section pointer, the interaction is coherent:

- P5a freezes B as an additive privacy-reduced projection and re-reads its members;
- P5b places post-creation B commit/tree/member identities forward in S10;
- P6 owns event-time subject provenance and does not substitute B for the transient app;
- P7 owns byte-exact B1 at N5 and later over retained S8;
- P8 owns exact-S8 retention and parsed payload equality without making the optional transform
  load-bearing.

## 5. Independent graph consequence

**Derived edge count: `28`.**

The subject's `TABLE-EDGES` was mechanically recounted as 28 rows. Every row satisfies
`CONSUMER_RANK > CONSUMED_RANK`; there are no self edges and no duplicate ordered pairs. The declared
same-rank non-edge set remains exactly
`{S1~S3, S1~S4, S3~S4}`.

Under §4.3's own graph law, an edge means that a retained artifact consumer's bytes/identity depend on a
retained artifact producer's bytes/identity. Execution order and transient operational causality are
separate relations.

Under AD-R8-01:

- S8 does **not** derive its exact bytes from B/S9;
- S8 is captured by N5 from the transient N4a signed application;
- that transient application is intentionally not a retained S-node;
- N4b must precede N5, but that execution order does not create a dependency edge;
- S8 remains non-orphaned: it retains its existing S2 identity relation and is consumed by S11/S12/S10
  and packaged into S13.

Therefore deletion of Revision-8's
`S8 ⟸ S9 / DERIVES_FROM` is semantically correct for the declared artifact-DAG model. Adding that edge
back would incorrectly collapse the durable B surface into the event-time operational surface. No
replacement retained-artifact edge is required by the two-surface design, and a new transient-app S-node
would exceed the explicit “no new DAG node” convergence authority.

For historical comparison, the certified Revision-7 graph had 28 edges including `S8 ⟸ S9`; the
B+D1 successor added `S9 ⟸ S1`; failed Revision 8 therefore had 29; Revision 9 removes the now-invalid
`S8 ⟸ S9`, returning the independently justified count to 28.

## 6. Tier-1 phase discipline

Rows 2, 4, 5, 6, 7, 19 and 21 were reviewed together.

- Rows 2 and 4 expressly label pre-entry results as **capability** and say they do not establish that a
  future N4a event occurred.
- Generation-specific re-assertion/later audit for rows 2 and 4 requires the generation's own S9 primitive
  plus parent-S7 preimages; missing/malformed/mismatching/cross-generation evidence fails closed.
- Later repository audit is repeatedly distinguished from physical re-observation of historical N4a/N5.
- Row 5 is genuinely included in the Tier-1 prerequisite domain, but F01 shows its claimed mechanical
  continuity proof is incomplete at the measurement-origin layer.
- Row 6 correctly gates the current N4a lifecycle's transient N5 subject.
- Row 7 later re-measures only retained S13 S8 bytes with `codesign` unavailable.
- P22 remains the conjunction of capability rows 1–18, with explicit phase-aware treatment of rows 2/4.
- Row 21 is intentionally outside P22 because it is a later retained-evidence re-verification requirement
  of §8.7/I-9 rather than a §5.2 predicate/capability prerequisite.
- The spec expressly prohibits substituting a capability result for missing generation event evidence.

The phase model is therefore preserved except for the F01 hole in row-5 measurement-origin testability.

## 7. Static-only evidence state

This review observed specification text, repository objects, authority blobs, table structure and branch
ancestry only. It did **not** observe:

- an actual continuity handle;
- an actual N4a build/sign handoff;
- an actual N5 `codesign` extraction;
- an actual current S8 generation;
- Generation B;
- live Stage B;
- a provider/model invocation;
- protected-media processing.

Those runtime states remain unclaimed. `NOT_OBSERVED` is not promoted into an evidence class or a
runtime PASS.

## 8. Final lane disposition

- `LANE_VERDICT = BLOCKED`
- material blocker: `RR9-2-F01`
- nonblocking finding: `RR9-2-F02`
- architecture-decision finding: none
- `DERIVED_EDGE_COUNT = 28`
- `N4A_N4B_CONTINUITY_CLOSED = NO`
- `N5_S8_SUBJECT_CLOSED = YES`
- `P3A_P3B_P4_PRESERVED = YES`
- full-app retention remains unauthorized
- no runtime evidence is claimed

The blocker is a failure of **mechanical evidence-provenance closure**, not a request to widen architecture.
