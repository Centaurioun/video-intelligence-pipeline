# Integration Opportunities Register (`O01`–`O28`)

**Date:** 2026-12-05 (Updated under M-Docs-Close Convergence)  
**Source Register:** `docs/research/embeddinggemma2-cookbook-2026-12-01/INTEGRATION_OPPORTUNITIES.md` (`39627b14abf983c1493770e7ac93e6dec83e6731`)  
**Machine-Readable Parity File:** `docs/research/eg2-multimodal-research-2026-12-04/opportunities_o01_o28.json` (`schema_version: 1`, `generated_date: "2026-12-05"`, 28 items in strict 1:1 parity)  
**Reconciliation Anchors:** VIP `main@92788977033515770c58444592dbcc65fde31ae6` | Research Base `ca5f16d5f7908b162079cadce32299a8051d039c` -> `57383808f3342af8406c20c04a3b5e942fe1798a` | Spike `main@9bcc8c0f44bcdfa275de185527859e2af73856ce` & `origin/main@78a34995af8521955924200ae314b7d474107b02`  
**Post-FT0 / Lane A–C Hardening & Pilot Anchors:** `08_FT0_TERMINAL_HANDOFF.md`, `09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md`, `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`, `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` (+ 2026-12-05 Amendment), `12_M2_LANE_B_FEASIBILITY_REPORT.md` (+ §11 Amendment), `13_INTEGRATION_CANDIDATES.md`, `14_RESUMABLE_HANDOFF_LANE_A_B.md`, `15_ARCHITECT_FINDINGS_AND_EVAL_HARDENING.md`, `16_LANE_C_MULTIMODAL_RECONCILIATION_AND_PROBES.md`, `17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md`, `18_CONSOLIDATED_OWNER_DECISION_AND_HANDOFF.md`, `pilot_package/*`, and `outputs/eg2_research/lane_b/lane_b_results.json`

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
- **Repo State Cross-Check:** Lane B measured `B0` bare FR/TR queries at `P@1=0.0` (`MRR=0.2107`) vs. `B1` at `P@1=0.75` (`MRR=0.8750`, `+0.6643` delta; `UNDERPOWERED_EXPLORATORY` on synthetic oracle metadata) with `AMBIGUOUS_TERM:arabesk->(arabesque vs arabesk music)`. Reconciled 32-concept ontology in `ballet_concept_ontology_v2.json` (`PENDING_BALLET_SME_REVIEW`), operationalized for SME signoff in `pilot_package/01_ballet_sme_concept_review_worksheet.md`, and bridged via `integration_candidates.py:CandidateRetrievalAdapter`.
- **Reusable Surfaces:** `spike@78a34995:docs/research/ballet/concepts-v1.md`, `spike@78a34995:docs/research/ballet/ballet-vocabulary-en-tr.csv`, `experiments/eg2_research/baselines.py:BALLET_ALIAS_TABLE`, `experiments/eg2_research/baselines.py:expand_query_variants`, `docs/research/eg2-multimodal-research-2026-12-04/ballet_concept_ontology_v2.json`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/01_ballet_sme_concept_review_worksheet.md`, `experiments/eg2_research/integration_candidates.py:CandidateRetrievalAdapter`.
- **Dependencies:** `O01`; Ballet SME review of `ballet_concept_ontology_v2.json` via `pilot_package/01_ballet_sme_concept_review_worksheet.md` (`PENDING_BALLET_SME_REVIEW`).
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
- **Repo State Cross-Check:** Lane B measured image-to-video `MRR=1.0`, `P@1=1.0` (`UNDERPOWERED_EXPLORATORY`, `n_groups=5`), but Lane C reconciliation (`12_*` §11.2, `16_*` §3.1) showed `silhouette_over_bg_margin=-0.011721` subtracted across two different query images (`img_arabesque_stage` vs `img_arabesque_studio`), with RGB hue and CFR/VFR container confounders (`img_arabesque_stage` `P@1=1.0`; `img_arabesque_studio` `NOT_OBSERVED`). **Probe P2 (`19_*` §3, `outputs/eg2_research/probes_p1_p2/p2_o05_o11_results.json`, `20 <= 32` inputs, `16.621515 s` MPS, `roi_manifest_sha256=46fa5e3d...` pre-frozen)** neutralized silhouette RGB (`[148,148,148]`) and CFR container (`1/30`): **negative finding** — background dominance persisted in `4/4` full-frame queries (`same_pose_diff_bg - diff_pose_same_bg = -0.032216` to `-0.058674`) and `4/4` padded-ROI queries (`-0.010999` to `-0.058185`), though `4/4` achieved `top1` on `same_pose_same_bg` (`color_neutralized_margin = +0.010571` to `+0.032747`); **nuanced positive finding** — pre-frozen padded ROI reduced background dominance in `4/4` queries (`+0.000489` to `+0.021217` margin gain) with `4/4` `top1` agreement; **container finding** — `CFR` (`1/30`) vs `VFR` (`1/1000`) on `identical_source_frames_sha256=true` yielded `cos=0.996885`/`0.993872` (up to `0.006874` score delta). `integration_candidates.py` provides `CandidateMultimodalQuery.from_image_reference` (`BACKGROUND_OVER_POSE_BIAS_WARNING`).
- **Reusable Surfaces:** `vip_fvs.query_modality.QueryEnvelope`, `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `experiments/eg2_research/integration_candidates.py:CandidateMultimodalQuery`, `experiments/eg2_research/integration_candidates.py:build_o05_matched_query_roi_probe_spec`, `experiments/eg2_research/probe_p1_p2_runner.py`, `docs/research/eg2-multimodal-research-2026-12-04/19_PROBES_P1_P2_RESULTS_AND_RECOMMENDATIONS.md`.
- **Dependencies:** `O01`; `O22` (Stage 1A/1B `O22` human-labeled adult imagery under container/timebase parity); `O08` / `R0` adaptation to overcome zero-shot background dominance.
- **Expected Value:** Enables experimental visual example retrieval (image-to-video / image-to-image) for hard-to-describe poses or stage scenes while pairing full-frame context with padded ROI (`SOURCE_PTS`), controlling container/timebase confounders, and testing `O22` cross-source generalization.
- **Failure Criteria:** Held-out cross-source `P@5` fails to beat text-only `B1`, background/container bias overrides pose similarity after `R0`/`FT1` on `O22` real images, or evaluation relies on same-source/same-performance leakage.

### `O06` — Video-reference search
- **Priority / Classification / Milestone / Cost:** `P1` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Lane B measured video-to-video `MRR=0.8333`, `P@1=0.6667` (`4/6` rank-1, `UNDERPOWERED_EXPLORATORY`) across CFR, VFR (`1/1000`), and NTSC (`1/30000`) `SOURCE_PTS` streams, **but Lane C audit (`12_*` §11.3, `16_*` §3.2) disclosed `2/6` same-source phase variants** (`q_vid_retire_phase1`, `q_vid_plie_phase1` sharing identical `source_revision_sha256` and static-pose pixels with targets), leaving **`2/4 = 50%` cross-source `P@1`**; `eval_harness.py` also remediated the `n_groups=7` candidate fan-out artifact. `integration_candidates.py` adds 6-axis fields on `CandidateRecord`, `exclude_same_source_candidates`, `assert_reference_query_source_disjoint` (`SAME_SOURCE_VARIANT_DETECTED`), and design-only **Probe P3** (`build_o06_source_disjoint_probe_spec`, `<= 32` inputs, `BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT`).
- **Reusable Surfaces:** `vip_embed_spike.model.embed_video`, `experiments/eg2_research/provenance.py:TemporalCoordinate`, `experiments/eg2_research/provenance.py:validate_pts_manifest`, `experiments/eg2_research/integration_candidates.py:CandidateMultimodalQuery`, `experiments/eg2_research/integration_candidates.py:exclude_same_source_candidates`, `experiments/eg2_research/integration_candidates.py:assert_reference_query_source_disjoint`, `experiments/eg2_research/integration_candidates.py:build_o06_source_disjoint_probe_spec`.
- **Dependencies:** `O01`; `O05`; `O22` (strictly `BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT` for Probe P3).
- **Expected Value:** Supports experimental non-directional clip-reference retrieval across CFR/VFR/NTSC containers while enforcing source-native integer PTS/timebase and 6-axis source-family disjointness.
- **Failure Criteria:** Retrieved top-K collapses to static background/costume resemblance without distinguishing dynamic motion across distinct events, same-source/same-`source_revision_sha256` leakage is not excluded fail-closed, or temporal claims rely on `seconds*FPS` arithmetic.

### `O07` — Agentic Visual RAG
- **Priority / Classification / Milestone / Cost:** `P1` | `DEFER` | `M4` | `LOW_CPU`
- **Repo State Cross-Check:** Cookbook `39627b14:notebooks/tutorials/Agentic_RAG.ipynb` (uses ADK/Qdrant/Opik/Jina — rejected) + VIP `92788977:docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` §3 (`VIP-07 NOT_ACTIVATED`; `codex/vip07-*` unmerged).
- **Reusable Surfaces:** VIP independent MCP boundary design (`2026-12-01` spec §3), `src/gate0/egress.py:EgressGuard`, `experiments/eg2_research/baselines.py:expand_query_variants`.
- **Dependencies:** `O03`; `O04`; `O26`; VIP-07 shared core activation.
- **Expected Value:** Bounded iterative Codex/Claude MCP search-inspect-refine loop with strict tool budgets, prompt-injection guards, and local fallback.
- **Failure Criteria:** Multi-round agent loop exceeds budget without beating single-pass `O03+O04`, leaks raw paths/untrusted OCR commands, or introduces ADK/Qdrant/LangChain dependencies.

### `O08` — Controlled EG2 fine-tuning
- **Priority / Classification / Milestone / Cost:** `P1R` | `EXPERIMENT` | `M3` | `COLAB_GPU_BF16`
- **Repo State Cross-Check:** `FT0` closed terminally as `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION` (`08_*`; `4` vision tensors, `3,932,160` scalars, `868` frozen tensors unchanged). Lane A evaluation & MNRL hardening (`15_*`, `11_*` Amendment) verified and fixed all 6 Architect findings in `eval_harness.py` & `ft0_package.py`: fail-closed 7-predicate `evaluate_ft1_predicate_matrix` (separating statistical estimands, `PowerAssumptionSpec` conditional power vs `>= 10` bootstrap floor and `25–30` one-sided vs `32–38` two-sided assumptions, exploratory results, and unratified numerical thresholds), strict 1:1 `query_group_ids` independence gating + 6-axis `CandidateClusterDiagnostics`, `paired_group_bootstrap_ci`, `R0` margin, critical slices (`setting_garment`, `non_ballet`), `test`-split `ConceptSpec.hard_negatives` resolution, `build_sample_concept_maps` multi-label `validate_mnrl_batches`, and `describe_mnrl_negative_pool` separating optimizer effective batch from `(per_device_train_batch_size - 1) + explicit_negatives`. Lane B operationalized Stage 1A (`12–15` eval-only groups) -> Stage 1B/Tier 1 (`44–48` groups) -> Conditional Tier 2 (`105–145` groups) in `17_*` + `pilot_package/*` (`PROPOSAL_ONLY_NOT_EXECUTED`; zero FT1 training run).
- **Reusable Surfaces:** `experiments/eg2_research/ft0_package.py` (`validate_mnrl_batches`, `build_sample_concept_maps`, `describe_mnrl_negative_pool`), `experiments/eg2_research/ft0_local_runner.py`, `experiments/eg2_research/eval_harness.py` (`evaluate_arm_rankings`, `compare_arms`, `evaluate_ft1_predicate_matrix`, `assess_statistical_power`, `paired_group_bootstrap_ci`), `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `persistent_local_index.model_space.SemanticSpace`, `docs/research/eg2-multimodal-research-2026-12-04/11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md`, `docs/research/eg2-multimodal-research-2026-12-04/15_ARCHITECT_FINDINGS_AND_EVAL_HARDENING.md`, `docs/research/eg2-multimodal-research-2026-12-04/17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md`.
- **Dependencies:** `O01`; `O22`; `O28` (`commissioned_adult_demonstrator_corpus` `RightsRecord`, Stage 1A -> Stage 1B -> Conditional Tier 2 gates `G1`–`G3`); SME approval of `ballet_concept_ontology_v2.json` via `pilot_package/01_*`; Owner ratification of `PredeclaredThresholds.owner_approved_ref`, `PowerAssumptionSpec`, and FT1 compute/data grant.
- **Expected Value:** Tests whether genuine contrastive `FT1` static-pose adaptation (building on `FT0` composite pass) beats non-training `B1` and frozen-vector `R0` across the hardened 7-predicate efficacy matrix (`evaluate_ft1_predicate_matrix`) on conditionally powered, 1:1 cluster-independent test splits without broad-scene, critical-slice, hard-negative, or video regression.
- **Failure Criteria:** Fails dataset rights/IAA/multi-label MNRL batch-compatibility gates, lacks verified 1:1 `query_group_ids` independence or `CONDITIONAL_POWER_ASSUMPTIONS_MET`, strips audio without restoration plan, regresses broad-scene/critical-slice/hard-negative/video guards, or fails to satisfy Owner-ratified `B1` and `R0` superiority predicates.

### `O09` — Mixed multimodal query
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** NEGATIVE LANE B + LANE C + PROBE P1 FINDING (`12_*` §11.1, `16_*` §1–2, `19_*` §2 & §4.1, `outputs/eg2_research/probes_p1_p2/p1_o09_results.json`): Lane B showed interleaved `"{text} <|image|>"` vectors differed from `image_only` (`cos=0.828407–0.891150`) with `delta=0.0` on discrete `P@1`/`MRR` and unmeasured token receipts (`NOT_OBSERVED`). **Probe P1 (`31 <= 36` inputs, `11.206478 s` MPS, `0.0` repeatability noise floor)** executed all 7 documented arms (`20` inputs) plus the auxiliary 8th `interleaved_prefix_retrieval_query` control (`4` inputs) with `prompt_name=None` verified unprefixed (`resolved_prompt_text=null`). **Layer 1 (Token Presence):** `14` distinct `input_ids_sha256` digests, positive text tokens verified, and measured `image_soft_token_count=256` on `224x224` frames (vs `280` config `vision_soft_tokens_per_image`). **Layer 2 (Embedding Sensitivity):** `delta_cos(descriptive - contradictory) = 0.048152–0.091278 > 0.0` noise floor. **Layer 3 (Retrieval Constraint Satisfaction — Negative Result):** All 4 interleaved arms (`0/8`) AND `0.5/0.5` `calibrated_late_fuse` (compensatory and conjunctive `min=0.0`, `0/4`) failed to flip `top1` under contradictory scene overrides, though interleaving narrowed the studio-to-stage deficit (`-0.053594 -> -0.001930` to `-0.004955`). Per scoped negative-result rule, this rejects only the tested interleaving/prompt/0.5-fusion configs on this synthetic probe, not entire `google/embeddinggemma-2` capability. `SingleVectorInterleavingRejectedError` and hardened `calibrated_late_fuse` remain enforced.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:rrf_fuse`, `experiments/eg2_research/provenance.py:SpaceBinding`, `experiments/eg2_research/integration_candidates.py:calibrated_late_fuse`, `experiments/eg2_research/integration_candidates.py:CalibratedFusionConfig`, `experiments/eg2_research/integration_candidates.py:SingleVectorInterleavingRejectedError`, `experiments/eg2_research/probe_p1_p2_runner.py`, `docs/research/eg2-multimodal-research-2026-12-04/19_PROBES_P1_P2_RESULTS_AND_RECOMMENDATIONS.md`.
- **Dependencies:** `O05`; `O04`; `O22`; `val`-split calibration of asymmetric/z-scored late fusion or query-dependent index gating before claiming compound-query gains.
- **Expected Value:** Prevents premature reliance on single-vector interleaving or uncalibrated `0.5/0.5` fusion for contradictory scene overrides while routing `COMPOUND_TEXT_IMAGE` through score-normalized/weighted late fusion, query-dependent gating, or separate visual+lexical indexes once `O22` judgments exist.
- **Failure Criteria:** Calibrated/asymmetric late fusion or separate-index gating fails to outperform `image_only` and unweighted RRF on held-out `O22` human-labeled compound queries, single-vector interleaving is enabled without override evidence, or unvalidated weights are represented as empirically calibrated.

### `O10` — Multi-scale / phase/overlap
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `HIGH_ARCHIVE_SCALE`
- **Repo State Cross-Check:** NEGATIVE DIRECTIONAL FINDING IN LANE B + MEDIAPIPE GEOMETRY SYNTHESIS (`16_*` §4.2): Order perturbation shifted cosine distance `7.70e-4` to `2.42e-3` (`> 3.71e-5` noise floor), yet `cos(fwd, rev)=0.9983–0.9992` and directional T2V scored `3/6` (50% chance; `static_control` beat `rise` by `+0.0337`). Processor retained `100%` of `8/16/32` frames (`986/1970/3938` tokens @ `140t`). Synthesized MediaPipe Universal Embedder `440M` (`0.996997` 4-frame reversal, no native video API) and `max()` extreme-value inflation across `10x` `FINE` (`1s/32f`) windows per `CONTEXT` (`10s/32f`) parent. `integration_candidates.py` holds directional motion claims (`TemporalDirectionUnsupportedError`), and design-only **Probe P3** (`build_o06_source_disjoint_probe_spec`) gates `CONTEXT`/`ACTION`/`FINE` per-profile parent dedup evaluation on `O22` human labels (`BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT`).
- **Reusable Surfaces:** `experiments/eg2_research/provenance.py:EG2Profile`, `experiments/eg2_research/provenance.py:DEFAULT_EG2_PROFILES`, `vip_embed_spike.ballet_mr.select_pts_grid`, `experiments/eg2_research/integration_candidates.py:TemporalDirectionUnsupportedError`, `experiments/eg2_research/integration_candidates.py:build_o06_source_disjoint_probe_spec`.
- **Dependencies:** `O01`; `O22`.
- **Expected Value:** Measures true human-labeled precision/recall vs. indexing storage/compute trade-off across `CONTEXT`/`ACTION`/`FINE` window lengths, strides, and phase offsets with per-profile parent deduplication while prohibiting unsupported temporal-direction claims and raw `max()` sub-window inflation.
- **Failure Criteria:** Zero-shot EG2 fails to discriminate directional motion beyond chance (confirmed in Lane B), denser sampling/overlap yields negligible M3 retrieval gain while exceeding 400h budgets, or `max()` variance across `FINE` sub-windows inflates false positives.

### `O11` — Pose-derived ROI and group ROI
- **Priority / Classification / Milestone / Cost:** `P2` | `EXPERIMENT` | `M3` | `LOCAL_MPS`
- **Repo State Cross-Check:** Spike `78a34995:results-v1.md` WP2 (Factor C `BLOCKED` without frozen rectangles) & `wp4-capability.md` (MediaPipe Pose Landmarker Lite v1 `60/60` bright studio vs `0/60` dark stage) + `16_*` §4.1 & §5.2 synthesis + **Probe P2 (`19_*` §3, `outputs/eg2_research/probes_p1_p2/p2_o05_o11_results.json`, `roi_manifest.json`)**. Pre-frozen blinded `CropTransform` (`padding_ratio=0.15`, `16` per-frame entries/video on identical `SOURCE_PTS`, `roi_manifest_sha256=46fa5e3d...` verified unchanged post-run) reduced background-over-pose dominance in `4/4` matched queries (`+0.000489` to `+0.021217` gain over full-frame) with `4/4` `top1` agreement (`1.0` `top2` overlap), while revealing aspect-ratio soft-token shifts (`256 -> 266` on `attitude_derriere` crops) and confirming background dominance persisted (`-0.010999` to `-0.058185`). **Explicit boundary preserved:** `mediapipe_detector_accuracy_tested=False` (`absence_claim_permitted=False`, `performer_identity_established=False`); `0/60` dark-stage detector failure remains unmitigated (`NOT_OBSERVED` on synthetic boxes).
- **Reusable Surfaces:** `experiments/eg2_research/mediapipe_boundary.py:CropTransform`, `experiments/eg2_research/mediapipe_boundary.py:PoseObservation`, `experiments/eg2_research/provenance.py:TemporalCoordinate`, `experiments/eg2_research/integration_candidates.py:build_o05_matched_query_roi_probe_spec`, `experiments/eg2_research/probe_p1_p2_fixtures.py`, `docs/research/eg2-multimodal-research-2026-12-04/19_PROBES_P1_P2_RESULTS_AND_RECOMMENDATIONS.md`.
- **Dependencies:** `O01`; `O10`; `O22` (real dark-stage MediaPipe recall audit before any detector-coupled ROI workflow).
- **Expected Value:** Pairs pre-frozen padded `CropTransform` (`padding_ratio >= 0.15`) on `SOURCE_PTS` with full-frame representation to reduce background bias (`4/4` in P2) without amputating floor/barre/partner cues or fabricating absence from zero dark-stage detections.
- **Failure Criteria:** Pose detector fails on stage lighting (missed recall treated as absence), identity swaps across dancers corrupt clips, unblinded rectangles bias Factor C scoring, or paired full-frame + ROI underperforms full-frame on `O22` real test labels.

### `O12` — Variable detail/processor budget
- **Priority / Classification / Milestone / Cost:** `P2` | `ADAPT` | `M2` | `LOCAL_MPS`
- **Repo State Cross-Check:** Lane B measured `140` vs `280` soft tokens on 16 frames (`1,970 -> 4,130` actual tokens, `~2.39x` latency, `7.06 GiB` MPS driver) with `100%` frame retention (`do_sample_frames=False`); `add_timestamps=True` failed closed (`ValueError: no fps in video metadata`). Synthesized with spike MR01 Factor B (`16_*` §4.2: `280` vs `140` tokens shifted mean cosine `-0.017802`, `0.76` top-10 overlap, `2.27` mean rank shift, max `13`, unjudged). **Probes P1/P2 (`19_*` §2.1 & §3, `outputs/eg2_research/probes_p1_p2/inference_receipts.jsonl`)** additionally measured actual processor token counts across `51` inputs: `1:1` `224x224` full-frame images emitted **`image_soft_token_count=256`** (`260` total tokens, below `280` config upper bound), while narrower `148x191` `attitude_derriere` ROI crops emitted **`266`** soft tokens (`270` total) and `16f` ROI videos shifted `1,970 -> 2,114/2,146` tokens, proving aspect-ratio-adaptive processor token counts; `prompt_name=None` also verified `resolved_prompt_text=null` (`5` text tokens vs `12` with `"Retrieval-query"`). `integration_candidates.py:EG2InferenceProfile` defaults `BF16` + `140` tokens, enforces `add_timestamps=False`, and gates `280`/`FP32` behind `experimental_opt_in=True`.
- **Reusable Surfaces:** `vip_embed_spike.model.processor_receipt`, `experiments/eg2_research/provenance.py:EG2Profile`, `experiments/eg2_research/provenance.py:ExperimentManifest`, `experiments/eg2_research/integration_candidates.py:EG2InferenceProfile`, `experiments/eg2_research/integration_candidates.py:validate_video_processor_options`, `experiments/eg2_research/eg2_local_inference.py` (`capture_processor_receipt`).
- **Dependencies:** `O01`.
- **Expected Value:** Audits actual processor retained frames, `input_ids_sha256`, and aspect-ratio-adaptive soft-token counts across `140`/`280` budgets, locking `BF16` + `140` tokens + `add_timestamps=False` as the safe deterministic default while isolating `280`-token (`7.06 GiB`) opt-in profiles pending judged accuracy gains.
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
- **Repo State Cross-Check:** Spike `78a34995:wp5-training-feasibility.md` (1,538-param CPU linear projection) + `FINE_TUNING_RESEARCH.md` §2 Arm `R0` + `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §1.2, §3.2 (zero-reembed cost-justification comparator). Hardened `eval_harness.evaluate_ft1_predicate_matrix` enforces `min_r0_p_at_5_margin` (`+0.05` proposed, unratified), and `17_*` Gate `G2` checks frozen `B1`/`R0` headroom on Stage-1A `test` (`12–15` groups) before funding `FT1` training shoots.
- **Reusable Surfaces:** `experiments/eg2_research/baselines.py:FrozenVectorReranker`, `experiments/eg2_research/eval_harness.py` (`evaluate_ft1_predicate_matrix`), `experiments/eg2_research/contracts.py:TripletRecord`, `docs/research/eg2-multimodal-research-2026-12-04/17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md`.
- **Dependencies:** `O01`; `O02`; `O22` (Stage-1A benchmark pilot).
- **Expected Value:** Tests low-cost pairwise/linear reranking over frozen base embeddings + optional pose flags without re-embedding the 400-hour archive, serving as both deployable zero-reembed baseline and `FT1` cost-justification gate.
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
- **Repo State Cross-Check:** Five-state rubric (`STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN`/`UNJUDGED` with `grade=None` preserved), blind dual-reviewer IAA (`Cohen's kappa >= 0.75`, `Krippendorff's alpha >= 0.75`), 6-axis leakage firewall (`validate_group_disjoint_splits`), and `ballet_concept_ontology_v2.json` (`PENDING_BALLET_SME_REVIEW`) operationalized in `17_*` + `pilot_package/{01,04,05}_*` for staged execution (Stage 1A `12–15` `test`-only groups via `required_splits=frozenset({"test"})` -> Stage 1B/Tier 1 `44–48` groups -> Conditional Tier 2 `105–145` groups). `eval_harness.py` (`15_*`) additionally enforces strict 1:1 `query_group_ids` independence gating and `test`-split `ConceptSpec.hard_negatives` resolution.
- **Reusable Surfaces:** `retrieval_quality.review_input.validate_review_csv`, `retrieval_quality.review_input.score_synthetic`, `src/gate0/labels.py`, `experiments/eg2_research/contracts.py:JudgmentRecord`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `experiments/eg2_research/eval_harness.py:evaluate_arm_rankings`, `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/01_ballet_sme_concept_review_worksheet.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/04_positive_and_hard_negative_matrix.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/05_annotation_and_adjudication_template.csv`.
- **Dependencies:** `O01`; SME signoff on `ballet_concept_ontology_v2.json` via `pilot_package/01_ballet_sme_concept_review_worksheet.md`; Owner authorization for Stage 1A benchmark capture/review (`12–15` adult groups).
- **Expected Value:** Establishes blind, 6-axis group-disjoint, rubric-bound human relevance judgments (`STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN` with `grade=None` preservation and `kappa`/`alpha >= 0.75` IAA) plus 1:1 cluster-independent evaluation units required to unlock `O05`/`O06`/`O09`/`O10` M3 efficacy claims and `FT1`/`FT2`.
- **Failure Criteria:** Judgments leak across any of the 6 split axes, coerce `UNJUDGED`/`UNKNOWN` to irrelevant (`0`), accept synthetic fixtures as human gold, fall below `kappa`/`alpha` `0.75` IAA, inflate bootstrap `n_groups` via 1:N fan-out, or skip reviewer/rubric provenance.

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
- **Repo State Cross-Check:** Lane A five-attribute audit (`09_*` & `dataset_suitability_register.json`; `41` entries) verified zero existing public datasets clear all requirements simultaneously. Lane B operational package (`17_*` + `pilot_package/*`) added asset-by-asset reconsideration across 4 separated dimensions (`Copyright`, `Performer Consent`, `Privacy/GDPR & 18+`, `Project Policy`) in `pilot_package/source_reconsideration_matrix.json` (`1` `PRIMARY_COMMISSIONED_PATH`: `commissioned_adult_demonstrator_corpus`; `10` `BILATERAL_OUTREACH_CANDIDATE` incl. `ujannchor` 18+ soloists, `aist_dance_db`/`aist_plusplus` non-ballet hard negatives, MoCap priors; `6` `ASSET_LEVEL_NON_IDENTIFIABLE_CONTROL_AUDIT` non-person `CC0`/`CC BY 4.0` controls avoiding `CC BY-SA`; `24` `CATEGORICALLY_DISQUALIFIED`), ready operational forms (`02_*`, `03_*`, `06_*`, `07_*`, `08_*` `ASSUMED_PLANNING_ESTIMATE`), and Go/No-Go gates (`G1`–`G3`) staging Stage 1A (`12–15` eval-only groups) -> Stage 1B/Tier 1 (`44–48` groups) -> Conditional Tier 2 (`105–145` groups). Note: real non-synthetic ingestion requires `derived_artifact_cleared=True` and `retention_deletion_ref` via Python `RightsRecord` construction or an explicit `cli._parse_rights` extension.
- **Reusable Surfaces:** `experiments/eg2_research/contracts.py:RightsRecord`, `experiments/eg2_research/contracts.py:validate_group_disjoint_splits`, `docs/research/eg2-multimodal-research-2026-12-04/dataset_suitability_register.json`, `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`, `docs/research/eg2-multimodal-research-2026-12-04/17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/02_performer_capture_checklist.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/03_pose_by_pose_shot_list.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/06_asset_rights_and_training_permission_checklist.csv`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/07_pilot_dataset_manifest_template.json`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/08_capture_and_annotation_workload_estimate.md`, `docs/research/eg2-multimodal-research-2026-12-04/pilot_package/source_reconsideration_matrix.json`.
- **Dependencies:** `O08` (`FT1`/`FT2` pilot outcomes); `O22`; Stage 1A/1B Go/No-Go gates (`G1`–`G3`); Commissioned `18+` demonstrator `RightsRecord` (`derived_artifact_cleared=True`, `retention_deletion_ref`, per-asset `06_*` clearance) and empirical power confirmation via `eval_harness.assess_statistical_power`.
- **Expected Value:** Scales commissioned adult (`18+`) demonstrator clips and cleared asset-level controls with verified GDPR/biometric/derivative-weights releases from Stage 1A (`12–15` eval-only groups) through Stage 1B (`44–48` groups) to Conditional Tier 2 (`105–145` groups) only as measurable Go/No-Go gates pass under explicit Owner authorization.
- **Failure Criteria:** Any inclusion of minors, uncleared web/stock/YouTube scrapes, `CC BY-SA` weight-copyleft ambiguity, unverified AI-generated ballet images, unreviewed archive media, missing `retention_deletion_ref`/`derived_artifact_cleared`, or cross-split source-family leakage.
