"""Attestation verification tests for persistent_local_index.search.query_generation."""
from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path
import sqlite3

import numpy as np
import pytest

from persistent_local_index import generation_provenance
from persistent_local_index.model_space import build_generation_spec, canonical_json
from persistent_local_index.search import query_generation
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
    payload = {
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
    if spec.schema_version == 2:
        payload["device_backend"] = spec.space.device_backend
        payload["precision_policy_id"] = spec.space.precision_policy_id
        payload["precision_policy_version"] = spec.space.precision_policy_version
    return payload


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
    space = base.space
    if schema_version == 2:
        space = replace(
            space,
            device_backend="pytorch-cpu",
            precision_policy_id="siglip2-fp32-compute-fp32-output",
            precision_policy_version=1,
        )
    prov_ver = 1 if schema_version == 2 else None
    spec = build_generation_spec(
        space,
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
