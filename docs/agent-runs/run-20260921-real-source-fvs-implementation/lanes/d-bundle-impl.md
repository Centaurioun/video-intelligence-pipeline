# Lane d-bundle-impl — local model-bundle implementation seam review

## Identity and preflight

```text
run_id=run-20260921-real-source-fvs-implementation
lane_id=d-bundle-impl
task=review existing artifact/schema/persistence patterns and propose minimal model-bundle implementation seams
effective_model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-d-bundle-impl/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/d-bundle-impl
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/d-bundle-impl.md
```

Preflight passed: the assigned worktree is out-of-tree, the branch is not
`main`, and the observed head equals the requested base. No product files,
fixtures, model files, index artifacts, or generated outputs were written.

## Scope and evidence inspected

Read-only inspection covered:

- `experiments/persistent_local_index/local_model.py` — local bundle identity,
  fail-closed validation, injected runtime-open seam, and compatibility loader;
- `experiments/persistent_local_index/model_space.py` — required processor asset
  list, processor/image-preprocessing digests, immutable `SemanticSpace`,
  generation identity, and manifest serialization/compatibility checks;
- `experiments/persistent_local_index/cli.py` — real index/query model-opening
  path and semantic-space construction;
- `experiments/persistent_local_index/storage.py` and `indexer.py` — persisted
  generation layout, SQLite authority, vector-tail recovery, source lifecycle,
  and per-source artifact publication;
- `experiments/persistent_local_index/tests/test_local_model.py` and related
  model-space/storage tests — existing RED-first bundle contract and persistence
  expectations;
- `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md` and the
  prior real-pilot lane records for the frozen SigLIP identity and observed
  artifact layout.

The current branch already contains the bundle-boundary implementation and its
tests. The requested Task 2 RED contract is not assumed integrated by this lane;
therefore this memo does not modify or certify it.

## Existing pattern map

1. **Bundle identity is an input contract, not an index artifact.**
   `LocalModelSpec` binds absolute canonical `model_root`, weights SHA-256,
   processor digest, frozen revision, device, offline-only mode, and basename-
   constrained weights filename. `validate_local_model()` checks all of these,
   hashes `model.safetensors`, requires all six `PROCESSOR_ASSETS`, and performs
   revision validation. `open_local_model()` checks before and immediately after
   the injected runtime loader, rejecting mutation during open.

2. **The compatibility loader is the narrow test/CLI bridge.**
   `load_local_model()` preserves the same offline and digest checks while
   exposing the historical `expected_weights_sha256` / `expected_revision`
   signature. Its injected `_load_runtime()` seam is deliberately unimplemented
   in the repository, so tests can prove ordering without importing or acquiring
   Transformers/Torch. Real CLI code supplies the loader callback from
   `embedding.load_session()`.

3. **Semantic-space identity is the persistence boundary.**
   `SemanticSpace` persists model identity, revision, weights digest, processor
   digest, image-preprocessing digest, text preprocessing contract, dimension,
   dtype, and normalization. `semantic_space_id()` and `generation_id_for()` are
   deterministic hashes. A generation manifest embeds this identity, and
   `validate_manifest_compatibility()` / `assert_same_space()` fail closed on
   the first mismatch. No model files are copied into `index_root`.

4. **Persistence is append-only and source-oriented.**
   `storage.py` makes SQLite authoritative for committed rows/vector bytes;
   `manifest.json` is an atomic mirror of immutable generation identity plus the
   committed-row count. `indexer.py` hashes source bytes, stages frames and
   thumbnails, appends vectors, commits source/sample rows in one transaction,
   then publishes thumbnails. Model bundle bytes do not participate in this
   source lifecycle and should not be added to it.

5. **CLI creates one checked semantic space and reuses it for index/query.**
   `_build_space()` derives processor and image-preprocessing digests from the
   explicit root. `_open_validated_session()` constructs `LocalModelSpec` and
   routes opening through `open_local_model()`. Query selects only a persisted
   generation whose semantic space exactly matches the live input.

## Minimal implementation seams recommended after Task 2 RED integration

- Keep the canonical implementation surface to
  `experiments/persistent_local_index/local_model.py`. Do not add a model-bundle
  copy, cache, database table, vector sidecar, or new persisted artifact.
- If the RED contract requires a public constructor/helper, expose it as a
  thin wrapper over `LocalModelSpec` + `validate_local_model()` or
  `open_local_model()`; preserve pre-open and post-open checks and the injected
  loader seam. Do not bypass validation by calling `load_session()` directly.
- Keep processor identity delegated to
  `model_space.digest_processor_assets()` so the required six filenames,
  lexical ordering, filename binding, and missing-asset failures have one owner.
- Keep persistence changes limited to existing `SemanticSpace`/manifest fields
  if a test demonstrates a missing identity field. A separate bundle manifest
  would duplicate authority and violate the current generation identity design.
- Keep model revision semantics explicit. The strict `LocalModelSpec` path
  accepts a 40-hex frozen revision; the compatibility `load_local_model()` path
  accepts fixture revisions and the exact immutable-root-basename fallback. Any
  unification should be a separately adjudicated contract change, not an
  incidental Task 2 patch.
- Preserve offline-only behavior and explicit device handling. Requested MPS
  must fail loudly when unavailable; no CPU fallback, remote fallback, download,
  or provider path belongs in this seam.
- Reuse existing test fixtures that create six processor assets, revision
  metadata, and `model.safetensors`. Add only focused RED/GREEN assertions for
  the contract gap; do not commit real model bytes or run real inference in this
  lane.

## Findings, risks, and non-claims

- The existing source contains a compatibility split: strict
  `validate_local_model()` requires a 40-hex revision, while
  `_validate_compat_identity()` intentionally permits non-hex fixture revisions.
  This is observable and should be preserved unless the Task 2 contract
  explicitly requires one revision grammar.
- `model_space._manifest_payload()` includes `created_at`, which is informational;
  generation and semantic-space identity remain deterministic and do not depend
  on this timestamp.
- The real pilot report records a model root, weights digest, processor digest,
  semantic-space/generation IDs, and runtime observations, but those are pilot
  evidence, not authorization to add model bytes or execute another real run.
- Runtime/model loading, MPS feasibility, full dependency availability, and
  real-source FVS completion are `NOT_OBSERVED` by this lane.
- No schema or artifact count was changed. No Task 2 RED contract was accepted,
  implemented, or certified here.

## Checks run

```text
AST_OK experiments/persistent_local_index/local_model.py
AST_OK experiments/persistent_local_index/model_space.py
AST_OK experiments/persistent_local_index/storage.py
AST_OK experiments/persistent_local_index/indexer.py
AST_OK experiments/persistent_local_index/cli.py
```

The intended focused pytest command was attempted with bytecode/cache writes
disabled, but this lane environment has no `pytest` module:

```text
/opt/homebrew/opt/python@3.14/bin/python3.14: No module named pytest
```

The post-check worktree remained clean before this memo write. No network,
model loader, media decoder, or external provider was invoked.

## Verdict

`COMPLETE_REVIEW_ONLY`: the existing local bundle, semantic-space, and
persistence seams are sufficient for a minimal Task 2 implementation. Integrate
only the smallest contract-driven wrapper/assertion after the parent integrates
the RED contract; retain model identity in the existing semantic-space manifest
and do not introduce a new bundle artifact or persistence owner.

candidate_files_changed=docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/d-bundle-impl.md
blockers=pytest unavailable; Task 2 RED contract not integrated in this base
details_persisted=YES
