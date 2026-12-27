# `B12` Pre-Flight Readiness Checklist & Manifest Template

**Status:** `PREFLIGHT_TEMPLATE_ONLY — REAL_MODEL_HELD`  
**Execution Authority:** `REAL_MODEL_LOAD = NOT_AUTHORIZED` · `MPS_EXECUTION = NOT_AUTHORIZED` · `WEIGHTS_DOWNLOAD = NOT_AUTHORIZED` · `REAL_MEDIA = NOT_AUTHORIZED`  
**Companion Manifest:** `B12_PREFLIGHT_READINESS_TEMPLATE.json`  
**Preserved R09-B Baseline:** Model-free preparation closed (`72 passed`, `R09-B-TASK-CLOSURE.md`). `src/vip_fvs/eg2_model_loader.py` and `src/vip_fvs/eg2_runtime.py` remain **READ-ONLY**.

---

## 1. Purpose & Zero-Discovery Contract Binding

This template binds every contract field required by `eg2_model_loader.py`, `eg2_runtime.py`, `eg2_candidate_identity.py`, `eg2_qualification.py`, `local_semantic.py`, `pilot_trust_config.py`, `personal_model_guardian.py`, and `config/runtime/eg2-mps-py313-darwin-arm64-v2.json` so that **zero code discovery** is required if/when Owner authorizes bounded `B12` execution.

Nothing in this template authorizes downloading weights, reading `~/VIP-Workspace`, loading `SentenceTransformer`, or invoking MPS.

---

## 2. Exact Pinned Model & Artifact Fields (`eg2_model_loader.py`, `local_semantic.py`, `config/runtime/`)

| Contract Field | Source Anchor | Exact Value / Validation Rule |
|---|---|---|
| `model_id` | `local_semantic.RealEG2Profile`, `eg2-mps-py313-darwin-arm64-v2.json` | `"google/embeddinggemma-2"` |
| `model_revision` | `eg2_model_loader.PINNED_EG2_MODEL_REVISION` | `"f9972ac22e696a105c482202646979e33e4b5a1e"` |
| `weights_sha256` | `eg2_model_loader.EG2_REQUIRED_ARTIFACTS["model.safetensors"]` | `"197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79"` |
| `processor_digest` | `eg2_model_loader.EG2_REQUIRED_ARTIFACTS["processor_config.json"]` | `"168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c"` |
| `model_inventory_sha256` | `eg2_candidate_identity._PINNED_MODEL`, `eg2-mps-py313-darwin-arm64-v2.json` | `"2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50"` (over all 12 files in `EG2_REQUIRED_ARTIFACTS`) |
| `representation_version` | `eg2_model_loader.load_controlled_local_eg2_runtime` | `"direct-modality-v2"` |
| `effective_modality_config_sha256` | `DirectModalityEG2Identity` / `sentence_bert_config.json` | SHA-256 of canonical JSON of `modality_config` excluding `"message"`; `module.modality_config` verified non-mutated |
| `tokenizer_inventory_sha256` | `DirectModalityEG2Identity` / `eg2_model_loader.py` | Sorted SHA-256 inventory over `{tokenizer.json, tokenizer_config.json, special_tokens_map.json, spiece.model, tokenizer.model, added_tokens.json}` |
| `prompt_name` / `prompt_text` | `DirectModalityEG2Identity` / `config_sentence_transformers.json` | `"Retrieval-query"` / exact non-empty prompt text (`document_prompt_name = None`) |
| `point_profile_id` / `video_profile_id` | `_build_direct_modality_eg2_profiles` | `"vip07-real-eg2-point-direct-modality-v2"` & `"vip07-real-eg2-video-direct-modality-v2"` |
| `dimension` / `dtype` / `normalization` | `RealEG2Profile` | `768` / `"<f4"` / `"l2"` (`normalization_tolerance = 1e-6`) |
| `device` / `weight_dtype` | `RealEG2Profile` & `load_controlled_local_eg2_runtime` | `"mps"` (`"LOCAL_MPS"`) / `"bfloat16"`, `local_files_only=True`, `trust_remote_code=False` |
| `video_soft_tokens` / `image_max_soft_tokens` | `RealEG2Profile` / `eg2_model_loader.py` | `140` / `280`, `do_sample_frames=False`, `add_timestamps=False` |

---

## 3. Runtime, Egress, & Tokenizer Warning Policy (`eg2_model_loader.py`, `TOKENIZER_AND_RUNTIME_RECONCILIATION.md`)

1. **Offline & Zero-Egress Enforcement:**
   - Process environment MUST set `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1` (`EG2_OFFLINE_ENV_REQUIRED`, `R215_RESTRICTED_ENVIRONMENT_REQUIRED`).
   - `B12SyntheticQualificationPrecallBinding.network_egress` MUST be `false` (`EG2_B12_QUALIFICATION_BINDING_INVALID:NETWORK_EGRESS_FORBIDDEN`).
   - `SentenceTransformer(..., device="mps", local_files_only=True, model_kwargs={"torch_dtype": torch.bfloat16})` prevents remote Hub lookups.
2. **Environment & Lock Pinning:**
   - `runtime_identity`: `"eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b"`
   - `runtime_lock_sha256`: `"f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b"`
   - `package_set_sha256`: `"84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b"` (`python 3.13.18`, `darwin-arm64`)
3. **Tokenizer Warning Policy (`text_special_token_ids_resolved_49406_49407_discrepancy`):**
   - Policy: **`OBSERVE_AND_RECORD_WITHOUT_RETUNING`**.
   - Capture complete stdout/stderr (`_r221_execution_log_paths` or B12 supervised log) and record occurrence/absence of `49406`/`49407` config-range warnings verbatim in provenance.
   - Do **not** suppress warnings, patch checkpoint configs, or retune tokenizers/prompts after observation.
   - Enforce processor retention (`_validate_retention_count`: `num_frames_per_video == len(frames)`) and backbone-entry tensor correspondence (`_require_video_entry_correspondence` across `num_frames_per_video`, `pixel_values_videos`, `video_position_ids`).

---

## 4. Trust, Issuer, & Pre-Call Authority Fields (`pilot_trust_config.py`, `eg2_candidate_identity.py`)

### 4.1 Operational Trust Config (`pilot_trust_config.py`, `vip_fvs.operational_trust_config.v3`)
- Fixed deployment paths (root-owned): `CONFIG_PATH`, `APPROVED_DIGEST_PATH`, `HELPER_PATH` under `/Library/Application Support/Centaurioun/VIP/`.
- Required closed config fields: `schema_id`, `config_id`, `issuer_ref`, `algorithm` (`"ECDSA_P256_SHA256"`), `public_key_x963` (65-byte uncompressed P-256), `fingerprint_sha256`, `provenance_ref`, `effective_at`, `expires_at` (`effective_at < expires_at`), `scope_id` (`"VIP07-R193-STAGE2"`), `permitted_roles` (`BUILD`, `OUTPUT_ATTESTATION`, `RETRIEVAL`), and `helper` (`path`, `bundle_identifier`, `team_identifier`, `signer_profile="APPLE_DEVELOPMENT_LOCAL_V1"`, `leaf_certificate_sha256`, `executable_sha256`, `entitlements={}`, `code_signing_options=["CS_REQUIRE_LV", "CS_RUNTIME"]`).

### 4.2 Dedicated Synthetic Qualification Binding (`B12SyntheticQualificationPrecallBinding`)
- Closed 22-field schema (`vip07.b12-synthetic-qualification-binding.v1`) validated by `validate_b12_synthetic_qualification_binding()`:
  - `release_id`, `attempt_id`, `authority_binding_sha256`, `harness_sha256`, `containment_profile_sha256`
  - `model_revision`, `weights_sha256`, `processor_digest`, `model_inventory_sha256`
  - `representation_version="direct-modality-v2"`, `point_profile_fingerprint`, `video_profile_fingerprint`
  - `workload_id="b12-synthetic-1text-2rgb"`, `real_media=false`, `persistent_index=false`, `network_egress=false`
  - `max_rss_bytes`, `max_mps_bytes`, `max_scratch_bytes`, `deadline_seconds`, `attempt_marker_path` (atomic `O_CREAT|O_EXCL|O_NOFOLLOW` one-shot claim).
- Loader refuses combining `b12_qualification_binding` with any other authority (`EG2_B12_QUALIFICATION_AUTHORITY_COMBINATION_REFUSED`).

---

## 5. Memory, Time Abort Bounds, & Teardown Checks (`eg2_runtime.py`, `eg2_qualification.py`, `personal_model_guardian.py`)

| Check | Contract Anchor | Bound / Enforcement |
|---|---|---|
| Single model load | `EG2ResourceLimits.max_model_loads` | `1` (`EG2_MODEL_LOAD_LIMIT_EXCEEDED`) |
| Input unit cap | `EG2ResourceLimits.max_encoded_inputs` | `16` (`EG2_INPUT_BUDGET_EXCEEDED`; failed attempts consume budget and trip `terminal_stopped`) |
| Wall-clock & watchdog | `EG2ResourceLimits.max_wall_clock_seconds` + `run_with_process_watchdog` | `60.0s` (`ITIMER_REAL` `SIGALRM` + external `proc.communicate(timeout)` -> `proc.kill()` + `proc.wait()` + partial logs + `eg2_failure_receipt.json`) |
| Host RSS limit | `EG2ResourceLimits.max_rss_bytes` + `sample_local_mps_resources` | `6 GiB` (`6,442,450,944` bytes; `EG2_RSS_MEMORY_LIMIT_EXCEEDED`) |
| MPS driver limit | `EG2ResourceLimits.max_mps_driver_bytes` + `torch.mps.synchronize()` | `8 GiB` (`8,589,934,592` bytes; `EG2_MPS_MEMORY_LIMIT_EXCEEDED`, fails closed if MPS unavailable) |
| Temp scratch limit | `EG2ResourceLimits.max_temp_bytes` | `64 MiB` (`67,108,864` bytes; `EG2_TEMP_STORAGE_LIMIT_EXCEEDED`) |
| Worker reap / teardown | `WorkerGuardian` + `backbone.forward` finally | `2.0s` grace wait -> `stop_owned_worker()`, or `retain_owner_until_worker_exit()` + `WORKER_REAP_UNCONFIRMED`; `backbone.forward` always restored in `finally` |

---

## 6. Pre-Flight Sign-Off Checklist (All Items `HOLD` Until Separate `B12` Authorization)

- [ ] **Owner `B12` Execution Authorization:** Separate written grant authorizing one bounded real-EG2 MPS run (`HOLD`).
- [ ] **Offline Environment & Egress Verification:** `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1`, `network_egress=false` verified before Python import.
- [ ] **Artifact Inventory Check (`verify_eg2_artifact_inventory`):** All 12 files verified read-only; `model_inventory_sha256`, `weights_sha256`, `processor_digest`, `effective_modality_config_sha256`, and `tokenizer_inventory_sha256` match pinned commitments.
- [ ] **Runtime & Lock Parity Check:** Interpreter SHA-256, `runtime_lock_sha256`, `package_set_sha256`, `torch.backends.mps.is_available()`, and `torch.mps.synchronize()` verified.
- [ ] **Authority & One-Shot Claim Verification:** `b12_synthetic_qualification_loader_scope` + `attempt_marker_path` unused (`O_EXCL`).
- [ ] **Post-Run Receipt & Teardown Gate:** `vip07.real-eg2-direct-modality-qualification-receipt.v2` (or failure receipt) written; `is_qualified_real_eg2=true`, `is_test_double=false`, `video_entry_correspondence_valid=true`, all 6 v2 negative probes `REFUSED`, tokenizer warnings logged verbatim, child process reaped cleanly.
