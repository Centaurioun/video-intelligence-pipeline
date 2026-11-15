# tl-marengo-bedrock-s3 — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** OFFICIAL_TWELVELABS · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [twelvelabs-io/tl-marengo-bedrock-s3](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3)  
**Historical source revision:** [`b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/commit/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c)  
**Current upstream branch HEAD:** [`b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/commit/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** NOT_OBSERVED in inspected history.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`README.md`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/blob/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c/README.md) | documents embedding through Bedrock for text/image/audio/video and S3 Vector Store |
| [`README.md::generate_video_embedding`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/blob/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c/README.md) | Base64 media embedding example; source text, not a tested result |
| [`README.md::generate_video_embedding_from_s3`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/blob/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c/README.md) | S3 URI media and async provider topology |
| [`marengo_s3vectors.ipynb`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/blob/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c/marengo_s3vectors.ipynb) | notebook implementation is named but **not fully reopened/read in this follow-up** |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Illustrates optional managed/cloud representation and storage trade-offs, especially size and network boundary for multimedia; not relevant to local-only alpha.

**VIP present counterpart(s):** [`experiments/persistent_local_index/storage.py::open_or_create_generation`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/storage.py); [`src/gate0/media/source_guard.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate0/media/source_guard.py).

**Adoption status:** MAP_ONLY historical reference; notebook not imported. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `DEFER; REJECT default core backend import` · **Priority:** `P3`.

Technical value: Illustrates optional managed/cloud representation and storage trade-offs, especially size and network boundary for multimedia; not relevant to local-only alpha.

**Key compatibility/failure risks:** Provider cost, AWS egress, source custody, model dimension/config drift; README claims of Base64/S3 equivalence unverified as execution; potentially destructive cleanup examples.

**Discriminating test, only with new Owner authorization:** If Gate1 cloud experiment separately authorized, compare output-identical embeddings with input digests and billed bytes; do not trust README equivalence.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
