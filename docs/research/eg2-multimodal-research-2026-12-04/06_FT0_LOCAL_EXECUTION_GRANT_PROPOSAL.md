# FT0 Local Execution Grant Proposal (Decision-Ready)

**Date:** 2026-12-05  
**Branch:** `embeddinggemma2_multimodal_research`  
**Status:** `BLOCKED` (`explicit_execution_authorized=False`; zero real model execution performed)  
**Harness Module:** `experiments/eg2_research/ft0_local_runner.py`

---

## 1. Exact Model Snapshot & Processor Fingerprints (Metadata-Only)

- **Model ID:** `google/embeddinggemma-2` (`apache-2.0` per local `README.md`)
- **Local Snapshot Location:** `<vip-eg2-spike-repo>/models/embeddinggemma-2`
- **Local HF Revision:** `f9972ac22e696a105c482202646979e33e4b5a1e` (`LOCAL_SNAPSHOT_REVISION_PENDING_UPSTREAM_VERIFICATION` per `EG2-MP-SPIKE-D006.md`)
- **Verified SHA-256 Fingerprints:**
  - `model.safetensors`: `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` (`1,488,915,288` bytes, ~1.39 GiB)
  - `config.json`: `b8f1e9931b57fbc054acdb445c41765d55b0074c58d145fa82839941ad1b5bb3` (`EmbeddingGemma2Model`, `embedding_gemma2`, `dtype: bfloat16`, `vision_config` + `text_config` + `audio_config`)
  - `modules.json`: `3d02572a0455b832de67fb8e63a54981bc7e8b46e337c95e917bd8122a533bfd` (`Transformer -> 1_Pooling -> 2_Normalize`)
  - `config_sentence_transformers.json`: `031e56a498d33c349ab489a21885bcfe25b4fcba841149dc99e1e90d4a7c28f5` (`Retrieval-query`: `'task: search result | query: '`)
  - `processor_config.json`: `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c` (`EmbeddingGemma2Processor`)
  - `preprocessor_config.json`: `ea2ae257e901064abdd98dceb19f2b0da06af600bed15e0f99f5c85c37ee9d78`
  - `sentence_bert_config.json`: `b1bcd9f2dce3ae863b359e87d0710b5dbc3314a59ecb4e2f97c7778fc8e4b228`
  - `tokenizer_config.json`: `17bd5d6e9364ca49a534e1502076593317c298d4a663623091ed45388f004874`

---

## 2. Exact Existing Interpreter & Environment

- **Interpreter:** `<vip-eg2-spike-repo>/.venv/bin/python` (reusable **without modification or package installs**)
- **Observed Versions:** `Python 3.14.9`, `torch 2.15.0` (`mps_built=True`, `mps_available=True`), `transformers 5.24.1`, `sentence-transformers 6.3.0`, `numpy 2.5.5`, `pillow 13.0.0`, `pytest 9.2.0`, `safetensors 0.8.0`, `huggingface-hub 2.5.0`, `mediapipe 1.2.3`, `scipy 1.18.1`.
- **Missing from Spike `.venv`:** `accelerate`, `datasets`, `peft`, `timm` (`NOT_INSTALLED`).
- **Route Comparison:** `SentenceTransformerTrainer` requires `accelerate` + `datasets`; however, `SentenceTransformer` 6.3.0 + `MultipleNegativesRankingLoss` + `torch.optim.AdamW` + `model.save_pretrained(...)` is already installed and sufficient for FT0 with **zero installs and zero Colab migration**. (Colab L4 BF16 or installing `accelerate`/`datasets` is only needed if `SentenceTransformerTrainer` is required for FT1.)

---

## 3. Required Permissions

- Read-only filesystem access to `<vip-eg2-spike-repo>/models/embeddinggemma-2`
- Permission to execute `<vip-eg2-spike-repo>/.venv/bin/python` locally with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`
- Permission to write 1 isolated checkpoint + receipt under gitignored `outputs/eg2_research/ft0_local_exec/`
- Zero network egress, zero model downloads, zero package installs, zero protected media

---

## 4. Exact Synthetic Training Fixture & Digest

- **Generator:** `generate_synthetic_ft0_triplet_fixture(seed=20261204)` in `experiments/eg2_research/ft0_local_runner.py`
- **Fixture Digest:** `a494bc09842ab46b91398d3e5f2c42808ac377a2e18274ef7947a5f57bf068e4`
- **Batch Structure (`batch_size=1`):** 1 anchor text (`"ballet dancer horizontal warm bar synthetic visual reference"`), 1 positive `224x224x3` synthetic RGB image, 1 explicit negative `224x224x3` synthetic RGB image.
- **Nondegeneracy:** Verified against `MultipleNegativesRankingLoss.compute_loss_from_embeddings` (ST 6.3.0): `sim_matrix` shape `(1, 2)` yields finite strictly positive loss; `batch_size=1` without an explicit negative is rejected (`DEGENERATE_SINGLE_CANDIDATE_BATCH`).

---

## 5. Trainable Parameter Selection Rule, Device & Precision

- **Selection Rule:** `select_trainable_vision_and_frozen_controls(named_params, max_trainable_tensors=4)` enumerates `model.named_parameters()` at runtime (zero hardcoded layer names), selects the last `<= 4` floating-point vision/image parameters (excluding norms/embeddings), and selects up to 4 non-vision (`text`/`audio`) parameters as frozen controls.
- **Device & Precision:** `LOCAL_MPS` (`Apple M5 Pro`, 24 GiB unified memory). Base model loaded in `torch.bfloat16` (`fp16=False` strictly forbidden); the `<= 4` selected trainable vision tensors are promoted to `torch.float32` master weights so a single `lr=2e-5` step does not silently underflow BF16 ULP.
- **Note:** Local MPS backward-pass compatibility for `EmbeddingGemma2Model` is `NOT_OBSERVED` until this FT0 smoke executes.

---

## 6. Resource Ceilings, Commands, Custody & Stop Conditions

- **Resource Ceilings:** `max_optimizer_steps = 1`, `max_wall_clock_seconds = 900` (15 min), `max_checkpoint_count = 1`, `max_output_bytes = 8 GiB`, `max_cu_cap = 0.0` (zero Colab CU), `HF_HUB_OFFLINE=1`, stop on MPS OOM/memory pressure or workload interference, no automatic retries.
- **Checkpoint Destination & Retention:** Gitignored `outputs/eg2_research/ft0_local_exec/isolated_checkpoint/`; retained locally pending Owner review of `ft0_local_exec_receipt.json`.
- **Offline Smoke Command (Already Verified):**
  ```bash
  PYTHONPATH=src:experiments python3 -m eg2_research.cli ft0-local-harness-smoke --output-dir outputs/eg2_research/ft0_local_smoke
  ```
- **Gated FT0 Execution Command (Run ONLY after Owner grant):**
  ```bash
  HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src:experiments <vip-eg2-spike-repo>/.venv/bin/python -c "from pathlib import Path; from eg2_research.ft0_local_runner import run_local_ft0_experiment; ..."
  ```
- **Acceptance Predicates:** Finite loss -> finite nonzero gradient on `>= 1` intended vision param -> measurable parameter update (`l2_diff > 0`) -> frozen controls bit-exact unchanged -> fixed-input embedding delta `> 0` -> base `model.safetensors` SHA-256 unchanged -> fresh-process reload within `atol=1e-5`.
- **Stop Conditions:** Missing rights/auth, identity/digest mismatch, unexpected network/egress, nonfinite loss/grad, absent grad/update, BF16 underflow, frozen-control mutation, MPS OOM/memory pressure, cap breach, baseline mutation, or failed fresh-process reload.
