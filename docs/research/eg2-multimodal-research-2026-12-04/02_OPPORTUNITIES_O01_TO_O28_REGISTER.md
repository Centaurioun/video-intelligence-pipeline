# Integration Opportunities Register (`O01`–`O28`)

**Date:** 2026-12-05  
**Source Register:** `docs/research/embeddinggemma2-cookbook-2026-12-01/INTEGRATION_OPPORTUNITIES.md` (`39627b14abf983c1493770e7ac93e6dec83e6731`)  
**Machine-Readable Parity File:** `docs/research/eg2-multimodal-research-2026-12-04/opportunities_o01_o28.json` (`schema_version: 1`, `generated_date: "2026-12-05"`, 28 items in strict 1:1 parity)  
**Reconciliation Anchors:** VIP `main@92788977033515770c58444592dbcc65fde31ae6` | Research Base `ca5f16d5f7908b162079cadce32299a8051d039c` | Spike `main@9bcc8c0f44bcdfa275de185527859e2af73856ce` & `origin/main@78a34995af8521955924200ae314b7d474107b02`  
**Post-FT0 / Lane A & Lane B Evidence Anchors:** `08_FT0_TERMINAL_HANDOFF.md`, `09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md`, `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`, `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md`, `12_M2_LANE_B_FEASIBILITY_REPORT.md`, `13_INTEGRATION_CANDIDATES.md`, and `outputs/eg2_research/lane_b/lane_b_results.json`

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
- **Repo State Cross-Check:** Verified deterministic on `LOCAL_MPS` BF16 in Lane B (`0.0` video / `2.22e-16` image repeat cosine delta; `3.71e-5` BF16-vs-FP32 delta; baseline `model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` unchanged pre/post). Bound via `integration_candidates.py:EG2InferenceProfile` and `build_candidate_space_binding` alongside spike `model.py` & VIP `model_space.py`.
- **Reusable Surfaces:** `persistent_local_index.model_space.SemanticSpace`, `persistent_local_index.model_space.semantic_space_id`, `persistent_local_index.model_space.assert_same_space`, `vip_embed_spike.model.processor_receipt`, `vip_embed_spike.model.normalize_embedding`, `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/integration_candidates.py:EG2InferenceProfile`.
- **Dependencies:** VIP `persistent_local_index.model_space`; Spike `model.py` pure contract adaptation into `experiments/eg2_research/provenance.py` and `integration_candidates.py`.
- **Expected Value:** Guarantees deterministic model/processor/precision/prompt identity on `LOCAL_MPS` BF16 (`0.0` video / `2.22e-16` image repeat delta) and prevents silent mixing of incompatible 768-D vector spaces.
- **Failure Criteria:** Any mismatch in model revision, processor digest, prompt mapping, non-finite norm, FP16 usage, or baseline vs. adapted `space_id` fails closed without emitting mixed search scores.

### `O02` — Terminology/aliases + natural-language expansion
- **Priority / Classification / Milestone / Cost:** `P1` | `BUILD` | `M1` | `LOW_CPU`
- **Repo State Cross-Check:** Lane B measured `B0` bare FR/TR queries at `P@1=0.0` (`MRR=0.2107`) vs. `B1` at `P@1=0.75` (`MRR=0.8750`, `+0.6643` delta; `UNDERPOWERED_EXPLORATORY` on synthetic oracle metadata) with `AMBIGUOUS_TERM:arabesk->(arabesque vs arabesk music)`. Reconciled 32-concept ontology in `ballet_concept_ontology_v2.json` (`PENDING_BALLET_SME_REVIEW`) and bridged via `integration_candidates.py:CandidateRetrievalAdapter`.
- **Reusable Surfaces:** `spike@78a34995:docs/research/ballet/concepts-v1.md`, `spike@78a34995:docs/research/ballet/ballet-vocabulary-en-tr.csv`, `experiments/eg2_research/baselines.py:BALLET_ALIAS_TABLE`, `experiments/eg2_research/baselines.py:expand_query_variants`, `docs/research/eg2-multimodal-research-2026-12-04/ballet_concept_ontology_v2.json`, `experiments/eg2_research/integration_candidates.py:CandidateRetrievalAdapter`.
- **Dependencies:** `O01`; Ballet SME review of `ballet_concept_ontology_v2.json` (`PENDING_BALLET_SME_REVIEW`).
- **Expected Value:** Improves non-training recall on French canonical terms, Turkish phonetic typos (e.g., `atitud`, `piruet`, `pile`), and English visual descriptions (Lane B `+0.6643` MRR over bare `B0`) without broken multilingual mean vectors.
- **Failure Criteria:** Held-out real-archive `P@5` or `MRR` fails to improve over `B0` single-query baseline, SME ontology review rejects alias definitions, or ambiguous terms (e.g., `arabesk` music vs. `arabesque` pose) suppress non-ballet results.

### `O03` — Simple Visual RAG
- **Priority / Classification / Milestone / Cost:** `P1` | `ADAPT` | `M3` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/RAG_with_EmbeddingGemma.ipynb` + `CAPABILITY_REPORT.md` §3.2 grounded candidate contract vs. VIP `92788977:src/vip_fvs/retrieval_adapter.py` & `local_preview.py`; non-canonical `B1` delegation seam implemented in `experiments/eg2_research/integration_candidates.py:CandidateRetrievalAdapter.query_engine_text_b1`.
- **Reusable Surfaces:** `vip_fvs.retrieval_adapter.RetrievalResult`, `vip_fvs.semantic_index.PersistentLocalSemanticIndexEngine`, `src/gate1/contracts/types.py:EVIDENCE_CLASSES`, `experiments/eg2_research/integration_candidates.py:CandidateRetrievalAdapter`, Cookbook `RAG_with_EmbeddingGemma.ipynb` grounding pattern (minus Gemma 4).
- **Dependencies:** `O01`; `O02`; `O04`.
- **Expected Value:** Delivers source-attributed temporal candidates with inspected frame IDs, explicit unobserved conditions, and direct local search fallback using existing AI clients rather than a new Gemma 4 model.
- **Failure Criteria:** Responses emit ungrounded timestamps, omit unobserved flags, require Gemma 4 installation, or break direct local search when AI client is offline.

### `O04` — Dense+sparse RRF
- **Priority / Classification / Milestone / Cost:** `P1` | `ADAPT` | `M1` | `LOW_CPU`
- **Repo State Cross-Check:** Lane B measured FTS5 `unicode61` + `rrf_fuse(k=60)` on genuine EG2 vectors lifting MRR `+0.6643` (`0.2107 -> 0.8750`, `P@1` `0.0 -> 0.75`) over bare `B0`, with explicit caveat that lift relied on synthetic oracle metadata (`concept_id + description`). `integration_candidates.py:CandidateRetrievalAdapter` adds graceful dense-only fallback (`dense_only_no_lexical_metadata`) when archive metadata is absent.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:LexicalSidecarIndex`, `experiments/eg2_research/baselines.py:rrf_fuse`, `experiments/eg2_research/integration_candidates.py:CandidateRetrievalAdapter`, `persistent_local_index.search.exact_top_k_indexed`, Cookbook `Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb` FTS5+RRF pattern.
- **Dependencies:** `O01`; `O02`.
- **Expected Value:** Fuses dense semantic ranks with exact/diacritic-folded lexical sidecar hits via RRF `k=60` (Lane B `+0.6643` MRR with metadata present) without raw BM25-vs-cosine calibration bugs and falling back cleanly to dense-only when metadata is absent.
- **Failure Criteria:** FTS5 syntax errors on punctuation/operators, dropped dense-only candidates when metadata is absent, fake/canned fallbacks, or net degradation vs. dense `B0` on held-out real-archive queries.

### `O05` — Image-reference search
- **Priority / Classification / Milestone / Cost:** `P1` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Lane B measured image-to-video `MRR=1.0`, `P@1=1.0` (`UNDERPOWERED_EXPLORATORY`, `n_groups=5`) on synthetic pool, but exposed negative `silhouette_over_bg_margin=-0.011721` (same-background/different-pose `0.908787` > same-pose/different-background `0.897066`). `integration_candidates.py` exposes additive experimental `CandidateMultimodalQuery.from_image_reference` with `BACKGROUND_OVER_POSE_BIAS_WARNING` while keeping `vip_fvs.query_modality.QueryEnvelope` `DECLARED`/`NOT_AVAILABLE`.
- **Reusable Surfaces:** `vip_fvs.query_modality.QueryEnvelope`, `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `experiments/eg2_research/integration_candidates.py:CandidateMultimodalQuery`.
- **Dependencies:** `O01`; `O22`.
- **Expected Value:** Enables experimental visual example retrieval (image-to-video / image-to-image) for hard-to-describe poses or stage scenes while explicitly warning on background-over-pose bias pending M3 cross-source evaluation.
- **Failure Criteria:** Held-out cross-source `P@5` fails to beat text-only `B1`, background bias continues to override geometric pose silhouette across sources, or evaluation relies on same-source/same-performance leakage.

### `O06` — Video-reference search
- **Priority / Classification / Milestone / Cost:** `P1` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Lane B measured video-to-video `MRR=0.8333`, `P@1=0.6667` (`4/6` rank-1, `UNDERPOWERED_EXPLORATORY`, `n_groups=7`) reusing cached candidate vectors across CFR, VFR (`1/1000`), and NTSC (`1/30000`) `SOURCE_PTS` streams, with `2/6` misses on background/timebase/reversal shifts. `integration_candidates.py:CandidateMultimodalQuery.from_video_reference` enforces `SOURCE_PTS` `TemporalCoordinate` and rejects directional motion claims.
- **Reusable Surfaces:** `vip_embed_spike.model.embed_video`, `experiments/eg2_research/provenance.py:TemporalCoordinate`, `experiments/eg2_research/provenance.py:validate_pts_manifest`, `experiments/eg2_research/integration_candidates.py:CandidateMultimodalQuery`.
- **Dependencies:** `O01`; `O05`; `O22`.
- **Expected Value:** Supports experimental non-directional clip-reference retrieval across CFR/VFR/NTSC containers while preserving source-native integer PTS/timebase.
- **Failure Criteria:** Retrieved top-K collapses to static background/costume resemblance without distinguishing dynamic motion across distinct events, misses compound across cross-background queries, or relies on `seconds*FPS` arithmetic.

### `O07` — Agentic Visual RAG
- **Priority / Classification / Milestone / Cost:** `P1` | `DEFER` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/Agentic_RAG.ipynb` (uses ADK/Qdrant/Opik/Jina — rejected) + VIP `92788977:docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` §3 (`VIP-07 NOT_ACTIVATED`; `codex/vip07-*` unmerged).
- **Reusable Surfaces:** VIP independent MCP boundary design (`2026-12-01` spec §3), `src/gate0/egress.py:EgressGuard`, `experiments/eg2_research/baselines.py:expand_query_variants`.
- **Dependencies:** `O03`; `O04`; `O26`; VIP-07 shared core activation.
- **Expected Value:** Bounded iterative Codex/Claude MCP search-inspect-refine loop with strict tool budgets, prompt-injection guards, and local fallback.
- **Failure Criteria:** Multi-round agent loop exceeds budget without beating single-pass `O03+O04`, leaks raw paths/untrusted OCR commands, or introduces ADK/Qdrant/LangChain dependencies.

### `O08` — Controlled EG2 fine-tuning
- **Priority / Classification / Milestone / Cost:** `P1R` | `EXPERIMENT` | `M3` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** `FT0` closed terminally as `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION` (`08_FT0_TERMINAL_HANDOFF.md`; `4` vision tensors, `3,932,160` scalars, `868` frozen tensors unchanged). Concrete `FT1` dataset & experimental proposal complete in `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` (`PROPOSAL_ONLY_NOT_EXECUTED`; zero FT1 training run), gated on ballet SME review of `ballet_concept_ontology_v2.json`, `PredeclaredThresholds.owner_approved_ref`, Tier-2 group power (`test >= 25-30` groups), and cleared `commissioned_adult_demonstrator_corpus` `RightsRecord`.
- **Reusable Surfaces:** `experiments/eg2_research/ft0_package.py`, `experiments/eg2_research/ft0_local_runner.py`, `experiments/eg2_research/eval_harness.py`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `persistent_local_index.model_space.SemanticSpace`, `docs/research/eg2-multimodal-research-2026-12-04/11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md`.
- **Dependencies:** `O01`; `O22`; `O28` (`commissioned_adult_demonstrator_corpus` `RightsRecord`); SME approval of `ballet_concept_ontology_v2.json`; Owner ratification of `PredeclaredThresholds.owner_approved_ref` and FT1 compute/data grant.
- **Expected Value:** Tests whether genuine contrastive `FT1` static-pose adaptation (building on `FT0` composite pass) beats non-training `B1` (`>= +0.10` `P@5`) and frozen-vector `R0` (`>= +0.05` `P@5`) on powered group-disjoint test splits without broad-scene or video regression.
- **Failure Criteria:** Fails dataset rights/IAA/MNRL batch-uniqueness gates, strips audio without restoration plan, regresses broad-scene (`>0.05`) or video (`>0.03`) retrieval, or fails to outperform `B1` (`+0.10`) and `R0` (`+0.05`) on powered independent test groups.

### `O09` — Mixed multimodal query
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** NEGATIVE LANE B FINDING (`INCONCLUSIVE_ZERO_DELTA` / modality collapse): Single-vector interleaved `'{text} <|image|>'` matched `image_only` identically on `6/6` queries (`delta=0.0` across all strict & broad metrics; `cos(inter, img)` `0.8284-0.8912` > `cos(inter, txt)` `0.7623-0.8256`) and failed `o09_q1` dark-stage override. Unweighted `rrf_text_image` resolved `o09_q1` but degraded `o09_q4/q5` due to weak `text_only` (`MRR=0.4196`). `integration_candidates.py` rejects single-vector interleaving (`SingleVectorInterleavingRejectedError`) and routes `COMPOUND_TEXT_IMAGE` via `calibrated_late_fuse` with weak-text gating.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:rrf_fuse`, `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/integration_candidates.py:calibrated_late_fuse`, `experiments/eg2_research/integration_candidates.py:SingleVectorInterleavingRejectedError`.
- **Dependencies:** `O05`; `O04`; `O22`.
- **Expected Value:** Replaces collapsed single-vector interleaving with calibrated/weighted late fusion across separate text and image arms for M3 compound-constraint evaluation while gating weak text arms.
- **Failure Criteria:** Single-vector interleaved query remains collapsed to `image_only` (rejected fail-closed), or calibrated late fusion fails to outperform `image_only` and unweighted RRF on held-out human-labeled compound queries.

### `O10` — Multi-scale / phase/overlap
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `HIGH_ARCHIVE_SCALE`
- **Repo State Cross-Check:** NEGATIVE DIRECTIONAL FINDING IN LANE B: Order perturbation shifted cosine distance `7.70e-4` to `2.42e-3` (`> 3.71e-5` BF16-FP32 noise floor), yet `cos(fwd, rev)=0.9983-0.9992` and directional text-to-video scored `3/6` (50% chance; `static_control` beat `rise` by `+0.0337`). Processor retained `100%` of `8/16/32` frames (`986/1970/3938` tokens @ `140`). `integration_candidates.py` holds directional motion claims (`TemporalDirectionUnsupportedError`) while keeping non-directional multi-scale/phase evaluation gated on M3 human labels.
- **Reusable Surfaces:** `experiments/eg2_research/provenance.py:EG2Profile`, `experiments/eg2_research/provenance.py:DEFAULT_EG2_PROFILES`, `vip_embed_spike.ballet_mr.select_pts_grid`, `experiments/eg2_research/integration_candidates.py:TemporalDirectionUnsupportedError`.
- **Dependencies:** `O01`; `O22`.
- **Expected Value:** Measures true human-labeled precision/recall vs. indexing storage/compute trade-off across `CONTEXT`/`ACTION`/`FINE` window lengths, strides, and phase offsets while prohibiting unsupported temporal-direction claims.
- **Failure Criteria:** Zero-shot EG2 fails to discriminate directional motion beyond chance (confirmed in Lane B), denser sampling/overlap yields negligible M3 retrieval gain while exceeding 400h budgets, or max-score variance inflates false positives.

### `O11` — Pose-derived ROI and group ROI
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Spike `78a34995:results-v1.md` WP2 (Factor C `BLOCKED` without frozen rectangles) & `wp4-capability.md` (MediaPipe Pose `60/60` studio vs `0/60` dark stage) + Cookbook `Image_Segmentation.ipynb`. `O05` background bias (`-0.011721`) in Lane B increases motivation to test blinded dancer ROI crops in M3.
- **Reusable Surfaces:** `experiments/eg2_research/mediapipe_boundary.py:CropTransform`, `experiments/eg2_research/mediapipe_boundary.py:PoseObservation`, `experiments/eg2_research/provenance.py:TemporalCoordinate`.
- **Dependencies:** `O01`; `O10`; `O22`.
- **Expected Value:** Tests on identical PTS and blinded frozen rectangles whether dancer/group ROI crops mitigate background bias and improve small-subject stage retrieval without losing full-frame context.
- **Failure Criteria:** Pose detector fails on stage lighting (missed recall), identity swaps across dancers corrupt clips, or ROI crop underperforms full-frame on blinded test labels.

### `O12` — Variable detail/processor budget
- **Priority / Classification / Milestone / Cost:** `P2` | `ADAPT` | `M2` | `LOCAL_MPS`
- **Repo State Cross-Check:** Lane B measured `140` vs `280` soft tokens on 16 frames (`1,970 -> 4,130` actual tokens, `~2.39x` latency, `7.06 GiB` MPS driver) with `100%` frame retention under `do_sample_frames=False`; `add_timestamps=True` failed closed (`ValueError: no fps in video metadata`). `integration_candidates.py:EG2InferenceProfile` defaults `BF16` + `140` soft tokens, enforces `add_timestamps=False`, and gates `280`/`FP32` behind `experimental_opt_in=True`.
- **Reusable Surfaces:** `vip_embed_spike.model.processor_receipt`, `experiments/eg2_research/provenance.py:EG2Profile`, `experiments/eg2_research/provenance.py:ExperimentManifest`, `experiments/eg2_research/integration_candidates.py:EG2InferenceProfile`, `experiments/eg2_research/integration_candidates.py:validate_video_processor_options`.
- **Dependencies:** `O01`.
- **Expected Value:** Audits actual processor retained frames and input token counts across `140`/`280` budgets, locking `BF16` + `140` tokens + `add_timestamps=False` as the safe deterministic default while isolating `280`-token (`7.06 GiB`) opt-in profiles.
- **Failure Criteria:** Processor silently drops frames or ignores token budget, `add_timestamps=True` crashes or assumes CFR on VFR streams, or `280`-token doubling fails to improve human-labeled retrieval over `140` tokens.

### `O13` — Selected visual review
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** VIP `92788977:experiments/retrieval_quality/ai_panel_review.py` & `REVIEW_FIXTURE_PROTOCOL.md` (5 ChatGPT + 5 Gemini provisional consensus) + Cookbook `image.ipynb` / `video.ipynb`.
- **Reusable Surfaces:** `retrieval_quality.ai_panel_review`, `src/gate0/egress.py:EgressGuard`, `experiments/eg2_research/provenance.py:TemporalCoordinate`.
- **Dependencies:** `O03`; `O26`; Client multimodal capability & disclosure authorization.
- **Expected Value:** Enables authorized AI clients to inspect selected candidate contact sheets/ordered frames under explicit rubric, abstention, and egress bounds.
- **Failure Criteria:** Client lacks verified visual input, promotes AI consensus to gold labels, claims continuous motion from sparse frames, or triggers unauthorized media egress.

### `O14` — Temporal follow-up
- **Priority / Classification / Milestone / Cost:** `P2` | `REUSE` | `M3` | `LOW_CPU`
- **Repo State Cross-Check:** VIP `92788977:src/vip_fvs/temporal_handles.py` (`MeasuredClipWithHandles`, `TemporalHandleRefusal`) & `src/gate3/{pts,rational,temporal,refinement}.py`; validated across CFR, VFR (`1/1000`), and NTSC (`1/30000`) `SOURCE_PTS` streams in Lane B (`validate_pts_manifest` + `TemporalCoordinate`).
- **Reusable Surfaces:** `src/vip_fvs/temporal_handles.py`, `src/gate3/pts.py:PtsTable`, `src/gate3/rational.py:TimeBase`, `experiments/eg2_research/provenance.py:TemporalCoordinate`.
- **Dependencies:** `O01`; `O10`.
- **Expected Value:** Refines coarse `CONTEXT`/`ACTION` candidates into narrower source-native PTS windows for human inspection/playback without fabricating event cuts or activating Gate-3 export.
- **Failure Criteria:** Any float `seconds*FPS` calculation, duplicate-PTS boundary ambiguity not refused fail-closed, or unintended coupling to Gate-3 media rendering/export.

### `O15` — OCR/caption text sidecars
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `M4` | `HUMAN_ANNOTATION`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/capabilities/vision/image.ipynb` & `CAPABILITY_REPORT.md` §3.7 (versioned derived sidecar only; no source overwrite). Lane B `O02`/`O04` caveat confirms FTS5 lift depends on sidecar/metadata coverage when real archives lack labels.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:LexicalSidecarIndex`, `experiments/eg2_research/provenance.py:ExperimentManifest`.
- **Dependencies:** `O04`; `O13`; `O26`.
- **Expected Value:** Indexes stage signage, title cards, or authorized candidate captions into the FTS5 lexical sidecar as explicitly non-authoritative derived evidence.
- **Failure Criteria:** Derived text overwrites source metadata, enables prompt injection into agent context, exposes PII, or triggers unapproved full-archive remote captioning.

### `O16` — Audio-semantic search
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/multimodal-embeddinggemma-with-sentence-transformers.ipynb` (EG2 audio encoder) & `audio.ipynb`; absent from spike (video/text only) and stripped by FT demo `audio_config=None`. Verified `audio_config` preserved in baseline model and FT0/FT1 modality-retention gate (`08_FT0_TERMINAL_HANDOFF.md`, `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md`).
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
- **Repo State Cross-Check:** Spike `78a34995:wp5-training-feasibility.md` (1,538-param CPU linear projection) + `FINE_TUNING_RESEARCH.md` §2 Arm `R0` + `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §1.2, §3.2 (zero-reembed cost-justification comparator requiring `FT1 P@5 - R0 P@5 >= +0.05`).
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:FrozenVectorReranker`, `experiments/eg2_research/eval_harness.py`, `experiments/eg2_research/contracts.py:TripletRecord`.
- **Dependencies:** `O01`; `O02`; `O22`.
- **Expected Value:** Tests low-cost pairwise/linear reranking over frozen base embeddings + optional pose flags without re-embedding the 400-hour archive.
- **Failure Criteria:** Fails to improve held-out `P@5`/`nDCG@10` over `B1` alias+RRF baseline, overfits split artifacts, or requires re-embedding base archive vectors.

### `O20` — Local edge runtime
- **Priority / Classification / Milestone / Cost:** `P2` | `DEFER` | `DEFER` | `LOCAL_MPS`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/EmbeddingGemma2_LiteRT_RAG.ipynb` (`litert-community/embeddinggemma-2-740m-litert-lm` + Qdrant Edge) vs. Lane B measured HF MPS BF16 runtime (`~0.15s` image, `~1.15s` 16f video @ `140` tokens, `1.68 GiB` peak BF16 RSS).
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
- **Repo State Cross-Check:** Five-state rubric (`STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN`/`UNJUDGED` with `grade=None` preserved for `UNKNOWN`/`UNJUDGED`), blind dual-reviewer IAA (`Cohen's kappa >= 0.75`, `Krippendorff's alpha >= 0.75`), 6-axis leakage firewall (`validate_group_disjoint_splits`), and commissioned adult protocol specified in `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` & `ballet_concept_ontology_v2.json` (`PENDING_BALLET_SME_REVIEW`).
- **Reusable Surfaces:** `retrieval_quality.review_input.validate_review_csv`, `retrieval_quality.review_input.score_synthetic`, `src/gate0/labels.py`, `experiments/eg2_research/contracts.py:JudgmentRecord`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`.
- **Dependencies:** `O01`; SME signoff on `ballet_concept_ontology_v2.json`.
- **Expected Value:** Establishes blind, group-disjoint, rubric-bound human relevance judgments (`STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN` with `grade=None` preservation and `kappa`/`alpha >= 0.75` IAA) required to unlock genuine M3 efficacy claims and `FT1`/`FT2`.
- **Failure Criteria:** Judgments leak across any of the 6 split axes, coerce `UNJUDGED`/`UNKNOWN` to irrelevant (`0`), accept synthetic fixtures as human gold, fall below `kappa`/`alpha` `0.75` IAA, or skip reviewer/rubric provenance.

### `O23` — Text-only model adaptation
- **Priority / Classification / Milestone / Cost:** `P3` | `DEFER` | `DEFER` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/docs/embeddinggemma/fine-tuning-embeddinggemma-with-sentence-transformers.ipynb`; superseded in priority by `B1` aliases (`O02`, Lane B `+0.6643` MRR lift) and multimodal `FT1` (`O08`).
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
- **Repo State Cross-Check:** Lane A five-attribute audit (`09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md` & `dataset_suitability_register.json`; `41` entries across `5` categories) verified zero existing public datasets simultaneously satisfy cleared commercial ML training, adult-only consent (`minors_excluded`), derivative-weights clearance, and classical ballet specificity. `commissioned_adult_demonstrator_corpus` (`10_*` §7) is the sole `PRIMARY_FT1_CANDIDATE` (`NOT_OBSERVED` until commissioned); `ujannchor` and `imperial_dance` are restricted to non-commercial `EVAL_OR_BENCHMARK_ONLY`.
- **Reusable Surfaces:** `experiments/eg2_research/contracts.py:RightsRecord`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `docs/research/eg2-multimodal-research-2026-12-04/dataset_suitability_register.json`, `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`.
- **Dependencies:** `O08` (`FT1`/`FT2` pilot outcomes); `O22`; Commissioned `18+` demonstrator `RightsRecord` (`derived_artifact_cleared=True`, `retention_deletion_ref`).
- **Expected Value:** Scales commissioned adult (`18+`) demonstrator clips with verified GDPR/biometric/derivative-weights releases and Tier-2 group power (`>= 25-30` test groups) only under explicit Owner authorization.
- **Failure Criteria:** Any inclusion of minors, uncleared web/stock/YouTube scrapes, unverified AI-generated ballet images, unreviewed archive media, missing `retention_deletion_ref`/`derived_artifact_cleared`, or cross-split source-family leakage.
