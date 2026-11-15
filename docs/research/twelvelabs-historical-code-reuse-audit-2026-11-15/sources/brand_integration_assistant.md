# brand-integration-assistant-public — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [mrnkim/brand-integration-assistant-public](https://github.com/mrnkim/brand-integration-assistant-public)  
**Historical source revision:** [`88431c98c64f0ead7621a316a0faf7c0bedb6888`](https://github.com/mrnkim/brand-integration-assistant-public/commit/88431c98c64f0ead7621a316a0faf7c0bedb6888)  
**Current upstream branch HEAD:** [`88431c98c64f0ead7621a316a0faf7c0bedb6888`](https://github.com/mrnkim/brand-integration-assistant-public/commit/88431c98c64f0ead7621a316a0faf7c0bedb6888) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** No declared reuse grant observed.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`src/app/api/vectors/store/route.ts::POST`](https://github.com/mrnkim/brand-integration-assistant-public/blob/88431c98c64f0ead7621a316a0faf7c0bedb6888/src/app/api/vectors/store/route.ts) | segment vector metadata including provider offsets and title-based IDs |
| [`src/app/api/embeddingSearch/videoToVideo/route.ts::POST`](https://github.com/mrnkim/brand-integration-assistant-public/blob/88431c98c64f0ead7621a316a0faf7c0bedb6888/src/app/api/embeddingSearch/videoToVideo/route.ts) | clip similarity query and best score per video |
| [`src/app/api/analyze/route.ts::GET`](https://github.com/mrnkim/brand-integration-assistant-public/blob/88431c98c64f0ead7621a316a0faf7c0bedb6888/src/app/api/analyze/route.ts) | provider produces advertisement-oriented category/brand analysis |
| [`src/app/api/generateChapters/route.tsx`](https://github.com/mrnkim/brand-integration-assistant-public/blob/88431c98c64f0ead7621a316a0faf7c0bedb6888/src/app/api/generateChapters/route.tsx) | provider prose suggestion of insertion/chapter moments |
| [`src/scripts/storeContentEmbeddings.js`](https://github.com/mrnkim/brand-integration-assistant-public/blob/88431c98c64f0ead7621a316a0faf7c0bedb6888/src/scripts/storeContentEmbeddings.js) | provider index pagination, small delays and continue-after-error |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Semantic chapter/insertion proposal is conceptually close to editorial candidate suggestions; no evidence of precise or human-approved cut points.

**VIP present counterpart(s):** [`src/vip_fvs/review_bundle.py::_validate_payload`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/review_bundle.py); [`src/gate3/refinement.py::refine`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/refinement.py).

**Adoption status:** Historical map-only; no marketing/provider code integrated. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `REJECT source code; USE_AS_DESIGN_REFERENCE only for editorial proposal separations` · **Priority:** `REJECT`.

Technical value: Semantic chapter/insertion proposal is conceptually close to editorial candidate suggestions; no evidence of precise or human-approved cut points.

**Key compatibility/failure risks:** Advertising taxonomy, uncalibrated 2x overlap heuristic, title collision, API token exposure risk and unsafe vector deletion/reset routes identified by historical security review.

**Discriminating test, only with new Owner authorization:** Never let a provider insertion timestamp bypass VIP PTS/refinement or human editorial decision; test collisions and auth only if a feature is separately approved.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
