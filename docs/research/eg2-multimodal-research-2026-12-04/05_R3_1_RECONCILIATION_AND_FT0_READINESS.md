# R3.1 Reconciliation, Consolidated FT0 Proposal & Prioritized M2 Frontier

**Date:** 2026-12-05  
**Branch:** `embeddinggemma2_multimodal_research` (base `92788977033515770c58444592dbcc65fde31ae6`)  
**Supplied Reference Documents (Text Exports — Original-Byte Identity Not Claimed):**
- `R3.1-finetuning-decision-package.md` — SHA-256 `b395cc30850cba502427d9ab6904456218137579123b3192bc38e02e43411828`
- `R3.1-FT0-authorization-checklist.md` — SHA-256 `6f6c3a57a0bc036ead8af475cd56802b87c0532b1ea34264a93e079aec546a5f`

> **Evidence & State Discipline:** Preserves the five canonical VIP evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`). `NOT_OBSERVED` is a state marker, never an evidence class or a negative result.

---

## 1. Requirement-Level R3.1 Reconciliation

| R3.1 Requirement | Source | Status | Reconciliation & Implementation Notes |
|---|---|---|---|
| **Baseline preservation & space isolation** (`B0` unchanged, separate `space_id`, no cross-space vector comparison) | Decision Pkg §Evidence | `ALREADY_SATISFIED` | Enforced in `provenance.py` (`SpaceBinding`, `assert_space_isolated`, `assert_query_candidate_compatible`). |
| **Six-stage progression** (`B0`, `B1`, `R0`, `FT0`, `FT1`, `FT2`) | Decision Pkg §Controls | `ALREADY_SATISFIED` | Defined in `baselines.py` (`BASELINE_COMPARISON_DESIGN`); `R0` clarified as learned frozen-vector reranker (not training-free, Checklist line 37). |
| **Opaque manifest & 6-axis group-disjoint splits** | Decision Pkg §Data contract | `ALREADY_SATISFIED` | Enforced in `contracts.py` (`_validate_opaque_id`, `validate_group_disjoint_splits`). |
| **Source-native PTS/timebase for video** | Decision Pkg §Data contract | `ALREADY_SATISFIED` | Enforced in `provenance.py` (`TemporalCoordinate` with integer PTS & rational `Fraction` timebase). |
| **Five-state relevance & `UNKNOWN`/`UNJUDGED` preservation** | Decision Pkg §Data contract | `ALREADY_SATISFIED` | Enforced in `contracts.py` (`RELEVANCE_STATES`) & `eval_harness.py` (rank-slot-preserving `P@K`/`MRR`, `recall=None` when unjudged). |
| **Derived-artifact & retention rights + uncertainty/adjudication fields** | Decision Pkg §Data contract | `IMPLEMENTATION_GAP` *(Resolved)* | Added `derived_artifact_cleared` & `retention_deletion_ref` to `RightsRecord` (enforced for non-synthetic `require_training_rights=True`) and `uncertainty`/`adjudication_ref` to `JudgmentRecord`. |
| **Six candidate static concepts (incl. `pointe / demi-pointe`)** | Decision Pkg §Rubric rules | `PARTIALLY_SATISFIED` *(Resolved)* | Added `pointe / demi-pointe` (`puant`, `yarım puant`) to `BALLET_ALIAS_TABLE` in `baselines.py`. |
| **Predeclared Owner efficacy thresholds & group-power gate** | Decision Pkg §Held-out eval | `IMPLEMENTATION_GAP` *(Resolved)* | Removed hardcoded `-0.05` / `> 0.0` promotion in `eval_harness.py`; added `PredeclaredThresholds` (`THRESHOLDS_NOT_PREDECLARED` and `UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION` fail-closed). |
| **FT0 one-step image-only smoke & numeric caps** (`max_optimizer_steps=1`, `max_examples`, `max_wall_clock_seconds`, `max_output_bytes`, `max_checkpoint_count`, `roundtrip_atol`) | Checklist §§Smallest grant, Required inputs | `IMPLEMENTATION_GAP` *(Resolved)* | Updated `FT0Config` & `check_authorization_gate` in `ft0_package.py`; `run_ft0_dry_run` now rejects non-image samples (`FT0_IMAGE_SMOKE_FORBIDS_NON_IMAGE_SAMPLE`). |
| **Frozen-parameter controls, baseline digest & post-step output checks** | Checklist §Pass predicates | `IMPLEMENTATION_GAP` *(Resolved)* | Added `frozen_controls_unchanged`, `baseline_preserved`, `post_step_output_finite`, `post_step_output_changed`, `roundtrip_within_atol` to `_run_numpy_contrastive_smoke` and `FT0AuthorizationPacket` gate. |
| **Actual EG2 weights/processor forward, gradients, update & roundtrip** | Checklist §Pass predicates | `REQUIRES_REAL_EXECUTION` | Blocked until Owner authorizes model/env/compute; synthetic NumPy smoke proves plumbing only. |
| **Owner rights, model revision, compute cap & custody signoff** | Checklist §Required inputs | `REQUIRES_OWNER_AUTHORIZATION` | Gate remains fail-closed `BLOCKED` in `cli.py ft0-dry-run` until Owner supplies signoff. |

---

## 2. Consolidated FT0 Execution Proposal & Authorization Request

### 2.1 Permitted Metadata-Only Local Inventory (`NOT_OBSERVED` where unopened)
- **Host hardware:** `Apple M5 Pro`, `arm64`, `25,769,803,776` bytes (~24 GiB unified memory).
- **Python runtimes:** `python3` (`3.14.9`, `numpy 2.5.4`), `python3.11` (`3.11.15`), `python3.12` (`3.12.13`), `python3.13` (`3.13.18`).
- **ML/Trainer packages (`torch`, `transformers`, `sentence-transformers`, `accelerate`, `peft`, `datasets`, `scipy`, `pillow`, `mediapipe`, `safetensors`, `huggingface-hub`, `timm`):** `NOT_INSTALLED` in active/system Pythons.
- **Local HF cache (metadata-only directory name):** `~/.cache/huggingface/hub/models--google--embeddinggemma-2` observed; exact weights revision, processor config, and checksum are `NOT_OBSERVED` (checkpoints/credentials not opened). *Smallest authorized check:* `huggingface-cli scan-cache` or read-only `sha256sum` on pinned snapshot files after Owner authorization.

### 2.2 Smallest Technically Valid FT0 Experiment
- **Model & Trainer:** `google/embeddinggemma-2` (pinned revision/checksum required), `SentenceTransformerTrainer`, `MultipleNegativesRankingLoss`, `prompts={"anchor": "Retrieval-query"}`, `bf16=True`, `fp16=False`, `push_to_hub=False`, `report_to="none"`.
- **Local Mac/MPS vs. Colab BF16 GPU:** Local MPS training feasibility is `NOT_OBSERVED` (`torch`/`sentence-transformers` not installed). Upstream EG2 contrastive reference targets BF16-capable NVIDIA L4/A100 GPU; Colab account entitlement, live BF16 support, and quota/CU rate are `NOT_OBSERVED`.
- **Trainable & Frozen Parameters:** Enumerate actual `named_parameters()` at runtime (no LoRA/adapter assumption). Trainable: declared image-encoder parameters (`image_encoder.*` / vision tower). Frozen controls: `text_encoder.*`, `audio_encoder.*` (or non-selected layers).
- **Minimal Batch & Update:** 2–4 synthetic or separately rights-cleared `modality="image"` triplets with distinct `concept_id`s (MNRL collision-free), `per_device_train_batch_size=1`, `max_optimizer_steps=1`, `num_train_epochs=1`.
- **Verification Predicates:** Finite loss -> finite nonzero gradient on `>= 1` intended image-encoder param -> 1 optimizer step changes intended param -> frozen controls unchanged -> fixed-input output finite & changed -> save to isolated dir -> fresh-process reload within `roundtrip_atol=1e-5` -> base checkpoint/digest unchanged.

### 2.3 Required Permissions, Resource Ceilings & Stop Conditions
- **Required Permissions:** (1) Model/processor revision & license verification, (2) pinned dependency lockfile & install grant, (3) rights-cleared or synthetic image batch, (4) compute/cloud-transfer grant (if Colab L4/A100), (5) isolated checkpoint custody & retention/deletion policy.
- **Proposed Numeric Caps:** `max_examples <= 8`, `per_device_train_batch_size = 1`, `max_optimizer_steps = 1`, `max_wall_clock_seconds = 600.0`, `max_output_bytes = 4 GiB`, `max_checkpoint_count = 1`, `roundtrip_atol = 1e-5`, `max_cu_cap = NOT_OBSERVED` (Owner must set).
- **Stop Conditions:** Missing rights/auth, unspecified cap, identity/digest mismatch, unexpected network/egress, split leakage, non-image sample in FT0, nonfinite loss/grad, absent intended gradient/update, frozen-control mutation, OOM/cap breach, baseline mutation, or failed fresh-process reload.

---

## 3. Prioritized M2 Execution Frontier

| Priority | Experiment Area | Readiness | Dependencies | Smallest Meaningful Experiment | Expected Cost | Required Authorization |
|---|---|---|---|---|---|---|
| **1** | **Query expansion & hybrid retrieval** (`O02`/`O04`/`B1`) | **Ready offline** (code + tests in `baselines.py`) | Held-out FR/EN/TR query set + human judgments (`O22`) | Compare `B0` vs `B1` (alias expansion + FTS5 + RRF, `k=60`) on frozen test split | Negligible CPU (`< 1s` on synthetic) | Human-labeled eval subset for real archive |
| **2** | **Frozen-vector reranking** (`O19`/`R0`) | **Ready offline** (`FrozenVectorReranker` in `baselines.py`) | Frozen `B0` vectors + reviewed train triplets | Fit pairwise linear reranker on train triplets; evaluate on held-out test split | Negligible CPU (`< 1s` on synthetic) | Rights-cleared train triplets + eval labels |
| **3** | **Temporal frame-order sensitivity** (`O14`) | **Synthetic-ready** (`synthetic_fixtures.py` CFR/VFR PTS) | Real EG2 video inference + ordered vs reversed frame clips | Score ordered vs reversed 4-frame clips on dynamic concepts (`sauté`, `pirouette`) | `NOT_OBSERVED` (local MPS inference) | Local EG2 inference + cleared video clips |
| **4** | **Image-to-video retrieval** (`O05`) | **Contract-ready** (`eval_harness.py` modality slices) | Real EG2 image + video embeddings in `B0` space | Retrieve `ACTION`/`FINE` video windows from cleared still-pose reference images | `NOT_OBSERVED` (local MPS inference) | Local EG2 inference + cleared stills/clips |
| **5** | **Video-to-video retrieval** (`O06`) | **Contract-ready** | Real EG2 video embeddings in `B0` space | Query-by-clip over `ACTION` windows with same-source exclusion | `NOT_OBSERVED` (local MPS inference) | Local EG2 inference + cleared video clips |
| **6** | **Mixed multimodal query comparison** (`O09`) | **Contract-ready** | Real EG2 embeddings + `rrf_fuse` | Compare text-only vs image+text RRF fusion vs multi-vector query | `NOT_OBSERVED` (local MPS inference) | Local EG2 inference + cleared queries |
| **7** | **MediaPipe ROI & geometry comparisons** (`O11`) | **Boundary-ready** (`mediapipe_boundary.py`) | `mediapipe` install + blinded frozen ROI rectangles | Compare full-frame vs pose-guided padded crop on identical PTS | `NOT_OBSERVED` (`mediapipe` `NOT_INSTALLED`) | Dependency install + cleared video frames |
