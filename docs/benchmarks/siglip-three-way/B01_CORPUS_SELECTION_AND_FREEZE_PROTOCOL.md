# Corpus Selection and Freeze Protocol

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Create a small benchmark corpus that is representative enough to expose meaningful retrieval differences without indexing the complete archive.

The corpus must be selected before comparative candidate outputs are used to tune the benchmark.

## Target Scale

Expected scale:

**approximately 10–20 source videos**

The exact source count, total duration, and sampled-row count remain to be frozen after authorized corpus inspection.

Do not optimize only for video count. Record:

- total duration;
- per-video duration distribution;
- frozen sample count.

## Selection Method

Use **stratified purposive sampling** from the target archive.

The goal is coverage of meaningful visual conditions, not random population estimation.

Select sources to cover as many relevant strata as the archive permits.

## Coverage Dimensions

### Performance structure

Seek coverage of:

- solo;
- duet/pair;
- small group;
- large ensemble.

### Performing-arts domain

Seek coverage of:

- ballet;
- other dance styles represented in the archive;
- stage/performance contexts relevant to real editorial retrieval.

Do not invent a category that is absent from the archive merely to fill a quota.

### Spatial composition

Seek coverage of:

- centered single performer;
- multiple performers in line;
- diagonal/curved/circular formations where present;
- symmetric and asymmetric compositions;
- dense and sparse stage occupancy.

### Camera/framing

Seek coverage of:

- wide/full-stage views;
- medium views;
- close/full-body performer views where available;
- static vs changing camera position where available.

### Appearance and staging

Seek variation in:

- costume color/style;
- background/set complexity;
- lighting brightness/color;
- curtain/backdrop conditions;
- props or instruments where relevant.

### Visual difficulty

Include both:

- visually obvious queries;
- fine-grained/subtle domain concepts;
- crowded scenes;
- low-contrast or difficult lighting where the archive contains them.

## Duplicate Control

Avoid overrepresenting near-duplicate sources.

If multiple files are:

- alternate encodes of the same performance;
- near-identical camera exports;
- repeated exports of the same source;

record the relationship and normally select one unless the duplicate relationship is itself a planned robustness factor.

## Inclusion Criteria

A source is eligible when:

- it belongs to the intended archive domain;
- its identity/provenance can be frozen;
- its duration/selected stream can be measured;
- authorized benchmark processing is permitted;
- it contributes useful coverage rather than duplicating an already dominant stratum.

## Exclusion Criteria

Exclude or separately flag:

- corrupt/unreadable sources;
- sources whose identity cannot be frozen;
- sources lacking required execution authorization;
- exact duplicates unless deliberately retained;
- sources selected because one candidate is already known to perform well/poorly on them.

## Selection Blindness

Corpus selection should occur **before** inspecting comparative outputs from the three candidates.

Using existing V1 knowledge to understand archive composition is acceptable.

Using V2 outputs to cherry-pick the corpus is not.

## Source Identity and Privacy

The authoritative benchmark corpus must be reproducible.

However, protected local paths or sensitive archive identifiers need not be committed to GitHub.

Preferred pattern:

1. maintain an authorized private/source-native corpus manifest with exact local identity;
2. assign stable pseudonymous benchmark source IDs such as `SRC001`;
3. commit only non-sensitive metadata and/or manifest digests when policy requires;
4. store the protected locator outside the public/shared documentation surface.

This template package contains no real protected-media identifiers.

## Sampling Freeze

For each selected source:

1. freeze exact source revision/digest;
2. freeze selected stream;
3. apply one benchmark sampling policy;
4. record integer PTS/timebase for every sampled position using a B17-compatible sample-plan artifact;
5. freeze the ordered sample-plan artifact;
6. validate that no sample position was derived from seconds × nominal FPS;
7. compute a digest for the sample plan.

All model arms must consume the same sample-plan identity wherever technically applicable. `B17_sample-plan-template.csv` is the committable schema template for those source-native sample positions; protected source locators remain outside the committable artifact.

## Corpus Freeze Boundary

Before candidate comparison:

- assign `corpus_version`;
- assign `benchmark_id`;
- record source count;
- record total duration;
- record sample count;
- freeze corpus manifest digest;
- freeze sample-plan digest;
- validate the B17-compatible sample-plan structure;
- mark the corpus `FROZEN_FOR_BENCHMARK`.

After this point, source additions/removals create a new corpus/benchmark version.

## Balancing Review

Before freeze, inspect coverage by:

- performance structure;
- domain/style;
- framing;
- stage density;
- lighting;
- duration contribution;
- sample-count contribution.

No single long source should dominate the benchmark merely because it contributes most sampled rows.

If one source contributes disproportionate duration/sample count, record this and either:

- replace it;
- cap its contribution using a predeclared method;
- retain it with explicit sensitivity analysis.

Do not make the decision after seeing model rankings.

## Required Freeze Receipt

Record:

```text
benchmark_id:
corpus_version:
selection_date:
selection_authority:
source_count:
total_duration_seconds:
sample_count:
corpus_manifest_digest:
sample_plan_digest:
coverage_summary:
known_imbalances:
protected_locator_policy:
freeze_status:
```

## Reopening the Corpus

Reopen only if:

- source corruption is discovered;
- an authorization problem invalidates a source;
- a manifest/provenance error is found;
- the corpus demonstrably fails the predeclared coverage criteria before final result interpretation.

Any post-output change requires:

- new corpus version;
- documented reason;
- all affected candidate arms rerun.
