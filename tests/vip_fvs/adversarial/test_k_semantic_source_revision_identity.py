"""Root-K repair regressions for source revision identity and index resumability.

Two defects were confirmed by the Root-K control plane against current main:

D-K-1  ``retrieval_adapter._source_revision_id`` accepted only the Gate-0
       ``SourceBinding`` shape (``revision_id`` / ``revision_ref.revision_id``).
       The Root-G real-source binding ``RealSourceProbeBinding`` exposes the
       revision as ``source_revision_id`` and has neither of those attributes,
       so every real-source index row persisted a NULL revision and K's
       "source revision identity preservation" capability was silently
       ineffective on the one real-source path.

D-K-2  ``connect_db(readonly=True)`` never migrates by contract, but the query
       layer unconditionally projected ``source_locations.source_revision_id``.
       A generation created before the K port therefore raised a raw
       ``sqlite3.OperationalError`` instead of being read, or refused cleanly.

These tests are deliberately narrow and use only tiny synthetic sources and the
deterministic injected embedding seams.  No network, no model, no torch.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import indexer
from persistent_local_index import storage
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import build_generation_spec, write_manifest
from persistent_local_index.search import fetch_sample_metadata
from persistent_local_index.storage import SCHEMA_SQL, connect_db, generation_paths
from vip_fvs import retrieval_adapter
from vip_fvs.coordinator import MultiSourceRequest, run_multi_source
from vip_fvs.local_semantic import fake_runtime
from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.source_adapter import inventory_source

REVISION = "rev-root-g-0001"


@pytest.fixture()
def synthetic_media(monkeypatch: pytest.MonkeyPatch):
    """Deterministic media seams so no ffmpeg and no real decoding is needed."""
    calls: list[Path] = []

    def probe(path: Path) -> StreamInfo:
        return StreamInfo(0, "synthetic", 16, 16, 1, 90_000, 1.0)

    def sample(path: Path, _stream: StreamInfo, staging: Path):
        calls.append(Path(path))
        staging.mkdir(parents=True, exist_ok=True)
        image = staging / "frame.jpg"
        image.write_bytes(b"synthetic frame")
        return [SampledFrame(45_000, 0.5, 1, 90_000, "candidate-only", image)]

    def thumbnail(_frame: Path, target: Path):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic thumbnail")

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    return calls


def _probe_binding(source: Path, digest: str) -> RealSourceProbeBinding:
    """A Root-G-shaped real-source binding, as real_source_service builds it."""
    return RealSourceProbeBinding(
        source_path=source,
        source_revision_id=REVISION,
        source_sha256=digest,
        source_byte_count=len(source.read_bytes()),
        selected_stream_index=0,
        timebase_num=1,
        timebase_den=90_000,
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video"}]},
        probe_digest="c" * 64,
        probe_artifact_ref="probe-artifact",
        raw_probe_artifact_ref="raw-probe-artifact",
        canonical_probe_artifact_ref="canonical-probe-artifact",
    )


def _policy(revision: str) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=f"policy_k_repair_{revision}",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )


# ---------------------------------------------------------------------------
# D-K-1: Root-G revision identity must not be dropped
# ---------------------------------------------------------------------------


def test_source_revision_id_reads_root_g_probe_binding_shape(tmp_path: Path):
    """The Root-G binding shape must yield its logical revision, not None."""
    source = tmp_path / "probe-target.mp4"
    source.write_bytes(b"probe target bytes")
    probe = _probe_binding(source, hashlib.sha256(source.read_bytes()).hexdigest())
    assert not hasattr(probe, "revision_id")
    assert not hasattr(probe, "revision_ref")
    assert retrieval_adapter._source_revision_id(probe) == REVISION


def test_source_revision_id_prefers_gate0_binding_shape_over_probe_shape():
    """A SourceBinding's own revision stays authoritative when both could apply."""
    binding = type("BothShapes", (), {"revision_id": "gate0-rev", "source_revision_id": "root-g-rev"})()
    assert retrieval_adapter._source_revision_id(binding) == "gate0-rev"


def test_source_revision_id_still_accepts_mapping_shapes():
    assert retrieval_adapter._source_revision_id({"revision_id": "rev-a"}) == "rev-a"
    assert retrieval_adapter._source_revision_id({"revision_ref": {"revision_id": "rev-b"}}) == "rev-b"
    assert retrieval_adapter._source_revision_id({"source_revision_id": "rev-c"}) == "rev-c"
    assert retrieval_adapter._source_revision_id(object()) is None


def test_root_g_real_source_revision_is_persisted_into_the_index(tmp_path: Path, synthetic_media):
    """End-to-end: a Root-G-shaped binding's revision reaches source_locations."""
    source = tmp_path / "real-source.mp4"
    source.write_bytes(b"pretend real media bytes")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    probe = _probe_binding(source, digest)

    result = retrieval_adapter.index_source(probe, tmp_path / "index", fake_embedder=True)

    assert result.source_revision_id == REVISION
    spec = build_generation_spec(retrieval_adapter.fake_semantic_space())
    paths = generation_paths(tmp_path / "index" / "generations" / spec.generation_id)
    db = connect_db(paths, readonly=True)
    try:
        rows = [dict(row) for row in db.execute("SELECT path, source_revision_id FROM source_locations")]
    finally:
        db.close()
    assert len(rows) == 1
    assert rows[0]["source_revision_id"] == REVISION, "Root-G source_revision_id was dropped"


def test_gate0_binding_revision_is_still_persisted(tmp_path: Path, synthetic_media):
    """The pre-existing Gate-0 SourceBinding path must keep working."""
    source = tmp_path / "gate0-source.mp4"
    source.write_bytes(b"gate0 source bytes")
    binding = inventory_source(
        source, tmp_path / "inventory", _policy("gate0-logical-rev"), revision_id="gate0-logical-rev",
    )

    result = retrieval_adapter.index_source(binding, tmp_path / "index", fake_embedder=True)

    assert result.source_revision_id == "gate0-logical-rev"
    spec = build_generation_spec(retrieval_adapter.fake_semantic_space())
    paths = generation_paths(tmp_path / "index" / "generations" / spec.generation_id)
    db = connect_db(paths, readonly=True)
    try:
        rows = [dict(row) for row in db.execute("SELECT source_revision_id FROM source_locations")]
    finally:
        db.close()
    assert [row["source_revision_id"] for row in rows] == ["gate0-logical-rev"]


# ---------------------------------------------------------------------------
# D-K-2: a pre-K generation must stay readable and must refuse cleanly
# ---------------------------------------------------------------------------


def _build_pre_k_generation(
    index_root: Path, *, populate: bool, digest: str = "a" * 64
) -> tuple[str, Path]:
    """Create a generation whose schema predates the source_revision_id column."""
    spec = build_generation_spec(retrieval_adapter.fake_semantic_space())
    root = index_root / "generations" / spec.generation_id
    root.mkdir(parents=True, exist_ok=True)
    # A faithful pre-K generation still carries a real manifest; only the
    # source_locations schema differs.
    write_manifest(root / "manifest.json", spec, committed_rows=0)
    database = root / "index.sqlite"

    legacy_schema = SCHEMA_SQL.replace("    source_revision_id TEXT,\n", "")
    assert "source_revision_id" not in legacy_schema
    conn = sqlite3.connect(database)
    conn.executescript(legacy_schema)
    if populate:
        conn.execute(
            "INSERT INTO source_objects (source_sha256, source_revision, size_bytes, stream_index,"
            " codec, width, height, timebase_num, timebase_den, duration_seconds, state, row_start,"
            " row_end, indexed_at, active) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (digest, None, 10, 0, "h264", 16, 16, 1, 90_000, 1.0, "COMPLETE", 0, 0,
             "2026-01-01T00:00:00Z", 1),
        )
        conn.execute(
            "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
            " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
            ("/pre-k/a.mp4", digest, 10, 1, "2026-01-01T00:00:00Z"),
        )
        conn.execute(
            "INSERT INTO samples (row_id, source_sha256, stream_index, pts, timebase_num, timebase_den,"
            " pts_time, timestamp_human, thumbnail_relpath, active) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (0, digest, 0, 45_000, 1, 90_000, 0.5, "00:00:00.500", "thumbs/0.jpg", 1),
        )
    conn.commit()
    conn.close()
    return spec.generation_id, database


def test_pre_k_generation_metadata_is_readable_read_only(tmp_path: Path):
    """A pre-K generation must read back with an honest NULL revision, not crash."""
    index_root = tmp_path / "index"
    generation_id, database = _build_pre_k_generation(index_root, populate=True)
    paths = generation_paths(index_root / "generations" / generation_id)

    metadata = fetch_sample_metadata(paths, 1, [0])

    assert set(metadata) == {0}
    assert metadata[0].source_revision_id is None, "absent column must read as NULL, not a guess"
    assert metadata[0].source_sha256 == "a" * 64

    # The read must not have migrated the operator's index.
    columns = {row[1] for row in sqlite3.connect(database).execute("PRAGMA table_info(source_locations)")}
    assert "source_revision_id" not in columns, "a read-only open must not mutate schema"


def test_pre_k_generation_resume_refuses_cleanly_not_with_sqlite_error(tmp_path: Path):
    """A pre-K generation holding this digest must refuse with a K error, not sqlite3's."""
    source = tmp_path / "source.mp4"
    source.write_bytes(b"one synthetic source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    index_root = tmp_path / "index"
    _build_pre_k_generation(index_root, populate=True, digest=digest)

    binding = inventory_source(
        source, tmp_path / "inventory", _policy("rev-pre-k"), revision_id="rev-pre-k",
    )
    request = MultiSourceRequest(
        sources=(binding,), query="q", index_root=index_root,
        invocation_ref="pre-k/attempt-1", runtime=fake_runtime(), top_k=5,
    )

    with pytest.raises(ValueError) as excinfo:
        run_multi_source(request)

    assert not isinstance(excinfo.value, sqlite3.OperationalError)
    assert "source_revision_id" not in str(excinfo.value), "raw sqlite column leak"
    # A pre-K row records no revision, so the content cannot be attributed to the
    # requested revision: fail closed with a K-owned code rather than crash.
    assert "AMBIGUOUS_PERSISTED_SOURCE_BINDING" in str(excinfo.value)


def test_pre_k_generation_resumes_when_it_holds_no_row_for_the_requested_digest(
    tmp_path: Path, synthetic_media
):
    """The upgrade path must stay usable: a pre-K generation with no row for this
    digest still resumes, and the write open migrates the schema."""
    index_root = tmp_path / "index"
    generation_id, database = _build_pre_k_generation(index_root, populate=False)

    source = tmp_path / "fresh.mp4"
    source.write_bytes(b"a source this generation has never seen")
    binding = inventory_source(
        source, tmp_path / "inventory", _policy("rev-fresh"), revision_id="rev-fresh",
    )
    result = run_multi_source(MultiSourceRequest(
        sources=(binding,), query="q", index_root=index_root,
        invocation_ref="pre-k/attempt-2", runtime=fake_runtime(), top_k=5,
    ))

    assert result.complete is True
    assert [s.disposition for s in result.sources] == ["INDEXED"]
    columns = {
        row[1] for row in sqlite3.connect(database).execute("PRAGMA table_info(source_locations)")
    }
    assert "source_revision_id" in columns, "the write path must have migrated the schema"
    db = storage.connect_db(storage.generation_paths(index_root / "generations" / generation_id),
                            readonly=True)
    try:
        persisted = [row["source_revision_id"] for row in db.execute(
            "SELECT source_revision_id FROM source_locations WHERE source_sha256=?",
            (binding.source_sha256,),
        )]
    finally:
        db.close()
    assert persisted == ["rev-fresh"]


def test_readonly_open_of_pre_k_generation_does_not_migrate(tmp_path: Path):
    """Explicitly pin the storage contract the D-K-2 fix must preserve."""
    index_root = tmp_path / "index"
    generation_id, database = _build_pre_k_generation(index_root, populate=False)
    paths = generation_paths(index_root / "generations" / generation_id)

    conn = storage.connect_db(paths, readonly=True)
    conn.close()

    columns = {row[1] for row in sqlite3.connect(database).execute("PRAGMA table_info(source_locations)")}
    assert "source_revision_id" not in columns

    # A write open still migrates, so the upgrade path is preserved.
    conn = storage.connect_db(paths)
    conn.close()
    columns = {row[1] for row in sqlite3.connect(database).execute("PRAGMA table_info(source_locations)")}
    assert "source_revision_id" in columns
