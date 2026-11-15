# video-embeddings-evaluation-framework — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** OFFICIAL_TWELVELABS · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [twelvelabs-io/video-embeddings-evaluation-framework](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework)  
**Historical source revision:** [`4efffd37bee3ba8ee75b98cd3409108570027c46`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/commit/4efffd37bee3ba8ee75b98cd3409108570027c46)  
**Current upstream branch HEAD:** [`4efffd37bee3ba8ee75b98cd3409108570027c46`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/commit/4efffd37bee3ba8ee75b98cd3409108570027c46) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** MIT declared in LICENSE and 10 curated source snapshots; datasets/models need separate review.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`temporal_action_localization/libs/utils/metrics.py::ANETdetection`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_localization/libs/utils/metrics.py) | temporal localization AP/mAP over tIoU thresholds; matching predictions/GT |
| [`temporal_action_localization/libs/utils/metrics.py::segment_iou`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_localization/libs/utils/metrics.py) | semantic interval overlap computation |
| [`temporal_action_segmentation/utils/eval.py::edit_score`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_segmentation/utils/eval.py) | label-sequence Levenshtein edit score |
| [`temporal_action_segmentation/utils/eval.py::f_score`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_segmentation/utils/eval.py) | overlap-based segment F1 |
| [`knn/main.py`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/knn/main.py) | simple clip/video embedding kNN classification probe |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Benchmark definitions and independent metric verification, especially when multiple temporal representations are eventually compared; **not** an archive indexing service.

**VIP present counterpart(s):** [`src/gate0/evaluation.py::reviewer_judgments`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate0/evaluation.py); [`src/gate1/evaluation.py::evaluate_comparison`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/evaluation.py).

**Adoption status:** 10 selected source files copied under reference-pack; current VIP uses independent Hit@K/review evidence; no observed ANETdetection code import in src. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `ADAPT_SOURCE_ALGORITHM (metric semantics only) after Gate1 benchmark approval` · **Priority:** `P2`.

Technical value: Benchmark definitions and independent metric verification, especially when multiple temporal representations are eventually compared; **not** an archive indexing service.

**Key compatibility/failure risks:** Action-localization labels and fixed annotations differ from useful-moment retrieval; temporal semantic tIoU never certifies frame-level editing; published embeddings/datasets are external and models differ.

**Discriminating test, only with new Owner authorization:** Deterministic toy interval fixtures with equal/partial/zero overlap and reviewer-mismatch states; compare against Gate0 Hit@K and newly frozen semantic localization metric; must not contaminate label firewall.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
