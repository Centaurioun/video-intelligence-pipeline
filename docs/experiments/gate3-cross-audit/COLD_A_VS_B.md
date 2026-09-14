# Gate 3 Cross-Audit — Cold Sealed Baseline: Candidate A vs Candidate B

**Audit role:** Fresh Independent Cold Code Auditor  
**Audit branch:** `audit/gate3-cold-code-auditor-v1`  
**Parent Cold Auditor head:** `84fbf79ac8caacf1b7591635a5dbe7170a5c1058`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Candidate A implementation SHA:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Candidate A freeze-record SHA:** `762d84fbf856d847993846a62ff7901433739f62`  
**Candidate B implementation SHA:** `5a983d1487a879751b594fb59d53a317614d8092`  
**Candidate B freeze-record SHA:** `6d954fd311031939acd3047fb7a456a26bc0cd88`  
**Cold A-only audit SHA:** `e4f99515e81b145e94ef56ca41f59714279737ed`  
**Cold B-only audit SHA:** `84fbf79ac8caacf1b7591635a5dbe7170a5c1058`  
**Gate-3 maturity:** `M1_CONTRACTED`  
**Audit status:** `SEALED_A_VS_B_BASELINE`

## 1. Sealed independence and provenance

This comparison completes the Cold Auditor's sealed baseline triple. It uses only:

- the frozen Candidate A implementation and freeze record;
- the frozen Candidate B implementation and freeze record;
- the Cold Auditor's own sealed A-only and B-only reports;
- governing Gate-3 authority, the approved design/implementation plan, canonical contracts, and common historical repair evidence that predate the candidates.

I did **not** inspect or use:

- `audit/gate3-master-auditor-v1`;
- `MASTER_AUDIT_A.md`;
- `MASTER_AUDIT_B.md`;
- `MASTER_A_VS_B.md`;
- any Master Auditor conclusion or disposition.

The freeze relationships were re-verified for this comparison:

- Candidate A freeze record is exactly one documentation-only commit after `b8af3378da7c9b84a07573f5c71ca03ae86f1087`, adding only `BUILDER_A_FREEZE.md`; the A branch head is the freeze-record SHA.
- Candidate B freeze record is exactly one documentation-only commit after `5a983d1487a879751b594fb59d53a317614d8092`, adding only `CHALLENGER_B_FREEZE.md`; the B branch head is the freeze-record SHA.

Candidate B is judged in its authorized role as a **Fresh Targeted Challenger**, not as a second complete implementation. Where B is out of scope, that absence is recorded as such rather than treated as a Challenger-B failure. `BOTH_DEFICIENT` on such a row means the available candidate set still does not contain an acceptable solution for that surface; it does not mean B violated its role.

## 2. Evidence boundary

This is a static and previously sealed-audit comparison. Target macOS / Python 3.14.7 / FFmpeg 9.0.1 behavior remains `NOT_OBSERVED` unless already represented as exact frozen-candidate evidence, which it is not here. Candidate-reported sandbox runs are not upgraded into target-runtime certification.

The B-only Cold audit previously recorded two narrow auditor-executed logic probes against exact fetched Candidate-B function bodies. Those remain evidence in the sealed B audit, but they are not target-Mac runtime evidence and are not repeated here.

## 3. Executive comparison

Candidate A is the only plausible **full-system substrate**: it materializes the Gate-3 package, schemas, ingress, deterministic-refinement path, evidence rules, editorial structures, edit plan, placement/timeline, QC, synthetic render harness, verifier, receipt, lease, run manifest, and serial-suite wiring.

Candidate B should **not** replace that substrate. Its value is narrower and real: it contributes a safer refusal posture for unsupported timing authority, an independently authored named-byte measurement/discriminator implementation, useful receipt-side source/digest/stream checks, focused malformed-input/adversarial tests, and stronger run-manifest persistence mechanics.

However, B is not safe to port wholesale. Its receipt independence check creates an unbound report-level authority channel; its M-8 validator still raises on unhashable enum-shaped malformed inputs; and its committed wrong-bytes B2 test does not reproduce the exact historical attack even though its B2 implementation itself remeasures bytes correctly.

The most defensible composition is therefore to preserve A as the host, repair A's authority-bearing defects, and selectively port/adapt B's targeted hardening and tests.

## 4. Required comparison matrix

Each surface uses exactly one audit annotation.

| ID | Surface | Annotation | Comparative finding |
| --- | --- | --- | --- |
| A | Temporal representation | `A_STRONGER` | A has the full exact-rational/time-base/domain machinery, T3 snapping, T4 exact arithmetic, T5 duration, T7 declared-rate-confirmatory logic, T9 gap handling, and T11 timeline representation. B intentionally implements only a narrow measurement profile. A's source-frame/reorder defects are handled separately below. |
| B | Source-frame ordinals | `BOTH_DEFICIENT` | A exposes `source_frame` but incorrectly treats endpoints as PTS ticks and cannot uniquely reverse duplicate PTS to retained ordinals. B does not implement a C2 source-frame binding path; its discriminator only computes lookup ordinals. B is out of scope here, but neither frozen candidate supplies an authority-correct source-frame implementation. |
| C | PTS/DTS/reordered timing | `B_STRONGER` | A derives values named `pts_ticks` from `stts` without `ctts` presentation offsets and does not enforce T8 DTS/reorder evidence. B explicitly fails closed on `ctts`, edit-list origin mapping, and ambiguous multiple timing-bearing tracks rather than manufacturing presentation-time authority. B still does not implement full reorder support, but its failure posture is safer. |
| D | VFR classification | `A_STRONGER` | Both use measured-span-primary, exact-rational one-tick classification for supported input. A additionally implements the approved declared-rate-confirmatory rule and records deviations; B intentionally ignores declared rate in its narrow profile. |
| E | B2 discriminating authority | `A_STRONGER` | Both independently remeasure named bytes and reject absent paths/tampered classifications. A also contains the exact required historical attack with **wrong bytes + their real digests + asserted expected classifications**. B's implementation is sound on core remeasurement, but its committed wrong-bytes test leaves the old fixture digest stale and therefore does not isolate the historical failure mode. |
| F | Mapping exactness | `BOTH_DEFICIENT` | A's `validate_hop()` trusts caller-supplied `validated_sample`/`residual` and can label zero residual `exact` without executing the required sampled round trip. B deliberately does not implement mapping. The candidate set contains no acceptable T10 implementation. |
| G | M-8 ingress | `A_STRONGER` | A integrates constrained-field enforcement into the real candidate-ingress path and safely handles unhashable enum-shaped malformed values via tuple membership. B usefully reproduces the six known M-8 mutations, but its set-membership checks can raise `TypeError` on list/dict `provider_status` or `method_kind`. A still needs the separate observation-group idempotency repair. |
| H | Evidence preservation | `A_STRONGER` | A preserves upstream/raw claims through ingress normalization/downgrade and materializes the canonical evidence-class/status machinery. B's targeted validator is not an evidence-preserving ingress pipeline. A still loses required tail uncertainty/derivation state later in C2 emission. |
| I | Source/digest/stream binding | `COMPLEMENTARY` | A provides the source-native refinement/verifier/receipt substrate and already checks measured stream identity in several verifier/receipt paths, but ordinary non-tail C2 refinement can still be caller-authored. B adds useful receipt-side cross-checks among expected digest, persisted measurement digest, attestation observation digest, subject, and `stream_index`. B does not repair the producer-side C2 authority gap. |
| J | Verifier independence | `A_STRONGER` | A's `is_verifier_produced()` requires verifier/producer entry-point identity inside the attestation and rejects equality. B's receipt helper checks report-level IDs not bound to the nested attestation, permitting contradictory/omitted attestation identity to false-GREEN. A still needs tool/runtime/attempt attribution repair. |
| K | Receipt binding | `COMPLEMENTARY` | A has the real persisted-evidence receipt and B2 path wiring, but falsely trusts caller `candidate_sha`/pass count and does not bind to the run manifest. B contributes useful source/digest/stream/subject checks but has the verifier-independence blocker and no canonical receipt/run integration. The safe result requires composition plus repair. |
| L | Run-manifest durability | `B_STRONGER` | A produces/writes the manifest but does not bind receipt claimability to it, incompletely hashes execution-relevant surfaces, and the runner's durability/staging path is weak. B supplies atomic write + fsync + replace, digest of persisted bytes, and an explicit durable-artifact set. Canonical staging/receipt consumption still has to be integrated. |
| M | Schema/conformance discipline | `A_STRONGER` | A has the twelve Gate-3 schemas, schema subset validator, and schema tests. B intentionally has no competing schema layer. A schemas still require repair where the frozen representation is incomplete (notably verifier tool/runtime attribution and some refinement/plan semantics). |
| N | Editorial/edit-plan binding | `BOTH_DEFICIENT` | A is the only implementation but its L2/L3 structures are shallowly immutable, under-check decision/refinement/source cross-references, accept skeletal C2 dictionaries, and overstate `export_eligible` for real plans. B is out of scope and offers no replacement. |
| O | Placement/timeline invariants | `A_STRONGER` | A enforces half-open positive timeline intervals, declared timeline domain, speed 1.0, hard cuts, required mapping/source/decision refs, order index, and per-track no-overlap. B is out of scope. |
| P | Technical QC | `A_STRONGER` | A explicitly separates technical/editorial scopes, blocks editorial synthetic PASS, requires `MEASURED` checks for technical QC, and requires verifier-attestation coverage before technical PASS. B has no QC subsystem. The verifier attribution repairs still apply to the attestation it consumes. |
| Q | Synthetic render/round-trip | `RUNTIME_UNRESOLVED` | A is the only implementation and statically preserves `production_eligible=false`; B is out of scope. The frozen A test proves artifact creation/non-production semantics but target-environment round-trip/oracle behavior has not been independently executed here. Runtime evidence is required before treating the M3 render leg as operationally proven. |
| R | End-to-end M3 chain | `BOTH_DEFICIENT` | A has the only end-to-end machinery, but static receipt/run/candidate-suite under-binding prevents trustworthy M3 claimability. B is intentionally partial and cannot form an end-to-end M3 chain. This is a static evidence-chain defect before runtime. |
| S | Resource controls | `BOTH_DEFICIENT` | A has the mandated 300 s / 256 MiB / concurrency-1 lease machinery, but receipt consumption trusts `resource_failure` instead of recomputing consistency; runner timing excludes phase C; stale lock recovery is absent. B is out of scope and supplies no alternative. |
| T | Maturity/synthetic-only boundaries | `COMPLEMENTARY` | Both preserve `M1_CONTRACTED`, avoid protected/archive media and provider/model authority, and distinguish synthetic evidence from real editorial/production authority. A materializes the full boundary; B's challenge modules consistently retain the same non-claims. |

### Annotation counts

| Annotation | Count |
| --- | ---: |
| `A_STRONGER` | 9 |
| `B_STRONGER` | 2 |
| `COMPLEMENTARY` | 3 |
| `BOTH_DEFICIENT` | 5 |
| `RUNTIME_UNRESOLVED` | 1 |
| **Total** | **20** |

## 5. Candidate-A defect-closure map

This map takes every BLOCKER/MAJOR from the sealed A-only audit. Minor A findings are listed separately so the full audit record is preserved.

| A finding | B effect | Reason |
| --- | --- | --- |
| A B-01 — binding authority can be self-authored | `PARTIALLY_CLOSED_BY_B` | B's receipt helper adds useful expected-source/persisted-measurement/attestation-observation digest and stream checks. It does not rework A's ordinary C2 producer, `is_binding_eligible()`, edit-plan consumption boundary, or decision/refinement/source revision cross-links. |
| A B-02 — source-frame / T2/T8 semantics | `PARTIALLY_CLOSED_BY_B` | B fails closed on `ctts`, edit lists, and ambiguous timing tracks and therefore avoids one A false-authority path. It does not implement `source_frame` C2 ordinals, duplicate-retention identity, or required DTS/reorder evidence. |
| A B-03 — M3 receipt not bound to mandatory suite/candidate | `PARTIALLY_CLOSED_BY_B` | B contributes stronger manifest persistence/durable-artifact mechanics but does not bind a canonical receipt to exact candidate SHA, exact mandatory suite identity/completeness, or run-manifest evidence. |
| A M-01 — tail uncertainty/derivation state lost in C2 | `NOT_ADDRESSED_BY_B` | B does not implement C2 tail refinement. |
| A M-02 — T10 mapping trusts caller residual/sample | `NOT_ADDRESSED_BY_B` | Mapping is outside B scope. |
| A M-03 — observation group key omits Stage-attempt idempotency key | `NOT_ADDRESSED_BY_B` | B's M-8 validator does not implement observation grouping. |
| A M-04 — overlap/duplicate relation compares incomparable coordinates | `NOT_ADDRESSED_BY_B` | Match relations are outside B scope. |
| A M-05 — verifier/run provenance insufficiently attributable | `B_INTRODUCES_DIFFERENT_RISK` | B does not supply missing tool/runtime/attempt attribution and additionally moves verifier/producer identity checking to report-level fields unbound to the attestation, creating its own false-GREEN channel. |
| A M-06 — resource-evidence false GREEN / timing coverage | `NOT_ADDRESSED_BY_B` | Resource controls are outside B scope. |
| A M-07 — L2/L3 immutability/cross-reference/export semantics | `NOT_ADDRESSED_BY_B` | Editorial/plan machinery is outside B scope. |

### Load-bearing A-finding closure counts

- `CLOSED_BY_B`: **0**
- `PARTIALLY_CLOSED_BY_B`: **3**
- `NOT_ADDRESSED_BY_B`: **6**
- `B_INTRODUCES_DIFFERENT_RISK`: **1**
- `RUNTIME_DECISION_REQUIRED`: **0**

### A minor findings

- A m-01 incomplete run-manifest artifact hashing: `NOT_ADDRESSED_BY_B`. B hashes the persisted manifest itself but does not construct a complete canonical execution-surface digest inventory.
- A m-02 stale global heavy lease lock: `NOT_ADDRESSED_BY_B`.

## 6. Candidate-B defects that Candidate A handles better

1. **Verifier independence:** A's attestation consumer requires `verifier_entry_point_id` and `producing_entry_point_ids` inside the attestation and checks distinctness. B's receipt helper can be satisfied by contradictory report-level identity.
2. **M-8 unhashable enum-shaped malformed inputs:** A's real ingress uses tuple membership/type validation and does not recreate B's set-membership `TypeError` channel for list/dict enum values.
3. **Exact historical B2 wrong-bytes attack:** A's committed test constructs wrong CFR bytes, uses the **real digests of those wrong bytes**, asserts the expected VFR classification, and requires verifier rejection. B's corresponding test leaves the prior VFR fixture digest stale.
4. **Persisted evidence shape guarding:** A's receipt loading/validation path more consistently checks dictionary/report shape before consuming verifier evidence. B's small helpers assume some upstream shape validation.

These A advantages do not erase A's separate binding/run/resource defects.

## 7. Candidate-B contribution adoption map

| B contribution | Adoption class | Recommendation |
| --- | --- | --- |
| Fail-closed `ctts` handling | `ADAPT_BEFORE_INTEGRATION` | Port the refusal rule into the canonical container/refinement path unless full presentation-PTS parsing is implemented. Bind it to selected video-stream identity and canonical error/status semantics. |
| Fail-closed edit-list origin handling | `ADAPT_BEFORE_INTEGRATION` | Reuse the safety posture; A currently parses edit-list origin without proving full presentation mapping. Either implement the mapping correctly or block. |
| Fail-closed ambiguous multi-timing-track handling | `ADAPT_BEFORE_INTEGRATION` | Reuse, but extend to explicit selected-video-stream identity rather than merely requiring one timing-bearing track. |
| Named-byte remeasurement before B2 classification | `DESIGN_GUIDANCE_ONLY` | A already implements the core behavior and exact historical attack. Do not create a parallel canonical implementation; use B as independent corroborating design evidence. |
| B's all-probe naive-FPS-vs-enumerated-PTS discriminator search | `TEST_ONLY_ADOPTION` | Useful as an additional adversarial test/helper because it searches multiple measured PTS and midpoints rather than one fixed late probe. Keep it non-authoritative and fixture-scoped. |
| B's B2 test matrix: tampered VFR strings, invented digests, absent paths, mandatory-check tampering | `TEST_ONLY_ADOPTION` | Add as extra regressions where not already equivalent. Do **not** port B's wrong-bytes test as proof of the historical attack; A's existing exact attack is stronger. |
| B M-8 six-mutation + boolean endpoint tests | `TEST_ONLY_ADOPTION` | Port the adversarial cases. Add new list/dict `provider_status` and `method_kind` tests discovered by the Cold B audit. |
| B `validate_m8_constraints()` implementation | `ADAPT_BEFORE_INTEGRATION` | Do not replace A's full ingress. If its focused helper is retained, type-guard enum-like fields before membership and schema-anchor the canonical output later. |
| B receipt source/digest/subject/observation/`stream_index` cross-checks | `ADAPT_BEFORE_INTEGRATION` | Port the comparisons into A's canonical receipt/verifier path, but bind all verifier identity to the validated attestation. Do not port B's report-level independence channel. |
| B verifier-entry-point independence helper | `DESIGN_GUIDANCE_ONLY` | The intent is correct; the implementation is unsafe. Preserve A's attestation-bound identity check and strengthen it with tool/runtime/attempt provenance. |
| `persist_run_manifest()` atomic write/fsync/replace + persisted-byte SHA-256 | `DIRECT_ADOPTION_CANDIDATE` | This is a self-contained durability primitive with no conflicting authority channel. Strengthen its test by independently recomputing the digest. |
| `durable_artifact_paths()` explicit manifest-first staging set | `DIRECT_ADOPTION_CANDIDATE` | Safe utility candidate, but it closes nothing until the canonical runner/commit workflow actually consumes the returned set. |
| B maturity/non-claim discipline | `DESIGN_GUIDANCE_ONLY` | Preserve the same non-claims in the composed candidate; no code port is required. |

## 8. Provisional composition blueprint

### 8.1 A code / behavior to retain unchanged

Subject to ordinary regression verification, retain these A substrate pieces rather than recreating them:

- exact rational/time-base arithmetic in `rational.py`;
- T3 start/end snapping, T4 exact/display separation, T5 half-open duration, T7 measured-span-primary + declared-rate-confirmatory logic, and T11 timeline rational primitives;
- timeline-domain/placement invariants: positive half-open intervals, speed 1.0, hard cuts, explicit order and no same-track overlap;
- presentation-manifest rule that visible rank/score carries no deterministic authority;
- Gate-3 isolation/guard and stdlib schema-subset infrastructure;
- synthetic render **non-production** marking (`production_eligible=false`) as a boundary property;
- explicit synthetic/real authority separation and unchanged authoritative maturity token.

### 8.2 A code that requires repair before selection

Repair rather than discard:

1. `container.py` — selected video-stream identity; presentation-vs-decode timing; `ctts`/reorder/edit-list handling or explicit fail-closed boundary.
2. `refinement.py` / `evidence.py` — binding must be source-byte/stream/derivation bound for ordinary intervals; distinct `source_pts` vs `source_frame`; tail uncertainty/derivation state must survive C2 emission.
3. `pts.py` / `ordinal.py` integration — source-frame ordinals must be retained presentation-order ordinals with duplicates retained; no ambiguous PTS→ordinal reverse identity.
4. `mapping.py` — actual exact-rational sampled round-trip validation; caller residual/sample values cannot create exactness.
5. `ingress.py` — bind `observation_group_key` to canonical Stage-attempt idempotency key.
6. `relations.py` — compare only compatible source revision/stream/domain/time-base coordinates or require validated mapping.
7. `verify.py` / verifier schema — tool/runtime identity, unique verifier attempt/run attribution, source-frame/reorder re-derivation, and stronger selected-stream identity.
8. `receipt.py` — exact run-manifest/candidate/suite/round-trip/QC/resource binding; recompute consistency from persisted evidence rather than trusting summary flags.
9. `plan.py` / editorial cross-links — deep immutability/versioning, exact refinement revision/source/decision binding, and no production-export eligibility merely because `plan_scope=REAL`.
10. runner/run manifest — complete execution-surface digest inventory, correct full-suite timing, durable staging, and exact receipt linkage.
11. lease/recovery — recomputable resource evidence and stale-lock recovery without weakening concurrency=1.

### 8.3 B code worth porting

- the fail-closed unsupported-timing checks from `measurement.py`, adapted to canonical selected-video-stream semantics;
- the atomic run-manifest persistence primitive;
- the explicit durable-artifact-set helper;
- the source/digest/subject/observation/stream equality checks from `receipt.py`, but **not** its verifier-independence authority channel.

### 8.4 B tests worth porting even where B code is not

- `ctts` composition-offset must not silently become presentation PTS;
- edit-list timing must not silently become source-native presentation authority;
- ambiguous multiple timing tracks without explicit selection must block;
- six M-8 known mutations + bool endpoints;
- add Cold-discovered unhashable list/dict enum cases;
- measurement/attestation `stream_index` mismatch;
- verifier entry point equal to producer entry point;
- mandatory B2 check tampering;
- absent measurement paths;
- all-probe naive-FPS-vs-enumerated-PTS discriminator.

Keep A's existing **exact wrong-bytes with real wrong-byte digests** B2 regression as the normative historical attack.

### 8.5 B ideas requiring stronger canonical adaptation

- verifier independence must remain attestation-bound, not report-level;
- M-8 helper must become complete deterministic malformed-input handling and integrate with the real ingress disposition/schema layer;
- timing parser must identify the selected video stream and either implement presentation ordering/reorder or block it explicitly;
- run-manifest staging helper must be consumed by the authoritative runner/commit path and then bound into receipt claimability.

### 8.6 Surfaces requiring fresh or substantially new implementation

Neither frozen candidate supplies an acceptable implementation for:

- normative `source_frame` C2 ordinals + duplicate-retention identity + T8 DTS/reorder evidence;
- T10 measured sampled round-trip mapping authority;
- binding-safe ordinary C2 creation from named source bytes/stream rather than caller-authored table/digest;
- typed overlap/duplicate relation comparison across compatible coordinate systems;
- deeply immutable/cross-bound L2/L3 edit-plan records;
- exact certification binding of candidate SHA + mandatory suite + run manifest + round-trip + technical QC + resource evidence.

### 8.7 Runtime-only choices after static repair

Only after the static defects above are repaired on a new frozen SHA should runtime choose/confirm:

- target Python 3.14.7 behavior;
- ffmpeg/ffprobe 9.0.1 agreement with canonical synthetic timing facts where the approved adapter uses them;
- full serial-suite completion within resource ceilings;
- exact synthetic render/round-trip behavior;
- filesystem persistence/restart durability of evidence;
- final M3 synthetic candidate evidence.

No runtime GREEN can cure the current static authority defects without code repair first.

## 9. Neither-candidate-closed static issues

The following remain static blockers/material gaps after considering both candidates:

1. **Source-frame authority:** no complete T2/T8 source-frame binding path exists.
2. **Ordinary source-byte-bound C2 production:** A can accept caller-authored table/digest/stream; B does not implement C2.
3. **T10 mapping exactness:** no candidate performs the required sampled exact-rational round trip before declaring exactness.
4. **Tail evidence-state propagation:** B does not address A's loss of `DERIVED_NOT_OBSERVED` / uncertainty state in C2 output.
5. **Observation-group retry identity:** neither binds group identity to the canonical Stage-attempt idempotency key.
6. **Typed overlap/duplicate relations:** neither supplies safe canonical interval comparability logic.
7. **Complete verifier/run attribution:** A lacks frozen tool/runtime identity and clean unique attempt attribution; B introduces a different unbound identity risk.
8. **Receipt-to-run/candidate/suite binding:** neither supplies a trustworthy complete chain.
9. **Resource claimability:** neither closes self-inconsistent resource evidence, full-suite timing coverage, and stale lease recovery.
10. **L2/L3 deep immutability and exact cross-reference binding:** B is out of scope; A is insufficient.
11. **Selected video-stream identity:** A picks the first timing-bearing track; B requires exactly one timing-bearing track but does not prove it is the intended video stream.
12. **Complete execution-surface digest coverage:** B improves manifest-byte durability but does not solve A's incomplete code/test/schema/script/fixture digest inventory.

## 10. Six-cycle comparative review

### Cycle 1 — authority / provenance

**A is the substrate; both remain within authority.** Both candidates descend cleanly from the common authority base through their role-assignment commits and have documentation-only freeze descendants. Both keep Gate-3 at `M1_CONTRACTED` and preserve protected-media/provider/model prohibitions. B's narrow role is respected in this comparison.

### Cycle 2 — implementation correctness

**A has breadth; B has targeted safety value.** A is the only coherent full implementation skeleton, but its C2/source-frame/mapping/plan/receipt/resource defects are load-bearing. B improves timing refusal and selected receipt checks but cannot be treated as a full replacement and carries its own receipt/M-8 defects.

### Cycle 3 — adversarial strength

**Mixed, with useful asymmetry.** A has the stronger exact historical B2 wrong-bytes test. B adds strong timing-authority refusal cases (`ctts`, edit lists, ambiguous multitrack), focused M-8 mutations, and receipt stream/entry-point attacks. The strongest future suite should preserve both sets while repairing B's exact-attack and malformed-enum gaps.

### Cycle 4 — integration architecture

**Compose rather than replace.** Porting all of B would create a parallel namespace and duplicate already-solved A surfaces. The correct architecture is A host + selected B tests/primitives + fresh repairs at shared authority boundaries. Do not merge B's report-level verifier independence logic.

### Cycle 5 — repository/runtime readiness

**Static repair precedes runtime.** A has the only runner/schema/receipt/resource structure. B improves durability mechanics. Neither is certification-ready because the combined evidence chain still lacks exact run/candidate/suite/resource binding. Target-Mac execution remains `NOT_OBSERVED`.

### Cycle 6 — strategic composition

**Highest information-per-change path:** retain A's broad scaffold; surgically repair authority-bearing seams; adopt B's independent failure modes and narrow safe utilities; then run one exact repaired candidate through the bounded target-Mac matrix. Reimplementing the whole system from B would discard useful A work without closing the identified authority gaps.

## 11. Runtime-decision matrix

No real/protected archive media is authorized. All fixtures below are synthetic/in-repo.

| # | Exact question | Code path under test | Synthetic input / fixture | Expected PASS | Expected FAIL | Dependency | Target Mac? | Repair/selection consequence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Does repaired source timing either derive true presentation order or fail closed on reorder? | canonical `container.py` → `refinement.py` → `verify.py` | synthetic intra-only control plus `ctts`/reorder fixture; explicit stream selector | Intra-only source PTS/frame evidence verifies; reordered case verifies only with correct presentation/DTS evidence or returns BLOCKED | Any binding-eligible record derived by treating decode `stts` alone as presentation PTS on reordered input | Python parser plus `ffprobe`/FFmpeg cross-check where available | **Yes** for certification | Determines whether source-frame path can remain enabled or must stay blocked |
| R2 | Does B2 remain closed under the exact historical attacks on the composed path? | canonical discriminating verifier + receipt | CFR control; discriminating VFR fixture; wrong CFR bytes with their real digests; tampered strings; invented digests; absent paths | Honest control/VFR chain; mandatory discriminator PASS | Every exact forged/absent/wrong-byte case | Python-only logic; optional ffprobe comparison is supplementary | **Yes** for exact candidate evidence | Required before any M3 claimability |
| R3 | Does M-8 reject the entire malformed constrained-field class without exceptions? | canonical `ingress.validate_candidate()` / adapted validator | honest A.1 record plus six historical mutations, bool endpoints, list/dict `provider_status`, list/dict `method_kind` | Honest baseline admitted/downgraded as specified with schema-valid output | Every malformed case deterministically rejected/downgraded; no uncaught exception | Python-only | **Yes** for exact environment replay; static fix required first | Reject any integration that still has exception channels |
| R4 | Is verifier independence bound to the attestation actually consumed? | canonical `verify.py` + `evidence.is_verifier_produced()` + receipt | honest attestation; nested same verifier/producer; report-level IDs contradict nested IDs; omitted identity; wrong subject/digest/stream | Exact attestation-bound distinct path with AGREE and covered subject | Every contradictory, omitted, self-producer, wrong subject/digest/stream case | Python-only | **Yes** for integrated candidate | B's receipt independence code must not be adopted unless this matrix passes |
| R5 | Is receipt claimability bound to the exact run/candidate/suite? | repaired `receipt.py` + `runmanifest.py` + suite runner | persisted manifest for exact candidate; mutated candidate SHA; missing module; fake pass count; manifest missing/mismatched | Exact SHA, full mandatory suite identity/completeness, persisted evidence digests, required B2/QC/round-trip references all agree | Any missing/mismatched manifest, SHA, suite count/identity, or evidence reference | Python-only orchestration | **Yes** | Determines whether M3 receipt can be trusted at all |
| R6 | Does T10 exactness come from measured sampled round trip rather than caller residual? | repaired `mapping.py` | exact identity/affine mapping and deliberately wrong/quantized mapping over enumerated PTS | Exact-rational transform + sampled residual zero produces `exact`; bounded nonzero produces `quantized` | Forged caller residual/sample or config-only claim cannot produce `exact` | Python-only for source/timeline hops; rendered hop may additionally use adapter/ffprobe | **Yes** for final integrated run | Blocks binding/technical PASS if unresolved |
| R7 | Does synthetic render/round-trip preserve the declared invariants in the target environment? | `fixturegen.py` → repaired mapping/placement → `render_adapter.py` → verification/QC | canonical synthetic CFR/VFR fixtures and placement plan | Output artifact is attributable, non-production, measured against declared round-trip/property oracles, and referenced by the M3 chain | Missing/wrong mapping, digest, temporal/oracle mismatch, or production eligibility | Python plus FFmpeg/ffprobe only if selected approved adapter requires them | **Yes** | Resolves comparison row Q and M3 render leg |
| R8 | Are resource ceilings measured and recomputed consistently for the complete mandatory suite? | repaired `lease.py` + `run-gate3-suite.sh` + receipt | full 38-module synthetic suite; controlled over-budget mutations/fixture | ≤300 s, ≤256 MiB, concurrency=1; receipt recomputation agrees with persisted observations | wall/disk/concurrency excess or inconsistent resource JSON causes negative evidence | Python; full suite may exercise FFmpeg/ffprobe path | **Yes** | Required operational evidence; never increase concurrency to force GREEN |
| R9 | Is durable evidence actually present after run completion/restart? | atomic manifest persistence + authoritative staging + receipt read-back | synthetic completed run with manifest, verifier report, measurement, resource evidence, receipt | Exact files/digests survive fresh-process read-back and receipt references them | Missing/stale/unstaged artifact or digest mismatch | Python/filesystem | **Yes** | Determines repository/restart readiness |
| R10 | Does the repaired end-to-end M3 synthetic chain fail closed at every boundary? | ingress → refinement → editorial fixture structure → plan/placement → render → verifier/QC → run manifest → receipt | canonical synthetic corpus only | All required evidence is attributable and consistent; only synthetic technical candidate state is produced | Any authority mismatch, missing verifier, bad mapping, wrong stream, resource failure, or real-authority projection blocks claimability | Python plus approved local FFmpeg/ffprobe adapter as exercised | **Yes** | Final runtime selection evidence after static repair; still no maturity promotion |

## 12. Explicit non-claims

This comparison does **not**:

- create or authorize a hybrid branch;
- merge or repair either candidate;
- select a production renderer/toolchain;
- authorize protected/archive-media execution;
- authorize provider/cloud/model execution;
- establish real human editorial QC;
- establish production export readiness;
- promote Gate-3 maturity;
- claim target Mac/Python 3.14.7/FFmpeg 9.0.1 GREEN;
- constitute final Master/Cold reconciliation;
- use or anticipate any Master Auditor finding.

Gate-3 authoritative maturity remains exactly:

`M1_CONTRACTED`

## 13. Provisional comparison disposition

`COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`
