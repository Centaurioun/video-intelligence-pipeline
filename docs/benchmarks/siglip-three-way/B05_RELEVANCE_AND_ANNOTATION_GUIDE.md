# Relevance and Annotation Guide

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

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

Unjudged items are **not automatically known irrelevant** for true Recall@K.

This is why true recall is only reported for exhaustive/complete target-set queries.

## Multiple Reviewers

Preferred for subjective/fine-grained queries:

- at least two independent reviewers where practical;
- adjudicate disagreements;
- preserve original judgments and adjudicated result.

If only one reviewer is available, record that limitation.

## Reviewer Agreement Diagnostics

When two or more independent reviewers judge the same pooled items, report agreement **before adjudication** as a diagnostic of rubric clarity.

At minimum report:

- exact relevance-grade agreement proportion;
- mean absolute relevance-grade difference;
- exact binary-relevance agreement at the grade >=2 threshold.

When exactly two reviewers cover a sufficiently large common set, weighted Cohen's kappa may be reported as an additional diagnostic, but it is not a winner metric and must not replace the preserved raw judgments.

Low agreement is a rubric/annotation warning. Do not “repair” it by revealing candidate identity.

## Adjudication

The adjudicator receives:

- a stable `adjudicator_id`/role recorded in the judgment artifact;
- query text;
- visual target definition;
- sampled item;
- prior anonymous judgments/reasons.

The adjudicator should not receive candidate identity unless needed for a separate audit after relevance is finalized.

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
