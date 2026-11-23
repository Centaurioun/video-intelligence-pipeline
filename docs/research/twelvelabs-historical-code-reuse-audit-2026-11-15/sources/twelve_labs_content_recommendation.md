# Twelve-Labs-Content-Recommendation — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_NAMED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [Hrishikesh332/Twelve-Labs-Content-Recommendation](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation)  
**Historical source revision:** [`3747cf1e88f153a0a80ce534e9a37e13435ab85a`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation/commit/3747cf1e88f153a0a80ce534e9a37e13435ab85a)  
**Current upstream branch HEAD:** [`3747cf1e88f153a0a80ce534e9a37e13435ab85a`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation/commit/3747cf1e88f153a0a80ce534e9a37e13435ab85a) (2026-11-15)  
**Owner fork:** [Centaurioun/Twelve-Labs-Content-Recommendation](https://github.com/Centaurioun/Twelve-Labs-Content-Recommendation)  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** NOT_OBSERVED: historical note reports no declared reuse license.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`backend-api/ingest_videos.py::create_video_embedding`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation/blob/3747cf1e88f153a0a80ce534e9a37e13435ab85a/backend-api/ingest_videos.py) | asset-level fused Marengo embedding submitted through provider; not clip/window extraction |
| [`backend-api/ingest_videos.py::stable_point_id`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation/blob/3747cf1e88f153a0a80ce534e9a37e13435ab85a/backend-api/ingest_videos.py) | path-derived point identity and Qdrant upsert |
| [`backend-api/app.py::search`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation/blob/3747cf1e88f153a0a80ce534e9a37e13435ab85a/backend-api/app.py) | text embedding searched against Qdrant, response defaults missing start/end to 0–30 seconds |
| [`backend-api/app.py::init_qdrant`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation/blob/3747cf1e88f153a0a80ce534e9a37e13435ab85a/backend-api/app.py) | explicit vector-dimension check with optional destructive collection recreation |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Strict vector-dimension compatibility checks, run-result logging and idempotent-point *concept*. The ingest script uses asset-scope vectors and cannot locate a 2–5-second useful moment.

**VIP present counterpart(s):** [`experiments/persistent_local_index/indexer.py::index_one_source`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/indexer.py); [`experiments/persistent_local_index/storage.py::append_source_segment`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/storage.py); [`src/vip_fvs/semantic_index.py::PersistentLocalSemanticIndexEngine`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/semantic_index.py).

**Adoption status:** SOURCE_RESEARCH_ONLY; source map-only; no product source imports verified. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `KEEP_CURRENT_VIP_IMPLEMENTATION; USE_AS_DESIGN_REFERENCE only` · **Priority:** `P3`.

Technical value: Strict vector-dimension compatibility checks, run-result logging and idempotent-point *concept*. The ingest script uses asset-scope vectors and cannot locate a 2–5-second useful moment.

**Key compatibility/failure risks:** S3/provider dependence, path-keyed IDs, hard-coded provider dimensions, destructive collection reset, invented time bounds and lack of source PTS.

**Discriminating test, only with new Owner authorization:** If a future vector backend is considered, compare shape validation, restart and source-version invalidation against current local SQLite/vector generations. No provider calls without approval.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
