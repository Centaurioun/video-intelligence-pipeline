"""Regression tests for atomic index commits, reuse supersession, provenance writes, and CLI digest validation.

Covers Finding ID:
vip:persistent-local-index:non-atomic-commit-and-provenance-writes:indexer.index_one_source+generation_provenance
"""
from __future__ import annotations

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
from persistent_local_index.search import query_generation, query_generation_with_locations
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import deterministic_vector, make_image_embedder, make_spec, make_text_embedder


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
            frame_path.write_bytes(f"frame:{source_digest}:{idx}".encode("utf-8"))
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
        thumb.write_bytes(f"thumb-{i}".encode("utf-8"))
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
# Finding OT-2026-012: Package-wide producer source tree hash & hex validation
# ---------------------------------------------------------------------------


def _copy_package_tree(destination: Path) -> Path:
    source_pkg = Path(provenance_module.__file__).resolve().parent
    shutil.copytree(source_pkg, destination)
    return destination


def _finalize_tree_digest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    pkg_dir: Path,
    label: str,
) -> str:
    paths, spec, session = _make_v2_generation_and_session(
        tmp_path / label, monkeypatch
    )
    monkeypatch.setattr(provenance_module, "_producer_source_root", lambda: pkg_dir)
    receipt = provenance_module.finalize_generation_receipt(
        paths,
        spec,
        session,
        revision=1,
        execution_authorization_ref=f"auth-{label}",
    )
    return receipt.producer_source_tree_sha256


@pytest.mark.parametrize(
    "module_name",
    [
        "media.py",
        "local_model.py",
        "model_profile.py",
        "embedding.py",
        "__init__.py",
    ],
)
def test_producer_source_tree_hash_detects_edits_to_previously_omitted_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, module_name: str
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg")
    baseline = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "base")

    target = pkg_dir / module_name
    target.write_bytes(target.read_bytes() + b"\n# dirty edit\n")
    modified = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "edited")

    assert modified != baseline
    assert len(modified) == 64


def test_producer_source_tree_hash_includes_new_module_and_excludes_tests_pycache_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg")
    baseline = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "base")

    (pkg_dir / "tests" / "test_extra_ignored.py").write_text("x = 1\n", encoding="utf-8")
    pycache_dir = pkg_dir / "__pycache__"
    pycache_dir.mkdir(exist_ok=True)
    (pycache_dir / "ignored.py").write_text("x = 2\n", encoding="utf-8")
    (pkg_dir / ".hidden_scratch.py").write_text("x = 3\n", encoding="utf-8")
    hidden_dir = pkg_dir / ".hidden_pkg"
    hidden_dir.mkdir(exist_ok=True)
    (hidden_dir / "ignored_nested.py").write_text("x = 4\n", encoding="utf-8")

    after_excluded = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "excluded")
    assert after_excluded == baseline

    (pkg_dir / "new_runtime_helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    after_added = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "added")
    assert after_added != baseline


def test_producer_source_tree_hash_rejects_symlinks_non_regular_and_empty_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg_symlink")
    outside = tmp_path / "outside.py"
    outside.write_text("SECRET = 1\n", encoding="utf-8")
    (pkg_dir / "linked_mod.py").symlink_to(outside)

    with pytest.raises(ValueError, match="PRODUCER_SOURCE_TREE_NON_REGULAR_FILE"):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "symlink")

    pkg_dir_nonreg = _copy_package_tree(tmp_path / "pkg_dir_py")
    (pkg_dir_nonreg / "fake_dir.py").mkdir()
    with pytest.raises(ValueError, match="PRODUCER_SOURCE_TREE_NON_REGULAR_FILE"):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir_nonreg, "dir_py")

    empty_dir = tmp_path / "empty_pkg"
    empty_dir.mkdir()
    with pytest.raises(ValueError, match="PRODUCER_SOURCE_TREE_EMPTY"):
        _finalize_tree_digest(tmp_path, monkeypatch, empty_dir, "empty")


def test_producer_source_tree_hash_propagates_nested_scandir_failure_with_readable_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = tmp_path / "pkg_unreadable_nested"
    pkg_dir.mkdir()
    (pkg_dir / "readable_sibling.py").write_text("VALUE = 1\n", encoding="utf-8")
    nested_pkg = pkg_dir / "nested_pkg"
    nested_pkg.mkdir()
    (nested_pkg / "hidden_inside.py").write_text("VALUE = 2\n", encoding="utf-8")

    real_scandir = os.scandir

    def failing_scandir(path: os.PathLike[str] | str = "."):
        if Path(path) == nested_pkg:
            raise PermissionError(errno.EACCES, "Permission denied", str(nested_pkg))
        return real_scandir(path)

    monkeypatch.setattr(provenance_module.os, "scandir", failing_scandir)
    with pytest.raises(
        ValueError, match="PRODUCER_SOURCE_TREE_TRAVERSAL_FAILED:nested_pkg"
    ):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "unreadable_nested")


def test_producer_source_tree_hash_rejects_non_excluded_symlink_package_dir_without_following(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg_symlink_dir")
    outside_pkg = tmp_path / "outside_subpkg"
    outside_pkg.mkdir()
    (outside_pkg / "__init__.py").write_text("SECRET = 1\n", encoding="utf-8")
    linked_subpkg = pkg_dir / "linked_subpkg"
    linked_subpkg.symlink_to(outside_pkg, target_is_directory=True)

    scanned_paths: list[Path] = []
    real_scandir = os.scandir

    def spy_scandir(path: os.PathLike[str] | str = "."):
        scanned_paths.append(Path(path))
        return real_scandir(path)

    monkeypatch.setattr(provenance_module.os, "scandir", spy_scandir)
    with pytest.raises(
        ValueError, match="PRODUCER_SOURCE_TREE_SYMLINK_DIR:linked_subpkg"
    ):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "symlink_dir")

    assert linked_subpkg not in scanned_paths
    assert outside_pkg not in scanned_paths


def test_producer_source_tree_hash_framing_prevents_boundary_ambiguity(tmp_path: Path):
    pkg_a = tmp_path / "pkg_a"
    pkg_b = tmp_path / "pkg_b"
    pkg_a.mkdir()
    pkg_b.mkdir()
    (pkg_a / "a.py").write_bytes(b"123")
    (pkg_a / "b.py").write_bytes(b"45")
    (pkg_b / "a.py").write_bytes(b"123\x00b.py\x0045")
    (pkg_b / "b.py").write_bytes(b"")

    assert provenance_module._producer_source_tree_sha256(
        pkg_a
    ) != provenance_module._producer_source_tree_sha256(pkg_b)


def _write_tampered_receipt_tree_sha(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tree_sha: object,
) -> tuple[object, str]:
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    receipt = provenance_module.finalize_generation_receipt(
        paths,
        spec,
        session,
        revision=1,
        execution_authorization_ref="auth-hex-check",
    )
    payload = asdict(receipt)
    payload["producer_source_tree_sha256"] = tree_sha
    raw = canonical_json(payload).encode()
    digest = hashlib.sha256(raw).hexdigest()
    receipt_path = paths.root / "provenance" / "receipts" / f"{digest}.json"
    receipt_path.write_bytes(raw)
    return paths, digest


@pytest.mark.parametrize(
    "bad_tree_sha",
    [
        "Z" * 64,
        "A" * 64,
        "a" * 63,
        "a" * 65,
        "0" * 63 + "F",
        12345,
        None,
    ],
)
def test_verify_receipt_and_attestation_reject_invalid_producer_tree_sha(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_tree_sha: object
):
    paths, receipt_sha = _write_tampered_receipt_tree_sha(
        tmp_path, monkeypatch, bad_tree_sha
    )
    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module._verify_generation_receipt(paths, receipt_sha)
    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module.write_generation_review_attestation(
            paths,
            receipt_sha,
            reviewer_identity="reviewer-hex",
            finding="should fail closed on malformed tree sha",
        )


def test_verify_receipt_preserves_compatibility_with_valid_lowercase_hex_tree_sha(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    historical_tree_sha = "0123456789abcdef" * 4
    paths, receipt_sha = _write_tampered_receipt_tree_sha(
        tmp_path, monkeypatch, historical_tree_sha
    )
    verified = provenance_module._verify_generation_receipt(paths, receipt_sha)
    assert verified.receipt["producer_source_tree_sha256"] == historical_tree_sha
    att_sha = provenance_module.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="reviewer-compat",
        finding="valid historical lowercase hex tree sha",
    )
    assert len(att_sha) == 64
