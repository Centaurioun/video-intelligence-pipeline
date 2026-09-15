# Persistent Local Semantic Index v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an experimental local persistent semantic index that indexes authorized videos once, persists measured source-native temporal provenance plus SigLIP image embeddings and thumbnails, then answers repeated natural-language queries without reopening or re-embedding source video.

**Architecture:** Evolve the preserved single-video spike on a new experimental branch. Persist L2-normalized float32 vectors in an append-only fixed-width `vectors.f32` file, lifecycle/provenance in SQLite, semantic-space identity in `manifest.json`, and one small JPEG thumbnail per indexed sample. Ordinary query opens the committed vector prefix read-only, embeds text once with the frozen local SigLIP model and `padding="max_length"`, performs exact cosine search, and returns source/PTS/timebase/thumbnail provenance; it never decodes video or image-re-embeds indexed media.

**Tech Stack:** Python 3.14 historical local runtime, stdlib `sqlite3`, `fcntl`, `hashlib`, `json`, `pathlib`, `tempfile`, NumPy, PyTorch/MPS, Transformers/SigLIP, Pillow, FFmpeg/ffprobe, pytest.

**Spec:** `planning/persistent-local-semantic-index-v1:docs/superpowers/specs/2026-09-15-persistent-local-semantic-index-design.md`

## Global Constraints

- Implementation branch MUST start from `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`; do not implement on `main`, `controller/gate0/portfolio-v1`, or the planning branch.
- Suggested execution branch: `experiment/persistent-local-semantic-index-v1` in isolated worktree `/Users/yusuf/Repos/video-intelligence-pipeline-persistent-index`.
- Read the approved spec from `planning/persistent-local-semantic-index-v1` before Task 1; it is authority over this plan if wording differs.
- Preserve the proven one-pass sampler invariant: persisted sample pixels <-> same decoded frame <-> measured decoder/source-native PTS <-> recorded timebase. Never infer frame identity as `seconds * nominal_fps`.
- Preserve the confirmed SigLIP text contract `padding="max_length"`.
- Source media is read-only and immutable.
- No network, provider, cloud, model download, package install, CUDA, VideoToolbox, ANN/vector database, server, daemon, queue, scheduler, or UI.
- One writer only. Concurrent writer attempts fail closed.
- Query-time source-video decode is forbidden. Query-time image re-embedding is forbidden.
- Semantic timestamps are candidate retrieval evidence only, never exact edit boundaries.
- A semantic-space or sampling-policy change creates a new generation. Never mix generations.
- Use TDD for every persistent behavior change: RED -> verify intended failure -> minimal GREEN -> broader verification -> commit.
- Keep implementation under `experiments/persistent_local_index/`; do not widen Gate-0 governing contracts.
- Do not execute protected/archive-wide media. Real-media smoke on `/Users/yusuf/Movies/kolaj-1-uzun.mp4` requires a fresh explicit owner authorization after synthetic verification is complete.

---

## File Structure

Create the following focused experimental package:

```text
experiments/persistent_local_index/
  __init__.py
  model_space.py       # deterministic semantic-space + generation identity
  storage.py           # manifest, SQLite schema, writer lock, vector append/recovery
  media.py             # source hashing, stream probe, one-pass measured-PTS sampler, thumbnail conversion
  embedding.py         # frozen local SigLIP CPU/MPS load + batched image/text embeddings
  indexer.py           # discovery, digest reuse/change logic, staging, per-source commit/resume
  search.py            # read-only generation validation, memmap exact cosine, deterministic top-K
  cli.py               # `index` and `query` command surface
  tests/
    conftest.py
    test_model_space.py
    test_storage.py
    test_source_lifecycle.py
    test_media_pts.py
    test_indexer.py
    test_search.py
    test_cli_e2e.py
```

Do not delete or rewrite `experiments/single-video-semantic-spike/`; it remains preserved evidence and a reference implementation.

---

### Task 1: Semantic-space identity and generation manifest

**Files:**
- Create: `experiments/persistent_local_index/__init__.py`
- Create: `experiments/persistent_local_index/model_space.py`
- Create: `experiments/persistent_local_index/tests/test_model_space.py`

**Interfaces:**
- Produces:
  - `SemanticSpace` frozen dataclass
  - `GenerationSpec` frozen dataclass
  - `digest_file(path: Path) -> str`
  - `digest_processor_assets(model_root: Path) -> str`
  - `semantic_space_id(space: SemanticSpace) -> str`
  - `build_generation_spec(...) -> GenerationSpec`
  - `write_manifest(path: Path, spec: GenerationSpec, committed_rows: int) -> None`
  - `load_manifest(path: Path) -> dict[str, object]`
  - `validate_manifest_compatibility(manifest: Mapping[str, object], live: GenerationSpec) -> None`

- [ ] **Step 1: Write failing tests for deterministic `space_id` and fail-closed mismatch**

```python
# experiments/persistent_local_index/tests/test_model_space.py
from dataclasses import replace
import pytest
from persistent_local_index.model_space import SemanticSpace, semantic_space_id, assert_same_space


def _space():
    return SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract='padding=max_length',
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )


def test_space_id_is_deterministic_and_field_sensitive():
    a = _space()
    assert semantic_space_id(a) == semantic_space_id(a)
    assert semantic_space_id(a) != semantic_space_id(replace(a, processor_digest="changed"))


def test_space_mismatch_fails_closed_and_names_field():
    expected = _space()
    live = replace(expected, text_preprocessing_contract="padding=none")
    with pytest.raises(ValueError, match="text_preprocessing_contract"):
        assert_same_space(expected, live)
```

- [ ] **Step 2: Run the tests and verify RED**

Run:

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_model_space.py
```

Expected: collection/import failure because `persistent_local_index.model_space` does not exist yet. Create only empty package/module scaffolding if necessary, rerun, and require the behavioral tests to fail because the functions are absent/unimplemented.

- [ ] **Step 3: Implement the minimal immutable identity model**

Use canonical JSON built by `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False)` and SHA-256 of UTF-8 bytes. `SemanticSpace` fields are exactly those in the test. `GenerationSpec` adds:

```python
@dataclass(frozen=True)
class GenerationSpec:
    schema_version: int
    generation_id: str
    space: SemanticSpace
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
```

`sampling_interval_seconds` is exactly `4.5` for v1. Derive `generation_id` deterministically from `space_id + sampling-policy fields`, not from wall-clock time.

`digest_processor_assets()` hashes, in lexical filename order, the filename plus SHA-256 of every present required local processor/config asset from this allowlist:

```python
(
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
)
```

Missing required files raise `ValueError("PROCESSOR_ASSET_MISSING:<name>")`.

- [ ] **Step 4: Add manifest round-trip and mismatch tests**

Test that manifest write/load preserves all fields and that any of model identity, weights digest, processor digest, image preprocessing digest, text preprocessing contract, dimension, dtype, normalization, or sampling policy mismatch is rejected with the mismatched field named.

- [ ] **Step 5: Run Task 1 tests GREEN**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_model_space.py
```

Expected: all PASS.

- [ ] **Step 6: Commit Task 1**

```bash
git add experiments/persistent_local_index
git commit -m "feat(index): define persistent semantic-space identity"
```

---

### Task 2: SQLite lifecycle store, fixed-width vector file, and crash-tail recovery

**Files:**
- Create: `experiments/persistent_local_index/storage.py`
- Create: `experiments/persistent_local_index/tests/test_storage.py`

**Interfaces:**
- Consumes: `GenerationSpec` from Task 1.
- Produces:
  - `GenerationPaths`
  - `WriterLock`
  - `open_or_create_generation(index_root: Path, spec: GenerationSpec) -> GenerationPaths`
  - `connect_db(paths: GenerationPaths, *, readonly: bool = False) -> sqlite3.Connection`
  - `reconcile_vector_tail(paths: GenerationPaths, conn: sqlite3.Connection, row_width_bytes: int) -> None`
  - `append_source_segment(paths, conn, source_record, samples, normalized_vectors, staged_thumbnails) -> tuple[int, int]`
  - `read_committed_counts(conn) -> tuple[int, int]`

- [ ] **Step 1: Write failing schema/vector integrity tests**

The tests must establish these exact behaviors:

```python
def test_vector_tail_beyond_sqlite_commit_is_truncated_on_writer_resume(...):
    # commit two rows, append arbitrary extra bytes outside DB transaction,
    # run reconcile, expect physical file length == committed_vector_bytes.


def test_vector_file_shorter_than_committed_length_fails_closed(...):
    # DB says two rows committed; truncate file to one row; expect
    # ValueError("VECTOR_FILE_SHORTER_THAN_COMMITTED")


def test_second_writer_lock_fails_closed(...):
    # first WriterLock held; second nonblocking acquisition raises
    # RuntimeError("CONCURRENT_WRITER")
```

- [ ] **Step 2: Run tests and verify intended RED**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_storage.py
```

- [ ] **Step 3: Implement exact SQLite schema**

Use stdlib SQLite and create tables with these minimum columns:

```sql
CREATE TABLE generation_state (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    generation_id TEXT NOT NULL,
    schema_version INTEGER NOT NULL,
    space_id TEXT NOT NULL,
    sampling_policy_id TEXT NOT NULL,
    sampling_policy_version INTEGER NOT NULL,
    sampling_interval_seconds REAL NOT NULL,
    committed_row_count INTEGER NOT NULL,
    committed_vector_bytes INTEGER NOT NULL
);

CREATE TABLE source_objects (
    source_sha256 TEXT PRIMARY KEY,
    source_revision TEXT,
    size_bytes INTEGER NOT NULL,
    stream_index INTEGER NOT NULL,
    codec TEXT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    timebase_num INTEGER NOT NULL,
    timebase_den INTEGER NOT NULL,
    duration_seconds REAL,
    state TEXT NOT NULL CHECK (state IN ('IN_PROGRESS','COMPLETE','FAILED','SUPERSEDED')),
    row_start INTEGER,
    row_end INTEGER,
    indexed_at TEXT,
    active INTEGER NOT NULL CHECK (active IN (0,1))
);

CREATE TABLE source_locations (
    path TEXT PRIMARY KEY,
    source_sha256 TEXT NOT NULL REFERENCES source_objects(source_sha256),
    last_observed_size INTEGER NOT NULL,
    last_observed_mtime_ns INTEGER NOT NULL,
    last_observed_at TEXT NOT NULL
);

CREATE TABLE samples (
    row_id INTEGER PRIMARY KEY,
    source_sha256 TEXT NOT NULL REFERENCES source_objects(source_sha256),
    stream_index INTEGER NOT NULL,
    pts INTEGER NOT NULL,
    timebase_num INTEGER NOT NULL,
    timebase_den INTEGER NOT NULL,
    pts_time REAL NOT NULL,
    timestamp_human TEXT NOT NULL,
    thumbnail_relpath TEXT NOT NULL,
    active INTEGER NOT NULL CHECK (active IN (0,1))
);

CREATE INDEX samples_source_idx ON samples(source_sha256);
CREATE INDEX samples_active_idx ON samples(active, row_id);
CREATE INDEX source_locations_sha_idx ON source_locations(source_sha256);
```

Set `PRAGMA foreign_keys=ON`. Do not store dense vectors as SQLite BLOBs.

- [ ] **Step 4: Implement automatic writer lock with `fcntl.flock`**

`WriterLock` opens `<generation>/writer.lock` and uses `LOCK_EX | LOCK_NB`; the OS releases the lock automatically on process exit. Never delete the lock file as a concurrency protocol.

- [ ] **Step 5: Implement fixed-width vector reconciliation and append protocol**

For `float32[768]`, row width is `3072` bytes. Before any append:

1. read SQLite committed byte length;
2. physical file shorter -> fail closed;
3. physical file longer -> truncate to committed length and fsync;
4. append staged vector bytes and fsync;
5. only then start one SQLite transaction that inserts samples/source row range and advances committed row/byte counts;
6. if SQLite transaction fails, leave tail uncommitted; next writer reconciliation truncates it.

Validate vector array is finite, shape `[N, 768]`, dtype float32, and each row L2 norm is close to 1 before append.

- [ ] **Step 6: Add memmap committed-prefix test**

Test that readers expose exactly `committed_row_count` rows even when an uncommitted tail physically exists.

- [ ] **Step 7: Run Task 2 tests GREEN**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_storage.py
```

- [ ] **Step 8: Commit Task 2**

```bash
git add experiments/persistent_local_index/storage.py experiments/persistent_local_index/tests/test_storage.py
git commit -m "feat(index): add transactional local vector storage"
```

---

### Task 3: Proven one-pass measured-PTS sampler and retained thumbnails

**Files:**
- Create: `experiments/persistent_local_index/media.py`
- Create: `experiments/persistent_local_index/tests/test_media_pts.py`
- Read reference only: `experiments/single-video-semantic-spike/spike_runner.py`
- Read reference only: `experiments/single-video-semantic-spike/test_one_pass_sampler.py`

**Interfaces:**
- Produces:
  - `SourceIdentity`
  - `StreamInfo`
  - `SampledFrame`
  - `sha256_file(path: Path) -> str`
  - `probe_stream(video: Path) -> StreamInfo`
  - `sample_one_pass(video: Path, every_seconds: float, staging_dir: Path) -> list[SampledFrame]`
  - `make_thumbnail(src_png: Path, dst_jpg: Path, *, max_side: int = 160, quality: int = 70) -> None`

- [ ] **Step 1: Port the existing CFR/VFR/no-full-enumeration tests as RED against the new module**

Preserve the existing oracle structure: synthetic CFR and VFR media, full enumeration used only as test ground truth, and a subprocess spy asserting the new production sampler does not invoke full-frame `-show_frames` enumeration.

- [ ] **Step 2: Verify RED before implementation**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_media_pts.py
```

- [ ] **Step 3: Implement the new experimental media module by carrying forward the proven algorithm**

Use one sequential FFmpeg decode, `select` based on presentation time `t`, and `showinfo`-emitted `pts_time`. Convert observed `pts_time` to integer PTS using the probed source timebase and verify the round trip. Do not use ordinal/nominal-fps arithmetic.

`SampledFrame` must include:

```python
@dataclass(frozen=True)
class SampledFrame:
    pts: int
    pts_time: float
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    image_path: Path
```

- [ ] **Step 4: Add thumbnail tests**

Generate a known PNG and verify retained JPEG longest side <=160, nonzero file size, and RGB decodability. Thumbnail creation must not mutate the sampled PNG or source video.

- [ ] **Step 5: Run Task 3 tests GREEN**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_media_pts.py
```

- [ ] **Step 6: Commit Task 3**

```bash
git add experiments/persistent_local_index/media.py experiments/persistent_local_index/tests/test_media_pts.py
git commit -m "feat(index): preserve measured PTS in one-pass sampler"
```

---

### Task 4: Local SigLIP embedding seam for indexing and query

**Files:**
- Create: `experiments/persistent_local_index/embedding.py`
- Create: `experiments/persistent_local_index/tests/test_embedding.py`
- Reuse: `src/gate0/adapters/siglip_local.py`

**Interfaces:**
- Produces:
  - `LocalSiglipSession`
  - `load_session(model_root: Path, expected_weights_sha256: str, *, device: Literal['cpu','mps']) -> LocalSiglipSession`
  - `embed_images(session, image_paths: Sequence[Path], *, batch_size: int = 8) -> np.ndarray`
  - `embed_texts(session, texts: Sequence[str]) -> np.ndarray`
  - `l2_normalize(matrix: np.ndarray) -> np.ndarray`

- [ ] **Step 1: Write failing tests for normalization, MPS fail-loud behavior, and max-length text padding**

Use fakes for ordinary unit tests. The processor fake must record kwargs and the text test must assert `padding == "max_length"`. A requested MPS device with unavailable backend must raise `RuntimeError("MPS_REQUESTED_BUT_UNAVAILABLE")`; never silently fall back to CPU.

- [ ] **Step 2: Run tests RED**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_embedding.py
```

- [ ] **Step 3: Implement minimal session wrapper**

Load through the existing frozen local SigLIP adapter identity checks, then explicitly move model and processor tensors to the requested device in the experimental wrapper. Use `torch.inference_mode()`. For MPS timing/semantic use, synchronize only where required by tests/benchmarks, not after every row.

Image output and text output are returned as CPU `np.float32` matrices and L2-normalized before persistence/search.

- [ ] **Step 4: Run a bounded real-model compatibility test using only already-present local model assets**

No media is needed. Create one tiny synthetic PIL image in `/tmp`, embed it plus one text string on CPU and MPS (if available), verify finite shape `(1,768)` and same topological space via cosine agreement near 1. This is local-model execution, not archive execution.

- [ ] **Step 5: Run Task 4 tests GREEN**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_embedding.py
```

- [ ] **Step 6: Commit Task 4**

```bash
git add experiments/persistent_local_index/embedding.py experiments/persistent_local_index/tests/test_embedding.py
git commit -m "feat(index): add local SigLIP embedding session"
```

---

### Task 5: Incremental, duplicate-aware, restartable indexer

**Files:**
- Create: `experiments/persistent_local_index/indexer.py`
- Create: `experiments/persistent_local_index/tests/test_source_lifecycle.py`
- Create: `experiments/persistent_local_index/tests/test_indexer.py`

**Interfaces:**
- Consumes: Tasks 1-4.
- Produces:
  - `discover_inputs(input_path: Path) -> tuple[Path, ...]`
  - `index_inputs(input_path: Path, index_root: Path, spec: GenerationSpec, embedder: ImageEmbedder, *, device: str) -> IndexSummary`
  - `index_one_source(video: Path, generation: GenerationPaths, ...) -> SourceIndexResult`

- [ ] **Step 1: Write lifecycle RED tests using tiny fake media/embedder seams**

Required tests:

1. `unchanged digest -> skip decode/embed`
2. `same digest at second path -> reuse existing row range; no second image embed`
3. `changed bytes at same path -> append new source object/rows; path moves only after new object COMPLETE`
4. `old digest remains active if another location still points to it`
5. `old digest becomes inactive and all its samples inactive only when no active location references it`
6. `IN_PROGRESS source after interruption is redone; no partial rows searchable`
7. `source failure leaves previous COMPLETE sources valid`
8. `source SHA before/after indexing fixture remains identical`

Use injected fake sampler/embedder in these tests so they run quickly.

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=experiments:src pytest -q \
  experiments/persistent_local_index/tests/test_source_lifecycle.py \
  experiments/persistent_local_index/tests/test_indexer.py
```

- [ ] **Step 3: Implement deterministic discovery**

For a file input: index only that exact file. For a directory: recursively enumerate regular files with a small explicit video suffix allowlist (`.mp4`, `.mov`, `.m4v`, `.mkv`) sorted by UTF-8 path bytes. Do not follow symlinked directories. Do not search outside the authorized input root.

- [ ] **Step 4: Implement per-source staging and commit**

Each source gets `<generation>/staging/<sha256-or-random-attempt>/`. Stage PNGs/JPEGs and a temporary vector segment there. Only after sampler + thumbnails + embeddings succeed:

1. acquire `WriterLock`;
2. reconcile vector tail;
3. append vectors;
4. in one SQLite transaction insert samples, set source COMPLETE/range, advance committed counts, update source location, and update activity for any previous digest at that path;
5. publish thumbnails to `thumbs/<row_id>.jpg` with atomic `os.replace` where possible;
6. remove staging.

If thumbnail publication fails after vector/DB commit, retain COMPLETE vector/PTS evidence and report missing thumbnail; do not roll back source evidence by rewriting vector history.

- [ ] **Step 5: Implement duplicate reuse and source-change rules**

A COMPLETE matching source SHA reuses the existing row range. Update location association only. For path change to new digest, do not deactivate old digest until the new digest is COMPLETE and the location switch transaction succeeds. Recompute old-source activity based on remaining locations.

- [ ] **Step 6: Run Task 5 tests GREEN**

```bash
PYTHONPATH=experiments:src pytest -q \
  experiments/persistent_local_index/tests/test_source_lifecycle.py \
  experiments/persistent_local_index/tests/test_indexer.py
```

- [ ] **Step 7: Commit Task 5**

```bash
git add experiments/persistent_local_index/indexer.py \
        experiments/persistent_local_index/tests/test_source_lifecycle.py \
        experiments/persistent_local_index/tests/test_indexer.py
git commit -m "feat(index): add restartable incremental video indexing"
```

---

### Task 6: Read-only exact query engine with deterministic top-K

**Files:**
- Create: `experiments/persistent_local_index/search.py`
- Create: `experiments/persistent_local_index/tests/test_search.py`

**Interfaces:**
- Consumes: generation manifest/storage + text embedding session.
- Produces:
  - `SearchHit` frozen dataclass
  - `query_generation(index_root: Path, live_spec: GenerationSpec, texts: Sequence[str], text_embedder: TextEmbedder, *, top_k: int) -> dict[str, tuple[SearchHit, ...]]`
  - `exact_top_k(vectors: np.ndarray, query: np.ndarray, active_rows: Sequence[int], metadata: Mapping[int, SampleMeta], top_k: int) -> tuple[SearchHit, ...]`

- [ ] **Step 1: Write RED tests for exact search and query non-actions**

Required behaviors:

```python
def test_exact_top_k_masks_inactive_rows_and_breaks_ties_deterministically(...):
    # Equal scores tie by source_sha256 bytes, PTS/timebase rational, then row_id.


def test_query_rejects_semantic_space_mismatch_before_scoring(...):
    ...


def test_query_never_invokes_ffmpeg_or_video_decode(monkeypatch, ...):
    monkeypatch subprocess.run to raise AssertionError if called.


def test_query_never_calls_image_embedder(...):
    # Provide only a text embedder seam; no image embedding object exists in query API.


def test_missing_thumbnail_is_reported_without_source_decode(...):
    ...
```

- [ ] **Step 2: Verify RED**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_search.py
```

- [ ] **Step 3: Implement committed-prefix memmap exact cosine**

Vectors are already normalized. Normalize text query once, memory-map shape `(committed_rows, 768)`, score with one `matrix @ query` operation, then mask rows whose `samples.active=0` to negative infinity. Do not load vectors row-by-row from SQLite.

Deterministic tie key:

```python
(-score, source_sha256.encode("utf-8"), pts * timebase_num / timebase_den, row_id)
```

Do not compare timestamps by floating point if avoidable: represent temporal tie component as normalized rational `(pts * num, den)` or use cross multiplication in an explicit helper. Reuse the spirit of `src/gate0/ranking.py`: score first, then stable byte/rational identities.

- [ ] **Step 4: Return full provenance**

Each `SearchHit` includes:

```python
query: str
rank: int
score: float
row_id: int
source_path: str | None
source_sha256: str
pts: int
timebase_num: int
timebase_den: int
timestamp_human: str
thumbnail_path: str | None
thumbnail_status: str  # PRESENT / MISSING
```

- [ ] **Step 5: Run Task 6 tests GREEN**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_search.py
```

- [ ] **Step 6: Commit Task 6**

```bash
git add experiments/persistent_local_index/search.py experiments/persistent_local_index/tests/test_search.py
git commit -m "feat(index): add exact read-only semantic search"
```

---

### Task 7: Minimal `index` / `query` CLI and synthetic end-to-end proof

**Files:**
- Create: `experiments/persistent_local_index/cli.py`
- Create: `experiments/persistent_local_index/tests/conftest.py`
- Create: `experiments/persistent_local_index/tests/test_cli_e2e.py`
- Create: `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md`

**Interfaces:**
- Produces executable conceptual surfaces:

```text
python -m persistent_local_index.cli index \
  --input <video-or-directory> \
  --index-root <path> \
  --model-root <path> \
  --weights-sha256 <sha256> \
  --device mps|cpu

python -m persistent_local_index.cli query \
  --index-root <path> \
  --model-root <path> \
  --weights-sha256 <sha256> \
  --query <text> [--query <text> ...] \
  --top-k 5 \
  --device mps|cpu
```

- [ ] **Step 1: Write a synthetic E2E RED test**

Generate two tiny local videos with FFmpeg in a temporary directory (for example, clearly different solid/shape scenes). The test must:

1. index both videos once;
2. capture committed row count/vector SHA or length;
3. run two text queries through a deterministic fake text/image embedding seam for mechanical E2E;
4. run query twice and assert the second query run does not invoke FFmpeg and does not mutate vector/SQLite files;
5. rerun `index` unchanged and assert no additional rows are appended;
6. duplicate one source file under another path and assert row reuse;
7. replace one path's bytes and assert new rows append while historical rows remain physically present.

- [ ] **Step 2: Verify RED**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_cli_e2e.py
```

- [ ] **Step 3: Implement minimal argparse CLI**

No daemon/server. Output machine-readable JSON summary to stdout. `query` supports repeated `--query`. `index` uses fixed v1 sampling interval 4.5 s; do not expose per-source sampling knobs.

- [ ] **Step 4: Run full experimental test suite**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests
```

Expected: all PASS.

- [ ] **Step 5: Run the inherited spike regression oracles**

```bash
PYTHONPATH=src pytest -q \
  experiments/single-video-semantic-spike/test_text_padding_regression.py \
  experiments/single-video-semantic-spike/test_one_pass_sampler.py
```

Expected: all PASS. If fixture prerequisites for `/tmp/opt_media` are absent, recreate only the same tiny synthetic CFR/VFR fixtures used by the spike; do not substitute a different oracle silently.

- [ ] **Step 6: Run one local-model synthetic smoke**

Using only generated synthetic media, existing frozen model assets, and the already-present historical runtime, run `index` with the real SigLIP/MPS path, then `query` that index with one or two text queries. Verify:

- no network/download;
- index artifacts are created;
- query runs without FFmpeg/video decode;
- query runs without image re-embedding;
- result rows contain source digest + measured PTS/timebase + thumbnail;
- source media SHA remains unchanged.

Do not claim semantic quality from synthetic scenes.

- [ ] **Step 7: Write the experimental evidence record**

`docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md` must compartmentalize:

- what was implemented;
- tests run and exact counts;
- failures encountered and fixes;
- storage layout;
- semantic-space identity values;
- crash/restart behavior verified;
- duplicate/change behavior verified;
- synthetic local-model smoke result;
- measured synthetic query latency if observed;
- explicit non-claims;
- real-media run status = `NOT_EXECUTED_PENDING_OWNER_AUTHORIZATION`;
- branch/head SHA.

Do not rewrite the earlier single-video findings document; link to it.

- [ ] **Step 8: Verification-before-completion**

Freshly rerun:

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests
```

Then inspect:

```bash
git status --short
git diff <implementation-base-sha>...HEAD --stat
```

Verify no change to `controller/gate0/portfolio-v1`, no canonical-main code mutation, no model/media files added to Git, and no index artifacts accidentally tracked.

- [ ] **Step 9: Commit Task 7**

```bash
git add experiments/persistent_local_index docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md
git commit -m "feat(index): complete persistent local semantic index prototype"
```

- [ ] **Step 10: Push the experimental branch for preservation**

Push only `experiment/persistent-local-semantic-index-v1` non-force, then fresh-fetch and verify local SHA == remote SHA.

Do not merge to `main`.

- [ ] **Step 11: STOP at the real-media authorization gate**

Terminal disposition after successful synthetic/local-model verification:

```text
PERSISTENT_LOCAL_INDEX_READY_FOR_OWNER_REAL_MEDIA_SMOKE
```

Required next action:

```text
OWNER_EXPLICITLY_AUTHORIZES_EXACT_REAL_VIDEO_OR_DIRECTORY_FOR_INDEXING
```

Do not index `/Users/yusuf/Movies/kolaj-1-uzun.mp4` or any archive media in this plan execution without a fresh explicit authorization after this stop.

---

## Plan Self-Review Checklist

Before execution begins, the executor must re-read the approved spec and confirm:

- Every spec requirement is mapped to one of Tasks 1-7.
- There are no `TODO`, `TBD`, or implementation placeholders in the plan.
- `SemanticSpace`, `GenerationSpec`, `GenerationPaths`, `SampledFrame`, and `SearchHit` names are used consistently across tasks.
- Dense vectors never enter SQLite BLOB storage.
- Query has no source-video decode or image-embedding dependency.
- Mismatch handling is fail-closed.
- Duplicate-byte reuse and changed-path behavior preserve historical rows correctly.
- VFR correctness is proven using observed PTS, not nominal FPS.
- The implementation branch is experimental and isolated from Gate authority.

## Execution Handoff

Recommended execution mode: **Inline Execution in the existing Gate-0 DeepSeek Harness session**, because that session already owns the local historical runtime/model paths and the preserved single-video spike context. Use Superpowers `executing-plans`, task-by-task with checkpoints; do not spawn child agents unless the repository's verified model policy can be satisfied.

The executor must create an isolated worktree/branch from the preserved spike head before Task 1 and must read both the approved spec and this plan from `planning/persistent-local-semantic-index-v1`.