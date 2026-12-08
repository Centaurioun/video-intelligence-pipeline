# R187 Real-Evaluation Readiness Design

**Run:** `VIP07-R187-REAL-EVALUATION-READINESS-DESIGN`

**Disposition requested:** `READY_FOR_R187_REAL_EVALUATION_READINESS_ADJUDICATION`

**Frozen source:** `007c25186501ae9e0d047733686315e66c1deced`

**Frozen tree:** `e8936d1187727c2ec1311db23247a54442aa7b10`

**Execution branch:** `codex/vip07-r187-real-evaluation-readiness-20261209`

**Scope:** Read-only source investigation and documentation. No product code, tests, media, model/provider, dependency, pilot, P6-T4, P7, Gate, or production activity.

## Decision sought

The minimum scientifically defensible future pilot is a single, predeclared natural-language retrieval route and held-out, rights-cleared corpus, evaluated with the existing P6 metric computation and verified partition, annotation, and judgment mechanisms. The four-arm synthetic composition is useful contract evidence; it does not establish four real-runtime equivalents. Text→VIDEO_WINDOW is a plausible first route for the approved natural-language moment-discovery outcome, but the actual route, runtime, source set, sample size, and success threshold remain unselected and must be frozen by a later authorized pilot protocol/run decision.

There is a necessary evaluator implementation gap before a real-domain pilot can produce accepted P6 metrics. The current evidence-qualified `QueryMetricInput` rejects every domain except `SYNTHETIC_CONTRACT_VERIFICATION` (`src/vip_fvs/eval_metrics.py:384-386`), even though `EvaluationDomain` declares `REAL_EVALUATION_AUTHORIZED`. Removing that guard alone is unsafe: the metric input binds query IDs/population but not the exact query content, and the route runner's actual query provenance is returned separately from the metric input commitment (`src/vip_fvs/eval_runner.py:249-255, 341-380`; `src/vip_fvs/eval_metrics.py:349-382, 494-520`). The runner does bind the invoked builder's generation/profile identity against `ArmIdentity`; however, the metric authority does not yet bind the complete frozen run record for exact model/checkpoint, processor/tokenizer, runtime/library, environment, configuration and code revision (`src/vip_fvs/eval_runner.py:393-470`). The verified judgment token proves supplied manifest, pool, and record consistency; it does not qualify reviewers or independently establish human-gold authority (`src/vip_fvs/eval_contracts.py:64-103, 143-181`; `EvalJudgmentRecord.establishes_real_human_gold` returns `False`).

**Recommendation:** keep the synthetic-only guard intact until a separately authorized, narrowly scoped extension of the existing evidence-qualified input binds real-domain authority and actual query provenance. Reuse `compute_query_metrics`, `MetricAuthorityBinding`, the partition/annotation/judgment verifiers, `RankPrefixSupport`, and the accepted route-composition seam. Do not create a second metric engine. Keep any real-media execution, selected runtime, rights admission, and P6-T4 activation separately held.

This is a design recommendation for Architect adjudication, not an implementation grant or pilot approval. No executable implementation plan is authored before that adjudication.

## Existing approved outcome and evidence

| Outcome | Exact evidence / current gap | Classification |
|---|---|---|
| Source-attributed natural-language video/moment discovery | Accepted R164/R166 scope and R166 frozen pilot protocol; current pilot protocol remains preparation-only and selects no source, runtime, sample size, or run authority. | No product-feature gap asserted. Pilot execution is unapproved. |
| Reuse P6 metric semantics, missingness, denominators and prefix support | P6 Tasks 1–6 supply typed records, authority re-verification, domain and status enums, metric policy, evidence-qualified rank-prefix support, and aggregate integrity. Metrics explicitly distinguish `OBSERVED` and `NOT_OBSERVED`; truncated routes do not imply exhaustion. | Existing reusable implementation; its real-domain path is unqualified. |
| Bind actual query, corpus, route/runtime, partition, annotation, candidate pool and judgments | `QueryMetricInput` binds IDs and authority roots, gallery/pool, judgments, ranking, status, policy and `ArmIdentity`; runner verifies the invoked route builder's generation/profile against that identity and captures query text/reference in a separate `RouteExecutionRecord`. Exact query content and the complete frozen run record are not part of the metric's authority-bound input commitment. | Necessary missing evidence binding; not a retrieval feature. |
| Preserve rights and leakage controls | `EvalAssetRecord`, `EvalRightsRecord`, `is_eval_admissible()`, partition quarantine and group-component logic exist. Rights fields cover only the encoded flags/references; consent/privacy/reviewer/retention scope still needs exact external evidence. Unknown group or lineage is not proof of independence. | Existing mechanisms plus missing source-specific evidence/authorization. |
| Human-gold judgment authority | Existing verification recomputes judgment records, manifest and pool against independently supplied roots. It does not assert reviewer qualifications or adjudication, and the judgment record explicitly does not establish real human gold. | Missing qualification/evidence for confirmatory judgments, not a reason to weaken current guard. |
| Real route/runtime performance and usefulness | R167/R176 A evidence is synthetic route-to-P6 composition only. It verifies four existing route builders and source-coordinate mapping in fixtures, but no real corpus, deployed runtime, ranking quality, complete real candidate pool, or human relevance. | Missing verification and separate authorization. |

Primary repository evidence:

- `src/vip_fvs/eval_metrics.py`: `QueryMetricInput` fields and synthetic-only guard; V3 prefix support, independent roots, pool/gallery membership, and commitment projection.
- `src/vip_fvs/eval_runner.py`: `compose_route_execution`, actual invocation/query provenance checks, trusted builder/context identity checks, candidate projection, and non-exhaustive prefix construction.
- `src/vip_fvs/eval_contracts.py`: asset/rights/judgment types and verifier behavior.
- `src/vip_fvs/eval_partitions.py`: rights-aware inventory, leakage components, group-disjoint partition and quarantine semantics.
- `docs/agent-runs/2026-12-08-r167-a-route-composition/RECEIPT.md`: accepted R176-A1 closure and limits; synthetic-only, no P6-T4/P7/real media.
- `docs/superpowers/specs/2026-12-08-vip-real-video-retrieval-pilot-protocol.md`: protocol §§4–9; rights, lineage, split, frozen query/pool, judgment, denominator, warning, disclosure, resource, abort, and stop conditions.

## Six-cycle iterative refinement

1. **Outcome freeze:** retain the existing natural-language discovery outcome and the prepared real-video pilot as the only motivation. Exclude new retrieval modes, model improvements, larger-scale indexing, P6-T4, P7 and production/Gate advancement.
2. **Reuse-first alternatives:** compare (A) current synthetic-only P6 reuse with pilot deferral, (B) a narrow authority-bound extension of existing evidence-qualified inputs and metric computation, and (C) a new evaluator or unconditional domain-guard removal. C duplicates trusted semantics or bypasses the safety boundary and is rejected.
3. **Contract and authority trace:** trace the invocation through route context, query provenance, candidate identity/V3 mapping, independently checked partition/annotation/judgment authorities, metric input and output. The route seam is present, but query provenance is outside the metric commitment and real domain is rejected. Judgment token consistency is not reviewer qualification.
4. **Causal minimum:** distinguish prerequisites from outcomes: a route cannot be scored as an accepted real evaluation until exact query content and run identity are committed and independently bound to the accepted corpus/partition/annotation/judgment authorities. An absent pilot authorization or rights record cannot be repaired in code.
5. **Adversarial science and safety review:** preserve source immutability and source-native PTS/timebase; quarantine unresolved lineage/rights; do not infer candidate-pool completeness from top-K; do not count unjudged results as irrelevant; keep failed, unexecuted, empty and insufficiently judged queries in denominators; never treat non-exhaustive prefixes as exhaustive; allow only human-qualified Track C claims after independent review/adjudication.
6. **Scope freeze:** recommend a small, single-route real-domain authority extension that reuses P6 and the existing route seam, conditional on a separate code-scope ruling. Keep actual media/runtime/pilot activation, route qualification, P6-T4 and P7 held. If the Architect does not authorize the shared metric-contract extension, retain synthetic-only operation and defer real evaluation.

## Approaches considered

| Approach | Effect | Disposition |
|---|---|---|
| Reuse current metric input without changes | Preserves all accepted synthetic behavior, but `REAL_EVALUATION_AUTHORIZED` is rejected and query text is not bound to the metric commitment. A real pilot cannot be reported as an accepted P6 metric execution. | Appropriate fallback only: defer the real pilot. |
| Narrow authority-bound extension to the existing evidence-qualified input/runner | Retains the existing metric formulas and verifiers while adding a fail-closed real-evaluation authority envelope; binds exact query content and selected run/route/runtime to the independently verified corpus, partition, annotations, candidate pool and judgment authority. | Recommended design for a later, separately authorized implementation. No authorization to edit shared contracts is inferred here. |
| Remove the synthetic-only guard, reuse descriptive IDs, or add a parallel evaluator | Allows unsupported real claims or duplicates P6 metric/status/denominator behavior without the current evidence boundary. | Reject. It fails the protocol and owner security/evidence invariants. |

## Minimum future closure proposal

Keep the existing `compute_query_metrics` implementation. Extend its existing evidence-qualified path only after Architect approval, with a typed, immutable real-evaluation authority object (or an equivalently small versioned field bundle) that:

1. Uses the existing `EvaluationDomain.REAL_EVALUATION_AUTHORIZED` value but is accepted only with an independently expected, verified run/evaluation authority commitment. The synthetic v2/v3 compatibility behavior and refusal cases remain unchanged.
2. Binds each exact query (restricted text or reference identity, modality, intent family and target route) to the frozen ordered query manifest. Store only commitments in result disclosures; retain restricted query content under the pilot's privacy/retention rules.
3. Binds the corpus asset/source/revision/content-digest identities and eligibility/rights evidence to the existing independently verified group-disjoint partition, annotation manifest, mapped gallery and complete candidate-pool authority. Unknown rights or unresolved lineage remain quarantined.
4. Binds the actual invoked route builder and its trusted runtime/generation/profile/configuration, code revision, model/checkpoint/processor/tokenizer/runtime identities where applicable, and the actual query provenance to the same run commitment before metric construction. A caller-supplied `ArmIdentity` alone is never authority.
5. Re-verifies the existing partition, annotation, query-specific judgment manifest and frozen pool using caller-held independent roots. For confirmatory Track C, require external qualified-reviewer/adjudicator authority; the current verifier token alone is insufficient. Exploratory Track E stays explicitly exploratory.
6. Reuses existing candidate projection, mapping state, `RankPrefixSupport`, `compute_query_metrics`, result and aggregate logic. Only a proved complete prefix supports its cutoff; exhaustion requires its existing separately verified receipt and eligible-universe commitment.
7. Refuses every mismatch, absent root, unauthorized domain, incomplete pool, rights/lineage gap, non-qualified judgment authority, source digest/revision or PTS/timebase mismatch. Preserve `OBSERVED`/`NOT_OBSERVED`, all predeclared queries and explanatory denominators; never synthesize a new status or drop failed cases.

This may require a small change to `src/vip_fvs/eval_metrics.py`, the existing runner, and their owning focused tests. Exact writable paths, schema versioning, compatibility contract, independent RED case, and implementation acceptance suite require a later Architect implementation grant. No response schema or product route change is proposed. Whether one selected route is sufficient for the first exploratory pilot is an explicit future pilot adjudication; the four-arm synthetic tests do not answer that question.

## Acceptance criteria for any later implementation grant

- Existing synthetic tests and synthetic behavior remain unchanged; an unbound real-domain input still refuses.
- A real-domain case is accepted only if independent roots for exact query content/population, source corpus and rights, group-disjoint partition, annotation/crosswalk, complete eligible candidate pool, run/route/runtime identity, judgments and metric policy all verify.
- A discriminating RED/GREEN fixture proves actual invoked query text and trusted runtime/route identity enter the metric input/result commitment; caller substitution of query text, route, generation/profile, corpus, partition, annotation, pool, judgment authority or runtime rejects before scoring.
- Result and aggregate integrity preserve every frozen query and the original P6 `OBSERVED` / `NOT_OBSERVED` semantics, denominators, no-positive/empty/failed/unexecuted distinctions, judgment coverage, rank-prefix and exhaustion rules.
- Rights-ineligible, minors-excluded failure, unresolved lineage/group, incomplete pool, unqualified human-gold authority, and source identity/PTS/timebase conflicts cannot enter the primary confirmatory set.
- Any claimed human-gold evaluation has two independent qualified judgments and the protocol-defined adjudication where required; exploratory labels cannot be reported as confirmatory evidence.
- Owning focused metric, authority, route-composition and aggregation tests pass on the exact candidate; no 923-test campaign is repeated absent a concrete changed dependency requiring it.
- The candidate's scoped checks and independent immutable-candidate review pass before any pilot-run release. Code implementation does not itself authorize media, model/provider, indexing, inference, P6-T4, P7, Gate or production actions.

## Dependencies, authority, and stop conditions

**Dependencies:** separate Architect authorization for shared metric-contract source/test paths; exact source-specific rights and privacy clearance; complete lineage/grouping and frozen holdout/pool; immutable query/rubric/analysis commitments; selected existing route and exact runtime identities; independent judgment authority; disclosed storage/retention/resource/abort plan; and a later explicit pilot-run grant.

**Stop:** do not implement if the required authority envelope cannot be bound using the existing verifiers without changing public/shared product contracts, if the actual route/query/runtime cannot be tied to frozen commitments, if rights or pool completeness are unresolved, or if human-gold qualifications cannot be independently evidenced for confirmatory claims. In those cases preserve the current synthetic-only guard and defer the real pilot; report each missing item as `NOT_OBSERVED`, `NOT_ESTABLISHED`, or `PENDING`. A technical extension never substitutes for separate real-media/model/run authorization.

## Deferred as optional or separately authorized

No new evaluator framework, new metric formulas/status enums, route expansion, ranker/model change, automatic labeling, sample-size or success-threshold invention, source selection, broad UI work, indexing scale-up, P6-T4, P7, Gate promotion, canonical-main integration or pilot execution is necessary to close the identified readiness contract gap. Do not schedule work for these items under R187.

## R188 reference reconciliation

The task's specified frozen base remains `007c25186501ae9e0d047733686315e66c1deced` / tree `e8936d1187727c2ec1311db23247a54442aa7b10`. After fetch, `git ls-remote --refs origin refs/heads/antigravity/vip07-shared-product-retrieval-recovery-20261206` returned that exact SHA. The refspec fetches only the separate `codex/vip07-evidence-first-discovery` branch, so the earlier local `origin/antigravity/... = 6dbdc3c4...` was a stale remote-tracking ref, not the remote branch head. The local R187 worktree is based on the specified frozen SHA; no engineering ref was reset, merged, or rewritten. Local and remote canonical main both remain `988d89d8ba31d5cc87e393b1a13d04699c51bc81`.
