"""Integration tests verifying multi-source batch commit & single-seal behavior for schema v2.

All fixtures and embeddings are synthetic test doubles exercising the real
multi_source_index, multi_source_lifecycle, PersistentLocalSemanticIndexEngine,
and generation_provenance paths without model weights or ffmpeg.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index import generation_provenance as provenance
from persistent_local_index import indexer as persistent_indexer
from persistent_local_index import siglip2_native
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_profile import ModelProfile
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import generation_paths
from vip_fvs.multi_source_index import index_multi_source_manifest
from vip_fvs.multi_source_lifecycle import reconcile_multi_source_index
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


class _V2PersistentEngine(PersistentLocalSemanticIndexEngine):
    """Persistent engine configured to build schema v2 specs for batch tests."""

    def build_generation_spec(self, space):
        return build_generation_spec(
            space,
            sampling_interval_seconds=4.5,
            schema_version=2,
            provenance_contract_version=1,
        )


def _setup_v2_multi_source_harness(monkeypatch, tmp_path: Path):
    from persistent_local_index.model_space import SIGLIP2_BASE_PROCESSOR_ASSETS, canonical_json

    asset_digests = tuple((name, "1" * 64) for name in sorted(SIGLIP2_BASE_PROCESSOR_ASSETS))
    processor_digest = hashlib.sha256(
        canonical_json({
            "identity_mapping": "vip-processor-assets-v1",
            "assets": [{"name": name, "sha256": digest} for name, digest in asset_digests],
        }).encode("utf-8")
    ).hexdigest()
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256="612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b",
        processor_asset_digests=asset_digests,
        processor_digest=processor_digest,
        image_preprocessing_digest="1" * 64,
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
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

    def _fake_embed_images(self, paths):
        rows = []
        for path in paths:
            digest = hashlib.sha256(Path(path).read_bytes()).digest()
            rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
            vec = rng.standard_normal(self.dimension).astype(np.float32)
            rows.append(vec / np.linalg.norm(vec))
        return np.stack(rows).astype(np.float32)

    monkeypatch.setattr(
        siglip2_native.AuthenticSiglip2Session, "embed_images", _fake_embed_images
    )
    monkeypatch.setattr(
        persistent_indexer,
        "probe_stream",
        lambda _p: StreamInfo(0, "synthetic", 16, 16, 1, 1000, 4.5),
    )

    def _sample(path, _interval, staging_dir):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame_00.png"
        frame.write_bytes(b"frame:" + Path(path).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    def _thumb(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    monkeypatch.setattr(persistent_indexer, "sample_one_pass", _sample)
    monkeypatch.setattr(persistent_indexer, "make_thumbnail", _thumb)

    session = siglip2_native.AuthenticSiglip2Session(
        profile=profile,
        runtime_identity="synthetic-v2-ms-runtime/v1",
        model=object(),
        processor=object(),
        device="cpu",
        model_root=tmp_path / "synthetic-model",
        dimension=768,
        _loader_capability=siglip2_native._AUTHENTIC_SESSION_CAPABILITY,
    )
    return _V2PersistentEngine(), space, session


def _entry(path: Path, revision: str, payload: bytes) -> SourceManifestEntry:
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


def _manifest(*entries: SourceManifestEntry, label: str = "a") -> MultiSourceManifest:
    ordered = tuple(
        sorted(entries, key=lambda e: (e.revision_id.encode("utf-8"), str(e.source_path).encode("utf-8")))
    )
    return MultiSourceManifest(ordered, hashlib.sha256(label.encode("utf-8")).hexdigest())


def test_multi_source_index_seals_once_per_batch_and_preserves_refused_and_failed(
    monkeypatch, tmp_path: Path
):
    engine, space, session = _setup_v2_multi_source_harness(monkeypatch, tmp_path)
    finalize_calls: list[int] = []
    artifact_set_calls: list[int] = []
    real_finalize = provenance.finalize_generation_receipt
    real_artifact_set = provenance.artifact_set

    def spy_finalize(*args, **kwargs):
        finalize_calls.append(1)
        return real_finalize(*args, **kwargs)

    def spy_artifact_set(*args, **kwargs):
        artifact_set_calls.append(1)
        return real_artifact_set(*args, **kwargs)

    monkeypatch.setattr(provenance, "finalize_generation_receipt", spy_finalize)
    monkeypatch.setattr(provenance, "artifact_set", spy_artifact_set)

    # 4 authorized videos + 1 refused (unauthorized) + 1 failed (missing file).
    authorized_paths = []
    entries = []
    for idx in range(4):
        p = tmp_path / f"video_{idx}.bin"
        payload = f"authorized-video-{idx}".encode("utf-8")
        p.write_bytes(payload)
        authorized_paths.append(p)
        entries.append(_entry(p, f"rev-auth-{idx}", payload))

    refused_path = tmp_path / "refused.bin"
    refused_path.write_bytes(b"refused-payload")
    entries.append(_entry(refused_path, "rev-refused", b"refused-payload"))

    missing_path = tmp_path / "missing.bin"
    entries.append(_entry(missing_path, "rev-missing", b"never-written"))

    manifest = _manifest(*entries, label="batch-1")
    index_root = tmp_path / "index"

    result = index_multi_source_manifest(
        manifest,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda e: e.revision_id != "rev-refused",
        execution_authorization_ref="ms-batch-auth-001",
    )

    by_rev = {item.revision_id: item for item in result.results}
    for idx in range(4):
        assert by_rev[f"rev-auth-{idx}"].disposition == "INDEXED"
    assert by_rev["rev-refused"].disposition == "REFUSED"
    assert by_rev["rev-refused"].error == "SOURCE_USE_NOT_AUTHORIZED"
    assert by_rev["rev-missing"].disposition == "FAILED"
    assert by_rev["rev-missing"].error == "SOURCE_NOT_REGULAR_FILE"

    # Exactly ONE receipt seal and ONE artifact_set hash for all 4 authorized videos!
    assert len(finalize_calls) == 1
    assert len(artifact_set_calls) == 1


def test_reconcile_multi_source_index_seals_once_for_multiple_additions(
    monkeypatch, tmp_path: Path
):
    engine, space, session = _setup_v2_multi_source_harness(monkeypatch, tmp_path)
    finalize_calls: list[int] = []
    artifact_set_calls: list[int] = []
    real_finalize = provenance.finalize_generation_receipt
    real_artifact_set = provenance.artifact_set

    monkeypatch.setattr(
        provenance,
        "finalize_generation_receipt",
        lambda *a, **kw: (finalize_calls.append(1), real_finalize(*a, **kw))[1],
    )
    monkeypatch.setattr(
        provenance,
        "artifact_set",
        lambda *a, **kw: (artifact_set_calls.append(1), real_artifact_set(*a, **kw))[1],
    )

    v0 = tmp_path / "v0.bin"
    v0.write_bytes(b"initial-video-0")
    previous = _manifest(_entry(v0, "rev-0", v0.read_bytes()), label="prev")
    index_root = tmp_path / "index"

    init_res = index_multi_source_manifest(
        previous,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _e: True,
        execution_authorization_ref="ms-reconcile-init",
    )
    assert init_res.results[0].disposition == "INDEXED"
    assert len(finalize_calls) == 1

    # Attest revision 1 before reconciling 3 new additions in a single batch.
    gen_root = index_root / "generations" / init_res.generation_id
    paths = generation_paths(gen_root)
    receipt_1 = sorted((gen_root / "provenance" / "receipts").glob("*.json"))[-1].stem
    att_1 = provenance.write_generation_review_attestation(
        paths, receipt_1, reviewer_identity="test-reviewer", finding="rev1-ok"
    )

    finalize_calls.clear()
    artifact_set_calls.clear()

    added_entries = []
    for idx in (1, 2, 3):
        vp = tmp_path / f"v{idx}.bin"
        vp.write_bytes(f"added-video-{idx}".encode("utf-8"))
        added_entries.append(_entry(vp, f"rev-{idx}", vp.read_bytes()))
    refused_added = tmp_path / "v4_refused.bin"
    refused_added.write_bytes(b"refused-added")
    added_entries.append(_entry(refused_added, "rev-4-refused", refused_added.read_bytes()))

    current = _manifest(previous.entries[0], *added_entries, label="curr")

    reconcile_res = reconcile_multi_source_index(
        previous,
        current,
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda e: e.revision_id != "rev-4-refused",
        base_attestation_sha256=att_1,
        execution_authorization_ref="ms-reconcile-batch",
    )

    by_locator = {d.locator: d.disposition for d in reconcile_res.dispositions}
    assert by_locator[str(v0)] == "UNCHANGED"
    for idx in (1, 2, 3):
        assert by_locator[str(tmp_path / f"v{idx}.bin")] == "INDEXED"
    assert by_locator[str(refused_added)] == "REFUSED"

    # Exactly ONE receipt seal and ONE artifact_set hash for all 3 reconciled additions!
    assert len(finalize_calls) == 1
    assert len(artifact_set_calls) == 1
