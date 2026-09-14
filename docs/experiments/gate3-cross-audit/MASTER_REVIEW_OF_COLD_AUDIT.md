# Gate 3 Cross-Audit — Master Review of Cold Auditor

**Audit role:** Context-Rich Master Auditor  
**Audit layer:** one-generation reciprocal cross-audit  
**Owned branch:** `audit/gate3-master-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  

## 1. Frozen evidence set

### Master sealed baseline triple

- Master A-only audit commit: `f71805b4d4f4543ce544c360cc66a72aae5ac806`
- Master B-only audit commit: `465f933a5c5ac0325a05a636f7905f13713a6591`
- Master A-vs-B comparison commit: `a564fca78f2d6084fcddc467c3a40e6b2e2a9573`

### Cold sealed baseline triple

- Cold A-only audit commit: `e4f99515e81b145e94ef56ca41f59714279737ed`
- Cold B-only audit commit: `84fbf79ac8caacf1b7591635a5dbe7170a5c1058`
- Cold A-vs-B comparison commit: `133c47fb14281c5c5e7ab045ddc69a4bff8ae621`

### Frozen candidates

- Candidate A implementation: `b8af3378da7c9b84a07573f5c71ca03ae86f1087`
- Candidate A freeze record: `762d84fbf856d847993846a62ff7901433739f62`
- Candidate B implementation: `5a983d1487a879751b594fb59d53a317614d8092`
- Candidate B freeze record: `6d954fd311031939acd3047fb7a456a26bc0cd88`

The Master baseline triple and Cold baseline triple were both frozen before this cross-review began. The Master did not read any Cold report before `MASTER_A_VS_B.md` was committed. This report is therefore the first Master artifact to consume Cold Auditor conclusions.

No baseline report is modified by this review.

---

# 2. Review method

Cold feedback was treated as external technical review, not as authority. For every material difference, the order of adjudication was:

1. governing Gate-3 authority / frozen design;
2. direct exact-SHA candidate code and tests;
3. attributable executed evidence;
4. inference.

The cross-audit annotations are:

- `AGREE`
- `COLD_CAUGHT_MASTER_MISS`
- `MASTER_CAUGHT_COLD_MISS`
- `MASTER_SHOULD_REVISE_WEIGHT`
- `COLD_APPEARS_OVERWEIGHTED`
- `COLD_APPEARS_UNDERWEIGHTED`
- `BOTH_PARTIAL`
- `RUNTIME_RESOLUTION_REQUIRED`

They are audit annotations only and do not alter canonical evidence classes or frozen historical reports.

---

# 3. Executive cross-audit result

The two auditors converge strongly on the architecture-level conclusion:

## Candidate A remains the only viable full-system substrate, but it requires a larger bounded static repair set than the Master baseline alone identified. Candidate B remains valuable targeted evidence, but its safe adoption set is narrower than the Master baseline initially credited.

The Cold Auditor adds real independent value in both directions:

1. **Candidate A:** Cold exposed several authority-bearing defects that the Master missed, especially ordinary non-tail C2 source authority, tail evidence-state propagation, observation-group retry identity, and resource-evidence claimability.
2. **Candidate B:** Cold exposed two exact defects inside seams that B was specifically intended to harden — unbound report-level verifier identity and unhashable malformed M-8 enum values — plus a proof-quality defect in B's claimed exact B2 wrong-bytes regression.
3. **Master baseline retained value:** the Master found several normative/integration gaps Cold did not adequately surface, especially Appendix-A schema drift/thinning, complete technical-QC attestation coverage, and the static absence of the required Task-35/36 mapping/round-trip/full M3 chain.

There is no remaining load-bearing static disagreement that requires a second auditor-to-auditor reply round. The differences can be reconciled by authority and exact code.

Cross-audit state:

## `CROSS_AUDIT_CONVERGED_WITH_OPEN_REPAIRS`

The provisional integration direction remains:

## `COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

but the exact repair packet and B-adoption map are tightened by this cross-audit.

---

# 4. Report-by-report comparison

## 4.1 Candidate A-only reports

### Strong independent convergence

Both auditors independently establish that Candidate A:

- is substantial reusable engineering rather than a failed rewrite;
- correctly preserves several difficult prior repairs;
- cannot be accepted as-is for M3 evidence;
- misimplements `source_frame` as PTS-like coordinates rather than retained presentation ordinals;
- cannot establish presentation PTS safely for reordered/`ctts` streams;
- under-binds certification receipt/run evidence;
- misimplements T10 exactness;
- compares overlap/duplicate intervals without proving coordinate comparability;
- has insufficient verifier/run attribution;
- preserves `M1_CONTRACTED` and the synthetic/protected-media boundary.

### Cold findings the Master missed

Cold identified six material A-side findings that survive exact-code/authority review:

1. **Ordinary non-tail C2 can be source-authority self-authored.** `refine()` accepts a caller-supplied `PtsTable`, digest and stream index; named source bytes are remeasured only in the tail path. It can then emit `MEASURED` + `produced_by_gate3_refinement_attempt=true`, while `is_binding_eligible()` / `may_consume_for_binding()` rely on the resulting record markers. This is a real upstream authority gap, not merely the downstream plan-linkage defect identified by the Master.
2. **Tail evidence state is dropped.** `recompute_tail()` derives `extent_state`, but the C2 output does not persist the required tail-boundary `UNCERTAIN` / derived-not-observed state. The boolean tail marker and derivation string are not equivalent to the frozen T1 evidence-state requirement.
3. **`observation_group_key` omits the canonical Stage-attempt idempotency key.** The implementation hashes producer kind, invocation ref, config digest and input coverage/digests, but does not bind the Stage-attempt idempotency key required by ingress hardening.
4. **Resource evidence has a static false-GREEN route.** Receipt consumption trusts persisted `resource_failure` instead of recomputing it from observed wall/disk/concurrency values. A self-inconsistent resource object can therefore pass this seam.
5. **Runner complete-suite timing excludes phase C.** `complete_suite_wall_clock_seconds` is captured before the `test_suite_budget` phase-C subprocess executes.
6. **Plan immutability is shallower than the authority implies.** `EditPlanRevision` is a frozen dataclass, but internal `pinned_refinements` and `pinned_decisions` dictionaries remain mutable; cross-reference enforcement is also incomplete. This extends the Master's plan-binding finding.

Cold's stale global heavy-lease lock finding also survives as a **minor operational/recovery** issue: `O_EXCL` on a fixed temp lock fails closed but has no owner/PID/age recovery if a process crashes.

### Master findings Cold missed or underweighted

The following Master findings remain valid and are not displaced by Cold:

1. **Normative Appendix-A schema/conformance drift and test thinning.** Candidate A materially reduced the Task-26 schema/conformance surface and several emitted schemas differ from the normative representation.
2. **Technical-QC coverage is under-bound.** `QCReport.status` requires only a non-empty intersection between attested subjects and `supporting_evidence_refs`; it does not prove every consumed support item is admissibly verified.
3. **Tasks 35–36 are statically incomplete, not merely runtime-unobserved.** `render_adapter.py` writes a custom synthetic blob and `test_render_roundtrip.py` only proves file existence/non-production. The required rendered-output mapping/reverse round-trip/full placement→render→attested technical-consumption chain is absent in frozen A code/tests. Runtime cannot prove code that does not exist.
4. **Verifier certification is missing the plan's canonical-contract self-check in addition to the runtime-attribution defects both auditors identified.**
5. Two Master minor findings also survive: no-overlap is not enforced as a universal plan-construction invariant, and pre-revision resolution does not prove `supersedes` names the record being resolved.

## 4.2 Candidate B-only reports

### Strong independent convergence

Both auditors agree that Candidate B:

- is correctly scoped as a targeted challenger rather than a complete Gate-3 implementation;
- provides useful named-byte B2 remeasurement;
- implements the mandatory diagnostic discriminator;
- fails closed on unsupported `ctts`, edit-list origin mapping and ambiguous multiple timing tracks;
- adds useful digest/subject/stream receipt comparisons;
- provides useful run-manifest persistence mechanics;
- must not be wholesale promoted into canonical `src/gate3`;
- remains target-runtime `NOT_OBSERVED`.

### Cold correction: Candidate-B verifier independence is more severe than the Master baseline scored

The Master B-only audit already identified incomplete verifier-attestation cross-binding, but scored it `MAJOR`. Cold demonstrated the stronger failure mode: `bind_receipt_evidence()` takes verifier/producer entry-point identity from report-level fields while the nested attestation is not required to carry/cross-match those identities. A clean report-level identity can therefore coexist with contradictory or omitted attestation identity and still pass.

Exact frozen B code confirms the split authority channel. The frozen verifier representation assigns the independence identity to the verifier attestation itself.

**Master revision:** treat Candidate B's verifier-independence helper as **blocker-level unsafe for direct canonical adoption**. Only the additive digest/subject/stream comparisons are reusable; verifier identity must remain/cross-bind to a fully validated canonical attestation.

### Cold correction: Candidate-B M-8 helper is not complete deterministic malformed-input handling

The Master baseline credited the helper/test battery too broadly. `METHOD_KINDS` and `PROVIDER_STATUSES` are sets; list/dict values reach set-membership before a scalar/hashability guard and raise `TypeError`. This contradicts the helper's stated contract that malformed fields never raise.

**Master revision:** port B's M-8 adversarial tests, including Cold's list/dict enum mutations; do not directly adopt `validate_m8_constraints()` unchanged. Candidate A's real ingress is the stronger host for this seam.

### Cold correction: B's committed wrong-bytes regression is not the exact certified historical attack

Candidate B's `test_expected_values_over_wrong_bytes_fail()` builds the report against the original honest VFR fixture and then verifies against CFR control bytes; the report therefore still contains the original fixture digest. The test fails for both measured classification and digest mismatch. It would not falsify the historical bad implementation that checked real byte digests but still trusted caller-authored expected VFR strings.

Candidate B's **implementation** still independently remeasures and therefore appears to close the core classification authority channel. The defect is the claimed exact adversarial proof.

Candidate A, by contrast, contains the exact historical probe: two wrong CFR containers are measured first, the forged report uses the **real digests of those wrong bytes**, then asserts expected control/fixture classifications and must be rejected.

**Master revision:** Candidate A's exact historical B2 regression is the normative probe to retain. B's additional B2 tests remain useful supplementary tests.

### B reported-measurement-field binding reweighted downward

The Master B-only audit scored B's failure to bind every persisted `reference_period_ticks` / `classification_basis` / `stream_index` field to remeasurement as `MAJOR`. Cold correctly distinguishes the core B2 decision from report-internal provenance consistency: B remeasures the decisive VFR/digest facts and returns remeasured values separately. The unbound extra fields remain a real integration/conformance defect, but they do not recreate the original VFR false-GREEN by themselves.

**Master revision:** carry this as a **minor-to-material integration requirement**, not one of B's principal blockers/majors, provided canonical integration consumes independently remeasured identity and does not treat successful report verification as blanket validation of all reported fields.

## 4.3 A-vs-B comparisons

The two independent comparisons strongly converge on the selected architecture:

- A is the host/full-system substrate;
- B is a targeted repair/test source;
- neither candidate closes all authority gaps;
- static repair must precede scarce Mac/FFmpeg validation;
- there is no justification for rebuilding all Gate 3 from Candidate B.

The main comparative reweightings after Cold review are:

1. **B2 authority:** Master initially marked `B_STRONGER`; after checking the exact historical tests, A is stronger for the certified wrong-bytes regression while B contributes independent remeasurement and additional fail-closed tests. The correct composition is **A core + B supplementary tests/diagnostic ideas**, not B replacement.
2. **M-8:** Master initially marked the surface `COMPLEMENTARY`; A is stronger as the canonical implementation because B's standalone validator has an exception channel. B's mutation battery remains valuable.
3. **Verifier independence:** Master initially marked `BOTH_DEFICIENT`; A is the safer canonical starting point because its independence identity lives inside the attestation. A still needs runtime/tool/attempt attribution repair, while B's report-level identity channel must not be ported.
4. **Resource controls:** Master initially classified this as primarily `RUNTIME_UNRESOLVED`. Cold correctly establishes several static defects first. Resource behavior still needs target-Mac validation, but static consistency/timing/receipt repairs must precede that spend.
5. **Synthetic render/round-trip:** Cold marked this primarily runtime-unresolved. Exact A code shows a static contract omission. The Master static finding controls: implement the normative mapping/round-trip/full-chain behavior first, then validate it at runtime.

---

# 5. Material agreement/disagreement matrix

| # | Topic | Classification | Cross-audit ruling |
| --- | --- | --- | --- |
| 1 | A as full-system base; B as targeted challenger | `AGREE` | Preserve A host, selective B reuse. |
| 2 | True `source_frame` semantics missing | `AGREE` | Fresh repair required; B does not close it. |
| 3 | A reordered/`ctts` timing is unsafe | `AGREE` | Port/adapt B fail-closed posture until deterministic support exists. |
| 4 | VFR/T7 measured-span authority | `MASTER_SHOULD_REVISE_WEIGHT` | A has fuller canonical T7/declared-rate behavior; B adds diagnostic/adversarial value. |
| 5 | Exact historical B2 attack | `MASTER_SHOULD_REVISE_WEIGHT` | A has the stronger exact certified regression; B test does not isolate the historical attack. |
| 6 | T10 exactness | `AGREE` | Neither candidate supplies acceptable authority-correct T10 validation. |
| 7 | M-8 canonical implementation | `MASTER_SHOULD_REVISE_WEIGHT` | A is stronger host; B tests useful, B helper unsafe unchanged. |
| 8 | Evidence-preserving ingress architecture | `AGREE` | A remains canonical substrate. |
| 9 | Ordinary source/digest/stream binding | `COLD_CAUGHT_MASTER_MISS` | A producer-side ordinary C2 can consume caller-authored table/digest/stream without named-byte remeasurement. |
| 10 | Verifier independence | `MASTER_SHOULD_REVISE_WEIGHT` | A's attestation-bound identity is safer; B report-level identity channel is blocker-level for direct adoption. |
| 11 | Exact candidate/run receipt binding | `AGREE` | Neither candidate closes it; fresh canonical repair required. |
| 12 | Run-manifest durability/attribution | `AGREE` | B atomic persistence is useful; A runner remains host; attribution/digest set still needs repair. |
| 13 | Normative schema/conformance drift | `MASTER_CAUGHT_COLD_MISS` | Master finding survives; restore Appendix-A normative surface. |
| 14 | Editorial/edit-plan binding/immutability | `BOTH_PARTIAL` | Master found binding/linkage; Cold adds shallow mutability and broadens the repair. |
| 15 | Placement/timeline substrate | `AGREE` | Retain A with no-overlap/comparability hardening. |
| 16 | Technical-QC complete attestation coverage | `MASTER_CAUGHT_COLD_MISS` | A requires only intersection, not full consumed-support coverage. |
| 17 | Synthetic render/round-trip | `COLD_APPEARS_UNDERWEIGHTED` | Frozen code lacks the normative mapping/round-trip implementation; static repair precedes runtime. |
| 18 | Full M3 evidence chain | `AGREE` | Neither frozen candidate supplies trustworthy complete claimability. |
| 19 | Resource controls | `COLD_CAUGHT_MASTER_MISS` | Static false-GREEN/timing defects exist before target-runtime validation. |
| 20 | Maturity / synthetic-only boundaries | `AGREE` | Both preserve `M1_CONTRACTED` and non-widening. |
| 21 | Tail uncertainty/derived state | `COLD_CAUGHT_MASTER_MISS` | A drops required T1 state from C2 output. |
| 22 | Observation-group idempotency identity | `COLD_CAUGHT_MASTER_MISS` | A omits the canonical Stage-attempt idempotency key from group identity. |
| 23 | B malformed enum values | `COLD_CAUGHT_MASTER_MISS` | B helper can raise `TypeError`; add tests, do not port unchanged. |
| 24 | B extra reported measurement fields | `MASTER_SHOULD_REVISE_WEIGHT` | Real consistency issue, but lower severity than the Master baseline assigned. |
| 25 | B selected-video-stream authority | `AGREE` | B narrow parser is not a general stream selector. |
| 26 | A verifier canonical-contract self-check | `MASTER_CAUGHT_COLD_MISS` | Missing plan-mandated certification self-check remains. |

### Cross-audit counts

For the durable handoff, "material agreement" counts root conclusions independently reached by both auditors, not every sentence-level overlap.

- **Material agreements:** 12
- **Surviving material Cold-only findings:** 6
- **Surviving material Master-only findings:** 4
- **Master findings materially reweighted/revised after Cold review:** 5

The six material Cold-only findings counted here are:

1. ordinary non-tail C2 source authority gap;
2. tail evidence-state loss;
3. observation-group idempotency omission;
4. resource evidence/full-suite timing static defects;
5. Candidate-B M-8 unhashable malformed-enum exception class;
6. Candidate-B exact historical B2 regression proof defect.

The four material Master-only findings counted here are:

1. normative schema/conformance drift/thinning;
2. incomplete technical-QC consumed-support attestation coverage;
3. static Task35/36 render/round-trip/full-chain reduction;
4. missing canonical-contract self-check in verifier certification provenance.

Minor surviving unique findings (for example stale lease recovery, pre-revision `supersedes`, optional no-overlap enforcement) remain in the repair ledger but are excluded from the material-only counts above.

---

# 6. Cold findings accepted by Master

The Master accepts the following Cold findings into the future reconciliation repair set:

## 6.1 Candidate A

- ordinary C2 producer must be bound to named source bytes / measured stream / derivation, not caller-provided table/digest/stream authority;
- tail boundary uncertainty/derived-not-observed state must survive C2 emission;
- observation grouping must bind the canonical Stage-attempt idempotency identity;
- resource claimability must be recomputed from persisted observations, not trust `resource_failure` summary flags;
- complete suite wall-clock measurement must actually cover every mandated phase;
- plan immutability must be deep enough that an existing revision cannot change by mutating nested maps;
- stale lease recovery is a valid bounded operational-readiness concern.

## 6.2 Candidate B

- report-level verifier/producer identity must not substitute for attestation-bound independence provenance;
- unhashable/list/dict enum-shaped M-8 inputs must deterministically reject rather than raise;
- B's current wrong-bytes test is not the exact historical B2 regression despite the implementation's correct remeasurement posture;
- selected-video-stream identity remains an integration requirement;
- B's run-manifest digest test is weaker than its name, though the persistence implementation itself is useful;
- helper-level malformed persisted-object handling may rely on a canonical upstream shape guard, but that boundary must be explicit.

---

# 7. Cold findings rejected or reweighted

No material Cold finding is rejected as a fabricated defect. Several are reweighted/qualified:

1. **Candidate A `export_eligible` semantics:** Cold is correct that the field can be misleading if consumed as policy authority, but the strongest static defect in the plan surface is cross-reference/deep immutability. Treat `export_eligible` as a semantic/policy-boundary hardening item unless/until a consumer uses it as actual production authorization. It is not independently promoted to blocker severity here.
2. **Synthetic render/round-trip as runtime-unresolved:** reweighted upward to static implementation deficiency. Runtime follows implementation repair.
3. **Candidate B non-VFR measurement-field mismatch:** retained, but reweighted downward from the Master's prior `MAJOR`; canonical integration should consume remeasured fields and make the persisted record internally consistent.
4. **Resource operational behavior:** Cold's static defects are accepted, while actual ceiling behavior remains runtime evidence after repair.

---

# 8. Master findings Cold missed

The following Master findings remain required even though Cold did not independently foreground them:

1. restore normative Appendix-A schemas and conformance tests;
2. technical QC must prove complete admissible verifier coverage of all evidence actually consumed for PASS, not merely one intersecting ref;
3. restore the actual Task-35 rendered-output mapping/reverse-round-trip contract;
4. restore Task-36 full refinement→decision→plan→placement→render→mapping→QC/attested-consumption chain;
5. restore the canonical-contract blob/self-check to certification evidence;
6. preserve the minor repairs for plan/no-overlap enforcement and pre-revision supersession identity.

These are not displaced by Cold's broader A-side findings.

---

# 9. Master findings revised after Cold review

The historical Master reports remain unchanged, but the future reconciliation should use these corrected weights:

1. **B verifier independence:** `MAJOR` integration gap → **blocker-level prohibition on direct adoption** of B's identity gate.
2. **B2 comparative strength:** `B_STRONGER` → **A stronger for the exact certified historical attack; B remains useful supplementary evidence/tests and fail-closed timing guidance**.
3. **B M-8 validator:** potentially reusable helper → **tests/adversarial cases reusable; helper requires repair before any direct adoption**.
4. **Resource controls:** primarily `RUNTIME_UNRESOLVED` → **static repair required first, then runtime validation**.
5. **B non-VFR reported-field binding:** prior `MAJOR` → **lower-severity integration/provenance requirement**, while B's attestation-identity defect becomes the actual high-severity issue.

---

# 10. Effect on Candidate-A defect-closure map

The earlier Master map covered only four A blockers. Cross-audit expands the selected repair frontier.

## A defects B partially helps

- reordered/unsupported presentation timing: B fail-closed policy/tests are useful;
- receipt source/digest/stream/subject equality: B additive checks are useful;
- run-manifest persistence: B atomic persistence primitive is useful.

## A defects B does not close

- true source-frame ordinals;
- ordinary named-byte-bound C2 production;
- tail evidence-state propagation;
- T10 mapping authority;
- observation-group idempotency binding;
- normative schemas;
- plan/deep immutability and exact decision/refinement/source binding;
- interval comparability;
- complete technical-QC coverage;
- exact candidate/run/suite/resource receipt binding;
- complete verifier provenance/self-check;
- normative Task35/36 chain;
- resource consistency/full-suite timing/recovery.

No Candidate-A blocker or major should be marked closed merely because Candidate B exists.

---

# 11. Effect on Candidate-B adoption map

## Direct adoption candidate

Only narrow, authority-neutral durability utilities are plausible direct-adoption candidates, especially the atomic run-manifest write/fsync/replace primitive, subject to its digest test being strengthened and canonical schema/staging integration.

## Test-only adoption

Prefer test-only adoption for:

- `ctts` fail-closed;
- edit-list fail-closed;
- ambiguous multiple timing-track fail-closed;
- all-probe naive-FPS-vs-enumerated-PTS discriminator;
- six historical M-8 mutations + bool endpoints;
- new list/dict `provider_status` and `method_kind` mutations;
- stream-index mismatch;
- verifier==producer attacks;
- absent paths and required-check tampering;
- additional B2 tamper/invented-digest cases.

Retain Candidate A's exact historical wrong-bytes-with-real-wrong-digests B2 regression as normative.

## Adapt before integration

- unsupported-timing refusal logic;
- receipt source/digest/subject/stream comparisons;
- run-manifest durability/staging concepts;
- focused M-8 constraints if a helper remains useful.

## Do not port unchanged

- B report-level verifier independence gate;
- B M-8 set-membership validator without scalar/hashability guards;
- B narrow measurement parser as a general production video parser;
- B wrong-bytes test as proof of the exact historical B2 attack.

---

# 12. Runtime-matrix cross-review and cost optimization

The Master sealed comparison proposed seven runtime items; Cold proposed ten. Cross-audit shows several Cold items are **static repair/test requirements that should not consume a separate DeepSeek validation lane**.

## 12.1 Questions resolved statically before runtime

Do not spend target-runtime tokens merely to decide whether these defects exist:

- ordinary C2 named-byte/source authority gap;
- true source-frame coordinate representation defect;
- T10 caller-residual exactness defect;
- observation-group idempotency omission;
- B report-level verifier identity channel;
- B M-8 unhashable exception channel;
- schema drift;
- plan/refinement/decision cross-reference defects;
- QC intersection-only coverage;
- missing Task35/36 implementation;
- resource-summary consistency defect;
- phase-C exclusion from complete-suite timing.

Fix these statically with regression tests first.

## 12.2 Optimized finite runtime matrix

After a repaired selected candidate is frozen, use **six** bounded runtime decisions:

### XR-1 — Exact target-Python authoritative suite

**Question:** does the exact repaired candidate run cleanly on macOS/Python 3.14.7 with all restored normative/adversarial tests?  
**Includes:** source-frame negatives/positives, M-8 extended malformed types, T10 adversarial tests, attestation identity contradictions, schemas, QC, plan, receipt.  
**Dependency:** Python-only.  
**PASS:** complete authoritative suite, no unexpected skips/errors, exact candidate/run identity persisted.  
**FAIL:** targeted repair/debug; no M3 evidence.

### XR-2 — Timing/selected-stream/FFmpeg cross-check

**Question:** do admitted synthetic timing facts agree with source-native measurement and does unsupported reorder/edit-list/multitrack timing fail closed?  
**Inputs:** CFR, VFR, rational/non-zero-origin, `ctts`/reorder, edit-list, multi-track synthetic fixtures with explicit selected stream.  
**Dependency:** Python + FFmpeg/ffprobe 9.0.1 where used as cross-check.  
**PASS:** admitted facts agree under frozen rational rules; unsupported cases block unless deterministic support exists.  
**FAIL:** timing/source-frame repair.

### XR-3 — Production-shaped B2 adversarial receipt path

**Question:** does the canonical receipt/verifier path reject the exact historical B2 attacks while honest evidence remains claimable?  
**Inputs:** CFR control, discriminating VFR fixture, wrong CFR bytes with their **real wrong-byte digests**, tampered VFR strings, invented digests, absent paths.  
**Dependency:** Python; FFmpeg only if fixture generation path requires it.  
**PASS:** honest synthetic chain passes; every forged/absent case fails closed.  
**FAIL:** B2 remains open.

### XR-4 — Exact candidate/run/receipt/durability binding

**Question:** is claimability bound to exact candidate SHA/tree, exact authoritative run manifest, actual suite result, verifier/QC evidence, resource evidence and durable persisted artifacts?  
**Attacks:** wrong/unbound SHA, fake pass count, missing module, stale/mismatched manifest, inconsistent resource evidence, missing/unstaged evidence, fresh-process read-back.  
**Dependency:** Python/filesystem.  
**PASS:** only exact consistent persisted chain is claimable.  
**FAIL:** repair receipt/run/durability binding.

### XR-5 — Restored Task35/36 synthetic round-trip/full chain

**Question:** does the implemented source→refinement→decision→plan→placement→rendered-output mapping→reverse round-trip→technical-QC chain satisfy property oracles without acquiring real authority?  
**Dependency:** Python plus the approved local synthetic render adapter; FFmpeg/ffprobe only if that adapter actually uses them.  
**PASS:** mappings/oracles/attestations agree and output remains synthetic/non-production.  
**FAIL:** repair mapping/render/QC/E2E chain.

### XR-6 — Complete-run resource ceilings

**Question:** does the repaired complete mandatory suite, including every phase, remain within wall/disk/concurrency ceilings and produce recomputable consistent evidence?  
**Dependency:** target macOS; includes any FFmpeg work that the selected suite legitimately invokes.  
**PASS:** wall ≤300 s, transient media ≤256 MiB, heavy concurrency=1, persisted observations and recomputed receipt result agree.  
**FAIL:** reliability/resource repair; never raise concurrency merely to force GREEN.

## 12.3 Runtime delta

- Cold's M-8, verifier-independence and T10 runtime rows are folded into XR-1 because their semantics are statically specified and should have exact regression tests before execution.
- Cold's durability/restart row is folded into XR-4.
- Cold's end-to-end row is folded into XR-5.
- Master timing/reorder items are consolidated into XR-2.
- Resource validation remains distinct as XR-6 because it is genuinely environment-sensitive.

This six-item matrix preserves the important falsification power while reducing duplicate DeepSeek/local-runtime work.

---

# 13. Remaining static disputes

**None requiring another reciprocal audit generation.**

There are many static repairs, but no unresolved auditor-vs-auditor authority conflict after exact-code adjudication. Differences are now either merged into one root defect or explicitly reweighted above.

The one-generation cross-audit rule should therefore hold; no Master→Cold→Master recursive review is justified.

---

# 14. Remaining runtime disputes/questions

No runtime execution is needed to settle the cross-auditor disagreements themselves.

After static repair and a new exact selected-candidate freeze, the six XR items above remain `NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED`.

Real/protected media, provider/cloud/model behavior, production export, real human editorial QC and Gate promotion remain outside this runtime matrix and outside current authorization.

---

# 15. Provisional impact on composition direction

Cold review **strengthens**, rather than weakens, the high-level direction:

## `COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

but with three important constraints:

1. Candidate A must receive a broader static repair packet than the Master baseline alone listed, especially ordinary C2 authority, tail state, observation-group identity and resource claimability.
2. Candidate B must be mined selectively. Its tests, fail-closed timing posture and durability primitives are valuable; its verifier-independence gate and current M-8 helper must not be copied wholesale.
3. Runtime validation should begin only after the static composition/repair candidate is complete and frozen.

Cold review supplies no evidence that Candidate A is unsalvageable and no evidence that Candidate B should become the base.

---

# 16. Explicit non-claims

This cross-review does **not**:

- edit or repair either candidate;
- edit any frozen baseline report;
- create a hybrid/selected branch;
- authorize DeepSeek execution;
- authorize protected/archive media;
- authorize provider/cloud/model work;
- authorize production rendering/export;
- promote Gate-3 maturity;
- claim target Mac/Python/FFmpeg GREEN;
- constitute final reconciliation;
- authorize a second reciprocal cross-audit generation.

Gate-3 authoritative maturity remains:

`M1_CONTRACTED`

---

# 17. Terminal cross-audit state

## `CROSS_AUDIT_CONVERGED_WITH_OPEN_REPAIRS`

The Cold Auditor materially improved the repair set and corrected several Master weights, while the Master baseline retained several unique normative/integration findings. The two independent evidence streams now converge on one bounded strategy suitable for final reconciliation:

**Candidate A substrate + selective Candidate B tests/primitives + fresh static repairs where neither candidate is sufficient → exact frozen selected candidate → six-item target-runtime validation matrix.**
