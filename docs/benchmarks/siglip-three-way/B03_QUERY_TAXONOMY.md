# Benchmark Query Taxonomy

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Define a balanced set of natural-language retrieval intents that reflects real performing-arts editorial search rather than a collection of queries chosen after observing candidate outputs.

## Core Principles

The query set should:

- include both Turkish and English;
- use matched concept pairs where practical;
- include easy and difficult visual concepts;
- test concrete visual semantics rather than hidden metadata;
- avoid audio-only concepts in this visual-retrieval benchmark;
- avoid exact temporal-boundary wording;
- avoid tailoring wording to one model after outputs are observed.

## Query Unit

Each query has:

- unique `query_id`;
- optional `concept_pair_id` linking Turkish/English equivalents;
- required `analysis_cluster_id` used for uncertainty resampling: matched Turkish/English concept pairs share one cluster; unmatched queries use their own `query_id`;
- language;
- category/subcategory;
- difficulty tier;
- natural-language query text;
- visual target definition;
- relevance notes;
- ground-truth mode.

## Language Design

Use both:

- `tr` — Turkish;
- `en` — English.

For language comparison, create matched concept pairs such as:

```text
PAIR_001
TR: sahnede tek dansçı
EN: a single dancer on stage
```

The wording should be natural in each language, not mechanically literal when that would change meaning or naturalness.

Do not add one language only after seeing it perform worse.

For matched Turkish/English pairs, assign the same `analysis_cluster_id` to both rows so uncertainty resampling does not incorrectly treat translated versions of one concept as independent queries.

## Taxonomy

### Q1 — Performer Count / Group Structure

Examples of intent:

- single performer;
- two performers / duet;
- small group;
- large ensemble.

Why useful:

Tests basic compositional semantics and performer-count discrimination.

### Q2 — Spatial Formation / Composition

Examples:

- performers in a line;
- diagonal formation;
- circular/curved formation where represented;
- symmetric formation;
- performers spread across the stage.

Why useful:

Tests global scene composition rather than only object presence.

### Q3 — Dance / Movement Concept

Examples, only when visually represented in the frozen corpus:

- jump/leap;
- turn/spin;
- pointe work;
- arabesque-like pose;
- partnered movement.

Domain-specific terminology must correspond to visible content and must not be assumed present merely because the archive concerns dance.

### Q4 — Body Pose / Gesture

Examples:

- arms raised;
- extended leg;
- kneeling;
- performers facing each other;
- bowing/curtain-call pose if visible.

Avoid concepts whose evidence is primarily audio.

### Q5 — Costume / Appearance

Examples:

- light-colored costume;
- dark costume;
- matching group costumes;
- contrasting costume colors;
- distinctive costume feature actually represented in corpus.

Color queries should be visually answerable without metadata.

### Q6 — Stage / Background / Lighting

Examples:

- dark stage;
- bright stage;
- spotlighted performer;
- curtain visible;
- visually complex set;
- minimal/simple stage background.

### Q7 — Camera / Framing

Examples:

- wide full-stage view;
- closer performer view;
- full-body dancer framing;
- multiple performers filling the frame.

This tests retrieval on image composition that matters editorially.

### Q8 — Props / Objects / Instruments

Only use if present in the frozen corpus.

Examples:

- chair on stage;
- piano/instrument visible;
- handheld prop;
- large scenic object.

### Q9 — Fine-Grained Performing-Arts Concept

Use a small set of genuinely domain-relevant queries requiring more than generic person detection.

Examples must be defined from frozen corpus content before candidate outputs are inspected.

This category is expected to be more difficult and should not dominate the total query set.

### Q10 — Compound Visual Query

Combines two visible attributes, for example:

- group of dancers in a line on a dark stage;
- single performer in a light costume under a spotlight.

Use sparingly.

Compound queries are useful because real editorial search often contains more than one constraint, but excessive conjunctions can make relevance judgments ambiguous.

## Difficulty Tiers

### D1 — Literal / Obvious

Clear visual presence with broad semantic wording.

### D2 — Compositional

Requires count, arrangement, framing, or scene-level reasoning.

### D3 — Fine-Grained / Domain-Specific

Requires distinguishing a more specialized performing-arts visual concept.

Difficulty is assigned before candidate outputs are inspected.

## Query Balance

Before freeze, report counts by:

- language;
- category;
- difficulty;
- matched-language pair status;
- analysis-cluster count.

Avoid a benchmark dominated by:

- English only;
- generic color/object queries;
- one dance style;
- one performer-count condition;
- only easy queries.

## Ground-Truth Modes

Each query declares one:

### `EXHAUSTIVE`

All relevant sampled items in the frozen corpus have been identified/judged.

Eligible for true Recall@K.

### `POOLED`

Relevance is judged on a blinded pooled set assembled from candidate result depths.

Not eligible for true recall unless the pool is later shown exhaustive.

Eligible for Success@K and pooled ranking metrics under the declared protocol.

### `TARGET_SET`

A predeclared finite set of target sample IDs exists for the query.

Eligible for target-set recall if the target set is complete by construction.

Do not label a query `EXHAUSTIVE` merely because all top results were judged.

## Exclusions

Do not include as primary visual queries:

- “the best moment” without a visual definition;
- emotion inferred only from music;
- exact beat timing;
- exact edit in/out boundary;
- performer identity unless identity retrieval is separately authorized/designed;
- concepts absent from the frozen corpus;
- metadata-only facts such as event date unless visible in-frame and deliberately part of the task.

## Freeze Rule

After the query set is frozen:

- changing wording;
- adding/removing a query;
- changing category/difficulty;
- changing ground-truth mode;
- changing target definition

creates a new query-set version and may require all candidate arms to be rerun.
