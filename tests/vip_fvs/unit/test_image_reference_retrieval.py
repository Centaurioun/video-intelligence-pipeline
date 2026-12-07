"""Task 091A P2 image-to-POINT acceptance checkpoint.

The persisted fixture is real SQLite/vector storage with a verifiable synthetic
schema-v2 generation attestation. P2 production interfaces are intentionally
absent at this checkpoint; their absence is INTERFACE_RED, not behavior RED.
"""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from persistent_local_index.generation_provenance import (
    GenerationArtifactReceipt,
    artifact_set,
    write_generation_review_attestation,
)
from persistent_local_index.model_space import (
    build_generation_spec,
    canonical_json,
    semantic_space_id,
)
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)
from vip_fvs.lexical_sidecar import LexicalScope
from vip_fvs.local_semantic import (
    RealEG2Profile,
    resolve_real_eg2_runtime,
    semantic_space_for_real_eg2_profile,
)
from vip_fvs.point_metadata_snapshot import (
    PointMetadataSnapshotRecord,
    build_point_metadata_snapshot,
)
from vip_fvs.query_modality import ActivatedReferenceQuery, QueryModality, ReferenceQuery
from vip_fvs.reference_admission import (
    RegisteredReferenceEntry,
    ServerReferenceRegistry,
    TrustedServerStartupContext,
    compute_registry_snapshot_sha256,
)


def _png() -> tuple[bytes, str, str]:
    image = Image.new("RGB", (8, 8), (12, 34, 56))
    output = BytesIO()
    image.save(output, format="PNG")
    encoded = output.getvalue()
    return encoded, hashlib.sha256(encoded).hexdigest(), hashlib.sha256(image.tobytes()).hexdigest()


_DIM = 768
_QUERY_VALUES = (1.0,) + (0.0,) * (_DIM - 1)


def _runtime(*, encoder_shape: tuple[int, int] = (1, _DIM), encoder_dtype=np.float32,
             encoder_values: tuple[float, ...] = _QUERY_VALUES):
    calls: list[tuple[int, bytes]] = []

    def encode(images):
        calls.append((len(images), images[0].tobytes()))
        return np.asarray([encoder_values] * encoder_shape[0], dtype=encoder_dtype).reshape(encoder_shape)

    profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="POINT",
        dimension=_DIM,
    )
    runtime = resolve_real_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.tile(np.array([_QUERY_VALUES], dtype=np.float32), (len(texts), 1)),
        video_encoder=lambda windows: (np.ones((len(windows), _DIM), dtype=np.float32), []),
        image_encoder=encode,
        is_test_double=True,
    )
    return runtime, calls


def _persisted_fixture(tmp_path: Path, *, encoder_shape=(1, _DIM), encoder_dtype=np.float32,
                       encoder_values=_QUERY_VALUES, empty=False):
    runtime, encoder_calls = _runtime(
        encoder_shape=encoder_shape, encoder_dtype=encoder_dtype, encoder_values=encoder_values,
    )
    space = semantic_space_for_real_eg2_profile(runtime.profile)
    spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)

    index_root = tmp_path / "index"
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    candidate_path = tmp_path / "candidate.mp4"
    candidate_bytes = b"synthetic candidate source bytes"
    candidate_path.write_bytes(candidate_bytes)
    candidate_sha = hashlib.sha256(candidate_bytes).hexdigest()
    thumbnail = tmp_path / "thumb.png"
    thumbnail.write_bytes(_png()[0])
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        if not empty:
            append_source_segment(
                paths,
                conn,
                source_sha256=candidate_sha,
                source_metadata={
                    "source_revision": "candidate-revision-1",
                    "size_bytes": len(candidate_bytes),
                    "stream_index": 2,
                    "codec": "synthetic",
                    "width": 16,
                    "height": 16,
                    "timebase_num": 1,
                    "timebase_den": 30,
                    "duration_seconds": 2.0,
                },
                samples=[
                    PersistedSample(pts, 1, 30, pts / 30.0, f"00:00:0{index}.000", thumbnail)
                    for index, pts in enumerate((0, 30, 60))
                ],
                normalized_vectors=np.asarray(
                    [[1.0] + [0.0] * (_DIM - 1),
                     [0.8, 0.6] + [0.0] * (_DIM - 2),
                     [0.8, -0.6] + [0.0] * (_DIM - 2)], dtype=np.float32,
                ),
                expected_dim=_DIM,
                stream_index=2,
                _v2_write_permit=_V2_WRITE_PERMIT,
            )
            conn.execute(
                "INSERT INTO source_locations (path,source_sha256,last_observed_size,last_observed_mtime_ns,last_observed_at) "
                "VALUES (?,?,?,?,?)",
                (str(candidate_path), candidate_sha, len(candidate_bytes), candidate_path.stat().st_mtime_ns,
                 "2026-12-07T00:00:00Z"),
            )
        conn.commit()
    finally:
        conn.close()

    (index_root / "generations" / ".creation.lock").touch(exist_ok=True)
    artifacts, committed_rows, vector_bytes = artifact_set(paths, spec)
    receipt = GenerationArtifactReceipt(
        spec.schema_version, 1, 1, None, None, spec.generation_id, spec.space_id,
        spec.sampling_policy_id, spec.sampling_policy_version, spec.sampling_interval_seconds,
        spec.selected_stream_policy, space.model_identity, space.frozen_revision,
        space.weights_sha256, space.processor_digest, space.image_preprocessing_digest,
        "synthetic-fixture-runtime", "cpu", "synthetic-test-only-authorization",
        "a" * 40, "b" * 64, (() if empty else (candidate_sha,)), committed_rows, vector_bytes, artifacts,
    )
    receipt_bytes = canonical_json(asdict(receipt)).encode()
    receipt_sha = hashlib.sha256(receipt_bytes).hexdigest()
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha}.json"
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_bytes(receipt_bytes)
    attestation_sha = write_generation_review_attestation(
        paths, receipt_sha, reviewer_identity="synthetic-fixture",
        finding="test fixture artifact integrity",
    )

    reference_root = tmp_path / "references"
    reference_root.mkdir()
    image_bytes, image_sha, decoded_sha = _png()
    (reference_root / "ref.png").write_bytes(image_bytes)
    entry = RegisteredReferenceEntry(
        reference_id="reference-image-1",
        modality=QueryModality.IMAGE_REFERENCE,
        relative_path="ref.png",
        expected_sha256=image_sha,
        source_revision_id="reference-revision-1",
        provenance_ref="fixture:reference-image-1",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        lifecycle_state="ACTIVE",
        synthetic_only=True,
        root_id="root_0",
    )
    registry = ServerReferenceRegistry(
        allowed_roots={"root_0": reference_root}, entries={entry.reference_id: entry},
    )
    registry_sha = compute_registry_snapshot_sha256(registry)
    startup = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=registry_sha,
        expected_runtime_implementation_id=runtime.profile.runtime_identity,
        expected_profile_fingerprint=runtime.profile.profile_fingerprint,
        expected_space_id=semantic_space_id(space),
        expected_generation_id=spec.generation_id,
        allow_image_reference=True,
        allow_video_reference=False,
        generation_spec=spec,
    )
    request = ActivatedReferenceQuery(
        modality=QueryModality.IMAGE_REFERENCE,
        reference=ReferenceQuery(
            reference_id=entry.reference_id,
            provenance_ref=entry.provenance_ref,
            source_revision_ref=entry.source_revision_id,
        ),
        runtime_identity="a" * 64,
    )

    scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id="candidate-revision-1",
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=runtime.profile.runtime_identity,
    )
    records = tuple(
        PointMetadataSnapshotRecord(
            source_revision_id="candidate-revision-1",
            occurrence_id="candidate-occurrence-1",
            source_sample_pts=pts,
            source_timebase_num=1,
            source_timebase_den=30,
            selected_stream_index=2,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
            text=f"synthetic point {pts}",
            provenance_ref=f"fixture:candidate:{pts}",
            source_digest=candidate_sha,
            lifecycle="ACTIVE",
        )
        for pts in (() if empty else (0, 30, 60))
    )
    manifest_digest = hashlib.sha256(b"independent synthetic candidate manifest").hexdigest()
    metadata_snapshot = build_point_metadata_snapshot(
        scope,
        records,
        manifest_digest=manifest_digest,
        expected_attestation_sha256=attestation_sha,
    )
    return {
        "index_root": index_root,
        "paths": paths,
        "spec": spec,
        "runtime": runtime,
        "encoder_calls": encoder_calls,
        "image_sha": image_sha,
        "decoded_sha": decoded_sha,
        "registry": registry,
        "startup": startup,
        "request": request,
        "attestation_sha": attestation_sha,
        "snapshot": metadata_snapshot,
        "snapshot_sha": metadata_snapshot.snapshot_digest,
        "scope": scope,
        "manifest_sha": manifest_digest,
        "candidate_sha": candidate_sha,
        "candidate_path": candidate_path,
    }


def _p2_query(fx, **overrides):
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    engine = PersistentLocalSemanticIndexEngine()
    operation = getattr(engine, "query_image_reference", None)
    assert callable(operation), "INTERFACE_RED: PersistentLocalSemanticIndexEngine.query_image_reference is not implemented"
    arguments = {
        "index_root": fx["index_root"],
        "spec": fx["spec"],
        "request": fx["request"],
        "registry": fx["registry"],
        "startup_context": fx["startup"],
        "runtime": fx["runtime"],
        "expected_attestation_sha256": fx["attestation_sha"],
        "metadata_snapshot": fx["snapshot"],
        "expected_metadata_snapshot_sha256": fx["snapshot_sha"],
        "expected_metadata_scope": fx["scope"],
        "expected_manifest_digest": fx["manifest_sha"],
        "top_k": 3,
    }
    arguments.update(overrides)
    return operation(**arguments)


def test_ac91_01_attested_image_reference_returns_exact_dense_point_hits(tmp_path):
    fx = _persisted_fixture(tmp_path)
    from persistent_local_index.search import MetadataFilter

    result = _p2_query(fx, metadata_filter=MetadataFilter(stream_index=2))
    assert result.reference_id == "reference-image-1"
    assert result.reference_media_sha256 == fx["image_sha"]
    assert result.reference_provenance_ref == "fixture:reference-image-1"
    assert result.target_representation == "POINT"
    assert result.generation_attestation_sha256 == fx["attestation_sha"]
    assert result.metadata_snapshot_sha256 == fx["snapshot_sha"]
    assert [c.row_id for c in result.candidates] == [0, 1, 2]
    np.testing.assert_allclose([c.similarity_score for c in result.candidates], [1.0, 0.8, 0.8], atol=1e-6)
    assert [c.rank for c in result.candidates] == [1, 2, 3]
    assert all(c.candidate_source_sha256 == fx["candidate_sha"] for c in result.candidates)
    assert all(c.occurrence_identity_state == "VERIFIED" for c in result.candidates)
    assert all(c.stream_attribution_state == "VERIFIED" for c in result.candidates)
    assert all(c.source_timebase_num == 1 and c.source_timebase_den == 30 for c in result.candidates)
    assert fx["encoder_calls"] == [(1, Image.open(BytesIO(_png()[0])).tobytes())]


@pytest.mark.parametrize("attestation", [None, "0" * 64, "f" * 64], ids=["missing", "wrong", "stale"])
def test_ac91_02_attestation_refusal_precedes_reference_media_read_and_encoding(tmp_path, monkeypatch, attestation):
    fx = _persisted_fixture(tmp_path)
    from vip_fvs import reference_admission

    reads = []
    original_read = reference_admission.read_regular_file_bounded_nofollow

    def count_read(*args, **kwargs):
        reads.append(args[0] if args else kwargs.get("path"))
        return original_read(*args, **kwargs)

    monkeypatch.setattr(reference_admission, "read_regular_file_bounded_nofollow", count_read)
    with pytest.raises((ValueError, PermissionError)):
        _p2_query(fx, expected_attestation_sha256=attestation)
    assert reads == []
    assert fx["encoder_calls"] == []
    assert fx["registry"].entries["reference-image-1"].relative_path == "ref.png"


@pytest.mark.parametrize("commitment", ["generation", "space", "runtime", "snapshot", "manifest", "registry"])
def test_ac91_03_wrong_target_or_snapshot_commitment_fails_closed(tmp_path, commitment):
    fx = _persisted_fixture(tmp_path)
    overrides = {
        "generation": {"spec": object()},
        "space": {"expected_metadata_scope": LexicalScope(
            generation_id=fx["spec"].generation_id, revision_id="candidate-revision-1",
            representation="POINT", semantic_space_id="0" * 64,
            runtime_identity=fx["runtime"].profile.runtime_identity,
        )},
        "runtime": {"startup_context": TrustedServerStartupContext(
            operational_domain="SYNTHETIC_ONLY",
            expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(fx["registry"]),
            expected_runtime_implementation_id="other-synthetic-runtime",
            expected_profile_fingerprint=fx["runtime"].profile.profile_fingerprint,
            expected_space_id=fx["spec"].space_id,
            expected_generation_id=fx["spec"].generation_id,
            allow_image_reference=True,
            generation_spec=fx["spec"],
        )},
        "snapshot": {"expected_metadata_snapshot_sha256": "0" * 64},
        "manifest": {"expected_manifest_digest": "f" * 64},
        "registry": {"startup_context": TrustedServerStartupContext(
            operational_domain="SYNTHETIC_ONLY",
            expected_registry_snapshot_sha256="0" * 64,
            expected_runtime_implementation_id=fx["runtime"].profile.runtime_identity,
            expected_profile_fingerprint=fx["runtime"].profile.profile_fingerprint,
            expected_space_id=fx["spec"].space_id,
            expected_generation_id=fx["spec"].generation_id,
            allow_image_reference=True,
            generation_spec=fx["spec"],
        )},
    }
    with pytest.raises((ValueError, TypeError, PermissionError)):
        _p2_query(fx, **overrides[commitment])
    assert fx["encoder_calls"] == []


def test_ac91_04_shared_locks_cover_consumption_ranking_and_exception_release(tmp_path, monkeypatch):
    fx = _persisted_fixture(tmp_path)
    from persistent_local_index.storage import WriterLock

    events = []
    original_enter = WriterLock.__enter__
    original_exit = WriterLock.__exit__

    def enter(lock):
        events.append(("enter", str(lock._path)))
        return original_enter(lock)

    def leave(lock, *exc):
        events.append(("exit", str(lock._path)))
        return original_exit(lock, *exc)

    monkeypatch.setattr(WriterLock, "__enter__", enter)
    monkeypatch.setattr(WriterLock, "__exit__", leave)
    _p2_query(fx)
    lock_events = [event for event in events if event[1].endswith(".lock")]
    assert len(lock_events) == 4
    assert lock_events[0][0] == lock_events[1][0] == "enter"
    assert lock_events[2][0] == lock_events[3][0] == "exit"
    assert lock_events[0][1].endswith("generations/.creation.lock")
    assert lock_events[1][1].endswith("/writer.lock")


def test_ac91_05_exact_ties_inactive_rows_filters_and_positive_top_k(tmp_path):
    fx = _persisted_fixture(tmp_path)
    conn = connect_db(fx["paths"], _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        conn.execute("UPDATE samples SET active=0 WHERE row_id=2")
        conn.commit()
    finally:
        conn.close()
    result = _p2_query(fx, top_k=2)
    assert [(c.row_id, c.rank) for c in result.candidates] == [(0, 1), (1, 2)]
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        _p2_query(fx, top_k=True)
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        _p2_query(fx, top_k=0)


def test_ac91_07_ambiguous_snapshot_attribution_is_not_verified(tmp_path):
    fx = _persisted_fixture(tmp_path)
    from dataclasses import replace

    records = list(fx["snapshot"].records)
    records.append(replace(records[0], occurrence_id="conflicting-occurrence"))
    ambiguous = build_point_metadata_snapshot(
        fx["scope"], records,
        manifest_digest=fx["manifest_sha"],
        expected_attestation_sha256=fx["attestation_sha"],
    )
    result = _p2_query(fx, metadata_snapshot=ambiguous,
                       expected_metadata_snapshot_sha256=ambiguous.snapshot_digest)
    first = result.candidates[0]
    assert first.occurrence_identity_state == "UNVERIFIED"
    assert first.occurrence_id is None


@pytest.mark.parametrize("encoder_shape,encoder_dtype,encoder_values", [
    ((2, _DIM), np.float32, _QUERY_VALUES),
    ((1, 3), np.float32, (1, 0, 0)),
    ((1, _DIM), np.float64, _QUERY_VALUES),
    ((1, _DIM), np.float32, (float("nan"),) + (0.0,) * (_DIM - 1)),
    ((1, _DIM), np.float32, (2.0,) + (0.0,) * (_DIM - 1)),
])
def test_ac91_09_invalid_encoder_result_cannot_return_hits(
    tmp_path, encoder_shape, encoder_dtype, encoder_values,
):
    fx = _persisted_fixture(
        tmp_path, encoder_shape=encoder_shape, encoder_dtype=encoder_dtype,
        encoder_values=encoder_values,
    )
    with pytest.raises((ValueError, TypeError)):
        _p2_query(fx)
    assert len(fx["encoder_calls"]) <= 1


def test_ac91_10_existing_text_and_similarity_interfaces_remain_compatible(tmp_path):
    fx = _persisted_fixture(tmp_path)
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    engine = PersistentLocalSemanticIndexEngine()
    text = engine.query_multi_locations(
        fx["index_root"], fx["spec"], ["synthetic baseline"],
        lambda texts: np.tile(np.array([_QUERY_VALUES], dtype=np.float32), (len(texts), 1)),
        top_k=2, expected_attestation_sha256=fx["attestation_sha"],
    )
    assert [hit.row_id for hit in text["synthetic baseline"]] == [0, 1]
    similar = engine.query_similar(
        fx["index_root"], fx["spec"], 0, mode="MOMENT", top_k=2,
        expected_attestation_sha256=fx["attestation_sha"],
    )
    assert [hit.row_id for hit in similar] == [0, 1, 2]


def test_ac91_valid_empty_generation_returns_no_candidates(tmp_path):
    fx = _persisted_fixture(tmp_path, empty=True)
    result = _p2_query(fx)
    assert result.candidates == ()


def test_ac91_zero_eligible_rows_returns_empty_with_complete_filter_coverage(tmp_path):
    from persistent_local_index.search import MetadataFilter

    fx = _persisted_fixture(tmp_path)
    result = _p2_query(fx, metadata_filter=MetadataFilter(stream_index=99))
    assert result.candidates == ()
    assert result.metadata_filter_coverage.state == "COMPLETE"
    assert result.metadata_filter_coverage.evaluated_rows == 3
    assert result.metadata_filter_coverage.unknown_rows == 0


def test_ac91_schema_v1_never_uses_an_unattested_image_query_fallback(tmp_path):
    fx = _persisted_fixture(tmp_path)
    schema_v1 = build_generation_spec(semantic_space_for_real_eg2_profile(fx["runtime"].profile), schema_version=1)
    with pytest.raises((ValueError, TypeError, PermissionError)):
        _p2_query(fx, spec=schema_v1)
    assert fx["encoder_calls"] == []
