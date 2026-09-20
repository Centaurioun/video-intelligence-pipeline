# Historical real-embedding lane memo

## Preflight tuple

```text
repository_root=/Users/yusuf/Repos/vip-lane-historical-real-embedding
worktree_path=/Users/yusuf/Repos/vip-lane-historical-real-embedding
branch=agent/run-20260921-local-semantic-pilot-design/historical-real-embedding
base_sha=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
head_sha=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-pilot-design/lanes/historical-real-embedding.md
```

Run/lane: `run-20260921-local-semantic-pilot-design/historical-real-embedding`
  
Effective model/reasoning: `gpt-5.6-luna / medium`  
Assigned scope: inspect the immutable persistent-local-index real embedding lineage at `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`; no product edits, downloads, installs, provider/network calls, or real-media execution.

## Evidence inspected

At `93f5d362...` I inspected:

- `experiments/persistent_local_index/embedding.py`
- `experiments/persistent_local_index/cli.py`
- `experiments/persistent_local_index/model_space.py`
- `experiments/persistent_local_index/indexer.py`
- `experiments/persistent_local_index/tests/test_embedding.py`
- `experiments/persistent_local_index/tests/test_cli_e2e.py`
- `src/gate0/adapters/siglip_local.py`
- `src/gate0/adapters/embedding.py`
- `tests/gate0/unit/test_siglip_local.py`

The immutable branch contains the complete persistent index implementation, while the current integrated FVS intentionally omitted the historical `embedding.py`/`cli.py` dependency closure. The Gate-0 adapter lineage is available in the same historical tree, but its contract is CPU-only.

## Component findings and classification

### `experiments/persistent_local_index/embedding.py`

**Classification: ADAPT.** It is the smallest proven image/text interface for the pilot, but must be adapted before current integration:

- `load_session(model_root, expected_weights_sha256, device=...)` requires an absolute local root, checks `model.safetensors` existence and SHA-256 before adapter loading, and rejects unsupported devices. This is appropriate fail-closed behavior and should be retained.
- `embed_images(session, image_paths, batch_size=8)` opens images as RGB, batches processor calls, extracts only `.pooler_output`, checks row/dimension counts, and returns contiguous float32 row-wise L2-normalized vectors.
- `embed_texts(session, texts)` passes `padding="max_length"` (the preserved trained SigLIP contract), extracts `.pooler_output`, checks dimensions, and L2-normalizes.
- `_mps_available()` checks `torch.backends.mps.is_built()` and `.is_available()`; requested unavailable MPS raises `MPS_REQUESTED_BUT_UNAVAILABLE` with no fallback.
- `_load_adapter` imports `src/gate0/adapters.siglip_local.LocalSiglipEmbeddingAdapter` by adding the repository `src` path. This path insertion and generic `object` adapter seam should be replaced by a current package import/explicit adapter boundary, not copied as hidden import plumbing.
- The historical loader calls `LocalSiglipEmbeddingAdapter.load_cpu(...)`, then moves the model to MPS and mutates `adapter.device`. This is workable evidence but is an awkward CPU-only adapter escape hatch. Prefer one explicit local session loader that owns CPU/MPS device transfer and records effective device; preserve no-fallback semantics.

### `experiments/persistent_local_index/cli.py`

**Classification: ADAPT.** The CLI is a useful first developer-facing surface, but must be wired to the current FVS seam and explicit local-only policy:

- `index --input --index-root --model-root --weights-sha256 --model-identity --model-revision --device` builds a generation spec, loads real image embeddings, and calls `index_inputs`.
- `query --index-root ... --query ... --top-k --device` resolves a compatible persisted generation and embeds text only; it does not decode video or re-embed images.
- `--fake-embedder` is hidden and test-only; it should remain synthetic-only and never be a fallback for real mode.
- `_build_space` binds model identity, revision, weights digest, processor-asset digest, image preprocessing digest, text preprocessing contract, dimension, dtype, and normalization into `SemanticSpace`. This is the right identity materialization and should be retained, with an explicit no-network/model-download preflight before any model load.
- Error handling returns distinct nonzero classes for runtime/value failures, but the pilot should expose machine-readable failure reason plus a receipt/preflight tuple, and reject missing assets before index mutation.

### `experiments/persistent_local_index/model_space.py`

**Classification: REUSE_AS_IS, with integration verification.** The historical model-space design is deterministic and appropriately generation-scoped:

- `SemanticSpace` includes model identity, frozen revision, weights SHA-256, processor digest, image preprocessing digest, `padding=max_length`, embedding dimension 768, float32, and L2 normalization.
- `generation_id` is derived from semantic-space identity plus schema/sampling policy, never wall-clock based.
- `assert_same_space` fails closed naming the first mismatched field. This is the required prevention of cross-model/revision/processor/preprocessing index mixing.
- `digest_processor_assets` requires config/tokenizer assets and binds both filename and contents. Do not weaken this to directory-name identity.

### Persistent index/indexer interface

**Classification: REUSE_AS_IS for the persistence seam; ADAPT only at the embedder boundary.** `index_inputs`/`index_one_source` expects a callable from sampled image paths to an ndarray. The per-source sequence is source digest -> measured-PTS sampling -> thumbnails -> image embeddings -> durable vector append/SQLite transaction -> manifest refresh. This preserves source identity and crash recovery and is the minimum bridge from real local embedding to the persistent index. Query accepts a text embedder and returns persisted hits without decoding. No generic provider abstraction is required for this pilot.

### Gate-0 `LocalSiglipEmbeddingAdapter`

**Classification: EXTRACT_MINIMAL.** `src/gate0/adapters/siglip_local.py` is the immutable model-loading lineage and should be extracted behind the pilot's local session seam, not imported wholesale as a second public path:

- `load_cpu` verifies absolute root and weights digest before loading; sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; uses Transformers `local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True`; then moves/evals on CPU.
- `embed` accepts only `text` or `pixels`, uses SigLIP feature methods, text `padding="max_length"`, and extracts `.pooler_output` with finite/nonzero/CPU checks.
- Existing tests cover kind/type validation, missing/non-finite output, CPU-only configuration, exact pooled-output extraction, and local loading contract. They do not prove current runtime model loading or MPS behavior.
- The adapter's declared CPU-only constructor conflicts with the historical wrapper's post-load MPS mutation. Resolve this in the pilot's explicit session implementation; do not silently reinterpret CPU-only as MPS-safe.

### Historical tests

**Classification: REUSE_AS_IS as contract tests, ADAPT paths/imports.** `test_embedding.py` covers L2 guards, max-length text padding, image batching/order, missing inputs, device rejection, digest-before-load, missing weights, MPS movement, and absolute-root enforcement. `test_cli_e2e.py` covers synthetic index/query repeatability, duplicate/replaced source behavior, crash-tail recovery, JSON CLI summaries, pinned sampling policy, query no-decode, MPS fail-closed, input failures, per-source failure isolation, source immutability, and manifest/SQLite parity. These tests are synthetic and do not authorize real-media execution.

## Architecture recommendation

Prefer architecture **A: restore the proven historical local SigLIP path into the current persistent-index/FVS integration**, with the smallest explicit adaptation layer. The persistent index already accepts image/text embedding callables and already persists a generation identity rich enough to bind model/revision/weights/processor/preprocessing. Architecture B (generic provider abstraction first) adds an unneeded abstraction and risks provider/fallback scope expansion. Architecture C (separate real-embedding CLI bridged into FVS) duplicates lifecycle and identity wiring and weakens end-to-end provenance. Keep a local-only provider/session boundary, but do not generalize it into a multi-provider framework in this pilot.

Recommended first surface: one `semantic index` command and one `semantic query` command (or equivalent current CLI entry points) using explicit absolute `--model-root`, expected weights SHA-256, model identity/revision, `--device cpu|mps`, index root, authorized input, query text, and top-k. Require a preflight that proves local assets, digest, processor assets, runtime, and network/download denial before generation/index mutation. On any failure, fail closed with no substitute model, no CPU fallback for requested MPS, and no partial generation publication.

## Current local inventory (read-only, fresh)

Recorded model root:
`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

State: **VERIFIED_PRESENT_MATCHING**.

- Directory exists.
- `model.safetensors` exists, size `812672320` bytes.
- Current SHA-256: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` (exact recorded match).
- Present processor/config assets: `config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `spiece.model`; README/license also present.
- No model files were changed; no model was loaded or executed.

Recorded runtime root:
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`

State: **VERIFIED_USABLE_FOR_PLANNED_LOCAL_RUNTIME (inventory only)**. Its Python is 3.14.7; installed versions observed were torch 2.14.0, transformers 5.17.0, Pillow 12.3.0, NumPy 2.5.3, and pytest 8.3.3. Torch reported `mps_built=True`, `mps_available=True`. No model load, media decode, retrieval run, install, download, or network/provider operation was performed.

## Caveats / implementation gates for parent design

1. Asset presence/digest is verified, but current real model loading and embedding quality are **NOT_OBSERVED** in this turn because the task forbids a new real-media run; prior quality/performance findings remain historical evidence only.
2. Preserve a model-download authorization boundary: missing/mismatched assets must terminate with `MODEL_ASSETS_NOT_OBSERVED`/named digest failure. Never call a hub or substitute a checkpoint.
3. Set offline/local-only flags before Transformers construction and test network/download fail-closed behavior with patched loader/network sentinels. Runtime compatibility should be tested on synthetic image/text inputs only after implementation authorization.
4. Bind the complete `SemanticSpace` and generation spec into every index generation and query compatibility check. A path rename or model-directory name must not alter identity; bytes/config/revision/contracts must.
5. The historical persistent index is a better seam than a separate bridge: real image embedding feeds its existing sampled-frame callable, real text embedding feeds its existing query callable, and FVS consumes ranked source-native candidates downstream.

## Checks run

- `git rev-parse HEAD` matched assigned base before work.
- `git show` inspection of historical implementation/tests and Gate-0 adapter lineage completed.
- Read-only model inventory and `shasum -a 256` completed; digest matched.
- Runtime package/version and MPS capability inspection completed through the recorded venv.
- No product code, model asset, media, dependency, or configuration was written.

## Verdict

**COMPLETE — REUSE the historical persistent index/model-space contracts; ADAPT the real embedding/session and CLI seam; EXTRACT_MINIMAL the Gate-0 local SigLIP loader; defer generic providers and any real-media quality claim until an explicitly authorized pilot execution.**

Candidate files changed: this memo only.
