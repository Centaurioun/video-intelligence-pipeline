# Real-video Retrieval Pilot Protocol

**Protocol ID:** `VIP/REAL-VIDEO-RETRIEVAL-PILOT/01`
**Version:** 1.0 (preparation only)
**Status:** `PROTOCOL_PREPARED_ONLY`
**Prepared against:** P6 engineering anchor `6dbdc3c4c76ee40780fd6a221624e6d33708caa3` (tree `797fabc186cd3df571aaaa84e3d5c7151dfe259e`)

## 1. Purpose and authority boundary

This protocol defines prerequisites and reporting rules for a future, bounded evaluation of source-attributed natural-language video retrieval on a permission-cleared real-video sample. The question is whether a frozen retrieval configuration returns relevant, correctly attributed candidates from a complete, declared evaluation pool. Frame or video-window retrieval outcomes must retain their distinct target and coordinate semantics.

This document prepares a study; it is not approval to access media, build an index, load or download a model, run inference, call a provider, acquire dependencies, qualify P6 routes, activate P6-T4, promote a Gate, or operate in production. Those actions require their own exact scope and authorization. No source list, sample size, success threshold, selected model/runtime, or metric result is established here.

The exploratory PR #325 run remains immutable historical evidence. Its recorded 15-source/139-sample run, five queries, mixed retrieval observations, and unresolved tokenizer warning are not an accepted baseline score or human-gold benchmark. Its post-run reconstructed model views remain post-run derived artifacts. Nothing in this protocol rewrites or upgrades those claims.

## 2. Study tracks and claims

Keep two tracks separate:

| Track | Permitted use | Label authority | Permitted claims |
|---|---|---|---|
| Exploratory | Diagnose failure modes and guide development on explicitly identified data. | AI-generated labels and informal assessments may be used only as exploratory diagnostics; preserve their origin and version. | Descriptive observations about that exploratory run and its declared pool. No accepted accuracy, human-gold, or Gate claim. |
| Confirmatory | Evaluate a frozen protocol/configuration on a held-out, permission-cleared group split. | Two qualified human reviewers independently judge each required candidate; disagreements follow a predeclared adjudication procedure. AI labels cannot supply, replace, or break ties in human-gold judgments. Owner disposition is separately required for acceptance. | Only claims supported by complete provenance, frozen denominators, complete judging, qualified review/adjudication, and the applicable separate acceptance authority. |

Do not mix exploratory and confirmatory labels, query sets, pools, or aggregate results. A confirmatory set and analysis plan must be frozen before rankings or outcome summaries are viewed. Any post-freeze change is versioned, justified, and treated as a new exploratory or confirmatory protocol as appropriate; do not silently repair or selectively omit observations.

## 3. Admission, rights, privacy, and retention

Before an exact source is admitted, create or verify a source-scoped record covering: evaluation use permission and scope; consent or other applicable rights basis; restrictions on derived frames, embeddings, logs, reviewers, and publication; privacy and minor-subject handling; permitted processing locations and actors; disclosure/redaction rules; retention duration and deletion authority; and a source-specific evidence reference. The P6 `EvalRightsRecord` has fields for evaluation eligibility, derived-artifact clearance, minor exclusion, grant/license reference, PII redaction, and retention policy reference. That record is necessary but does not by itself establish all legal, consent, privacy, or publication permissions required by this protocol.

Until those facts are evidenced for an exact source and its intended derivatives, record eligibility as `NOT_ESTABLISHED` in the study's preparation record and exclude it from any eligible pool. No inferred consent, blanket archive permission, or prior pilot permission may be carried to a different source or use. Keep any identity crosswalk, source locator, sensitive lineage, and restricted evidence in access-controlled local records. A review bundle may contain only a separately reviewed, minimized allowlist. Disclose the intended use and limits to reviewers, and define how reviewer notes and derived artifacts are protected and retained before recruitment or execution.

## 4. Source inventory, lineage, grouping, and holdout

For every proposed asset, record opaque asset identity, source ID and immutable revision, exact content digest, occurrence/event where established, recording session, performer group, derivative parent, exact-duplicate identity, and near-duplicate cluster with method/version and supporting evidence. Preserve unknowns explicitly; an absent relation is not proof of independence.

Assign query and gallery roles and create disjoint development and holdout partitions at the connected lineage-group level. Keep all related source videos, sessions, occurrences/events, performers when they create leakage, derivatives, exact duplicates, and verified near duplicates together. Query paraphrases or repeated formulations from one intent family also remain in one split. The frozen manifest must bind ordered membership, role assignments, grouping inputs, policy versions, and commitments. Unknown or unresolved lineage is quarantined from primary confirmatory evaluation or leaves the independence claim `NOT_ESTABLISHED`; it must not be resolved by guesswork.

The existing inventory is metadata-only for this purpose. Existing provenance records report 130 unique content digests but do not establish upstream camera-original lineage, session/event groupings, performer groupings, near-duplicate relations, visual rights, or a qualified holdout. Do not treat its count or byte identity as an eligible sample list.

## 5. Frozen queries, candidate pool, and judging

Before any confirmatory ranking is generated, freeze and commit the exact ordered query set, query text and variants, intent-family IDs, target representation/route, development-versus-holdout assignment, eligible gallery universe, candidate-pool membership and completeness evidence, retrieval depth, tie/order rule, judgment rubric, metric policy, exclusion rules, and analysis plan. Preserve every frozen query, including failed or unexecuted queries, zero-result queries, confirmed no-positive cases, insufficiently judged cases, and queries with incomplete candidate coverage.

The eligible candidate pool must be enumerated independently of the returned top-K list. A top-K output is not evidence that the candidate pool is complete. Each judged item must bind to the correct query, asset/movement instance, track, annotation identity, and frozen pool. Use neutral reviewer-facing candidate identifiers and blind system/arm identity where feasible without obscuring evidence needed for a valid judgment.

For confirmatory human-gold labels, require two qualified reviewers working independently against the frozen rubric, retain each original judgment, and send disagreements or rubric-defined ambiguous cases to a named, qualified adjudicator. Record reviewer qualification and conflict handling without exposing unnecessary personal data. Do not overwrite original judgments with adjudicated labels. AI-generated labels may support only the exploratory track.

## 6. Metric status, denominators, and missingness

Reuse the accepted P6 metric and partition contracts where their semantics apply; do not imply that this protocol has implemented a real-data evaluator. The canonical `MetricValue` status vocabulary is `OBSERVED` and `NOT_OBSERVED`. `NOT_OBSERVED` carries no numeric value. Do not introduce or present `NOT_COMPUTABLE` as a P6 metric status enum. Where a value cannot be reported, use the supported `NOT_OBSERVED` status and preserve the specific cause, population, denominator, and execution state in the study report's explanatory fields; that explanation is protocol reporting, not a new contract enum.

For every metric and aggregate, report its numerator, denominator, eligible population, pool completeness, query count, observed count, excluded count and reason, and the exact frozen query set. Retain per-query results and report any macro-average only over the predeclared population with all missing cases and denominators visible. Never drop a query because it failed, returned nothing, had no positive item, or was hard to judge.

Distinguish at least these cases in the explanatory record: successful empty result; missing/failed/unexecuted retrieval; complete pool with confirmed no positive; incomplete or unknown pool; unjudged ranked candidate; insufficient independent judgments; and observed query with no relevant result in the returned prefix. Do not treat unjudged candidates as irrelevant. Do not calculate recall against an incomplete pool or infer completeness from returned results. A zero or absent denominator produces `NOT_OBSERVED` where the P6 implementation requires it, with the cause retained separately. Apply only formulas and rank-prefix/exhaustion semantics actually supported by the selected P6 contract; record unavailable metrics as `NOT_OBSERVED` rather than inventing a status or formula.

### P6 contract crosswalk

| Protocol need | Existing contract evidence | Preparation disposition |
|---|---|---|
| Asset identity and lineage axes | `EvalAssetRecord`: asset, source/revision, occurrence, event, session, performer group, group, derivative parent, duplicate cluster, exact duplicate digest. | Reuse when each field is evidenced. Optional fields do not mean unknown groups are safe for a holdout. |
| Rights admission | `EvalRightsRecord` and `is_eval_admissible()`. | Reuse as a necessary typed input; verify broader consent, privacy, reviewer, derivative, and retention scope separately. |
| Group-disjoint partitions | `eval_partitions.py`: partition inventory/manifest, quarantine reasons including rights-ineligible, unknown-group and unresolved-lineage, and primary group-disjoint partition. | Reuse as applicable after exact lineage and rights evidence exists. No current source group allocation is established here. |
| Human/exploratory distinction | `JudgmentTrack.TRACK_E_EXPLORATORY` and `TRACK_C_HUMAN_GOLD`; judgment authorities and manifests. | Use AI labels only in exploratory work. Confirmatory judgments require the independent human/adjudication process above; contract authority alone does not qualify reviewers. |
| Metric value/status | `MetricValue` with `ObservationStatus.OBSERVED` / `NOT_OBSERVED`; `NOT_OBSERVED` requires `value=None`. | Preserve these exact statuses. No `NOT_COMPUTABLE` status is proposed. |
| Query metric input domain | `QueryMetricInput.__post_init__` currently accepts only `SYNTHETIC_CONTRACT_VERIFICATION`. `EvaluationDomain` also declares `REAL_EVALUATION_AUTHORIZED`, but that does not remove the input restriction. | Real-domain `QueryMetricInput` support is unqualified and not implemented. No real evaluation may be represented as accepted P6 metric execution through this input until a separately authorized change and qualification closes the gap. |
| Evidence-qualified rank prefix | `RankPrefixSupport`, evidence-qualified metric input, verified pool/partition and judgment authority bindings. | Contract structures exist; real route output, identity, pool completeness and end-to-end composition are not established by this protocol. |

This table is a source-level contract reading, not a runtime qualification. If any planned measure lacks a directly applicable accepted contract, report it separately as unqualified or `NOT_OBSERVED`; do not expand contract scope by prose.

## 7. Reproducibility and warning applicability

For each future run, bind the run/attempt and parent where applicable; protocol and all frozen manifest commitments; source revision/digest and eligible-pool commitment; code commit and clean/dirty state; route and retrieval arm identity; exact model/checkpoint and weight digest if applicable; processor, tokenizer and preprocessing identities; runtime/library versions and device/backend; environment and configuration; query and result ordering; stream index, source-native integer PTS and rational timebase for temporal coordinates; event records, exit/refusal/error state; artifact digests; timing/resource measurements where observed; and all warnings. Mark unavailable measurements `NOT_OBSERVED`. A semantic timestamp is not a frame-accurate location, and an indexed point is not a temporal event interval.

Before any model-backed run, make a warning-applicability decision against the exact selected checkpoint, tokenizer, processor, runtime/library versions, and observed warning path. The PR #325 BOS/EOS warning concerns IDs 49406/49407 versus that run's stated vocabulary range 0–31999; historical investigations involved different runtime/checkpoint contexts. Determine whether the warning applies to the prospective exact configuration and resolve or explicitly scope its impact before execution. Do not declare it globally benign, globally blocking, or applicable to another configuration without evidence. If exact identities or behavior cannot be established, leave applicability `NOT_OBSERVED` and stop the affected model-backed run.

## 8. Disclosure, resources, abort, and stop rules

Before execution, approve a run-specific disclosure and retention plan covering restricted local evidence, the minimized review bundle, reviewer access, derived frames/embeddings, logs, and any publication. Freeze resource ceilings and local storage limits appropriate to the selected environment and approved workload; values are intentionally unset pending feasibility and authorization. Define an operator, an abort path, and who can authorize resume. Preserve partial evidence and failure reasons after abort; never present an interrupted run as a completed zero-result evaluation.

Stop before admission or execution if any required permission, consent/privacy scope, exact source identity, source/session/performer/duplicate grouping, disjoint holdout, frozen query/pool, qualified reviewers/adjudication, denominator semantics, supported evaluator path, exact model/runtime identity, warning applicability, disclosure/retention plan, resource limit, or separate run authority is missing or contradictory. Record the missing item as `NOT_OBSERVED`, `NOT_ESTABLISHED`, or `PENDING` as appropriate; do not fill it with an assumption. Stop and preserve evidence on identity mismatch, unauthorized disclosure, incomplete/altered pool, unsupported metric input, source/PTS/timebase mismatch, or resource limit breach.

## 9. Readiness checklist and required decisions

Execution remains held until a separate record establishes all applicable items below:

- Exact source list and per-source evaluation, consent/rights, privacy, derivative, reviewer, and retention clearance.
- Verified source/session/occurrence/performer/duplicate lineage and group-disjoint development/holdout manifests.
- Owner-approved query inventory, intent groupings, complete eligible candidate pool, and freeze commitments.
- Frozen rubric, two qualified independent reviewers, adjudicator, blinding plan, and handling for unjudged or disputed candidates.
- Applicable P6 metric contract/version and an authorized, qualified real-domain evaluator path; the current `QueryMetricInput` real-domain gap is explicitly closed before use.
- Frozen formulas, cutoffs, denominators, aggregation and missingness explanations; no unsupported status vocabulary.
- Exact selected retrieval route/configuration and model/processor/tokenizer/runtime identities, including warning applicability disposition.
- Reproducible run manifest, source-native coordinate evidence, sanitized disclosure bundle, retention plan, resource limits, operator and abort/resume process.
- Separate explicit authorization for exact media access, indexing/inference or other run actions, and any later Gate or product acceptance decision.

Sample size, source selection, model/runtime, success thresholds, and resource ceilings remain undecided here. Their absence is an explicit preparation gap, not permission to guess.

## 10. References and evidence limits

- Current product scope: `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md`, `PRODUCT.md`, `docs/project/00_PROJECT_CHARTER.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`.
- Historical evaluation design: `docs/superpowers/specs/2026-11-23-vip-archive-retrieval-quality-design.md`.
- Exploratory PR #325 record: `docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/`.
- Existing archive provenance limitations: `docs/experiments/video-retrieval-evidence/2026-11-15-provenance-resolution/PROVENANCE_ASSESSMENT.md`.
- P6 contracts: `src/vip_fvs/eval_contracts.py`, `src/vip_fvs/eval_partitions.py`, and `src/vip_fvs/eval_metrics.py` at the stated engineering anchor.
- Preparation scope and R164 evidence: `docs/superpowers/plans/2026-12-08-vip-r165-real-pilot-protocol.md` and `docs/agent-runs/2026-12-08-r164-completion-planning/GAP_MATRIX.md`.

This protocol is documentation-only and was prepared from repository documentation and source contracts. It does not report source-media inspection, runtime behavior, human labels, model results, benchmark scores, or real-domain evaluator qualification.
