# Integration Opportunities Register (`O01`–`O28`)

**Date:** 2026-12-04  
**Source Register:** `docs/research/embeddinggemma2-cookbook-2026-12-01/INTEGRATION_OPPORTUNITIES.md` (`39627b14abf983c1493770e7ac93e6dec83e6731`)  
**Machine-Readable Parity File:** `docs/research/eg2-multimodal-research-2026-12-04/opportunities_o01_o28.json` (`schema_version: 1`, 28 items in strict 1:1 parity)  
**Reconciliation Anchors:** VIP `main@92788977033515770c58444592dbcc65fde31ae6` | Spike `main@9bcc8c0f44bcdfa275de185527859e2af73856ce` & `origin/main@78a34995af8521955924200ae314b7d474107b02`

Classification taxonomy:
- **`REUSE`**: Existing compatible VIP capability/contract reused directly without inventing a parallel implementation.
- **`ADAPT`**: Existing VIP, spike, or Cookbook pattern adapted cleanly into `experiments/eg2_research/` or candidate interfaces (stripping unapproved fallbacks/stacks).
- **`BUILD`**: New domain-specific research logic required (not already present in VIP/spike).
- **`EXPERIMENT`**: Hypothesis-driven empirical trial requiring isolated spaces, frozen controls, and held-out human judgments before product promotion.
- **`DEFER`**: Parked until upstream dependencies or quantitative reconsideration triggers are met.

---

## Summary Counts by Classification & Milestone

| Classification | Count | IDs |
|---|---:|---|
| **`REUSE`** | 3 | `O14`, `O21`, `O26` |
| **`ADAPT`** | 5 | `O01`, `O03`, `O04`, `O12`, `O22` |
| **`BUILD`** | 1 | `O02` |
| **`EXPERIMENT`** | 9 | `O05`, `O06`, `O08`, `O09`, `O10`, `O11`, `O16`, `O18`, `O19` |
| **`DEFER`** | 10 | `O07`, `O13`, `O15`, `O17`, `O20`, `O23`, `O24`, `O25`, `O27`, `O28` |

*(Exact totals: `3 REUSE + 5 ADAPT + 1 BUILD + 9 EXPERIMENT + 10 DEFER = 28`.)*

| Target Milestone | Count | IDs |
|---|---:|---|
| **`M1`** | 3 | `O01`, `O02`, `O04` |
| **`M2`** | 2 | `O12`, `O22` |
| **`M3`** | 11 | `O03`, `O05`, `O06`, `O08`, `O09`, `O10`, `O11`, `O14`, `O16`, `O18`, `O19` |
| **`M4`** | 6 | `O07`, `O13`, `O15`, `O17`, `O21`, `O26` |
| **`DEFER`** | 6 | `O20`, `O23`, `O24`, `O25`, `O27`, `O28` |

---

## Complete Register (`O01`–`O28`)

| ID | Title | Priority | Classification | Cost Class | Milestone |
|---|---|---|---|---|---|
| `O01` | Exact EG2 model/processor identity | `P1` | `ADAPT` | `LOW_CPU` | `M1` |
| `O02` | Terminology/aliases + natural-language expansion | `P1` | `BUILD` | `LOW_CPU` | `M1` |
| `O03` | Simple Visual RAG | `P1` | `ADAPT` | `LOW_CPU` | `M3` |
| `O04` | Dense+sparse RRF | `P1` | `ADAPT` | `LOW_CPU` | `M1` |
| `O05` | Image-reference search | `P1` | `EXPERIMENT` | `LOCAL_MPS` | `M3` |
| `O06` | Video-reference search | `P1` | `EXPERIMENT` | `LOCAL_MPS` | `M3` |
| `O07` | Agentic Visual RAG | `P1` | `DEFER` | `LOW_CPU` | `M4` |
| `O08` | Controlled EG2 fine-tuning | `P1R` | `EXPERIMENT` | `COLAB_GPU_BF16` | `M3` |
| `O09` | Mixed multimodal query | `P2` | `EXPERIMENT` | `LOCAL_MPS` | `M3` |
| `O10` | Multi-scale / phase/overlap | `P2` | `EXPERIMENT` | `HIGH_ARCHIVE_SCALE` | `M3` |
| `O11` | Pose-derived ROI and group ROI | `P2` | `EXPERIMENT` | `LOCAL_MPS` | `M3` |
| `O12` | Variable detail/processor budget | `P2` | `ADAPT` | `LOCAL_MPS` | `M2` |
| `O13` | Selected visual review | `P2` | `DEFER` | `LOW_CPU` | `M4` |
| `O14` | Temporal follow-up | `P2` | `REUSE` | `LOW_CPU` | `M3` |
| `O15` | OCR/caption text sidecars | `P2` | `DEFER` | `HUMAN_ANNOTATION` | `M4` |
| `O16` | Audio-semantic search | `P2` | `EXPERIMENT` | `LOCAL_MPS` | `M3` |
| `O17` | Clustering, category suggestions | `P2` | `DEFER` | `LOW_CPU` | `M4` |
| `O18` | MRL candidate generation | `P2` | `EXPERIMENT` | `HIGH_ARCHIVE_SCALE` | `M3` |
| `O19` | Frozen-vector relevance reranker | `P2` | `EXPERIMENT` | `LOW_CPU` | `M3` |
| `O20` | Local edge runtime | `P2` | `DEFER` | `LOCAL_MPS` | `DEFER` |
| `O21` | Cached previews, provenance and incremental generation | `P2` | `REUSE` | `LOW_CPU` | `M4` |
| `O22` | Human feedback/relevance review | `P2` | `ADAPT` | `HUMAN_ANNOTATION` | `M2` |
| `O23` | Text-only model adaptation | `P3` | `DEFER` | `COLAB_GPU_BF16` | `DEFER` |
| `O24` | Gemma 4 generative SFT/QLoRA | `P3` | `DEFER` | `COLAB_GPU_BF16` | `DEFER` |
| `O25` | TPU trainer adaptation | `P3` | `DEFER` | `COLAB_GPU_BF16` | `DEFER` |
| `O26` | Delegation/audit patterns | `P3` | `REUSE` | `LOW_CPU` | `M4` |
| `O27` | ANN/vector services | `P3` | `DEFER` | `HIGH_ARCHIVE_SCALE` | `DEFER` |
| `O28` | Domain-specific training data expansion | `P3` | `DEFER` | `HUMAN_ANNOTATION` | `DEFER` |

---

## Detailed Opportunity Specifications (`O01`–`O28`)

### `O01` — Exact EG2 model/processor identity
- **Priority / Classification / Milestone / Cost:** `P1` | `ADAPT` | `M1` | `LOW_CPU`
- **Repo State Cross-Check:** Spike `main@9bcc8c0f` & `origin/main@78a34995` `src/vip_embed_spike/model.py` (`load_model`, `processor_receipt`, `normalize_embedding`, `embed_query`, `embed_video`) + VIP `main@92788977` `experiments/persistent_local_index/model_space.py` (`SemanticSpace`, `semantic_space_id`, `assert_same_space`).
- **Reusable Surfaces:** `persistent_local_index.model_space.SemanticSpace`, `persistent_local_index.model_space.semantic_space_id`, `persistent_local_index.model_space.assert_same_space`, `vip_embed_spike.model.processor_receipt`, `vip_embed_spike.model.normalize_embedding`.
- **Dependencies:** VIP `persistent_local_index.model_space`; Spike `model.py` pure contract adaptation into `experiments/eg2_research/provenance.py`.
- **Expected Value:** Guarantees bitwise-reproducible model/processor/precision/prompt identity and prevents silent mixing of incompatible 768-D vector spaces.
- **Failure Criteria:** Any mismatch in model revision, processor digest, prompt mapping, non-finite norm, or baseline vs. adapted `space_id` fails closed without emitting mixed search scores.

### `O02` — Terminology/aliases + natural-language expansion
- **Priority / Classification / Milestone / Cost:** `P1` | `BUILD` | `M1` | `LOW_CPU`
- **Repo State Cross-Check:** Spike `78a34995:docs/research/ballet/concepts-v1.md` (28 concepts) & `ballet-vocabulary-en-tr.csv` + VIP `92788977:docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` §4 (FR/TR/EN alias rules & `arabesk` ambiguity).
- **Reusable Surfaces:** `spike@78a34995:docs/research/ballet/concepts-v1.md`, `spike@78a34995:docs/research/ballet/ballet-vocabulary-en-tr.csv`, `experiments/eg2_research/baselines.py:BALLET_ALIAS_TABLE`, `experiments/eg2_research/baselines.py:expand_query_variants`.
- **Dependencies:** `O01`.
- **Expected Value:** Improves non-training recall on French canonical terms, Turkish phonetic typos (e.g., `atitud`, `piruet`, `pile`), and English visual descriptions without collapsing queries into broken multilingual mean vectors.
- **Failure Criteria:** Held-out `P@5` or `MRR` fails to improve over `B0` single-query baseline, or ambiguous terms (e.g., `arabesk` music vs. `arabesque` pose) suppress non-ballet results.

### `O03` — Simple Visual RAG
- **Priority / Classification / Milestone / Cost:** `P1` | `ADAPT` | `M3` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/RAG_with_EmbeddingGemma.ipynb` + `CAPABILITY_REPORT.md` §3.2 grounded candidate contract vs. VIP `92788977:src/vip_fvs/retrieval_adapter.py` & `local_preview.py`.
- **Reusable Surfaces:** `vip_fvs.retrieval_adapter.RetrievalResult`, `vip_fvs.semantic_index.PersistentLocalSemanticIndexEngine`, `src/gate1/contracts/types.py:EVIDENCE_CLASSES`, Cookbook `RAG_with_EmbeddingGemma.ipynb` grounding pattern (minus Gemma 4).
- **Dependencies:** `O01`; `O02`; `O04`.
- **Expected Value:** Delivers source-attributed temporal candidates with inspected frame IDs, explicit unobserved conditions, and direct local search fallback using existing AI clients rather than a new Gemma 4 model.
- **Failure Criteria:** Responses emit ungrounded timestamps, omit unobserved flags, require Gemma 4 installation, or break direct local search when AI client is offline.

### `O04` — Dense+sparse RRF
- **Priority / Classification / Milestone / Cost:** `P1` | `ADAPT` | `M1` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb` (FTS5 `unicode61` + RRF `k=60`, stripping fake random-vector & canned fallbacks) + VIP `92788977:experiments/persistent_local_index/search.py`.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:LexicalSidecarIndex`, `experiments/eg2_research/baselines.py:rrf_fuse`, `persistent_local_index.search.exact_top_k_indexed`, Cookbook `Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb` FTS5+RRF pattern.
- **Dependencies:** `O01`; `O02`.
- **Expected Value:** Fuses dense semantic ranks with exact/diacritic-folded lexical sidecar hits without raw BM25-vs-cosine calibration bugs and without dropping candidates that lack text metadata.
- **Failure Criteria:** FTS5 syntax errors on punctuation/operators, dropped dense-only candidates when metadata is absent, fake/canned fallbacks, or net degradation vs. dense `B0` on held-out test queries.

### `O05` — Image-reference search
- **Priority / Classification / Milestone / Cost:** `P1` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/multimodal-embeddinggemma-with-sentence-transformers.ipynb` (`encode` image dict) + VIP `92788977:src/vip_fvs/query_modality.py` (currently `TEXT`-only executable).
- **Reusable Surfaces:** `vip_fvs.query_modality.QueryEnvelope`, `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`.
- **Dependencies:** `O01`; `O22`.
- **Expected Value:** Enables visual example retrieval (image-to-video / image-to-image) for hard-to-describe poses, formations, or stage lighting across independent sources.
- **Failure Criteria:** Held-out cross-source `P@5` fails to beat text-only `B1` or relies on same-source/same-performance leakage to score hits.

### `O06` — Video-reference search
- **Priority / Classification / Milestone / Cost:** `P1` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Spike `9bcc8c0f` & `78a34995:src/vip_embed_spike/model.py` (`embed_video` ordered frames) & `media.py` (PTS manifest) + VIP `92788977:src/gate0/temporal.py`.
- **Reusable Surfaces:** `vip_embed_spike.model.embed_video`, `experiments/eg2_research/provenance.py:TemporalCoordinate`, `experiments/eg2_research/provenance.py:validate_pts_manifest`.
- **Dependencies:** `O01`; `O05`; `O22`.
- **Expected Value:** Supports searching for similar dynamic phrases or opening formations by clip reference while preserving source-native integer PTS/timebase.
- **Failure Criteria:** Retrieved top-K collapses to static background/costume resemblance without distinguishing dynamic motion across distinct events, or relies on `seconds*FPS` arithmetic.

### `O07` — Agentic Visual RAG
- **Priority / Classification / Milestone / Cost:** `P1` | `DEFER` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/Agentic_RAG.ipynb` (uses ADK/Qdrant/Opik/Jina — rejected) + VIP `92788977:docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` §3 (`VIP-07 NOT_ACTIVATED`; `codex/vip07-*` unmerged).
- **Reusable Surfaces:** VIP independent MCP boundary design (`2026-12-01` spec §3), `src/gate0/egress.py:EgressGuard`, `experiments/eg2_research/baselines.py:expand_query_variants`.
- **Dependencies:** `O03`; `O04`; `O26`; VIP-07 shared core activation.
- **Expected Value:** Bounded iterative Codex/Claude MCP search-inspect-refine loop with strict tool budgets, prompt-injection guards, and local fallback.
- **Failure Criteria:** Multi-round agent loop exceeds budget without beating single-pass `O03+O04`, leaks raw paths/untrusted OCR commands, or introduces ADK/Qdrant/LangChain dependencies.

### `O08` — Controlled EG2 fine-tuning
- **Priority / Classification / Milestone / Cost:** `P1R` | `EXPERIMENT` | `M3` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/fine-tuning-multimodal-embeddinggemma-with-sentence-transformers.ipynb` + `FINE_TUNING_RESEARCH.md` + spike `78a34995:wp5-training-feasibility.md` (synthetic 32-vector projection only); `R3.1` docs `UNAVAILABLE_LOCALLY`.
- **Reusable Surfaces:** `experiments/eg2_research/ft0_package.py`, `experiments/eg2_research/eval_harness.py`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `persistent_local_index.model_space.SemanticSpace`.
- **Dependencies:** `O01`; `O22`; Owner `R3.1` docs reconciliation; Explicit `FT0` model/data/compute authorization.
- **Expected Value:** Tests whether genuine contrastive adaptation (`FT0` smoke -> `FT1` image triplets -> `FT2` video collator) beats non-training `B1` and frozen-vector `R0` on strict ballet concept holdout.
- **Failure Criteria:** Fails dry-run/single-batch gradient or checkpoint reload checks, strips audio without restoration plan, regresses broad-scene retrieval, or fails to outperform `B1`/`R0` on independent test groups.

### `O09` — Mixed multimodal query
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/multimodal-embeddinggemma-with-sentence-transformers.ipynb` interleaved `text+image` dict; `NOT_OBSERVED` in spike or VIP.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:rrf_fuse`, `experiments/eg2_research/provenance.py:SpaceBinding`.
- **Dependencies:** `O05`; `O04`; `O22`.
- **Expected Value:** Compares single interleaved `text+image` query embeddings against separate text and image arms fused via RRF for compound constraints (e.g., pose + ensemble).
- **Failure Criteria:** Interleaved vector ignores textual constraint (e.g., solo vs. ensemble) and underperforms separate image+text RRF fusion on held-out compound queries.

### `O10` — Multi-scale / phase/overlap
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `HIGH_ARCHIVE_SCALE`
- **Repo State Cross-Check:** Spike `78a34995:results-v1.md` WP2 (`24` parents, `216` embeddings: 16 vs 32 frames `0.86` overlap; offset-5s `0.78`; alternate phase `0.90`; unjudged) & `profiles.py` (`CONTEXT`/`ACTION`/`FINE`).
- **Reusable Surfaces:** `experiments/eg2_research/provenance.py:EG2Profile`, `experiments/eg2_research/provenance.py:DEFAULT_EG2_PROFILES`, `vip_embed_spike.ballet_mr.select_pts_grid`.
- **Dependencies:** `O01`; `O22`.
- **Expected Value:** Measures true human-labeled precision/recall vs. indexing storage/compute trade-off across `CONTEXT`/`ACTION`/`FINE` window lengths, strides, and phase offsets.
- **Failure Criteria:** Denser sampling/overlap yields negligible retrieval gain while multiplying storage/compute beyond 400h budget or causing max-score variance inflation.

### `O11` — Pose-derived ROI and group ROI
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Spike `78a34995:results-v1.md` WP2 (Factor C `BLOCKED` without frozen rectangles) & `wp4-capability.md` (MediaPipe Pose `60/60` studio vs `0/60` dark stage) + Cookbook `Image_Segmentation.ipynb`.
- **Reusable Surfaces:** `experiments/eg2_research/mediapipe_boundary.py:CropTransform`, `experiments/eg2_research/mediapipe_boundary.py:PoseObservation`, `experiments/eg2_research/provenance.py:TemporalCoordinate`.
- **Dependencies:** `O01`; `O10`; `O22`.
- **Expected Value:** Tests on identical PTS and blinded frozen rectangles whether dancer/group ROI crops improve small-subject stage retrieval without losing full-frame context.
- **Failure Criteria:** Pose detector fails on stage lighting (missed recall), identity swaps across dancers corrupt clips, or ROI crop underperforms full-frame on blinded test labels.

### `O12` — Variable detail/processor budget
- **Priority / Classification / Milestone / Cost:** `P2` | `ADAPT` | `M2` | `LOCAL_MPS`
- **Repo State Cross-Check:** Spike `78a34995:results-v1.md` WP2 (`140 -> 1,954` tokens vs `280 -> 4,258` tokens; mean cosine shift `-0.017802`, unjudged) & `model.py:processor_receipt` + Cookbook `image.ipynb`.
- **Reusable Surfaces:** `vip_embed_spike.model.processor_receipt`, `experiments/eg2_research/provenance.py:EG2Profile`, `experiments/eg2_research/provenance.py:ExperimentManifest`.
- **Dependencies:** `O01`.
- **Expected Value:** Audits actual processor retained frames and input token counts across `140`/`280`+ budgets so indexing cost and quality ablations measure real processor behavior.
- **Failure Criteria:** Processor silently drops frames or ignores token budget, or `280`-token doubling fails to improve human-labeled retrieval over `140` tokens.

### `O13` — Selected visual review
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** VIP `92788977:experiments/retrieval_quality/ai_panel_review.py` & `REVIEW_FIXTURE_PROTOCOL.md` (5 ChatGPT + 5 Gemini provisional consensus) + Cookbook `image.ipynb` / `video.ipynb`.
- **Reusable Surfaces:** `retrieval_quality.ai_panel_review`, `src/gate0/egress.py:EgressGuard`, `experiments/eg2_research/provenance.py:TemporalCoordinate`.
- **Dependencies:** `O03`; `O26`; Client multimodal capability & disclosure authorization.
- **Expected Value:** Enables authorized AI clients to inspect selected candidate contact sheets/ordered frames under explicit rubric, abstention, and egress bounds.
- **Failure Criteria:** Client lacks verified visual input, promotes AI consensus to gold labels, claims continuous motion from sparse frames, or triggers unauthorized media egress.

### `O14` — Temporal follow-up
- **Priority / Classification / Milestone / Cost:** `P2` | `REUSE` | `M3` | `LOW_CPU`
- **Repo State Cross-Check:** VIP `92788977:src/vip_fvs/temporal_handles.py` (`MeasuredClipWithHandles`, `TemporalHandleRefusal`) & `src/gate3/{pts,rational,temporal,refinement}.py` (deterministic PTS refinement; editing/export parked).
- **Reusable Surfaces:** `src/vip_fvs/temporal_handles.py`, `src/gate3/pts.py:PtsTable`, `src/gate3/rational.py:TimeBase`, `experiments/eg2_research/provenance.py:TemporalCoordinate`.
- **Dependencies:** `O01`; `O10`.
- **Expected Value:** Refines coarse `CONTEXT`/`ACTION` candidates into narrower source-native PTS windows for human inspection/playback without fabricating event cuts or activating Gate-3 export.
- **Failure Criteria:** Any float `seconds*FPS` calculation, duplicate-PTS boundary ambiguity not refused fail-closed, or unintended coupling to Gate-3 media rendering/export.

### `O15` — OCR/caption text sidecars
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `M4` | `HUMAN_ANNOTATION`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/capabilities/vision/image.ipynb` & `CAPABILITY_REPORT.md` §3.7 (versioned derived sidecar only; no source overwrite).
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:LexicalSidecarIndex`, `experiments/eg2_research/provenance.py:ExperimentManifest`.
- **Dependencies:** `O04`; `O13`; `O26`.
- **Expected Value:** Indexes stage signage, title cards, or authorized candidate captions into the FTS5 lexical sidecar as explicitly non-authoritative derived evidence.
- **Failure Criteria:** Derived text overwrites source metadata, enables prompt injection into agent context, exposes PII, or triggers unapproved full-archive remote captioning.

### `O16` — Audio-semantic search
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/multimodal-embeddinggemma-with-sentence-transformers.ipynb` (EG2 audio encoder) & `audio.ipynb`; absent from spike (video/text only) and stripped by FT demo `audio_config=None`.
- **Reusable Surfaces:** `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/contracts.py:SampleRecord`, `experiments/eg2_research/baselines.py:rrf_fuse`.
- **Dependencies:** `O01`; `O08` (must preserve audio encoder).
- **Expected Value:** Supports audio-event discovery (applause, spoken cue, orchestral entrance, silence) in a separate semantic space conditioned on observed audio stream presence.
- **Failure Criteria:** Audio encoder missing/stripped in checkpoint, no-audio streams silently coerced to match/mismatch, or audio retrieval fails to beat metadata/visual baseline on held-out audio queries.

### `O17` — Clustering, category suggestions
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/inference-embeddinggemma-with-sentence-transformers.ipynb` (clustering/classification task prompts); unimplemented in VIP/spike.
- **Reusable Surfaces:** `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/baselines.py:BALLET_ALIAS_TABLE`.
- **Dependencies:** `O01`; `O03`.
- **Expected Value:** Provides exploratory navigation and archive-overview facets (e.g., rehearsal vs. stage) without modifying source media or assigning gold movement labels.
- **Failure Criteria:** Clusters merely group costume/lighting/identity, or any workflow uses clusters to exclude/demote/delete sources or fabricate supervised labels.

### `O18` — MRL candidate generation
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `HIGH_ARCHIVE_SCALE`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/inference-embeddinggemma-with-sentence-transformers.ipynb` (Matryoshka `512/256/128` truncation) + VIP `92788977:persistent_local_index/search.py` (768-D float32 exact oracle).
- **Reusable Surfaces:** `persistent_local_index.model_space.SemanticSpace`, `persistent_local_index.search.exact_top_k_indexed`, `experiments/eg2_research/provenance.py:SpaceBinding`.
- **Dependencies:** `O01`; `O10`.
- **Expected Value:** Reduces candidate-generation memory (`~5.36 GiB` at 1.872M 768-D down by 1.5×–6×) via truncated/renormalized shortlist followed by exact 768-D rerank.
- **Failure Criteria:** Shortlist recall of the 768-D exact oracle drops below acceptable margin, zero-norm vectors appear after truncation, or reduced vectors mix with 768-D space.

### `O19` — Frozen-vector relevance reranker
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOW_CPU`
- **Repo State Cross-Check:** Spike `78a34995:wp5-training-feasibility.md` (1,538-param CPU linear projection) + `FINE_TUNING_RESEARCH.md` §2 Arm `R0`.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:FrozenVectorReranker`, `experiments/eg2_research/eval_harness.py`, `experiments/eg2_research/contracts.py:TripletRecord`.
- **Dependencies:** `O01`; `O02`; `O22`.
- **Expected Value:** Tests low-cost pairwise/linear reranking over frozen base embeddings + optional pose flags without re-embedding the 400-hour archive.
- **Failure Criteria:** Fails to improve held-out `P@5`/`nDCG@10` over `B1` alias+RRF baseline, overfits split artifacts, or requires re-embedding base archive vectors.

### `O20` — Local edge runtime
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `DEFER` | `LOCAL_MPS`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/EmbeddingGemma2_LiteRT_RAG.ipynb` (`litert-community/embeddinggemma-2-740m-litert-lm` + Qdrant Edge) vs. Spike `9bcc8c0f` HF MPS BF16 runtime.
- **Reusable Surfaces:** `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/eval_harness.py`.
- **Dependencies:** `O01`; Measured MPS latency/RAM gap.
- **Expected Value:** Potential lighter local runtime packaging if HF SentenceTransformers/MPS exhibits measured cold-load or memory bottlenecks.
- **Failure Criteria:** Lacks native video/audio encoder parity with HF EG2, breaks fine-tuned checkpoint conversion, or fails exact parity checks against HF 768-D oracle.

### `O21` — Cached previews, provenance and incremental generation
- **Priority / Classification / Milestone / Cost:** `P2` | `REUSE` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** VIP `92788977:src/vip_fvs/{local_preview,real_preview_receipt,real_preview_verifier,multi_source_lifecycle}.py` + `persistent_local_index/indexer.py` + `2026-12-01` spec §6 (Video Hub App UX reference).
- **Reusable Surfaces:** `src/vip_fvs/local_preview.py`, `src/vip_fvs/real_preview_receipt.py`, `experiments/persistent_local_index/indexer.py`, `experiments/eg2_research/provenance.py:ExperimentManifest`.
- **Dependencies:** `O01`.
- **Expected Value:** Prevents redundant video decoding and duplicate UI/cache implementation by reusing VIP's revision-bound preview and incremental scan architecture.
- **Failure Criteria:** Cache mutates source media, drops disconnected disk metadata as deleted, duplicates `vip_fvs` modules, or serves previews without source-revision/PTS binding.

### `O22` — Human feedback/relevance review
- **Priority / Classification / Milestone / Cost:** `P2` | `ADAPT` | `M2` | `HUMAN_ANNOTATION`
- **Repo State Cross-Check:** VIP `92788977:experiments/retrieval_quality/review_input.py` (pinned-SHA CSV adapter) & `src/gate0/labels.py` (blinding/rational time domain) + Spike `78a34995:concepts-v1.md`.
- **Reusable Surfaces:** `retrieval_quality.review_input.validate_review_csv`, `retrieval_quality.review_input.score_synthetic`, `src/gate0/labels.py`, `experiments/eg2_research/contracts.py:JudgmentRecord`.
- **Dependencies:** `O01`.
- **Expected Value:** Establishes blind, group-disjoint, rubric-bound human relevance judgments (`STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN`) required to unlock genuine M3 efficacy claims and `FT1`/`FT2`.
- **Failure Criteria:** Judgments leak across splits, coerce `UNJUDGED`/`UNKNOWN` to irrelevant (`0`), accept synthetic fixtures as human gold, or skip reviewer/rubric provenance.

### `O23` — Text-only model adaptation
- **Priority / Classification / Milestone / Cost:** `P3` | `DEFER` | `DEFER` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/fine-tuning-embeddinggemma-with-sentence-transformers.ipynb`; superseded in priority by `B1` aliases (`O02`) and multimodal `FT1` (`O08`).
- **Reusable Surfaces:** `experiments/eg2_research/ft0_package.py`, `experiments/eg2_research/eval_harness.py`.
- **Dependencies:** `O02`; `O08`.
- **Expected Value:** Backup option to align ballet domain query phrasing only if `B1` terminology/alias expansion + RRF fails to resolve query-term gaps.
- **Failure Criteria:** `B1` already matches terminology targets, or text-only contrastive tuning induces cross-modal text-to-video alignment drift.

### `O24` — Gemma 4 generative SFT/QLoRA
- **Priority / Classification / Milestone / Cost:** `P3` | `DEFER` | `DEFER` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/core/{huggingface_vision_finetune_qlora,huggingface_text_finetune_qlora}.ipynb`; explicitly rejected by Owner `2026-12-01` design & `CAPABILITY_REPORT.md` §1.
- **Reusable Surfaces:** Collator/label-masking reference patterns only (no code/model dependency).
- **Dependencies:** Explicit Owner scope override; Demonstrated capability failure in supported Codex/Claude clients.
- **Expected Value:** None under current architecture; Codex/Claude clients already provide superior reasoning without hosting/training a generative VLM.
- **Failure Criteria:** Rejected upfront by policy unless an evidenced client-reasoning gap motivates a separate Owner-approved ADR.

### `O25` — TPU trainer adaptation
- **Priority / Classification / Milestone / Cost:** `P3` | `DEFER` | `DEFER` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/core/distributed_tuning.ipynb`, `Data_Parallel_Inference_JAX_TPU_v5e8.ipynb`, `.archive/Gemma/[Gemma_2]Finetune_with_Torch_XLA.ipynb`; EG2 ST Trainer TPU support `NOT_OBSERVED`.
- **Reusable Surfaces:** `experiments/eg2_research/ft0_package.py:check_authorization_gate`.
- **Dependencies:** `O08` (GPU BF16 `FT0` verified first).
- **Expected Value:** Optional compute path only if L4/A100 BF16 GPU proves insufficient and EG2 `SentenceTransformerTrainer` + Torch/XLA passes a tiny dry-run gradient smoke.
- **Failure Criteria:** Unsupported XLA ops, dynamic-shape recompilation stalls, checkpoint incompatibility with MPS HF runtime, or higher CU cost than L4/A100 GPU.

### `O26` — Delegation/audit patterns
- **Priority / Classification / Milestone / Cost:** `P3` | `REUSE` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** VIP `92788977:src/gate0/{egress,policy,reviewer_envelope}.py` & `src/vip_fvs/{pilot_authorization,query_analysis_authorization}.py`; Cookbook `Gemma_4_HDP_Agentic_Security.ipynb` link-only (no HDP).
- **Reusable Surfaces:** `src/gate0/egress.py:EgressGuard`, `src/gate0/policy.py`, `src/vip_fvs/query_analysis_authorization.py`.
- **Dependencies:** `O03`.
- **Expected Value:** Reuses VIP's existing fail-closed policy/egress/authorization envelopes for M4 MCP tool boundaries without importing any HDP/ADK framework.
- **Failure Criteria:** Expired or missing scope passes tool boundary, raw paths leak in tool responses, or new external security framework is introduced.

### `O27` — ANN/vector services
- **Priority / Classification / Milestone / Cost:** `P3` | `DEFER` | `DEFER` | `HIGH_ARCHIVE_SCALE`
- **Repo State Cross-Check:** VIP `92788977:experiments/persistent_local_index/search.py` (`exact_top_k_indexed` measured `47.69 ms` median at `320k` rows in Attempt 4) vs. 400h `~1.872M` window projection.
- **Reusable Surfaces:** `persistent_local_index.search.exact_top_k_indexed`, `persistent_local_index.search.exact_top_k`.
- **Dependencies:** `O10`; `O18`; Measured 1M–1.872M latency benchmark.
- **Expected Value:** Avoids premature Qdrant/Chroma/FAISS infrastructure complexity until exact memmap search is empirically shown to exceed interactive latency budgets at 400h scale.
- **Failure Criteria:** Exact-search p95 remains interactive at `1.872M` rows (making ANN unnecessary), or candidate ANN violates exact-oracle recall or deterministic tie-break/provenance contracts.

### `O28` — Domain-specific training data expansion
- **Priority / Classification / Milestone / Cost:** `P3` | `DEFER` | `DEFER` | `HUMAN_ANNOTATION`
- **Repo State Cross-Check:** `FINE_TUNING_RESEARCH.md` §3 (strict rights/minors/consent rules) + VIP `92788977:src/gate0/split.py`; no cleared training media locally.
- **Reusable Surfaces:** `experiments/eg2_research/contracts.py:RightsRecord`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`.
- **Dependencies:** `O08` (`FT1`/`FT2` pilot outcomes); `O22`; Verified asset-level licensing & adult-only rights.
- **Expected Value:** Scales curated hard-negative mining and cleared public/commissioned adult demonstrator clips only if `FT1`/`FT2` pilot demonstrates genuine transfer value.
- **Failure Criteria:** Any inclusion of minors, uncleared web scrapes, unverified AI-generated ballet images, unreviewed archive media, or cross-split source-family leakage.
