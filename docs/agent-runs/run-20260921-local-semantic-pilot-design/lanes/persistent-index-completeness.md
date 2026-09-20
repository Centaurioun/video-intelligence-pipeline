# Persistent-index completeness review

Run/lane: `run-20260921-local-semantic-pilot-design/persistent-index-completeness`

Status: `COMPLETE` (review-only)

Base SHA: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`

## Finding

The completed FVS import at `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3` contains the persistent-index dependency closure but deliberately omits exactly two modules from the fuller historical implementation at `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`:

* `experiments/persistent_local_index/embedding.py`
* `experiments/persistent_local_index/cli.py`

This is confirmed by `git diff --name-status 48d8889e2bc36f808128250bc67e794ff49b43f3 93f5d362091555937bf00ed221bb8dc24d656573 -- experiments/persistent_local_index`, which reports only those two additions. The FVS side already has the six supporting modules (`__init__.py`, `indexer.py`, `media.py`, `model_space.py`, `search.py`, `storage.py`) and the complete historical test directory, including `test_embedding.py` and `test_cli_e2e.py`. On this planning base (`f33080d...`) the package is not present because the packet is on the design branch; the implementation target should use the FVS import state as its integration reference, not transplant unrelated history.

## Minimum restoration

Restore the two omitted modules from their immutable historical lineage, with a narrow compatibility pass only where the integrated FVS closure requires it:

1. `embedding.py` from `bf4f5834` through `93f5d362...` is the real local image/text embedding seam. It pins `TEXT_PADDING = "max_length"`, checks absolute model-root and `model.safetensors` digest before model loading, requires an explicitly available `mps` device (or `cpu`), loads `LocalSiglipEmbeddingAdapter`, performs batched image features and text features, L2-normalizes float32 rows, and rejects shape/non-finite/zero-vector failures. Relevant symbols are `require_device`, `load_session`, `embed_images`, and `embed_texts` (historical file lines 36–186).

2. `cli.py` from `c860b92e` through `93f5d362...` is the minimal developer surface. It wires `index` to `index_inputs` plus `_build_image_embedder`, and `query` to `query_generation` plus `_build_text_embedder` (historical lines 142–240). `_build_space` (lines 46–73) binds model identity, revision, weights digest, processor digest, image preprocessing digest, text preprocessing contract, dimension, dtype, and normalization into `SemanticSpace`; compatibility is then checked against the persisted generation before query. Keep the fixed 4.5-second sampling policy and text-only query behavior.

No new generic provider layer, separate bridge, alternate model, or replacement storage path is justified by this gap. The historical implementation already has the smallest working seam between real local embedding and the persistent index/FVS chain.

## Test/collection consequence

The deferred collection issue is specifically import-time: the existing FVS test set includes `experiments/persistent_local_index/tests/test_embedding.py` and `test_cli_e2e.py`, but collection cannot import `persistent_local_index.embedding` or `.cli` while those two modules are absent. Therefore the minimal test action is to restore the existing tests as-is and run the package test collection/full suite after the two modules are present. Do not add a second CLI or duplicate embedding tests. The existing `test_cli_e2e.py` covers synthetic index/query JSON, idempotent re-index and read-only query, pinned sampling policy, query non-decoding, and loud unavailable-MPS behavior; `test_embedding.py` covers extraction, pooling, preprocessing, invalid input, and fail-closed behavior. The remaining existing tests cover indexer/storage/search/model-space/media lifecycle.

Before accepting integration, verify the historical suite imports cleanly and exercise the real-path unit seams with fakes only; do not run real-media retrieval under this design task. A missing model/runtime remains an explicit asset-state result and must not be masked by `--fake-embedder` (which is test-only and suppressed from help in historical `cli.py`, lines 276–304).

## Fail-closed and provenance constraints to retain

* The local adapter’s `load_cpu` sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`, uses `local_files_only=True`, `trust_remote_code=False`, and verifies `model.safetensors` before loading (`src/gate0/adapters/siglip_local.py` historical lineage, lines 41–73 at `f54f54b6`). The persistent wrapper’s digest check must remain before adapter loading. No fallback from unavailable MPS and no CPU substitution for an explicit MPS request.
* `model_space.py` makes the generation immutable over model identity, frozen revision, weights SHA-256, processor digest, image-preprocessing digest, `padding=max_length`, dimension, dtype, and normalization (`67b8ac27` lineage, lines 30–64 and 196–217 at `93f5d362...`). The CLI must derive live identity from local assets and fail on the first mismatch; it must not infer identity solely from a path name or silently reuse another generation.
* Do not broaden source discovery, authorization, or media execution in this restoration. The real local CLI becomes available only after the owner-approved implementation milestone and only when local assets/runtime are observed; model download, provider/network access, protected/archive media, and Gate promotion remain outside scope.

## Architecture recommendation

Choose architecture A (restore the proven historical SigLIP path into the existing persistent-index/FVS integration). The evidence shows the integration seam is already designed and tested; B adds abstraction before a second provider exists, while C duplicates the CLI boundary and would discard the existing generation identity and query contract. The change should be treated as a two-module restoration plus existing-suite collection/unblock, not a wholesale transplant or architecture rewrite.

## Evidence refs

* `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`
* `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`
* `experiments/persistent_local_index/embedding.py` (`bf4f5834` lineage)
* `experiments/persistent_local_index/cli.py` (`c860b92e` lineage)
* `experiments/persistent_local_index/model_space.py` (`67b8ac27` lineage)
* `src/gate0/adapters/siglip_local.py` (`f54f54b6` lineage)
* `experiments/persistent_local_index/tests/test_embedding.py`
* `experiments/persistent_local_index/tests/test_cli_e2e.py`

Verdict: `INTEGRATION_RECOMMENDED_MINIMAL_TWO_MODULE_RESTORE`; blockers: none for this review lane.
