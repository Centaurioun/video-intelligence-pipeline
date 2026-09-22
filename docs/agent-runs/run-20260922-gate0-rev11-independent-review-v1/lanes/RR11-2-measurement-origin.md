# RR11-2 — Independent Measurement-Origin / Oracle-Isolation Review

**Lane:** `RR11-2`  
**Role:** `MEASUREMENT_ORIGIN_ORACLE_ISOLATION`  
**Review subject:** `11f210a59175bc351aab766ba1a78a8035bdb72b`  
**Review subject spec blob:** `5808c520de1dbdd7a8823381abe1ce98b1cb7752`  
**Revision-11 ruling blob:** `699fa924bdd9a5a229b44e96e7c9d56aa5728958`  
**Moderator convergence blob:** `8003799e84682e11945b48dd6c2ad7d350c4d59c`  
**Branch:** `review/gate0-rev11-r2-measurement-origin-v1`  
**Verdict:** `BLOCKED`

This lane is review-only. It does not implement or remediate the candidate, mutate the specification,
ruling or plan, build/sign, execute Generation B, execute live Stage B, invoke any provider/model, or touch
protected media. No runtime evidence is claimed.

## 1. Frozen-subject and authority verification

Independent repository resolution established:

- review subject commit:
  `11f210a59175bc351aab766ba1a78a8035bdb72b`;
- governed Revision-11 specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`,
  blob `5808c520de1dbdd7a8823381abe1ce98b1cb7752`;
- Revision-11 successor ruling:
  `docs/gates/gate0/rulings/2026-09-22-rev10-independent-review-remediation-design-ruling.md`,
  blob `699fa924bdd9a5a229b44e96e7c9d56aa5728958`;
- owner-delegated moderator convergence:
  blob `8003799e84682e11945b48dd6c2ad7d350c4d59c`;
- failed Revision-10 RR10-2 memo:
  blob `88f85a9ee96e64b1f610bd3f4e44e20a0422abec`;
- frozen recovery implementation plan remains:
  blob `827ad4e19f56812562dc93376a36f33204800a8d`.

The review branch was created from the exact subject. Before this memo was written,
subject-to-branch comparison was `identical` (ahead 0 / behind 0 / no changed paths).

## 2. Review standard

The relevant Revision-10 findings were:

- `RR10-2-F01`: the sentinel could prove only the test-exercised post-measurement path; production
  could use a different return-to-capability path.
- `RR10-2-F02`: the oracle was normatively test-only, but production activation surfaces were not
  mechanically closed.
- `RR10-2-NB01`: one-shot capability copies/reuse were normatively forbidden but incompletely exercised.

The moderator required Revision 11 to bind the oracle test to the exact production boundary/call site/core,
limit substitution to the leaf primitive, mechanically close production oracle activation surfaces, and
exercise copy/reuse falsifiers.

This review accepts no statement of "same path" merely because it is prose. The question is whether the
Tier-1 obligation is implementable as a mechanical check and whether a conforming-looking false PASS still
exists within the governed implementation/interface boundary.

## 3. Findings

### RR11-2-F01 — Production oracle-unreachability inspection omits programmatic production selector interfaces

**Class:** `MATERIAL_BLOCKER`

**Challenged claim**

Revision 11 claims closure of `RR10-2-F02`: the sentinel/oracle is mechanically unreachable from
production and Generation-B production code cannot activate a substitute measurer.

**Exact specification / ruling evidence**

Revision-11 ruling DR11-04 says:

- the oracle implementation is test-surface only;
- production `src/` and `scripts/` expose no selector through CLI, environment, artifact/schema,
  runtime-policy, producer, build/runtime-adapter or feature/config switches;
- Tier-1 may monkeypatch only the governed leaf primitive;
- Generation-B production configuration cannot select another measurer.

Specification §8.1 repeats those named activation surfaces and says Tier-1 enumerates/inspects all of them.
`TABLE-TIER1-GATE` row 5 requires enumeration of production
CLI/env/artifact-schema/runtime-policy/producer/build-adapter/feature-config surfaces.
V-10 checks that those obligations are present.

The specification also has the stronger normative sentence that production `src/` / `scripts/`
must expose no oracle/measurer selector. The defect is that the Tier-1 negative-inspection domain is then
mechanically enumerated only by the named configuration/data surfaces above; it does not explicitly include
production callable/API signatures, dependency-injection parameters, factories/registries, setter hooks,
module-loader/import hooks, or production import reachability of test-only implementations.

**Adversarial construction**

A candidate can satisfy every explicitly enumerated Tier-1 activation-surface check while leaving a
governed production interface capable of selecting a substitute measurer:

1. The exact production N4a boundary and its post-return core are shared correctly.
2. The ordinary Generation-B script exposes no CLI option, environment variable, artifact/schema field,
   runtime-policy field, producer field, build/runtime-adapter setting or feature/config switch for the
   oracle.
3. The sentinel implementation remains physically under the test surface.
4. Production `src/` nevertheless exposes a programmatic interface such as a callable
   `set_measurement_primitive(fn)`, `measure_and_handoff(..., measurer=...)`, or a generic
   measurer factory/registry that accepts a caller-supplied implementation.
5. A production caller can therefore activate a substitute measurer without changing source code and
   without using any of the enumerated configuration/data surfaces. If the test package is importable in
   the execution environment, that same governed interface can receive the test oracle; equivalently, it
   can receive another oracle-equivalent callable returning non-content values.
6. Row 5's explicit CLI/env/schema/policy/producer/build-adapter/feature-config scans can all report clean.
   Same-core and leaf-only sentinel tests can also pass.
7. Production oracle/substitute activation is nevertheless reachable through the production callable
   interface.

This does **not** rely on arbitrary malicious Python source modification. It uses an intentionally exposed
production interface, which is inside the governed implementation/interface boundary requested by this
review.

Environment-controlled imports and feature flags are already covered by Revision 11. Mere theoretical
ability to edit Python is not a finding. The false PASS is specifically the omitted programmatic selector
surface.

**Consequence**

`ORACLE_PRODUCTION_UNREACHABLE` cannot be marked YES mechanically. The stronger normative prohibition is
present, but the Tier-1 negative inspection can pass without inspecting a production DI/factory/registry/
setter/import-selector interface. Therefore `RR10-2-F02` is not fully closed at the mechanical-proof
layer.

This finding does **not** reopen same-production-core closure, leaf-only test substitution, P3a/P3b/P4
truth conditions, or capability/event separation.

**Whether current authority can repair it**

**YES.** The defect is within the already-selected DR11-04 / AD-R9-01 production-unreachability objective.
No new retained witness, DAG node, primitive field, runtime nonce, cryptographic attestation, C² amendment,
or new architecture choice is shown necessary by this review.

This lane does not prescribe remediation.

## 4. Target A — same production core

**Result: CLOSED by the Revision-11 specification obligation.**

Revision 11 now supplies an implementable mechanical Tier-1 obligation rather than only a semantic
statement:

- §8.1 requires exactly one production measure-and-handoff boundary entry point;
- each exact S1/S2 handoff has one governed leaf measurement call site;
- test and production invoke the same boundary, exact call site and post-return code identity;
- the test may not replace the handoff object, boundary, post-return core or capability constructor;
- post-return control/data flow may not branch on test/oracle/measurer/environment/build/provider/
  runtime-adapter/config/helper discriminators;
- alternate scalar source, recomputation, metadata interception and second constructor are forbidden;
- Tier-1 must mechanically prove same-code identity;
- mutation/falsifiers for production/test split, post-return recomputation and alternate scalar helper must
  fail;
- row 5 binds those requirements to the required Tier-1 machine check and V-10 requires the obligation to
  remain explicit.

Adversarial disposition:

| Attack | Result |
|---|---|
| hidden test-only branch after primitive return | mechanically prohibited; split mutation must fail |
| measurer-implementation/type dispatch | explicitly prohibited after return |
| compile-time test specialization | same-code identity + build-feature discriminator prohibition |
| monkeypatch beyond leaf | explicitly outside the permitted test seam; core/constructor cannot be swapped |
| same entry point but divergent wrapper internals | post-return code identity + split/helper falsifiers |
| production-only recomputation helper | explicit recomputation/alternate-helper prohibition + mutation |
| test forwards sentinel while production uses content hash | production/test split + recomputation falsifiers |
| second governed measurement call site for one handoff | violates one-call-site-per-handoff requirement |
| dynamically selected helper after return | helper discriminator/alternate-helper prohibition |

The future implementation still has to instantiate these obligations with a real named command and
reviewable structural/dynamic checks; Revision 11 does not claim that implementation exists today.

## 5. Target B — leaf-only substitution

**Result: CLOSED by the Revision-11 specification obligation.**

§8.1 fixes the test seam to the leaf internal measurement primitive at the exact production call site.
The exact immutable handoff object, production boundary, call site and post-return core remain unchanged.
The test may not swap the capability constructor. §8.2 says test instrumentation changes only leaf returns.

Accordingly, a harness that patches capability construction, swaps the boundary/core, injects the sentinel
downstream of the governed measurement call, or replaces the handoff object is non-conforming and row 5's
same-code/call-site obligation must reject it.

This conclusion concerns the test substitution seam itself. Finding `RR11-2-F01` separately concerns a
production-exposed programmatic selector that is outside the current negative-inspection enumeration.

## 6. Target C — production unreachability

**Result: NOT CLOSED.**

The named external/configuration activation surfaces are materially improved and are explicitly inspected:

- CLI;
- environment;
- artifact/schema;
- runtime-policy;
- producer;
- build/runtime-adapter;
- production feature/config.

Environment-driven implementation import, ordinary feature flags and config objects carrying measurer
identity are within that named domain and must fail.

However, `RR11-2-F01` shows a programmatic production-call interface / DI / factory / registry / setter
surface that can remain outside the enumerated mechanical scan. Therefore the overall production
unreachability claim remains blocked.

## 7. Target D — one-shot capability

**Result: CLOSED.**

Revision 11 now makes the consumption law explicit:

- N4b accepts only the fresh capability from the immediately preceding production boundary;
- all references/copies share one consumption state;
- exactly one use may succeed;
- duplicate/current copy fails;
- second use after success fails;
- stale duplicate after original consumption fails;
- row 5 also rejects prior replay and forged capability.

This mechanically closes the original `RR10-2-NB01` gap. A copied value cannot lawfully create two
independently consumable capabilities. The immediate-predecessor/invocation-bound rule excludes both
prior-invocation and prior-generation replay; row 5's replay falsifier applies to that freshness law.

## 8. Target E — P3a / P3b / P4 preservation

**Result: PRESERVED.**

Direct failed-Revision-10 versus Revision-11 row comparison found the P3a, P3b and P4 predicate rows
byte-identical.

The preserved truths are:

- **P3a:** renderer consumed exact frozen S1; later equality only re-evaluates the retained N4a commitment
  and does not physically re-observe the historical event.
- **P3b:** effective write root is derived from the P3a-bound exact S1 and compared with same-S7 S3 under
  the existing root/provenance law.
- **P4:** exact signer-handoff bytes equal frozen S2 and the P3a renderer binding is also required; final
  signed-output equality alone is insufficient.

Later retained equality remains reconstruction/audit rather than historical-event observation.

S11/P9 remains a result surface and is explicitly never primitive event evidence or expected-policy input.

## 9. Target F — capability versus event

**Result: NO CONFLATION.**

Revision 11 explicitly states that:

- the authoring/review phase executed no N4a, N5, build/sign, Generation B or live Stage B;
- Tier-1 sentinel success proves implementation capability only;
- pre-entry capability PASS is not evidence that a future N4a event occurred;
- generation/later checks require the generation's own retained S9 + parent S7 where event evidence is
  required;
- S11 records results, not primitive event evidence.

The sentinel therefore proves no actual Generation-B N4a, signer handoff, S9 event, or N5 extraction.

## 10. Closure disposition

Original Revision-10 findings:

- `RR10-2-F01` — **CLOSED** by the Revision-11 same-production-core / exact-call-site / mutation
  obligations.
- `RR10-2-F02` — **NOT CLOSED** because the negative inspection omits programmatic production selector
  interfaces; see `RR11-2-F01`.
- `RR10-2-NB01` — **CLOSED** by shared consumption state plus explicit copy/reuse falsifiers.

No architecture-decision finding is raised.

## 11. Evidence-state honesty

This lane observed repository text, immutable blobs, commit ancestry/diffs and specification/ruling
semantics only. It did not observe or execute:

- an implemented oracle;
- an implemented production continuity capability;
- N4a renderer/signer handoff;
- N5 `codesign` extraction;
- Generation-B S9;
- build/sign;
- live Stage B;
- provider/model activity;
- protected media.

No runtime `MEASURED` claim is made from this review.

## 12. Terminal disposition

`LANE_VERDICT = BLOCKED`

Material findings:

- `RR11-2-F01`

Nonblocking findings:

- `NONE`

Architecture-decision findings:

- `NONE`

Closure summary:

- `SAME_PRODUCTION_CORE_CLOSED = YES`
- `LEAF_ONLY_SUBSTITUTION_CLOSED = YES`
- `ORACLE_PRODUCTION_UNREACHABLE = NO`
- `ONE_SHOT_CAPABILITY_CLOSED = YES`
- `P3A_P3B_P4_PRESERVED = YES`
- `CAPABILITY_EVENT_CONFLATION = NO`
- `RUNTIME_EVIDENCE_CLAIMED = NO`
