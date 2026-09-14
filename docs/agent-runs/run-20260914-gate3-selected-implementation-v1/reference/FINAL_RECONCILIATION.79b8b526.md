# Gate 3 Cross-Audit — Final Evidence-Based Reconciliation

**Audit role:** Context-Rich Master Auditor  
**Audit layer:** final reconciliation after sealed baselines + one-generation reciprocal cross-audit  
**Owned branch:** `audit/gate3-master-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  
**Reconciliation status:** `OWNER_CHECKPOINT_REQUIRED_BEFORE_IMPLEMENTATION`

---

## 1. Frozen evidence inventory

### 1.1 Frozen Candidate A

- implementation SHA: `b8af3378da7c9b84a07573f5c71ca03ae86f1087`
- documentation-only freeze SHA: `762d84fbf856d847993846a62ff7901433739f62`
- branch: `experiment/gate3-builder-a-reuse-v1`

### 1.2 Frozen Candidate B

- implementation SHA: `5a983d1487a879751b594fb59d53a317614d8092`
- documentation-only freeze SHA: `6d954fd311031939acd3047fb7a456a26bc0cd88`
- branch: `experiment/gate3-challenger-b-v1`

### 1.3 Master sealed baseline triple

1. `MASTER_AUDIT_A.md` — `f71805b4d4f4543ce544c360cc66a72aae5ac806`
2. `MASTER_AUDIT_B.md` — `465f933a5c5ac0325a05a636f7905f13713a6591`
3. `MASTER_A_VS_B.md` — `a564fca78f2d6084fcddc467c3a40e6b2e2a9573`

### 1.4 Cold sealed baseline triple

4. `COLD_AUDIT_A.md` — `e4f99515e81b145e94ef56ca41f59714279737ed`
5. `COLD_AUDIT_B.md` — `84fbf79ac8caacf1b7591635a5dbe7170a5c1058`
6. `COLD_A_VS_B.md` — `133c47fb14281c5c5e7ab045ddc69a4bff8ae621`

### 1.5 Reciprocal cross-reviews

7. `MASTER_REVIEW_OF_COLD_AUDIT.md` — `10699bb5a9c002a1953f34205581f00a242daa70`
8. `COLD_REVIEW_OF_MASTER_AUDIT.md` — `9eaaef24f0809499c1e9dafd4de57bb4eb6202e4`

Both reciprocal reviews end in `CROSS_AUDIT_CONVERGED_WITH_OPEN_REPAIRS`. No second auditor-to-auditor reply generation is authorized or needed.

---

## 2. Governing authority hierarchy

This reconciliation uses the following precedence:

1. explicit owner authorization;
2. frozen Gate-3 governing specification/design;
3. approved implementation plan;
4. canonical contracts and exact authority-bound records;
5. direct exact-SHA repository evidence;
6. attributable executed evidence;
7. audit inference.

Load-bearing authority includes:

- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` (`G3-DESIGN-v1`);
- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-owner-resolutions-addendum.md`;
- `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`;
- `docs/architecture/CANONICAL_CONTRACTS.md`, immutable canonical-contract blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`;
- the certified B2/M-8 repair evidence present at authority base `50fa58344c77188cb240b77e49a7c974c6a5b2cc`.

The following remain frozen and are not reopened: T1–T11, evidence classes, the synthetic/protected-media boundary, measurement-first/render-second architecture, separate independent verifier requirement, human editorial gate, and the M3 authorization ceiling.

---

## 3. Final reconciliation disposition

# `COMBINE_COMPATIBLE`

This does **not** mean merging the two candidate branches wholesale.

The reconciled construction is:

1. use Candidate A as the only viable full-system implementation substrate;
2. repair Candidate A's demonstrated authority-bearing defects;
3. selectively adopt only bounded Candidate-B utilities/concepts/tests that survive cross-audit;
4. reject Candidate-B authority channels shown unsafe for direct adoption;
5. implement fresh targeted repairs where neither candidate is correct;
6. freeze one exact selected implementation SHA;
7. only then run the minimum target-Mac validation campaign.

Candidate A is not accepted as-is. Candidate B is not accepted as a standalone base. Neither frozen candidate is certification-ready.

---

## 4. Exact proposed selected implementation base

### 4.1 Proposed base SHA

**Selected implementation base:**

`b8af3378da7c9b84a07573f5c71ca03ae86f1087`

This is Candidate A's **implementation SHA**, not its documentation-only freeze SHA.

### 4.2 Why the freeze SHA is not the implementation base

`762d84fbf856d847993846a62ff7901433739f62` adds only `BUILDER_A_FREEZE.md`. It is useful audit provenance but adds no implementation semantics. Carrying it into the selected implementation lineage would couple an implementation branch to a role-specific freeze document without technical benefit.

The future selected branch should therefore begin directly from `b8af3378...` and preserve the freeze record by reference in its own provenance documents.

### 4.3 Proposed selected branch name

`experiment/gate3-selected-candidate-v1`

This branch is **specified only** by this reconciliation. It is not created here.

---

## 5. Reconciled finding register

The reciprocal review leaves no material auditor-vs-auditor static conflict. The historical reports remain immutable, but the final finding state is:

| Surface | Final reconciliation | State |
| --- | --- | --- |
| Candidate A as full-system substrate | retain as base | `STATIC_REPAIR_REQUIRED` |
| ordinary non-tail C2 source authority | caller-authored authority path exists | `STATIC_REPAIR_REQUIRED` |
| `source_frame` | true retained presentation ordinals absent | `STATIC_REPAIR_REQUIRED` |
| reordered / `ctts` / DTS timing | A overclaims; B fail-closed posture is safer | `STATIC_REPAIR_REQUIRED` |
| selected video-stream identity | neither candidate supplies canonical generic binding | `STATIC_REPAIR_REQUIRED` |
| T1 tail state | derivation exists but required uncertainty/state is not fully preserved | `STATIC_REPAIR_REQUIRED` |
| T7 VFR classification | A canonical logic retained; B supplies corroborating diagnostic tests | retained + tests |
| B2 core byte authority | A retains exact historical attack; both remeasure named bytes | retained + integration test |
| T10 mapping | no acceptable implementation in either frozen candidate | `STATIC_REPAIR_REQUIRED` |
| M-8 ingress | A is canonical host; B validator unsafe unchanged; B tests valuable | `STATIC_REPAIR_REQUIRED` |
| observation grouping | Stage-attempt idempotency is missing from group identity | `STATIC_REPAIR_REQUIRED` |
| original-claim/evidence preservation | A architecture retained | retain |
| source digest / revision / stream binding | partial; strengthen producer + verifier + receipt chain | `STATIC_REPAIR_REQUIRED` |
| verifier independence | A attestation-bound identity is safer; B report-level channel rejected | `STATIC_REPAIR_REQUIRED` |
| verifier provenance | complete frozen representation/runtime/self-check absent | `STATIC_REPAIR_REQUIRED` |
| receipt candidate/run binding | caller SHA/pass-count false-GREEN path exists | `STATIC_REPAIR_REQUIRED` |
| run-manifest durability/identity | A host + B atomic persistence; exact attribution still absent | `STATIC_REPAIR_REQUIRED` |
| resource evidence | static consistency/timing/recovery gaps exist | `STATIC_REPAIR_REQUIRED` |
| Appendix-A schemas/conformance | Candidate A drift/thinning must be restored | `STATIC_REPAIR_REQUIRED` |
| edit-plan binding/immutability | A is host but under-bound/shallowly immutable | `STATIC_REPAIR_REQUIRED` |
| pre-revision resolution | `supersedes` identity under-checked | `STATIC_REPAIR_REQUIRED` |
| Match overlap/duplicate | coordinate comparability under-specified in implementation | `STATIC_REPAIR_REQUIRED` |
| no-overlap placement | helper exists; universal construction invariant absent | `STATIC_REPAIR_REQUIRED` |
| technical QC | complete consumed-support verifier coverage absent | `STATIC_REPAIR_REQUIRED` |
| synthetic render/round-trip | normative Task-35 behavior absent/reduced | `STATIC_REPAIR_REQUIRED` |
| full Task-36/M3 chain | static integration chain incomplete | `STATIC_REPAIR_REQUIRED` |
| target Mac/Python/FFmpeg behavior | exact selected SHA not yet executed | `RUNTIME_DECISION_REQUIRED` |
| protected/archive media, provider/model, production export | unauthorized and unobserved | `NOT_OBSERVED` |

---

## 6. Candidate-A retain map

The following Candidate-A substrate is retained unless a listed repair below touches its boundary:

- Gate-3-local package ownership and no direct Gate-0 implementation dependency;
- exact rational/time-base primitives, including `TimeBase(1, media_timescale)` semantics;
- T3 start/end snapping semantics;
- T4 exact arithmetic / display-only projection discipline;
- T5 half-open duration model;
- measured-span-primary T7 with declared rate confirmatory only;
- T9 discontinuity prohibition;
- T11 exact-rational timeline representation;
- evidence-preserving ingress / original-claim retention model;
- separate refinement-request envelope;
- presentation manifest and non-authorizing score/rank semantics;
- human/synthetic-human principal separation;
- timeline placement substrate (subject to invariant repair);
- separate verifier entry point (subject to attestation/provenance repair);
- synthetic fixture generation and no committed binary media model;
- single-heavy-execution/concurrency-1 framework (subject to resource/recovery repair);
- synthetic render non-production boundary (`production_eligible=false`);
- `M1_CONTRACTED` and all synthetic/protected-media non-claims.

---

## 7. Canonical static repair register

The audit findings are normalized into **15 root repair items**. Duplicate Master/Cold wording is collapsed here.

### FR-01 — Named-byte-bound ordinary C2 source authority

- **Severity:** BLOCKER
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** ordinary non-tail `refine()` can accept caller-authored `PtsTable`, digest and stream index, then emit a record eligible for source binding without proving those facts came from the named bytes.
- **Authority:** provenance-based binding; §9 binding domains; measurement-first source-byte authority.
- **Affected:** `src/gate3/refinement.py`, `container.py`, `pts.py`, `evidence.py`, `verify.py`, refinement schema/tests.
- **Remedy:** binding-eligible C2 production must derive/validate source coordinates, source digest and selected stream from named source bytes or from a persisted measurement artifact whose identity is itself byte-bound and verified. Caller-provided tables may be request/test inputs but may not independently create binding authority.
- **Acceptance test:** forged caller table/digest/stream that disagrees with named bytes cannot yield binding eligibility; honest named-byte derivation does.
- **Dependency:** foundation for FR-02, FR-07, FR-11, FR-15.
- **Candidate B contribution:** receipt-side digest/stream comparison provides design guidance only; no B C2 implementation exists.

### FR-02 — Presentation-order `source_frame`, selected-video-stream identity and T8/reorder safety

- **Severity:** BLOCKER
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** A uses PTS ticks as `source_frame`, does not preserve true duplicate-retained presentation ordinal identity, and can label cumulative `stts` timing as presentation PTS without `ctts`/DTS evidence. Neither candidate establishes canonical selected video-stream identity.
- **Authority:** T2, T8, §9.
- **Affected:** `container.py`, `pts.py`, `ordinal.py`, `refinement.py`, `verify.py`, fixture generator/catalog, refinement schema and temporal/ordinal/container/verifier tests.
- **Remedy:** separate source-PTS and source-frame coordinate representations. `source_frame` must be 0-based retained presentation ordinal. Bind to an explicitly selected video stream. Until full deterministic composition/reorder support exists, fail closed for `ctts`, unsupported edit-list origin mapping, or ambiguous timing tracks.
- **Acceptance test:** duplicate PTS retain distinct ordinals; decode-order cannot populate `source_frame`; supported intra-only fixture binds correctly; reordered/unsupported fixture either derives presentation/DTS evidence correctly or returns a deterministic blocker.
- **Dependency:** FR-01 first.
- **Candidate B contribution:** adapt its fail-closed `ctts`, edit-list and ambiguous-multitrack posture/tests; do not port its narrow parser as a general stream authority.

### FR-03 — Tail-boundary uncertainty and derivation-state preservation

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** measured tail derivation is computed but the required T1 boundary uncertainty / derived-not-observed state is not fully preserved in C2 output.
- **Authority:** T1/T5.
- **Affected:** `temporal.py`, `refinement.py`, refinement schema, `test_temporal_tail.py`, `test_refinement.py`.
- **Remedy:** persist explicit tail marker, measured derivation, boundary uncertainty/assertion state, and source measurement references without conflating `last_frame_extent` with interval end.
- **Acceptance test:** tail record carries the required state/provenance and cannot become binding before admissible measured end-boundary evidence exists.
- **Dependency:** FR-01 measurement identity.
- **Candidate B contribution:** none.

### FR-04 — T10 mapping authority

- **Severity:** BLOCKER
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** zero caller-provided residual/sample can manufacture `exact` without proving an exact-rational transform and actual sampled round trip.
- **Authority:** T10.
- **Affected:** `mapping.py`, mapping schema, `test_mapping.py`, later render tests.
- **Remedy:** compute validation from the transform and enumerated PTS; `exact` requires exact-rational eligibility **and** measured zero residual; bounded nonzero residual is `quantized`; unbounded is `unverified` and inadmissible for binding/PASS.
- **Acceptance test:** forged zero residual on non-exact/piecewise transform cannot become exact; exact rational identity/affine sample can.
- **Dependency:** FR-01/FR-02 for source coordinates.
- **Candidate B contribution:** none.

### FR-05 — Ingress constrained-field completeness + Stage-attempt observation-group identity

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** A's canonical ingress is the correct host but its observation-group key omits the canonical Stage-attempt idempotency key; B's standalone validator can throw on unhashable enum-shaped malformed values.
- **Authority:** approved ingress hardening; no row-volume corroboration; reject-before-downgrade; M-8 repair packet.
- **Affected:** `ingress.py`, ingress schema, `test_ingress.py`.
- **Remedy:** keep A reject/downgrade/original-claim engine; bind `observation_group_key` to Stage idempotency identity; ensure every constrained field deterministically rejects malformed scalar/container forms without exception.
- **Acceptance test:** original six M-8 mutations + bool endpoints + list/dict `provider_status` + list/dict `method_kind` produce deterministic dispositions, never `TypeError`; retries sharing logical Stage idempotency collapse to one observation group.
- **Dependency:** none beyond authority record availability.
- **Candidate B contribution:** tests only; reject its current validator unchanged.

### FR-06 — Complete verifier attestation, attestation-bound independence and canonical-contract self-check

- **Severity:** BLOCKER
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** A is the safer independence host but omits complete tool/runtime/run provenance and canonical-contract self-check; B introduces an unsafe report-level verifier/producer identity channel.
- **Authority:** approved §11 frozen verifier-attestation representation; independent path required for technical PASS.
- **Affected:** `verify.py`, `evidence.py`, verifier-attestation schema, `scripts/verify-gate3.py`, verifier/evidence/contract tests.
- **Remedy:** validate and emit the complete frozen attestation: subject refs, verifier/producer entry-point identities, unique attempt identity, named inputs, method/config digest, observed result, agreement, independence, residual/tolerance, tool/runtime identity, `NOT_OBSERVED`. Independence identity must live in/cross-bind to the attestation. Restore canonical-contract blob self-check.
- **Acceptance test:** same-path producer/verifier, omitted identity, contradictory top-level/nested identity, wrong subject/digest/stream, missing runtime identity or contract mismatch all fail closed.
- **Dependency:** FR-01/FR-02 measurement identity.
- **Candidate B contribution:** adapt digest/subject/stream comparisons only; **reject** report-level verifier-independence logic.

### FR-07 — Exact candidate/run/suite receipt and production-shaped B2 certification binding

- **Severity:** BLOCKER
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** receipt trusts caller `candidate_sha`, pass count and summary fields instead of authoritative persisted run evidence; B2 has not yet been proven through the final production-shaped receipt path.
- **Authority:** exact-attribution/certification rules; B2 repair packet; §11/§13.
- **Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt/B2/E2E tests.
- **Remedy:** receipt consumes an exact persisted run manifest for the selected candidate SHA and attempt; derives suite completeness/success from it; requires referenced verifier/B2/QC/round-trip/resource evidence; rejects `UNBOUND`, mismatched SHA/run, arbitrary pass scalars, absent evidence or contradictory persisted digests.
- **Acceptance test:** honest exact run is eligible; wrong candidate SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact wrong-byte-with-real-wrong-digests attack, tampered VFR strings and invented digests all block claimability through the real receipt call path.
- **Dependency:** FR-06, FR-08, FR-09, FR-14, FR-15.
- **Candidate B contribution:** adapt source/digest/subject/stream equality checks; port supplementary B2 adversarial tests; retain Candidate A's exact historical wrong-byte regression as normative.

### FR-08 — Run-manifest attempt identity, full digest inventory, atomic persistence and durable staging

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** A hard-codes attempt/idempotency identity and omits execution-relevant nested/scripts/fixture surfaces from digest inventory; persistence/staging is weak.
- **Authority:** canonical run-manifest / attempt-vs-idempotency rules; exact rebuild/attribution requirement.
- **Affected:** `runmanifest.py`, `scripts/run-gate3-suite.sh`, run-manifest schema/tests.
- **Remedy:** unique immutable run/attempt identity per execution; separate logical idempotency; digest all load-bearing code/tests/schemas/scripts/fixture metadata/config; atomically persist exact manifest bytes; explicitly stage all durable evidence paths used by receipt.
- **Acceptance test:** repeated runs have distinct attempts but appropriate shared idempotency; mutation/removal of any load-bearing surface changes/fails digest inventory; persisted manifest digest independently recomputes; fresh-process read-back resolves all referenced artifacts.
- **Dependency:** FR-10 schema shape.
- **Candidate B contribution:** **direct adopt** its atomic persistence primitive and durable-artifact-path utility, then wire them into A's canonical runner.

### FR-09 — Resource evidence consistency, complete timing and stale-lease recovery

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** receipt can trust inconsistent `resource_failure`; complete-suite timing excludes phase C; fixed global lock has no bounded stale-owner recovery.
- **Authority:** owner ceilings 300 s / 256 MiB / concurrency 1; negative evidence on ceiling failure; operational restart/recovery discipline.
- **Affected:** `lease.py`, `scripts/run-gate3-suite.sh`, `receipt.py`, lease/suite-budget/receipt tests.
- **Remedy:** recompute consistency from observed wall/disk/concurrency fields; measure the whole authoritative suite including phase C; record lease ownership/attempt identity and add bounded stale-lock recovery without allowing concurrent heavy runs.
- **Acceptance test:** self-inconsistent resource JSON blocks; intentional ceiling violations are negative evidence; full timing includes all phases; stale dead-owner lock recovers deterministically while a live owner still blocks concurrency.
- **Dependency:** FR-08 run identity.
- **Candidate B contribution:** none beyond persistence utility.

### FR-10 — Restore normative Appendix-A schemas and conformance tests

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** Candidate A's schemas/tests are materially thinned/drifted relative to normative Appendix A.
- **Authority:** implementation plan Task 26 / Appendix A.13; frozen design record shapes.
- **Affected:** `schemas/gate3/*.json`, `schema_subset.py`, `test_schemas.py`, `test_contract_compat.py`.
- **Remedy:** restore required/optional fields, closed vocabularies, conditionals and exact normative record shapes including verifier runtime/provenance and mapping/QC fields; restore strengthened negative conformance matrix.
- **Acceptance test:** all normative positive examples validate; every required missing/extra/invalid-token/conditional negative fails deterministically; canonical contract blob stays unchanged.
- **Dependency:** coordinate with FR-03/04/06/08/11/14 shapes.
- **Candidate B contribution:** none.

### FR-11 — Immutable/versioned editorial-plan chain, exact cross-links, pre-revision supersession and non-production export semantics

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** A plan records are only shallowly immutable, under-check decision→refinement→source revision identity, accept weak refinement shapes, overstate `export_eligible`, and pre-revision resolution does not prove the superseded record identity.
- **Authority:** approved L2/L3 immutability/versioning; pre-revision §7; human editorial gate; production remains unauthorized.
- **Affected:** `plan.py`, `editorial.py`, `prerevision.py`, related schemas/tests.
- **Remedy:** deep immutable projections/versioning; consume binding-eligible exact refinement revisions; prove decision references that refinement/revision/source; `supersedes` must match the actual prior record; real-plan structural status must not imply production export authorization.
- **Acceptance test:** mutation after construction cannot alter prior revision digest/content; mismatched decision/refinement/source or arbitrary `supersedes` is rejected; no synthetic or merely REAL-scoped plan becomes production-export eligible.
- **Dependency:** FR-01/FR-03/FR-06; schema FR-10.
- **Candidate B contribution:** none.

### FR-12 — Typed Match overlap/duplicate comparability

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** raw numeric endpoints can be compared across incompatible revision/stream/domain/time-base coordinates.
- **Authority:** canonical interval comparison and explicit Match relation rule.
- **Affected:** `relations.py`, relation tests; mapping metadata where a validated mapping is needed.
- **Remedy:** require same attributable coordinate space or an admissible validated mapping before emitting `DUPLICATE`/`OVERLAP`; otherwise record non-comparability/no determination.
- **Acceptance test:** numerically identical intervals from different revisions/streams/domains cannot become Match relations without proven mapping; comparable intervals still classify correctly.
- **Dependency:** FR-04 mapping rules.
- **Candidate B contribution:** none.

### FR-13 — No-overlap as construction invariant

- **Severity:** MINOR-to-MAJOR integration invariant
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** no-overlap exists as a helper rather than an unavoidable plan/placement validation step.
- **Authority:** initial scope forbids transition/timeline overlap.
- **Affected:** `placement.py`, `plan.py`, placement/plan/E2E tests.
- **Remedy:** plan/placement construction or validation must always enforce same-track non-overlap.
- **Acceptance test:** overlapping same-track placements cannot produce a valid plan even when caller omits explicit helper invocation.
- **Dependency:** FR-11 plan model.
- **Candidate B contribution:** none.

### FR-14 — Complete technical-QC verifier coverage

- **Severity:** MAJOR
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** A can PASS technical QC when only one supporting ref intersects verifier-attested subjects while other consumed evidence remains unverified.
- **Authority:** §§11 and 13; any consumed deterministic `MEASURED`/`MATCHED` support for technical PASS requires admissible independent verification.
- **Affected:** `qc.py`, `evidence.py`, verifier/QC schema/tests.
- **Remedy:** bind evidence per check or require complete consumed-support coverage; every support item contributing to PASS must be admissibly covered by an `AGREE`, independent verifier attestation.
- **Acceptance test:** one verified + one unverified support cannot PASS; full verified support can; editorial synthetic QC remains blocked.
- **Dependency:** FR-06 verifier; FR-10 schemas.
- **Candidate B contribution:** adapted digest/subject/stream checks may strengthen upstream identity only.

### FR-15 — Restore Task-35 rendered-output mapping/reverse round trip and Task-36 full synthetic M3 chain

- **Severity:** BLOCKER
- **State:** `STATIC_REPAIR_REQUIRED`
- **Root defect:** current render adapter only writes a custom blob and current M3 test stops before placement→render→mapping→round-trip→technical-QC/attested consumption.
- **Authority:** measurement-first/render-second design; implementation plan Tasks 35–36; T10; synthetic-only render authorization.
- **Affected:** `render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py`, `test_render_roundtrip.py`, `test_m3_end_to_end.py`, related schemas.
- **Remedy:** keep render synthetic/non-production, but emit attributable rendered-output mapping, support reverse resolution from output to timeline/source under declared mapping, then exercise full synthetic chain through placement, render, mapping validation, technical QC, independent attestation and receipt consumption.
- **Acceptance test:** honest synthetic chain round-trips within declared exact/quantized rule and reaches only synthetic technical candidate state; mapping mismatch, wrong source/stream, incomplete attestation/QC, or production/real-authority leakage fails closed.
- **Dependency:** FR-01/02/04/06/07/11/13/14.
- **Candidate B contribution:** none to renderer/full chain.

### Static repair count

**15 canonical static repair items.**

No additional broad architecture research is justified by current evidence.

---

## 8. Candidate-B final adoption safety map

The final adoption categories below concern **code/material porting into the future selected A-based branch**, not whether Candidate B had audit value.

| B contribution | Final category | Ruling |
| --- | --- | --- |
| fail-closed `ctts` behavior | **ADAPT** | port refusal semantics/tests into canonical selected-stream path |
| fail-closed edit-list origin behavior | **ADAPT** | port safety boundary; support only if deterministic mapping exists |
| ambiguous multi-timing-track fail-closed behavior | **ADAPT** | port with explicit selected-video-stream identity |
| B2 measurement/discriminator implementation as a parallel canonical replacement | **REJECT** | A already has stronger canonical B2 core/exact historical regression; retain B as corroborating design evidence, not a second authority path |
| B2 adversarial test matrix | **TEST_ONLY** | port supplementary tamper/absent/invented-digest tests; A exact historical real-wrong-digest attack remains normative |
| all-probe naive-FPS-vs-enumerated-PTS discriminator | **TEST_ONLY** | port fixture-scoped diagnostic test/helper; never generalize nominal FPS as source truth |
| M-8 mutation battery + bool endpoints | **TEST_ONLY** | port and extend with Cold list/dict enum cases |
| current B M-8 validator | **REJECT** | unhashable enum-shaped inputs can raise; A ingress is canonical host |
| receipt digest/subject/observation/stream checks | **ADAPT** | port behind full canonical attestation + exact run/candidate binding |
| report-level verifier-independence logic | **REJECT** | creates split/unbound authority channel; independence stays attestation-bound |
| atomic `persist_run_manifest()` primitive | **DIRECT** | safe bounded durability utility; add independent digest-recompute test |
| `durable_artifact_paths()` utility | **DIRECT** | safe bounded staging-set utility; evidence exists only once authoritative runner consumes it |

### Candidate-B adoption counts

- **DIRECT:** 2
- **ADAPT:** 4
- **TEST_ONLY:** 3
- **REJECT:** 3

Total classified contributions: **12**.

---

## 9. Fresh-repair requirements

The following cannot be solved by simply choosing A or B code and therefore require new targeted implementation on the selected A base:

- true duplicate-retained `source_frame` C2 ordinal representation and verifier re-derivation;
- generic canonical selected-video-stream identity;
- full T8 presentation/reorder support if support is desired beyond fail-closed rejection;
- T10 measured sampled round-trip authority;
- exact ordinary C2 byte-bound producer path;
- complete verifier-attestation validator/runtime provenance/self-check;
- exact candidate/run/suite receipt binding;
- deep immutable edit-plan/cross-reference semantics;
- safe typed Match comparability;
- complete technical-QC support coverage;
- rendered-output mapping/reverse round trip and full Task-36 chain.

These are bounded implementation repairs, not permission to redesign Gate 3.

---

## 10. Dependency-ordered bounded repair packet

Implementation must use TDD for every behavior change. Each item begins with a failing authority-derived regression before production code changes.

### Phase P1 — source authority and temporal truth

1. **FR-01** named-byte-bound ordinary C2 authority.
2. **FR-02** source-frame / selected stream / reorder safety.
3. **FR-03** tail state preservation.
4. **FR-04** T10 mapping authority.

Port B timing negative tests in RED form before changing A timing code.

### Phase P2 — ingress + normative record shapes

5. **FR-05** M-8 class completeness + observation-group Stage idempotency.
6. **FR-10** Appendix-A schema/conformance restoration, updated to the now-correct P1 record shapes.

Port B M-8 mutation tests first; add Cold unhashable cases before GREEN.

### Phase P3 — independent verification, run identity and claimability

7. **FR-06** complete attestation/provenance/self-check.
8. **FR-08** run-manifest identity/digests/atomic persistence/staging.
9. **FR-09** resource consistency/full timing/stale recovery.
10. **FR-07** receipt exact candidate/run/suite/B2/QC/round-trip binding after the evidence producers above are stable.

Port B receipt mismatch tests and direct persistence utilities here; explicitly prohibit B report-level independence logic.

### Phase P4 — editorial/plan/relations/QC

11. **FR-11** immutable plan + exact decision/refinement/source/pre-revision links + export non-authorization.
12. **FR-12** typed Match comparability.
13. **FR-13** no-overlap construction invariant.
14. **FR-14** complete technical-QC verified-support coverage.

### Phase P5 — synthetic render and full M3 structural chain

15. **FR-15** restore rendered-output mapping/reverse round trip and full Task-36 chain.

No target-Mac certification run occurs until all fifteen static repair acceptance suites are GREEN for the exact selected branch bytes.

---

## 11. Final minimum runtime matrix

The two audit runtime matrices are reconciled into **one authoritative serial target-Mac campaign with four evidence groups**. This avoids spending DeepSeek/local-runtime budget on static defects already known from code.

All four groups execute against one exact frozen selected implementation SHA under the single heavy-execution lease. Python 3.14.7 compatibility is therefore tested globally, not as a redundant separate campaign.

### RT-01 — Source timing and local-tool agreement

- **Question:** does the repaired selected path admit only authority-correct source timing and either correctly handle or explicitly block unsupported reorder/origin/multitrack cases?
- **Subsystem:** container → measurement → refinement → verifier.
- **Inputs:** synthetic CFR control, discriminating VFR, rational-rate/non-zero-origin, duplicate-PTS source-frame fixture, plus `ctts`/reorder, edit-list and multi-track probes.
- **PASS:** supported facts agree with exact in-repo oracles and FFmpeg/ffprobe 9.0.1 where used; `source_frame` is retained presentation ordinal; unsupported cases fail closed unless deterministic support is actually implemented.
- **FAIL:** `stts` decode timing silently becomes presentation PTS; wrong stream binds; nominal FPS creates exact frame position; unsupported timing becomes binding.
- **Runtime:** target macOS + Python 3.14.7; FFmpeg/ffprobe required/strongly useful for cross-checks.
- **Evidence artifact:** persisted container measurement + verifier report + timing test manifest.
- **Failure consequence:** targeted temporal repair; no certification.

### RT-02 — Authority/adversarial certification attacks

- **Question:** does the integrated certification chain reject every known caller-authored authority attack?
- **Subsystem:** ingress, B2 verifier, attestation, run manifest, resource validation, receipt.
- **Inputs:** exact wrong CFR bytes with their real digests plus asserted expected VFR classification; tampered VFR strings; invented digests; absent paths; full M-8 mutation set including list/dict enum values; same/contradictory verifier identity; wrong subject/digest/stream; wrong candidate SHA; fake/mismatched run/suite/resource evidence.
- **PASS:** honest chain succeeds; every forged/malformed/mismatched case fails closed without exception.
- **FAIL:** any forged authority produces claimability/PASS or crashes through malformed constrained input.
- **Runtime:** Python-only logic on target macOS/Python 3.14.7; FFmpeg not required beyond fixture generation if already generated locally.
- **Evidence artifact:** adversarial-result ledger + verifier/receipt negative evidence.
- **Failure consequence:** repair exact failed seam before any further M3 claim.

### RT-03 — Full synthetic Task-35/36 chain

- **Question:** does the restored synthetic chain actually execute through rendered-output mapping, reverse round trip, technical QC and independent attested consumption?
- **Subsystem:** fixture → source refinement → synthetic editorial decision → plan → placement → render → mapping → reverse resolution → verifier → technical QC → receipt.
- **Inputs:** canonical locally generated synthetic fixtures only.
- **PASS:** mapping satisfies declared T10 exact/quantized rules; reverse mapping returns attributable source/timeline identity; technical QC has complete verifier-covered support; receipt references exact run/evidence; all artifacts remain synthetic/non-production/non-real-authority.
- **FAIL:** missing/wrong mapping, coordinate mismatch, incomplete attestation coverage, real-authority leakage, or production eligibility.
- **Runtime:** target Python; FFmpeg/ffprobe only if the selected narrow synthetic adapter actually uses them.
- **Evidence artifact:** rendered artifact digest + mapping artifacts + QC report + verifier report + receipt.
- **Failure consequence:** targeted Task-35/36 repair; no M3 candidate evidence.

### RT-04 — Full-suite durability, resource ceilings and restart read-back

- **Question:** can the exact selected SHA complete the authoritative suite once, within ceilings, with durable attributable evidence that survives a fresh process/read-back?
- **Subsystem:** authoritative serial runner, lease, run manifest, persistence/staging, receipt.
- **Inputs:** full repaired Gate-3 synthetic suite containing RT-01–RT-03 cases.
- **PASS:** complete suite success; wall clock ≤300 s; transient media ≤256 MiB; heavy concurrency ≤1; exact candidate/run/attempt identities recorded; all load-bearing artifacts atomically persisted and digest-verified after fresh-process read-back; receipt agrees with recomputed resource evidence.
- **FAIL:** ceiling violation, incomplete suite, stale/missing artifacts, digest mismatch, attempt ambiguity, receipt inconsistency or unrecoverable stale lease.
- **Runtime:** target macOS/Python 3.14.7; includes any local FFmpeg/ffprobe work invoked by the selected suite.
- **Evidence artifact:** final run manifest, lease evidence, durable-artifact digest inventory, fresh-process read-back result, final synthetic receipt.
- **Failure consequence:** bounded operational/repair generation; do not increase concurrency to force GREEN.

### Runtime matrix count

**4 runtime evidence groups, executed as one authoritative serial campaign where practical.**

No protected/archive-media, provider/model/cloud, production-render or real-editorial run is authorized.

---

## 12. Future selected-branch construction specification

### 12.1 Branch

Proposed branch:

`experiment/gate3-selected-candidate-v1`

Exact base:

`b8af3378da7c9b84a07573f5c71ca03ae86f1087`

### 12.2 Ownership

- exactly one exclusive implementation writer owns the selected branch;
- the Master and Cold audit branches become read-only historical evidence;
- Candidate A/B frozen branches remain untouched;
- Gate-3 controller and `main` remain untouched;
- DeepSeek Harness is reserved for the later Mac-local validation/repair frontier, not for broad redesign.

### 12.3 TDD ordering

For every FR item:

1. add/port the authority-derived negative/positive test and demonstrate RED where applicable;
2. implement the smallest repair;
3. demonstrate GREEN on the focused test;
4. run the affected Gate-3 neighborhood;
5. periodically run the full static/synthetic suite;
6. preserve any new failure as durable evidence instead of weakening the test.

No repair may silently widen T1–T11, authorization, evidence classes or maturity.

### 12.4 B material port rule

Port only the twelve contributions according to the final category table. Do not copy the entire `gate3_challenger_b` namespace into the selected canonical package.

Where a B utility is direct-adopted, its provenance should be recorded in the selected candidate change log. Where a B test is test-only, the canonical test must be rewritten under `tests/gate3/` against selected A-based behavior.

### 12.5 Selected candidate freeze protocol

After all FR-01…FR-15 static acceptance tests pass:

1. create one exact **selected implementation SHA**;
2. independently read back the tree and repair/test inventory;
3. create a documentation-only descendant adding exactly:
   `docs/experiments/gate3-cross-audit/SELECTED_CANDIDATE_FREEZE.md`;
4. freeze record names:
   - selected implementation SHA;
   - base A SHA;
   - all FR items closed;
   - B contributions adopted/adapted/test-only/rejected;
   - exact test results;
   - remaining `NOT_OBSERVED` target-Mac items;
   - unchanged `M1_CONTRACTED` maturity;
5. no implementation changes occur in the freeze commit.

### 12.6 Mac-validation branch

Only after the selected candidate is frozen, create a separate validation/repair branch from the **selected implementation SHA recorded by the freeze**, not from the documentation-only freeze commit.

Proposed name:

`validation/gate3-selected-mac-v1`

That branch executes RT-01…RT-04 and may perform only bounded runtime-driven remediation. It does not reopen Gate-3 architecture.

---

## 13. Owner checkpoint

Implementation must stop here until the human owner explicitly approves this concrete construction.

### Requested owner decision

Approve or reject the following exact package as one decision:

- **Disposition:** `COMBINE_COMPATIBLE`
- **Selected base SHA:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`
- **Selected branch to create:** `experiment/gate3-selected-candidate-v1`
- **Static repair packet:** `FR-01` through `FR-15`
- **Candidate-B direct adoption:** 2 utilities
- **Candidate-B adapted adoption:** 4 contributions
- **Candidate-B test-only adoption:** 3 contribution groups
- **Candidate-B rejected code/authority channels:** 3
- **Runtime matrix after freeze:** `RT-01` through `RT-04`
- **Mac validation branch after selected freeze:** `validation/gate3-selected-mac-v1`

An approval authorizes only creation and implementation of this bounded selected-candidate repair branch. It does **not** authorize target-Mac execution yet unless separately/explicitly included by the owner at the appropriate later checkpoint, and it never authorizes protected/archive media, provider/model/cloud calls, production render/export, real-media editing, Gate promotion, destructive Git operations, or writes to controller/main.

---

## 14. Explicit non-claims

This reconciliation does **not** claim:

- Candidate A is acceptable unchanged;
- Candidate B is a complete Gate-3 implementation;
- any static repair is already implemented;
- any selected/hybrid branch exists;
- target macOS/Python 3.14.7/FFmpeg 9.0.1 has validated the future selected bytes;
- M2 or M3 maturity has been promoted;
- protected/archive media may be processed;
- provider/model/cloud execution is authorized;
- production renderer/export/editing/QC is authorized;
- real human editorial QC is observed;
- a second auditor cross-review round is needed.

Runtime evidence from Candidate-A predecessor Linux or Candidate-B challenger sandbox remains predecessor/challenger evidence only and does not become exact selected-candidate target-runtime certification.

---

## 15. Authoritative maturity statement

Gate-3 remains exactly:

# `M1_CONTRACTED`

The selected construction, if approved and later implemented, may form evidence toward an M2/M3 **candidate**, but no implementation, audit, receipt or runtime result may promote maturity without a separate explicit human owner promotion record.

---

## 16. Terminal reconciliation state

**Final reconciliation disposition:** `COMBINE_COMPATIBLE`  
**Proposed selected implementation base:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Canonical static repair count:** `15`  
**Candidate-B adoption counts:** `DIRECT=2`, `ADAPT=4`, `TEST_ONLY=3`, `REJECT=3`  
**Final runtime matrix count:** `4`  
**Proposed selected branch:** `experiment/gate3-selected-candidate-v1`  
**Next required state:** `OWNER_DECISION_REQUIRED`
