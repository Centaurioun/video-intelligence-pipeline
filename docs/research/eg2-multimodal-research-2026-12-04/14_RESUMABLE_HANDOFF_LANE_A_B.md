# Resumable Handoff & Closure Ledger: VIP EG2 Research Continuation (Lane A & Lane B)

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research`  
**Frozen Parent Base:** `ca5f16d5f7908b162079cadce32299a8051d039c` (tree `68039037d1d685e2332aac6a0fefaed458667a0c`)  
**Integrity Mode:** `development` (strictly offline local MPS feasibility on deterministic synthetic assets + public-documentation dataset engineering; zero FT1/FT2 training, zero third-party media downloads, zero external network egress, zero push/publish/Gate promotion)  
**Continuation Status:** `LANE_A_AND_LANE_B_COMPLETE_PENDING_FINAL_GATE_COMMIT`

> **Evidence & Authority Discipline:** Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`); `NOT_OBSERVED` is an availability/status marker, never an evidence class or negative result. All Lane B quantitative claims carry `feasibility_only = true`, `synthetic_only = true`, `human_gold_accepted = false`, and `ballet_efficacy_claimed = false`. Committed research files contain zero hardcoded user-home path literals or private credentials.

---

## 1. Exact Workspace, Lineage & Baseline Identities

| Surface | Path / Repo | Branch | Verified Commit / Tree / Digest | Mutation Status |
|---|---|---|---|---|
| **VIP Research Worktree (Authoritative)** | `<vip-research-worktree>` | `embeddinggemma2_multimodal_research` | Frozen parent base `ca5f16d5f7908b162079cadce32299a8051d039c` (tree `68039037d1d685e2332aac6a0fefaed458667a0c`); scoped local HEAD `5c98b9a8f9922e3444e7605ce67d350da0337100` | Active isolated research lane (3 scoped local commits created; `14_RESUMABLE_HANDOFF_LANE_A_B.md` staged as 4th local commit, zero remote push) |
| **Research Commit Lineage** | `<vip-research-worktree>` | `embeddinggemma2_multimodal_research` | `92788977` -> `b680b0e3` -> `15ea14e6` -> `a068955d` -> `ca5f16d5` -> `26684bab269b3e9c816528fd2ac4a88ed426d1ed` -> `6fe9dbcc176fadf52539c02c2b26c5c40d7ef940` -> `5c98b9a8f9922e3444e7605ce67d350da0337100` | Preserved intact (local-only, zero push) |
| **Canonical `main` / `origin/main`** | `video-intelligence-pipeline` | `main` | `92788977033515770c58444592dbcc65fde31ae6` | **UNTOUCHED** |
| **Excluded Initial-CWD Worktree** | `<vip-ft1-excluded-worktree>` (`ft1_dataset_multimodal_inference`) | `ft1_dataset_multimodal_inference` | `92788977033515770c58444592dbcc65fde31ae6` | **UNTOUCHED** (zero edits, zero branch switches) |
| **Read-Only Reference Spike (`main`)** | `<vip-eg2-spike-repo>` | `main` | `9bcc8c0f44bcdfa275de185527859e2af73856ce` | **UNTOUCHED** (read-only) |
| **Read-Only Reference Spike (`origin/main`)** | `<vip-eg2-spike-repo>` | `origin/main` | `78a34995af8521955924200ae314b7d474107b02` | **UNTOUCHED** (read-only) |
| **Read-Only Spike `ballet-mr`** | `<vip-eg2-spike-repo>` | `research/ballet-multi-representation-20261129` | `e59399103324f8a7ef61faf26ad70eda6b86c348` | **UNTOUCHED** (read-only) |
| **Cookbook Pack Pinned** | `docs/research/embeddinggemma2-cookbook-2026-12-01/` | Pinned snapshot | `39627b14abf983c1493770e7ac93e6dec83e6731` | **UNTOUCHED** |
| **Baseline Model (`google/embeddinggemma-2`)** | `<vip-eg2-spike-repo>/models/embeddinggemma-2` | HF rev `f9972ac22e696a105c482202646979e33e4b5a1e` (`apache-2.0`) | `model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` | **UNTOUCHED** (verified bit-exact pre-FT0, post-FT0, pre-Lane B, and post-Lane B) |
| **Reconciled R3.1 Text Exports** | `docs/research/eg2-multimodal-research-2026-12-04/05_R3_1_RECONCILIATION_AND_FT0_READINESS.md` | Text exports | `R3.1-finetuning-decision-package.md`: `b395cc30850cba502427d9ab6904456218137579123b3192bc38e02e43411828`; `R3.1-FT0-authorization-checklist.md`: `6f6c3a57a0bc036ead8af475cd56802b87c0532b1ea34264a93e079aec546a5f` | Preserved intact |

---

## 2. Complete 10-Deliverable Inventory & Continuity Summary

*(Scoped local commits created on `embeddinggemma2_multimodal_research` from frozen base `ca5f16d5f7908b162079cadce32299a8051d039c`, zero remote push:
1. `26684bab269b3e9c816528fd2ac4a88ed426d1ed` — `docs(eg2): record FT0 terminal handoff and Lane A dataset/ontology/FT1 proposal` (Deliverables 1–4 + `test_lane_a_deliverables.py`)
2. `6fe9dbcc176fadf52539c02c2b26c5c40d7ef940` — `feat(eg2): bounded Lane B local MPS synthetic feasibility harness and report` (Deliverables 5–7 + `test_lane_b_offline_contracts.py`)
3. `5c98b9a8f9922e3444e7605ce67d350da0337100` — `feat(eg2): evidence-gated integration candidates, O01-O28 update, and challenger regressions` (Deliverables 8–9 + `test_integration_candidates.py` + `test_lane_ab_challenger.py`)
4. `14_RESUMABLE_HANDOFF_LANE_A_B.md` lands as the fourth scoped local commit on top of `5c98b9a8f9922e3444e7605ce67d350da0337100` with zero push to remote.)*

| Deliverable | Track / Wave | Primary Deliverable Paths | Summary & Verified Disposition |
|---|---|---|---|
| **Deliverable 1 — FT0 Terminal Handoff** | M-Cont (Wave 1) | `docs/research/eg2-multimodal-research-2026-12-04/08_FT0_TERMINAL_HANDOFF.md` | Formally closes FT0 as `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION`; preserves Run 1 (`12.552s`) & Run 2 (`14.912s`) `FT0_FAIL` receipts plus post-hoc verification (`4/4` trained tensors, `0/1,372` unselected altered, `868` frozen tensors bit-exact, `modalities_preserved=true`). |
| **Deliverable 2 — Dataset Discovery & Suitability Register** | M-LaneA-Reg (Wave 1) | `docs/research/eg2-multimodal-research-2026-12-04/09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md`, `docs/research/eg2-multimodal-research-2026-12-04/dataset_suitability_register.json` | Strictly offline public-doc audit of `41` candidate sources across `5` categories and `5` orthogonal attributes. Proves zero public datasets clear commercial ML + ballet + adult-only + derivative weights; identifies `commissioned_adult_demonstrator_corpus` as sole `PRIMARY_FT1_CANDIDATE` (`NOT_OBSERVED` until commissioned). |
| **Deliverable 3 — Ballet Ontology v2 & Label Strategy** | M-LaneA-Reg (Wave 1) | `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md`, `docs/research/eg2-multimodal-research-2026-12-04/ballet_concept_ontology_v2.json` | Reconciles `C01`–`C28`, `BALLET_ALIAS_TABLE` (`12` concepts), and `FINE_TUNING_RESEARCH.md` into `32` `ConceptSpec` entries (`PENDING_BALLET_SME_REVIEW`); enforces `6` FT1 static poses + `10` controls vs. `16` FT2 dynamic actions (`still_frame_sufficient=false`); specifies `O22` 5-state rubric, IAA (`kappa/alpha >= 0.75`), 6-axis split firewall, and `18+` adult protocol. |
| **Deliverable 4 — FT1 Dataset & Experimental Proposal** | M-LaneA-FT1 (Wave 2) | `docs/research/eg2-multimodal-research-2026-12-04/11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` | `PROPOSAL_ONLY_NOT_EXECUTED`. Specifies `B0`/`B1`/`R0`/`FT1` isolated spaces, mathematical cluster-bootstrap proof of why `6 × 30 = 180` is underpowered (`±25–40%` CI), Tier-2 `test >= 25–30` group target, `PredeclaredThresholds`, `validate_mnrl_batches`, `S1`–`S4b` ablations, modality-retention gate, and stop conditions. |
| **Deliverable 5 — Lane B Fixtures, Guard & Inference Runner** | M-LaneB-Code (Wave 1) | `experiments/eg2_research/lane_b_fixtures.py`, `experiments/eg2_research/eg2_local_inference.py`, `experiments/eg2_research/lane_b_runner.py`, `tests/eg2_research/test_lane_b_offline_contracts.py` | Deterministic generator (`22 <= 24` synthetic PNG + CFR/VFR/NTSC MP4/MOV assets), `LaneBResourceGuard` flushing `resource_ledger.json` before every `encode()`, stdlib+NumPy-only module imports, and fail-closed `HF_HUB_OFFLINE=1` / `LOCAL_MPS` / 8-file snapshot preflight. |
| **Deliverable 6 — Lane B Execution Receipts (Gitignored)** | M-LaneB-Report (Wave 2) | `outputs/eg2_research/lane_b/{preflight_receipt.json,resource_ledger.json,inference_receipts.jsonl,lane_b_results.json,fixtures/*}` | Real-model offline `LOCAL_MPS` execution receipts: `22` assets, `99` reserved inputs (`98` completed rows + `1` preserved `add_timestamps=True` error), `72.635506s` MPS, `222,827` bytes, `baseline_unchanged=true`. |
| **Deliverable 7 — Lane B Feasibility Report** | M-LaneB-Report (Wave 2) | `docs/research/eg2-multimodal-research-2026-12-04/12_M2_LANE_B_FEASIBILITY_REPORT.md` | Complete `MEASURED` analysis of repeatability (`BF16`/`FP32`), `O05`, `O06`, `O09`, `O10`/`O12`, and `O02`/`O04`, preserving every negative/inconclusive finding and method caveat. |
| **Deliverable 8 — Updated `O01`–`O28` Register & Parity JSON** | M-Close (Wave 4) | `docs/research/eg2-multimodal-research-2026-12-04/02_OPPORTUNITIES_O01_TO_O28_REGISTER.md`, `docs/research/eg2-multimodal-research-2026-12-04/opportunities_o01_o28.json` | Updated `O01`, `O02`, `O04`, `O05`, `O06`, `O08`, `O09`, `O10`, `O12`, `O22`, `O28` (and cross-linked siblings) with Lane A/B measured findings while keeping `schema_version: 1`, `generated_date: "2026-12-05"`, and strict 28/28 Markdown-JSON parity. |
| **Deliverable 9 — Reusable Integration Candidates** | M-Int (Wave 3) | `experiments/eg2_research/integration_candidates.py`, `tests/eg2_research/test_integration_candidates.py`, `docs/research/eg2-multimodal-research-2026-12-04/13_INTEGRATION_CANDIDATES.md` | Evidence-gated additive interfaces: accepts `EG2InferenceProfile` (`BF16`+`140`) and `CandidateRetrievalAdapter` (`B1` + dense-only fallback); accepts `O05`/`O06` as caveated experimental seams; rejects `O09` single-vector interleaving via `calibrated_late_fuse`; holds directional/timestamped claims (`TemporalDirectionUnsupportedError`). |
| **Deliverable 10 — Resumable Handoff & Six-Cycle Ledger** | M-Close (Wave 4) | `docs/research/eg2-multimodal-research-2026-12-04/14_RESUMABLE_HANDOFF_LANE_A_B.md`, `tests/eg2_research/test_lane_a_deliverables.py`, `tests/eg2_research/test_lane_ab_challenger.py` | Consolidates workspace/baseline provenance, 10-deliverable inventory, R4 Six-Cycle ledger, preserved negative findings, ceiling compliance proof, Gate 2 Cold-Start Review (`0 BLOCKING`, `0 MAJOR`), Gate 2 Challenger regressions (`test_lane_ab_challenger.py`, `9` tests), and remaining Owner gates. |

---

## 3. Six-Cycle Iterative Refinement Ledger (R4 Required)

Mirroring `04_HANDOFF_AND_PROGRESS.md` §4 across all four required continuation dimensions (**dataset suitability**, **experimental validity**, **modality comparisons**, and **integration recommendations**):

| Cycle | Primary Dimension | Adversarial Challenge / Defect Caught | Concrete Refinement & Enforced Safeguard |
|---|---|---|---|
| **Cycle 1 — Dataset Suitability & Five-Attribute Rights Separation** (`09_*`, `dataset_suitability_register.json`) | Dataset Suitability | Stock/open-media platforms (`Unsplash`, `Pexels`, `Pixabay`, `Openverse`) and cultural/CC collections (`Wikimedia Commons`, `Smithsonian CC0`, `Europeana`, `LoC`, `NYPL`, `Internet Archive`), plus academic datasets (`UJAnnChor`, `FineDance`, `AIST++`, `ImperialDance`, `AMASS`), frequently conflate public visibility or CC copyright waivers with commercial ML training clearance, adult-only verification, and derivative-weight rights. | Enforced five strictly orthogonal attributes across `41` audited sources: proved `0` public datasets clear commercial ML + ballet + `minors_excluded` + `derived_artifact_cleared`; quarantined `UJAnnChor`/`ImperialDance` to `EVAL_OR_BENCHMARK_ONLY` and `FineDance`/`AIST++`/`CMU MoCap`/`AMASS` to `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR`; designated `commissioned_adult_demonstrator_corpus` (`NOT_OBSERVED` until commissioned) as sole `PRIMARY_FT1_CANDIDATE`. |
| **Cycle 2 — Ontology Reconciliation, Turkish Ambiguity & Static-vs-Dynamic Boundaries** (`10_*`, `ballet_concept_ontology_v2.json`) | Dataset Suitability & Experimental Validity | Reconciling spike `concepts-v1.md` (`C01`–`C28`), `BALLET_ALIAS_TABLE` (`12` entries), and `FINE_TUNING_RESEARCH.md` (`6` static + `4` dynamic) exposed two structural traps: (1) labeling dynamic actions (`passe`, `releve`, `developpe`, `pirouette`, `saute`) from single still frames invites hallucinated motion labels; (2) Turkish `"arabesk"` collides with Turkish *arabesk* music, and `"pile"` collides with English *pile* / `"retire"` with English *retire*. | Built `ballet_concept_ontology_v2.json` (`32` `ConceptSpec` items, `PENDING_BALLET_SME_REVIEW`) splitting `6` FT1 static poses + `10` controls (`still_frame_sufficient=true`) from `16` FT2 dynamic actions (`still_frame_sufficient=false`, barred from single-still gold labels); paired `arabesk_music` as an explicit hard negative; specified `O22` 5-state rubric (`UNKNOWN` `grade=None`), IAA (`kappa/alpha >= 0.75`), 6-axis `validate_group_disjoint_splits`, and `18+` GDPR/EDPB 28/2024 protocol. |
| **Cycle 3 — FT1 Experimental Validity, Cluster Power & MNRL Batching** (`11_*`) | Experimental Validity | The illustrative `6 × 30 = 180` static image sketch (`~36` test images across `6–12` `group_id`s) yields cluster-adjusted 95% CIs of `±25% to ±40%`, masking the target `+0.10` `P@5` effect, while `MultipleNegativesRankingLoss` with `batch_size > 6` over `6` concepts creates silent in-batch false negatives, and Cookbook fine-tuning strips `audio_config=None`. | Proved why `180` images is Tier-1 plumbing only (`UNDERPOWERED_EXPLORATORY`); derived Tier-2 powered target (`test >= 25–30` independent `group_id`s, `~750–1,080` images); required `PredeclaredThresholds.owner_approved_ref`, `R0` zero-reembed comparator (`FT1 - R0 >= +0.05`), `validate_mnrl_batches` (`batch <= 6` or `batch_size=1` with hard negatives), `S1`–`S4b` ablations, and `audio_config` + `_streaming_frozen_digest` retention gates. |
| **Cycle 4 — Lane B Ceilings, Offline Isolation & Repeatability Noise Floor** (`preflight_receipt.json`, `resource_ledger.json`, `12_*`, `test_lane_ab_challenger.py`) | Experimental Validity | Real-model MPS inference risked silent Hub network egress, baseline weight mutation, exceeded input/time budgets, module-level heavy imports breaking system `python3` tests, or mistaking BF16 rounding noise for temporal order sensitivity. Gate 2 Challenger additionally probed `LaneBResourceGuard` concurrency/atomic flush races and corrupted/malformed `resource_ledger.json` fields (`NaN`/`Inf`/`bool`/negative values). | Kept module-level imports stdlib + NumPy only (`eg2_local_inference.py`, `lane_b_fixtures.py`, `lane_b_runner.py`); verified `HF_HUB_OFFLINE=1` + 8-file snapshot pre/post SHA-256 (`baseline_unchanged=true`); hardened `LaneBResourceGuard` with `RLock` + unique atomic temp file flush and fail-closed rejection of `NaN`/`Inf`/`bool`/negative persisted ledger fields (`allow_nan=False`) before each `encode()` (`99/200` inputs, `72.64s/1800s`); measured exact BF16 repeat noise (`0.0` video / `2.22e-16` image) and BF16-vs-FP32 delta (`3.71e-5`, noting `FP32` `5.43 GiB` RSS / `5.98x` latency). |
| **Cycle 5 — Cross-Modal & Temporal Modality Comparisons** (`12_*`, `lane_b_results.json`) | Modality Comparisons | Simply measuring aggregate `P@1`/`MRR` on small synthetic pools hides severe failure modes: `O05` `P@1=1.0` hid background-over-pose dominance; `O09` interleaved `"{text} <|image|>"` matched `image_only` on `6/6` queries (`delta=0.0`); `O10` frame shuffling moved vectors `7.70e-4..2.42e-3` above noise yet directional accuracy was `3/6` (50% chance); `add_timestamps=True` crashed; `B1` lift (`+0.6643` MRR) relied on synthetic oracle text metadata. | Surfaced and preserved every failure quantitatively: `O05` `silhouette_over_bg_margin = -0.011721`; `O06` `P@1 = 0.6667` (`2/6` cross-background/reversal misses); `O09` `INCONCLUSIVE_ZERO_DELTA` + `rrf_text_image` weak-text noise (`o09_q4/q5`); `O10` `cos(fwd, rev)=0.9983–0.9992` + `static_control > rise` (`+0.0337`); `O12` `280` tokens `~2.39x` slower (`7.06 GiB` driver) + `add_timestamps=True` `ValueError`; `O02`/`O04` oracle-metadata caveat. |
| **Cycle 6 — Evidence-Gated Integration Candidates & `O01`–`O28` Convergence** (`13_*`, `integration_candidates.py`, `02_*`, `opportunities_o01_o28.json`, `test_lane_ab_challenger.py`) | Integration Recommendations | Naive integration would have promoted `O09` single-vector interleaving, `add_timestamps=True`, `280`-token/FP32 defaults, or `EXECUTABLE` `QueryEnvelope` references into `src/vip_fvs/`, violating canonical isolation and Lane B negative evidence. Independent Gate 2 Cold-Start Review (`0 BLOCKING`, `0 MAJOR`) and Gate 2 Challenger (`test_lane_ab_challenger.py`, `9` tests) further probed shape-mismatch vectors, `bool` fusion scores, `top_k` precedence, and `compound_fusion_mode` bypasses. | Bounded `integration_candidates.py` strictly inside `experiments/eg2_research/` (`src/vip_fvs/*` untouched): accepted `EG2InferenceProfile` (`BF16`+`140`) & `CandidateRetrievalAdapter` (`B1` + `dense_only_no_lexical_metadata` fallback) with strict `vector.shape == (embedding_dim,)` check against `SpaceBinding`; gated `O05`/`O06` as `experimental_candidate=True` with `SOURCE_PTS` + `BACKGROUND_OVER_POSE_BIAS_WARNING`; rejected `O09` single-vector interleaving in favor of `calibrated_late_fuse` (explicit `bool` score rejection, `top_k` precedence, strict `compound_fusion_mode` guard, weak-text gating); held directional/timestamped claims via `TemporalDirectionUnsupportedError`; synced `02_*` & `opportunities_o01_o28.json` 28/28. |

---

## 4. Preserved Negative & Inconclusive Findings (Cumulative M0–M2)

Do **not** drop, smooth over, or re-interpret these findings in M3/FT1 planning:

### 4.1 Inherited M0/M1/FT0 Negative & Historical Findings (`04_*` §5 & `08_*`)
1. **MR01 Factor B (`280` vs `140` tokens):** Mean paired cosine shift `-0.017802`, `0.76` top-10 overlap, `2.27` mean rank shift (max `13`), unjudged (`spike@78a34995`).
2. **MR01 Factor C (Full Frame vs. ROI):** `BLOCKED` — no blinded ROI rectangles frozen before scoring (`spike@78a34995`).
3. **130-Video Pilot (`H02`/`H03`):** Theater-stage and city-square top results did not visually match requested settings; not evidence of collection-wide absence (`spike@9bcc8c0f`).
4. **Multilingual Mean-Vector Averaging:** Averaging FR/EN/TR query vectors did not consistently improve useful ranks (`2026-12-01` spec §2).
5. **MediaPipe Pose Landmarker Lite v1:** `0/60` detections on dark/distant stage vs. `60/60` on bright studio (`spike@78a34995`).
6. **MediaPipe Universal Embedder 440M:** Reversing 4 frames produced cosine `0.996997`; no native video API (`spike@78a34995`).
7. **WP5 Synthetic CPU Projection:** `32` vectors, `1,538` params — plumbing only, zero EG2 base gradients (`spike@78a34995`).
8. **Cookbook Fine-Tuning Demo:** Evaluates on the same `3` training artworks (`rank 2 -> 1`) and strips `audio_config=None`.
9. **SigLIP 2 Spike Arm:** `BLOCKED` — no compatible local checkpoint; superseded by EG2 preference.
10. **Historical FT0 Failures Preserved:** Run 1 (`ft0_local_exec`, `12.552s`, `FT0_FAIL`, `CalledProcessError` inline reload script defect) and Run 2 (`ft0_local_exec_requalification_01`, `14.912s`, `FT0_FAIL` at `fresh_process_reload` due to `n[2:]` key-prefix bug, resolved via read-only post-hoc verification `POST_HOC_VERIFICATION_PASS`).

### 4.2 New Lane A & Lane B Negative / Inconclusive Findings
11. **Zero Cleared Public Ballet Datasets (`09_*`):** Across `41` audited sources, zero existing public datasets simultaneously satisfy commercial ML training clearance, verified `18+` adult-only exclusion (`minors_excluded`), derivative-weight rights (`derived_artifact_cleared`), and classical ballet specificity.
12. **Single-Still Insufficiency for Dynamic Ballet (`10_*`):** `16` dynamic concepts (`passe`, `releve`, `developpe`, `pirouette`, `saute`, etc.) have `still_frame_sufficient = false` and **cannot** receive confirmed action labels from single frames. All `32` ontology v2 concepts remain `PENDING_BALLET_SME_REVIEW`.
13. **`6 × 30 = 180` FT1 Sketch Underpowered (`11_*`):** `~36` test images across `6–12` groups yield `±25% to ±40%` 95% CIs (`UNDERPOWERED_EXPLORATORY` whenever `n_groups < 10`), unable to resolve `+0.10` `P@5` gains.
14. **`O05` Background-Over-Pose Bias (`12_*` §5):** Image-to-video reached `MRR = 1.0` / `P@1 = 1.0` on the tiny synthetic pool (`n_groups = 5`), **but** `silhouette_over_bg_margin = -0.011721`: same-background / different-pose similarity (`0.908787`) beat same-pose / different-background similarity (`0.897066`).
15. **`O06` Cross-Background / Reversal Misses (`12_*` §6):** Video-to-video across CFR/VFR/NTSC dropped to `P@1 = 0.6667` (`4/6`), `MRR = 0.8333` (`2/6` misses on cross-background and motion-reversal shifts).
16. **`O09` Single-Vector Interleaved Collapse (`12_*` §7):** `"{text} <|image|>"` (`prompt_name=None`) produced **`0.0` delta vs. `image_only` across every strict and broad metric**, with `cos(interleaved, image)` (`0.8284–0.8912`) > `cos(interleaved, text)` (`0.7623–0.8256`) and `top1_interleaved == top1_image` on `6/6` queries (`INCONCLUSIVE_ZERO_DELTA`), failing scene override `o09_q1`. Unweighted `rrf_text_image` solved `o09_q1` but degraded `o09_q4` and `o09_q5` due to weak `text_only` (`MRR = 0.4196`).
17. **`O10` Temporal Direction At Chance (`12_*` §8.1–8.2):** Reversing/shuffling 16 frames shifted cosine distance by `7.70e-4` to `2.42e-3` (`20.8x–65.4x` above the `3.71e-5` BF16-FP32 noise floor), yet `cos(fwd, rev)` remained `0.9983–0.9992` and directional text-to-video scored **`3/6` (50% chance)** with `vid_static_control` outscoring `"figure rising upward..."` by `+0.033663`.
18. **`O12` `280`-Token Cost & `add_timestamps=True` Failure (`12_*` §8.3–8.4):** Doubling soft tokens (`140 -> 280` on 16 frames) increased tokens `1,970 -> 4,130` (`2.10x`), latency `~2.39x`, and MPS driver memory to `7.06 GiB` (unjudged retrieval accuracy); `FP32` spiked RSS to `5.43 GiB` and image latency `5.98x`. `add_timestamps=True` failed closed with `ValueError: Asked to build a prompt with frame timestamps, but no fps was provided in video metadata`.
19. **`O02`/`O04` Bare `B0` Failure & Oracle-Metadata Caveat (`12_*` §9):** Zero-shot `B0` scored `P@1 = 0.0` (`MRR = 0.2107`) on all 4 bare FR/TR queries; `B1`'s `+0.6643` MRR lift (`P@1 = 0.75`, `MRR = 0.8750`) leveraged synthetic oracle FTS5 strings (`concept_id + description`), which will not exist on raw unannotated archive media.

---

## 5. Lane B Ceiling Compliance & Non-Activation Proof

Verified directly from `outputs/eg2_research/lane_b/resource_ledger.json` and `outputs/eg2_research/lane_b/preflight_receipt.json`:

| Safety / Resource Dimension | Hard Predeclared Ceiling | Measured Actual | Compliance Status |
|---|---|---|---|
| **Synthetic Assets Created** | `<= 24` | `22` (`8` PNG images + `14` CFR/VFR/NTSC videos) | **PASS** (`2` asset margin) |
| **Model-Encoded Inputs (Ledger Reserved)** | `<= 200` | `99` (`98` completed rows in `inference_receipts.jsonl` + `1` reserved for fail-closed `add_timestamps=True` error probe) | **PASS** (`101` input margin) |
| **Cumulative Real-Model MPS Time** | `<= 1800.0 s` (`30 min`) | `72.635506 s` (`69.272690 s` inference + `3.362816 s` loads) | **PASS** (`4.0%` of cap) |
| **New Non-Model Artifact Footprint** | `<= 2 GiB` (`2,147,483,648` bytes) | `222,827` bytes (`~0.21 MiB`) | **PASS** (`0.01%` of cap) |
| **Optimizer Steps & Checkpoints** | `0` steps / `0` checkpoints | `optimizer_steps = 0`, `checkpoints_created = 0` | **PASS** (strictly non-training) |
| **Cloud Compute & Network Egress** | `0.0` Colab CU / `false` | `colab_cu = 0.0`, `network_egress = false`, `HF_HUB_OFFLINE = "1"`, `TRANSFORMERS_OFFLINE = "1"` | **PASS** |
| **Baseline Weights Integrity** | Unchanged SHA-256 | Pre & Post `model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, `baseline_unchanged = true` | **PASS** |
| **Third-Party Media & FT1 Non-Activation** | `0` downloads / `0` FT1 training | `0` third-party media downloaded; `0` FT1 runs (`11_*` = `PROPOSAL_ONLY_NOT_EXECUTED`) | **PASS** |

---

## 6. Exact Remaining Owner Gates & Resumable Verification Commands

### 6.1 Mandatory Owner Gates Before Any Future M3 / FT1 / Canonical Promotion
No automatic gate promotion, media commissioning, training run, or `src/vip_fvs/*` edit is authorized by this research continuation. Future progression requires explicit separate Owner signoff on:
1. **Ballet SME Ontology Signoff (`10_*` / `ballet_concept_ontology_v2.json`):** Transition `expert_validation_status` from `"PENDING_BALLET_SME_REVIEW"` to SME-approved, locking school-variant and Turkish disambiguation boundaries.
2. **Commissioned Adult (`18+`) Demonstrator Capture Grant (`09_*` / `10_*` §7):** Fund/execute adult-only (`minors_excluded=True`) capture under GDPR Art. 6/9 + EDPB Opinion 28/2024 agreements (`RightsRecord` with `derived_artifact_cleared=True`, `retention_deletion_ref`, and explicit `cloud_transfer_cleared` if off-host GPU is used), targeting Tier-2 power (`test >= 25–30` independent `group_id`s).
3. **`O22` Dual-Reviewer Blind Annotation & IAA Gate:** Complete blind human judgments (`STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN` preserving `grade=None`), hitting `Cohen's kappa >= 0.75` and `Krippendorff's alpha >= 0.75` per concept prior to label freeze.
4. **Owner Ratification of `PredeclaredThresholds.owner_approved_ref` & FT1 Compute Grant (`11_*` §3, §5):** Ratify exact `min_strict_p_at_5_gain` (`0.10`), `max_broad_p_at_5_regression` (`0.05`), `R0` margin (`+0.05`), compute lockfile (`LOCAL_MPS` vs. Colab L4/A100 `max_cu_cap`), and isolated checkpoint custody before running any `FT1` training.
5. **Maintainer Review for Canonical `src/vip_fvs/*` Extensions (`13_*` §3):** Separate Owner + maintainer review before promoting any `PROPOSED_VIP_FVS_EXTENSIONS` (e.g., `CandidateRetrievalAdapter` `B1` hook, `SourcePTSTemporalInterval`, `query_by_vector`, or `calibrated_late_fuse`) into canonical `src/vip_fvs/`.

### 6.2 Resumable Gate 1 Verification Commands (Inside `<vip-research-worktree>`)
```bash
# 1. Full offline EG2 research test suite (system python3, stdlib+NumPy-only imports)
PYTHONPATH=src:experiments python3 -m unittest discover -s tests/eg2_research -p 'test_*.py' -v

# 2. O01-O28 strict Markdown/JSON parity check
PYTHONPATH=src:experiments python3 -m unittest tests/eg2_research/test_m0_opportunities_schema.py -v

# 3. VIP retrieval quality & Gate-3 non-regression suite (out-of-tree pytest cache)
PYTHONPATH=.:src:experiments <vip-eg2-spike-repo>/.venv/bin/pytest tests/retrieval_quality tests/gate3 -q -o cache_dir=/tmp/vip_eg2_pytest_cache

# 4. Gate-1 schema & feature-worktree isolation checks (including expected final commit SHA)
python3 scripts/verify-gate1.py --schemas
bash scripts/verify-workspace.sh --feature-worktree --expected-head <final_commit_sha>
```
