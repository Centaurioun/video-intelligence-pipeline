# Historical external repository discovery register

**Evidence provenance:** [Phase-0 curated manifest](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/manifest.yaml) captured 2026-09-11, corroborated by [selected-file manifest](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/selection-manifest.json), [source configuration](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/scripts/reference-sources.json) and individual `reference-pack/<id>/NOTES.md` files. An entry is **CONFIRMED_HISTORICAL_SOURCE** because a pinned source assessment was captured; **not** because its source was integrated. GitHub public upstream branch refs were checked 2026-11-15. The abbreviated hashes below are display only; [source-registry.json](source-registry.json) holds full immutable values.

| ID | Original upstream (not Owner fork) | Historical considered SHA | Current upstream SHA | Intended historical role / status |
|---|---|---|---|---|
| H01 | [0x90d/videoduplicatefinder](https://github.com/0x90d/videoduplicatefinder) | `6576054` | `4ab0e82` | duplicate/partial provenance, proposed external CLI, no source copy |
| H02 | [Hrishikesh332/video2reel](https://github.com/Hrishikesh332/video2reel) | `08ec169` | `08ec169` | highlights, crop, captions; concepts only |
| H03 | [Hrishikesh332/Indexing-Tooling](https://github.com/Hrishikesh332/Indexing-Tooling) | `9bff310` | `9bff310` | batch/ingest progress; reject downloader/cleanup |
| H04 | [Hrishikesh332/Twelve-Labs-Content-Recommendation](https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation) | `3747cf1` | `3747cf1` | Qdrant + TwelveLabs embedding demo; no backend adoption |
| H05 | [Hrishikesh332/Twelve-Labs-Content-Intelligence](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence) | `21f5fa5` | `21f5fa5` | structured analysis/UI; reject fallback timing/security |
| H06 | [aahilshaikh-twlbs/SAGE](https://github.com/aahilshaikh-twlbs/SAGE) | `fe6facc` | `fe6facc` | two-video segment comparison and pair-player UX |
| H07 | [Hrishikesh332/TwelveLabs-Video-DeepResearch](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch) | `07efb1f` | `793901a` | optional provider-video-to-research enrichment |
| H08 | [twelvelabs-io/twelve-labs-claude-code-plugin](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin) | `c9d4936` | `c9d4936` | agent command/poll/hook reference |
| H09 | [twelvelabs-io/multi-modal-video-search](https://github.com/twelvelabs-io/multi-modal-video-search) | `9f6dc2e` | `9f6dc2e` | modality separation, RRF/fusion research |
| H10 | [twelvelabs-io/video-embeddings-evaluation-framework](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework) | `4efffd3` | `4efffd3` | benchmark metrics, tIoU/mAP/F1 reference |
| H11 | [twelvelabs-io/tl-marengo-bedrock-s3](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3) | `b30fdf7` | `b30fdf7` | managed multimodal embedding/store example |
| H12 | [mrnkim/crop-seek](https://github.com/mrnkim/crop-seek) | `b57bdbc` | `b57bdbc` | image crop-to-video search UX |
| H13 | [mrnkim/creator-discovery](https://github.com/mrnkim/creator-discovery) | `80a61f8` | `80a61f8` | clip vectors, ranking, timeline heatmap |
| H14 | [mrnkim/brand-integration-assistant-public](https://github.com/mrnkim/brand-integration-assistant-public) | `88431c9` | `88431c9` | brand insertion editorial-scoring concept |
| H15 | [aahilshaikh-twlbs/Recurser](https://github.com/aahilshaikh-twlbs/Recurser) | `9cda1a2` | `9cda1a2` | bounded review/QC iteration/status UX |

The first documented *repository-captured consideration* is 2026-09-11. Earlier spoken discussion may have occurred, but is not dated by the manifest. Every H01–H15 is **CONFIRMED_HISTORICAL_SOURCE**; chronological first *conversation mention*, specific approval, and all branch histories remain **NOT_OBSERVED** unless separately traced. The Owner-associated forks in the manifest are H01–H06; others have no verified Owner fork.

**Google AI Studio application:** separate **CONFIRMED_HISTORICAL_SOURCE (internal prototype)**, not an upstream Git repository: [preserved source](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/prototypes/google-video-analyzer/), imported 2026-09-12 by commit `d284c500fb4ff5359d993d718e167c57b37fcd28`.

**Later researched technologies are not retroactively September historical sources.** The user-provided 2026-09-26 technology study mentions Qdrant, LanceDB, OpenTimelineIO, FiftyOne, Essentia, Chromaprint, ffmpeg-quality-metrics, PyAV, PySceneDetect, TransNetV2, InternVideo2 and others. For these, the repository-precise original upstream SHA/approval status was not reconstructed in this scoped audit: **NEWLY_DISCOVERED_CANDIDATE** for technology radar; detailed code baseline **NOT_OBSERVED**. Qdrant appears as an implementation used by H04 but that is not proof the Qdrant upstream repository itself was cloned, benchmarked or approved.

**H01 Owner fork current-state correction:** `Centaurioun/videoduplicatefinder` `master@4ab0e82` and `0x90d/videoduplicatefinder` `master@4ab0e82`; historical VDF snapshot `6576054` was *not* current fork HEAD. Any claimed number of missing PRs is **UNVERIFIED_ORIGIN**, not a valid measure.