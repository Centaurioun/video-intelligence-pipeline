"""Tests for schema v2 UNSEALED_WORKING batch appends and explicit checkpoint sealing.

Exercises the working-window lifecycle without requiring real model weights,
torch, or ffmpeg by using a synthetic loader-issued AuthenticSiglip2Session
double and synthetic media callbacks.
"""
from __future__ import annotations

import hashlib
import stat
import threading
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import persistent_local_index.generation_provenance as provenance_module
import persistent_local_index.indexer as indexer_module
from persistent_local_index.generation_provenance import (
    verify_generation_attestation,
    write_generation_review_attestation,
)
from persistent_local_index.indexer import (
    abort_working_generation,
    append_source_to_working_generation,
    open_working_generation,
    seal_working_generation,
)
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
from persistent_local_index.model_space import (
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    SemanticSpace,
    build_generation_spec,
    build_processor_asset_digests,
    digest_image_preprocessing_assets,
    digest_processor_assets,
)
from persistent_local_index.search import query_generation, query_generation_with_locations
from persistent_local_index.siglip2_native import (
    AUTHENTIC_TEXT_CONTRACT,
    AuthenticSiglip2Session,
    _AUTHENTIC_SESSION_CAPABILITY,
)
from persistent_local_index.storage import (
    GENERATION_STATE_UNSEALED_WORKING,
    WORKING_STATE_FILENAME,
    generation_paths,
)


def _deterministic_vector(key: str, dim: int = 768) -> np.ndarray:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    raw = np.frombuffer((digest * ((dim * 4 // len(digest)) + 1))[: dim * 4], dtype=np.uint32)
    vec = (raw.astype(np.float64) / float(2**32)) - 0.5
    norm = float(np.linalg.norm(vec))
    return (vec / norm).astype(np.float32)


def _synthetic_authentic_v2_harness(monkeypatch, tmp_path: Path, *, on_embed=None):
    def probe(_path):
        return StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0)

    def sample(path, _interval, staging_dir):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(b"frame:" + Path(path).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    def thumbnail(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    monkeypatch.setattr(indexer_module, "probe_stream", probe)
    monkeypatch.setattr(indexer_module, "sample_one_pass", sample)
    monkeypatch.setattr(indexer_module, "make_thumbnail", thumbnail)

    def fake_encode_image_paths(self, paths, *, batch_size=8):
        materialized = [Path(p) for p in paths]
        if on_embed is not None:
            on_embed(materialized)
        rows = [
            _deterministic_vector(hashlib.sha256(p.read_bytes()).hexdigest(), self.dimension)
            for p in materialized
        ]
        return np.stack(rows).astype(np.float32)

    monkeypatch.setattr(AuthenticSiglip2Session, "encode_image_paths", fake_encode_image_paths)

    model_root = tmp_path / "synthetic-model"
    model_root.mkdir(parents=True, exist_ok=True)
    for asset_name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (model_root / asset_name).write_bytes(f"synthetic-asset:{asset_name}".encode("utf-8"))
    asset_digests = build_processor_asset_digests(model_root, SIGLIP2_BASE_PROCESSOR_ASSETS)
    processor_digest = digest_processor_assets(model_root, SIGLIP2_BASE_PROCESSOR_ASSETS)
    image_preprocessing_digest = digest_image_preprocessing_assets(model_root)

    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256="6" * 64,
        processor_asset_digests=asset_digests,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        text_preprocessing_contract=AUTHENTIC_TEXT_CONTRACT,
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    space = SemanticSpace(
        model_identity=profile.model_id,
        frozen_revision=profile.frozen_revision,
        weights_sha256=profile.weights_sha256,
        processor_digest=profile.processor_digest,
        image_preprocessing_digest=profile.image_preprocessing_digest,
        text_preprocessing_contract=profile.text_preprocessing_contract,
        embedding_dim=profile.embedding_dim,
        dtype=profile.output_dtype,
        normalization=profile.normalization,
    )
    spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)
    session = AuthenticSiglip2Session(
        profile=profile,
        runtime_identity="siglip2-base-native-synthetic-test:cpu",
        model=SimpleNamespace(),
        processor=SimpleNamespace(),
        device="cpu",
        model_root=tmp_path,
        dimension=768,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )
    return spec, session


def _text_embedder_factory():
    def _embed(texts):
        return np.stack([_deterministic_vector(t) for t in texts]).astype(np.float32)

    return _embed


def test_working_window_initial_batch_seals_once_and_passes_attestation(monkeypatch, tmp_path: Path):
    spec, session = _synthetic_authentic_v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"
    videos = []
    for idx in range(5):
        video = tmp_path / f"clip_{idx}.mp4"
        video.write_bytes(f"synthetic-video-{idx}".encode("utf-8"))
        videos.append(video)

    seal_calls = []
    real_finalize = provenance_module.finalize_generation_receipt

    def counting_finalize(*args, **kwargs):
        seal_calls.append(kwargs.get("revision"))
        return real_finalize(*args, **kwargs)

    monkeypatch.setattr(provenance_module, "finalize_generation_receipt", counting_finalize)

    window = open_working_generation(
        index_root, spec, session, execution_authorization_ref="auth-batch-initial"
    )
    assert window.lifecycle_state == GENERATION_STATE_UNSEALED_WORKING
    assert (window.paths.root / WORKING_STATE_FILENAME).is_file()
    assert not (index_root / "generations" / spec.generation_id).exists()

    for video in videos:
        res = append_source_to_working_generation(window, video, session)
        assert res.disposition == "INDEXED"

    assert seal_calls == [], "working-window appends must not seal per video"

    sealed = seal_working_generation(window, session)
    assert seal_calls == [1], "checkpoint seal must invoke finalize_generation_receipt once"
    assert sealed.artifact_revision == 1
    assert sealed.committed_rows == 5
    assert not window.workspace_root.exists()
    assert not (sealed.paths.root / WORKING_STATE_FILENAME).exists()

    # Sealed artifacts must be read-only (0o444).
    for artifact in (sealed.paths.manifest, sealed.paths.database, sealed.paths.vectors):
        mode = stat.S_IMODE(artifact.stat().st_mode)
        assert mode == 0o444, f"{artifact.name} expected 0o444, got {oct(mode)}"

    attestation_sha = write_generation_review_attestation(
        sealed.paths,
        sealed.receipt_sha256,
        reviewer_identity="synthetic-reviewer",
        finding="verified working-window batch seal",
    )
    verified = verify_generation_attestation(sealed.paths, attestation_sha)
    assert verified.receipt_sha256 == sealed.receipt_sha256
    assert len(verified.receipt["source_sha256s"]) == 5

    hits = query_generation(
        index_root,
        spec,
        ["test query"],
        _text_embedder_factory,
        top_k=5,
        expected_attestation_sha256=attestation_sha,
    )["test query"]
    assert len(hits) == 5

    loc_hits = query_generation_with_locations(
        index_root,
        spec,
        ["test query"],
        _text_embedder_factory,
        top_k=5,
        expected_attestation_sha256=attestation_sha,
    )["test query"]
    assert len(loc_hits) == 5


def test_working_window_incremental_append_from_sealed_snapshot_seals_once(monkeypatch, tmp_path: Path):
    spec, session = _synthetic_authentic_v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"

    v1_videos = []
    for idx in range(2):
        v = tmp_path / f"batch1_{idx}.mp4"
        v.write_bytes(f"batch1-{idx}".encode("utf-8"))
        v1_videos.append(v)

    w1 = open_working_generation(index_root, spec, session, execution_authorization_ref="auth-b1")
    for v in v1_videos:
        assert append_source_to_working_generation(w1, v, session).disposition == "INDEXED"
    sealed1 = seal_working_generation(w1, session)
    att1 = write_generation_review_attestation(
        sealed1.paths, sealed1.receipt_sha256, reviewer_identity="rev", finding="ok-1"
    )

    seal_calls = []
    real_finalize = provenance_module.finalize_generation_receipt

    def counting_finalize(*args, **kwargs):
        seal_calls.append(kwargs.get("revision"))
        return real_finalize(*args, **kwargs)

    monkeypatch.setattr(provenance_module, "finalize_generation_receipt", counting_finalize)

    w2 = open_working_generation(
        index_root,
        spec,
        session,
        base_attestation_sha256=att1,
        execution_authorization_ref="auth-b2",
    )
    for idx in range(3):
        v = tmp_path / f"batch2_{idx}.mp4"
        v.write_bytes(f"batch2-{idx}".encode("utf-8"))
        assert append_source_to_working_generation(w2, v, session).disposition == "INDEXED"

    # Prior sealed generation must still verify with rev 1 while w2 is unsealed.
    assert verify_generation_attestation(sealed1.paths, att1).receipt["committed_rows"] == 2
    assert seal_calls == []

    sealed2 = seal_working_generation(w2, session, base_attestation_sha256=att1)
    assert seal_calls == [2]
    assert sealed2.artifact_revision == 2
    assert sealed2.committed_rows == 5
    assert sealed2.receipt.base_receipt_sha256 == sealed1.receipt_sha256
    assert sealed2.receipt.base_attestation_sha256 == att1

    att2 = write_generation_review_attestation(
        sealed2.paths, sealed2.receipt_sha256, reviewer_identity="rev", finding="ok-2"
    )
    verified2 = verify_generation_attestation(sealed2.paths, att2)
    assert verified2.receipt["committed_rows"] == 5
    assert len(verified2.receipt["source_sha256s"]) == 5


def test_unsealed_working_window_fails_closed_before_text_embedder(monkeypatch, tmp_path: Path):
    spec, session = _synthetic_authentic_v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"unsealed-clip")

    window = open_working_generation(
        index_root, spec, session, execution_authorization_ref="auth-unsealed"
    )
    assert append_source_to_working_generation(window, video, session).disposition == "INDEXED"

    embedder_called = []

    def forbidden_factory():
        embedder_called.append(True)
        return _text_embedder_factory()

    for target_root in (window.workspace_root, window.paths.root):
        for expected_att in ("a" * 64, None):
            with pytest.raises(ValueError, match="GENERATION_NOT_SEALED"):
                query_generation(
                    target_root,
                    spec,
                    ["q"],
                    forbidden_factory,
                    top_k=1,
                    expected_attestation_sha256=expected_att,
                )
            with pytest.raises(ValueError, match="GENERATION_NOT_SEALED"):
                query_generation_with_locations(
                    target_root,
                    spec,
                    ["q"],
                    forbidden_factory,
                    top_k=1,
                    expected_attestation_sha256=expected_att,
                )

    with pytest.raises(ValueError, match="GENERATION_NOT_SEALED"):
        verify_generation_attestation(window.paths, "a" * 64)

    assert embedder_called == [], "text embedder must never be loaded for unsealed working windows"
    abort_working_generation(window)


def test_sealed_v2_queries_succeed_concurrently_during_working_window_ingest(monkeypatch, tmp_path: Path):
    embed_entered = threading.Event()
    release_embed = threading.Event()
    gate_active = False

    def on_embed(_paths):
        if gate_active:
            embed_entered.set()
            assert release_embed.wait(timeout=5), "timed out waiting for concurrent reader test"

    spec, session = _synthetic_authentic_v2_harness(monkeypatch, tmp_path, on_embed=on_embed)
    index_root = tmp_path / "index"

    v1 = tmp_path / "initial.mp4"
    v1.write_bytes(b"initial-sealed-video")
    w1 = open_working_generation(index_root, spec, session, execution_authorization_ref="auth-init")
    assert append_source_to_working_generation(w1, v1, session).disposition == "INDEXED"
    sealed1 = seal_working_generation(w1, session)
    att1 = write_generation_review_attestation(
        sealed1.paths, sealed1.receipt_sha256, reviewer_identity="rev", finding="initial"
    )

    v2 = tmp_path / "second.mp4"
    v2.write_bytes(b"second-working-video")
    gate_active = True
    worker_result = {}

    def run_working_batch():
        w2 = open_working_generation(
            index_root,
            spec,
            session,
            base_attestation_sha256=att1,
            execution_authorization_ref="auth-concurrent",
        )
        worker_result["append"] = append_source_to_working_generation(w2, v2, session)
        worker_result["sealed"] = seal_working_generation(w2, session, base_attestation_sha256=att1)

    thread = threading.Thread(target=run_working_batch)
    thread.start()
    assert embed_entered.wait(timeout=5), "working window did not reach active embedding phase"

    # While working window is actively embedding, sealed v2 queries on prior snapshot must succeed.
    hits = query_generation(
        index_root,
        spec,
        ["concurrent-query"],
        _text_embedder_factory,
        top_k=5,
        expected_attestation_sha256=att1,
    )["concurrent-query"]
    loc_hits = query_generation_with_locations(
        index_root,
        spec,
        ["concurrent-query"],
        _text_embedder_factory,
        top_k=5,
        expected_attestation_sha256=att1,
    )["concurrent-query"]
    assert len(hits) == 1
    assert len(loc_hits) == 1

    release_embed.set()
    thread.join(timeout=5)
    assert not thread.is_alive()
    assert worker_result["append"].disposition == "INDEXED"
    sealed2 = worker_result["sealed"]
    assert sealed2.committed_rows == 2

    att2 = write_generation_review_attestation(
        sealed2.paths, sealed2.receipt_sha256, reviewer_identity="rev", finding="post-seal"
    )
    hits_after = query_generation(
        index_root,
        spec,
        ["concurrent-query"],
        _text_embedder_factory,
        top_k=5,
        expected_attestation_sha256=att2,
    )["concurrent-query"]
    assert len(hits_after) == 2


def test_working_window_enforces_base_attestation_and_space_id_compatibility(monkeypatch, tmp_path: Path):
    spec, session = _synthetic_authentic_v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"

    v1 = tmp_path / "v1.mp4"
    v1.write_bytes(b"video-one")
    w1 = open_working_generation(index_root, spec, session, execution_authorization_ref="auth-1")
    append_source_to_working_generation(w1, v1, session)
    sealed1 = seal_working_generation(w1, session)
    att1 = write_generation_review_attestation(
        sealed1.paths, sealed1.receipt_sha256, reviewer_identity="rev", finding="ok"
    )

    with pytest.raises(ValueError, match="BASE_ATTESTATION_REQUIRED"):
        open_working_generation(index_root, spec, session, execution_authorization_ref="auth-2")

    with pytest.raises(ValueError, match="ATTESTATION_NOT_FOUND_OR_INVALID"):
        open_working_generation(
            index_root,
            spec,
            session,
            base_attestation_sha256="f" * 64,
            execution_authorization_ref="auth-2",
        )

    other_profile = replace(session.profile, embedding_dim=512)
    other_space = SemanticSpace(
        model_identity=other_profile.model_id,
        frozen_revision=other_profile.frozen_revision,
        weights_sha256=other_profile.weights_sha256,
        processor_digest=other_profile.processor_digest,
        image_preprocessing_digest=other_profile.image_preprocessing_digest,
        text_preprocessing_contract=other_profile.text_preprocessing_contract,
        embedding_dim=other_profile.embedding_dim,
        dtype=other_profile.output_dtype,
        normalization=other_profile.normalization,
    )
    other_spec = build_generation_spec(
        other_space, schema_version=2, provenance_contract_version=1
    )
    other_session = replace(session, profile=other_profile, dimension=512)
    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH"):
        open_working_generation(
            index_root, other_spec, other_session, execution_authorization_ref="auth-other"
        )

    w2 = open_working_generation(
        index_root,
        spec,
        session,
        base_attestation_sha256=att1,
        execution_authorization_ref="auth-3",
    )
    with pytest.raises(ValueError, match="BASE_ATTESTATION_MISMATCH"):
        seal_working_generation(w2, session, base_attestation_sha256="e" * 64)

    abort_working_generation(w2)
    assert not w2.workspace_root.exists()
    assert verify_generation_attestation(sealed1.paths, att1).receipt["committed_rows"] == 1
