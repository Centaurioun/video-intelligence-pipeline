# Executive: what the project originally examined, what actually transferred, what to do now

**Question:** Are there other original applications/repos from VIP inception beyond Video Duplicate Finder and the Google AI Studio prototype? **Answer: YES — fourteen independently pinned sources from the 2026-09-11 reference pack, all related to TwelveLabs in name or implementation.** The original 15 including VDF are in [`reference-pack/manifest.yaml`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/manifest.yaml); source-level notes, upstream commits and current VIP code have been cross-checked.

## Exact grouping — avoid “all from official TwelveLabs”

- **4 official `twelvelabs-io` GitHub originals:** `multi-modal-video-search`, `video-embeddings-evaluation-framework`, `twelve-labs-claude-code-plugin`, `tl-marengo-bedrock-s3`.
- **3 community repositories explicitly named TwelveLabs:** `Twelve-Labs-Content-Recommendation`, `Twelve-Labs-Content-Intelligence`, `TwelveLabs-Video-DeepResearch`.
- **7 applications that use TwelveLabs as a technical dependency:** `video2reel`, `Indexing-Tooling`, `SAGE`, `crop-seek`, `creator-discovery`, `brand-integration-assistant-public`, `Recurser`.
- **Separate recovered Google source** `prototypes/google-video-analyzer/` has its own [PR #271 traceability report](https://github.com/Centaurioun/video-intelligence-pipeline/pull/271), not counted again.

Every one of the fourteen was **CONFIRMED_HISTORICAL_SOURCE**, but **not confirmed adopted application code**. Exact original and fork links are in [register](upstream-register.json).

## Practical priority, not popularity

| Candidate | Concrete original implementation | VIP currently | Recommendation |
|---|---|---|---|
| **TwelveLabs multi-modal search** | [`src/search_client.py::_rrf_fusion`](https://github.com/twelvelabs-io/multi-modal-video-search/blob/9f6dc2edf20e11f40486b31b89aefe83778a633f/src/search_client.py); separate visual/audio/transcript vectors | [`src/gate1/ranking.py::rank_arm`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/ranking.py), exact independent single space | **P2 / future Gate1 algorithm experiment**, only after source/window IDs and multiple modalities are real |
| **TwelveLabs evaluation framework** | [`metrics.py::ANETdetection`](https://github.com/twelvelabs-io/video-embeddings-evaluation-framework/blob/4efffd37bee3ba8ee75b98cd3409108570027c46/temporal_action_localization/libs/utils/metrics.py) and temporal segment F1 | [`src/gate0/evaluation.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate0/evaluation.py) and [`src/gate1/evaluation.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/evaluation.py) independent Hit@K/reviewer metrics | **P2 / adapt metric definitions**, only if a localization trial is separately authorized |
| **TwelveLabs Claude plugin** | [`hooks/post-index-video.py`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/hooks/post-index-video.py), async task/source IDs | [`src/vip_fvs/multi_source_recovery.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_recovery.py) durable journaling | **P2 / interface reference**, not third-party plugin import |
| **SAGE + Multi-Modal compare** | paired segment comparison, possible time shifts, UI | VIP review bundles, native temporal refinement | **P3 / human review concept only**; current comparison code not acceptable identity/PTS authority |
| **Crop & Seek / Creator Discovery** | image crop→video search, query-by-video segment embeddings | image/video reference search not accepted in alpha | **P3 / future Gate1 UX and query capability**, no current critical path |
| **video2reel** | semantics→selection→caption/crop/render | VIP has source-native PTS and Gate3 plan/QC contracts | **REJECT importing renderer**; preserve editing contracts |
| **Recurser** | visible, bounded create→score→revise loop | VIP has stricter QC attestations and human review | **P3 / UX/status reference** |
| **Content Recommendation / Intelligence / Bedrock notebook** | Qdrant asset vectors / moderation JSON / managed cloud vector | durable local index and source digest/PTS contracts | **P3/REJECT as core topology**; do not migrate to cloud for demo parity |
| **Indexing-Tooling / Brand Assistant** | batch provider indexing / marketing insertion | source immutability and source-bound candidate/refinement | **REJECT source code**; only conceptual progress or editorial suggestion shape |

## WHAT WE ACTUALLY TOOK

The current repository preserves **research evidence** including 34 selected copied *reference* files from three permissively licensed sources. It also has architecture decisions informed by the external comparisons: per-space model boundaries, provenance-bearing candidate windows, semantic/edit precision separation, no provider-native “confidence” as truth, and optional future fusion. These ideas are **architectural influence**, not attribution proof that any production module was adapted/copy-pasted. The observed product modules implement independent PTS/ranking/durable recovery.

## WHAT WE SHOULD HAVE REUSED BUT DID NOT

Not an established past implementation failure: Sept memos explicitly **deferred multimodal fusion, cloud services, generic agent plugins and image/video reference queries** for Gate0. Nevertheless, before later designing *new* multimodal fusion or temporal-localization metrics, test/reference the already reviewed exact source functions; otherwise VIP might waste effort reinventing established generic methods. No such new implementation is authorized by this report.

## WHAT CHANGED

Among the 14 rechecked original upstream branch heads, **13 equal the September pinned SHA** and only [Video DeepResearch](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/compare/07efb1f0c267caa050b5470ca49b60aae9eb1f95...793901a1b071c976bb2da4090bcdceac9e6ff6e0) is **three commits ahead**. Those three modify `sonar_service.py`, `twelvelabs_service.py`, routes, dependencies and frontend. No live API call, provider compatibility, or accuracy improvement was verified.

**Do now:** no feature change. Preserve this evidence and finish the Owner's authentic SigLIP2 Base single-video local alpha. Future multimodal fusion, reference queries, MCP, managed providers or real archive experiments require their own Gate/Owner authority.
