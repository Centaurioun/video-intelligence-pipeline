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
    test_embedding.py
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
  - `assert_same_space(expected: SemanticSpace, live: SemanticSpace) -> None`
  - `build_generation_spec(space: SemanticSpace, *, sampling_interval_seconds: float = 4.5) -> GenerationSpec`
  - `write_manifest(path: Path, spec: GenerationSpec, committed_rows: int) -> None`
  - `load_manifest(path: Path) -> dict[str, object]`
  - `validate_manifest_compatibility(manifest: Mapping[str, object], live: GenerationSpec) -> None`

`SemanticSpace` fields are exactly:

```python
@dataclass(frozen=True)
class SemanticSpace:
    model_identity: str
    frozen_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    text_preprocessing_contract: str
    embedding_dim: int
    dtype: str
    normalization: str
```

`GenerationSpec` fields are exactly:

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

- [ ] **Step 1: Write failing tests for deterministic `space_id` and fail-closed mismatch**

```python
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
        text_preprocessing_contract="padding=max_length",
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

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_model_space.py
```

Expected: first import/module failure until empty scaffolding exists, then behavioral failure because identity functions are absent. Do not count a typo/setup error as RED.

- [ ] **Step 3: Implement minimal immutable identity model**

Use canonical JSON built by `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False)` and SHA-256 of UTF-8 bytes. Derive `generation_id` deterministically from `space_id` plus sampling-policy fields, not wall-clock time.

`build_generation_spec()` fixes v1 values:

```python
schema_version = 1
sampling_policy_id = "coarse-pts-4.5s"
sampling_policy_version = 1
selected_stream_policy = "first-video-stream"
```

`digest_processor_assets()` hashes, in lexical filename order, the filename plus SHA-256 of every required local processor/config asset from this allowlist:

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

Missing files raise `ValueError("PROCESSOR_ASSET_MISSING:<name>")`. `image_preprocessing_digest` is the SHA-256 of `preprocessor_config.json`. The text preprocessing contract string is exactly `padding=max_length`.

- [ ] **Step 4: Add manifest round-trip and mismatch tests**

Test that manifest write/load preserves all fields and that any model identity, weights digest, processor digest, image preprocessing digest, text preprocessing contract, dimension, dtype, normalization, or sampling-policy mismatch is rejected with the mismatched field named.

- [ ] **Step 5: Run Task 1 tests GREEN**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_model_space.py
```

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

```python
@dataclass(frozen=True)
class GenerationPaths:
    root: Path
    manifest: Path
    database: Path
    vectors: Path
    thumbs: Path
    staging: Path
    lock: Path

@dataclass(frozen=True)
class PersistedSample:
    pts: int
    timebase_num: int
    timebase_den: int
    pts_time: float
    timestamp_human: str
    thumbnail_stage_path: Path
```

Functions:

```python
open_or_create_generation(index_root: Path, spec: GenerationSpec) -> GenerationPaths
connect_db(paths: GenerationPaths, *, readonly: bool = False) -> sqlite3.Connection
reconcile_vector_tail(paths: GenerationPaths, conn: sqlite3.Connection, row_width_bytes: int) -> None
read_committed_counts(conn: sqlite3.Connection) -> tuple[int, int]
append_source_segment(
    paths: GenerationPaths,
    conn: sqlite3.Connection,
    *,
    source_sha256: str,
    source_metadata: Mapping[str, object],
    samples: Sequence[PersistedSample],
    normalized_vectors: np.ndarray,
) -> tuple[int, int]
```

`WriterLock(paths.lock)` is a context manager.

- [ ] **Step 1: Write failing schema/vector integrity tests**

Required tests:

```python
def test_vector_tail_beyond_sqlite_commit_is_truncated_on_writer_resume(...): ...
def test_vector_file_shorter_than_committed_length_fails_closed(...): ...
def test_second_writer_lock_fails_closed(...): ...
def test_reader_memmaps_only_sqlite_committed_prefix(...): ...
```

Also test that SQLite `generation_state` is the authority for committed row/byte counts. `manifest.json` mirrors `committed_rows` and is refreshed atomically after successful commits; a lower manifest mirror may be repaired by the next writer, but a manifest count larger than SQLite must fail closed as inconsistent state.

- [ ] **Step 2: Run tests and verify intended RED**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_storage.py
```

- [ ] **Step 3: Implement exact SQLite schema**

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

Set `PRAGMA foreign_keys=ON`. Dense vectors never enter SQLite BLOB storage.

- [ ] **Step 4: Implement automatic writer lock with `fcntl.flock`**

Open `<generation>/writer.lock`; acquire `LOCK_EX | LOCK_NB`; second writer raises `RuntimeError("CONCURRENT_WRITER")`. Keep the lock file; OS process exit releases the lock.

- [ ] **Step 5: Implement fixed-width vector reconciliation and append**

For float32[768], row width is `3072` bytes. Before append:

1. read SQLite committed bytes;
2. physical file shorter -> `ValueError("VECTOR_FILE_SHORTER_THAN_COMMITTED")`;
3. physical file longer -> truncate to committed bytes and fsync;
4. validate `normalized_vectors` is finite, shape `[N,768]`, dtype float32, each row norm close to 1;
5. append bytes and fsync;
6. start one SQLite transaction inserting sample provenance/source row range and advancing committed counts;
7. after DB commit, atomically rewrite manifest mirror with the new committed row count.

If DB commit fails, the appended bytes remain uncommitted tail and are truncated by the next writer reconciliation.

- [ ] **Step 6: Run Task 2 tests GREEN**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_storage.py
```

- [ ] **Step 7: Commit Task 2**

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

```python
@dataclass(frozen=True)
class StreamInfo:
    stream_index: int
    codec: str
    width: int
    height: int
    timebase_num: int
    timebase_den: int
    duration_seconds: float | None

@dataclass(frozen=True)
class SampledFrame:
    pts: int
    pts_time: float
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    image_path: Path
```

Functions:

```python
sha256_file(path: Path) -> str
probe_stream(video: Path) -> StreamInfo
sample_one_pass(video: Path, every_seconds: float, staging_dir: Path) -> list[SampledFrame]
make_thumbnail(src_png: Path, dst_jpg: Path, *, max_side: int = 160, quality: int = 70) -> None
```

- [ ] **Step 1: Port existing CFR/VFR/no-full-enumeration tests as RED against the new module**

Preserve the prior oracle: synthetic CFR and VFR media; full enumeration used only inside the test as ground truth; subprocess spy asserting production sampler never invokes full-frame `-show_frames`.

- [ ] **Step 2: Verify RED**

```bash
PYTHONPATH=experiments pytest -q experiments/persistent_local_index/tests/test_media_pts.py
```

- [ ] **Step 3: Carry forward the proven one-pass algorithm**

Use one sequential FFmpeg decode, `select` based on presentation time `t`, and `showinfo`-emitted `pts_time`. Convert observed `pts_time` to integer PTS with the probed source timebase and verify round trip. Never use ordinal/nominal-fps arithmetic.

- [ ] **Step 4: Add thumbnail tests**

Generate a known PNG and verify retained JPEG longest side <=160, nonzero size, RGB decodability, and source/sample PNG remains byte-identical.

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

```python
@dataclass
class LocalSiglipSession:
    adapter: LocalSiglipEmbeddingAdapter
    device: str
    dimension: int

load_session(model_root: Path, expected_weights_sha256: str, *, device: str) -> LocalSiglipSession
embed_images(session: LocalSiglipSession, image_paths: Sequence[Path], *, batch_size: int = 8) -> np.ndarray
embed_texts(session: LocalSiglipSession, texts: Sequence[str]) -> np.ndarray
l2_normalize(matrix: np.ndarray) -> np.ndarray
```

- [ ] **Step 1: Write failing tests for normalization, MPS fail-loud behavior, and max-length text padding**

Use fakes for unit tests. Processor fake records kwargs and text test asserts `padding == "max_length"`. Requested MPS with unavailable backend raises `RuntimeError("MPS_REQUESTED_BUT_UNAVAILABLE")`; never silently fall back.

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_embedding.py
```

- [ ] **Step 3: Implement minimal session wrapper**

Load through existing local SigLIP asset/digest checks, move model and processor tensors to requested device in this experimental wrapper, use `torch.inference_mode()`, return CPU `np.float32` matrices, and L2-normalize outputs before persistence/search.

- [ ] **Step 4: Run bounded already-present real-model compatibility smoke**

Create one synthetic PIL image in `/tmp`; embed it plus one text string on CPU and MPS (if available); verify finite `(1,768)` outputs and CPU/MPS corresponding-vector cosine near 1. No source video, network, download, or provider call.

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

```python
@dataclass(frozen=True)
class SourceIndexResult:
    path: str
    source_sha256: str
    disposition: str  # INDEXED / SKIPPED_UNCHANGED / REUSED_DUPLICATE / FAILED
    row_start: int | None
    row_end: int | None
    error: str | None

@dataclass(frozen=True)
class IndexSummary:
    generation_id: str
    indexed: int
    skipped: int
    reused: int
    failed: int
    results: tuple[SourceIndexResult, ...]

discover_inputs(input_path: Path) -> tuple[Path, ...]
index_inputs(
    input_path: Path,
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
) -> IndexSummary
index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
) -> SourceIndexResult
```

The real CLI supplies `image_embedder` as a closure around `LocalSiglipSession`; tests inject deterministic fakes.

- [ ] **Step 1: Write lifecycle RED tests**

Required tests:

1. unchanged digest -> skip sampler/embedder;
2. same digest at second path -> reuse row range, no second image embedding;
3. changed bytes at same path -> append new source/rows, location moves only after new source COMPLETE;
4. old digest remains active while another location references it;
5. old digest becomes `SUPERSEDED`, and its samples inactive, only when no location references it;
6. stale `IN_PROGRESS` source is redone and exposes no partial searchable rows;
7. per-source failure leaves earlier COMPLETE sources valid;
8. source bytes are unchanged before/after fixture indexing.

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=experiments:src pytest -q \
  experiments/persistent_local_index/tests/test_source_lifecycle.py \
  experiments/persistent_local_index/tests/test_indexer.py
```

- [ ] **Step 3: Implement deterministic authorized discovery**

For file input, index only that exact file. For directory input, recursively enumerate regular files with allowlist `.mp4`, `.mov`, `.m4v`, `.mkv`, sorted by UTF-8 path bytes. Do not follow symlinked directories and never search outside the supplied input root.

- [ ] **Step 4: Hold one `WriterLock` for the entire indexing invocation**

This is v1's exclusive-writer contract. Within that lock, repair stale tail/state before processing sources. Expensive decoding/embedding remains serial in v1; no parallel writer or append pipeline is introduced.

- [ ] **Step 5: Implement explicit IN_PROGRESS lifecycle and per-source staging**

Before expensive work, record/refresh the new source object as `IN_PROGRESS` without moving an existing path association away from its currently COMPLETE digest. Stage PNGs/JPEGs and a temporary vector segment under `<generation>/staging/<attempt>/`.

Only after sampling, thumbnails, and embeddings succeed:

1. reconcile vector tail;
2. append vector bytes and fsync;
3. in one SQLite transaction insert samples, set new source COMPLETE/range, advance committed counts, move/update the source location, and recompute activity of the old digest at that path;
4. atomically refresh manifest committed-row mirror;
5. publish thumbnails to `thumbs/<row_id>.jpg` using `os.replace` where possible;
6. remove staging.

If thumbnail publication fails after the vector/DB commit, the source remains COMPLETE; missing thumbnail is reported as cache loss, not evidence rollback.

- [ ] **Step 6: Implement duplicate reuse and source-change rules**

A COMPLETE matching source SHA reuses existing rows and only upserts location. When a path changes to a new digest, old rows are deactivated only if no remaining source location references the old digest.

- [ ] **Step 7: Run Task 5 tests GREEN**

```bash
PYTHONPATH=experiments:src pytest -q \
  experiments/persistent_local_index/tests/test_source_lifecycle.py \
  experiments/persistent_local_index/tests/test_indexer.py
```

- [ ] **Step 8: Commit Task 5**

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
- Produces:

```python
@dataclass(frozen=True)
class SampleMeta:
    row_id: int
    source_sha256: str
    source_path: str | None
    pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    active: bool

@dataclass(frozen=True)
class SearchHit:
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
    thumbnail_status: str

exact_top_k(
    vectors: np.ndarray,
    query: np.ndarray,
    metadata: Mapping[int, SampleMeta],
    top_k: int,
) -> tuple[SearchHit, ...]

query_generation(
    index_root: Path,
    live_spec: GenerationSpec,
    texts: Sequence[str],
    text_embedder: Callable[[Sequence[str]], np.ndarray],
    *,
    top_k: int,
) -> dict[str, tuple[SearchHit, ...]]
```

- [ ] **Step 1: Write RED tests for exact search and query non-actions**

Required tests:

```python
def test_exact_top_k_masks_inactive_rows_and_breaks_ties_deterministically(...): ...
def test_query_rejects_semantic_space_mismatch_before_scoring(...): ...
def test_query_never_invokes_ffmpeg_or_video_decode(monkeypatch, ...): ...
def test_query_api_has_no_image_embedder_dependency(...): ...
def test_missing_thumbnail_is_reported_without_source_decode(...): ...
def test_manifest_commit_count_larger_than_sqlite_fails_closed(...): ...
```

- [ ] **Step 2: Verify RED**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_search.py
```

- [ ] **Step 3: Implement committed-prefix memmap exact cosine**

SQLite `generation_state` is authoritative for committed rows/bytes. Validate physical vector length >= committed bytes and divisible by row width. Memory-map only shape `(committed_rows, 768)`. Manifest semantic identity must match `live_spec`; if its mirrored committed row count is lower than SQLite, treat it as a stale mirror and continue read-only from SQLite while reporting status; if manifest mirror is greater than SQLite, fail closed.

Vectors and text are L2-normalized, so score is one `matrix @ query` operation. Inactive rows receive `-inf` and cannot win.

- [ ] **Step 4: Implement deterministic total ordering without float timestamps**

Primary key: descending score. Tie key after equal score:

```text
source_sha256 UTF-8 bytes
normalized rational PTS time as (numerator, denominator)
row_id
```

Normalize rational `pts * timebase_num / timebase_den` by gcd, and compare rationals exactly by cross multiplication or `fractions.Fraction`. This follows the deterministic-ranking spirit of `src/gate0/ranking.py` without importing Gate-0 representation contracts into the experiment.

- [ ] **Step 5: Return full provenance**

`SearchHit` fields are exactly the dataclass above. Missing thumbnail returns `thumbnail_status="MISSING"`; query never decodes source to repair it.

- [ ] **Step 6: Run Task 6 tests GREEN**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_search.py
```

- [ ] **Step 7: Commit Task 6**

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

- [ ] **Step 1: Write synthetic E2E RED test**

Generate two tiny local videos with FFmpeg in a temporary directory. With deterministic fake embedding closures, test:

1. index both once;
2. capture committed row count/vector length;
3. query twice and assert neither query invokes FFmpeg or mutates vector/SQLite files;
4. rerun index unchanged and assert no rows appended;
5. duplicate one source under another path and assert row reuse;
6. replace one path's bytes and assert new rows append while historical rows remain physical and old activity follows location-reference rules.

- [ ] **Step 2: Verify RED**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests/test_cli_e2e.py
```

- [ ] **Step 3: Implement minimal argparse CLI**

No daemon/server. JSON summary to stdout. `query` supports repeated `--query`. `index` uses fixed v1 interval 4.5 s; no per-source sampling knob.

The CLI builds the live `GenerationSpec` from local model/config digests. `index` creates/resumes the matching generation. `query` opens only the matching generation and fails closed on identity mismatch.

- [ ] **Step 4: Run full experimental test suite**

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests
```

- [ ] **Step 5: Run inherited spike regression oracles**

```bash
PYTHONPATH=src pytest -q \
  experiments/single-video-semantic-spike/test_text_padding_regression.py \
  experiments/single-video-semantic-spike/test_one_pass_sampler.py
```

If `/tmp/opt_media` fixture prerequisites are absent, recreate only the same tiny synthetic CFR/VFR fixtures; do not silently weaken/change the oracle.

- [ ] **Step 6: Run one local-model synthetic smoke**

Using only generated synthetic media, existing frozen model assets, and historical runtime, run real `index` with SigLIP/MPS then real `query` with one or two text strings. Verify:

- no network/download/provider;
- persistent artifacts created;
- query invokes no FFmpeg/video decode;
- query invokes no image re-embedding;
- hits contain source digest + measured PTS/timebase + thumbnail;
- source synthetic media SHA unchanged.

Do not claim semantic quality from synthetic scenes.

- [ ] **Step 7: Write experimental evidence record**

`docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md` must compartmentalize:

- implementation summary;
- exact tests/commands/counts;
- failures and fixes;
- storage layout and identities;
- crash/restart evidence;
- duplicate/change evidence;
- synthetic local-model smoke;
- any measured synthetic query latency;
- advantages/disadvantages observed;
- explicit non-claims;
- real-media run status `NOT_EXECUTED_PENDING_OWNER_AUTHORIZATION`;
- branch/head SHA.

Link the earlier single-video findings document; do not rewrite it.

- [ ] **Step 8: Verification-before-completion**

Freshly rerun:

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests
```

Then inspect:

```bash
git status --short
git diff 0c14fce1fa979d466292fbd5cfd1e876bfacee92...HEAD --stat
```

Verify no controller/main mutation, no model/media/index artifact accidentally tracked, and all changed paths are within the experimental package/evidence record plus the inherited one-line SigLIP padding fix already present in the base spike.

- [ ] **Step 9: Commit Task 7**

```bash
git add experiments/persistent_local_index docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md
git commit -m "feat(index): complete persistent local semantic index prototype"
```

- [ ] **Step 10: Push experimental branch for preservation**

Push only `experiment/persistent-local-semantic-index-v1` non-force; fresh-fetch and verify local SHA == remote SHA. Do not merge to `main`.

- [ ] **Step 11: STOP at real-media authorization gate**

Terminal disposition:

```text
PERSISTENT_LOCAL_INDEX_READY_FOR_OWNER_REAL_MEDIA_SMOKE
```

Required next action:

```text
OWNER_EXPLICITLY_AUTHORIZES_EXACT_REAL_VIDEO_OR_DIRECTORY_FOR_INDEXING
```

Do not index `/Users/yusuf/Movies/kolaj-1-uzun.mp4` or archive media without fresh authorization after this stop.

---

## Plan Self-Review Result

Self-review completed before execution handoff:

- **Spec coverage:** Tasks 1-7 cover generation identity, vector/SQLite persistence, writer exclusivity, measured PTS, thumbnails, local embeddings, duplicate/change lifecycle, restartability, exact query, CLI, synthetic E2E, evidence recording, and the real-media authorization stop.
- **Placeholder scan:** no `TODO`, `TBD`, “implement later”, or undefined generic error-handling steps remain.
- **Type consistency:** `SemanticSpace`, `GenerationSpec`, `GenerationPaths`, `PersistedSample`, `StreamInfo`, `SampledFrame`, `LocalSiglipSession`, `SourceIndexResult`, `IndexSummary`, `SampleMeta`, and `SearchHit` are each defined before downstream use; embedding seams are explicit `Callable` signatures.
- **Authority check:** execution is isolated from `main` and Gate controllers; approved design remains on the planning branch; implementation base is the preserved working spike.
- **Temporal check:** VFR correctness remains observed-PTS based; no nominal-FPS frame inference is introduced.
- **Query non-action check:** query surface has text embedding only; no source-video decode or image embedding dependency.

## Execution Handoff

Recommended execution mode: **Inline Execution in the existing Gate-0 DeepSeek Harness session**, because that session already owns the local historical runtime/model paths and the preserved single-video spike context. Use Superpowers `executing-plans` task-by-task with checkpoints. Do not spawn child agents unless the repository's verified child-model policy can be satisfied.

Before Task 1, create the isolated execution worktree/branch from `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`, then read both the approved spec and this plan from `planning/persistent-local-semantic-index-v1`.