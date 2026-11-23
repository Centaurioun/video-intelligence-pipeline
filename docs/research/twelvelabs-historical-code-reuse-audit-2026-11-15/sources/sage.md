# SAGE — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [aahilshaikh-twlbs/SAGE](https://github.com/aahilshaikh-twlbs/SAGE)  
**Historical source revision:** [`fe6facc507fb7b65e806adc45224b971aca3fc1e`](https://github.com/aahilshaikh-twlbs/SAGE/commit/fe6facc507fb7b65e806adc45224b971aca3fc1e)  
**Current upstream branch HEAD:** [`fe6facc507fb7b65e806adc45224b971aca3fc1e`](https://github.com/aahilshaikh-twlbs/SAGE/commit/fe6facc507fb7b65e806adc45224b971aca3fc1e) (2026-11-15)  
**Owner fork:** [Centaurioun/SAGE](https://github.com/Centaurioun/SAGE)  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** README mentions MIT; legal grant/package confidence historically PARTIALLY_VERIFIED.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`backend/app.py::upload_to_s3_streaming`](https://github.com/aahilshaikh-twlbs/SAGE/blob/fe6facc507fb7b65e806adc45224b971aca3fc1e/backend/app.py) | multipart upload to S3 with metadata/status |
| [`backend/app.py::generate_embeddings_async`](https://github.com/aahilshaikh-twlbs/SAGE/blob/fe6facc507fb7b65e806adc45224b971aca3fc1e/backend/app.py) | Marengo-retrieval-2.7 embeddings with video_clip_length=2 and clip/video scopes |
| [`backend/app.py::compare_local_videos`](https://github.com/aahilshaikh-twlbs/SAGE/blob/fe6facc507fb7b65e806adc45224b971aca3fc1e/backend/app.py) | compares aligned ordinal segments from two videos; difference intervals and threshold |
| [`frontend/src/app/analysis/page.tsx`](https://github.com/aahilshaikh-twlbs/SAGE/blob/fe6facc507fb7b65e806adc45224b971aca3fc1e/frontend/src/app/analysis/page.tsx) | paired timeline, shared playback and markers |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Two-video visual difference preview and explicit separate numeric comparison from narrative interpretation can help source-family review.

**VIP present counterpart(s):** [`src/vip_fvs/multi_source_retrieval.py::retrieve_multi_source`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_retrieval.py); [`src/vip_fvs/review_bundle.py::_validate_payload`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/review_bundle.py).

**Adoption status:** Historical read-only/map-only; no provider adapter imported. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `USE_AS_DESIGN_REFERENCE for paired reviewer; DEFER algorithmic import` · **Priority:** `P3`.

Technical value: Two-video visual difference preview and explicit separate numeric comparison from narrative interpretation can help source-family review.

**Key compatibility/failure risks:** same-time segment index comparison cannot handle reliable nonzero-offset/multicam matching; process-local embeddings; provider/S3 and browser credential management; model seconds not PTS.

**Discriminating test, only with new Owner authorization:** Shift one video by 10s and preserve human-verified same-source relation; ordinal method must not be assumed correct. Side-by-side UX test with fake clips.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
