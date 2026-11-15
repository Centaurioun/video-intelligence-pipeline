# multi-modal-video-search — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** OFFICIAL_TWELVELABS · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [twelvelabs-io/multi-modal-video-search](https://github.com/twelvelabs-io/multi-modal-video-search)  
**Historical source revision:** [`9f6dc2edf20e11f40486b31b89aefe83778a633f`](https://github.com/twelvelabs-io/multi-modal-video-search/commit/9f6dc2edf20e11f40486b31b89aefe83778a633f)  
**Current upstream branch HEAD:** [`9f6dc2edf20e11f40486b31b89aefe83778a633f`](https://github.com/twelvelabs-io/multi-modal-video-search/commit/9f6dc2edf20e11f40486b31b89aefe83778a633f) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** NOT_OBSERVED as copy grant in Phase-0 note; separate licensing review.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`src/mongodb_client.py::store_segment_embeddings`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/mongodb_client.py) | per-segment visual/audio/transcription vectors in distinct Mongo collections, numeric semantic start/end |
| [`src/search_client.py::_rrf_fusion`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/search_client.py) | weighted RRF with k=60; joins by (video_id,start_time) |
| [`src/search_client.py::_weighted_fusion`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/search_client.py) | sums modality-specific similarity scores with chosen weights |
| [`src/search_client.py::compute_dynamic_weights`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/search_client.py) | anchor-query cosine similarity and softmax routing of modality weights |
| [`src/compare_client.py::align_segments`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/compare_client.py) | positional pairing when counts equal; greedy visual alignment otherwise; cosine/L2 flags |
| [`src/compare_client.py::compute_fingerprint`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/compare_client.py) | per-modality mean vectors for video-level similarity |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** **Strongest non-VDF future functional candidate**: inspectable fusion, modality contribution breakdown, multimodal segment comparison and explainable results. More applicable to Gate1 than cloud stack adoption.

**VIP present counterpart(s):** [`src/gate1/ranking.py::rank_arm`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/ranking.py); [`src/gate1/evaluation.py::evaluate_comparison`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/evaluation.py); [`experiments/persistent_local_index/search.py::query_generation`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/search.py).

**Adoption status:** Referenced in pre-ASTRA multimodal memo; only concept considered; no MongoDB/Bedrock or RRF implementation verified in current VIP product. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `ADAPT_SOURCE_ALGORITHM concept (RRF only) in future Gate1 benchmark; KEEP_CURRENT_VIP_IMPLEMENTATION now` · **Priority:** `P2`.

Technical value: **Strongest non-VDF future functional candidate**: inspectable fusion, modality contribution breakdown, multimodal segment comparison and explainable results. More applicable to Gate1 than cloud stack adoption.

**Key compatibility/failure risks:** AWS/Bedrock/Mongo tenancy; join key can collide, no verified same-window cross-modality alignment; positional compare mistakes same-count shifted videos; default combined union can increase FP; model scores are not calibrated confidence; README recall benchmark not independently replicated.

**Discriminating test, only with new Owner authorization:** Synthetic modality rank lists for same source-window IDs; compare RRF vs local exact baseline; test missing modality, different score scales, 2s shifts, repeated segment start and hard negatives. Never treat SMPTE-looking strings as PTS.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
