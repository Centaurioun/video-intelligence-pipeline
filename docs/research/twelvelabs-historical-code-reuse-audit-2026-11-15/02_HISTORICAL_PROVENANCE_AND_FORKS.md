# What was actually considered and forked, and why this is not a source-import claim

**Historical evidence:** [Phase-0 manifest](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/manifest.yaml), [selected file map](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/selection-manifest.json), [pre-ASTRA local embeddings](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/research/pre-astra/03-local-embeddings.md), [multimodal search and fusion](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/research/pre-astra/04-multimodal-retrieval.md), [provider boundary](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/research/pre-astra/05-provider-layer.md), [editing/QC](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/research/pre-astra/07-editing-qc.md).

## Historically captured as explicit upstream study

September 11, 2026 reference manifest records exactly fourteen original upstream URLs (excluding VDF), each `analyzed_commit` and `captured_at`. The contemporaneous studies explain actual motivation: compare RRF vs weighted/dynamic search, separate modal vectors, test semantic time localization, study a clip→render UX, trace provider jobs, compare videos, and assess candidate/source/crop controls.

**First documented captured consideration is 2026-09-11**, NOT the first brainstorming mention, first fork date, time software was written, or approval date. Historical statements must not be upgraded beyond capture evidence.

## Owner forks versus original upstream

Five original repositories have an explicitly recorded **Centaurioun fork** at the captured revision: `video2reel`, `Indexing-Tooling`, `Twelve-Labs-Content-Recommendation`, `Twelve-Labs-Content-Intelligence`, `SAGE`. Rechecked on 2026-11-15: current fork default branch SHA still matches each original default branch SHA, consistent with the September baseline. The other nine in this cohort have **no proven Owner fork** in the scope of accessible evidence; do not invent one.

The seven 'TwelveLabs' named repos are **not all owned by Twelve Labs**. Only the four `twelvelabs-io` URLs are the official organization originals. Community GitHub repositories that use the TwelveLabs SDK/API are separate code owners.

## Actual source snapshots: reference packaging only

Current VIP main has **34 preserved third-party files under `reference-pack/*/source/`**:
- 12 selected `twelve_labs_claude_plugin` snapshots;
- 10 selected `video_embeddings_evaluation_framework` snapshots;
- 12 selected `recurser` snapshots.

Their role is **frozen research input**, governed by `reference-pack/selection-manifest.json`; **not** installable production dependency or library auto-import. The other eleven non-VDF sources are mapped by paths/notes and not vendored as raw source under that tree. This distinction is necessary to answer “hangilerini aldık?” without a false claim of copying.

Current VIP application source under `src/gate0`, `src/gate1`, `src/gate3`, `src/vip_fvs` and `experiments/persistent_local_index` shows standalone implementation of inventory, source snapshots, local embedding/index/search, exact ranking, recovery, PTS refinement and QC; a targeted GitHub search finds TwelveLabs references in documentation/curated sources, not a verified TwelveLabs production module import. **Full all-branch authorship/copy lineage NOT_OBSERVED**, so do not claim exhaustive proof of no influence.

## Important historical decisions

[`ASTRA_DECISION_REGISTER.md`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/architecture/ASTRA_DECISION_REGISTER.md) defines a bounded local first Gate0 and treats cloud/multi-provider/multimodal paths as later Gate1 hypotheses. Specifically do not misread the September multimodal memo's preference for separate modal vectors as a current product commitment; architecture allows future alternative benchmark.

**Interpretation:** Several valuable examples were **considered and consciously deferred**, not “forgotten.” What might have been underused is their ability to serve as **regression/evaluation reference implementations** when future relevant Gate1 work becomes authorized.

## Discovery gaps

Unmerged early PR reviews/issues, historical conversations not yet specifically recovered, all deleted branches, previous fork divergence over time, and whether code was rewritten after informal experiments remain **NOT_OBSERVED**. This is a source-backed **minimum historical registry**, not a claim that 14 exhausts every discussed URL in the Owner's life.
