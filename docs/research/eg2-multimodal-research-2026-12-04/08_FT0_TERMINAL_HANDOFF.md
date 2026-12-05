# FT0 Terminal Handoff & Closure Record

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research`  
**Frozen Base Commit:** `ca5f16d5f7908b162079cadce32299a8051d039c` (tree `68039037d1d685e2332aac6a0fefaed458667a0c`)  
**Terminal Status:** `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION`  
**Disposition:** **CLOSED (DO NOT REOPEN OR RERUN)**

> **Evidence & State Discipline:** Preserves the five canonical VIP evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`). `NOT_OBSERVED` is a state marker, never an evidence class or a negative result. Every hash, scalar count, gradient norm, L2 delta, tensor count, and timestamp below was verified directly against the committed repository history and the preserved JSON receipts under `outputs/eg2_research/`.

---

## 1. Frozen Workspace, Commit Lineage & Baseline Identity

### 1.1 Commit Lineage & Branch Isolation

| Surface / Commit | Identity | Timestamp (Committer) | Role & Preservation Status |
|---|---|---|---|
| **Canonical `main`** | `92788977033515770c58444592dbcc65fde31ae6` | `2026-12-03T19:28:50+03:00` | Base of research branch; **UNTOUCHED** |
| **M0/M1 Foundation** | `b680b0e3723d65ffb3eaafa6cc201c44686b487e` (`b680b0e3`) | `2026-12-05T02:23:08+03:00` | M0/M1 foundation, M2 synthetic prep, R3.1 reconciliation |
| **FT0 Readiness** | `15ea14e60fa99d289a69ec5591667e7fb4fd69ce` (`15ea14e6`) | `2026-12-05T02:29:41+03:00` | `ft0_local_runner.py` readiness harness & `06_FT0_LOCAL_EXECUTION_GRANT_PROPOSAL.md` |
| **FT0 Remediation** | `a068955deda07ca9a90ddf6d0153a9b23342edae` (`a068955d`) | `2026-12-05T02:41:03+03:00` | Remediated reload script, durable stage receipt ledger, scalar cap |
| **FT0 Closure Head** | `ca5f16d5f7908b162079cadce32299a8051d039c` (`ca5f16d5`) | `2026-12-05T02:46:44+03:00` | Deterministic checkpoint key resolution (`resolve_checkpoint_tensor_keys`) & `07_FT0_COMPOSITE_CLOSURE_REPORT.md` |

### 1.2 Reconciled R3.1 Text-Export Fingerprints

Recorded in `docs/research/eg2-multimodal-research-2026-12-04/05_R3_1_RECONCILIATION_AND_FT0_READINESS.md` (text exports; original-byte identity not claimed):

- `R3.1-finetuning-decision-package.md`: SHA-256 `b395cc30850cba502427d9ab6904456218137579123b3192bc38e02e43411828`
- `R3.1-FT0-authorization-checklist.md`: SHA-256 `6f6c3a57a0bc036ead8af475cd56802b87c0532b1ea34264a93e079aec546a5f`

### 1.3 Read-Only Baseline Model Identity (`google/embeddinggemma-2`)

Location: `<vip-eg2-spike-repo>/models/embeddinggemma-2` (HF local revision `f9972ac22e696a105c482202646979e33e4b5a1e`, `license: apache-2.0`). All 8 preflight SHA-256 digests match both execution receipts and post-closure read-only verification (`baseline_weights_sha256_unchanged = true`):

| File | Verified SHA-256 | Notes |
|---|---|---|
| `model.safetensors` | `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` | `1,488,915,288` bytes; verified unchanged pre-run, post-save, post-hoc, and at handoff |
| `config.json` | `b8f1e9931b57fbc054acdb445c41765d55b0074c58d145fa82839941ad1b5bb3` | `EmbeddingGemma2Model`, `bfloat16`, `vision_config` + `text_config` + `audio_config` |
| `config_sentence_transformers.json` | `031e56a498d33c349ab489a21885bcfe25b4fcba841149dc99e1e90d4a7c28f5` | `Retrieval-query` prompt template |
| `modules.json` | `3d02572a0455b832de67fb8e63a54981bc7e8b46e337c95e917bd8122a533bfd` | `Transformer -> 1_Pooling -> 2_Normalize` |
| `preprocessor_config.json` | `ea2ae257e901064abdd98dceb19f2b0da06af600bed15e0f99f5c85c37ee9d78` | Image/video preprocessing config |
| `processor_config.json` | `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c` | `EmbeddingGemma2Processor` |
| `sentence_bert_config.json` | `b1bcd9f2dce3ae863b359e87d0710b5dbc3314a59ecb4e2f97c7778fc8e4b228` | Pooling/sequence length config |
| `tokenizer_config.json` | `17bd5d6e9364ca49a534e1502076593317c298d4a663623091ed45388f004874` | Tokenizer config |

---

## 2. Preserved Historical Execution Records & Checkpoints (Untouched)

Both prior FT0 execution directories and their saved checkpoints under gitignored `outputs/eg2_research/` remain preserved unmodified on disk:

| Execution Record | Artifact Path (under `<vip-research-worktree>`) | Recorded File Timestamp | Status & Elapsed | Outcome & Preserved Artifacts |
|---|---|---|---|---|
| **Run 1 (`ft0_local_exec`)** | `outputs/eg2_research/ft0_local_exec/ft0_local_exec_receipt.json` | `2026-12-05T02:34:14+03:00` | `FT0_FAIL` (`12.552 s`, `device="mps"`, `real_model_executed=true`) | Failed with `CalledProcessError` (`returncode=1`) due to newline/syntax defect in the original inline `-c` `reload_script` and pre-remediation receipt overwrite. All 8 `preflight_hashes` matched; `isolated_checkpoint/model.safetensors` (`1,496,779,744` bytes) preserved untouched. |
| **Run 2 (`ft0_local_exec_requalification_01`)** | `outputs/eg2_research/ft0_local_exec_requalification_01/ft0_local_exec_receipt.json` | `2026-12-05T02:41:27+03:00` | `FT0_FAIL` at `fresh_process_reload` (`14.912 s`, `real_model_executed=true`) | Executed under `a068955d`. Stages `preflight`, `model_load_and_selection`, `training_step`, and `checkpoint_save` succeeded and persisted durably. Failed at `fresh_process_reload` (`RuntimeError: STOP_RELOAD_VERIFICATION_FAILED:raw_fp32=False,atol=True,mod=True`) because `n[2:]` stripped `0.` instead of `0.model.`, yielding empty `raw_hashes` despite `atol=True` and `mod=True`. Checkpoint (`1,528,983,425` bytes total; `model.safetensors` SHA-256 `8205b0c125569363edcd1970a75fcbd91b305e8fe3fb7d055e117ac37ab6efe2`) preserved untouched. |
| **Post-Hoc Verification (`requalification_01`)** | `outputs/eg2_research/ft0_local_exec_requalification_01/ft0_post_hoc_checkpoint_verification.json` | `2026-12-05T02:46:09+03:00` | `POST_HOC_VERIFICATION_PASS` | Read-only offline verification of the preserved Run 2 checkpoint (`ca5f16d5`) using `resolve_checkpoint_tensor_keys`. Verified raw FP32 checkpoint integrity (`4/4` trained tensors, `0/1,372` unselected keys altered), runtime `mps` BF16 non-zero deltas vs. baseline, finite changed embedding (`0.012992797419428825`), and full modality preservation. |

---

## 3. Composite Evidence Breakdown (`MEASURED`)

### 3.1 Training-Stage Receipt (`ft0_local_exec_requalification_01/ft0_local_exec_receipt.json`)

- **Fixture & Objective:** Deterministic synthetic image triplet (`seed=20261204`, `fixture_digest = a494bc09842ab46b91398d3e5f2c42808ac377a2e18274ef7947a5f57bf068e4`), `batch_size=1` with explicit negative image; `MultipleNegativesRankingLoss` `loss = 0.45093727111816406` (finite, strictly positive).
- **Trainable Parameter Subset (`selection_rule = last_4_float_vision_params_within_5000000_scalars`):** `4` tensors on `mps:0` promoted to `torch.float32`, totaling `3,932,160` scalars (`<= 5,000,000` cap):

| Runtime Parameter Name | Shape | Numel | Grad Norm | `l2_diff` | `max_abs_diff` | `pre_sha256` | `post_sha256` |
|---|---|---|---|---|---|---|---|
| `0.model.embed_vision.embedding_projection.weight` | `[512, 768]` | `393,216` | `2.174639940261841` | `0.012540868991325572` | `2.0056962966918945e-05` | `4185e5f9ffc61a720786bf6ccaf5c97f228b86a5e8765def39aa3ef44953a7fb` | `a59ee7ae6517d772afd4f2425c8fef5a0f6bb5ffd272095892439e4f251bf544` |
| `0.model.vision_tower.encoder.layers.15.mlp.down_proj.linear.weight` | `[768, 3072]` | `2,359,296` | `2.6766982078552246` | `0.030711977976027895` | `2.0056962966918945e-05` | `7ab19370b1ddbfe9576b17cf6a011ec3ad7841af7b9a80a4400db577f8cacbaf` | `02b55752f9df8e49eba33349c22f17639cb376294dfe060e21f1029fc0e6e913` |
| `0.model.vision_tower.encoder.layers.15.self_attn.o_proj.linear.weight` | `[768, 768]` | `589,824` | `1.5234711170196533` | `0.015357611110056332` | `2.008676528930664e-05` | `816ada9e710a3d3b872ca5c3450bc20c10a654e5a21076090e8f1438ada8d8ab` | `d6d790bc8f30cb1b4cf43d99f238100ccd42a7e739d01367414089cc9267cb71` |
| `0.model.vision_tower.encoder.layers.15.self_attn.v_proj.linear.weight` | `[768, 768]` | `589,824` | `1.4174283742904663` | `0.015358403671720646` | `2.014636993408203e-05` | `9138afdf34e37c081515cd66a264ba3d8c18f036a1772ea97409d71b90b63027` | `aebdae3d71209ac7d5e55072c98c67965f9600cf91bd63b25c4c93189d02863d` |

- **Frozen Parameter Controls:** `868` unselected runtime parameters (`740,439,328` scalars) verified bit-exact unchanged (`all_frozen_digest_pre == all_frozen_digest_post == f6a16f0b6dc83ee05078d51e25f6af3ab8ba4c30da02b79a3270889af9dac59a`, `all_frozen_unchanged = true`).
- **Fixed-Input Output & MPS Memory:** `fixed_input_l2_delta = 0.012992797419428825`; MPS memory (`bytes`): `after_load = 1,494,520,320` (driver `1,543,979,008`), `after_backward = 1,534,518,272`, `after_step = 1,568,269,312`, `after_release = 41,497,344`.
- **Saved Checkpoint:** `outputs/eg2_research/ft0_local_exec_requalification_01/isolated_checkpoint` (`1,528,983,425` bytes), `checkpoint_weights_sha256 = 8205b0c125569363edcd1970a75fcbd91b305e8fe3fb7d055e117ac37ab6efe2`, `baseline_weights_sha256_unchanged = true`.

### 3.2 Post-Hoc Read-Only Verification (`ft0_post_hoc_checkpoint_verification.json`)

- **Raw Checkpoint Integrity (`raw_checkpoint_integrity.passed = true`):**
  - `baseline_weights_sha256_unchanged = true`, `checkpoint_weights_sha256_matched = true`, `failures = []`.
  - `4/4` trained tensors resolved cleanly via `resolve_checkpoint_tensor_keys` (stripping `0.model.` to checkpoint-native keys), preserving exact `torch.float32` dtype, exact shapes, and exact `post_sha256` digests.
  - `unselected_changed_count = 0` across all `1,372` unselected tensors in `model.safetensors` compared tensor-by-tensor against baseline `model.safetensors`.
- **Runtime Reload Integrity (`device = "mps"`):**
  - `runtime_nonzero_vs_baseline = true` across all `4` reloaded tensors (`runtime_dtype = "torch.bfloat16"`):
    - `0.model.embed_vision.embedding_projection.weight`: `l2_diff_vs_baseline = 0.006788542017160661`
    - `0.model.vision_tower.encoder.layers.15.mlp.down_proj.linear.weight`: `l2_diff_vs_baseline = 0.02311810362210901`
    - `0.model.vision_tower.encoder.layers.15.self_attn.o_proj.linear.weight`: `l2_diff_vs_baseline = 0.008721785842574006`
    - `0.model.vision_tower.encoder.layers.15.self_attn.v_proj.linear.weight`: `l2_diff_vs_baseline = 0.008475346222020235`
  - `reloaded_emb_finite = true`; `reloaded_vs_baseline_emb_l2_delta = 0.012992797419428825` (matching `training_step.fixed_input_l2_delta` identically).
  - `modalities_preserved = true` (`vision_config`, `text_config`, `audio_config`, and `EmbeddingGemma2Processor` intact).

---

## 4. Explicit Scope Limitations & Closure Boundary

1. **Pre-Release Embedding Vector Persistence:** `pre_release_post_emb_vector_status = "NOT_PERSISTED_IN_TRAINING_JSON_ATOL_PASSED_IN_RUN"`. The Run 2 `ft0_local_exec_receipt.json` did not serialize the raw `post_emb` array before process exit, although `atol=True` (`roundtrip_max_abs_diff <= 1e-5`) passed inside Run 2's `fresh_process_reload` stage and post-hoc reload reproduced `reloaded_vs_baseline_emb_l2_delta = 0.012992797419428825` matching `training_step.fixed_input_l2_delta`.
2. **Mechanics-Only Scope:** FT0 establishes only 1-step (`batch_size=1`, `max_optimizer_steps=1`) contrastive image-triplet forward/backward/AdamW update/checkpoint-roundtrip mechanics on `LOCAL_MPS` using deterministic synthetic `224x224` RGB images and float32 master weights on `4` vision tensors.
3. **Claims Explicitly NOT Established:** FT0 does **not** establish:
   - Real ballet/dance retrieval efficacy (`B0`/`B1`/`R0`/`FT1` domain performance);
   - `FT1` dataset readiness, legal/rights clearance, or statistical power;
   - `FT2` video-collator or multi-frame temporal training feasibility;
   - Production readiness, canonical `src/vip_fvs/` integration, or Gate promotion.
4. **Terminal Closure Rule:** `M0`, `M1`, and `FT0` are terminally closed under `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION`. Do **not** reopen, rerun, or re-train `FT0`, and do **not** modify `05_*`, `06_*`, `07_*`, or any `outputs/eg2_research/ft0_*` artifacts. Subsequent work proceeds solely through Lane A (`FT1` dataset engineering & experimental proposal) and Lane B (bounded read-only `LOCAL_MPS` baseline inference feasibility) under separate scope grants.
