# SigLIP Three-Way Benchmark Charter

**Information state:** `FROZEN_DECISION` + `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`  
**Authority parent:** `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`

## Purpose

Define the project-specific comparison that will be run after all three candidate implementations are independently reproducible.

The benchmark answers:

> Which representation gives the best practical useful-moment retrieval for this performing-arts archive, at what operational cost?

It does not answer exact edit-boundary questions.

## Required Candidate Arms

The benchmark has exactly three required arms:

1. **VIP V1 Base** — `google/siglip-base-patch16-224`
2. **VIP V2 Base** — `google/siglip2-base-patch16-224`
3. **VIP V2 So400m** — `google/siglip2-so400m-patch14-384`

SigLIP1 So400m is not a required arm.

Adding another arm requires a new benchmark version or explicit amendment before results are interpreted.

## Activation Preconditions

Do not execute the benchmark until:

- V1 Base is frozen and reproducible;
- V2 Base is frozen and verified;
- V2 So400m is frozen and verified;
- each candidate has complete model/runtime/provenance identity;
- the benchmark corpus is frozen;
- the source-native sample plan is frozen;
- the query set is frozen;
- relevance/annotation rules are frozen;
- metric definitions are frozen;
- performance/resource protocol is frozen;
- winner rules are frozen;
- `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` is completed and records the frozen protocol digests;
- a B17-compatible exact source-native sample-plan artifact is frozen;
- any protected-media execution authorization is current.

If any required precondition is missing, benchmark execution is `BLOCKED`.

## Comparison Principle

All candidate arms should receive, as far as technically applicable:

- the same source revisions;
- the same source-native sample positions, represented in one frozen B17-compatible sample-plan artifact;
- the same query set;
- the same relevance judgments;
- the same metric definitions;
- the same benchmark software/protocol version;
- the same hardware/runtime comparison envelope when performance is compared.

The model representation should be the principal changed factor.

## Benchmark Unit

The primary analytical unit is the **query**.

Results are paired across candidates by the same `query_id`.

This supports:

- per-query success/failure comparison;
- paired ranking-quality deltas;
- language-pair analysis;
- category analysis;
- win/tie/loss summaries.

Do not treat individual returned hits as independent observations for candidate-level statistical claims.

## Corpus Scale

ADR-0002 expects approximately:

**10–20 representative videos**

The exact count and total duration are intentionally not frozen yet.

Corpus selection must control both:

- number of source videos;
- total source duration / sampled-row count.

This prevents “20 videos” from accidentally becoming a radically different workload depending on source length.

## What the Benchmark Measures

### Retrieval quality

Planned measures include:

- Success@1;
- Success@5;
- Success@10;
- Recall@5/Recall@10 when exhaustive ground truth exists;
- nDCG@10 on graded relevance;
- irrelevant-result burden;
- editorial usefulness;
- category-specific behavior;
- Turkish vs English behavior;
- paired win/tie/loss counts.

### Operational cost

Planned measures include:

- model-load/cold-start behavior;
- indexing wall-clock time;
- warm query latency;
- resource/memory burden where measurable;
- model storage;
- persistent vector/index storage;
- stability/reproducibility.

Operational measurement details are defined in Benchmark Batch 2.

## What the Benchmark Does Not Measure

This benchmark does not establish:

- exact temporal boundaries;
- frame-accurate edit decisions;
- audio understanding;
- production-render quality;
- archive-scale reliability at ~400 hours;
- general superiority on all possible visual tasks;
- superiority of a model family outside the frozen corpus/query envelope.

Those require separate evidence.

## Semantic-Space Rule

Each arm uses its own semantic space and index.

Raw cosine values are not compared across arms as quality measures.

Comparison happens through common relevance/ranking outcomes and operational metrics.

## Sampling Rule

The benchmark should use the same measured source-native sample positions for all three arms wherever technically possible.

If one arm cannot process a frozen sample position:

- record the failure;
- do not silently substitute a nearby frame;
- apply the predeclared missing-result policy.

Changing sampling per model would confound the comparison.

## Freeze-before-Results Rule

Before comparative model outputs are inspected for final interpretation, freeze:

- corpus manifest;
- sample-plan digest;
- query-set digest;
- annotation/relevance guide;
- metric/statistical protocol;
- winner-decision rules.

Any substantive change after outputs are inspected creates a new benchmark version and requires affected arms to be rerun consistently.

## Evidence Classes

Benchmark retrieval outcomes are benchmark evidence.

They do not silently become:

- `VISUALLY_OBSERVED`;
- `MEASURED` exact temporal evidence;
- `EDITORIAL_INFERENCE`;
- production approval.

Measured performance timings may be `MEASURED` when the protocol actually measures them.

## Required Outputs

A valid benchmark produces:

- frozen corpus manifest;
- frozen query set;
- relevance judgments;
- per-arm run manifests;
- per-query result records;
- aggregate quality metrics;
- performance/resource metrics;
- bias/failure audit;
- winner-decision record;
- explicit limitations.

## Decision Outcomes

All are legitimate:

- V2 Base gives the best quality/cost tradeoff;
- V2 So400m produces enough additional value to justify its cost;
- V1 remains practically adequate;
- benchmark is inconclusive and requires a new separately versioned study.

The benchmark must not be designed so that SigLIP2 is required to win.
