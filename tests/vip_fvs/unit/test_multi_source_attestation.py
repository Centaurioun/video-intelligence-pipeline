"""Unit and integration tests for expected_attestation_sha256 forwarding."""
from __future__ import annotations

import hashlib
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import generation_provenance, model_space, search as pli_search
from persistent_local_index.model_space import canonical_json
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)
from vip_fvs import (
    cli_reels_journey,
    multi_source_retrieval,
    retrieval_adapter,
    source_adapter,
)
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine


def _policy(revision_ids: tuple[str, ...]) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id="pol_att",
        revision_scope=revision_ids,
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


def _runtime() -> CheckedLocalSemanticRuntime:
    return CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
        runtime_identity="test-fake-att",
    )


def _build_manifest_fixture(tmp_path: Path):
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    src = media_dir / "clip.mp4"
    src.write_bytes(b"clip-bytes")
    binding = source_adapter.inventory_source(
        src,
        tmp_path / "inv",
        _policy(("rev_1",)),
        occurrence_id="occ_1",
        revision_id="rev_1",
        now="2026-01-01T00:00:00Z",
    )
    manifest = source_adapter.build_multi_source_manifest(
        (binding,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    return src, binding, manifest


def _fake_hit(query_text: str, src: Path, source_sha256: str) -> SimpleNamespace:
    return SimpleNamespace(
        query=query_text,
        rank=1,
        score=0.9,
        row_id=0,
        source_path=str(src),
        source_sha256=source_sha256,
        pts=10,
        timebase_num=1,
        timebase_den=25,
        timestamp_human="00:00:00.400",
        thumbnail_path=None,
        thumbnail_status="MISSING",
        stream_index=0,
    )


class _AttestingThreeMethodEngine:
    def __init__(self, spec, src: Path, source_sha256: str) -> None:
        self._spec = spec
        self._src = src
        self._source_sha256 = source_sha256
        self.recorded: list[tuple[str, str | None]] = []

    def build_generation_spec(self, space):
        return self._spec

    def index_source(self, *args, **kwargs):
        raise AssertionError

    def query(
        self, *args, top_k, expected_attestation_sha256: str | None = None
    ):
        texts = args[2]
        self.recorded.append(("query", expected_attestation_sha256))
        hit = _fake_hit(texts[0], self._src, self._source_sha256)
        return {t: (hit,) for t in texts}


class _LegacyThreeMethodEngine:
    def __init__(self, spec, src: Path, source_sha256: str) -> None:
        self._spec = spec
        self._src = src
        self._source_sha256 = source_sha256
        self.calls = 0

    def build_generation_spec(self, space):
        return self._spec

    def index_source(self, *args, **kwargs):
        raise AssertionError

    def query(self, *args, top_k):
        texts = args[2]
        self.calls += 1
        hit = _fake_hit(texts[0], self._src, self._source_sha256)
        return {t: (hit,) for t in texts}


def _write_json_artifact(directory: Path, payload: dict) -> str:
    raw = canonical_json(payload).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{digest}.json").write_bytes(raw)
    return digest


def _receipt_payload(paths, spec, artifacts, rows: int, vector_bytes: int) -> dict:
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


def _write_valid_generation_attestation(paths, spec) -> str:
    conn = sqlite3.connect(paths.database)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()

    artifacts, rows, vector_bytes = generation_provenance.artifact_set(paths, spec)
    receipt = _receipt_payload(paths, spec, artifacts, rows, vector_bytes)
    receipt_sha = _write_json_artifact(paths.root / "provenance" / "receipts", receipt)
    attestation = {
        "attestation_contract_version": 1,
        "generation_id": spec.generation_id,
        "artifact_revision": 1,
        "receipt_sha256": receipt_sha,
        "artifacts": artifacts,
        "reviewer_identity": "test-reviewer",
        "finding": "approved-for-synthetic-test",
    }
    return _write_json_artifact(paths.root / "provenance" / "attestations", attestation)


def _setup_attested_persistent_generation(tmp_path: Path, schema_version: int):
    rt = _runtime()
    prov_ver = 1 if schema_version == 2 else None
    spec = model_space.build_generation_spec(
        rt.semantic_space,
        schema_version=schema_version,
        provenance_contract_version=prov_ver,
    )
    index_root = tmp_path / f"index_v{schema_version}"
    permit = _V2_WRITE_PERMIT if schema_version == 2 else None
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=permit)
    if schema_version == 2:
        (index_root / "generations" / ".creation.lock").touch()
    _seed_generation_row(paths, spec, permit=permit)
    valid_digest = _write_valid_generation_attestation(paths, spec)
    return rt, index_root, spec, valid_digest


def _seed_generation_row(paths, spec, *, permit) -> None:
    dim = spec.space.embedding_dim
    vector = np.ones((1, dim), dtype=np.float32)
    vector /= np.linalg.norm(vector)
    sample = PersistedSample(
        pts=0, timebase_num=1, timebase_den=90000, pts_time=0.0,
        timestamp_human="00:00:00.000", thumbnail_stage_path=paths.staging / "thumb.jpg",
    )
    meta = {
        "size_bytes": 1, "stream_index": 0, "codec": "h264",
        "width": 64, "height": 64, "timebase_num": 1,
        "timebase_den": 90000, "duration_seconds": 1.0, "source_revision": None,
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


@pytest.mark.parametrize("allow_multi", [False, True])
def test_retrieve_multi_source_forwards_expected_attestation(
    tmp_path: Path, allow_multi: bool
) -> None:
    src, binding, manifest = _build_manifest_fixture(tmp_path)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _AttestingThreeMethodEngine(spec, src, binding.source_sha256)
    digest = "a" * 64

    res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine,
        top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
        expected_attestation_sha256=digest,
    )
    assert len(res.candidates) == 1
    assert engine.recorded == [("query", digest)]


def test_retrieve_multi_source_rejects_malformed_attestation_before_engine_call(
    tmp_path: Path,
) -> None:
    src, binding, manifest = _build_manifest_fixture(tmp_path)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _AttestingThreeMethodEngine(spec, src, binding.source_sha256)

    with pytest.raises(ValueError, match="ATTESTATION_DIGEST_INVALID"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine,
            top_k=1, expected_attestation_sha256="not-a-valid-sha256",
        )
    assert engine.recorded == []


@pytest.mark.parametrize("allow_multi", [False, True])
def test_retrieve_multi_source_fails_closed_for_legacy_engine_with_attestation(
    tmp_path: Path, allow_multi: bool
) -> None:
    src, binding, manifest = _build_manifest_fixture(tmp_path)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _LegacyThreeMethodEngine(spec, src, binding.source_sha256)

    with pytest.raises(ValueError, match="ENGINE_ATTESTATION_UNSUPPORTED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine,
            top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
            expected_attestation_sha256="b" * 64,
        )
    assert engine.calls == 0


def test_retrieve_multi_source_allows_legacy_engine_without_attestation(
    tmp_path: Path,
) -> None:
    src, binding, manifest = _build_manifest_fixture(tmp_path)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _LegacyThreeMethodEngine(spec, src, binding.source_sha256)

    res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine,
        top_k=1, allow_verified_multi_occurrence_attribution=False,
        expected_attestation_sha256=None,
    )
    assert len(res.candidates) == 1
    assert engine.calls == 1


@pytest.mark.parametrize("schema_version", [1, 2])
def test_persistent_local_engine_query_accepts_valid_attestation(
    tmp_path: Path, schema_version: int
) -> None:
    rt, index_root, spec, valid_digest = _setup_attested_persistent_generation(
        tmp_path, schema_version
    )
    embedder_calls = 0

    def direct_text_embedder(texts):
        nonlocal embedder_calls
        embedder_calls += 1
        return rt.text_embedder(texts)

    engine = PersistentLocalSemanticIndexEngine()
    result = engine.query(
        index_root, spec, ["hello"], direct_text_embedder,
        top_k=1, expected_attestation_sha256=valid_digest,
    )
    assert len(result["hello"]) == 1
    assert embedder_calls == 1


@pytest.mark.parametrize("schema_version", [1, 2])
def test_persistent_local_engine_query_rejects_tampered_attestation(
    tmp_path: Path, schema_version: int
) -> None:
    rt, index_root, spec, valid_digest = _setup_attested_persistent_generation(
        tmp_path, schema_version
    )
    tampered_digest = ("f" if valid_digest[0] != "f" else "0") + valid_digest[1:]
    embedder_calls = 0

    def direct_text_embedder(texts):
        nonlocal embedder_calls
        embedder_calls += 1
        return rt.text_embedder(texts)

    engine = PersistentLocalSemanticIndexEngine()
    with pytest.raises(ValueError, match="ATTESTATION_NOT_FOUND_OR_INVALID"):
        engine.query(
            index_root, spec, ["hello"], direct_text_embedder,
            top_k=1, expected_attestation_sha256=tampered_digest,
        )
    assert embedder_calls == 0


def test_in_repo_engine_wrappers_forward_expected_attestation_sha256(
    monkeypatch, tmp_path: Path
) -> None:
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    digest = "c" * 64
    seen: list[str | None] = []

    def fake_query_generation(
        *args, top_k, expected_attestation_sha256=None
    ):
        texts = args[2]
        seen.append(expected_attestation_sha256)
        return {t: () for t in texts}

    monkeypatch.setattr(pli_search, "query_generation", fake_query_generation)

    default_engine = retrieval_adapter._DefaultFvsSemanticIndexEngine()
    assert default_engine.query(
        tmp_path, spec, ["q"], rt.text_embedder, top_k=1,
        expected_attestation_sha256=digest,
    ) == {"q": ()}
    assert retrieval_adapter.query_generation(
        tmp_path, spec, ["q"], rt.text_embedder, top_k=1,
        expected_attestation_sha256=digest,
    ) == {"q": ()}
    synth_engine = cli_reels_journey._SyntheticContainerSemanticIndexEngine({})
    assert synth_engine.query(
        tmp_path, spec, ["q"], rt.text_embedder, top_k=1,
        expected_attestation_sha256=digest,
    ) == {"q": ()}
    assert seen == [digest, digest, digest]
