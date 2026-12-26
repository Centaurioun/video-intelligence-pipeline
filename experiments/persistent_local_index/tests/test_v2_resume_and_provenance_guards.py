"""Non-FFmpeg tests for v2 resume link-refusal and adverse-finding guards.

Exercises ``_unchanged_inputs`` and ``_index_generation_lock`` in
``persistent_local_index.indexer`` on synthetic temporary v2 generations
without requiring FFmpeg, model downloads, or protected media.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sqlite3

import numpy as np
import pytest

from persistent_local_index import generation_provenance
from persistent_local_index.indexer import _index_generation_lock, _unchanged_inputs
from persistent_local_index.model_space import build_generation_spec, canonical_json
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)

from conftest import make_spec  # noqa: E402


def _write_json_artifact(directory: Path, payload: dict) -> str:
    raw = canonical_json(payload).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{digest}.json").write_bytes(raw)
    return digest


def _seed_v2_generation(tmp_path: Path, *, finding: str = "approved-for-resume-test"):
    base = make_spec()
    spec = build_generation_spec(
        base.space,
        sampling_interval_seconds=base.sampling_interval_seconds,
        schema_version=2,
        provenance_contract_version=1,
    )
    index_root = tmp_path / "index_v2"
    generation = open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()

    dim = spec.space.embedding_dim
    vector = np.ones((1, dim), dtype=np.float32)
    vector /= np.linalg.norm(vector)
    sample = PersistedSample(
        pts=0,
        timebase_num=1,
        timebase_den=90000,
        pts_time=0.0,
        timestamp_human="00:00:00.000",
        thumbnail_stage_path=generation.staging / "thumb.jpg",
    )
    meta = {
        "size_bytes": 1,
        "stream_index": 0,
        "codec": "h264",
        "width": 64,
        "height": 64,
        "timebase_num": 1,
        "timebase_den": 90000,
        "duration_seconds": 1.0,
        "source_revision": None,
    }
    conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        append_source_segment(
            generation, conn, source_sha256="a" * 64, source_metadata=meta,
            samples=[sample], normalized_vectors=vector, expected_dim=dim,
            stream_index=0, _v2_write_permit=_V2_WRITE_PERMIT,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                ("/synthetic/clip.mp4", "a" * 64, 1, 1, "2026-01-01T00:00:00+00:00"),
            )
    finally:
        conn.close()

    conn = sqlite3.connect(generation.database)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()

    artifacts, rows, vector_bytes = generation_provenance.artifact_set(generation, spec)
    receipt = {
        "schema_version": spec.schema_version,
        "provenance_contract_version": 1,
        "artifact_revision": 1,
        "base_receipt_sha256": None,
        "base_attestation_sha256": None,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "model_identity": spec.space.model_identity,
        "model_revision": spec.space.frozen_revision,
        "weights_sha256": spec.space.weights_sha256,
        "processor_digest": spec.space.processor_digest,
        "image_preprocessing_digest": spec.space.image_preprocessing_digest,
        "runtime_identity": "synthetic-resume-runtime",
        "device": "cpu",
        "execution_authorization_ref": "auth-ref-resume-1",
        "producer_source_sha": "1" * 40,
        "producer_source_tree_sha256": "2" * 64,
        "source_sha256s": list(generation_provenance._complete_source_hashes(generation)),
        "committed_rows": rows,
        "committed_vector_bytes": vector_bytes,
        "artifacts": artifacts,
    }
    receipt_sha = _write_json_artifact(generation.root / "provenance" / "receipts", receipt)
    attestation_sha = generation_provenance.write_generation_review_attestation(
        generation,
        receipt_sha,
        reviewer_identity="resume-reviewer",
        finding=finding,
    )
    return index_root, generation, spec, receipt_sha, attestation_sha


def _tree_snapshot(root: Path) -> list[tuple[str, bool, int | None]]:
    entries: list[tuple[str, bool, int | None]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        base = Path(dirpath)
        for name in dirnames + filenames:
            item = base / name
            info = item.lstat()
            rel = item.relative_to(root).as_posix()
            size = info.st_size if not item.is_dir() or item.is_symlink() else None
            entries.append((rel, item.is_symlink(), size))
    return sorted(entries)


def _replace_with_symlink(target: Path, backup_dir: Path) -> None:
    moved = backup_dir / f"moved_{target.name}"
    target.rename(moved)
    target.symlink_to(moved, target_is_directory=moved.is_dir())


def _add_hardlink_alias(target: Path, alias_dir: Path) -> None:
    os.link(target, alias_dir / f"alias_{target.name}")


@pytest.mark.parametrize(
    "target_kind",
    [
        "index_root_symlink",
        "generations_symlink",
        "generation_root_symlink",
        "creation_lock_symlink",
        "creation_lock_hardlink",
        "writer_lock_symlink",
        "writer_lock_hardlink",
        "manifest_symlink",
        "manifest_hardlink",
        "database_symlink",
        "database_hardlink",
        "vectors_symlink",
        "vectors_hardlink",
        "provenance_symlink",
        "receipts_dir_symlink",
        "attestations_dir_symlink",
        "receipt_file_symlink",
        "receipt_file_hardlink",
        "attestation_file_symlink",
        "attestation_file_hardlink",
    ],
)
def test_v2_resume_paths_refuse_symlinks_and_hardlinks_without_mutating_tree(
    tmp_path: Path, target_kind: str
):
    index_root, generation, spec, receipt_sha, att_sha = _seed_v2_generation(tmp_path)
    external = tmp_path / "external"
    external.mkdir()
    media = tmp_path / "media"
    media.mkdir()

    query_root = index_root
    if target_kind == "index_root_symlink":
        query_root = tmp_path / "index_v2_symlink"
        query_root.symlink_to(index_root, target_is_directory=True)
    elif target_kind == "generations_symlink":
        _replace_with_symlink(index_root / "generations", external)
    elif target_kind == "generation_root_symlink":
        _replace_with_symlink(generation.root, external)
    elif target_kind == "creation_lock_symlink":
        _replace_with_symlink(index_root / "generations" / ".creation.lock", external)
    elif target_kind == "creation_lock_hardlink":
        _add_hardlink_alias(index_root / "generations" / ".creation.lock", external)
    elif target_kind == "writer_lock_symlink":
        _replace_with_symlink(generation.lock, external)
    elif target_kind == "writer_lock_hardlink":
        _add_hardlink_alias(generation.lock, external)
    elif target_kind == "manifest_symlink":
        _replace_with_symlink(generation.manifest, external)
    elif target_kind == "manifest_hardlink":
        _add_hardlink_alias(generation.manifest, external)
    elif target_kind == "database_symlink":
        _replace_with_symlink(generation.database, external)
    elif target_kind == "database_hardlink":
        _add_hardlink_alias(generation.database, external)
    elif target_kind == "vectors_symlink":
        _replace_with_symlink(generation.vectors, external)
    elif target_kind == "vectors_hardlink":
        _add_hardlink_alias(generation.vectors, external)
    elif target_kind == "provenance_symlink":
        _replace_with_symlink(generation.root / "provenance", external)
    elif target_kind == "receipts_dir_symlink":
        _replace_with_symlink(generation.root / "provenance" / "receipts", external)
    elif target_kind == "attestations_dir_symlink":
        _replace_with_symlink(generation.root / "provenance" / "attestations", external)
    elif target_kind == "receipt_file_symlink":
        _replace_with_symlink(
            generation.root / "provenance" / "receipts" / f"{receipt_sha}.json", external
        )
    elif target_kind == "receipt_file_hardlink":
        _add_hardlink_alias(
            generation.root / "provenance" / "receipts" / f"{receipt_sha}.json", external
        )
    elif target_kind == "attestation_file_symlink":
        _replace_with_symlink(
            generation.root / "provenance" / "attestations" / f"{att_sha}.json", external
        )
    elif target_kind == "attestation_file_hardlink":
        _add_hardlink_alias(
            generation.root / "provenance" / "attestations" / f"{att_sha}.json", external
        )

    before = _tree_snapshot(index_root)
    expected_code = "INDEX_HARDLINK_REFUSED" if "hardlink" in target_kind else "INDEX_SYMLINK_REFUSED"

    with pytest.raises(ValueError, match=expected_code):
        _unchanged_inputs(media, query_root, spec, att_sha)
    assert _tree_snapshot(index_root) == before

    with pytest.raises(ValueError, match=expected_code):
        with _index_generation_lock(
            query_root, spec, session=None, base_attestation_sha256=att_sha
        ):
            pass
    assert _tree_snapshot(index_root) == before


@pytest.mark.parametrize("adverse_finding", ["REJECTED", "CORRUPTED", "FAILED", "not approved"])
def test_v2_resume_paths_reject_adverse_findings_without_mutating_tree(
    tmp_path: Path, adverse_finding: str
):
    index_root, _generation, spec, _receipt_sha, att_sha = _seed_v2_generation(
        tmp_path, finding=adverse_finding
    )
    media = tmp_path / "media"
    media.mkdir()
    before = _tree_snapshot(index_root)

    with pytest.raises(ValueError, match="ATTESTATION_FINDING_NOT_APPROVED"):
        _unchanged_inputs(media, index_root, spec, att_sha)
    assert _tree_snapshot(index_root) == before

    with pytest.raises(ValueError, match="ATTESTATION_FINDING_NOT_APPROVED"):
        with _index_generation_lock(
            index_root, spec, session=None, base_attestation_sha256=att_sha
        ):
            pass
    assert _tree_snapshot(index_root) == before


def test_v2_index_generation_lock_refuses_broken_generation_symlink_without_creating_lock(
    tmp_path: Path,
):
    base = make_spec()
    spec = build_generation_spec(
        base.space,
        sampling_interval_seconds=base.sampling_interval_seconds,
        schema_version=2,
        provenance_contract_version=1,
    )
    index_root = tmp_path / "broken_link_root"
    generations = index_root / "generations"
    generations.mkdir(parents=True)
    target = generations / spec.generation_id
    target.symlink_to(tmp_path / "does_not_exist", target_is_directory=True)
    before = _tree_snapshot(index_root)

    with pytest.raises(ValueError, match="INDEX_SYMLINK_REFUSED:GENERATION_ROOT"):
        with _index_generation_lock(index_root, spec, session=None, base_attestation_sha256=None):
            pass

    assert _tree_snapshot(index_root) == before
    assert not (generations / ".creation.lock").exists()
