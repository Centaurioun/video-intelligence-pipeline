"""Attestation verification tests for persistent_local_index.search.query_generation."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sqlite3

import numpy as np
import pytest

from persistent_local_index import generation_provenance
from persistent_local_index.model_space import build_generation_spec, canonical_json
from persistent_local_index.search import open_generation_for_query, query_generation
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)

from conftest import make_spec, make_text_embedder  # noqa: E402


def _write_json_artifact(directory: Path, payload: dict) -> str:
    raw = canonical_json(payload).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{digest}.json").write_bytes(raw)
    return digest


def _seed_synthetic_row(paths, spec, *, permit) -> None:
    dim = spec.space.embedding_dim
    vector = np.ones((1, dim), dtype=np.float32)
    vector /= np.linalg.norm(vector)
    sample = PersistedSample(
        pts=0,
        timebase_num=1,
        timebase_den=90000,
        pts_time=0.0,
        timestamp_human="00:00:00.000",
        thumbnail_stage_path=paths.staging / "thumb.jpg",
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
    conn = connect_db(paths, _v2_write_permit=permit)
    try:
        append_source_segment(
            paths, conn, source_sha256="a" * 64, source_metadata=meta,
            samples=[sample], normalized_vectors=vector, expected_dim=dim,
            stream_index=0, _v2_write_permit=permit,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                ("/synthetic/clip.mp4", "a" * 64, 1, 1, "2026-01-01T00:00:00+00:00"),
            )
    finally:
        conn.close()


def _build_receipt_payload(paths, spec, artifact_info: tuple) -> dict:
    artifacts, rows, vector_bytes = artifact_info
    return {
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
        "runtime_identity": "synthetic-test-runtime",
        "device": "cpu",
        "execution_authorization_ref": "auth-ref-test-1",
        "producer_source_sha": "1" * 40,
        "producer_source_tree_sha256": "2" * 64,
        "source_sha256s": list(generation_provenance._complete_source_hashes(paths)),
        "committed_rows": rows,
        "committed_vector_bytes": vector_bytes,
        "artifacts": artifacts,
    }


def _write_valid_test_attestation(paths, spec) -> str:
    conn = sqlite3.connect(paths.database)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()

    artifact_info = generation_provenance.artifact_set(paths, spec)
    receipt = _build_receipt_payload(paths, spec, artifact_info)
    receipt_sha = _write_json_artifact(paths.root / "provenance" / "receipts", receipt)
    attestation = {
        "attestation_contract_version": 1,
        "generation_id": spec.generation_id,
        "artifact_revision": 1,
        "receipt_sha256": receipt_sha,
        "artifacts": artifact_info[0],
        "reviewer_identity": "test-reviewer",
        "finding": "approved-for-synthetic-test",
    }
    return _write_json_artifact(paths.root / "provenance" / "attestations", attestation)


def _setup_attested_generation(tmp_path: Path, schema_version: int):
    base = make_spec()
    prov_ver = 1 if schema_version == 2 else None
    spec = build_generation_spec(
        base.space,
        sampling_interval_seconds=base.sampling_interval_seconds,
        schema_version=schema_version,
        provenance_contract_version=prov_ver,
    )
    index_root = tmp_path / f"index_v{schema_version}"
    permit = _V2_WRITE_PERMIT if schema_version == 2 else None
    generation = open_or_create_generation(index_root, spec, _v2_write_permit=permit)
    if schema_version == 2:
        (index_root / "generations" / ".creation.lock").touch()
    _seed_synthetic_row(generation, spec, permit=permit)
    valid_digest = _write_valid_test_attestation(generation, spec)
    return index_root, spec, valid_digest


def _tamper_digest(digest: str) -> str:
    prefix = "e" if digest[0] != "e" else "0"
    return prefix + digest[1:]


@pytest.mark.parametrize("schema_version", [1, 2])
def test_query_generation_accepts_direct_embedder_and_factory_with_attestation(
    tmp_path: Path, schema_version: int
):
    index_root, spec, valid_digest = _setup_attested_generation(tmp_path, schema_version)
    inner_embedder = make_text_embedder()
    direct_calls: list[tuple[str, ...]] = []
    factory_calls: list[str] = []

    def direct_embedder(texts):
        direct_calls.append(tuple(texts))
        return inner_embedder(texts)

    def factory():
        factory_calls.append("built")
        return inner_embedder

    direct_res = query_generation(
        index_root, spec, ["direct"], direct_embedder, top_k=1,
        expected_attestation_sha256=valid_digest,
    )
    factory_res = query_generation(
        index_root, spec, ["factory"], factory, top_k=1,
        expected_attestation_sha256=valid_digest,
    )
    assert len(direct_res["direct"]) == 1
    assert direct_calls == [("direct",)]
    assert len(factory_res["factory"]) == 1
    assert factory_calls == ["built"]


@pytest.mark.parametrize("schema_version", [1, 2])
def test_query_generation_rejects_tampered_attestation_before_embedder(
    tmp_path: Path, schema_version: int
):
    index_root, spec, valid_digest = _setup_attested_generation(tmp_path, schema_version)
    tampered_digest = _tamper_digest(valid_digest)
    invocations: list[str] = []

    def direct_embedder(texts):
        invocations.append("direct")
        return make_text_embedder()(texts)

    def factory():
        invocations.append("factory")
        return make_text_embedder()

    with pytest.raises(ValueError, match="ATTESTATION_NOT_FOUND_OR_INVALID"):
        query_generation(
            index_root, spec, ["bad-factory"], factory, top_k=1,
            expected_attestation_sha256=tampered_digest,
        )
    with pytest.raises(ValueError, match="ATTESTATION_NOT_FOUND_OR_INVALID"):
        query_generation(
            index_root, spec, ["bad-direct"], direct_embedder, top_k=1,
            expected_attestation_sha256=tampered_digest,
        )
    assert invocations == []


def _write_test_receipt_and_attestation(paths, spec, *, finding: str) -> tuple[str, str]:
    conn = sqlite3.connect(paths.database)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()

    artifact_info = generation_provenance.artifact_set(paths, spec)
    receipt = _build_receipt_payload(paths, spec, artifact_info)
    receipt_sha = _write_json_artifact(paths.root / "provenance" / "receipts", receipt)
    attestation_sha = generation_provenance.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="test-reviewer",
        finding=finding,
    )
    return receipt_sha, attestation_sha


def _setup_v2_generation_with_finding(tmp_path: Path, *, finding: str = "approved-for-synthetic-test"):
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
    _seed_synthetic_row(generation, spec, permit=_V2_WRITE_PERMIT)
    receipt_sha, att_sha = _write_test_receipt_and_attestation(generation, spec, finding=finding)
    return index_root, generation, spec, receipt_sha, att_sha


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
def test_query_generation_refuses_symlinks_and_hardlinks_before_embedder(
    tmp_path: Path, target_kind: str
):
    index_root, generation, spec, receipt_sha, att_sha = _setup_v2_generation_with_finding(tmp_path)
    external = tmp_path / "external"
    external.mkdir()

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

    invocations: list[str] = []

    def factory():
        invocations.append("factory")
        return make_text_embedder()

    expected_code = "INDEX_HARDLINK_REFUSED" if "hardlink" in target_kind else "INDEX_SYMLINK_REFUSED"
    with pytest.raises(ValueError, match=expected_code):
        query_generation(
            query_root, spec, ["aliased"], factory, top_k=1,
            expected_attestation_sha256=att_sha,
        )
    assert invocations == []


@pytest.mark.parametrize(
    "artifact_name,mode",
    [
        ("manifest", "symlink"),
        ("manifest", "hardlink"),
        ("database", "symlink"),
        ("database", "hardlink"),
        ("vectors", "symlink"),
        ("vectors", "hardlink"),
    ],
)
def test_open_generation_for_query_and_artifact_refuse_links(
    tmp_path: Path, artifact_name: str, mode: str
):
    index_root, generation, spec, _receipt_sha, _att_sha = _setup_v2_generation_with_finding(tmp_path)
    external = tmp_path / "external"
    external.mkdir()
    artifact_path = getattr(generation, artifact_name)
    if mode == "symlink":
        _replace_with_symlink(artifact_path, external)
        expected_code = "INDEX_SYMLINK_REFUSED"
    else:
        _add_hardlink_alias(artifact_path, external)
        expected_code = "INDEX_HARDLINK_REFUSED"

    with pytest.raises(ValueError, match=expected_code):
        open_generation_for_query(index_root, spec)
    with pytest.raises(ValueError, match=expected_code):
        generation_provenance._artifact(artifact_path)


@pytest.mark.parametrize(
    "approved_finding",
    [
        "approved",
        "APPROVED",
        "Approved",
        "approved-for-synthetic-test",
        "approved: owner verified",
        "APPROVED by owner",
        "  approved - ok  ",
    ],
)
def test_verify_and_query_accept_canonical_approved_findings(
    tmp_path: Path, approved_finding: str
):
    index_root, generation, spec, _receipt_sha, att_sha = _setup_v2_generation_with_finding(
        tmp_path, finding=approved_finding
    )
    verified = generation_provenance.verify_generation_attestation(generation, att_sha)
    assert verified.attestation_sha256 == att_sha

    res = query_generation(
        index_root, spec, ["approved-query"], make_text_embedder(), top_k=1,
        expected_attestation_sha256=att_sha,
    )
    assert len(res["approved-query"]) == 1


@pytest.mark.parametrize(
    "adverse_finding",
    [
        "REJECTED",
        "CORRUPTED",
        "FAILED",
        "rejected-artifact-mismatch",
        "not approved",
        "unapproved",
        "approved_not",
        "approvedly",
        "pending review",
    ],
)
def test_write_persists_adverse_finding_but_verify_and_query_reject_before_embedder(
    tmp_path: Path, adverse_finding: str
):
    index_root, generation, spec, _receipt_sha, att_sha = _setup_v2_generation_with_finding(
        tmp_path, finding=adverse_finding
    )
    assert (generation.root / "provenance" / "attestations" / f"{att_sha}.json").is_file()

    with pytest.raises(ValueError, match="ATTESTATION_FINDING_NOT_APPROVED"):
        generation_provenance.verify_generation_attestation(generation, att_sha)

    invocations: list[str] = []

    def factory():
        invocations.append("factory")
        return make_text_embedder()

    with pytest.raises(ValueError, match="ATTESTATION_FINDING_NOT_APPROVED"):
        query_generation(
            index_root, spec, ["adverse-query"], factory, top_k=1,
            expected_attestation_sha256=att_sha,
        )
    assert invocations == []


@pytest.mark.parametrize(
    "target_kind",
    [
        "creation_lock_symlink",
        "creation_lock_hardlink",
        "writer_lock_symlink",
        "writer_lock_hardlink",
        "provenance_symlink",
        "receipts_dir_symlink",
        "attestations_dir_symlink",
    ],
)
def test_write_generation_review_attestation_validates_lock_and_provenance_links(
    tmp_path: Path, target_kind: str
):
    index_root, generation, _spec, receipt_sha, _att_sha = _setup_v2_generation_with_finding(
        tmp_path
    )
    external = tmp_path / "external"
    external.mkdir()

    if target_kind == "creation_lock_symlink":
        _replace_with_symlink(index_root / "generations" / ".creation.lock", external)
    elif target_kind == "creation_lock_hardlink":
        _add_hardlink_alias(index_root / "generations" / ".creation.lock", external)
    elif target_kind == "writer_lock_symlink":
        _replace_with_symlink(generation.lock, external)
    elif target_kind == "writer_lock_hardlink":
        _add_hardlink_alias(generation.lock, external)
    elif target_kind == "provenance_symlink":
        _replace_with_symlink(generation.root / "provenance", external)
    elif target_kind == "receipts_dir_symlink":
        _replace_with_symlink(generation.root / "provenance" / "receipts", external)
    elif target_kind == "attestations_dir_symlink":
        _replace_with_symlink(generation.root / "provenance" / "attestations", external)

    expected_code = "INDEX_HARDLINK_REFUSED" if "hardlink" in target_kind else "INDEX_SYMLINK_REFUSED"
    with pytest.raises(ValueError, match=expected_code):
        generation_provenance.write_generation_review_attestation(
            generation,
            receipt_sha,
            reviewer_identity="second-reviewer",
            finding="approved-second",
        )

