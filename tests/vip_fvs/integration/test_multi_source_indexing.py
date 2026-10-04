"""Focused contract tests for explicit-manifest multi-source indexing.

All source bytes in this module are generated fixtures.  The fake engine makes
ordering, authorization, digest checks, reuse, and isolation observable without
loading a model or invoking a media decoder.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


def _entry(path: Path, revision: str, payload: bytes) -> SourceManifestEntry:
    digest = hashlib.sha256(payload).hexdigest()
    return SourceManifestEntry(
        revision_id=revision,
        content_id=f"content-{revision}",
        source_path=path,
        source_sha256=digest,
        selected_stream_index=0,
        selection_source="generated-fixture",
        inventory_digest="1" * 64,
        policy_decision_ref="discovery-policy-fixture",
        custody_state="PRESERVED",
    )


def _manifest(entries: tuple[SourceManifestEntry, ...]) -> MultiSourceManifest:
    # The orchestrator contract treats this as an already-validated manifest;
    # its digest is a deterministic stand-in for these orchestration tests.
    return MultiSourceManifest(entries=entries, manifest_digest="2" * 64)


class _Engine:
    def __init__(self, outcomes=None):
        self.calls = []
        self.outcomes = outcomes or {}

    def build_generation_spec(self, space):
        self.calls.append(("build", space))
        return SimpleNamespace(generation_id="generation-fixture", space_id="space-fixture")

    def index_source(self, input_path, index_root, spec, image_embedder):
        self.calls.append(("index", Path(input_path)))
        outcome = self.outcomes.get(Path(input_path))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome or SimpleNamespace(
            path=str(input_path),
            source_sha256=hashlib.sha256(Path(input_path).read_bytes()).hexdigest(),
            disposition="INDEXED",
            row_start=0, row_end=1, error=None,
        )

    def query(self, *args, **kwargs):
        pytest.fail("multi-source indexing must not query")


def _api():
    try:
        from vip_fvs.multi_source_index import index_multi_source_manifest
    except ModuleNotFoundError as exc:
        if exc.name == "vip_fvs.multi_source_index":
            pytest.fail("required multi-source indexing entrypoint is not implemented")
        raise
    return index_multi_source_manifest


def test_multi_source_index_entrypoint_exists():
    assert callable(_api())


def _invoke(manifest, engine, index_root, authorizer, *, space=None):
    return _api()(
        manifest,
        index_root=index_root,
        engine=engine,
        semantic_space=space or object(),
        image_embedder=lambda paths: pytest.fail("fake engine should not embed"),
        authorize_source=authorizer,
    )


def test_multi_source_index_processes_exact_manifest_order_only(tmp_path: Path):
    first = tmp_path / "first.bin"
    second = tmp_path / "second.bin"
    extra = tmp_path / "not-in-manifest.bin"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    extra.write_bytes(b"must not be discovered")
    entries = tuple(sorted((_entry(first, "rev-a", b"first"), _entry(second, "rev-b", b"second")), key=lambda e: e.revision_id))
    engine = _Engine()
    authorizations = []

    _invoke(_manifest(entries), engine, tmp_path / "index", lambda entry: authorizations.append(entry.revision_id) or True)

    assert authorizations == [entry.revision_id for entry in entries]
    assert [path for kind, path in engine.calls if kind == "index"] == [entry.source_path for entry in entries]
    assert extra not in [path for kind, path in engine.calls if kind == "index"]


def test_multi_source_index_requires_explicit_authorizer_before_source_read_or_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    source = tmp_path / "source.bin"
    source.write_bytes(b"generated")
    entry = _entry(source, "rev-a", b"generated")
    engine = _Engine()

    with pytest.raises((TypeError, ValueError), match="authoriz|authorization"):
        _api()(
            _manifest((entry,)), index_root=tmp_path / "index", engine=engine,
            semantic_space=object(), image_embedder=lambda paths: None,
        )
    assert engine.calls == []

    from vip_fvs import multi_source_index

    digest_calls = []
    original_digest = multi_source_index._digest_file

    def observe_digest(path):
        digest_calls.append(Path(path))
        return original_digest(Path(path))

    monkeypatch.setattr(multi_source_index, "_digest_file", observe_digest)
    result = _invoke(_manifest((entry,)), engine, tmp_path / "index", lambda _entry: False)

    assert engine.calls == []
    assert digest_calls == []
    assert not [call for call in engine.calls if call[0] == "index"]
    assert result.results[0].disposition in {"REFUSED", "FAILED"}
    assert result.generation_id is None
    assert result.space_id is None


def test_mutation_after_wrapper_precheck_refuses_before_index_persistence(tmp_path: Path):
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace

    source = tmp_path / "source.mp4"
    authorized_bytes = b"manifest-authorized-generated-fixture"
    changed_bytes = b"changed-after-wrapper-precheck"
    source.write_bytes(authorized_bytes)
    entry = _entry(source, "rev-a", authorized_bytes)
    index_root = tmp_path / "index"

    class MutatingEngine(PersistentLocalSemanticIndexEngine):
        def build_generation_spec(self, space):
            # The expected bytes are checked before engine setup is requested.
            return super().build_generation_spec(space)

        def index_source(self, input_path, root, spec, image_embedder):
            # This runs after the wrapper's digest check and immediately before
            # the real engine's authoritative ingestion boundary.
            source.write_bytes(changed_bytes)
            return super().index_source(input_path, root, spec, image_embedder)

    space = SemanticSpace(
        model_identity="synthetic-test",
        frozen_revision="synthetic-revision",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="synthetic-contract",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    engine = MutatingEngine()

    result = _api()(
        _manifest((entry,)),
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=lambda _paths: pytest.fail("changed bytes must not reach embedding"),
        authorize_source=lambda _entry: True,
    )

    assert source.read_bytes() == changed_bytes
    assert result.results[0].disposition == "REFUSED"
    assert result.results[0].error == "SOURCE_DIGEST_MISMATCH_BEFORE_INDEX"
    assert result.results[0].row_start is None
    assert result.results[0].row_end is None
    assert not index_root.exists(), "digest refusal must precede generation/index persistence"


def test_indexer_refuses_locator_change_after_snapshot_without_persisting_source_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    import numpy as np

    from persistent_local_index import indexer as indexer_module
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.storage import connect_db, open_or_create_generation, read_committed_counts
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace

    source = tmp_path / "source.mp4"
    authorized_bytes = b"manifest-authorized-snapshot"
    changed_bytes = b"changed-after-engine-snapshot"
    source.write_bytes(authorized_bytes)
    entry = _entry(source, "rev-a", authorized_bytes)
    index_root = tmp_path / "index"
    embedded_payloads = []

    def probe_stream(snapshot):
        assert Path(snapshot).read_bytes() == authorized_bytes
        return StreamInfo(0, "synthetic", 16, 16, 1, 1, 1.0)

    def sample_one_pass(snapshot, _interval, frames_dir):
        frame = Path(frames_dir) / "000000.png"
        frame.parent.mkdir(parents=True, exist_ok=True)
        payload = Path(snapshot).read_bytes()
        frame.write_bytes(payload)
        return [SampledFrame(0, 0.0, 1, 1, "00:00:00.000", frame)]

    def make_thumbnail(frame, thumbnail, **_kwargs):
        thumbnail.parent.mkdir(parents=True, exist_ok=True)
        thumbnail.write_bytes(Path(frame).read_bytes())

    monkeypatch.setattr(indexer_module, "probe_stream", probe_stream)
    monkeypatch.setattr(indexer_module, "sample_one_pass", sample_one_pass)
    monkeypatch.setattr(indexer_module, "make_thumbnail", make_thumbnail)
    original_open_generation = indexer_module.open_or_create_generation

    def mutate_locator_after_snapshot(root, spec):
        source.write_bytes(changed_bytes)
        return original_open_generation(root, spec)

    monkeypatch.setattr(indexer_module, "open_or_create_generation", mutate_locator_after_snapshot)

    def embedder(paths):
        embedded_payloads.extend(Path(path).read_bytes() for path in paths)
        vectors = np.zeros((len(paths), 768), dtype=np.float32)
        vectors[:, 0] = 1.0
        return vectors

    space = SemanticSpace(
        model_identity="synthetic-test",
        frozen_revision="synthetic-revision",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="synthetic-contract",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    spec = build_generation_spec(space)
    result = _api()(
        _manifest((entry,)),
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=embedder,
        authorize_source=lambda _entry: True,
    )

    assert result.results[0].disposition == "FAILED"
    assert result.results[0].source_sha256 == entry.source_sha256
    assert embedded_payloads == [authorized_bytes]
    changed_digest = hashlib.sha256(changed_bytes).hexdigest()
    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    try:
        objects = conn.execute("SELECT source_sha256, state FROM source_objects").fetchall()
        locations = conn.execute("SELECT path, source_sha256 FROM source_locations").fetchall()
        samples = conn.execute("SELECT source_sha256 FROM samples").fetchall()
        committed_rows, _committed_bytes = read_committed_counts(conn)
    finally:
        conn.close()

    assert objects == []
    assert locations == []
    assert samples == []
    assert changed_digest not in {row["source_sha256"] for row in objects + samples}
    assert committed_rows == 0


def test_locator_change_at_association_write_is_not_committed_as_authorized_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    import numpy as np

    from persistent_local_index import indexer as indexer_module
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.storage import connect_db, open_or_create_generation
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace

    source = tmp_path / "source.mp4"
    authorized_bytes = b"manifest-authorized-before-association"
    changed_bytes = b"replacement-between-validation-and-association"
    source.write_bytes(authorized_bytes)
    entry = _entry(source, "rev-race", authorized_bytes)
    index_root = tmp_path / "index"

    def probe_stream(snapshot):
        assert Path(snapshot).read_bytes() == authorized_bytes
        return StreamInfo(0, "synthetic", 16, 16, 1, 1, 1.0)

    def sample_one_pass(snapshot, _interval, frames_dir):
        frame = Path(frames_dir) / "000000.png"
        frame.parent.mkdir(parents=True, exist_ok=True)
        frame.write_bytes(Path(snapshot).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1, "00:00:00.000", frame)]

    def make_thumbnail(frame, thumbnail, **_kwargs):
        thumbnail.parent.mkdir(parents=True, exist_ok=True)
        thumbnail.write_bytes(Path(frame).read_bytes())

    monkeypatch.setattr(indexer_module, "probe_stream", probe_stream)
    monkeypatch.setattr(indexer_module, "sample_one_pass", sample_one_pass)
    monkeypatch.setattr(indexer_module, "make_thumbnail", make_thumbnail)
    original_upsert = indexer_module._upsert_location

    def replace_locator_then_upsert(conn, location, source_sha256):
        # This seam is reached after the current final locator validation and
        # immediately before _upsert_location stats and persists the path.
        source.write_bytes(changed_bytes)
        return original_upsert(conn, location, source_sha256)

    monkeypatch.setattr(indexer_module, "_upsert_location", replace_locator_then_upsert)

    space = SemanticSpace(
        model_identity="synthetic-test",
        frozen_revision="synthetic-revision",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="synthetic-contract",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space)

    _api()(
        _manifest((entry,)),
        index_root=index_root,
        engine=PersistentLocalSemanticIndexEngine(),
        semantic_space=space,
        image_embedder=lambda paths: np.tile(
            np.eye(1, 768, 0, dtype=np.float32), (len(paths), 1)
        ),
        authorize_source=lambda _entry: True,
    )
    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    try:
        location = conn.execute(
            "SELECT source_sha256 FROM source_locations WHERE path=?", (str(source),)
        ).fetchone()
    finally:
        conn.close()

    current_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert location is None or location["source_sha256"] == current_digest, (
        "source location was committed to the authorized digest after the locator changed"
    )


def test_source_digest_change_refuses_that_entry_without_touching_unrelated_complete_entries(tmp_path: Path):
    changed = tmp_path / "changed.bin"
    good = tmp_path / "good.bin"
    changed.write_bytes(b"changed-after-snapshot")
    good.write_bytes(b"still-valid")
    entries = tuple(sorted((
        _entry(changed, "rev-a", b"snapshot-bytes"),
        _entry(good, "rev-b", b"still-valid"),
    ), key=lambda e: e.revision_id))
    indexed_good = SimpleNamespace(path=str(good), source_sha256=entries[1].source_sha256,
                                   disposition="SKIPPED_UNCHANGED", row_start=7, row_end=9, error=None)
    engine = _Engine({good: indexed_good})

    result = _invoke(_manifest(entries), engine, tmp_path / "index", lambda _entry: True)

    assert result.results[0].disposition in {"REFUSED", "FAILED"}
    assert (result.results[1].disposition, result.results[1].row_start, result.results[1].row_end) == ("SKIPPED_UNCHANGED", 7, 9)
    assert [path for kind, path in engine.calls if kind == "index"] == [good]


def test_engine_observed_digest_mismatch_is_not_reported_as_indexed(tmp_path: Path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"manifest-authorized")
    entry = _entry(source, "rev-a", b"manifest-authorized")
    engine = _Engine({source: SimpleNamespace(
        path=str(source), source_sha256="9" * 64, disposition="INDEXED",
        row_start=0, row_end=1, error=None,
    )})

    result = _invoke(_manifest((entry,)), engine, tmp_path / "index", lambda _entry: True)

    assert result.results[0].disposition == "REFUSED"
    assert result.results[0].error == "SOURCE_DIGEST_MISMATCH_AFTER_INDEX"


def test_duplicate_bytes_at_second_locator_preserve_reused_duplicate_disposition_and_row_range(tmp_path: Path):
    one, two = tmp_path / "one.bin", tmp_path / "two.bin"
    one.write_bytes(b"same bytes")
    two.write_bytes(b"same bytes")
    entries = tuple(sorted((_entry(one, "rev-a", b"same bytes"), _entry(two, "rev-b", b"same bytes")), key=lambda e: e.revision_id))
    duplicate = SimpleNamespace(path=str(two), source_sha256=entries[1].source_sha256,
                                disposition="REUSED_DUPLICATE", row_start=3, row_end=8, error=None)
    engine = _Engine({two: duplicate})

    result = _invoke(_manifest(entries), engine, tmp_path / "index", lambda _entry: True)

    assert result.results[1].disposition == "REUSED_DUPLICATE"
    assert (result.results[1].row_start, result.results[1].row_end) == (3, 8)
    assert [path for kind, path in engine.calls if kind == "index"] == [one, two]


def test_one_source_failure_is_recorded_and_later_independent_entries_continue(tmp_path: Path):
    paths = [tmp_path / f"{name}.bin" for name in ("a", "b", "c")]
    for path in paths:
        path.write_bytes(path.name.encode())
    entries = tuple(_entry(path, f"rev-{i}", path.name.encode()) for i, path in enumerate(paths))
    engine = _Engine({paths[1]: RuntimeError("synthetic source failure")})

    result = _invoke(_manifest(entries), engine, tmp_path / "index", lambda _entry: True)

    assert [row.disposition for row in result.results] == ["INDEXED", "FAILED", "INDEXED"]
    assert [path for kind, path in engine.calls if kind == "index"] == paths


def test_multi_source_index_returns_one_result_per_manifest_entry_with_generation_and_space_identity(tmp_path: Path):
    paths = [tmp_path / "a.bin", tmp_path / "b.bin"]
    for path in paths:
        path.write_bytes(path.name.encode())
    entries = tuple(_entry(path, f"rev-{i}", path.name.encode()) for i, path in enumerate(paths))
    engine = _Engine()

    result = _invoke(_manifest(entries), engine, tmp_path / "index", lambda _entry: True)

    assert result.manifest_digest == "2" * 64
    assert result.generation_id == "generation-fixture"
    assert result.space_id == "space-fixture"
    assert len(result.results) == len(entries)
    assert [row.revision_id for row in result.results] == [entry.revision_id for entry in entries]


def test_multi_source_index_never_queries_refines_renders_or_mutates_source_bytes(tmp_path: Path):
    source = tmp_path / "source.bin"
    original = b"immutable generated source"
    source.write_bytes(original)
    entry = _entry(source, "rev-a", original)
    engine = _Engine()
    before = hashlib.sha256(source.read_bytes()).hexdigest()

    _invoke(_manifest((entry,)), engine, tmp_path / "index", lambda _entry: True)

    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    assert source.read_bytes() == original
    assert all(kind in {"build", "index"} for kind, *_ in engine.calls)
