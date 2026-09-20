# Lane memo — current FVS seam

## Preflight tuple (recorded before substantive inspection)

- run/lane: `run-20260921-local-semantic-pilot-design/current-fvs-seam`
- worktree: `/Users/yusuf/Repos/vip-lane-current-fvs-seam`
- branch: `agent/run-20260921-local-semantic-pilot-design/current-fvs-seam`
- exact base SHA: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`
- starting status: clean (`git status --short` empty)
- scope: review-only; only this memo may be written; no product code
- requested historical FVS ref: `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

## Findings

### Reviewed refs and commands

- `git show 48d8889e2bc36f808128250bc67e794ff49b43f3:<path>` was used for the
  completed FVS tree. The commit is present as an object, but the historical
  branch name is not a local ref in this worktree.
- `git show 93f5d362091555937bf00ed221bb8dc24d656573:<path>` was used for the
  persistent-index implementation and its full real-embedding lineage.
- Read-only asset/runtime probe:
  `shasum -a 256 /Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed/model.safetensors`;
  historical runtime `.../venv/bin/python` imported `torch`, `transformers`,
  `PIL`, and `numpy`, and reported MPS built/available.

### Current FVS fake-embedder enforcement

- `src/vip_fvs/retrieval_adapter.py`, `retrieve(...)` is the enforcement
  point. It rejects `fake_embedder=False` unless both `image_embedder` and
  `text_embedder` are supplied (`EMBEDDERS_REQUIRED`); fake mode forcibly
  replaces any passed closures with `fake_image_embedder` and
  `fake_text_embedder`, and forcibly selects `fake_semantic_space()`.
- Fake vectors are path/text-keyed deterministic SHA-256 streams, normalized
  768-D float32 arrays (`_fake_vector`, `fake_image_embedder`,
  `fake_text_embedder`). `fake_semantic_space()` makes the synthetic identity
  explicit: `vip-fvs-fake-embedder`, `synthetic-v1`, zero digests.
- `RetrievalResult.fake_embedder_used` and the coordinator's `retrieval` record
  expose the mode. `src/vip_fvs/coordinator.py` additionally rejects the
  public path when `fake_embedder` is false with the exact error
  `real embedder/model path is not configured; use --fake-embedder for local
  synthetic runs` (in `run_vertical_slice`); this is the current hard seam.
- Existing tests preserve this boundary: `tests/vip_fvs/unit/test_retrieval_adapter.py`
  and `tests/vip_fvs/integration/test_vertical_slice.py` exercise fake-only
  FVS behavior. Current FVS has no real model loader or local asset flags.

### Retrieval adapter I/O and generation/model-space identity

- `retrieve(source_binding, query, index_root, *, top_k, fake_embedder,
  image_embedder, text_embedder, semantic_space, invocation_ref)` takes a
  duck-typed `SourceBinding`; only `source_path` is consumed for indexing and
  the binding's digest is deliberately not recomputed there. It calls
  `build_generation_spec(semantic_space)`, then `index_inputs(source_path,
  index_root, spec, image_embedder)`, and finally
  `query_generation(index_root, spec, texts, text_embedder, top_k)`.
- Historical package path is `experiments/persistent_local_index/`; the FVS
  import bridge is currently `from persistent_local_index...`, so the package
  must be made importable in the eventual integration (the current branch
  does not contain that package).
- `experiments/persistent_local_index/model_space.py` defines
  `SemanticSpace` fields: model identity, frozen revision, weights SHA-256,
  processor digest, image preprocessing digest, text preprocessing contract,
  dimension, dtype, and normalization. `semantic_space_id()` hashes the full
  canonical structure. `generation_id_for()` then hashes that space ID plus
  schema and fixed sampling policy (`coarse-pts-4.5s`, 4.5 s, first video
  stream). Thus changing model/revision/weights/processor/preprocessing or
  sampling produces a distinct generation.
- `experiments/persistent_local_index/storage.py`'s
  `open_or_create_generation()` validates `manifest.json` with
  `validate_manifest_compatibility()` before opening; sibling generations
  with another space are rejected. `search.query_generation()` revalidates
  the manifest and is read-only. Index vectors are persisted in
  `vectors.f32`, metadata in `index.sqlite`, and `manifest.json` mirrors
  committed rows.
- Historical `experiments/persistent_local_index/indexer.py:index_inputs()`
  performs source hashing, measured-PTS sampling, thumbnail generation, image
  embedding, append/fsync, one SQLite transaction, manifest refresh, and
  publication. This is the adapter's existing persistence contract; no new
  FVS storage architecture is needed.

### Candidate -> refinement handoff

- `src/vip_fvs/refinement_adapter.py:refine_retrieval_candidate()` is the
  authority boundary. It requires a named existing source path, rehashes it
  immediately, compares the digest against `source_sha256` /
  `source_content_digest` from the hit, projects a candidate with
  `time_domain=semantic_seconds`, `precision=semantic-window`,
  `evidence_class=MATCHED`, and `binding_eligible=False`, then sends it to
  `gate3.ingress.validate_candidate()`.
- It parses source timing (`gate3.container.parse_iso_bmff_timing`), requires
  integer requested PTS endpoints, calls `gate3.refinement.refine()` with
  `time_domain=source_pts` and `precision=source-pts`, rehashes after
  measurement, and only returns `binding_eligible` from the measured Gate-3
  refinement. This preserves the semantic-locator versus source-native edit
  distinction; the real embedding change must not touch this handoff.
- `src/vip_fvs/editorial_plan.py` requires an explicit decision bound to the
  measured `refinement_id`; synthetic decisions remain fixture-scoped and
  export-ineligible. The coordinator then routes render, verifier/QC, and
  receipt as separate stages.

### Public CLI/API seam and minimum change

- `src/vip_fvs/cli.py` exposes only `vip-fvs run --source --query
  --index-root [--fake-embedder] [--scenario] [--run-dir]`; there are no
  `--model-root`, `--weights-sha256`, `--model-identity`, `--model-revision`,
  or `--device` arguments. `src/vip_fvs/coordinator.py` takes the same narrow
  signature and hard-fails real mode.
- The proven historical public seam is
  `experiments/persistent_local_index/cli.py`: `index` and `query` commands
  accept `--model-root`, `--weights-sha256`, explicit model identity/revision,
  `--device cpu|mps`, and hidden `--fake-embedder` only for test E2E. `_build_space`
  derives processor/preprocessing digests; `_build_image_embedder` and
  `_build_text_embedder` create closures over a checked local session.
- Minimum FVS change: retain `retrieve()` and the persistent index as the
  seam, add an explicit real-local embedding configuration/session factory
  (or delegate to the historical CLI/library), and pass the resulting image
  and text closures plus a live `SemanticSpace`. Keep `fake_embedder` as an
  explicit synthetic-only flag; do not infer fallback. Add model-root,
  expected-weight-digest, identity, revision, and explicit device to the
  developer CLI/API, while preserving all existing refinement/editorial/render
  stages unchanged.

### Historical real implementation and model evidence

- `experiments/persistent_local_index/embedding.py` (at
  `93f5d362...`) provides `load_session`, `embed_images`, `embed_texts`,
  `require_device`, and `l2_normalize`. It verifies `model.safetensors` SHA-256
  before model load, requires an absolute model path, supports explicit CPU or
  MPS with no silent fallback, uses local SigLIP processor/model calls, and
  applies `padding="max_length"` for text. `_load_adapter()` delegates to the
  immutable Gate-0 `LocalSiglipEmbeddingAdapter`.
- Exact adapter lineage is `src/gate0/adapters/siglip_local.py` in both
  `0c14fce1fa979d466292fbd5cfd1e876bfacee92` and
  `93f5d362091555937bf00ed221bb8dc24d656573`; git history identifies the
  relevant fixes as `7e832962` (local CPU adapter) and `f54f54b6` (text padding
  plus device/batch image path). Its `load_cpu()` sets
  `HF_HUB_OFFLINE=1`/`TRANSFORMERS_OFFLINE=1`, uses
  `local_files_only=True`, `trust_remote_code=False`, and safetensors; model
  execution remains CPU in this adapter, while the historical wrapper moves
  the model to MPS explicitly.
- Current read-only inspection found the historical model root present. Its
  `model.safetensors` digest is
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, exactly
  matching the recorded value. The historical runtime root is present and
  usable for imports: Python 3.14.7, torch 2.14.0, transformers 5.17.0,
  Pillow 12.3.0, NumPy 2.5.3; `torch.backends.mps.is_built()` and
  `.is_available()` both returned true. No model inference, media run,
  download, install, or network operation was performed by this lane.

## Recommendation

Choose architecture A: restore the proven historical SigLIP path behind the
existing `retrieve()` adapter and persistent generation/index contract. Extract
only the minimal real session/configuration seam from
`experiments/persistent_local_index/embedding.py` and its proven
`gate0.adapters.siglip_local` lineage; do not build a generic provider layer
or separate CLI bridge yet. Enforce local-only loading, pre-load digest and
processor identity checks, explicit device selection, and fail-closed
`NO_NETWORK`/`NO_MODEL_DOWNLOAD` policy. Keep `fake_embedder` explicitly
synthetic, pass the resulting live `SemanticSpace` into `retrieve()`, and leave
candidate/refinement/editorial stages untouched. The first public developer
surface should grow `vip-fvs run` with explicit local model identity/digest/
revision/device options (or a narrow config file), while retaining the
historical two-command index/query library as an internal seam until the
end-to-end FVS wiring is proven on synthetic fixtures.

## Blockers / open integration points

- `experiments/persistent_local_index/` and its import package are not present
  in the current planning branch; this lane was review-only and did not copy or
  implement them.
- Current FVS coordinator has no real-mode service implementation and rejects
  it before retrieval. A future implementation must decide whether to import
  the historical package as a bounded source copy or relocate its minimal
  closure, preserving exact commit/path provenance.
- Historical `LocalSiglipEmbeddingAdapter` reports processor/preprocessing
  identity as `NOT_OBSERVED` in its asset identity; the persistent-index
  `model_space._build_space` path computes actual processor/preprocessing
  digests and should remain authoritative.
