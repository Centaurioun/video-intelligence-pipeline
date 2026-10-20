# Corpus Selection and Freeze Protocol

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)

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

## Gate-1 Adequacy Thresholds (A1–A10)

A corpus/query package is **adequate for Gate-1 interpretation** only when every rule below passes. These are predeclared adequacy thresholds, not measured corpus facts; no value here may be presented as an observed property of a corpus until the B16 pre-execution freeze records the actual counts.

Values marked `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` are **not frozen decisions**. They become frozen only at the B16 pre-execution freeze, after real corpus inspection, as the design-review event: `frozen at B16 pre-execution freeze after real corpus inspection`.

### A1 — Total duration floor and target

- Floor: total frozen source duration **>= 3,600 s**.
- Target: **36,000 s**.
- The receipt must record `duration_feasibility` (for example `TARGET_MET` / `FLOOR_MET_TARGET_INFEASIBLE` / `FLOOR_NOT_MET`) explaining the achieved duration against the target.

### A2 — No silent further reduction

If the 36,000 s target proves infeasible, the corpus may not be reduced below the 3,600 s floor, and the infeasibility must be recorded in `duration_feasibility` and `known_imbalances`. A floor failure is a not-adequate condition (see the INVALID trigger below), not an editorial choice.

### A3 — Minimum source count

The frozen corpus must contain **>= 10 source videos**. Duration alone cannot substitute for source diversity.

### A4 — Minimum samples per source

Every frozen source must contribute **>= 8 frozen samples** (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection).

### A5 — Maximum single-source share

No single source may contribute **> 25% of frozen samples** (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection). A5 constrains sample-count share; it does not replace the duration balancing review below.

### A6 — Total frozen-sample floor and target

The frozen sample plan must contain **>= 80 samples**, targeting **240–480 samples** (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection). The floor is a hard minimum; the target is a design aim, not a quota to be padded with fabricated or duplicate samples.

### A7 — Minimum query count

The frozen query set must contain **>= 20 queries**.

### A8 — Minimum analysis clusters

The frozen query set must contain **>= 10 unique `analysis_cluster_id` values**, so uncertainty resampling is not dominated by a few concepts.

### A9 — Stratum and balance minima

All of the following must hold (every numeric bound in A9 is PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection):

| Rule | Bound |
| --- | --- |
| Turkish queries | >= 10 (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| English queries | >= 10 (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| Queries per used category | >= 2 (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| D3 (fine-grained) queries | >= 3 (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| Any single category share | <= 25% (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| Q9 + Q10 share | <= 30% (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| Any single difficulty-tier share | <= 60% (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |
| Each language share (`tr`, `en`) | 40%–60% (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection) |

A9 note (from the register): requiring Turkish >= 10 coarsens the Turkish guardrail resolution to 0.10; that consequence is recorded rather than hidden. A stratum that is genuinely absent from the archive is declared `NOT_PRESENT` (B03) and is never invented to satisfy a minimum.

### A10 — Balance attestation

Before freeze, a named reviewer attests that the recorded language/category/difficulty/pair-status/analysis-cluster counts were computed from the frozen query set (not estimated), that the A9 bounds were checked mechanically, and that every absent stratum is declared `NOT_PRESENT`. The attestation is recorded in the freeze receipt.

### INVALID / not-adequate trigger

The package is **not adequate** — `adequacy_verdict != ADEQUATE` and the run is INVALID — if any of A1–A10 fails, if a required adequacy count is missing from the receipt, if `duration_feasibility` is absent, or if any adequacy number is reported without its source artifact. A not-adequate package is `BLOCKED_DO_NOT_RUN` and cannot be used for winner selection; it is never silently downgraded to a smaller valid benchmark.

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

## Source-Disjointness and Held-Out Declaration

Source disjointness and the held-out reservation are declared **before** the corpus/query freeze and digested into the freeze receipt (BQ-03). The declaration is part of the frozen identity, not an after-the-fact audit note.

### Prior-use registry

`prior_use_registry[]` lists every prior evaluation or training use known to touch a candidate source, with at least:

- `prior_use_id`;
- a description of the prior use (evaluation, training, pilot, tuning, qualitative review);
- the affected `pseudonymous_source_id` values or duplicate groups;
- the bounded scope of that use (which subset, which samples, which model).

The registry must include the **V1 768-D bounded pilot** (the earlier V1 representation pilot over a bounded source subset) as an explicit entry; prior V1 familiarity used only to understand archive composition (see Selection Blindness) must still be listed if it touched frozen candidate sources. An empty registry is stated as empty, never implied.

### Disjointness claim

`disjoint_claim` declares whether any frozen benchmark source, sample, or duplicate group overlaps a prior-use entry. Any overlap is either eliminated before freeze or recorded in `known_imbalances` with its expected effect on the comparison; an undisclosed overlap makes the declaration false and blocks the run.

### Held-out pool

A held-out pool is reserved **before** annotation and remains unopened until the primary analysis is frozen:

- `heldout_pool` covers **>= 20% of frozen samples** and **>= 2 source videos** (register decision `BQ-03/H1`; PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at B16 pre-execution freeze after real corpus inspection);
- reserved held-out sources and samples are marked in the sample plan and are **not opened** for query design, annotation, tuning, or candidate inspection before the primary analysis is frozen;
- the held-out pool is selected without reference to candidate outputs.

### Duplicate-group non-straddle rule

A duplicate group (alternate encodes, near-identical exports, repeated exports of one performance) may not straddle the held-out boundary: either the whole duplicate group is held out, or none of it is. Straddling would leak the held-out performance into the visible corpus.

### Digests

`prior_use_registry_digest` and `heldout_pool_digest` are computed over the canonicalized registry and held-out pool (`sha256`, `vip-c14n-v1`) and recorded in the freeze receipt. Changing either after freeze creates a new corpus version.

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
adequacy_verdict:
duration_feasibility:
source_count:
total_duration_seconds:
sample_count:
frozen_sample_count:
min_samples_per_source:
max_source_sample_share:
query_count:
unique_analysis_cluster_count:
query_count_by_language:
query_count_by_category:
query_count_by_difficulty:
query_count_by_pair_status:
N_common_success5_queries:
N_common_success1_queries:
N_common_turkish_queries:
estimand_plan:
prior_use_registry_digest:
heldout_pool_digest:
sampling_policy_id:
corpus_manifest_digest:
sample_plan_digest:
coverage_summary:
known_imbalances:
protected_locator_policy:
freeze_status:
```

`N_common_success5_queries`, `N_common_success1_queries` and `N_common_turkish_queries` are denominators derived from the frozen inputs under the declared `estimand_plan`; they are never recomputed from post-run arm availability.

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
