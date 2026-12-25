"""Integration tests for schema v2 working-window batch appends in multi-source indexing and lifecycle."""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import persistent_local_index.generation_provenance as provenance_module
import persistent_local_index.indexer as persistent_indexer
from persistent_local_index.generation_provenance import (
    verify_generation_attestation,
    write_generation_review_attestation,
)
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
from persistent_local_index.model_space import (
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    SemanticSpace,
    build_processor_asset_digests,
    digest_image_preprocessing_assets,
    digest_processor_assets,
)
from persistent_local_index.siglip2_native import (
    AUTHENTIC_TEXT_CONTRACT,
    AuthenticSiglip2Session,
    _AUTHENTIC_SESSION_CAPABILITY,
)
from persistent_local_index.storage import WORKING_GENERATIONS_DIRNAME, generation_paths
from vip_fvs.multi_source_index import index_multi_source_manifest
from vip_fvs.multi_source_lifecycle import (
    reconcile_multi_source_index,
    reconcile_multi_source_manifests,
)
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


def _deterministic_vector(key: str, dim: int = 768) -> np.ndarray:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    raw = np.frombuffer((digest * ((dim * 4 // len(digest)) + 1))[: dim * 4], dtype=np.uint32)
    vec = (raw.astype(np.float64) / float(2**32)) - 0.5
    return (vec / float(np.linalg.norm(vec))).astype(np.float32)


def _v2_harness(monkeypatch, tmp_path: Path, *, fail_on_name: str | None = None):
    def probe(path):
        if fail_on_name and fail_on_name in str(path):
            raise RuntimeError("SYNTHETIC_DECODE_FAILURE")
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

    monkeypatch.setattr(persistent_indexer, "probe_stream", probe)
    monkeypatch.setattr(persistent_indexer, "sample_one_pass", sample)
    monkeypatch.setattr(persistent_indexer, "make_thumbnail", thumbnail)

    def fake_encode_image_paths(self, paths, *, batch_size=8):
        materialized = [Path(p) for p in paths]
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
    engine = PersistentLocalSemanticIndexEngine(schema_version=2, provenance_contract_version=1)
    return engine, space, session


def _source_entry(path: Path, revision: str, payload: bytes) -> SourceManifestEntry:
    path.write_bytes(payload)
    return SourceManifestEntry(
        revision_id=revision,
        content_id=f"content:{revision}",
        source_path=path,
        source_sha256=hashlib.sha256(payload).hexdigest(),
        selected_stream_index=0,
        selection_source="generated-fixture",
        inventory_digest="1" * 64,
        policy_decision_ref="fixture-policy",
        custody_state="PRESERVED",
    )


def _manifest(*entries: SourceManifestEntry, digest_seed: str = "m1") -> MultiSourceManifest:
    ordered = tuple(sorted(entries, key=lambda item: (item.revision_id.encode(), str(item.source_path).encode())))
    digest = hashlib.sha256(digest_seed.encode("utf-8")).hexdigest()
    return MultiSourceManifest(ordered, digest)


def test_index_multi_source_manifest_v2_seals_once_for_n_videos(monkeypatch, tmp_path: Path):
    engine, space, session = _v2_harness(monkeypatch, tmp_path)
    entries = [
        _source_entry(tmp_path / f"v{i}.mp4", f"rev-{i}", f"payload-{i}".encode("utf-8"))
        for i in range(5)
    ]
    manifest = _manifest(*entries, digest_seed="batch-5")
    index_root = tmp_path / "index"

    seal_calls = []
    real_finalize = provenance_module.finalize_generation_receipt

    def counting_finalize(*args, **kwargs):
        seal_calls.append(kwargs.get("revision"))
        return real_finalize(*args, **kwargs)

    monkeypatch.setattr(provenance_module, "finalize_generation_receipt", counting_finalize)

    result = index_multi_source_manifest(
        manifest,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _entry: True,
        execution_authorization_ref="auth-multi-batch-5",
    )

    assert len(result.results) == 5
    assert all(item.disposition == "INDEXED" for item in result.results)
    assert seal_calls == [1], f"expected 1 checkpoint seal for 5 videos, got {seal_calls}"
    assert result.sealed_receipt_sha256 is not None

    published = generation_paths(index_root / "generations" / result.generation_id)
    att = write_generation_review_attestation(
        published, result.sealed_receipt_sha256, reviewer_identity="rev", finding="batch-5-ok"
    )
    verified = verify_generation_attestation(published, att)
    assert verified.receipt["committed_rows"] == 5
    assert len(verified.receipt["source_sha256s"]) == 5


def test_reconcile_multi_source_index_v2_seals_once_across_add_change_remove(monkeypatch, tmp_path: Path):
    engine, space, session = _v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"

    e_keep = _source_entry(tmp_path / "keep.mp4", "rev-keep", b"keep-bytes")
    e_change_old = _source_entry(tmp_path / "change.mp4", "rev-chg-1", b"change-v1")
    e_remove = _source_entry(tmp_path / "remove.mp4", "rev-rem", b"remove-bytes")
    m1 = _manifest(e_keep, e_change_old, e_remove, digest_seed="reconcile-m1")

    res1 = index_multi_source_manifest(
        m1,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _entry: True,
        execution_authorization_ref="auth-m1",
    )
    assert res1.sealed_receipt_sha256 is not None
    published = generation_paths(index_root / "generations" / res1.generation_id)
    att1 = write_generation_review_attestation(
        published, res1.sealed_receipt_sha256, reviewer_identity="rev", finding="m1-ok"
    )

    e_change_new = _source_entry(tmp_path / "change.mp4", "rev-chg-2", b"change-v2")
    e_add_1 = _source_entry(tmp_path / "add1.mp4", "rev-add-1", b"add-1-bytes")
    e_add_2 = _source_entry(tmp_path / "add2.mp4", "rev-add-2", b"add-2-bytes")
    m2 = _manifest(e_keep, e_change_new, e_add_1, e_add_2, digest_seed="reconcile-m2")

    seal_calls = []
    real_finalize = provenance_module.finalize_generation_receipt

    def counting_finalize(*args, **kwargs):
        seal_calls.append(kwargs.get("revision"))
        return real_finalize(*args, **kwargs)

    monkeypatch.setattr(provenance_module, "finalize_generation_receipt", counting_finalize)

    rec = reconcile_multi_source_index(
        m1,
        m2,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _entry: True,
        base_attestation_sha256=att1,
        execution_authorization_ref="auth-m2",
    )

    assert seal_calls == [2], f"expected 1 checkpoint seal for reconciliation, got {seal_calls}"
    assert rec.sealed_receipt_sha256 is not None
    assert rec.deferred_removals == ()

    att2 = write_generation_review_attestation(
        published, rec.sealed_receipt_sha256, reviewer_identity="rev", finding="m2-ok"
    )
    verified2 = verify_generation_attestation(published, att2)
    assert verified2.receipt["artifact_revision"] == 2
    assert verified2.receipt["base_attestation_sha256"] == att1


def test_reconcile_multi_source_manifests_checkpoint_callback_contract():
    old_e = SimpleNamespace(source_path=Path("A.mp4"), source_sha256="a" * 64, revision_id="r1")
    new_e1 = SimpleNamespace(source_path=Path("B.mp4"), source_sha256="b" * 64, revision_id="r2")
    new_e2 = SimpleNamespace(source_path=Path("C.mp4"), source_sha256="c" * 64, revision_id="r3")
    prev = SimpleNamespace(entries=(old_e,), manifest_digest="1" * 64)
    curr = SimpleNamespace(entries=(new_e1, new_e2), manifest_digest="2" * 64)

    seals = []
    clean = reconcile_multi_source_manifests(
        prev,
        curr,
        index_entry=lambda _e: SimpleNamespace(disposition="INDEXED"),
        remove_location=lambda _loc: SimpleNamespace(removed=True),
        generation_id="gen",
        space_id="space",
        seal_checkpoint=lambda: seals.append("sealed") or SimpleNamespace(receipt_sha256="d" * 64),
    )
    assert seals == ["sealed"]
    assert clean.sealed_receipt_sha256 == "d" * 64

    seals_failed = []
    failed = reconcile_multi_source_manifests(
        prev,
        curr,
        index_entry=lambda e: SimpleNamespace(
            disposition="REFUSED" if e.source_path == Path("C.mp4") else "INDEXED"
        ),
        remove_location=lambda _loc: SimpleNamespace(removed=True),
        generation_id="gen",
        space_id="space",
        seal_checkpoint=lambda: seals_failed.append("sealed") or "e" * 64,
    )
    assert seals_failed == []
    assert failed.sealed_receipt_sha256 is None


def test_index_multi_source_manifest_v2_refusal_and_failure_prevent_seal_and_preserve_prior(
    monkeypatch, tmp_path: Path
):
    engine, space, session = _v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"

    e1 = _source_entry(tmp_path / "base.mp4", "rev-base", b"base-video")
    base_manifest = _manifest(e1, digest_seed="base")
    base_res = index_multi_source_manifest(
        base_manifest,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _entry: True,
        execution_authorization_ref="auth-base",
    )
    published = generation_paths(index_root / "generations" / base_res.generation_id)
    att1 = write_generation_review_attestation(
        published, base_res.sealed_receipt_sha256, reviewer_identity="rev", finding="base-ok"
    )

    # Batch with a REFUSED source must not seal or mutate prior generation.
    e_ok = _source_entry(tmp_path / "ok.mp4", "rev-ok", b"ok-video")
    e_refused = _source_entry(tmp_path / "refused.mp4", "rev-refused", b"refused-video")
    m_refused = _manifest(e_ok, e_refused, digest_seed="with-refusal")

    seal_calls = []
    real_finalize = provenance_module.finalize_generation_receipt
    monkeypatch.setattr(
        provenance_module,
        "finalize_generation_receipt",
        lambda *a, **k: seal_calls.append(1) or real_finalize(*a, **k),
    )

    refused_res = index_multi_source_manifest(
        m_refused,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda entry: entry.revision_id != "rev-refused",
        base_attestation_sha256=att1,
        execution_authorization_ref="auth-refusal",
    )
    assert seal_calls == []
    assert refused_res.sealed_receipt_sha256 is None
    assert {r.revision_id: r.disposition for r in refused_res.results} == {
        "rev-ok": "INDEXED",
        "rev-refused": "REFUSED",
    }
    assert verify_generation_attestation(published, att1).receipt["committed_rows"] == 1
    working_dir = index_root / WORKING_GENERATIONS_DIRNAME
    assert not working_dir.exists() or list(working_dir.iterdir()) == []

    # Batch with a FAILED source (decoder error) must also not seal or mutate prior generation.
    engine_fail, space_fail, session_fail = _v2_harness(monkeypatch, tmp_path, fail_on_name="source.snapshot")
    e_fail = _source_entry(tmp_path / "bad.mp4", "rev-bad", b"bad-video")
    m_fail = _manifest(e_fail, digest_seed="with-failure")
    failed_res = index_multi_source_manifest(
        m_fail,
        index_root=index_root,
        engine=engine_fail,
        semantic_space=space_fail,
        image_embedder=session_fail,
        authorize_source=lambda _entry: True,
        base_attestation_sha256=att1,
        execution_authorization_ref="auth-failure",
    )
    assert seal_calls == []
    assert failed_res.sealed_receipt_sha256 is None
    assert failed_res.results[0].disposition == "FAILED"
    assert verify_generation_attestation(published, att1).receipt["committed_rows"] == 1


def test_reconcile_multi_source_index_v2_refusal_prevents_seal_and_preserves_prior(
    monkeypatch, tmp_path: Path
):
    engine, space, session = _v2_harness(monkeypatch, tmp_path)
    index_root = tmp_path / "index"

    e1 = _source_entry(tmp_path / "orig.mp4", "rev-orig", b"orig-bytes")
    m1 = _manifest(e1, digest_seed="orig")
    res1 = index_multi_source_manifest(
        m1,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _entry: True,
        execution_authorization_ref="auth-orig",
    )
    published = generation_paths(index_root / "generations" / res1.generation_id)
    att1 = write_generation_review_attestation(
        published, res1.sealed_receipt_sha256, reviewer_identity="rev", finding="orig-ok"
    )

    # Same-digest move where replacement is REFUSED -> deferred removal & no seal.
    e_moved = _source_entry(tmp_path / "moved.mp4", "rev-moved", b"orig-bytes")
    m2 = _manifest(e_moved, digest_seed="moved")

    seal_calls = []
    real_finalize = provenance_module.finalize_generation_receipt
    monkeypatch.setattr(
        provenance_module,
        "finalize_generation_receipt",
        lambda *a, **k: seal_calls.append(1) or real_finalize(*a, **k),
    )

    rec = reconcile_multi_source_index(
        m1,
        m2,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _entry: False,
        base_attestation_sha256=att1,
        execution_authorization_ref="auth-move-refused",
    )
    assert seal_calls == []
    assert rec.sealed_receipt_sha256 is None
    assert rec.deferred_removals == (str(e1.source_path),)
    assert verify_generation_attestation(published, att1).receipt["committed_rows"] == 1
