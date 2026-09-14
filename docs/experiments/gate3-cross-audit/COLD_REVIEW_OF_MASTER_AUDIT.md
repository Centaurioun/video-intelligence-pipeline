# Gate 3 Cross-Audit — Cold Review of Master Auditor

**Audit role:** Fresh Independent Cold Code Auditor  
**Review type:** One-generation reciprocal cross-audit — Cold review of Master baseline triple  
**Owned branch:** `audit/gate3-cold-code-auditor-v1`  
**Parent Cold Auditor head:** `133c47fb14281c5c5e7ab045ddc69a4bff8ae621`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Gate-3 maturity:** `M1_CONTRACTED`

## 1. Exact sealed inputs

### Cold baseline triple

- Cold A-only: `e4f99515e81b145e94ef56ca41f59714279737ed`
- Cold B-only: `84fbf79ac8caacf1b7591635a5dbe7170a5c1058`
- Cold A-vs-B: `133c47fb14281c5c5e7ab045ddc69a4bff8ae621`

### Master baseline triple

- Master A-only: `f71805b4d4f4543ce544c360cc66a72aae5ac806`
- Master B-only: `465f933a5c5ac0325a05a636f7905f13713a6591`
- Master A-vs-B: `a564fca78f2d6084fcddc467c3a40e6b2e2a9573`

### Frozen candidates

- Candidate A implementation: `b8af3378da7c9b84a07573f5c71ca03ae86f1087`
- Candidate A freeze record: `762d84fbf856d847993846a62ff7901433739f62`
- Candidate B implementation: `5a983d1487a879751b594fb59d53a317614d8092`
- Candidate B freeze record: `6d954fd311031939acd3047fb7a456a26bc0cd88`

The Master branch was re-verified at `a564fca78f2d6084fcddc467c3a40e6b2e2a9573`. Master A→B is exactly one report commit adding only `MASTER_AUDIT_B.md`; Master B→A-vs-B is exactly one report commit adding only `MASTER_A_VS_B.md`.

## 2. Authority, scope, and sealed-independence confirmation

The Cold role assignment permits exactly one reciprocal review after both baseline triples are frozen. That condition was satisfied before any Master report was opened in this Cold session.

The Cold baseline triple was already committed through `133c47fb14281c5c5e7ab045ddc69a4bff8ae621`. Only after re-reading the role assignment and verifying that sealed Cold head did this review read the Master reports for the first time.

This review uses the evidence precedence required by the owner:

1. governing authority;
2. direct frozen code/repository evidence;
3. executed evidence actually available;
4. inference.

The Master is not treated as a coordinator or higher-weight auditor. The Cold reports are not defended merely because they are Cold-authored. Historical reports are not edited.

No candidate code is changed. No hybrid branch is created. No final reconciliation is attempted.

## 3. Executive cross-review

The two baseline triples **substantially converge** on the central decision:

- Candidate A is the only viable full-system Gate-3 substrate;
- Candidate A is not safe as frozen and needs bounded static repair before target-runtime certification;
- Candidate B is a targeted challenger, not a replacement base;
- Candidate B contributes valuable fail-closed timing behavior, adversarial tests, receipt equality checks, and durability mechanics;
- Candidate B must not be wholesale adopted;
- neither candidate closes several authority-bearing seams;
- target-Mac/FFmpeg spending should occur only after static repair.

The Master materially improves the Cold picture in six places: the reduced Task-35/36 render/full-chain implementation, normative schema/conformance thinning, partial technical-QC attestation coverage, helper-only no-overlap enforcement, unchecked pre-revision supersession, and the production-caller-shaped B2 integration probe.

The Cold baseline materially improves the Master picture in eight places: ordinary non-tail C2 can be self-authored without named-byte derivation, tail evidence state is dropped, observation-group identity omits Stage-attempt idempotency, resource evidence has static false-GREEN paths, L2/L3 deep immutability/export semantics remain weak, stale lease recovery is absent, Candidate B M-8 can throw `TypeError` on unhashable enum-shaped values, and Candidate B's committed wrong-bytes test is not the exact historical wrong-bytes-with-real-wrong-digests attack.

Several severity/annotation differences reduce to scope rather than factual conflict. After direct code adjudication there is no remaining material static disagreement that changes the composition direction.

## 4. Report-by-report critique

### 4.1 Master A-only audit

The Master A audit is strong on source-frame semantics, reordered timing, exact candidate/run receipt binding, T10 mapping, plan/refinement linkage, Match comparability, verifier/run provenance, and repository-level conformance loss.

The strongest Master-only addition is A-BLK-4: the frozen Candidate-A `test_render_roundtrip.py` only proves that a synthetic artifact file exists and is non-production, while `test_m3_end_to_end.py` stops at generate→measure→refine→verify→synthetic decision→plan. It does not exercise the planned placement→render→mapping round trip→technical-QC/attested-consumption chain. This is a **static implementation deficit**, not merely an unexecuted runtime question. The Cold comparison therefore underweighted this surface.

The Master also correctly caught that Candidate A's schema suite was heavily thinned relative to normative Appendix A, that technical QC uses only a non-empty intersection between attested subjects and supporting refs, that no-overlap is a helper rather than a plan-construction invariant, and that pre-revision resolution accepts an arbitrary `supersedes` value.

The principal Master A omission is producer-side binding authority. `refine()` accepts a caller-supplied `PtsTable`, source digest and stream index for ordinary non-tail intervals, reads named bytes only for the tail special case, and then marks the result `produced_by_gate3_refinement_attempt=true`. `is_binding_eligible()` does not prove that ordinary C2 coordinates/digest/stream were derived from the named source bytes. Master A-MAJ-3 catches the weaker plan-consumer boundary but not this upstream source-authority defect.

The Master also misses the dropped T1 tail state, Stage-attempt idempotency omission in `observation_group_key`, the resource-evidence false-GREEN path, deep nested mutability/export semantics, and stale lease recovery.

### 4.2 Master B-only audit

The Master correctly identifies Candidate B's strategic value, incomplete persisted derivation-field binding, incomplete frozen-attestation validation, weak run-manifest digest test, and narrow stream-selector semantics.

However, two Master conclusions are too favorable.

First, Candidate B's M-8 helper does **not** satisfy its own `malformed fields never raise TypeError` contract. It uses set membership on `provider_status` and `method_kind` before proving scalar/hashable type. A list or dict value raises `TypeError`. The committed tests cover the six historical mutations and bool endpoints, but not this malformed enum class. This is a static implementation defect and should remain in the repair packet.

Second, Master describes the B wrong-bytes testing as an exact attack. The committed `test_expected_values_over_wrong_bytes_fail()` builds a report against the honest CFR+VFR pair and then verifies it using CFR bytes for both paths. The report still carries the original VFR fixture digest, so a digest-only verifier would already reject. The exact historical attack requires the **real digest of the wrong CFR bytes** while the caller asserts the expected VFR classification. Candidate B's implementation remeasures and would reject that attack, but the committed test does not prove it. Candidate A's test does.

Master B-MAJ-2 does identify the structural attestation problem, but its MAJOR weight understates exploitability if `bind_receipt_evidence()` is treated as a complete claimability predicate: top-level verifier/producer IDs can claim distinctness while the nested attestation omits or contradicts those identities. The Cold audit's direct logic probe demonstrated this false GREEN. The helper remains useful only behind canonical attestation validation.

Master B-MAJ-3 is a valid Master-only addition: the production-caller-shaped invented-digest B2 probe still must be exercised through the canonical receipt path.

### 4.3 Master A-vs-B comparison

The Master and Cold independently reached the same provisional direction:

`COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

The main matrix differences are mostly granularity:

- Master uses `COMPLEMENTARY` more often where Cold used `A_STRONGER` because B contributes tests/fail-closed policy even without full subsystem breadth.
- Cold uses `BOTH_DEFICIENT` on some B-out-of-scope surfaces where A exists but is authority-defective; Master uses `A_STRONGER` because A is still the only implementation.

Neither convention should drive selection by itself. Authority correctness matters more than comparative presence.

Two specific Master comparison annotations should be reweighted:

1. **B2 authority:** Master marks B stronger, but Candidate A owns the exact historical wrong-bytes-with-real-wrong-digests regression while Candidate B's corresponding committed test is weaker. B's all-probe discriminator and independent implementation remain useful. The post-cross-audit view is best treated as **complementary** rather than either candidate dominating.
2. **Resource controls:** Master marks runtime unresolved. There are already static defects: receipt claimability trusts `resource_failure` rather than recomputing recorded wall/disk/concurrency consistency, and the runner captures `complete_suite_wall_clock_seconds` before phase-C `test_suite_budget`. Runtime is still required later, but static repair comes first.

The Cold comparison must also revise one of its own annotations: synthetic render/round-trip was marked `RUNTIME_UNRESOLVED`; Master correctly shows that the planned round-trip/full-chain machinery is statically missing/reduced. Runtime cannot validate code that does not implement the required contract.

## 5. Material agreement / difference matrix

Every material item below uses exactly one permitted reciprocal-review annotation.

| # | Material issue | Annotation | Adjudication |
| --- | --- | --- | --- |
| 1 | A `source_frame` represented as PTS ticks | `AGREE` | Both identify the same T2 violation and false-GREEN path. |
| 2 | A reordered/`ctts`/DTS timing authority | `AGREE` | Both identify cumulative `stts` as insufficient presentation authority. |
| 3 | A receipt not bound to exact candidate/run/suite | `AGREE` | Both identify caller SHA/pass-count authority as invalid. |
| 4 | A Task-35/36 round-trip/full-chain reduction | `COLD_SHOULD_REVISE_WEIGHT` | Cold treated render primarily as runtime unresolved; Master correctly shows a static missing-contract defect. |
| 5 | A T10 mapping exactness | `AGREE` | Both reject caller residual/sample as sufficient exactness evidence. |
| 6 | A normative schema/conformance thinning | `MASTER_CAUGHT_COLD_MISS` | Direct schema/test inspection supports the Master finding. |
| 7 | A plan/refinement/decision linkage | `AGREE` | Both identify under-bound plan consumption. |
| 8 | A overlap/duplicate comparability | `AGREE` | Both require attributable compatible coordinate spaces. |
| 9 | A technical-QC partial attestation coverage | `MASTER_CAUGHT_COLD_MISS` | `QCReport.status` checks only a non-empty intersection. |
| 10 | A verifier tool/runtime/run provenance | `AGREE` | Both identify missing frozen provenance/clean run attribution. |
| 11 | A run-manifest attempt/output traceability severity | `COLD_SHOULD_REVISE_WEIGHT` | Cold split this across a major and a minor; Master correctly consolidates hard-coded attempt/idempotency + incomplete digest set as a major certification issue. |
| 12 | A no-overlap helper not plan-construction invariant | `MASTER_CAUGHT_COLD_MISS` | Valid bounded minor finding. |
| 13 | A pre-revision arbitrary `supersedes` | `MASTER_CAUGHT_COLD_MISS` | Direct code confirms caller value is not checked against the record being resolved. |
| 14 | A ordinary non-tail C2 is not named-byte/derivation bound | `COLD_CAUGHT_MASTER_MISS` | Master plan finding starts too late at L3; the producer itself accepts caller table/digest/stream. |
| 15 | A tail uncertainty/derived-not-observed state dropped | `COLD_CAUGHT_MASTER_MISS` | Master does not carry this T1 evidence-state loss into its repair set. |
| 16 | A observation-group key omits Stage-attempt idempotency | `COLD_CAUGHT_MASTER_MISS` | Required anti-retry-corroboration binding remains absent. |
| 17 | A resource-evidence false GREEN + phase-C timing exclusion | `MASTER_APPEARS_UNDERWEIGHTED` | Master treats resource mainly as runtime; code shows static certification defects before runtime. |
| 18 | A L2/L3 deep immutability + `export_eligible` semantics | `COLD_CAUGHT_MASTER_MISS` | Master catches linkage but not mutable nested structures / overbroad real-plan export eligibility. |
| 19 | A stale global heavy-lease lock | `COLD_CAUGHT_MASTER_MISS` | Minor fail-closed recovery/readiness issue survives. |
| 20 | B named-byte B2 remeasurement core | `AGREE` | Both accept the core byte-opening remeasurement design. |
| 21 | B reported reference-period/basis/stream not fully bound | `AGREE` | Master B-MAJ-1 and Cold m-01 are the same root defect. |
| 22 | B verifier-attestation authority split | `MASTER_APPEARS_UNDERWEIGHTED` | Master sees the structure but Cold proves a concrete false-GREEN channel; direct adoption requires blocker-level treatment. |
| 23 | B M-8 unhashable enum values can raise `TypeError` | `COLD_CAUGHT_MASTER_MISS` | Direct code/test inspection resolves this statically. |
| 24 | B committed wrong-bytes test is not exact historical real-wrong-digest attack | `MASTER_APPEARS_OVERWEIGHTED` | Master calls the attack matrix exact; the test leaves the prior fixture digest stale. |
| 25 | Production-caller-shaped B2 receipt attack still missing | `MASTER_CAUGHT_COLD_MISS` | Master B-MAJ-3 makes the integration requirement explicit; retain it. |
| 26 | B manifest digest test weaker than name | `AGREE` | Both classify as bounded test-strength issue. |
| 27 | B narrow `stream_index` is not selected-video-stream identity | `AGREE` | Both require canonical selected-stream/video binding. |
| 28 | Composition: A base + targeted B contribution | `AGREE` | Same independent provisional disposition. |
| 29 | Static repair must precede target-Mac/FFmpeg spend | `AGREE` | Both reject runtime GREEN as cure for static authority defects. |
| 30 | B-only `ACCEPT_FOR_COMPARISON` vs Cold `NEEDS_TARGETED_REPAIR` wording | `BOTH_PARTIAL` | Evidence is not actually divergent: B is valuable enough for comparison but unsafe for wholesale/direct adoption. Historical dispositions remain untouched. |

**Material `AGREE` count: 13.**

The remaining annotations are adjudicative deltas, not unresolved voting disputes.

## 6. Master findings accepted

The following Master findings are accepted into the combined repair record:

1. **Task-35/36 reduction is a static repair requirement.** The current render test is not a round-trip test in the normative sense, and the current M3 end-to-end test stops before placement/render/QC/attested technical consumption.
2. **Normative Appendix-A schema/conformance coverage must be restored.** The three-test `test_schemas.py` is materially weaker than the normative strengthened suite, and schema drift exists.
3. **Technical-QC PASS must require complete/per-check admissible verifier coverage, not merely one intersecting ref.**
4. **No-overlap must be enforced as a construction/validation invariant, not merely exposed as a helper that callers may omit.**
5. **Pre-revision resolution must prove that `supersedes` names the record being resolved.**
6. **The production-caller-shaped B2 forged/invented-digest probe must be run through the canonical receipt path before integrated B2 closure is claimed.**

The Master's higher weighting of run-manifest attempt/output traceability is also accepted: the combined hard-coded attempt/idempotency problem plus incomplete execution-surface digest inventory is MAJOR rather than a standalone minor hashing concern.

## 7. Master findings rejected or reweighted

### 7.1 B wrong-bytes attack described as exact

Rejected as stated. Candidate B's committed `test_expected_values_over_wrong_bytes_fail()` does not replace the report's fixture digest with the real digest of the wrong CFR bytes. It therefore cannot by itself distinguish a true remeasurement verifier from a digest-only verifier. Candidate B's implementation is still stronger than the test and should be retained as independent design evidence.

### 7.2 Candidate B receipt-attestation gap weighted only MAJOR

Reweighted upward **for direct-adoption safety**. The structural concern Master identifies is exploitable as a false GREEN: top-level IDs can be distinct while nested attestation provenance contradicts or omits that identity. This does not make Candidate B unfit for comparison, but it means `bind_receipt_evidence()` must not be adopted as the canonical claimability predicate unchanged.

### 7.3 Resource controls treated primarily as runtime unresolved

Reweighted to **static repair + later runtime validation**. The current receipt trusts `resource_failure`; it does not derive consistency from persisted wall/disk/concurrency observations. The runner's printed complete-suite duration is measured before phase C. Those are code facts independent of target runtime.

### 7.4 Master B2 comparative `B_STRONGER`

Reweighted to **complementary**. Candidate A has the stronger exact historical real-wrong-digest regression; Candidate B adds an independently authored all-probe discriminator and useful fail-closed timing posture. The selected suite should keep both strengths.

## 8. Cold findings Master missed that survive review

The following Cold-only findings remain supported after reading Master:

1. **Ordinary non-tail C2 binding can be self-authored.** Named bytes are re-read only for tail recomputation; ordinary refinement accepts caller `PtsTable`, digest and stream index, then can become binding-eligible.
2. **Tail evidence-state propagation is incomplete.** `DERIVED_NOT_OBSERVED` / uncertainty detail computed by tail logic is not preserved as a full C2 evidence-state contract.
3. **Observation-group identity omits the canonical Stage-attempt idempotency key.** Retry rows can therefore become distinct groups instead of one observation.
4. **Resource evidence has static false-GREEN paths.** Receipt trusts summary state; phase-C timing is excluded from the named complete-suite duration.
5. **L2/L3 deep immutability and export semantics remain weak.** Frozen dataclasses still carry mutable nested structures and `REAL` plan scope overstates export eligibility absent production/policy authorization.
6. **Heavy lease stale-lock recovery is absent.** A crash can leave the global lock and block later authorized execution.
7. **Candidate B M-8 can raise on unhashable enum-shaped malformed values.** The implementation contradicts its own no-TypeError contract.
8. **Candidate B's wrong-bytes test does not implement the exact historical wrong-bytes-with-real-wrong-digests attack.**

These additions do not change the composition direction; they enlarge the exact repair/test packet.

## 9. Cold findings that should be revised after Master review

Historical Cold reports remain immutable, but the current Cold position changes as follows:

1. **Synthetic render/round-trip is not merely runtime-unresolved.** Static Task-35/36 functionality is missing/reduced and must be repaired first.
2. **Schema/conformance becomes a material repair surface.** The prior Cold comparison over-credited A merely for owning schemas.
3. **Technical QC needs a complete attestation-consumption repair.** The prior Cold positive control was too broad.
4. **Run-manifest traceability receives higher severity.** Hard-coded attempt/idempotency identity and incomplete digests form one certification-provenance defect.
5. **No-overlap enforcement and pre-revision supersession enter the bounded repair packet.**
6. **Canonical B2 closure must include the production-caller-shaped receipt attack.**
7. **B2 A-vs-B ranking is revised from A-dominant to complementary:** retain A's exact historical regression and B's independent all-probe diagnostic/test ideas.

The Cold B-only historical disposition `NEEDS_TARGETED_REPAIR` is not rewritten. In semantic terms it and Master's `ACCEPT_FOR_COMPARISON` converge: B is valid comparative evidence but not safe for direct wholesale adoption.

## 10. Effect on Candidate-A defect-closure map

No Candidate-A load-bearing defect becomes fully closed merely by reading the Master reports or by Candidate B's existence.

The combined closure view is:

- **source-frame ordinals:** not closed; B only supplies fail-closed timing guidance;
- **reordered timing:** partially closed by B's refusal policy, not by full T8 support;
- **ordinary source-byte-bound C2:** not closed; B's receipt checks are downstream only;
- **receipt exact candidate/run binding:** partially closed conceptually by B equality/durability helpers, but canonical binding remains fresh repair;
- **Task35/36 round-trip/full chain:** not addressed by B;
- **T10 mapping:** not addressed by B;
- **schema/conformance:** not addressed by B;
- **plan/refinement/decision binding:** not addressed by B;
- **relation comparability:** not addressed by B;
- **technical-QC full coverage:** not addressed by B;
- **verifier provenance:** B contributes checks but introduces a distinct unbound identity risk; canonical attestation validation remains fresh repair;
- **run-manifest attribution/durability:** partially helped by B atomic persistence/staging utilities; unique attempt/full digest/candidate binding remain open;
- **tail evidence state:** not addressed by B;
- **observation-group idempotency:** not addressed by B;
- **resource consistency/complete timing:** not addressed by B;
- **deep L2/L3 immutability/export semantics:** not addressed by B;
- **no-overlap construction invariant:** not addressed by B;
- **pre-revision supersession identity:** not addressed by B.

The repair packet therefore grows in precision, not architectural breadth.

## 11. Effect on Candidate-B adoption map

### 11.1 Code that remains suitable as a direct or near-direct utility candidate

- `persist_run_manifest()` atomic write/fsync/replace and digest-of-persisted-bytes primitive;
- `durable_artifact_paths()` as a small staging-set utility, provided the authoritative runner actually consumes it.

These utilities still need canonical integration tests; they do not independently establish certification durability.

### 11.2 Code/ideas to adapt before integration

- fail-closed `ctts`, edit-list and ambiguous timing-track behavior, extended with explicit selected-video-stream identity;
- receipt source/digest/subject/observation/stream equality checks, behind complete canonical attestation validation;
- M-8 focused validation only after scalar/hashable type guards and integration into full reject-before-downgrade/original-claim behavior;
- all-probe naive-FPS-vs-enumerated-PTS discriminator as fixture-scoped diagnostic logic.

### 11.3 Tests to adopt even if B code is not adopted

- `ctts` must block unless deterministic presentation support exists;
- edit-list timing must block unless the canonical mapping is proven;
- ambiguous multi-track timing must block without explicit selection;
- six certified M-8 mutations + bool endpoints;
- **add** list/dict `provider_status` and `method_kind` cases found by Cold;
- B2 VFR-string tamper, invented-digest, absent-path and mandatory-check tamper;
- stream-index mismatch;
- verifier/producer identity equality;
- all-probe nominal-FPS discriminator.

Keep Candidate A's exact wrong-bytes-with-real-wrong-digests historical B2 regression as the normative attack, and add Master's production-caller-shaped canonical receipt probe.

### 11.4 B contributions to reject unchanged

- B's report-level verifier-independence authority channel;
- B's current M-8 helper as complete malformed-input closure;
- B's current wrong-bytes test as proof of the exact historical attack;
- B's parser as a general production ISO-BMFF/video-stream parser;
- Candidate B namespace as an alternate Gate-3 base.

## 12. Optimized runtime-matrix delta

The Master runtime matrix has seven rows; the Cold matrix had ten. Most of the difference is packaging, not distinct expensive measurements.

### 12.1 Questions that are now statically resolvable and should not consume target-Mac budget

Do **not** spend target-Mac/FFmpeg time to decide:

- ordinary C2 named-byte binding;
- source-frame coordinate representation shape;
- T10 exact-rational mapping logic;
- schema/conformance drift;
- plan/refinement/decision linkage;
- relation comparability;
- technical-QC full evidence coverage;
- observation-group idempotency binding;
- verifier-attestation field/cross-binding structure;
- Candidate B M-8 exception channels;
- Candidate B wrong-bytes-test structure;
- receipt candidate/run-manifest structural binding;
- resource-evidence consistency logic;
- Task35/36 API/chain completeness.

All are code/test/contract questions and must be repaired before runtime certification.

### 12.2 Cheap Python-only adversarial set before target-Mac certification

These can run on any authorized local Python environment while preparing the exact integrated SHA:

1. M-8 full malformed-field matrix, including unhashable list/dict enum cases.
2. Attestation identity attacks: same verifier/producer, contradictory top-level vs nested identity, omitted identity/runtime fields, wrong subject/digest/stream.
3. Receipt attacks: wrong candidate SHA, wrong/missing run manifest, fake pass count, missing mandatory suite module, inconsistent resource JSON.
4. B2 forged-report attacks using deterministic in-repo synthetic bytes, including the exact real-wrong-digest attack and production-shaped receipt path.
5. T10 mapping negative tests with forged zero residual and non-exact transform.
6. Schema/QC/plan/prerevision/relation negative conformance tests.

These are valuable but should be folded into the canonical suite rather than launched as separate expensive campaigns.

### 12.3 FFmpeg/ffprobe-required or strongly useful checks

Use FFmpeg/ffprobe only where it supplies independent container/runtime evidence:

- admitted CFR/VFR/rational-rate/non-zero-origin timing cross-checks;
- reordered/`ctts` behavior if the repaired canonical path supports rather than rejects it;
- render-output temporal/property verification only if the selected synthetic adapter actually uses FFmpeg/ffprobe.

No provider/model/API execution is needed.

### 12.4 Minimum indispensable target-Mac campaign

After static repair, use **one authoritative serial run under the single heavy lease** for the exact selected SHA, rather than seven or ten independent runs. That run should include four fixture/evidence groups:

1. **Timing group:** CFR control, discriminating VFR, rational-rate/non-zero-origin, plus `ctts`/reorder/edit-list/multi-track unsupported-or-supported probes; compare admitted facts with FFmpeg/ffprobe 9.0.1 where applicable.
2. **Authority/adversarial group:** exact B2 wrong-byte/tamper/invented-digest/absent-path attacks, M-8 malformed cases, attestation identity attacks, candidate/run/resource mismatch attacks.
3. **Full synthetic chain group:** refinement → synthetic editorial structure → plan → placement → rendered-output mapping/round trip → technical QC → verifier-attested consumption, preserving non-real authority.
4. **Durability/resource group:** exact candidate/run manifest, full-suite completeness, ≤300 s / ≤256 MiB / concurrency 1, atomic persistence, and fresh-process/restart read-back of all load-bearing evidence.

If the authoritative serial suite contains all four groups, no separate target-Mac campaign is needed for each prior matrix row. A single exact run can answer the remaining operational questions while minimizing local/API cost.

## 13. Remaining static conflicts

**No material auditor-vs-auditor static conflict remains unresolved after direct code adjudication.**

There remain many **static candidate defects**, but the auditors now converge that they are repair requirements rather than disputed facts. The highest-priority open static repairs are:

- source-frame/T8 authority;
- ordinary named-byte-bound C2 production;
- T10 measured round-trip exactness;
- normative schema restoration;
- full plan/QC/cross-record binding;
- verifier provenance;
- exact candidate/run/receipt/resource binding;
- Task35/36 full round-trip/M3 chain;
- observation-group idempotency;
- tail state;
- selected-video-stream identity;
- resource consistency and durable run attribution.

## 14. Remaining runtime questions

After a repaired exact SHA exists, runtime must still establish:

1. **Target interpreter compatibility:** the complete authoritative suite on macOS/Python 3.14.7.
2. **Local timing/tool agreement:** admitted synthetic container facts vs FFmpeg/ffprobe 9.0.1, with unsupported reorder/edit-list/multitrack cases failing closed unless explicitly implemented.
3. **Integrated synthetic chain behavior:** restored rendered-output mapping/round-trip, technical QC and verifier-attested consumption on real generated synthetic bytes.
4. **Resource/durability observations:** complete serial suite within 300 s / 256 MiB / concurrency 1, with persisted evidence surviving fresh-process read-back.

These are runtime validation questions, not unresolved static architecture disputes.

## 15. Impact on provisional composition direction

The reciprocal review **strengthens rather than changes** the independent composition direction:

`COMPOSE_A_BASE_WITH_B_TARGETED_REPAIRS`

Keep Candidate A as the full-system host because it uniquely contains the editorial/plan/placement/QC/render/runner/schema substrate. Do not preserve A's authority-bearing seams merely because they exist; the repair writer must receive an exact bounded repair packet.

Port Candidate B selectively:

- adopt its timing refusal tests/policy;
- adopt its adversarial test battery after fixing proof gaps;
- use its digest/subject/stream checks behind canonical attestation validation;
- use its manifest durability primitives with actual runner/staging linkage;
- reject its unsafe report-level independence channel and unchanged M-8 helper.

Fresh implementation remains required for the source-frame/T8 path, T10 mapping authority, full Task35/36 round-trip chain, and complete certification binding where neither candidate supplies a safe implementation.

No broad Gate-3 redesign is justified by current evidence.

## 16. Explicit non-claims / one-generation stop

This review does **not**:

- modify either frozen candidate;
- modify any historical Cold or Master report;
- create a selected/hybrid branch;
- merge or repair code;
- execute target-Mac/FFmpeg validation;
- authorize protected/archive media;
- authorize provider/cloud/model work;
- authorize production rendering/export/QC;
- promote Gate-3 maturity;
- constitute final reconciliation;
- answer a later Master reciprocal review;
- begin a second reciprocal-review round.

Gate-3 authoritative maturity remains exactly:

`M1_CONTRACTED`

## 17. Cross-audit state

`CROSS_AUDIT_CONVERGED_WITH_OPEN_REPAIRS`
