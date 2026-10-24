# Relevance and Annotation Guide

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)
**Repair overlay:** R5 DECISION_MATRIX docs-stream repair set (M-01, M-02, M-03, M-04, S-02); pack state `REPAIRED_PROPOSED`, still `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Define relevance before comparative model results are interpreted so the benchmark measures retrieval quality rather than reviewer preference for a model.

## Annotation Unit

The annotation unit is:

`query_id × unique sampled benchmark item`

A sampled item should be identified by a stable benchmark hit/sample ID plus source-native temporal evidence.

Annotators should not need model identity to judge relevance.

## Blinding

Preferred annotation workflow:

1. collect candidate result pools;
2. deduplicate identical sampled items across candidates;
3. hide candidate/model origin;
4. randomize presentation order;
5. annotate relevance;
6. adjudicate disagreements where applicable;
7. only then rejoin judgments to candidate rankings.

The annotation-facing file should not expose which candidate retrieved a hit.

## Relevance Scale

Use four grades:

### Grade 3 — Direct / Strong Match

The item clearly satisfies the visual intent of the query.

For a compound query, all required visible components are present to a useful degree.

### Grade 2 — Relevant

The item materially satisfies the requested visual concept and would be useful to an editor, though it may be less direct/clean than Grade 3.

### Grade 1 — Partial / Weak Match

Some aspect of the query is present, but an important component is missing, ambiguous, too weak, or visually obstructed.

Normally not counted as a binary “relevant” hit for Success@K/Recall@K.

### Grade 0 — Irrelevant

The item does not satisfy the requested visual concept.

## Binary Relevance Threshold

Unless a future benchmark version explicitly changes it before freeze:

`binary relevant = grade >= 2`

This threshold must be identical across all candidate arms.

## Editorial Usefulness

Separately from semantic relevance, reviewers may score editorial usefulness of a result set or hit.

Recommended hit-level scale:

- **3 — immediately useful**
- **2 — useful with some selection/cleanup**
- **1 — weakly useful / only contextual**
- **0 — not useful**

Do not merge editorial usefulness into the primary relevance grade.

A hit can be semantically relevant yet editorially poor because of framing, occlusion, or visual quality.

## Relevance Rules by Query Type

### Performer-count queries

Judge visible performers in the sampled frame.

Do not infer off-screen performers from context.

### Spatial-formation queries

The formation must be visually present in the frame.

A result with the correct performers but wrong formation is partial or irrelevant depending on the query definition.

### Movement / pose queries

Judge only what is visually supported by the sampled image.

Do not infer movement solely from neighboring frames unless the benchmark query/protocol explicitly uses temporal clips. This benchmark is initially based on sampled visual frames.

### Costume/color queries

Judge visible costume appearance.

If lighting makes color ambiguous, use Grade 1 or adjudicate; do not infer costume metadata.

### Stage/lighting/framing queries

Judge the actual visual composition of the sampled item.

### Compound queries

Grade 3 requires all central constraints.

Grade 2 may allow minor weakness but must still satisfy the essential conjunction.

If one major constraint is absent, Grade 1 or 0 is appropriate.

## Ambiguity Handling

Use `needs_adjudication=true` when:

- visibility is insufficient;
- a specialized dance term is genuinely ambiguous;
- the sampled frame is transitional;
- multiple reasonable interpretations exist.

Do not resolve ambiguity based on which model produced the item.

## Specialized Dance Terms

Before annotation:

- define the visible criteria in the query's `visual_target_definition`;
- use domain-expert review where the concept requires expertise;
- distinguish a visually similar pose from a technically exact movement when the single-frame evidence cannot support the technical claim.

When a single frame cannot establish the full movement, the query should be phrased/graded as a visible pose/state rather than silently inferring temporal action.

## Pooled Judging

When exhaustive judgment of every sampled item is impractical:

1. take a predeclared depth from each candidate, e.g. top-N defined later in execution protocol;
2. union and deduplicate sampled items;
3. blind candidate origin;
4. annotate the pool once;
5. use the shared judgments for all arms.

Unjudged items are **not automatically known irrelevant** for true Recall@K — but this applies only to **unretrieved pool members**: sampled items that belong to the judged pool yet were not returned by a given arm's retrieval. For those items, absence from the retrieved list is not evidence of irrelevance.

Because retrieval depth (20) equals the frozen pool depth, a **retrieved** hit with no judgment is a different case: it is a defect, not an unjudged pool member. A retrieved hit with no judgment is a join defect or an incomplete judgment export and **fails closed** (audit `E09`); it is never imputed to grade 0 and never dropped silently.

This is why true recall is only reported for exhaustive/complete target-set queries.

## Multiple Reviewers and Annotation Staffing

### Minimum independent reviewer count

Every pooled item **must** be judged independently by **at least two reviewers** (`min_independent_reviewers = 2`). This is a hard requirement, not a "where practical" preference. A pooled judgment set that contains any item judged by fewer than two independent reviewers is `ANNOTATION_QUALITY_BLOCKED`: no winner-bearing metric is computable and the B16 pre-execution freeze may not be recorded for that judgment set.

A single-reviewer grade may exist only as the recorded `SINGLE_REVIEWER_FINAL` limitation for scale diagnostics; it is never used for a winner-bearing metric (see Final Grade and Effective Judgment).

### Reviewer independence

A reviewer is independent only when the reviewer:

- has no implementation, ownership, or tuning role for any candidate arm;
- has not seen comparative candidate outputs or their rankings before judging;
- does not receive candidate/model origin in the annotation-facing file;
- does not adjudicate an item the same reviewer judged;
- has no other role that could bias relevance toward a specific arm.

Independence is declared per reviewer in the annotation staffing receipt and is attested, never assumed.

### Annotator qualification, language competence and attestation

Before annotation begins, every reviewer and adjudicator has a committed annotation-staffing-receipt entry containing at least:

- `annotator_id` (pseudonymous);
- `role` (`REVIEWER` or `ADJUDICATOR`);
- `qualification`: completion of the frozen rubric training and a pass on the predeclared calibration set (calibration item grades compared against adjudicated calibration gold; the pass rule is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`);
- `language_competence`: the language(s) the person may judge (`tr`, `en`) with a declared competence level; a reviewer may not judge queries in a language for which competence is not attested — Turkish queries require attested `tr` competence, English queries attested `en` competence;
- `dance_domain_familiarity`: declaration of performing-arts domain familiarity; specialized-term queries (B03 Q3/Q9) require a domain-expert reviewer or a reviewer who passed the domain calibration items;
- `independence_attestation`: explicit attestation of the independence conditions above;
- `conflict_of_interest_declaration`.

The staffing receipt is declared before annotation, digested as `annotation_staffing_receipt_digest`, and frozen at B16. A person missing any required attestation may not contribute to a winner-bearing judgment.

## Reviewer Agreement Diagnostics

When two or more independent reviewers judge the same pooled items, report agreement **before adjudication** as a diagnostic of rubric clarity.

At minimum report:

- exact relevance-grade agreement proportion;
- mean absolute relevance-grade difference;
- exact binary-relevance agreement at the grade >=2 threshold;
- the acceptance metric in the next section (Krippendorff's alpha).

When exactly two reviewers cover a sufficiently large common set, weighted Cohen's kappa must also be reported as a secondary diagnostic, but it is not a winner metric and must not replace the preserved raw judgments.

Low agreement is not only a warning: it is an acceptance failure against the threshold below. Do not “repair” it by revealing candidate identity.

## Annotation Quality Acceptance Gate

### Inter-annotator agreement acceptance threshold

**Metric.** The acceptance metric is **Krippendorff's alpha with the ordinal difference function**, computed over the pre-adjudication 0–3 relevance grades on all pooled items judged by at least two independent reviewers. It is reported separately for `tr`, for `en`, and overall. When exactly two reviewers cover the common judged set, linearly weighted Cohen's kappa is reported alongside it as a secondary diagnostic; alpha remains the acceptance metric.

**Acceptance floor.** Every required alpha estimate (overall, `tr`, `en`) must be **greater than or equal to** `iaa_acceptance_floor`. The numeric floor is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; the proposed value is `0.67` and it is frozen at B16 pre-execution freeze after real annotation evidence. The floor is frozen **before** annotation begins and may not be lowered after an observed alpha is available.

**Fail action.** If any required alpha is below the floor, or the estimate cannot be computed because its required judged coverage is missing, the judgment set is `ANNOTATION_QUALITY_BLOCKED`:

- `iaa_acceptance_status` is recorded as `FAIL`;
- no primary or secondary metric is computed and no `SELECT_*` outcome may be emitted;
- the B16 decision is `BLOCKED_DO_NOT_RUN` for that judgment set;
- resolution requires one of: (a) revising the rubric or `visual_target_definition` and starting a new benchmark version, (b) re-training/re-calibrating reviewers against the calibration set, or (c) re-annotating the affected strata. The failed alpha, its estimator, and its inputs are preserved.

### Adjudicated-share floor

- **Dispute adjudication is mandatory:** every disagreement between two reviewers on the binary relevance threshold, and every reviewer grade pair differing by >= 2 grades, must be adjudicated by a third independent adjudicator. `adjudicated_dispute_share` must equal **1.00**.
- **Adjudicated pooled-item share:** `adjudicated_pooled_item_share` is the share of pooled judged items whose effective judgment carries `relevance_grade_source = FINAL_ADJUDICATED`. It must be **at least** `adjudicated_share_floor` (`PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; proposed `0.10`; frozen at B16).
- Either check failing marks the judgment set `ANNOTATION_QUALITY_BLOCKED` with the same fail action as the agreement threshold.

### TR/EN intra-pair annotation-consistency diagnostic

The matched Turkish/English concept pairs share one `analysis_cluster_id` (B03), so they are not independent observations and pooled agreement statistics can hide translation or annotation inconsistency. For every `concept_pair_id`, restrict to sampled items that were judged under **both** the Turkish member and the English member of the pair and report:

- `pair_item_count`;
- `pair_binary_agreement`: proportion of those items whose binary relevance (grade >= 2) agrees between the TR and EN judgments;
- `pair_graded_mean_absolute_difference`: mean absolute difference between the two grades.

The diagnostic is mandatory for every matched pair and is recorded in the judgment-set report and the B16 receipt. Each pair must meet `pair_consistency_floor` (the binary-agreement floor; `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; proposed `0.80`; frozen at B16). This is an **annotation-quality condition, not a guardrail-applicability condition.** A measured `pair_binary_agreement` below `pair_consistency_floor` is recorded as `pair_consistency_status = PAIR_CONSISTENCY_WARNING` for that pair and fails the annotation-quality gate: `annotation_quality_status = ANNOTATION_QUALITY_BLOCKED`, with the same fail action as the agreement threshold above (no metric, no `SELECT_*`, B16 `BLOCKED_DO_NOT_RUN`). The warning status is the receipt record of that failure, not an alternative outcome. A pair whose attestation or pair-consistency evidence is *missing or incomplete* (rather than measured below floor) is the separate condition handled in the attestation section below: `NOT_APPLICABLE_UNATTESTED`.

### Translation-equivalence attestation for cross-language use

No cross-language guardrail (B13 Step 9) and no Turkish-vs-English quality claim may be applied unless the freeze receipt contains both:

1. `translation_equivalence_attestation` — a per-`concept_pair_id` attestation that the TR and EN wordings express the same visual intent, including translator role/identity, the forward translation, an independent back-translation, and the adjudicated equivalence resolution;
2. `pair_consistency_evidence` — the paired-agreement evidence above, present and computable (the floor itself is enforced by the annotation-quality gate above).

If either artifact is **missing or incomplete**, the guardrail state is `NOT_APPLICABLE_UNATTESTED`: it may neither block nor promote any candidate, and if the guardrail would have been load-bearing for the selected outcome, the run outcome is `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`. If the attestation and evidence are present but the measured paired agreement is below `pair_consistency_floor`, the annotation-quality gate above has already failed (`ANNOTATION_QUALITY_BLOCKED`), so the guardrail is unavailable and no winner metric is computable. Both artifacts are digested and frozen at B16.

## Adjudication

The adjudicator receives:

- a stable `adjudicator_id`/role recorded in the judgment artifact;
- query text;
- visual target definition;
- sampled item;
- prior anonymous judgments/reasons.

The adjudicator should not receive candidate identity unless needed for a separate audit after relevance is finalized.

## Final Grade and Effective Judgment

### Final-grade rule

Metrics consume the grade selected by this precedence, recorded per judgment as `relevance_grade_source`:

1. `FINAL_ADJUDICATED` — use `final_relevance_grade` when `adjudication_status=ADJUDICATED`;
2. `SINGLE_REVIEWER_FINAL` — otherwise, use the single reviewer's final relevance grade when that reviewer's judgment is the declared final one;
3. `UNADJUDICATED` — otherwise. An `UNADJUDICATED` grade is **not computable for graded metrics** and is never imputed to a numeric grade; it is counted in the not-computable tally.

A single-reviewer final grade is a recorded limitation, not equivalent to adjudication. No metric may silently prefer the adjudicated grade for some arms and the single-reviewer grade for others.

### Effective-judgment rule

There is **exactly one effective judgment per `(query_id, sample_id)` pair**.

- `hit_id` is a derived alias and must not be used to create a second judgment for the same sample.
- Duplicate judgment rows for the same pair are resolved only by the declared final-grade rule above; they are never summed or averaged.
- Two different effective grades for the same `(query_id, sample_id)` pair is **BLOCKING**: the judgment set is `AUDIT_BLOCKED`, the join is invalid, and no metric may be computed until the conflict is adjudicated.
- `judgment_status` is `JUDGED` or `NOT_JUDGABLE`; `NOT_JUDGABLE` items are excluded from common-evaluable denominators and are never imputed 0.

## Reason Codes

Suggested non-exclusive reason codes:

- `DIRECT_MATCH`
- `PARTIAL_COUNT`
- `WRONG_FORMATION`
- `WRONG_POSE`
- `ATTRIBUTE_MISMATCH`
- `OCCLUDED`
- `AMBIGUOUS_LIGHTING`
- `FRAMING_WEAK`
- `COMPOUND_PARTIAL`
- `NOT_VISIBLE`
- `OTHER`

These support error analysis without changing the grade.

## Freeze Rule

The relevance rubric and binary threshold must be frozen before final comparative interpretation.

Changing the rubric after seeing which candidate benefits requires a new benchmark version or a fully rerun affected analysis.
