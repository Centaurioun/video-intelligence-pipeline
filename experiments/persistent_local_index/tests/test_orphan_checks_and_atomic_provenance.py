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
from persistent_local_index.model_space import SemanticSpace, build_generation_spec, canonical_json
from persistent_local_index.search import (
    open_generation_for_query, query_generation, query_generation_with_locations,
)
from persistent_local_index.storage import (
    GenerationPaths, PersistedSample, _V2_WRITE_PERMIT, append_source_segment,
    connect_db, open_or_create_generation, reconcile_vector_tail,
)
from conftest import deterministic_vector, make_spec

ROW_WIDTH = 768 * 4


def _samples(n: int, *, start_pts: int = 0) -> list[PersistedSample]:
    return [
        PersistedSample(
            pts=start_pts + i * 225000, timebase_num=1, timebase_den=90000,
            pts_time=(start_pts + i * 225000) / 90000.0,
            timestamp_human=f"00:00:{(start_pts + i * 225000) / 90000.0:06.3f}",
            thumbnail_stage_path=Path(f"stage_{i}.jpg"),
        )
        for i in range(n)
    ]


def _meta(size: int = 1024) -> dict[str, object]:
    return {
        "size_bytes": size, "stream_index": 0, "codec": "h264", "width": 64, "height": 48,
        "timebase_num": 1, "timebase_den": 90000, "duration_seconds": 5.0, "source_revision": None,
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


def _append_file(paths, conn, entry: tuple[Path, str, int]) -> str:
    file_path, seed, start_pts = entry
    raw = file_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    vec = deterministic_vector(seed).reshape(1, -1)
    append_source_segment(
        paths, conn, source_sha256=sha, source_metadata=_meta(len(raw)),
        samples=_samples(1, start_pts=start_pts), normalized_vectors=vec, expected_dim=768,
    )
    _register_location(conn, sha, file_path, len(raw))
    return sha


def _make_v2_generation_and_session(tmp_path: Path, monkeypatch=None):
    space = SemanticSpace(
        model_identity="google/siglip2-base-patch16-224", frozen_revision="1" * 40,
        weights_sha256="c" * 64, processor_digest="d" * 64, image_preprocessing_digest="e" * 64,
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        embedding_dim=768, dtype="float32", normalization="l2",
    )
    spec = build_generation_spec(space, sampling_interval_seconds=2.5, schema_version=2, provenance_contract_version=1)
    index_root = tmp_path / "v2-idx"
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()
    paths.lock.touch()
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        sha = "a" * 64
        append_source_segment(
            paths, conn, source_sha256=sha, source_metadata=_meta(), samples=_samples(1),
            normalized_vectors=_vectors(["v2-row-0"]), expected_dim=768, _v2_write_permit=_V2_WRITE_PERMIT,
        )
        _register_location(conn, sha, "/media/v2-a.mp4")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    finally:
        conn.close()
    profile = SimpleNamespace(
        model_id=space.model_identity, frozen_revision=space.frozen_revision,
        weights_sha256=space.weights_sha256, processor_digest=space.processor_digest,
        image_preprocessing_digest=space.image_preprocessing_digest,
    )
    session = SimpleNamespace(profile=profile, runtime_identity="synthetic-provenance-test/v1", device="cpu")
    if monkeypatch is not None:
        monkeypatch.setattr(generation_provenance, "authentic_session_matches_space", lambda s, sp: True)
    return index_root, spec, paths, session


def test_reconcile_and_query_open_reject_orphaned_active_complete_source(tmp_path: Path):
    """An active COMPLETE source_objects row with zero source_locations fails closed."""
    index_root, spec = tmp_path / "idx", make_spec()
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    try:
        append_source_segment(
            paths, conn, source_sha256="a" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=_vectors(["row-0", "row-1"]), expected_dim=768,
        )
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
    with pytest.raises(ValueError, match="ORPHANED_ACTIVE_SOURCE_OBJECT"):
        query_generation_with_locations(index_root, spec, ["hello"], fail_if_called, top_k=3)
    assert embedder_calls == []


def test_inactive_superseded_or_failed_rows_without_locations_are_not_orphans(tmp_path: Path):
    """Only active COMPLETE rows without source_locations are orphaned."""
    index_root, spec = tmp_path / "idx", make_spec()
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    try:
        append_source_segment(
            paths, conn, source_sha256="a" * 64, source_metadata=_meta(),
            samples=_samples(1), normalized_vectors=_vectors(["a-0"]), expected_dim=768,
        )
        _register_location(conn, "a" * 64, "/media/a.mp4")
        with conn:
            for sha, state in (("b" * 64, "SUPERSEDED"), ("c" * 64, "FAILED")):
                conn.execute(
                    "INSERT INTO source_objects (source_sha256, size_bytes, stream_index,"
                    " codec, width, height, timebase_num, timebase_den, state, active)"
                    " VALUES (?, 100, 0, 'h264', 64, 48, 1, 90000, ?, 0)",
                    (sha, state),
                )
        assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (1, ROW_WIDTH)
    finally:
        conn.close()

    _, matrix, active_mask, close = open_generation_for_query(index_root, spec)
    try:
        assert matrix.shape == (1, 768) and active_mask.tolist() == [True]
    finally:
        close()


def test_complete_reuse_supersedes_old_digest_and_queries_pass(tmp_path: Path):
    """Replacing a v1 file with a previously indexed digest supersedes the old digest."""
    index_root, spec = tmp_path / "idx", make_spec()
    paths = open_or_create_generation(index_root, spec)
    media = tmp_path / "media"
    media.mkdir()
    file_a, file_b = media / "a.mp4", media / "b.mp4"
    file_a.write_bytes(b"video-content-alpha")
    file_b.write_bytes(b"video-content-beta")
    vec_b = deterministic_vector("beta-frame")

    conn = connect_db(paths)
    try:
        sha_a = _append_file(paths, conn, (file_a, "alpha-frame", 0))
        sha_b = _append_file(paths, conn, (file_b, "beta-frame", 225000))
    finally:
        conn.close()

    file_b.write_bytes(file_a.read_bytes())
    result = index_one_source(file_b, paths, spec, lambda _p: (_ for _ in ()).throw(AssertionError("no re-embed")))
    assert (result.disposition, result.source_sha256, result.error) == ("REUSED_DUPLICATE", sha_a, None)

    conn = connect_db(paths)
    try:
        old_obj = conn.execute("SELECT state, active FROM source_objects WHERE source_sha256=?", (sha_b,)).fetchone()
        assert (old_obj["state"], old_obj["active"]) == ("SUPERSEDED", 0)
        assert conn.execute("SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1", (sha_b,)).fetchone()[0] == 0
        assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (2, 2 * ROW_WIDTH)
    finally:
        conn.close()

    hits = query_generation_with_locations(index_root, spec, ["beta"], lambda _q: vec_b.reshape(1, -1), top_k=5)["beta"]
    assert len(hits) == 1 and hits[0].source_sha256 == sha_a
    assert hits[0].registered_locations == tuple(sorted((str(file_a), str(file_b))))


# ---------------------------------------------------------------------------
# 3 & 4. Atomic provenance publication & immutability (Requirement 4)
# ---------------------------------------------------------------------------


def _assert_enospc_retry_and_immutability(monkeypatch, target_dir: Path, publish_fn, already_exists_error: str):
    real_fsync = os.fsync

    def fail_fsync(_fd: int) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "fsync", fail_fsync)
    with pytest.raises(OSError, match="No space left on device"):
        publish_fn()
    assert list(target_dir.iterdir()) == [], "failed write must leave no final or temp files"

    dir_fsyncs: list[Path] = []
    real_fsync_dir = generation_provenance._fsync_directory

    def spy_fsync_dir(directory: Path) -> None:
        dir_fsyncs.append(directory)
        real_fsync_dir(directory)

    monkeypatch.setattr(os, "fsync", real_fsync)
    monkeypatch.setattr(generation_provenance, "_fsync_directory", spy_fsync_dir)

    result = publish_fn()
    assert dir_fsyncs == [target_dir]
    files = list(target_dir.iterdir())
    assert len(files) == 1
    published = files[0]
    info = published.stat()
    assert stat.S_IMODE(info.st_mode) == 0o444
    assert info.st_nlink == 1

    original_bytes, original_ino = published.read_bytes(), info.st_ino
    with pytest.raises(ValueError, match=already_exists_error):
        publish_fn()
    assert list(target_dir.iterdir()) == [published]
    assert published.stat().st_ino == original_ino
    assert published.read_bytes() == original_bytes
    return result, published


def test_finalize_receipt_mid_write_failure_cleans_up_and_allows_retry(tmp_path: Path, monkeypatch):
    """Simulated ENOSPC mid-write leaves no truncated receipt and allows clean retry."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    receipt, _ = _assert_enospc_retry_and_immutability(
        monkeypatch,
        paths.root / "provenance" / "receipts",
        lambda: generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-1"
        ),
        "PROVENANCE_RECEIPT_ALREADY_EXISTS",
    )
    assert receipt.artifact_revision == 1


def test_write_attestation_mid_write_failure_cleans_up_and_allows_retry(tmp_path: Path, monkeypatch):
    """Simulated ENOSPC during attestation write leaves no truncated file and allows retry."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-1"
    )
    receipt_sha256 = next((paths.root / "provenance" / "receipts").glob("*.json")).stem

    digest, att_file = _assert_enospc_retry_and_immutability(
        monkeypatch,
        paths.root / "provenance" / "attestations",
        lambda: generation_provenance.write_generation_review_attestation(
            paths, receipt_sha256, reviewer_identity="reviewer-1", finding="ok"
        ),
        "PROVENANCE_ATTESTATION_ALREADY_EXISTS",
    )
    assert len(digest) == 64
    assert att_file.name == f"{digest}.json"
    verified = generation_provenance.verify_generation_attestation(paths, digest)
    assert (verified.attestation_sha256, verified.receipt_sha256) == (digest, receipt_sha256)


# ---------------------------------------------------------------------------
# 5. CLI attestation digest validation before path lookup (Requirement 5)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_digest", ["../../manifest", "/etc/passwd", "A" * 64, "0" * 63, "g" * 64, ""])
def test_cli_query_rejects_invalid_attestation_digest_before_is_file_probe(
    tmp_path: Path, monkeypatch, capsys, bad_digest: str
):
    """Malformed --generation-attestation-sha256 fails with ATTESTATION_DIGEST_INVALID before lookup."""
    index_root, spec, _, _ = _make_v2_generation_and_session(tmp_path)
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
    code = cli.main([
        "query", "--index-root", str(index_root), "--model-root", str(model_root),
        "--weights-sha256", spec.space.weights_sha256, "--model-identity", spec.space.model_identity,
        "--model-revision", spec.space.frozen_revision, "--query", "a red scene",
        "--device", "cpu", "--generation-attestation-sha256", bad_digest,
    ])
    assert code == 4
    assert "ATTESTATION_DIGEST_INVALID" in capsys.readouterr().err
    assert not any("attestations" in p for p in probed_paths)
    assert not any(".." in p or "/etc/passwd" in p for p in probed_paths)


# ---------------------------------------------------------------------------
# 6. Provenance directory-custody & no-follow publication boundaries (R280)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("symlink_level", ["receipts", "provenance", "root"])
def test_finalize_receipt_refuses_preexisting_symlink_ancestor_without_outside_artifact(
    tmp_path: Path, monkeypatch, symlink_level: str
):
    """Pre-existing symlink at root/provenance/receipts fails closed with zero outside writes."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    outside_dir = tmp_path / f"outside-{symlink_level}"
    outside_dir.mkdir()

    if symlink_level == "receipts":
        (paths.root / "provenance").mkdir(parents=True, exist_ok=True)
        (paths.root / "provenance" / "receipts").symlink_to(outside_dir)
    elif symlink_level == "provenance":
        (paths.root / "provenance").symlink_to(outside_dir)
    else:
        symlink_root = tmp_path / "symlink-gen-root"
        symlink_root.symlink_to(paths.root)
        paths = GenerationPaths(
            root=symlink_root, manifest=paths.manifest, database=paths.database,
            vectors=paths.vectors, thumbs=paths.thumbs, staging=paths.staging, lock=paths.lock,
        )

    with pytest.raises(ValueError, match="PROVENANCE_UNSAFE_PATH"):
        generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref="auth-ref-symlink"
        )
    assert list(outside_dir.rglob("*")) == []
    if symlink_level == "root":
        assert not (paths.root.resolve() / "provenance").exists()


@pytest.mark.parametrize("symlink_level", ["attestations", "provenance"])
def test_write_attestation_refuses_preexisting_symlink_ancestor_without_outside_artifact(
    tmp_path: Path, monkeypatch, symlink_level: str
):
    """Pre-existing symlink at provenance/attestations fails closed with zero outside writes."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-att-sym"
    )
    receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem
    outside_dir = tmp_path / f"outside-att-{symlink_level}"
    outside_dir.mkdir()

    if symlink_level == "attestations":
        (paths.root / "provenance" / "attestations").symlink_to(outside_dir)
    else:
        real_prov = tmp_path / "moved-prov"
        (paths.root / "provenance").rename(real_prov)
        outside_receipts = outside_dir / "receipts"
        outside_receipts.mkdir()
        (outside_receipts / f"{receipt_sha}.json").write_bytes((real_prov / "receipts" / f"{receipt_sha}.json").read_bytes())
        (paths.root / "provenance").symlink_to(outside_dir)

    before_outside = sorted(p.relative_to(outside_dir) for p in outside_dir.rglob("*"))
    with pytest.raises(ValueError, match="PROVENANCE_UNSAFE_PATH"):
        generation_provenance.write_generation_review_attestation(
            paths, receipt_sha, reviewer_identity="reviewer-sym", finding="ok"
        )
    assert sorted(p.relative_to(outside_dir) for p in outside_dir.rglob("*")) == before_outside


@pytest.mark.parametrize("relocate_target", ["receipts", "provenance"])
def test_intermediate_ancestor_relocation_during_staging_refuses_before_link(
    tmp_path: Path, monkeypatch, relocate_target: str
):
    """Relocating receipts or provenance out of its validated parent during staging fails closed."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    outside_symlink_target = tmp_path / "outside-symlink-target"
    outside_symlink_target.mkdir()
    relocated_dir = tmp_path / f"relocated-{relocate_target}"
    victim = paths.root / "provenance" / "receipts" if relocate_target == "receipts" else paths.root / "provenance"

    real_fsync, swapped = os.fsync, False

    def swap_during_file_fsync(fd: int) -> None:
        nonlocal swapped
        real_fsync(fd)
        if not swapped:
            swapped = True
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


def test_in_place_symlink_substitution_after_dirfd_open_never_writes_outside_root(tmp_path: Path, monkeypatch):
    """Replacing receipts pathname with a symlink while keeping parent custody never writes outside."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    outside_dir = tmp_path / "outside-swap"
    outside_dir.mkdir()
    renamed_inside = paths.root / "provenance" / "receipts_renamed_inside"

    real_fsync, swapped = os.fsync, False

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
    assert list(outside_dir.rglob("*")) == []
    assert len(list(renamed_inside.glob("*.json"))) == 1
    assert list(renamed_inside.glob("*.tmp")) == []


def _is_dirfd_tmp_path(path: object, dir_fd: int | None) -> bool:
    if dir_fd is None or not isinstance(path, str):
        return False
    return path.endswith(".tmp")


def _fd_identity(fd: int | None) -> tuple[int, int] | None:
    if fd is None:
        return None
    st = os.fstat(fd)
    return (st.st_dev, st.st_ino)


def _install_dirfd_publication_spy(monkeypatch) -> list[tuple[str, tuple]]:
    events: list[tuple[str, tuple]] = []
    real_open, real_link, real_unlink, real_fsync = os.open, os.link, os.unlink, os.fsync

    def spy_open(path, flags, mode=0o777, *, dir_fd=None):
        fd = real_open(path, flags, mode, dir_fd=dir_fd)
        if _is_dirfd_tmp_path(path, dir_fd):
            events.append(("stage_open", (dir_fd, _fd_identity(dir_fd), path)))
        return fd

    def spy_link(src, dst, **kwargs):
        src_fd, dst_fd = kwargs.get("src_dir_fd"), kwargs.get("dst_dir_fd")
        events.append(("link", (src_fd, dst_fd, _fd_identity(src_fd), _fd_identity(dst_fd), src, dst)))
        return real_link(src, dst, **kwargs)

    def spy_unlink(path, *, dir_fd=None):
        if _is_dirfd_tmp_path(path, dir_fd):
            events.append(("unlink_tmp", (dir_fd, _fd_identity(dir_fd), path)))
        return real_unlink(path, dir_fd=dir_fd)

    def spy_fsync(fd: int) -> None:
        st = os.fstat(fd)
        kind = "dir" if stat.S_ISDIR(st.st_mode) else "file"
        events.append(("fsync", (kind, fd, (st.st_dev, st.st_ino))))
        return real_fsync(fd)

    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "link", spy_link)
    monkeypatch.setattr(os, "unlink", spy_unlink)
    monkeypatch.setattr(os, "fsync", spy_fsync)
    monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {spy_open, spy_link, spy_unlink})
    return events


def _assert_bound_publication_events(events: list[tuple[str, tuple]], target_dir: Path, expected_name: str) -> None:
    dir_st = target_dir.stat()
    expected_id = (dir_st.st_dev, dir_st.st_ino)
    assert [name for name, _ in events] == ["stage_open", "fsync", "link", "unlink_tmp", "fsync"]
    stage_fd, stage_id, stage_name = events[0][1]
    file_fsync_kind, _, _ = events[1][1]
    src_fd, dst_fd, src_id, dst_id, link_src, link_dst = events[2][1]
    unlink_fd, unlink_id, unlink_name = events[3][1]
    dir_fsync_kind, dir_fsync_fd, dir_fsync_id = events[4][1]

    assert (file_fsync_kind, dir_fsync_kind) == ("file", "dir")
    assert stage_id == src_id == dst_id == unlink_id == dir_fsync_id == expected_id
    assert stage_fd == src_fd == dst_fd == unlink_fd == dir_fsync_fd
    assert "/" not in link_src and "/" not in link_dst
    assert (unlink_name, link_dst) == (stage_name, expected_name)


def test_publication_binds_stage_link_unlink_and_fsync_to_same_dir_fd_in_order(tmp_path: Path, monkeypatch):
    """Prove stage, link, temp unlink, and parent fsync all operate on the exact validated dir_fd."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    events = _install_dirfd_publication_spy(monkeypatch)

    receipt = generation_provenance.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="auth-ref-bind"
    )
    receipts_dir = paths.root / "provenance" / "receipts"
    expected_raw = canonical_json(asdict(receipt)).encode("utf-8")
    expected_digest = hashlib.sha256(expected_raw).hexdigest()
    _assert_bound_publication_events(events, receipts_dir, f"{expected_digest}.json")
    assert (receipts_dir / f"{expected_digest}.json").read_bytes() == expected_raw

    events.clear()
    att_digest = generation_provenance.write_generation_review_attestation(
        paths, expected_digest, reviewer_identity="reviewer-bind", finding="ok"
    )
    _assert_bound_publication_events(events, paths.root / "provenance" / "attestations", f"{att_digest}.json")


def _prepare_removed_provenance_target(paths, spec, session, artifact_kind: str):
    auth_ref = "auth-ref-target" if artifact_kind == "receipt" else "auth-ref-target-att"
    generation_provenance.finalize_generation_receipt(paths, spec, session, revision=1, execution_authorization_ref=auth_ref)
    receipts_dir = paths.root / "provenance" / "receipts"
    if artifact_kind == "receipt":
        target_dir, target_file = receipts_dir, next(receipts_dir.glob("*.json"))
        republish = lambda: generation_provenance.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref=auth_ref
        )
    else:
        receipt_sha = next(receipts_dir.glob("*.json")).stem
        att_sha = generation_provenance.write_generation_review_attestation(
            paths, receipt_sha, reviewer_identity="reviewer-target", finding="ok"
        )
        target_dir = paths.root / "provenance" / "attestations"
        target_file = target_dir / f"{att_sha}.json"
        republish = lambda: generation_provenance.write_generation_review_attestation(
            paths, receipt_sha, reviewer_identity="reviewer-target", finding="ok"
        )
    target_file.chmod(0o600)
    target_file.unlink()
    return target_dir, target_file, republish


def _create_non_regular_target(target_file: Path, target_kind: str, outside_victim: Path):
    creators = {
        "directory": lambda: target_file.mkdir(),
        "fifo": lambda: os.mkfifo(target_file),
        "symlink": lambda: target_file.symlink_to(outside_victim),
    }
    predicates = {"directory": stat.S_ISDIR, "fifo": stat.S_ISFIFO, "symlink": stat.S_ISLNK}
    creators[target_kind]()
    return predicates[target_kind]


@pytest.mark.parametrize("artifact_kind", ["receipt", "attestation"])
@pytest.mark.parametrize("target_kind", ["directory", "fifo", "symlink"])
def test_provenance_publication_refuses_non_regular_targets_deterministically(
    tmp_path: Path, monkeypatch, artifact_kind: str, target_kind: str
):
    """Existing directory, FIFO, or symlink at the target digest path fails closed safely."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    target_dir, target_file, republish = _prepare_removed_provenance_target(paths, spec, session, artifact_kind)
    outside_dir = tmp_path / f"outside-{artifact_kind}-{target_kind}"
    outside_dir.mkdir()
    outside_victim = outside_dir / "victim.json"
    mode_predicate = _create_non_regular_target(target_file, target_kind, outside_victim)
    with pytest.raises(ValueError, match="PROVENANCE_UNSAFE_TARGET"):
        republish()
    assert (not outside_victim.exists(), list(outside_dir.iterdir()), list(target_dir.glob("*.tmp"))) == (True, [], [])
    assert mode_predicate(os.lstat(target_file).st_mode)


@pytest.mark.parametrize(
    ("support_attr", "removed_op"),
    [("supports_dir_fd", os.link), ("supports_dir_fd", os.stat), ("supports_follow_symlinks", os.stat)],
)
def test_provenance_publication_fails_closed_when_dirfd_primitives_unsupported(
    tmp_path: Path, monkeypatch, support_attr: str, removed_op
):
    """If the platform lacks required dir_fd or no-follow primitives, publication refuses."""
    _, spec, paths, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    monkeypatch.setattr(os, support_attr, set(getattr(os, support_attr)) - {removed_op})
    with pytest.raises(ValueError, match="PROVENANCE_UNSUPPORTED_DIRFD_PLATFORM"):
        generation_provenance.finalize_generation_receipt(paths, spec, session, revision=1, execution_authorization_ref="auth-ref-nodirfd")
    assert not (paths.root / "provenance").exists()
