# creator-discovery — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [mrnkim/creator-discovery](https://github.com/mrnkim/creator-discovery)  
**Historical source revision:** [`80a61f8e49b46a83229155363eb330b55a0aad3f`](https://github.com/mrnkim/creator-discovery/commit/80a61f8e49b46a83229155363eb330b55a0aad3f)  
**Current upstream branch HEAD:** [`80a61f8e49b46a83229155363eb330b55a0aad3f`](https://github.com/mrnkim/creator-discovery/commit/80a61f8e49b46a83229155363eb330b55a0aad3f) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** License grant NOT_OBSERVED.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`src/app/api/vectors/store/route.ts::POST`](https://github.com/mrnkim/creator-discovery/blob/80a61f8e49b46a83229155363eb330b55a0aad3f/src/app/api/vectors/store/route.ts) | clip embeddings stored in Pinecone with start/end/provider IDs and title-based segment vector IDs |
| [`src/app/api/embeddingSearch/videoToVideo/route.ts::POST`](https://github.com/mrnkim/creator-discovery/blob/80a61f8e49b46a83229155363eb330b55a0aad3f/src/app/api/embeddingSearch/videoToVideo/route.ts) | query clip vectors, search nearest clips, collapse to best result by provider video ID |
| [`src/app/api/search/image/route.ts::POST`](https://github.com/mrnkim/creator-discovery/blob/80a61f8e49b46a83229155363eb330b55a0aad3f/src/app/api/search/image/route.ts) | provider image search and result normalization |
| [`src/utils/heatmap.ts`](https://github.com/mrnkim/creator-discovery/blob/80a61f8e49b46a83229155363eb330b55a0aad3f/src/utils/heatmap.ts) | event/score timeline buckets |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Video-reference retrieval workflow and clip-level metadata; future candidate diversity display; source-level view helpful but semantic similarity is not duplicate identity.

**VIP present counterpart(s):** [`experiments/persistent_local_index/storage.py::open_or_create_generation`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/storage.py); [`src/vip_fvs/multi_source_retrieval.py::retrieve_multi_source`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_retrieval.py).

**Adoption status:** Historical map-only; VIP current exact same-space ranking independently coded. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `DEFER video-to-video; USE_AS_DESIGN_REFERENCE for clip metadata` · **Priority:** `P3`.

Technical value: Video-reference retrieval workflow and clip-level metadata; future candidate diversity display; source-level view helpful but semantic similarity is not duplicate identity.

**Key compatibility/failure risks:** title-derived collisions, weak source revision, provider model/time semantics, heuristic collapse loses diversity, ambiguous event seconds-vs-percent cache.

**Discriminating test, only with new Owner authorization:** Distinct recordings of same ballet action must remain independent; compare raw clip ranking and best-per-video collapse to human recall@K.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
