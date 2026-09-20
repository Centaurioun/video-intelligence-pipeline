# SigLIP lineage lane memo

## Identity and preflight

run_id=run-20260921-local-semantic-pilot-design
lane_id=siglip-lineage
model_reasoning=gpt-5.6-luna / medium
repository_root=/Users/yusuf/Repos/vip-lane-siglip-lineage
worktree_path=/Users/yusuf/Repos/vip-lane-siglip-lineage
branch=agent/run-20260921-local-semantic-pilot-design/siglip-lineage
base_sha=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
head_sha=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-pilot-design/lanes/siglip-lineage.md

Preflight passed: the lane is isolated, is not `main`, is not the canonical
worktree, and the observed starting SHA equals the assigned base SHA.

## Scope and evidence inspected

- Immutable packet at `f33080d6`:
  `docs/agent-runs/run-20260921-local-semantic-pilot-design/TASK_PACKET.md`.
- Historical spike ref:
  `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`.
- Historical persistent-index ref:
  `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`.
- Adapter introduction commit:
  `7e8329622ac69c19b10c3ddcc1a764c32aa50b3c` (`feat: add local CPU SigLIP
  Stage-A adapter`).
- Text-padding correction commit:
  `f54f54b6679176d66ec72c484f5736fc16046a08` (`spike: fix SigLIP text
  padding (H1) + add device/batch image path`). This commit is an ancestor of
  both historical experiment refs (`git merge-base --is-ancestor` passed).
- Persistent wrapper introduction commit:
  `bf4f5834eebfc132a4e92809e3e18bd0e32ddbc1` (`feat(index): add local SigLIP
  embedding session`), an ancestor of the persistent-index terminal ref.

Relevant historical files:

- `src/gate0/adapters/siglip_local.py` at the spike and persistent refs;
- `src/gate0/adapters/embedding.py` at those refs;
- `experiments/single-video-semantic-spike/spike_runner.py`;
- `experiments/single-video-semantic-spike/test_text_padding_regression.py`;
- `experiments/persistent_local_index/embedding.py`;
- `experiments/persistent_local_index/tests/test_embedding.py`;
- `experiments/persistent_local_index/model_space.py` and `cli.py`;
- `tests/gate0/unit/test_siglip_local.py`.

No model, media, network, provider, installation, or inference operation was
performed in this lane.

## Exact immutable lineage

The real adapter used by the spike and reused by the persistent index is
`LocalSiglipEmbeddingAdapter` in `src/gate0/adapters/siglip_local.py`. Its
lineage is:

1. `7e832962` introduces the CPU-only adapter and its unit tests.
2. `f54f54b6` changes the text processor call to
   `padding="max_length"`, adds the spike regression test, and adds the
   experiment-only batched image/MPS path.
3. `0c14fce1` is the immutable spike tip; its runner imports the adapter from
   `src` and calls `LocalSiglipEmbeddingAdapter.load_cpu(...)`.
4. `bf4f5834` adds the persistent-index `LocalSiglipSession` wrapper around
   that adapter.
5. `93f5d362` is the immutable persistent-index tip; it still contains the
   same adapter source plus the completed `embedding.py`, `cli.py`, indexer,
   search, and storage closure.

Thus the exact refs to cite for historical use are
`experiment/single-video-semantic-spike-v1@0c14fce1...` for the proven spike
path and `experiment/persistent-local-semantic-index-v1@93f5d362...` for the
persistent path. The shared final adapter behavior is pinned by commit
`f54f54b6...`; the current task base intentionally does not contain
`src/gate0/adapters/siglip_local.py`.

## Loading contract

`LocalSiglipEmbeddingAdapter.load_cpu(model_root, expected_weights_sha256,
revision="")` requires an absolute existing directory and a
`model.safetensors` file. It hashes the complete weights file with SHA-256 and
fails before model construction on a mismatch. It sets
`HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`, then calls
`SiglipModel.from_pretrained(str(root), local_files_only=True,
trust_remote_code=False, use_safetensors=True)` and
`SiglipProcessor.from_pretrained(str(root), local_files_only=True,
trust_remote_code=False)`. The loaded model is moved to CPU and put in eval
mode. The adapter constructor rejects any device other than `cpu` with
`CPU_ONLY`.

The adapter targets the historical Transformers 5.17 API and extracts only
`output.pooler_output` from the feature result. Missing, non-CPU,
non-tensor/non-numeric, non-finite, and zero pooler outputs fail closed with
named `EmbeddingResult` failure reasons. Accepted input kinds are `text` with
a Python `str`, and `pixels` with bytes-like encoded image data. The image
path decodes bytes with Pillow and converts to RGB before processor/model
invocation. Inference is wrapped in `torch.inference_mode()` when torch is
available.

The adapter's `SiglipAssetIdentity` records model root, revision, weights
digest, processor/preprocessing digest placeholders, and dimension (768), but
the historical loader itself only verifies the weights digest; the persistent
wrapper/model-space layer separately binds processor and preprocessing asset
digests.

## Text, image, CPU/MPS behavior

The final spike adapter text call is exactly:

```python
processor(text=value, padding="max_length", return_tensors="pt")
```

The spike regression test asserts this literal keyword. This is a required
trained SigLIP contract: the earlier no-padding implementation was corrected
at `f54f54b6`.

The adapter's public `embed()` seam is CPU-only and returns normalized status
objects only at the output-extraction level (the vector itself is not L2
normalized there). The spike runner and persistent wrapper bypass that
single-item seam for batched feature extraction: they call
`get_image_features` / `get_text_features` directly, move tensor inputs to the
requested device, collect `pooler_output` back to CPU, and L2-normalize rows.

Persistent `experiments/persistent_local_index/embedding.py` accepts `cpu` or
`mps`; unknown devices fail with `UNSUPPORTED_DEVICE`. For MPS it requires
both `torch.backends.mps.is_built()` and `.is_available()`, otherwise it
raises `MPS_REQUESTED_BUT_UNAVAILABLE` with no CPU fallback. After loading the
CPU adapter, it explicitly moves `adapter.model` to `torch.device("mps")`,
sets eval mode, changes the session adapter device marker, moves processor
tensor inputs to the requested device, and synchronizes MPS after each batch.
CPU is the default and has no availability probe.

The wrapper's image interface takes a non-empty ordered `Sequence[Path]`,
requires each path to exist, decodes RGB images, batches them (default 8), and
returns a float32 `(n, 768)` L2-normalized matrix preserving input order. The
text interface takes a non-empty sequence of strings, applies the same
`padding="max_length"` call, and returns a float32 normalized `(n, 768)`
matrix. Empty inputs, non-finite/zero vectors, row-count mismatches, and
dimension mismatches fail closed.

## Digest and generation binding

`load_session()` independently checks that the model root is absolute, that
`model.safetensors` exists, and that its digest equals the expected value
*before* `_load_adapter()` is called; tests assert no adapter load on mismatch.
`_load_adapter()` then delegates to `LocalSiglipEmbeddingAdapter.load_cpu`,
which repeats the digest verification. The persistent CLI derives a
`SemanticSpace` using explicit model identity/revision, the weights SHA-256,
digest of required processor assets, digest of
`preprocessor_config.json`, fixed `padding=max_length`, dimension 768,
float32, and L2 normalization. `model_space.py` derives a deterministic space
ID and generation ID; incompatible live/manifest fields fail closed.

## Tests and acceptance evidence

Historical unit coverage includes:

- `tests/gate0/unit/test_siglip_local.py`: pooler-only extraction, missing and
  non-finite outputs, unsupported kinds/types, and CPU-only constructor.
- `experiments/single-video-semantic-spike/test_text_padding_regression.py`:
  literal `padding="max_length"` assertion.
- `experiments/persistent_local_index/tests/test_embedding.py`: text padding,
  normalized float32 output, image batching/order, missing/empty inputs,
  MPS availability/no-fallback, digest-before-load, missing weights,
  MPS model move, relative-root rejection.

The persistent tests use fakes and temporary files for the loader/digest/device
contracts; they do not require a model asset. Historical real-model evidence
is therefore separate from these deterministic tests and must not be
re-described as current runtime validation.

## Design recommendation / caveats

Use the historical adapter as the narrow implementation lineage, but restore
it through the persistent wrapper seam rather than calling the single-item
`embed()` method for index batches. Preserve explicit device selection and
fail-closed digest/offline checks. Treat the adapter's CPU-only constructor and
the wrapper's explicit MPS move as separate contracts; do not silently add a
CUDA or CPU fallback. Do not claim current model availability or runtime
compatibility from this lineage inspection; those are separate inventory lanes.

Verdict: `COMPLETE` — exact immutable adapter lineage, loading/preprocessing
contract, CPU/MPS behavior, digest checks, and relevant tests are verified from
the historical refs; no current model/runtime availability claim is made.

## Commands/checks

- `git status --short --branch` and `git rev-parse HEAD`: clean isolated lane
  at assigned base before evidence work.
- `git ls-tree -r --name-only <historical-ref>`: confirmed source/test paths.
- `git log --all --oneline -S'LocalSiglipEmbeddingAdapter'`: found the
  introduction and persistent wrapper commits.
- `git merge-base --is-ancestor 7e832962 0c14fce1`,
  `git merge-base --is-ancestor f54f54b6 0c14fce1`, and
  `git merge-base --is-ancestor f54f54b6 93f5d362`: all passed.
- Historical source/test reads via `git show`: completed; no execution of
  model-loading code or real-media code.

Candidate files changed before commit: this memo only.

