# Four official TwelveLabs repositories: code implementation and VIP correspondence

Four original public upstreams have owner `twelvelabs-io`. All four heads on 2026-11-15 equal their 2026-09-11 pinned source SHAs. Exact links/symbols below; detailed limits/tests per [dossier](sources/).

## 1. Multi-Modal Video Search — highest future algorithmic relevance

[`src/mongodb_client.py::store_segment_embeddings`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/mongodb_client.py) creates separate visual/audio/transcription records with `video_id`, `segment_id`, numeric `start_time` / `end_time` and embedding. [`src/search_client.py::_rrf_fusion`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/search_client.py#L267) uses rank fusion `sum_m w_m/(60+rank_m)`. Other implemented paths: `_weighted_fusion` and `compute_dynamic_weights` (query-anchor similarity/softmax). [`src/compare_client.py::align_segments`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/compare_client.py#L134) uses positional index for equal segment counts and greedy similarity otherwise. **These are direct code observations, not merely README claims.**

**Potential reuse:** RRF is easy to explain and insensitive to incompatible raw cosine distributions, but **not yet applicable in the single model-space alpha**. It joins by `(video_id,start_time)`, a weak join key if modalities segment differently. A VIP implementation must join by canonical source-revision/window ID, carry per-modality rank evidence and retain source-native time mapping. The README advertises VMAF/difference classes/recall percentages and SMPTE-style output, but real results and source-PTS guarantees **NOT_OBSERVED**. A matching HH:MM:SS:FF display is not a measured source-frame map.

**Action:** `ADAPT_SOURCE_ALGORITHM` / Gate1 only after a genuinely multi-modal retrieval benchmark; do not copy AWS/Bedrock/Mongo topology. [Dossier](sources/multi_modal_video_search.md).

## 2. Video Embeddings Evaluation Framework — metric vocabulary, not search engine

[`temporal_action_localization/libs/utils/metrics.py::ANETdetection`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_localization/libs/utils/metrics.py#L104) computes AP/mAP by temporal IoU thresholds; `segment_iou` computes interval overlap. [`temporal_action_segmentation/utils/eval.py::f_score/edit_score`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_segmentation/utils/eval.py#L59) evaluates segment-level label order and overlap.

VIP [`src/gate0/evaluation.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate0/evaluation.py) and [`src/gate1/evaluation.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/evaluation.py) already have independent human judgment and retrieval Hit@K/coverage scoring. Temporal localization AP and label F1 address a **different measurement** and should only be added with a labeled time interval experiment. **No PTS cut proof from tIoU**. MIT source and selected research snapshot confirmed. [Dossier](sources/video_embeddings_evaluation_framework.md).

## 3. TwelveLabs Claude Code Plugin — task state and interface, not canonical job authority

[`hooks/post-index-video.py::extract_task_info`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/hooks/post-index-video.py#L23) extracts task ID/source, records pending state through [`.twelvelabs/config_helper.py::add_pending_task`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/.twelvelabs/config_helper.py#L125). This establishes a usable CLI/MCP interaction grammar.

VIP already has durable [`MultiSourceRunJournal.start_or_resume`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_recovery.py#L192); ephemeral plugin JSON must not supplant it. MCP server is a separately installed npm program, not implemented in this plugin checkout; current provider/runtime compatibility **NOT_OBSERVED**. MIT snapshot preserved. **Action:** `USE_AS_DESIGN_REFERENCE` for a future opt-in local CLI/MCP, no product import. [Dossier](sources/twelve_labs_claude_plugin.md).

## 4. Marengo Bedrock S3 — optional managed-service research only

[`README.md`](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3/blob/b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c/README.md) describes Bedrock asynchronous Marengo for text/video/audio/image, Base64 vs S3 URI and S3 vector storage. The notebook `marengo_s3vectors.ipynb` is identified in the historical audit, but **this follow-up did not execute or fully inspect the notebook**. Claims of 1024-dim or nearly identical Base64/S3 embeddings remain README/data-model claims, not performance measurements.

**Action:** `DEFER` until an approved provider/managed cloud comparison and data-egress policy, rather than replacing the existing local index. [Dossier](sources/tl_marengo_bedrock_s3.md).
