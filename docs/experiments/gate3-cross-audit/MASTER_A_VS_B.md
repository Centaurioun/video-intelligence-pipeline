# Gate 3 Cross-Audit — Master Sealed Baseline: Candidate A vs Candidate B

**Audit role:** Context-Rich Master Auditor  
**Audit scope:** frozen Candidate A vs frozen Candidate B  
**Owned audit branch:** `audit/gate3-master-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Candidate A implementation:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Candidate A freeze record:** `762d84fbf856d847993846a62ff7901433739f62`  
**Candidate B implementation:** `5a983d1487a879751b594fb59d53a317614d8092`  
**Candidate B freeze record:** `6d954fd311031939acd3047fb7a456a26bc0cd88`  
**Master A-only audit commit:** `f71805b4d4f4543ce544c360cc66a72aae5ac806`  
**Master B-only audit commit / comparison parent:** `465f933a5c5ac0325a05a636f7905f13713a6591`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  
**Provisional comparison disposition:** `COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

## 1. Sealed-independence statement

This is the third and final Master **sealed baseline** report. It compares the two frozen candidates using only:

- Candidate A and its freeze record;
- Candidate B and its freeze record;
- the Master Auditor's own A-only and B-only reports;
- governing Gate-3 authority, approved design/plan, canonical contracts and historical certified repair evidence that predates the candidates.

No Cold Code Auditor branch, report, conclusion, count, disposition or comparison was inspected or used. This report therefore completes the Master baseline triple without cross-auditor contamination.

The comparison is deliberately asymmetric in role, not in rigor. Candidate A is the reuse-first full-system substrate. Candidate B is an authorized targeted challenger and is **not** scored down for omitting unrelated Tasks 1–38 surfaces.

## 2. Comparison method and interpretation

Each load-bearing surface receives exactly one provisional annotation:

- `A_STRONGER`
- `B_STRONGER`
- `COMPLEMENTARY`
- `BOTH_DEFICIENT`
- `RUNTIME_UNRESOLVED`

Where B contributes under `B_STRONGER` or `COMPLEMENTARY`, its preferred adoption mode is one of:

- `DIRECT_ADOPTION_CANDIDATE`
- `ADAPT_BEFORE_INTEGRATION`
- `TEST_ONLY_ADOPTION`
- `DESIGN_GUIDANCE_ONLY`

These labels are audit annotations only. They are not canonical evidence classes and are not final reconciliation decisions.

The decisive standard is governing authority and falsifiable evidence, not branch size, test count, agent confidence or implementation elegance.

## 3. Executive conclusion

The candidates are not substitutes. The efficient composition is:

1. **retain Candidate A as the only viable full-system base;**
2. surgically repair Candidate A's statically demonstrated contract failures;
3. import selected Candidate-B adversarial tests and fail-closed timing ideas where they materially strengthen A;
4. adapt, rather than blindly copy, B's receipt/run-manifest helpers because their own baseline audit identified incomplete canonical binding;
5. implement fresh repairs where neither candidate closes the authority gap;
6. only after static repair, spend target-Mac/FFmpeg validation budget.

Candidate B materially improves the evidence picture on unsupported timing, B2 adversarial verification, M-8 mutation coverage, receipt stream/digest checks and run-manifest durability. It does **not** solve Candidate A's source-frame ordinal semantics, T10 mapping exactness, schema conformance, edit-plan linkage, interval comparability, technical-QC coverage, synthetic render round-trip or full M3 chain.

Therefore the provisional direction is:

## `COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

This does not authorize creation of a hybrid branch and is not final reconciliation.

---

# 4. Surface-by-surface comparison matrix

| Surface | Annotation | A state | B state / role | Preferred composition |
| --- | --- | --- | --- | --- |
| A. Source-native temporal representation | `COMPLEMENTARY` | Full Gate-3 PTS/refinement/tail substrate exists, but reordered-timing semantics are unsafe. | Narrow byte-opening measurement is intentionally fail-closed for unsupported timing. | Keep A substrate; port B's fail-closed measurement policy as `ADAPT_BEFORE_INTEGRATION`. |
| B. `source_frame` presentation ordinals / duplicate retention | `BOTH_DEFICIENT` | A emits/verifies PTS ticks while calling the domain `source_frame`; duplicate ordinal identity is not represented. | B does not implement source-frame refinement/ordinal semantics. | Fresh canonical repair required; neither candidate supplies it. |
| C. PTS vs DTS / `ctts` / reordered streams | `B_STRONGER` | A treats cumulative `stts` timing as PTS without `ctts`/DTS/reorder evidence. | B rejects `ctts`, edit-list origin and ambiguous multi-track cases instead of overclaiming presentation PTS. | Port fail-closed behavior/tests as `ADAPT_BEFORE_INTEGRATION`; later deterministic support may replace rejection. |
| D. VFR classification | `COMPLEMENTARY` | A carries T7 measured-span logic in the full system. | B independently remeasures named bytes, preserves the one-tick rule and adversarially tests the diagnostic discriminator. | Keep A canonical path; port B adversarial cases as `TEST_ONLY_ADOPTION`. |
| E. B2 discriminating-fixture authority | `B_STRONGER` | A already closes the original caller-authored VFR-string exploit, but its wider timing parser still overclaims unsupported timing. | B has strong named-byte remeasurement, path-required fail-closed behavior and exact wrong-byte/tamper probes. | Port B attack matrix and stricter fail-closed timing as `TEST_ONLY_ADOPTION` plus selected adapted code. |
| F. T10 mapping exactness | `BOTH_DEFICIENT` | A can label zero-residual non-exact transforms `exact`. | B intentionally does not implement mapping. | Fresh repair in A required: exact-rational transform eligibility AND zero residual. |
| G. Ingress / M-8 constraints | `COMPLEMENTARY` | A contains the full ingress/downgrade/original-claim machinery and known M-8 hardening. | B independently reproduces the six certified malformed-field cases plus bool endpoints in a narrow validator. | Retain A engine; port B mutation battery as `TEST_ONLY_ADOPTION`, adapt validator only where it strengthens A. |
| H. Evidence-class and downgrade preservation | `A_STRONGER` | A preserves original claims and Gate-3 ingress policy axes. | B only validates the constrained-field seam and does not implement the full disposition model. | Keep A; use B only as negative-test input. |
| I. Source digest / revision / stream binding | `COMPLEMENTARY` | A has revision/digest/tail/stream concepts in the full chain, including source-byte remeasurement. | B adds explicit receipt-side digest/subject/observation/stream mismatch checks. | Keep A structure; port B checks with canonical attestation cross-binding as `ADAPT_BEFORE_INTEGRATION`. |
| J. Verifier independence and attestation provenance | `BOTH_DEFICIENT` | A has a separate verifier and structural entry-point distinctness, but omits frozen runtime identity/self-check provenance. | B reinforces entry-point/subject binding but does not validate/cross-bind the complete frozen verifier-attestation representation. | Build one canonical validator from authority; reuse specific checks, not either implementation wholesale. |
| K. Receipt claimability and exact candidate/run binding | `BOTH_DEFICIENT` | A can become claimable with arbitrary/unbound candidate SHA and caller-supplied pass count. | B strengthens evidence binding but does not bind exact candidate SHA or authoritative run result and has no canonical receipt CLI. | Fresh receipt repair required; B contributes checks only. |
| L. Run-manifest durability and attribution | `COMPLEMENTARY` | A has an actual runner/manifest but weak immutable attempt identity and incomplete load-bearing digests. | B has atomic persistence and explicit staging-set helper but no canonical runner/staging operation. | Retain A runner; integrate B persistence idea and repair attempt/output attribution as `ADAPT_BEFORE_INTEGRATION`. |
| M. Schemas / normative conformance tests | `A_STRONGER` | A owns schemas but materially thinned Appendix-A conformance and has schema drift. | B does not own canonical schemas. | Repair A against normative Appendix A; B has no direct code contribution. |
| N. Editorial decision / edit-plan binding | `A_STRONGER` | A implements the subsystem but fails to prove binding eligibility and exact decision→refinement linkage. | B out of scope. | Repair A plan boundary; no B substitution. |
| O. Placement / no-overlap / timeline semantics | `A_STRONGER` | A implements timeline/placement, though overlap is helper-level and relation comparability is weak. | B out of scope. | Repair A invariants/comparability; no B substitution. |
| P. Technical QC consumption | `A_STRONGER` | A implements QC but permits partial attestation coverage of support refs. | B out of scope except upstream receipt checks. | Repair A to require complete/per-check verified support coverage. |
| Q. Synthetic render and round-trip | `A_STRONGER` | A has a synthetic render stub but materially reduced the normative mapping/round-trip contract. | B out of scope. | Restore Task-35 contract in A/fresh code; B contributes nothing directly. |
| R. End-to-end M3 synthetic chain | `A_STRONGER` | A has the only end-to-end substrate, but its Task-36 path stops before required placement/render/QC/attested consumption. | B intentionally not full-system. | Restore full chain on A base. |
| S. Resource lease / concurrency / disk / wall clock | `RUNTIME_UNRESOLVED` | A implements lease/serial runner and has predecessor Linux evidence, not target-Mac proof. | B does not implement full runner/resource layer. | Keep A static design; validate exact repaired candidate on target Mac before certification. |
| T. Maturity/non-claims and synthetic-only boundaries | `COMPLEMENTARY` | A preserves `M1_CONTRACTED` and synthetic-human/non-production boundaries. | B independently preserves the same non-widening boundaries. | Retain A enforcement; B acts as independent confirmation (`DESIGN_GUIDANCE_ONLY`). |

## Matrix counts

- `A_STRONGER`: **7**
- `B_STRONGER`: **2**
- `COMPLEMENTARY`: **6**
- `BOTH_DEFICIENT`: **4**
- `RUNTIME_UNRESOLVED`: **1**

Total surfaces: **20**.

---

# 5. Candidate-A blocker → Candidate-B contribution map

Candidate A's four baseline blockers were compared explicitly.

| Candidate-A blocker | B closure state | Comparison finding | Integration direction |
| --- | --- | --- | --- |
| A-BLK-1 — `source_frame` is PTS ticks rather than presentation ordinals | `NOT_ADDRESSED_BY_B` | B does not implement source-frame C2 or duplicate-retained presentation ordinal identity. | Fresh repair required on A base. |
| A-BLK-2 — no trustworthy reordered/`ctts` presentation-PTS path | `PARTIALLY_CLOSED_BY_B` | B demonstrates the safe immediate policy: reject `ctts`, edit-list origin and ambiguous multiple timing tracks rather than relabel decode timing. It still does not implement T8 DTS/reorder support or canonical source-frame integration. | Port fail-closed policy/tests now; deterministic presentation support can remain later work. |
| A-BLK-3 — receipt not bound to exact candidate/run | `PARTIALLY_CLOSED_BY_B` | B improves subject/digest/stream/entry-point checks and run-manifest persistence, but does not bind exact candidate SHA or derive pass from authoritative run evidence. | Fresh canonical receipt/run binding using selected B checks. |
| A-BLK-4 — Task35/36 render round-trip/full chain reduced away | `NOT_ADDRESSED_BY_B` | B is intentionally not a render/end-to-end implementation. | Restore Tasks 35–36 on A base/fresh repair. |

**Blocker closure summary:**

- `CLOSED_BY_B`: **0**
- `PARTIALLY_CLOSED_BY_B`: **2**
- `NOT_ADDRESSED_BY_B`: **2**
- `B_INTRODUCES_DIFFERENT_RISK`: **0 blocker-level cases**
- `RUNTIME_DECISION_REQUIRED`: **0 blocker-level cases before repair**

None of Candidate A's four blockers may be declared statically closed merely by copying Candidate B wholesale.

---

# 6. Candidate-A major/minor findings against B

## A-MAJ-1 — T10 exactness

`NOT_ADDRESSED_BY_B`. Repair A/fresh code.

## A-MAJ-2 — schema/conformance thinning

`NOT_ADDRESSED_BY_B`. Restore normative Appendix-A schemas/tests on A base.

## A-MAJ-3 — edit-plan binding

`NOT_ADDRESSED_BY_B`. Repair A/fresh code.

## A-MAJ-4 — overlap/duplicate relation comparability

`NOT_ADDRESSED_BY_B`. Repair A/fresh code.

## A-MAJ-5 — technical-QC partial attestation coverage

`NOT_ADDRESSED_BY_B` at QC layer. B receipt checks are useful upstream but do not cure QC consumption semantics.

## A-MAJ-6 — verifier/certification provenance

`PARTIALLY_CLOSED_BY_B`. B reinforces subject/digest/stream/entry-point checks, but B's own attestation validation is incomplete. Build the canonical verifier-attestation validator from the frozen §11 representation and port the useful checks.

## A-MAJ-7 — run-manifest attempt/output traceability

`PARTIALLY_CLOSED_BY_B`. B's atomic persistence/staging helper fixes durability intent but not A's hard-coded attempt/idempotency identity or incomplete load-bearing digest set.

## A-MIN-1 — no-overlap helper rather than plan invariant

`NOT_ADDRESSED_BY_B`.

## A-MIN-2 — unchecked pre-revision `supersedes`

`NOT_ADDRESSED_BY_B`.

---

# 7. Candidate-B adoption map

| B contribution | Recommendation | Reason |
| --- | --- | --- |
| `ctts` / edit-list / ambiguous multi-track fail-closed tests | **retain/port tests** | Directly defeats A's unsafe presentation-PTS overclaim without inventing unsupported support. |
| Narrow fail-closed measurement behavior | **port concept with stronger canonical binding** | Good immediate safety rule; B parser itself is not a general stream-selection implementation. |
| B2 wrong-bytes / VFR-string / invented-digest / absent-path matrix | **port tests** | High-value adversarial coverage; add the required production-caller-shaped receipt attack. |
| Mandatory naive-FPS-vs-enumerated-PTS discriminator | **port tests + diagnostic concept** | Directly guards the project's central no-nominal-FPS invariant. |
| M-8 six-mutation battery + bool endpoint | **port tests** | Independent reproduction increases confidence and catches future regression. |
| M-8 standalone validator | **adapt before integration** | Useful constraints, but canonical A ingress owns full reject/downgrade/original-claim semantics. |
| Receipt digest/subject/stream checks | **port concept with stronger canonical binding** | Valuable, but must sit behind complete frozen verifier-attestation validation and exact run/candidate binding. |
| Entry-point distinctness helper logic | **port concept with stronger canonical binding** | Identity must come from/cross-bind the canonical attestation, not split authority channels. |
| Atomic run-manifest persistence | **adapt before integration** | Correct durability primitive; integrate with canonical schema, unique attempts, load-bearing digests and actual staging/commit. |
| `durable_artifact_paths()` staging list | **design guidance only unless wired to real staging** | A list is not evidence that Git persisted it. |
| General production ISO-BMFF parser | **reject as general solution** | Candidate B explicitly does not support that role. |
| Candidate B namespace as alternate Gate-3 base | **reject** | Challenger is targeted evidence, not a complete implementation. |

---

# 8. Provisional composition blueprint

## 8.1 Reusable Candidate-A substrate to retain

Retain the Candidate-A base architecture and modules that are not implicated in a demonstrated defect, including:

- Gate-3-local package organization and import isolation;
- exact rational/time-base primitives, with `TimeBase(1, media_timescale)` semantics;
- PTS table and ordinary source-PTS refinement for the supported non-reordered subset;
- tail/source-digest/stream remeasurement model, subject to selected-parser hardening;
- ingress disposition/original-claim preservation framework;
- pre-revision/request record architecture, with the `supersedes` check repaired;
- editorial decision/presentation-manifest structure;
- timeline/placement substrate, after binding/no-overlap hardening;
- synthetic-human/non-real-authority barriers;
- separate verifier entry point;
- resource lease/serial-runner structure;
- synthetic fixture recipes/generator where compatible with restored normative tests;
- maturity and non-claim boundaries.

## 8.2 Candidate-A code requiring repair before runtime certification

1. **Source-frame:** implement true 0-based presentation-order ordinal endpoints with duplicates retained and independent verifier re-derivation.
2. **Container timing:** reject unsupported reorder/`ctts`/edit-list/multi-stream timing until deterministically supported; connect T8/DTS logic if support is added.
3. **T10 mapping:** exact requires exact-rational transform **and** zero validated residual.
4. **Receipt/run binding:** require exact candidate commit/tree, persisted authoritative run manifest, actual suite outcome and evidence attempt identity; reject `UNBOUND`/caller pass scalars.
5. **Verifier attestation:** restore complete frozen §11 representation, runtime identity, canonical-contract self-check and consistent identity cross-binding.
6. **Schemas/tests:** restore normative Appendix-A schema shapes and conformance matrix.
7. **Edit plan:** require binding-eligible refinements and exact decision→refinement linkage.
8. **Relations:** prove revision/stream/domain/time-base comparability before duplicate/overlap Match relations.
9. **QC:** all evidence consumed for technical PASS must be admissibly covered, not merely intersect one attested ref.
10. **Run manifest:** unique attempt identity distinct from idempotency; digest all load-bearing inputs/entry points; persist/stage exact run evidence.
11. **Synthetic render:** restore rendered-output mapping artifact and reverse round-trip.
12. **M3 chain:** restore placement→render→mapping→QC/attested-consumption end-to-end coverage.
13. **No-overlap:** make it a plan/placement invariant, not an optional helper call.
14. **Pre-revision resolution:** bind `supersedes` to the actual pre-revision record being resolved.

## 8.3 Candidate-B material to integrate

### Port as adversarial tests first

- exact B2 wrong-byte/tampered-VFR/invented-digest/absent-path attacks;
- mandatory discriminator proof;
- `ctts` fail-closed;
- edit-list fail-closed;
- ambiguous multi-track fail-closed;
- six M-8 malformed-field mutations + bool endpoint;
- stream mismatch;
- same verifier/producer entry-point spoof.

### Adapt code/concepts, do not blindly copy

- B narrow measurement fail-closed guards;
- receipt subject/digest/stream cross-checks;
- entry-point distinctness checks;
- atomic run-manifest persistence.

### Do not promote

- B's narrow parser as a universal production parser;
- B's receipt helper as the complete canonical attestation validator;
- B's staging-list helper as proof of Git durability;
- B namespace as the selected base.

## 8.4 Surfaces requiring fresh implementation rather than A/B selection

- true source-frame ordinal C2 representation and verifier;
- T10 exactness rule;
- exact candidate/run receipt binding;
- complete verifier-attestation validator;
- normative schema restoration where A drifted;
- edit-plan and Match comparability repair;
- complete technical-QC consumption rule;
- normative synthetic render/round-trip/full M3 chain.

---

# 9. Findings neither candidate closes

The following remain statically open after combining the best evidence from both candidates:

1. **True `source_frame` semantics.** Neither candidate emits binding frame ordinals correctly.
2. **Full T8 support.** B can safely reject unsupported reorder timing, but neither candidate supplies deterministic DTS/reorder-aware presentation-frame support.
3. **T10 exact mapping semantics.** No B repair exists.
4. **Normative Appendix-A schema/conformance restoration.** B is out of scope.
5. **Edit-plan binding eligibility and decision linkage.** B is out of scope.
6. **Cross-record interval comparability before Match relations.** B is out of scope.
7. **Complete technical-QC evidence coverage.** B is out of scope.
8. **Complete frozen verifier-attestation provenance.** Both are incomplete in different ways.
9. **Exact candidate + authoritative-run receipt binding.** B improves evidence identity but does not close run/candidate attribution.
10. **Unique immutable run attempt + full load-bearing digest set.** B only improves durability primitive.
11. **Normative synthetic render mapping/round-trip.** B is out of scope.
12. **Full Task-36 M3 chain through placement/render/QC/attested technical consumption.** B is out of scope.

These are repair requirements, not reasons to restart Gate-3 architecture research.

---

# 10. Finite runtime-decision matrix

Runtime work should occur only after the static repair package above is materialized into an exact selected candidate SHA.

| ID | Exact runtime question | Code/input | PASS condition | FAIL condition | Runtime requirement | Consequence |
| --- | --- | --- | --- | --- | --- | --- |
| RT-1 | Does the repaired full suite execute on the target Python without semantic/runtime drift? | Exact selected candidate; full canonical Gate-3 unittest/runner set | All authoritative modules/tests pass with no unexpected skip/error and manifest records exact candidate/run | Any failure, unexpected skip, import/runtime divergence | target macOS + Python 3.14.7; Python-only | Targeted debug/repair before any M3 evidence claim. |
| RT-2 | Do canonical synthetic timing measurements agree with FFmpeg/ffprobe while preserving source-native authority? | CFR control, nonuniform VFR, rational-rate/non-zero-origin fixtures and supported non-reordered samples | selected parser/ffprobe agree on admitted measured facts within frozen rational rules; unsupported cases fail closed | disagreement on admitted facts or silent support of unsupported timing | target macOS + FFmpeg/ffprobe 9.0.1 | Repair parser/fixture generation; do not promote timing evidence. |
| RT-3 | Does reordered timing fail closed (or, if newly supported, derive presentation PTS correctly)? | synthetic `ctts`/reorder fixture and edit-list/multi-track probes | fail-closed with explicit disposition unless a separately implemented deterministic presentation path proves T8 | cumulative `stts` mislabeled as PTS; ambiguous stream accepted | FFmpeg/ffprobe useful; target Mac required for final replay | Repair before source-frame/PTS certification. |
| RT-4 | Is B2 closed through the **production-shaped canonical receipt path**? | real synthetic CFR control + discriminating VFR fixture; forged expected classifications/digests; canonical receipt CLI | honest chain claimable; all exact wrong-byte/tamper/invented-digest/absent-path probes reject | any forged report/absent path yields claimable receipt | target Python; FFmpeg only if fixture pipeline uses it | Repair wiring; B2 remains open until pass. |
| RT-5 | Is receipt claimability tied to the exact candidate and actual authoritative run? | selected candidate SHA, persisted run manifest, deliberate SHA/run/pass-count mismatches | only exact candidate + exact successful run can be claimable; all arbitrary/unbound/mismatched inputs reject | caller scalar/UNBOUND/wrong SHA/wrong run can claim | target Python | Repair receipt/run binding. |
| RT-6 | Does restored Task35–36 perform the full synthetic mapping/round-trip/attested chain? | synthetic source fixture → refinement → decision → plan → placement → render → mapping round trip → technical QC | source/timeline/render coordinates round-trip under declared mappings; synthetic authority remains non-real; technical PASS consumes complete verified support | missing/incorrect mapping, unverified support, real-authority leak, wrong coordinate recovery | target Python; FFmpeg only if chosen test render adapter requires it | Repair Task35/36 before M3 candidate consideration. |
| RT-7 | Are resource ceilings actually respected by the repaired selected candidate? | authoritative serial runner + synthetic suite | heavy concurrency ≤1, wall ≤300 s, transient media ≤256 MiB, persisted evidence intact | ceiling violation, lease race, missing durable evidence | target macOS/Python; FFmpeg workload included if selected suite invokes it | Performance/reliability repair; no certification on failed run. |

No runtime item authorizes protected/archive media, provider/cloud calls, model downloads, production rendering/export or real-media editing.

---

# 11. Six-Cycle comparative review

## Cycle 1 — Authority / traceability

**Finding:** Candidate A is the correct durable full-system substrate; Candidate B is correctly bounded as targeted evidence. Both preserve authority base and `M1_CONTRACTED`. Composition can proceed without reopening T1–T11.

## Cycle 2 — Implementation correctness

**Finding:** A provides breadth but contains several semantic false-GREEN channels. B provides narrower but often safer seam implementations, especially fail-closed timing. The correct action is surgical repair of A, not replacement by B.

## Cycle 3 — Adversarial verification

**Finding:** B materially strengthens attack coverage at B2/M-8/stream identity. A's suite is much broader but was thinned at precisely several normative tasks. Selected candidate tests should combine A breadth with B's independent attacks and restore missing normative tests.

## Cycle 4 — Architecture / integration

**Finding:** The candidates are architecturally compatible at the concept level because B intentionally avoided global contract changes. Direct code import still requires adaptation to A's canonical record shapes and authority boundaries.

## Cycle 5 — Repository / execution readiness

**Finding:** A is repository-materialized and runnable; B is durable challenger code. Neither is ready for target-runtime certification as frozen. Static repair must precede Mac/FFmpeg spend.

## Cycle 6 — Strategic composition / runtime frontier

**Finding:** The highest-value path is bounded: A base + B tests/fail-closed ideas + fresh repairs for neither-candidate defects, followed by the finite seven-item runtime matrix. No further broad redesign or duplicate full implementation is justified by current evidence.

---

# 12. Provisional preferred integration direction

## `COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

A future selected candidate should be derived from Candidate A's full-system substrate, not Candidate B's challenger namespace. The integration writer should receive an exact repair packet rather than freedom to redesign Gate 3.

The repair packet should distinguish four categories:

1. **retain A unchanged** where baseline audit found no material defect;
2. **repair A directly** for source-frame, mapping, schema, plan, relations, QC, render/E2E and exact run binding;
3. **port/adapt B** for fail-closed unsupported timing, B2 attacks, M-8 mutations, stream/digest/subject checks and manifest durability;
4. **runtime decision only after static completion** for target Python/FFmpeg/resource behavior.

No selected/hybrid branch is created by this report.

---

# 13. Explicit non-claims

This comparison does **not** claim:

- that Candidate A is repaired;
- that Candidate B is a complete Gate-3 implementation;
- that any A blocker is fully closed merely by B's existence;
- that the target Mac/Python/FFmpeg environment has validated either candidate;
- M2/M3 readiness or Gate promotion;
- protected/archive-media support;
- provider/cloud/model execution;
- production editing/render/export/QC authority;
- real human editorial authority;
- final reconciliation.

The current authoritative maturity remains exactly:

`M1_CONTRACTED`

---

# 14. Terminal sealed-baseline disposition

**Provisional comparison disposition:**

## `COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

The Master sealed baseline is now logically complete: A-only, B-only and A-vs-B. The next authorized phase, under the role contract, is reciprocal cross-audit **only after** the Cold Auditor's own sealed baseline triple is independently frozen. This report does not read or anticipate that work.
