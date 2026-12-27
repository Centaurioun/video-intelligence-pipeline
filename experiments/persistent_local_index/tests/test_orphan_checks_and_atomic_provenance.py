"""Regressions for Rank 2: fail-closed orphan checks, reuse supersession,
atomic exclusive provenance publication, and CLI attestation digest validation.

All tests are hermetic and synthetic (no ffmpeg, no real model weights, no network).
"""
from __future__ import annotations

import errno
import hashlib
import os
import stat
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import cli, generation_provenance
from persistent_local_index.indexer import index_one_source
from persistent_local_index.model_space import (
    SemanticSpace,
    build_generation_spec,
    canonical_json,
)
from persistent_local_index.search import (
    open_generation_for_query,
    query_generation,
    query_generation_with_locations,
)
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    reconcile_vector_tail,
)

from conftest import deterministic_vector, make_spec


ROW_WIDTH = 768 * 4


def _samples(n: int, *, start_pts: int = 0) -> list[PersistedSample]:
    return [
        PersistedSample(
            pts=start_pts + i * 225000,
            timebase_num=1,
            timebase_den=90000,
            pts_time=(start_pts + i * 225000) / 90000.0,
            timestamp_human=f"00:00:{(start_pts + i * 225000) / 90000.0:06.3f}",
            thumbnail_stage_path=Path(f"stage_{i}.jpg"),
        )
        for i in range(n)
    ]


def _meta(size: int = 1024) -> dict[str, object]:
    return {
        "size_bytes": size,
        "stream_index": 0,
        "codec": "h264",
        "width": 64,
        "height": 48,
        "timebase_num": 1,
        "timebase_den": 90000,
        "duration_seconds": 5.0,
        "source_revision": None,
    }


def _vectors(seeds: list[str]) -> np.ndarray:
    return np.stack([deterministic_vector(s) for s in seeds]).astype(np.float32)


def _register_location(conn, source_sha256: str, path: Path | str, size: int = 1024) -> None:
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO source_locations"
            " (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at)"
            " VALUES (?,?,?,?,?)",
            (str(path), source_sha256, size, 1, "2026-01-01T00:00:00+00:00"),
        )


def _make_v2_generation_and_session(tmp_path: Path):
    space = SemanticSpace(
        model_identity="google/siglip2-base-patch16-224",
        frozen_revision="1" * 40,
        weights_sha256="c" * 64,
        processor_digest="d" * 64,
        image_preprocessing_digest="e" * 64,
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(
        space,
        sampling_interval_seconds=2.5,
        schema_version=2,
        provenance_contract_version=1,
    )
    index_root = tmp_path / "v2-idx"
    paths = open_or_create_generation(
        index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
    )
    (index_root / "generations" / ".creation.lock").touch()
    paths.lock.touch()

    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        sha = "a" * 64
        append_source_segment(
            paths,
            conn,
            source_sha256=sha,
            source_metadata=_meta(),
            samples=_samples(1),
            normalized_vectors=_vectors(["v2-row-0"]),
            expected_dim=768,
            _v2_write_permit=_V2_WRITE_PERMIT,
        )
        _register_location(conn, sha, "/media/v2-a.mp4")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    finally:
        conn.close()

    profile = SimpleNamespace(
        model_id=space.model_identity,
        frozen_revision=space.frozen_revision,
        weights_sha256=space.weights_sha256,
        processor_digest=space.processor_digest,
        image_preprocessing_digest=space.image_preprocessing_digest,
    )
    session = SimpleNamespace(
        profile=profile,
        runtime_identity="synthetic-provenance-test/v1",
        device="cpu",
    )
    return index_root, spec, paths, session


# ---------------------------------------------------------------------------
# 1. Startup & query-open orphan detection (Requirement 2)
# ---------------------------------------------------------------------------


def test_reconcile_and_query_open_reject_orphaned_active_complete_source(tmp_path: Path):
    """An active COMPLETE source_objects row with zero source_locations fails closed."""
    index_root = tmp_path / "idx"
    spec = make_spec()
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    try:
        # append_source_segment commits source_objects (COMPLETE, active=1) without
        # inserting a source_locations row — exact state left by a mid-commit crash.
        append_source_segment(
            paths,
            conn,
            source_sha256="a" * 64,
            source_metadata=_meta(),
            samples=_samples(2),
            normalized_vectors=_vectors(["row-0", "row-1"]),
            expected_dim=768,
        )
        # Also append an uncommitted vector tail to prove reconcile fails BEFORE truncating.
        with paths.vectors.open("ab") as fh:
            fh.write(b"\x00" * ROW_WIDTH)
        size_before = paths.vectors.stat().st_size

        with pytest.raises(ValueError, match="ORPHANED_ACTIVE_SOURCE_OBJECT"):
            reconcile_vector_tail(paths, conn, ROW_WIDTH)
        assert paths.vectors.stat().st_size == size_before
    finally:
        conn.close()

    with pytest.raises(ValueError, match="ORPHANED_ACTIVE_SOURCE_OBJECT"):
        open_generation_for_query(index_root, spec)

    embedder_calls: list[list[str]] = []

    def fail_if_called(texts):
        embedder_calls.append(list(texts))
        raise AssertionError("text_embedder must not be called when generation has orphans")

    with pytest.raises(ValueError, match="ORPHANED_ACTIVE_SOURCE_OBJECT"):
        query_generation(index_root, spec, ["hello"], fail_if_called, top_k=3)
    assert embedder_calls == []

    with pytest.raises(ValueError, match="ORPHANED_ACTIVE_SOURCE_OBJECT"):
        query_generation_with_locations(index_root, spec, ["hello"], fail_if_called, top_k=3)
    assert embedder_calls == []


def test_inactive_superseded_or_failed_rows_without_locations_are_not_orphans(tmp_path: Path):
    """Only active COMPLETE rows without source_locations are orphaned."""
    index_root = tmp_path / "idx"
    spec = make_spec()
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    try:
        append_source_segment(
            paths,
            conn,
            source_sha256="a" * 64,
            source_metadata=_meta(),
            samples=_samples(1),
            normalized_vectors=_vectors(["a-0"]),
            expected_dim=768,
        )
        _register_location(conn, "a" * 64, "/media/a.mp4")
        with conn:
            # SUPERSEDED (active=0) with zero locations -> valid historical state
            conn.execute(
                "INSERT INTO source_objects (source_sha256, size_bytes, stream_index,"
                " codec, width, height, timebase_num, timebase_den, state, active)"
                " VALUES (?, 100, 0, 'h264', 64, 48, 1, 90000, 'SUPERSEDED', 0)",
                ("b" * 64,),
            )
            # FAILED (active=0) with zero locations -> valid
            conn.execute(
                "INSERT INTO source_objects (source_sha256, size_bytes, stream_index,"
                " codec, width, height, timebase_num, timebase_den, state, active)"
                " VALUES (?, 100, 0, 'h264', 64, 48, 1, 90000, 'FAILED', 0)",
                ("c" * 64,),
            )
        assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (1, ROW_WIDTH)
    finally:
        conn.close()

    _, matrix, active_mask, close = open_generation_for_query(index_root, spec)
    try:
        assert matrix.shape == (1, 768)
        assert active_mask.tolist() == [True]
    finally:
        close()


# ---------------------------------------------------------------------------
# 2. COMPLETE reuse supersession regression (Requirement 3)
# ---------------------------------------------------------------------------


def test_complete_reuse_supersedes_old_digest_and_queries_pass(tmp_path: Path):
    """Replacing a v1 file with a previously indexed digest supersedes the old digest."""
    index_root = tmp_path / "idx"
    spec = make_spec()
    paths = open_or_create_generation(index_root, spec)

    media = tmp_path / "media"
    media.mkdir()
    file_a = media / "a.mp4"
    file_b = media / "b.mp4"
    file_a.write_bytes(b"video-content-alpha")
    file_b.write_bytes(b"video-content-beta")
    sha_a = hashlib.sha256(file_a.read_bytes()).hexdigest()
    sha_b = hashlib.sha256(file_b.read_bytes()).hexdigest()

    vec_a = deterministic_vector("alpha-frame")
    vec_b = deterministic_vector("beta-frame")

    conn = connect_db(paths)
    try:
        append_source_segment(
            paths,
            conn,
            source_sha256=sha_a,
            source_metadata=_meta(file_a.stat().st_size),
            samples=_samples(1),
            normalized_vectors=vec_a.reshape(1, -1),
            expected_dim=768,
        )
        _register_location(conn, sha_a, file_a, file_a.stat().st_size)

        append_source_segment(
            paths,
            conn,
            source_sha256=sha_b,
            source_metadata=_meta(file_b.stat().st_size),
            samples=_samples(1, start_pts=225000),
            normalized_vectors=vec_b.reshape(1, -1),
            expected_dim=768,
        )
        _register_location(conn, sha_b, file_b, file_b.stat().st_size)
    finally:
        conn.close()

    # Overwrite b.mp4 with a.mp4's exact bytes -> triggers COMPLETE reuse path.
    file_b.write_bytes(file_a.read_bytes())

    def forbid_embedding(_paths):
        raise AssertionError("COMPLETE reuse path must not re-embed")

    result = index_one_source(file_b, paths, spec, forbid_embedding)
    assert result.disposition == "REUSED_DUPLICATE"
    assert result.source_sha256 == sha_a
    assert result.error is None

    conn = connect_db(paths)
    try:
        old_obj = conn.execute(
            "SELECT state, active FROM source_objects WHERE source_sha256=?", (sha_b,)
        ).fetchone()
        assert (old_obj["state"], old_obj["active"]) == ("SUPERSEDED", 0)
        old_active_samples = conn.execute(
            "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1", (sha_b,)
        ).fetchone()[0]
        assert old_active_samples == 0
        # Startup reconciliation must pass cleanly (no orphaned active COMPLETE rows).
        assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (2, 2 * ROW_WIDTH)
    finally:
        conn.close()

    # Querying with vec_b (exact match for superseded row) must not fail with
    # SOURCE_LOCATION_MISSING and must return only active sha_a rows.
    hits = query_generation_with_locations(
        index_root, spec, ["beta"], lambda _q: vec_b.reshape(1, -1), top_k=5
    )["beta"]
    assert len(hits) == 1
    assert hits[0].source_sha256 == sha_a
    assert hits[0].registered_locations == tuple(sorted((str(file_a), str(file_b))))


# ---------------------------------------------------------------------------
# 3 & 4. Atomic provenance publication & immutability (Requirement 4)
# ---------------------------------------------------------------------------


def test_finalize_receipt_mid_write_failure_cleans_up_and_allows_retry(
    tmp_path: Path, monkeypatch
):
    """Simulated ENOSPC mid-write leaves no truncated receipt and allows clean retry."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )

    real_fsync = os.fsync
    fsync_calls: list[int] = []

    def fail_on_first_fsync(fd: int) -> None:
        fsync_calls.append(fd)
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "fsync", fail_on_first_fsync)
    with pytest.raises(OSError, match="No space left on device"):
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-1"
        )

    receipts_dir = paths.root / "provenance" / "receipts"
    assert list(receipts_dir.iterdir()) == [], "failed write must leave no final or temp files"

    # Restore os.fsync and track parent-directory fsync on retry.
    dir_fsyncs: list[Path] = []
    real_fsync_dir = generation_provenance._fsync_directory

    def spy_fsync_dir(directory: Path) -> None:
        dir_fsyncs.append(directory)
        real_fsync_dir(directory)

    monkeypatch.setattr(os, "fsync", real_fsync)
    monkeypatch.setattr(generation_provenance, "_fsync_directory", spy_fsync_dir)

    receipt = generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-1"
    )
    assert receipt.artifact_revision == 1
    assert dir_fsyncs == [receipts_dir]

    files = list(receipts_dir.iterdir())
    assert len(files) == 1
    receipt_file = files[0]
    info = receipt_file.stat()
    assert stat.S_IMODE(info.st_mode) == 0o444
    assert info.st_nlink == 1

    # Immutability: publishing the exact same receipt twice fails closed.
    original_bytes = receipt_file.read_bytes()
    original_ino = info.st_ino
    with pytest.raises(ValueError, match="PROVENANCE_RECEIPT_ALREADY_EXISTS"):
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-1"
        )
    assert list(receipts_dir.iterdir()) == [receipt_file]
    assert receipt_file.stat().st_ino == original_ino
    assert receipt_file.read_bytes() == original_bytes


def test_write_attestation_mid_write_failure_cleans_up_and_allows_retry(
    tmp_path: Path, monkeypatch
):
    """Simulated ENOSPC during attestation write leaves no truncated file and allows retry."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )
    generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-1"
    )
    receipts = list((paths.root / "provenance" / "receipts").glob("*.json"))
    assert len(receipts) == 1
    receipt_sha256 = receipts[0].stem

    real_fsync = os.fsync

    def fail_fsync(_fd: int) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "fsync", fail_fsync)
    with pytest.raises(OSError, match="No space left on device"):
        generation_provenance.write_generation_review_attestation(
            paths, receipt_sha256, reviewer_identity="reviewer-1", finding="ok"
        )

    attestations_dir = paths.root / "provenance" / "attestations"
    assert list(attestations_dir.iterdir()) == [], "failed attestation write must leave no files"

    dir_fsyncs: list[Path] = []
    real_fsync_dir = generation_provenance._fsync_directory

    def spy_fsync_dir(directory: Path) -> None:
        dir_fsyncs.append(directory)
        real_fsync_dir(directory)

    monkeypatch.setattr(os, "fsync", real_fsync)
    monkeypatch.setattr(generation_provenance, "_fsync_directory", spy_fsync_dir)

    digest = generation_provenance.write_generation_review_attestation(
        paths, receipt_sha256, reviewer_identity="reviewer-1", finding="ok"
    )
    assert len(digest) == 64
    assert dir_fsyncs == [attestations_dir]

    files = list(attestations_dir.iterdir())
    assert len(files) == 1
    att_file = files[0]
    assert att_file.name == f"{digest}.json"
    info = att_file.stat()
    assert stat.S_IMODE(info.st_mode) == 0o444
    assert info.st_nlink == 1

    # Verify the published attestation passes verification cleanly.
    verified = generation_provenance.verify_generation_attestation(paths, digest)
    assert verified.attestation_sha256 == digest
    assert verified.receipt_sha256 == receipt_sha256

    # Immutability: publishing the same attestation twice fails closed.
    original_bytes = att_file.read_bytes()
    original_ino = info.st_ino
    with pytest.raises(ValueError, match="PROVENANCE_ATTESTATION_ALREADY_EXISTS"):
        generation_provenance.write_generation_review_attestation(
            paths, receipt_sha256, reviewer_identity="reviewer-1", finding="ok"
        )
    assert list(attestations_dir.iterdir()) == [att_file]
    assert att_file.stat().st_ino == original_ino
    assert att_file.read_bytes() == original_bytes


# ---------------------------------------------------------------------------
# 5. CLI attestation digest validation before path lookup (Requirement 5)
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
def test_cli_query_rejects_invalid_attestation_digest_before_is_file_probe(
    tmp_path: Path, monkeypatch, capsys, bad_digest: str
):
    """Malformed --generation-attestation-sha256 fails with ATTESTATION_DIGEST_INVALID before lookup."""
    index_root, spec, paths, _ = _make_v2_generation_and_session(tmp_path)
    model_root = tmp_path / "model"
    model_root.mkdir()

    monkeypatch.setattr(cli, "_build_space", lambda _args: spec.space)
    monkeypatch.setattr(cli, "_is_siglip2", lambda *a, **k: True)

    probed_paths: list[str] = []
    real_is_file = Path.is_file

    def spy_is_file(self: Path) -> bool:
        probed_paths.append(str(self))
        return real_is_file(self)

    monkeypatch.setattr(Path, "is_file", spy_is_file)

    code = cli.main(
        [
            "query",
            "--index-root", str(index_root),
            "--model-root", str(model_root),
            "--weights-sha256", spec.space.weights_sha256,
            "--model-identity", spec.space.model_identity,
            "--model-revision", spec.space.frozen_revision,
            "--query", "a red scene",
            "--device", "cpu",
            "--generation-attestation-sha256", bad_digest,
        ]
    )
    assert code == 4
    assert "ATTESTATION_DIGEST_INVALID" in capsys.readouterr().err
    assert not any("attestations" in p for p in probed_paths), (
        f"CLI probed attestation path before digest validation: {probed_paths}"
    )
    assert not any(".." in p or "/etc/passwd" in p for p in probed_paths)


# ---------------------------------------------------------------------------
# 6. Provenance directory-custody & no-follow publication boundaries (R280)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("symlink_level", ["receipts", "provenance", "root"])
def test_finalize_receipt_refuses_preexisting_symlink_ancestor_without_outside_artifact(
    tmp_path: Path, monkeypatch, symlink_level: str
):
    """Pre-existing symlink at root/provenance/receipts fails closed with zero outside writes."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )
    outside_dir = tmp_path / f"outside-{symlink_level}"
    outside_dir.mkdir()

    if symlink_level == "receipts":
        prov_dir = paths.root / "provenance"
        prov_dir.mkdir(parents=True, exist_ok=True)
        (prov_dir / "receipts").symlink_to(outside_dir)
    elif symlink_level == "provenance":
        (paths.root / "provenance").symlink_to(outside_dir)
    else:
        symlink_root = tmp_path / "symlink-gen-root"
        symlink_root.symlink_to(paths.root)
        paths = GenerationPaths(
            root=symlink_root,
            manifest=paths.manifest,
            database=paths.database,
            vectors=paths.vectors,
            thumbs=paths.thumbs,
            staging=paths.staging,
            lock=paths.lock,
        )

    with pytest.raises(ValueError, match="PROVENANCE_UNSAFE_PATH"):
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-symlink"
        )

    assert list(outside_dir.rglob("*")) == [], (
        f"Refused symlink ({symlink_level}) must not create any artifact outside root"
    )
    if symlink_level == "root":
        assert not (paths.root.resolve() / "provenance").exists()


@pytest.mark.parametrize("symlink_level", ["attestations", "provenance"])
def test_write_attestation_refuses_preexisting_symlink_ancestor_without_outside_artifact(
    tmp_path: Path, monkeypatch, symlink_level: str
):
    """Pre-existing symlink at provenance/attestations fails closed with zero outside writes."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )
    generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-att-sym"
    )
    receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem

    outside_dir = tmp_path / f"outside-att-{symlink_level}"
    outside_dir.mkdir()

    if symlink_level == "attestations":
        (paths.root / "provenance" / "attestations").symlink_to(outside_dir)
    else:
        # Move real provenance aside and replace provenance with symlink to outside_dir
        # that only mirrors receipts via symlink or real copy so _verify_generation_receipt passes.
        real_prov = tmp_path / "moved-prov"
        (paths.root / "provenance").rename(real_prov)
        outside_receipts = outside_dir / "receipts"
        outside_receipts.mkdir()
        receipt_src = real_prov / "receipts" / f"{receipt_sha}.json"
        (outside_receipts / f"{receipt_sha}.json").write_bytes(receipt_src.read_bytes())
        (paths.root / "provenance").symlink_to(outside_dir)

    before_outside = sorted(p.relative_to(outside_dir) for p in outside_dir.rglob("*"))
    with pytest.raises(ValueError, match="PROVENANCE_UNSAFE_PATH"):
        generation_provenance.write_generation_review_attestation(
            paths, receipt_sha, reviewer_identity="reviewer-sym", finding="ok"
        )

    after_outside = sorted(p.relative_to(outside_dir) for p in outside_dir.rglob("*"))
    assert after_outside == before_outside, (
        f"Refused attestation symlink ({symlink_level}) must not create outside artifacts"
    )


@pytest.mark.parametrize("relocate_target", ["receipts", "provenance"])
def test_intermediate_ancestor_relocation_during_staging_refuses_before_link(
    tmp_path: Path, monkeypatch, relocate_target: str
):
    """Relocating receipts or provenance out of its validated parent during staging fails closed."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )
    outside_symlink_target = tmp_path / "outside-symlink-target"
    outside_symlink_target.mkdir()
    relocated_dir = tmp_path / f"relocated-{relocate_target}"

    real_fsync = os.fsync
    swapped = False

    def swap_during_file_fsync(fd: int) -> None:
        nonlocal swapped
        real_fsync(fd)
        if not swapped:
            swapped = True
            if relocate_target == "receipts":
                victim = paths.root / "provenance" / "receipts"
            else:
                victim = paths.root / "provenance"
            victim.rename(relocated_dir)
            victim.symlink_to(outside_symlink_target)

    monkeypatch.setattr(os, "fsync", swap_during_file_fsync)
    with pytest.raises(ValueError, match="PROVENANCE_DIRECTORY_RELOCATED"):
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-reloc"
        )

    assert swapped is True
    assert list(outside_symlink_target.rglob("*")) == []
    assert list(relocated_dir.rglob("*.json")) == []
    assert list(relocated_dir.rglob("*.tmp")) == []


def test_in_place_symlink_substitution_after_dirfd_open_never_writes_outside_root(
    tmp_path: Path, monkeypatch
):
    """Replacing receipts pathname with a symlink while keeping parent custody never writes outside."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )
    outside_dir = tmp_path / "outside-swap"
    outside_dir.mkdir()
    renamed_inside = paths.root / "provenance" / "receipts_renamed_inside"

    real_fsync = os.fsync
    swapped = False

    def swap_to_symlink_same_parent(fd: int) -> None:
        nonlocal swapped
        real_fsync(fd)
        if not swapped:
            swapped = True
            receipts_dir = paths.root / "provenance" / "receipts"
            receipts_dir.rename(renamed_inside)
            receipts_dir.symlink_to(outside_dir)

    monkeypatch.setattr(os, "fsync", swap_to_symlink_same_parent)
    generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-same-parent"
    )

    assert swapped is True
    assert list(outside_dir.rglob("*")) == [], (
        "Publication must bind to opened dir_fd, never to the substituted symlink target"
    )
    published = list(renamed_inside.glob("*.json"))
    assert len(published) == 1
    assert list(renamed_inside.glob("*.tmp")) == []


def test_publication_binds_stage_link_unlink_and_fsync_to_same_dir_fd_in_order(
    tmp_path: Path, monkeypatch
):
    """Prove stage, link, temp unlink, and parent fsync all operate on the exact validated dir_fd."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )

    events: list[tuple[str, object]] = []
    real_open = os.open
    real_link = os.link
    real_unlink = os.unlink
    real_fsync = os.fsync

    def spy_open(path, flags, mode=0o777, *, dir_fd=None):
        fd = real_open(path, flags, mode, dir_fd=dir_fd)
        if dir_fd is not None and isinstance(path, str) and path.endswith(".tmp"):
            st = os.fstat(dir_fd)
            events.append(("stage_open", (dir_fd, st.st_dev, st.st_ino, path)))
        return fd

    def spy_link(src, dst, *, src_dir_fd=None, dst_dir_fd=None, follow_symlinks=True):
        st_src = os.fstat(src_dir_fd) if src_dir_fd is not None else None
        st_dst = os.fstat(dst_dir_fd) if dst_dir_fd is not None else None
        events.append(
            (
                "link",
                (
                    src_dir_fd,
                    dst_dir_fd,
                    (st_src.st_dev, st_src.st_ino) if st_src else None,
                    (st_dst.st_dev, st_dst.st_ino) if st_dst else None,
                    src,
                    dst,
                ),
            )
        )
        return real_link(
            src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd, follow_symlinks=follow_symlinks
        )

    def spy_unlink(path, *, dir_fd=None):
        if dir_fd is not None and isinstance(path, str) and path.endswith(".tmp"):
            st = os.fstat(dir_fd)
            events.append(("unlink_tmp", (dir_fd, st.st_dev, st.st_ino, path)))
        return real_unlink(path, dir_fd=dir_fd)

    def spy_fsync(fd: int) -> None:
        st = os.fstat(fd)
        kind = "dir" if stat.S_ISDIR(st.st_mode) else "file"
        events.append(("fsync", (kind, fd, st.st_dev, st.st_ino)))
        return real_fsync(fd)

    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "link", spy_link)
    monkeypatch.setattr(os, "unlink", spy_unlink)
    monkeypatch.setattr(os, "fsync", spy_fsync)
    monkeypatch.setattr(
        os,
        "supports_dir_fd",
        set(os.supports_dir_fd) | {spy_open, spy_link, spy_unlink},
    )

    receipt = generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-bind"
    )
    receipts_dir = paths.root / "provenance" / "receipts"
    dir_st = receipts_dir.stat()
    expected_dev_ino = (dir_st.st_dev, dir_st.st_ino)

    assert [name for name, _ in events] == [
        "stage_open",
        "fsync",
        "link",
        "unlink_tmp",
        "fsync",
    ]
    stage_fd, stage_dev, stage_ino, stage_name = events[0][1]
    file_fsync_kind, _, _, _ = events[1][1]
    link_src_fd, link_dst_fd, link_src_id, link_dst_id, link_src, link_dst = events[2][1]
    unlink_fd, unlink_dev, unlink_ino, unlink_name = events[3][1]
    dir_fsync_kind, dir_fsync_fd, dir_fsync_dev, dir_fsync_ino = events[4][1]

    assert file_fsync_kind == "file"
    assert dir_fsync_kind == "dir"
    assert (stage_dev, stage_ino) == expected_dev_ino
    assert link_src_id == expected_dev_ino
    assert link_dst_id == expected_dev_ino
    assert (unlink_dev, unlink_ino) == expected_dev_ino
    assert (dir_fsync_dev, dir_fsync_ino) == expected_dev_ino
    assert stage_fd == link_src_fd == link_dst_fd == unlink_fd == dir_fsync_fd
    assert "/" not in link_src and "/" not in link_dst
    assert unlink_name == stage_name

    # Verify exact canonical bytes and digest match the published receipt file.
    expected_raw = canonical_json(asdict(receipt)).encode("utf-8")
    expected_digest = hashlib.sha256(expected_raw).hexdigest()
    assert link_dst == f"{expected_digest}.json"
    assert (receipts_dir / link_dst).read_bytes() == expected_raw

    # Also prove attestation publication binds all four operations to the same dir_fd in order.
    events.clear()
    att_digest = generation_provenance.write_generation_review_attestation(
        paths, expected_digest, reviewer_identity="reviewer-bind", finding="ok"
    )
    attestations_dir = paths.root / "provenance" / "attestations"
    att_dir_st = attestations_dir.stat()
    att_expected_dev_ino = (att_dir_st.st_dev, att_dir_st.st_ino)

    assert [name for name, _ in events] == [
        "stage_open",
        "fsync",
        "link",
        "unlink_tmp",
        "fsync",
    ]
    a_stage_fd, a_stage_dev, a_stage_ino, a_stage_name = events[0][1]
    a_file_fsync_kind, _, _, _ = events[1][1]
    a_src_fd, a_dst_fd, a_src_id, a_dst_id, a_src, a_dst = events[2][1]
    a_unlink_fd, a_unlink_dev, a_unlink_ino, a_unlink_name = events[3][1]
    a_dir_fsync_kind, a_dir_fsync_fd, a_dir_fsync_dev, a_dir_fsync_ino = events[4][1]

    assert a_file_fsync_kind == "file"
    assert a_dir_fsync_kind == "dir"
    assert (a_stage_dev, a_stage_ino) == att_expected_dev_ino
    assert a_src_id == att_expected_dev_ino
    assert a_dst_id == att_expected_dev_ino
    assert (a_unlink_dev, a_unlink_ino) == att_expected_dev_ino
    assert (a_dir_fsync_dev, a_dir_fsync_ino) == att_expected_dev_ino
    assert a_stage_fd == a_src_fd == a_dst_fd == a_unlink_fd == a_dir_fsync_fd
    assert "/" not in a_src and "/" not in a_dst
    assert a_unlink_name == a_stage_name
    assert a_dst == f"{att_digest}.json"


@pytest.mark.parametrize("artifact_kind", ["receipt", "attestation"])
@pytest.mark.parametrize("target_kind", ["directory", "fifo", "symlink"])
def test_provenance_publication_refuses_non_regular_targets_deterministically(
    tmp_path: Path, monkeypatch, artifact_kind: str, target_kind: str
):
    """Existing directory, FIFO, or symlink at the target digest path fails closed safely."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )

    if artifact_kind == "receipt":
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-target"
        )
        target_dir = paths.root / "provenance" / "receipts"
        target_file = next(target_dir.glob("*.json"))
        target_file.chmod(0o600)
        target_file.unlink()
    else:
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-target-att"
        )
        receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem
        att_sha = generation_provenance.write_generation_review_attestation(
            paths, receipt_sha, reviewer_identity="reviewer-target", finding="ok"
        )
        target_dir = paths.root / "provenance" / "attestations"
        target_file = target_dir / f"{att_sha}.json"
        target_file.chmod(0o600)
        target_file.unlink()

    outside_dir = tmp_path / f"outside-{artifact_kind}-{target_kind}"
    outside_dir.mkdir()
    outside_victim = outside_dir / "victim.json"

    if target_kind == "directory":
        target_file.mkdir()
    elif target_kind == "fifo":
        os.mkfifo(target_file)
    else:
        target_file.symlink_to(outside_victim)

    with pytest.raises(ValueError, match="PROVENANCE_UNSAFE_TARGET"):
        if artifact_kind == "receipt":
            generation_provenance.finalize_generation_receipt(
                paths, spec, session, revision=1, execution_authorization_ref="auth-ref-target"
            )
        else:
            generation_provenance.write_generation_review_attestation(
                paths, receipt_sha, reviewer_identity="reviewer-target", finding="ok"
            )

    assert not outside_victim.exists(), "Refused symlink target must not create outside artifact"
    assert list(outside_dir.iterdir()) == []
    assert list(target_dir.glob("*.tmp")) == []
    st = os.lstat(target_file)
    if target_kind == "directory":
        assert stat.S_ISDIR(st.st_mode)
    elif target_kind == "fifo":
        assert stat.S_ISFIFO(st.st_mode)
    else:
        assert stat.S_ISLNK(st.st_mode)


@pytest.mark.parametrize(
    ("support_attr", "removed_op"),
    [
        ("supports_dir_fd", os.link),
        ("supports_dir_fd", os.stat),
        ("supports_follow_symlinks", os.stat),
    ],
)
def test_provenance_publication_fails_closed_when_dirfd_primitives_unsupported(
    tmp_path: Path, monkeypatch, support_attr: str, removed_op
):
    """If the platform lacks required dir_fd or no-follow primitives, publication refuses."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path)
    monkeypatch.setattr(
        generation_provenance, "authentic_session_matches_space", lambda s, sp: True
    )
    monkeypatch.setattr(os, support_attr, set(getattr(os, support_attr)) - {removed_op})

    with pytest.raises(ValueError, match="PROVENANCE_UNSUPPORTED_DIRFD_PLATFORM"):
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-nodirfd"
        )
    assert not (paths.root / "provenance").exists()

