"""Regression tests for atomic index commits, reuse supersession, provenance writes, and CLI digest validation.

Covers Finding ID:
vip:persistent-local-index:non-atomic-commit-and-provenance-writes:indexer.index_one_source+generation_provenance
"""
from __future__ import annotations

import ast
import errno
import hashlib
import os
import shutil
import stat
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from persistent_local_index import cli as cli_module
from persistent_local_index import generation_provenance as provenance_module
from persistent_local_index import indexer as indexer_module
from persistent_local_index.media import SampledFrame, StreamInfo, sha256_file
from persistent_local_index.model_space import (
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    build_generation_spec,
    canonical_json,
    load_manifest,
    read_manifest_committed_rows,
)
from persistent_local_index.search import (
    query_generation,
    query_generation_with_locations,
)
from persistent_local_index.storage import (
    _V2_WRITE_PERMIT,
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import (
    deterministic_vector,
    make_image_embedder,
    make_spec,
    make_text_embedder,
)


def _install_synthetic_media_stubs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub FFmpeg/ffprobe helpers so indexer lifecycle tests run deterministically without ffmpeg."""

    def fake_probe_stream(path: Path) -> StreamInfo:
        return StreamInfo(
            stream_index=0,
            codec="h264",
            width=64,
            height=48,
            timebase_num=1,
            timebase_den=1000,
            duration_seconds=10.0,
        )

    def fake_sample_one_pass(
        path: Path, interval_seconds: float, output_dir: Path
    ) -> list[SampledFrame]:
        output_dir.mkdir(parents=True, exist_ok=True)
        source_digest = sha256_file(path)
        frames: list[SampledFrame] = []
        for idx, pts_ms in enumerate((0, 4500)):
            frame_path = output_dir / f"frame-{idx:04d}.jpg"
            frame_path.write_bytes(f"frame:{source_digest}:{idx}".encode())
            frames.append(
                SampledFrame(
                    pts=pts_ms,
                    timebase_num=1,
                    timebase_den=1000,
                    pts_time=pts_ms / 1000.0,
                    timestamp_human=f"00:00:0{pts_ms // 1000}.{pts_ms % 1000:03d}",
                    image_path=frame_path,
                )
            )
        return frames

    def fake_make_thumbnail(source_frame: Path, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source_frame.read_bytes())

    monkeypatch.setattr(indexer_module, "probe_stream", fake_probe_stream)
    monkeypatch.setattr(indexer_module, "sample_one_pass", fake_sample_one_pass)
    monkeypatch.setattr(indexer_module, "make_thumbnail", fake_make_thumbnail)


def _sample_metadata(size_bytes: int = 128) -> dict[str, object]:
    return {
        "size_bytes": size_bytes,
        "stream_index": 0,
        "codec": "h264",
        "width": 64,
        "height": 48,
        "timebase_num": 1,
        "timebase_den": 1000,
        "duration_seconds": 10.0,
        "source_revision": None,
    }


def _persisted_samples(tmp_path: Path, count: int = 2) -> list[PersistedSample]:
    samples: list[PersistedSample] = []
    for i in range(count):
        thumb = tmp_path / f"thumb-{i}.jpg"
        thumb.write_bytes(f"thumb-{i}".encode())
        samples.append(
            PersistedSample(
                pts=i * 4500,
                timebase_num=1,
                timebase_den=1000,
                pts_time=(i * 4500) / 1000.0,
                timestamp_human=f"00:00:0{i * 4}.000",
                thumbnail_stage_path=thumb,
            )
        )
    return samples


# ---------------------------------------------------------------------------
# Requirement 1: Single-transaction commit and rollback
# ---------------------------------------------------------------------------


def test_append_source_segment_runs_on_commit_in_single_transaction_before_manifest_refresh(
    tmp_path: Path,
):
    index_root = tmp_path / "idx"
    spec = make_spec()
    paths = open_or_create_generation(index_root, spec)
    samples = _persisted_samples(tmp_path, count=2)
    vectors = np.stack([deterministic_vector("s0"), deterministic_vector("s1")]).astype(np.float32)

    observed: dict[str, object] = {}

    def on_commit(tx_conn) -> None:
        observed["in_transaction"] = tx_conn.in_transaction
        observed["manifest_rows_during_tx"] = read_manifest_committed_rows(
            load_manifest(paths.manifest)
        )
        observed["sqlite_rows_during_tx"] = read_committed_counts(tx_conn)[0]
        # Verify an independent reader does NOT yet see uncommitted state.
        reader = connect_db(paths)
        try:
            observed["external_rows_during_tx"] = read_committed_counts(reader)[0]
        finally:
            reader.close()

    conn = connect_db(paths)
    try:
        row_start, row_end = append_source_segment(
            paths,
            conn,
            source_sha256="a" * 64,
            source_metadata=_sample_metadata(),
            samples=samples,
            normalized_vectors=vectors,
            expected_dim=spec.space.embedding_dim,
            stream_index=0,
            on_commit=on_commit,
        )
    finally:
        conn.close()

    assert (row_start, row_end) == (0, 2)
    assert observed["in_transaction"] is True
    assert observed["manifest_rows_during_tx"] == 0
    assert observed["sqlite_rows_during_tx"] == 2
    assert observed["external_rows_during_tx"] == 0
    # Strictly after commit, manifest mirror reflects the committed row count.
    assert read_manifest_committed_rows(load_manifest(paths.manifest)) == 2


def test_index_one_source_mid_commit_exception_rolls_back_all_five_mutations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _install_synthetic_media_stubs(monkeypatch)
    index_root = tmp_path / "idx"
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    video_a = media_dir / "a.mp4"
    video_a.write_bytes(b"video-a-bytes")
    sha_a = sha256_file(video_a)

    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()

    first = indexer_module.index_one_source(video_a, generation, spec, embedder)
    assert first.disposition == "INDEXED"
    assert (first.row_start, first.row_end) == (0, 2)

    # Replace video_a with new bytes and inject a crash right at the end of the
    # single commit transaction (inside _supersede_unreferenced_objects).
    video_a.write_bytes(b"video-a-replaced-bytes")
    sha_a_new = sha256_file(video_a)
    assert sha_a_new != sha_a

    def boom(conn, current_sha256: str) -> None:
        assert conn.in_transaction, "_supersede_unreferenced_objects must run inside the commit transaction"
        raise RuntimeError("SIMULATED_MID_COMMIT_CRASH")

    monkeypatch.setattr(indexer_module, "_supersede_unreferenced_objects", boom)

    failed = indexer_module.index_one_source(video_a, generation, spec, embedder)
    assert failed.disposition == "FAILED"
    assert "SIMULATED_MID_COMMIT_CRASH" in (failed.error or "")

    # Verify ALL FIVE mutations rolled back cleanly:
    # 1) source_objects: old sha_a remains COMPLETE/active=1; new sha_a_new is NOT COMPLETE/active=1
    # 2) samples: zero samples for sha_a_new; sha_a samples remain active=1
    # 3) generation_state: committed_row_count unchanged at 2
    # 4) source_locations: video_a still points to sha_a (not sha_a_new)
    # 5) manifest.json: committed_rows unchanged at 2
    conn = connect_db(generation)
    try:
        assert read_committed_counts(conn)[0] == 2
        old_obj = conn.execute(
            "SELECT state, active FROM source_objects WHERE source_sha256=?", (sha_a,)
        ).fetchone()
        assert (old_obj["state"], old_obj["active"]) == ("COMPLETE", 1)

        new_obj = conn.execute(
            "SELECT state, active FROM source_objects WHERE source_sha256=?", (sha_a_new,)
        ).fetchone()
        assert new_obj is not None
        assert (new_obj["state"], new_obj["active"]) == ("FAILED", 0)

        new_samples = conn.execute(
            "SELECT COUNT(*) FROM samples WHERE source_sha256=?", (sha_a_new,)
        ).fetchone()[0]
        assert new_samples == 0

        old_active_samples = conn.execute(
            "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1", (sha_a,)
        ).fetchone()[0]
        assert old_active_samples == 2

        loc = conn.execute(
            "SELECT source_sha256 FROM source_locations WHERE path=?", (str(video_a),)
        ).fetchone()
        assert loc is not None and loc["source_sha256"] == sha_a

        orphans = conn.execute(
            "SELECT COUNT(*) FROM source_objects"
            " WHERE state='COMPLETE' AND active=1"
            "   AND source_sha256 NOT IN (SELECT source_sha256 FROM source_locations)"
        ).fetchone()[0]
        assert orphans == 0
    finally:
        conn.close()

    assert read_manifest_committed_rows(load_manifest(generation.manifest)) == 2

    # Queries must continue to work cleanly without SOURCE_LOCATION_MISSING.
    hits = query_generation(
        index_root, spec, ["probe"], make_text_embedder(), top_k=5
    )
    assert len(hits["probe"]) == 2
    assert all(hit.source_sha256 == sha_a for hit in hits["probe"])


# ---------------------------------------------------------------------------
# Requirement 2: Reuse supersession in COMPLETE fast path
# ---------------------------------------------------------------------------


def test_v1_reuse_duplicate_on_replaced_path_supersedes_old_digest_and_queries_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _install_synthetic_media_stubs(monkeypatch)
    index_root = tmp_path / "idx"
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    video_a = media_dir / "a.mp4"
    video_b = media_dir / "b.mp4"
    video_a.write_bytes(b"distinct-video-a-content")
    video_b.write_bytes(b"distinct-video-b-content")
    sha_a = sha256_file(video_a)
    sha_b = sha256_file(video_b)
    assert sha_a != sha_b

    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()

    res_a = indexer_module.index_one_source(video_a, generation, spec, embedder)
    res_b = indexer_module.index_one_source(video_b, generation, spec, embedder)
    assert res_a.disposition == "INDEXED"
    assert res_b.disposition == "INDEXED"

    # Capture sha_b's persisted vector so we can specifically query for it later.
    b_vector = np.frombuffer(
        generation.vectors.read_bytes(), dtype="<f4"
    ).reshape(-1, spec.space.embedding_dim)[res_b.row_start].copy()

    # Replace video_b with video_a's exact bytes -> hits COMPLETE reuse fast path.
    video_b.write_bytes(video_a.read_bytes())
    assert sha256_file(video_b) == sha_a

    reused = indexer_module.index_one_source(video_b, generation, spec, embedder)
    assert reused.disposition == "REUSED_DUPLICATE"
    assert reused.source_sha256 == sha_a

    conn = connect_db(generation)
    try:
        obj_b = conn.execute(
            "SELECT state, active FROM source_objects WHERE source_sha256=?", (sha_b,)
        ).fetchone()
        assert (obj_b["state"], obj_b["active"]) == ("SUPERSEDED", 0)

        active_b_samples = conn.execute(
            "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1", (sha_b,)
        ).fetchone()[0]
        assert active_b_samples == 0

        loc_b = conn.execute(
            "SELECT source_sha256 FROM source_locations WHERE path=?", (str(video_b),)
        ).fetchone()
        assert loc_b is not None and loc_b["source_sha256"] == sha_a
    finally:
        conn.close()

    # Querying directly with sha_b's vector must NOT trigger SOURCE_LOCATION_MISSING
    # and must only return active located samples (sha_a at both a.mp4 and b.mp4).
    located_hits = query_generation_with_locations(
        index_root,
        spec,
        ["target-b"],
        make_text_embedder({"target-b": b_vector}),
        top_k=5,
    )
    assert len(located_hits["target-b"]) > 0
    assert all(hit.source_sha256 == sha_a for hit in located_hits["target-b"])
    assert all(
        set(hit.registered_locations) == {str(video_a), str(video_b)}
        for hit in located_hits["target-b"]
    )

    # Removing video_a leaves sha_a uniquely located at video_b; single-location
    # query_generation must also succeed without SOURCE_LOCATION_MISSING.
    indexer_module.remove_source_location(index_root, spec, video_a)
    hits = query_generation(
        index_root,
        spec,
        ["target-b"],
        make_text_embedder({"target-b": b_vector}),
        top_k=5,
    )
    assert len(hits["target-b"]) > 0
    assert all(hit.source_sha256 == sha_a for hit in hits["target-b"])
    assert all(hit.source_path == str(video_b) for hit in hits["target-b"])


# ---------------------------------------------------------------------------
# Requirement 3: Atomic provenance receipt & attestation publish + immutability
# ---------------------------------------------------------------------------


def _make_v2_generation_and_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    base = make_spec()
    spec = build_generation_spec(
        base.space, schema_version=2, provenance_contract_version=1
    )
    index_root = tmp_path / "v2-index"
    paths = open_or_create_generation(
        index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
    )
    (index_root / "generations" / ".creation.lock").touch()

    # Checkpoint WAL so artifact_set sees a clean immutable database.
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    finally:
        conn.close()

    session = SimpleNamespace(
        profile=SimpleNamespace(
            model_id=spec.space.model_identity,
            frozen_revision=spec.space.frozen_revision,
            weights_sha256=spec.space.weights_sha256,
            processor_digest=spec.space.processor_digest,
            image_preprocessing_digest=spec.space.image_preprocessing_digest,
        ),
        runtime_identity="synthetic-provenance-test-runtime/v1",
        device="cpu",
    )
    monkeypatch.setattr(
        provenance_module, "authentic_session_matches_space", lambda s, sp: s is session
    )
    return paths, spec, session


def test_finalize_receipt_and_attestation_enospc_leaves_no_partial_file_and_retries_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)

    real_fsync = os.fsync
    fsync_dir_calls: list[Path] = []
    real_fsync_dir = provenance_module._fsync_directory

    def spy_fsync_dir(directory: Path) -> None:
        fsync_dir_calls.append(directory)
        real_fsync_dir(directory)

    monkeypatch.setattr(provenance_module, "_fsync_directory", spy_fsync_dir)

    # 1) Simulate ENOSPC during receipt write
    def fail_enospc(_fd: int) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(provenance_module.os, "fsync", fail_enospc)
    with pytest.raises(OSError) as exc_info:
        provenance_module.finalize_generation_receipt(
            paths,
            spec,
            session,
            revision=1,
            execution_authorization_ref="test-auth-ref-1",
        )
    assert exc_info.value.errno == errno.ENOSPC

    receipts_dir = paths.root / "provenance" / "receipts"
    assert list(receipts_dir.iterdir()) == [], "ENOSPC left partial or temp file in receipts dir"

    # 2) Retry receipt write after clearing ENOSPC
    monkeypatch.setattr(provenance_module.os, "fsync", real_fsync)
    receipt = provenance_module.finalize_generation_receipt(
        paths,
        spec,
        session,
        revision=1,
        execution_authorization_ref="test-auth-ref-1",
    )
    receipt_raw = canonical_json(asdict(receipt)).encode("utf-8")
    receipt_sha = hashlib.sha256(receipt_raw).hexdigest()
    receipt_file = receipts_dir / f"{receipt_sha}.json"

    assert receipt_file.is_file()
    assert list(receipts_dir.iterdir()) == [receipt_file]
    assert stat.S_IMODE(receipt_file.stat().st_mode) == 0o444
    assert receipt_file.read_bytes() == receipt_raw
    assert receipts_dir in fsync_dir_calls

    # 3) Simulate ENOSPC during review attestation write
    monkeypatch.setattr(provenance_module.os, "fsync", fail_enospc)
    with pytest.raises(OSError) as att_exc:
        provenance_module.write_generation_review_attestation(
            paths,
            receipt_sha,
            reviewer_identity="reviewer-1",
            finding="verified synthetic fixture",
        )
    assert att_exc.value.errno == errno.ENOSPC

    attestations_dir = paths.root / "provenance" / "attestations"
    assert list(attestations_dir.iterdir()) == [], "ENOSPC left partial or temp file in attestations dir"

    # 4) Retry review attestation write after clearing ENOSPC
    monkeypatch.setattr(provenance_module.os, "fsync", real_fsync)
    att_sha = provenance_module.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="reviewer-1",
        finding="verified synthetic fixture",
    )
    att_file = attestations_dir / f"{att_sha}.json"

    assert att_file.is_file()
    assert list(attestations_dir.iterdir()) == [att_file]
    assert stat.S_IMODE(att_file.stat().st_mode) == 0o444
    assert attestations_dir in fsync_dir_calls

    verified = provenance_module.verify_generation_attestation(paths, att_sha)
    assert verified.attestation_sha256 == att_sha
    assert verified.receipt_sha256 == receipt_sha


def test_duplicate_receipt_and_attestation_preserve_immutability(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)

    receipt = provenance_module.finalize_generation_receipt(
        paths,
        spec,
        session,
        revision=1,
        execution_authorization_ref="test-auth-ref-2",
    )
    receipt_sha = hashlib.sha256(
        canonical_json(asdict(receipt)).encode("utf-8")
    ).hexdigest()
    receipts_dir = paths.root / "provenance" / "receipts"
    receipt_file = receipts_dir / f"{receipt_sha}.json"
    receipt_bytes_before = receipt_file.read_bytes()
    receipt_ino_before = receipt_file.stat().st_ino

    with pytest.raises(ValueError, match="PROVENANCE_RECEIPT_ALREADY_EXISTS"):
        provenance_module.finalize_generation_receipt(
            paths,
            spec,
            session,
            revision=1,
            execution_authorization_ref="test-auth-ref-2",
        )
    assert receipt_file.read_bytes() == receipt_bytes_before
    assert receipt_file.stat().st_ino == receipt_ino_before
    assert stat.S_IMODE(receipt_file.stat().st_mode) == 0o444
    assert list(receipts_dir.iterdir()) == [receipt_file]

    att_sha = provenance_module.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="reviewer-2",
        finding="verified immutability",
    )
    attestations_dir = paths.root / "provenance" / "attestations"
    att_file = attestations_dir / f"{att_sha}.json"
    att_bytes_before = att_file.read_bytes()
    att_ino_before = att_file.stat().st_ino

    with pytest.raises(ValueError, match="PROVENANCE_ATTESTATION_ALREADY_EXISTS"):
        provenance_module.write_generation_review_attestation(
            paths,
            receipt_sha,
            reviewer_identity="reviewer-2",
            finding="verified immutability",
        )
    assert att_file.read_bytes() == att_bytes_before
    assert att_file.stat().st_ino == att_ino_before
    assert stat.S_IMODE(att_file.stat().st_mode) == 0o444
    assert list(attestations_dir.iterdir()) == [att_file]


# ---------------------------------------------------------------------------
# Requirement 4: CLI attestation digest validation before path probe
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_digest",
    [
        "../../manifest",
        "/etc/passwd",
        "A" * 64,
        "0" * 63,
        "g" * 64,
        "",
    ],
)
def test_cli_query_rejects_malformed_attestation_digest_before_filesystem_probe(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    bad_digest: str,
):
    model_root = tmp_path / "siglip2_model"
    model_root.mkdir(parents=True, exist_ok=True)
    weights = b"fake-siglip2-weights"
    (model_root / "model.safetensors").write_bytes(weights)
    weights_sha256 = hashlib.sha256(weights).hexdigest()
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (model_root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")

    # Create a generation directory so _existing_generations returns a real candidate
    # whose manifest.json would actually match `../../manifest.json` if probed!
    index_root = tmp_path / "idx"
    base = make_spec()
    v2_spec = build_generation_spec(
        base.space, schema_version=2, provenance_contract_version=1
    )
    open_or_create_generation(index_root, v2_spec, _v2_write_permit=_V2_WRITE_PERMIT)

    probed_paths: list[str] = []
    real_is_file = Path.is_file

    def spy_is_file(self: Path) -> bool:
        path_str = str(self)
        if "provenance" in path_str or "/etc/passwd" in path_str:
            probed_paths.append(path_str)
        return real_is_file(self)

    monkeypatch.setattr(Path, "is_file", spy_is_file)

    exit_code = cli_module.main(
        [
            "query",
            "--index-root",
            str(index_root),
            "--model-root",
            str(model_root),
            "--weights-sha256",
            weights_sha256,
            "--model-identity",
            "google/siglip2-base-patch16-224",
            "--model-revision",
            "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            "--query",
            "test query",
            "--device",
            "cpu",
            "--generation-attestation-sha256",
            bad_digest,
        ]
    )

    assert exit_code == 4
    assert "ATTESTATION_DIGEST_INVALID" in capsys.readouterr().err
    assert probed_paths == [], f"Unexpected filesystem probes before digest validation: {probed_paths}"


# ---------------------------------------------------------------------------
# Finding OT-2026-012: Producer allowlist, AST import contract, and hex check
# ---------------------------------------------------------------------------

_PACKAGE_ROOT = Path(provenance_module.__file__).resolve().parent


def _sibling_modules_from_import(node: ast.Import) -> set[str]:
    prefix = "persistent_local_index."
    return {
        f"{alias.name.removeprefix(prefix).split('.')[0]}.py"
        for alias in node.names
        if alias.name.startswith(prefix)
    }


def _absolute_sibling_modules(module: str, names: list[ast.alias]) -> set[str]:
    if module == "persistent_local_index":
        return {f"{alias.name}.py" for alias in names}
    if module.startswith("persistent_local_index."):
        return {f"{module.removeprefix('persistent_local_index.').split('.')[0]}.py"}
    return set()


def _sibling_modules_from_import_from(node: ast.ImportFrom) -> set[str]:
    module = node.module or ""
    if node.level == 1:
        return {f"{module.split('.')[0]}.py"} if module else {f"{alias.name}.py" for alias in node.names}
    if node.level == 0:
        return _absolute_sibling_modules(module, node.names)
    return set()


def _sibling_modules_from_node(node: ast.AST) -> set[str]:
    if isinstance(node, ast.Import):
        return _sibling_modules_from_import(node)
    if isinstance(node, ast.ImportFrom):
        return _sibling_modules_from_import_from(node)
    return set()


def _imported_sibling_modules(source_path: Path) -> set[str]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    imported: set[str] = set()
    for node in ast.walk(tree):
        imported.update(_sibling_modules_from_node(node))
    return imported


def _copy_producer_sources(tmp_path: Path) -> Path:
    staged_dir = tmp_path / "producer_sources"
    staged_dir.mkdir()
    for name in provenance_module.PRODUCER_SOURCE_FILES:
        shutil.copy2(_PACKAGE_ROOT / name, staged_dir / name)
    return staged_dir


def _write_receipt_with_tree_sha(
    paths, spec, session, tree_sha: str,
) -> str:
    receipt = provenance_module.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="hex-test-ref",
    )
    payload = asdict(receipt)
    payload["producer_source_tree_sha256"] = tree_sha
    raw = canonical_json(payload).encode()
    digest = hashlib.sha256(raw).hexdigest()
    (paths.root / "provenance" / "receipts" / f"{digest}.json").write_bytes(raw)
    return digest


def test_producer_source_files_lists_all_twelve_modules_sorted():
    expected = (
        "__init__.py",
        "cli.py",
        "embedding.py",
        "generation_provenance.py",
        "indexer.py",
        "local_model.py",
        "media.py",
        "model_profile.py",
        "model_space.py",
        "search.py",
        "siglip2_native.py",
        "storage.py",
    )
    assert provenance_module.PRODUCER_SOURCE_FILES == expected
    assert provenance_module.PRODUCER_SOURCE_FILES == tuple(
        sorted(provenance_module.PRODUCER_SOURCE_FILES)
    )
    disk_modules = tuple(sorted(path.name for path in _PACKAGE_ROOT.glob("*.py")))
    assert provenance_module.PRODUCER_SOURCE_FILES == disk_modules


def test_producer_source_files_ast_import_completeness():
    allowlist = set(provenance_module.PRODUCER_SOURCE_FILES)
    missing: list[tuple[str, str]] = []
    for filename in provenance_module.PRODUCER_SOURCE_FILES:
        imported = _imported_sibling_modules(_PACKAGE_ROOT / filename)
        missing.extend((filename, dep) for dep in sorted(imported - allowlist))
    assert missing == [], f"Imported sibling modules missing from PRODUCER_SOURCE_FILES: {missing}"


def test_ast_import_collector_detects_absolute_relative_and_lazy_imports(tmp_path: Path):
    sample = tmp_path / "sample_module.py"
    sample.write_text(
        "import persistent_local_index.media\n"
        "from persistent_local_index import storage\n"
        "from persistent_local_index.embedding import embed_images\n"
        "from . import model_space\n"
        "def lazy() -> None:\n"
        "    from .local_model import open_local_model\n",
        encoding="utf-8",
    )
    assert _imported_sibling_modules(sample) == {
        "media.py",
        "storage.py",
        "embedding.py",
        "model_space.py",
        "local_model.py",
    }


@pytest.mark.parametrize(
    "module_name",
    ["media.py", "local_model.py", "model_profile.py", "embedding.py"],
)
def test_finalize_receipt_detects_edits_to_previously_omitted_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, module_name: str,
):
    staged_dir = _copy_producer_sources(tmp_path)
    monkeypatch.setattr(provenance_module, "_PRODUCER_SOURCE_DIR", staged_dir)
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)

    before = provenance_module.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="edit-before",
    )
    target = staged_dir / module_name
    target.write_bytes(target.read_bytes() + b"\n# provenance edit test\n")
    after = provenance_module.finalize_generation_receipt(
        paths, spec, session, revision=2, execution_authorization_ref="edit-after",
    )

    assert before.producer_source_tree_sha256 != after.producer_source_tree_sha256
    assert provenance_module._is_lowercase_hex(after.producer_source_tree_sha256)


def test_finalize_receipt_fails_closed_on_missing_producer_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    staged_dir = _copy_producer_sources(tmp_path)
    (staged_dir / "media.py").unlink()
    monkeypatch.setattr(provenance_module, "_PRODUCER_SOURCE_DIR", staged_dir)
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)

    with pytest.raises(ValueError, match="PRODUCER_SOURCE_FILE_INVALID:media.py"):
        provenance_module.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="missing-file",
        )


def test_finalize_receipt_fails_closed_on_symlink_producer_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    staged_dir = _copy_producer_sources(tmp_path)
    external = tmp_path / "external_local_model.py"
    external.write_text("# external target\n", encoding="utf-8")
    symlink_path = staged_dir / "local_model.py"
    symlink_path.unlink()
    symlink_path.symlink_to(external)
    monkeypatch.setattr(provenance_module, "_PRODUCER_SOURCE_DIR", staged_dir)
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)

    with pytest.raises(ValueError, match="PRODUCER_SOURCE_FILE_INVALID:local_model.py"):
        provenance_module.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="symlink-file",
        )


def test_finalize_receipt_fails_closed_on_non_regular_producer_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    staged_dir = _copy_producer_sources(tmp_path)
    dir_path = staged_dir / "embedding.py"
    dir_path.unlink()
    dir_path.mkdir()
    monkeypatch.setattr(provenance_module, "_PRODUCER_SOURCE_DIR", staged_dir)
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)

    with pytest.raises(ValueError, match="PRODUCER_SOURCE_FILE_INVALID:embedding.py"):
        provenance_module.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="non-regular-file",
        )


@pytest.mark.parametrize(
    "bad_tree_sha",
    ["Z" * 64, "A" * 64, "a" * 63, "a" * 65, "g" * 64, ""],
)
def test_verify_and_attest_reject_invalid_producer_source_tree_sha256(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_tree_sha: str,
):
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    forged_digest = _write_receipt_with_tree_sha(paths, spec, session, bad_tree_sha)

    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module._verify_generation_receipt(paths, forged_digest)

    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module.write_generation_review_attestation(
            paths, forged_digest, reviewer_identity="reviewer-hex", finding="should fail",
        )


def test_verify_accepts_existing_valid_lowercase_hex_producer_source_tree_sha256(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    legacy_tree_sha = "0123456789abcdef" * 4
    receipt_digest = _write_receipt_with_tree_sha(paths, spec, session, legacy_tree_sha)

    verified = provenance_module._verify_generation_receipt(paths, receipt_digest)
    assert verified.receipt["producer_source_tree_sha256"] == legacy_tree_sha

    att_sha = provenance_module.write_generation_review_attestation(
        paths, receipt_digest, reviewer_identity="reviewer-hex", finding="legacy valid hex",
    )
    assert provenance_module._is_lowercase_hex(att_sha)
