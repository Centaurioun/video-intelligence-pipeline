# Tokenizer and runtime reconciliation (RQ2)

## Scope and evidence boundary

Static review at base `50a92a3f743a14a3c73c07ab8115a10757d88c65` of `experiments/persistent_local_index/{siglip2_native.py,model_profile.py,cli.py}`, plus `local_model.py` / `embedding.py` to trace the loader boundary. Historical comparison uses the public Y1 root-cause and Y3 technical-options reports dated 2026-11-15. This turn also performed a bounded, read-only count of stderr from the 13 existing query attempts (12 successful inferences and one earlier failure before inference). No model, processor, or tokenizer was loaded and no new inference was run.

## Current static source findings

- CLI real index/query session path: `_build_image_embedder` / `_build_text_embedder` → `_open_validated_session` → `LocalModelSpec` and `open_local_model` → `load_session` → `open_authentic_siglip2_session` for SigLIP2. The outer `open_local_model` hashes weights, processor assets, and revision before calling the loader, then repeats those checks after open and refuses changed identity. The native loader independently validates profile/device and weight plus processor digests before loading.
- The native authentic loader imports `AutoProcessor` and `AutoModel` only after local-asset checks. Both `from_pretrained` calls set `local_files_only=True` and `trust_remote_code=False`; model loading also selects safetensors and float32, then checks model parameter dtype. Explicit CPU/MPS selection is validated; there is no silent CPU fallback. The ordinary `open_siglip2_session` seam is source-only and fails closed without an injected loader. Static code establishes these constraints, not the behavior of a current runtime or all transitive library activity.
- `build_authentic_siglip2_base_profile` hashes the pinned `model.safetensors`, requires the expected weights digest, and digests named processor assets plus image-preprocessing configuration. `ModelProfile` validates fixed model/profile shape, SHA-256/revision syntax, asset-name/digest set and the canonical asset digest, text contract, device backend, and precision policy. `profile_semantic_space` incorporates model ID, revision, weights/processor/image digests, text contract, dimension, dtype and normalization; V2 additionally binds backend and precision policy into effective image-preprocessing identity. `authentic_session_matches_space` checks the corresponding session profile fields.
- Runtime identity is formatted from profile revision and selected device. The index/query outer local-model boundary provides before/after byte-identity checks. The direct `open_authentic_siglip2_session` function performs pre-open validation but contains no post-open digest recheck itself; do not generalize the outer boundary guarantee to callers that bypass it.
- Text encoding applies `str(...).strip().lower()`, `padding="max_length"`, length 64, truncation, tensor output, and an explicit attention mask. `get_text_features` supplies the model output; pooled rows are detached, converted to CPU float32, and row-wise L2-normalized with finite/nonzero guards. Image processing is delegated to the local `AutoProcessor`; the static code does not itself specify resize/interpolation/mean/std. The `49406/49407` discrepancy is listed in `AUTHENTIC_SESSION_REQUIREMENTS` as unresolved. No code here resolves or asserts those special-token IDs. In the existing private stderr, both configuration warnings appeared in each of the 12 successful inference runs and in none of the one pre-inference failed attempt. The warning text states those IDs exceed the config’s stated 0–31999 range.

## Historical Y1/Y3 comparison

Y1 §A attributes the warning to Hugging Face SigLIP text-config defaults `bos_token_id=49406` / `eos_token_id=49407` being validated against default vocabulary size 32000 before checkpoint kwargs are applied. Y1 §B/C reports historical runtime observations: GemmaTokenizer with vocabulary 256000, BOS 2, EOS 1, PAD 0; generated token IDs in range; the text model did not consult those config fields in its forward path. It also reports that the attention mask materially changes text embeddings (same-query cosine 0.6140), while omitting it did not fix the stage retrieval result. Y3 §3 repeats the warning explanation and reports checkpoint preprocessing/tokenizer settings and explicit masked, fixed-length encoding.

These reports support a historical explanation that the warning was config-validation noise in the observed Y1/Y3 run, not evidence by itself of invalid tokens. Their runtime measurements and artifacts are not revalidated here. They do not close the current source checklist’s explicit `text_special_token_ids_resolved_49406_49407_discrepancy`; current warning occurrence and current runtime impact are **NOT_OBSERVED** in this task. Historical conclusions that embeddings were mathematically valid apply only to their reported run/evidence.

## In-code pointers

- `siglip2_native.py`: `open_siglip2_session` (source-only boundary), `build_authentic_siglip2_base_profile`, `AuthenticSiglip2Session.encode_texts`, `open_authentic_siglip2_session`, `_validate_authentic_local_assets`, `AUTHENTIC_SESSION_REQUIREMENTS`.
- `local_model.py`: `validate_local_model` / `open_local_model` before-and-after identity checks.
- `model_profile.py`: `_validate_profile_identity`, `_validate_profile_policy`, `_validate_profile_assets`, `_effective_image_preprocessing_digest`, `profile_semantic_space`.
- `cli.py`: `_open_validated_session` and the index/query embedder builders.
- Historical sources: `01_Y1_ROOT_CAUSE_INVESTIGATION.md` §§A–D and `03_Y3_TECHNICAL_OPTIONS_ANALYSIS.md` §§3–6, Y3.S1.

## Verification and limits

Verification included source inspection, targeted search, and warning-text/count inspection from existing private stderr only. No tests, runtime loading, or inference were run for RQ2. `graft ask` was attempted as requested by the repository tool notice, but the `graft` executable is unavailable in this environment; the two existing `.trail/learnings/` files were read directly. No new learning is warranted because this task found no new code-undocumented decision or root cause.
