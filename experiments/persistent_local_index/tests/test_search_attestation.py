"""Attestation verification tests for persistent_local_index.search.query_generation."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3

import numpy as np
import pytest

from persistent_local_index import generation_provenance
from persistent_local_index import indexer as indexer_module
from persistent_local_index.generation_provenance import ReviewVerdict
from persistent_local_index.model_space import build_generation_spec, canonical_json
from persistent_local_index.search import (
    open_generation_for_query,
    query_generation,
    query_generation_with_locations,
)
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    generation_paths,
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


def _write_test_receipt(paths, spec) -> tuple[str, dict]:
    conn = sqlite3.connect(paths.database)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()

    artifact_info = generation_provenance.artifact_set(paths, spec)
    receipt = _build_receipt_payload(paths, spec, artifact_info)
    receipt_sha = _write_json_artifact(paths.root / "provenance" / "receipts", receipt)
    return receipt_sha, artifact_info[0]


def _write_valid_test_attestation(
    paths, spec, *, verdict: str = ReviewVerdict.APPROVED.value, finding: str = "approved-for-synthetic-test"
) -> str:
    receipt_sha, artifacts = _write_test_receipt(paths, spec)
    attestation = {
        "attestation_contract_version": 2,
        "generation_id": spec.generation_id,
        "artifact_revision": 1,
        "receipt_sha256": receipt_sha,
        "artifacts": artifacts,
        "reviewer_identity": "test-reviewer",
        "verdict": verdict,
        "finding": finding,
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


@pytest.mark.parametrize("verdict", [ReviewVerdict.REJECTED, ReviewVerdict.INCONCLUSIVE])
def test_review_attestation_writer_and_verifier_gate_adverse_verdicts(
    tmp_path: Path, verdict: ReviewVerdict
):
    index_root, spec, _ = _setup_attested_generation(tmp_path, 2)
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem

    adverse_sha = generation_provenance.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="audit-reviewer",
        finding=f"audit outcome: {verdict.value}",
        verdict=verdict,
    )
    payload = json.loads(
        (paths.root / "provenance" / "attestations" / f"{adverse_sha}.json").read_bytes()
    )
    assert payload["attestation_contract_version"] == 2
    assert payload["verdict"] == verdict.value

    with pytest.raises(ValueError, match="ATTESTATION_VERDICT_NOT_APPROVED"):
        generation_provenance.verify_generation_attestation(paths, adverse_sha)
    with pytest.raises(ValueError, match="ATTESTATION_VERDICT_NOT_APPROVED"):
        query_generation(
            index_root, spec, ["blocked"], make_text_embedder(), top_k=1,
            expected_attestation_sha256=adverse_sha,
        )


def test_review_attestation_writer_rejects_unknown_verdict(tmp_path: Path):
    index_root, spec, _ = _setup_attested_generation(tmp_path, 2)
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem

    with pytest.raises(ValueError, match="ATTESTATION_VERDICT_INVALID"):
        generation_provenance.write_generation_review_attestation(
            paths,
            receipt_sha,
            reviewer_identity="audit-reviewer",
            finding="invalid verdict value",
            verdict="MAYBE",
        )


def test_legacy_contract_v1_attestation_refused_by_default_and_gated_when_opted_in(
    tmp_path: Path,
):
    index_root, spec, _ = _setup_attested_generation(tmp_path, 2)
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem
    artifacts = generation_provenance.artifact_set(paths, spec)[0]

    v1_approved = _write_json_artifact(
        paths.root / "provenance" / "attestations",
        {
            "attestation_contract_version": 1,
            "generation_id": spec.generation_id,
            "artifact_revision": 1,
            "receipt_sha256": receipt_sha,
            "artifacts": artifacts,
            "reviewer_identity": "legacy-reviewer",
            "finding": "approved-legacy-v1",
        },
    )
    v1_rejected = _write_json_artifact(
        paths.root / "provenance" / "attestations",
        {
            "attestation_contract_version": 1,
            "generation_id": spec.generation_id,
            "artifact_revision": 1,
            "receipt_sha256": receipt_sha,
            "artifacts": artifacts,
            "reviewer_identity": "legacy-reviewer",
            "finding": "REJECTED: corrupted vectors",
        },
    )

    with pytest.raises(ValueError, match="ATTESTATION_CONTRACT_V1_REFUSED"):
        generation_provenance.verify_generation_attestation(paths, v1_approved)

    verified = generation_provenance.verify_generation_attestation(
        paths, v1_approved, allow_legacy_v1=True
    )
    assert verified.attestation_sha256 == v1_approved

    with pytest.raises(ValueError, match="ATTESTATION_VERDICT_NOT_APPROVED"):
        generation_provenance.verify_generation_attestation(
            paths, v1_rejected, allow_legacy_v1=True
        )


def _replace_with_symlink(target: Path, backup_dir: Path, name: str) -> None:
    relocated = backup_dir / name
    target.rename(relocated)
    target.symlink_to(relocated)


def _add_hardlink(target: Path, backup_dir: Path, name: str) -> None:
    os.link(target, backup_dir / name)


@pytest.mark.parametrize(
    "case",
    [
        ("creation_lock", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("creation_lock", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("writer_lock", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("writer_lock", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("provenance_dir", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("receipts_dir", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("attestations_dir", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("receipt_file", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("receipt_file", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("attestation_file", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("attestation_file", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("manifest", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("manifest", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("database", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("database", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("vectors", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("vectors", "hardlink", "INDEX_HARDLINK_REFUSED"),
    ],
)
def test_v2_query_and_provenance_fail_closed_on_symlinks_and_hardlinks(
    tmp_path: Path, case: tuple[str, str, str]
):
    target_kind, link_kind, expected_code = case
    index_root, spec, valid_digest = _setup_attested_generation(tmp_path, 2)
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    receipt_file = next((paths.root / "provenance" / "receipts").glob("*.json"))
    att_file = paths.root / "provenance" / "attestations" / f"{valid_digest}.json"
    backup_dir = tmp_path / "external"
    backup_dir.mkdir()

    targets = {
        "creation_lock": index_root / "generations" / ".creation.lock",
        "writer_lock": paths.lock,
        "provenance_dir": paths.root / "provenance",
        "receipts_dir": paths.root / "provenance" / "receipts",
        "attestations_dir": paths.root / "provenance" / "attestations",
        "receipt_file": receipt_file,
        "attestation_file": att_file,
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
    }
    target = targets[target_kind]
    if link_kind == "symlink":
        _replace_with_symlink(target, backup_dir, target_kind)
    else:
        _add_hardlink(target, backup_dir, target_kind)

    with pytest.raises(ValueError, match=expected_code):
        query_generation(
            index_root, spec, ["blocked"], make_text_embedder(), top_k=1,
            expected_attestation_sha256=valid_digest,
        )
    with pytest.raises(ValueError, match=expected_code):
        query_generation_with_locations(
            index_root, spec, ["blocked"], make_text_embedder(), top_k=1,
            expected_attestation_sha256=valid_digest,
        )
    if target_kind in ("manifest", "database", "vectors"):
        with pytest.raises(ValueError, match=expected_code):
            open_generation_for_query(index_root, spec)


@pytest.mark.parametrize(
    "case",
    [
        ("creation_lock", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("creation_lock", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("writer_lock", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("writer_lock", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("provenance_dir", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("attestations_dir", "symlink", "INDEX_SYMLINK_REFUSED"),
        ("manifest", "hardlink", "INDEX_HARDLINK_REFUSED"),
        ("database", "hardlink", "INDEX_HARDLINK_REFUSED"),
    ],
)
def test_v2_resume_paths_refuse_symlinks_and_hardlinks_without_mutation(
    tmp_path: Path, case: tuple[str, str, str]
):
    target_kind, link_kind, expected_code = case
    index_root, spec, valid_digest = _setup_attested_generation(tmp_path, 2)
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    backup_dir = tmp_path / "external"
    backup_dir.mkdir()
    targets = {
        "creation_lock": index_root / "generations" / ".creation.lock",
        "writer_lock": paths.lock,
        "provenance_dir": paths.root / "provenance",
        "attestations_dir": paths.root / "provenance" / "attestations",
        "manifest": paths.manifest,
        "database": paths.database,
    }
    target = targets[target_kind]
    if link_kind == "symlink":
        _replace_with_symlink(target, backup_dir, target_kind)
    else:
        _add_hardlink(target, backup_dir, target_kind)

    before = sorted(p.relative_to(index_root).as_posix() for p in index_root.rglob("*"))
    with pytest.raises(ValueError, match=expected_code):
        indexer_module._unchanged_inputs(tmp_path / "media", index_root, spec, valid_digest)
    with pytest.raises(ValueError, match=expected_code):
        with indexer_module._index_generation_lock(
            index_root, spec, session=None, base_attestation_sha256=valid_digest
        ):
            pass
    after = sorted(p.relative_to(index_root).as_posix() for p in index_root.rglob("*"))
    assert after == before


@pytest.mark.parametrize("verdict", [ReviewVerdict.REJECTED, ReviewVerdict.INCONCLUSIVE])
def test_v2_resume_paths_refuse_adverse_verdict_without_mutation(
    tmp_path: Path, verdict: ReviewVerdict
):
    index_root, spec, _ = _setup_attested_generation(tmp_path, 2)
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    receipt_sha = next((paths.root / "provenance" / "receipts").glob("*.json")).stem
    adverse_sha = generation_provenance.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="audit-reviewer",
        finding=f"resume blocked: {verdict.value}",
        verdict=verdict,
    )
    before = sorted(p.relative_to(index_root).as_posix() for p in index_root.rglob("*"))
    with pytest.raises(ValueError, match="ATTESTATION_VERDICT_NOT_APPROVED"):
        indexer_module._unchanged_inputs(tmp_path / "media", index_root, spec, adverse_sha)
    with pytest.raises(ValueError, match="ATTESTATION_VERDICT_NOT_APPROVED"):
        with indexer_module._index_generation_lock(
            index_root, spec, session=None, base_attestation_sha256=adverse_sha
        ):
            pass
    after = sorted(p.relative_to(index_root).as_posix() for p in index_root.rglob("*"))
    assert after == before
