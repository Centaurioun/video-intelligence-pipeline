# EG2 FT0 Composite Closure Report

**Date:** 2026-12-05  
**Branch:** `embeddinggemma2_multimodal_research`  
**Final Disposition:** `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION`

> **Scope Limitation:** FT0 is a model-training mechanics experiment only. It does **not** establish ballet retrieval improvement, video-training feasibility (`FT2`), `FT1` efficacy, production readiness, or Gate promotion.

---

## 1. Preserved Historical Executions (Untouched)

1. **Original Run (`outputs/eg2_research/ft0_local_exec/`):** `FT0_FAIL` (`elapsed_seconds=12.552`, `reload_script` syntax defect + receipt overwrite). Checkpoint and receipt preserved untouched.
2. **Second Run (`outputs/eg2_research/ft0_local_exec_requalification_01/`):** `FT0_FAIL` at `fresh_process_reload` (`elapsed_seconds=14.912`, `STOP_RELOAD_VERIFICATION_FAILED:raw_fp32=False,atol=True,mod=True`) under remediation commit `a068955deda07ca9a90ddf6d0153a9b23342edae`. Durable stage receipt (`ft0_local_exec_receipt.json`) and checkpoint (`checkpoint_weights_sha256 = 8205b0c125569363edcd1970a75fcbd91b305e8fe3fb7d055e117ac37ab6efe2`) preserved untouched.

---

## 2. Root Cause & Deterministic Key-Resolution Fix

- **Root Cause:** `SentenceTransformer` runtime parameter names for `EmbeddingGemma2Model` carry the `0.model.` wrapper prefix, whereas `model.save_pretrained()` writes checkpoint-native keys without `0.model.` into `model.safetensors`. The prior `n[2:]` slice left `model.`, causing `raw_hashes` to be empty `{}`.
- **Fix:** Added `resolve_checkpoint_tensor_keys` (explicit `allowed_prefixes=("0.model.", "0.auto_model.", "0.")`, failing closed on empty/missing/ambiguous/collision) and `verify_saved_tensor_expectations` (distinguishing `KEY_RESOLUTION_FAILED` from `TENSOR_INTEGRITY_MISMATCH`) in `experiments/eg2_research/ft0_local_runner.py`.

---

## 3. Composite Evidence Summary (Training Stage + Post-Hoc Read-Only Verification)

- **Training-Stage Evidence (`ft0_local_exec_requalification_01/ft0_local_exec_receipt.json`):**
  - `loss = 0.45093727111816406` (finite, nondegenerate `batch_size=1` MNRL with explicit negative).
  - All 4 vision-encoder tensors (`3,932,160` scalars `<= 5,000,000` cap) received finite nonzero gradients (`1.417`–`2.677`) and updated (`l2_diff` `0.01254`–`0.03071`).
  - All `868` unselected parameters (`740,439,328` scalars) remained unchanged (`all_frozen_unchanged = true`).
  - Baseline `model.safetensors` SHA-256 unchanged (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`).
- **Raw Checkpoint Integrity (`ft0_post_hoc_checkpoint_verification.json`):**
  - `4/4` trained tensors uniquely resolved, exact `torch.float32` dtype, exact shapes, and exact `post_sha256` match (`raw_checkpoint_integrity.passed = true`).
  - `0 / 1,372` unselected tensors changed vs. baseline.
- **Runtime Reload Integrity (`LOCAL_MPS`, Read-Only):**
  - `SentenceTransformer` loaded the checkpoint on `mps`; all 4 reloaded tensors (`torch.bfloat16`) retained nonzero L2 diffs vs. baseline (`runtime_nonzero_vs_baseline = true`).
  - Fixed-input positive image embedding is finite and differs from baseline (`reloaded_vs_baseline_emb_l2_delta = 0.012992797419428825`, matching `training_step` `fixed_input_l2_delta`); `atol=True` was observed during the requalification run's fresh-process reload.
  - `vision_config`, `text_config`, `audio_config`, and `EmbeddingGemma2Processor` preserved (`modalities_preserved = true`).
