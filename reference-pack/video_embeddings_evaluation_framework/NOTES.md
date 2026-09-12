# Source identity

- **Logical ID:** `video_embeddings_evaluation_framework`
- **Repository:** [twelvelabs-io/video-embeddings-evaluation-framework](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework)
- **Source URL / local checkout:** `https://github.com/twelvelabs-io/video-embeddings-evaluation-framework.git` / `external/video_embeddings_evaluation_framework`
- **Relationship:** public upstream repository (`isFork: false`, no GitHub parent observed). A matching Centaurioun fork was **NOT_OBSERVED** in the visible namespace lookup on 2026-09-11.
- **Default branch:** `main`; GitHub-reported repository size: about 22.2 MB; observed sparse checkout: about 716 KB including Git metadata.
- **Capture date:** 2026-09-11. The checkout is shallow and sparse and deliberately excludes supplied embedding archives/datasets.

# Exact analyzed revision

- **Commit:** `4efffd37bee3ba8ee75b98cd3409108570027c46`
- **Observed commit subject/date:** `add paper link` / 2024-08-23.
- **Sparse scope observed:** top-level benchmark guidance, kNN/linear-probe entrypoints, temporal-localization configuration/metrics, and temporal-segmentation model/evaluation code.

# Purpose

An offline PyTorch evaluation framework for pre-extracted TwelveLabs video-feature vectors. It covers action classification via kNN and linear probing, temporal action localization, temporal action segmentation, and embedding visualization on established research datasets.

# Why it matters to this project

It supplies useful evaluation vocabulary and metric implementations for testing clip/window representations instead of adopting a provider's qualitative claims. In particular, it keeps temporal overlap metrics separate from a claim of frame-accurate editing.

# Relevant architecture

The framework assumes precomputed video-level and clip-level embeddings plus metadata. Its scripts load train/validation embedding directories, normalize vectors, train simple downstream classifiers or evaluate sequence/localization models, and write result logs. Temporal-localization evaluation matches predicted `(start, end, label, score)` records to ground truth using tIoU and interpolated AP. Temporal segmentation evaluates frame-label accuracy, edit distance, and F1 at overlap thresholds.

# Data flow

1. A benchmark supplies per-video metadata and pre-extracted video/clip `.npy` vectors.
2. kNN or a linear classifier evaluates action-label separability.
3. Temporal-localization models produce scored time spans; `ANETdetection` computes mAP across tIoU thresholds.
4. Temporal-segmentation predictions are compared with ground-truth frame labels for accuracy, edit score, and F1 at 0.10/0.25/0.50 overlap.

This is an evaluation pipeline, not an archive ingestion/search implementation. Its temporal outputs are metrics for annotated semantic intervals, not measured source-frame cut points.

# Relevant interfaces

- `knn/main.py`: CLI-style kNN benchmark over video or clip embeddings; reports top-1 classification accuracy.
- `linear_probing/main.py`: linear-classifier training/evaluation over precomputed vectors.
- `temporal_action_localization/README.md` and `libs/core/config.py`: localization data/configuration contract.
- `temporal_action_localization/libs/utils/metrics.py`: `ANETdetection`, tIoU, and interpolated AP/mAP implementation.
- `temporal_action_segmentation/utils/eval.py`: accuracy, edit score, and overlap F1 evaluation.

# Reuse hypothesis

**PRELIMINARY CLASSIFICATION: BENCHMARK ONLY / ADAPT.**

Adapt the metric definitions and reproducible-evaluation structure into the future PoC benchmark. Do not adopt its pretrained vectors, model-specific labels, CUDA assumptions, datasets, or downstream training stack as a runtime dependency. The future benchmark also needs retrieval-specific Recall@K, precision/MRR, duplicate/provenance accuracy, human edit usefulness, cost, throughput, and measured frame/PTS refinement checks.

# Key files

Ten compact source files are selected for `reference-pack/video_embeddings_evaluation_framework/source/`:

- `LICENSE`, `README.md` — declared MIT license, scope, supported benchmarks, and video/clip embedding artifact format.
- `knn/main.py`, `linear_probing/main.py` — two lightweight evaluation entrypoints.
- `temporal_action_localization/README.md`, `libs/core/config.py`, `libs/modeling/meta_archs.py`, `libs/utils/metrics.py` — localization benchmark context and tIoU/AP mechanics.
- `temporal_action_segmentation/modeling/model.py`, `utils/eval.py` — segmentation model contract and accuracy/edit/F1 metrics.

# What was intentionally omitted from the curated pack

- Published embeddings, source videos, dataset downloads, result directories, visualizations, checkpoints, dependencies, and full history.
- Remaining model internals not needed to understand the selected evaluation contracts.
- Any execution output; no benchmark data was downloaded or run in Phase 0.

# Known limitations / outdated assumptions

- The pinned revision is from 2024 and evaluates TwelveLabs-precomputed features; it is not provider-neutral evidence of current model quality.
- Its task suite is principally action recognition/localization/segmentation, not end-user semantic archive retrieval or edit planning.
- Default scripts assume CUDA-capable PyTorch environments and supplied dataset layout.
- tIoU and segmentation F1 are useful semantic-window metrics but do not certify sub-second/frame/PTS accuracy.
- No performance result, paper claim, or data download was rerun here; such outcomes are **NOT_OBSERVED**.

# Open architecture questions

1. What small, consented archive subset and ground-truth protocol can test local, DeepSeek, Gemini, and optional TwelveLabs fairly?
2. Which retrieval and temporal metrics should be hard acceptance gates for the PoC?
3. How should semantic-window tIoU be paired with deterministic frame/PTS refinement measurements?
4. Which annotation workload is feasible without overfitting architecture decisions to an academic action dataset?

# Verification state

| Item | State | Evidence |
|---|---|---|
| Source identity and public upstream metadata | VERIFIED | GitHub metadata and origin remote were inspected. |
| Default branch and pinned analyzed SHA | VERIFIED | `main` and `4efffd37...27c46` were read from the sparse checkout. |
| Metric/code descriptions | VERIFIED | Selected README and evaluation sources were inspected. |
| Matching Centaurioun fork | NOT_OBSERVED | Visible-namespace lookup returned no matching reference name on capture date. |
| Curated selection | VERIFIED | Ten relevant source files are declared in the selection manifest. |
| Curated source snapshots | VERIFIED | Scoped `build-reference-pack.py --check` verified all ten selected snapshots. |
| Benchmark execution or quality claims | NOT_OBSERVED | Datasets/embeddings were deliberately not downloaded or executed. |
