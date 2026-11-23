# Priority matrix, viable architectures and reconsideration triggers

[Full 17-column machine-readable priority matrix](priority-matrix.csv) is canonical for per-repository scoring; individual deep dossiers contain source refs, exact SHA, risks and tests.

## Strongest candidates ranked for actual VIP objectives

| Priority | Original source | Value hypothesis | Action |
|---|---|---|---|
| **P2** | Multi-Modal Video Search | RRF/explicit modality attribution when future visual+audio+transcript indexes genuinely exist | **ADAPT_SOURCE_ALGORITHM**, independently implement bounded normalized fusion under Gate1 after separate approval |
| **P2** | Video Embeddings Evaluation Framework | Semantic temporal localization IoU/AP/F1 evaluation when time-labeled benchmark exists | **ADAPT_SOURCE_ALGORITHM** metric vocabulary; retain current Hit@K |
| **P2** | TwelveLabs Claude Plugin | Agent-facing async task/status lifecycle when a VIP CLI/MCP interface earns UX priority | **USE_AS_DESIGN_REFERENCE**; existing durable journal wins |
| **P3** | SAGE, Crop & Seek, Creator Discovery | Paired compare, image crop-to-query, video-to-video similarity and review UX | **DEFER / USE_AS_DESIGN_REFERENCE**; not alpha |
| **P3** | Video DeepResearch, Recurser, video2reel | Optional video facts enrichment or review→QC loop | **DEFER**; no provider or renderer adoption |
| **P3** | Marengo Bedrock S3, Content Recommendation, Content Intelligence | Cloud/asset-vector/analysis demonstration | **DEFER/REJECT core**; no benefit proven over local source-bound index |
| **REJECT** | Indexing-Tooling, Brand Assistant direct implementation | Acquisition/cleanup and advertising scoring not correct product behavior | **REJECT direct import**, keep only selected ideas |

No new P0 or P1 **because actual current workload benefit is not measured and Owner alpha freeze forbids new features**.

## Architecture approaches (Superpowers brainstorming: evaluation only, no approved design)

**A — Keep current local-first single-space VIP index and ranker.** Lowest risk/current choice. Safe source-native PTS, source digests, complete index/restore story independent of vendor. Weakness: later modalities need explicit experiments.

**B — Import a whole TwelveLabs app or backend.** Decline: those apps embody S3/Bedrock/Qdrant/Pinecone/Mongo/proprietary SDK, weak content identifiers and provider-second assumptions. Runtime and licensing uncertainty costs exceed demonstrated value.

**C — Adapt narrow algorithms into VIP (RRF, localization evaluation).** Best bounded future option. RRF should work on per-source-window ID + modality-specific rank lists, not `(provider_video_id,start_sec)`. Maintain independent model-space labels, source provenance, no fake probability and reviewer label firewall. Test on frozen synthetic then authorized labeled media.

**D — Expose third-party tool as isolated optional provider adapter.** If a particular TwelveLabs current capability wins a Gate1 benchmark and media/privacy permission exists, use a **version-pinned opt-in adapter**, not a default ingestion path. Separate provider/network permission from local code; hide credentials from browser and logs.

**E — Reimplement human interface patterns.** Paired player, crop reference, status timeline and explicit candidate card metadata can be independently built later against canonical VIP source snapshots/refinement. No provider/UI framework commitment yet.

**F — Freeze all new feature adoption until the authentic SigLIP2 Base alpha.** **Current recommended scheduling decision.** Capturing source evidence now prevents later reinvention without harming delivery.

## Reconsideration triggers

1. **Gate1 multimodal**: validated audio/transcript model-space records exist, and accepted benchmark queries show modality-specific gap in useful moment discovery. Then benchmark independent RRF vs calibrated weighted fusion, with per-modality results and raw rank evidence.
2. **Gate1 semantic localization**: a time-labeled task and ground-truth annotation protocol exist; compare tIoU/AP/F1 alongside retrieval useful-moment scores and separate measured PTS correctness.
3. **Gate1 image/video reference**: user workflow requires crop/reference querying; gather UI/test samples without claiming duplicate-source equivalence.
4. **Gate2 agent/tool orchestration**: observed need for human-facing async job/status vs existing CLI recovery; choose optional interface rather than copying ephemeral plugin state.
5. **Gate3 reviewer UI**: human reviewers demonstrably benefit from side-by-side video source evidence; design the smallest paired view, no model cut authority.
6. **Provider/cloud**: explicit media rights, provider terms, budget, consent and network egress authorization, then specific capability benchmark; no default AWS move.

**What to avoid:** one fused asset vector pretending to locate moments, semantic provider second times as edit cuts, title/filename/provider IDs as canonical asset identity, transitive similarity source collapse, destructive reset/deletes, exposed credentials, and direct use of old sample runtime dependencies.
