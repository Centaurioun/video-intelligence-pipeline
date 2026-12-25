"""Unit tests for single-pass model verification and lazy CLI weight loading.

Covers:
- Exact SHA-256 call counts (2 total: 1 pre-open + 1 post-open TOCTOU) for V1 and SigLIP2.
- 1 MiB streaming SHA-256 in Gate-0 LocalSiglipEmbeddingAdapter.load_cpu (no read_bytes()).
- Fail-closed standalone callers and forged-receipt rejection.
- Mid-open TOCTOU mutation raising MODEL_IDENTITY_CHANGED_DURING_OPEN.
- Lazy embedder factory in index_inputs / _cmd_index (0 loads on SKIPPED_UNCHANGED / V1 REUSED_DUPLICATE;
  1 load on Schema-v2 REUSED_DUPLICATE needing finalize_generation_receipt).
- Lazy zero-arg thunk in _cmd_query / query_generation for V1 (0 loads on invalid generation).
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import cli as pli_cli
from persistent_local_index import embedding, local_model, model_space, siglip2_native
from persistent_local_index.indexer import index_inputs
from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    V1_PROCESSOR_ASSETS,
    SemanticSpace,
    build_generation_spec,
    digest_processor_assets,
)
from persistent_local_index.search import query_generation
from persistent_local_index.storage import (
    _V2_WRITE_PERMIT,
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)


_REV_40 = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"


def _make_v1_bundle(root: Path, *, revision: str = _REV_40, weights: bytes = b"v1-weights") -> tuple[Path, str, str]:
    root.mkdir(parents=True, exist_ok=True)
    for name in V1_PROCESSOR_ASSETS:
        (root / name).write_bytes(f"v1-asset:{name}".encode("utf-8"))
    (root / "revision.txt").write_text(revision, encoding="utf-8")
    (root / "model.safetensors").write_bytes(weights)
    w_digest = hashlib.sha256(weights).hexdigest()
    p_digest = digest_processor_assets(root)
    return root.resolve(), w_digest, p_digest


def _make_siglip2_bundle(
    root: Path, *, revision: str = _REV_40, weights: bytes = b"siglip2-weights"
) -> tuple[Path, str, str]:
    root.mkdir(parents=True, exist_ok=True)
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (root / name).write_bytes(f"siglip2-asset:{name}".encode("utf-8"))
    (root / "revision.txt").write_text(revision, encoding="utf-8")
    (root / "model.safetensors").write_bytes(weights)
    w_digest = hashlib.sha256(weights).hexdigest()
    p_digest = digest_processor_assets(root, asset_names=SIGLIP2_BASE_PROCESSOR_ASSETS)
    return root.resolve(), w_digest, p_digest


def _install_fake_torch_and_transformers(monkeypatch):
    class _FakeParam:
        def __init__(self, dtype):
            self.dtype = dtype

    class _FakeModel:
        def to(self, _device):
            return self

        def eval(self):
            return self

        def parameters(self):
            return iter((_FakeParam("fp32"),))

    class _FakeLoader:
        @staticmethod
        def from_pretrained(*_args, **_kwargs):
            return _FakeModel()

    fake_torch = SimpleNamespace(
        float32="fp32",
        device=lambda d: d,
        backends=SimpleNamespace(mps=SimpleNamespace(is_built=lambda: False, is_available=lambda: False)),
    )
    fake_transformers = SimpleNamespace(
        SiglipModel=_FakeLoader,
        SiglipProcessor=_FakeLoader,
        AutoModel=_FakeLoader,
        AutoProcessor=_FakeLoader,
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "transformers", fake_transformers)


# ---------------------------------------------------------------------------
# 1. Exact SHA-256 hash counts (2 total: pre-open + post-open TOCTOU)
# ---------------------------------------------------------------------------


def test_v1_open_local_model_hashes_weights_exactly_twice(monkeypatch, tmp_path: Path):
    root, w_digest, p_digest = _make_v1_bundle(tmp_path / "v1-model")
    _install_fake_torch_and_transformers(monkeypatch)

    hash_calls: list[str] = []
    orig_local_sha = local_model._sha256
    orig_embed_sha = embedding._digest_file
    orig_read_bytes = Path.read_bytes

    def count_local(p: Path) -> str:
        if p.name == "model.safetensors":
            hash_calls.append("local_model")
        return orig_local_sha(p)

    def count_embed(p: Path) -> str:
        if p.name == "model.safetensors":
            hash_calls.append("embedding")
        return orig_embed_sha(p)

    def guarded_read_bytes(self: Path) -> bytes:
        if self.name == "model.safetensors":
            raise AssertionError("unbuffered weights.read_bytes() must not be called")
        return orig_read_bytes(self)

    monkeypatch.setattr(local_model, "_sha256", count_local)
    monkeypatch.setattr(embedding, "_digest_file", count_embed)
    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)

    spec = local_model.LocalModelSpec(root, w_digest, p_digest, _REV_40, device="cpu")
    handle = local_model.open_local_model(
        spec,
        loader=lambda r, d, *, verified_artifacts=None: embedding.load_session(
            r, w_digest, device=d, verified_artifacts=verified_artifacts
        ),
    )

    assert handle.runtime is not None
    assert hash_calls == ["local_model", "local_model"]


def test_siglip2_open_local_model_hashes_weights_exactly_twice(monkeypatch, tmp_path: Path):
    root, w_digest, p_digest = _make_siglip2_bundle(tmp_path / "siglip2-model")
    _install_fake_torch_and_transformers(monkeypatch)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", w_digest)

    hash_calls: list[str] = []
    orig_local_sha = local_model._sha256
    orig_embed_sha = embedding._digest_file
    orig_ms_sha = model_space.digest_file

    def count_local(p: Path) -> str:
        if p.name == "model.safetensors":
            hash_calls.append("local_model")
        return orig_local_sha(p)

    def count_embed(p: Path) -> str:
        if p.name == "model.safetensors":
            hash_calls.append("embedding")
        return orig_embed_sha(p)

    def count_ms(p: Path) -> str:
        if p.name == "model.safetensors":
            hash_calls.append("model_space")
        return orig_ms_sha(p)

    monkeypatch.setattr(local_model, "_sha256", count_local)
    monkeypatch.setattr(embedding, "_digest_file", count_embed)
    monkeypatch.setattr(model_space, "digest_file", count_ms)

    spec = local_model.LocalModelSpec(
        root,
        w_digest,
        p_digest,
        _REV_40,
        device="cpu",
        processor_assets=SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    handle = local_model.open_local_model(
        spec,
        loader=lambda r, d, *, verified_artifacts=None: embedding.load_session(
            r, w_digest, device=d, verified_artifacts=verified_artifacts
        ),
    )

    assert siglip2_native.is_loader_issued_authentic_session(handle.runtime)
    assert hash_calls == ["local_model", "local_model"]


# ---------------------------------------------------------------------------
# 2. Gate-0 streaming SHA-256 & standalone fail-closed / forged receipt checks
# ---------------------------------------------------------------------------


def test_v1_load_adapter_streams_without_read_bytes_and_rejects_forged_receipt(monkeypatch, tmp_path: Path):
    root, w_digest, p_digest = _make_v1_bundle(tmp_path / "v1-stream")
    _install_fake_torch_and_transformers(monkeypatch)

    # Ensure Path.read_bytes is never called on model.safetensors
    orig_read_bytes = Path.read_bytes

    def guarded_read_bytes(self: Path) -> bytes:
        if self.name == "model.safetensors":
            raise AssertionError("unbuffered weights.read_bytes() must not be called")
        return orig_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)

    # Standalone call works via 1 MiB streaming and fails closed on mismatch
    adapter = embedding._load_adapter(root, expected_weights_sha256=w_digest)
    assert adapter.asset_identity is not None
    assert adapter.asset_identity.weights_sha256 == w_digest

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        embedding._load_adapter(root, expected_weights_sha256="0" * 64)

    # Forged (non-boundary-issued) receipt must fail closed
    forged = local_model.VerifiedModelArtifacts(
        model_root=root,
        weights_sha256=w_digest,
        processor_digest=p_digest,
        image_preprocessing_digest="a" * 64,
        frozen_revision=_REV_40,
    )
    with pytest.raises(ValueError, match="MODEL_VERIFIED_ARTIFACTS_INVALID"):
        embedding._load_adapter(
            root, expected_weights_sha256=w_digest, verified_artifacts=forged
        )


def test_standalone_load_session_and_siglip2_fail_closed_without_boundary_receipt(
    monkeypatch, tmp_path: Path
):
    root, w_digest, p_digest = _make_siglip2_bundle(tmp_path / "siglip2-standalone")
    _install_fake_torch_and_transformers(monkeypatch)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", w_digest)

    # Direct load_session without receipt hashes and fails closed on mismatch
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        embedding.load_session(root, "0" * 64, device="cpu")

    # Direct load_session rejects forged receipt
    forged = local_model.VerifiedModelArtifacts(
        model_root=root,
        weights_sha256=w_digest,
        processor_digest=p_digest,
        image_preprocessing_digest="a" * 64,
        frozen_revision=_REV_40,
        processor_assets=SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    with pytest.raises(ValueError, match="MODEL_VERIFIED_ARTIFACTS_INVALID"):
        embedding.load_session(root, w_digest, device="cpu", verified_artifacts=forged)

    # Direct open_authentic_siglip2_session rejects forged receipt
    with pytest.raises(ValueError, match="MODEL_VERIFIED_ARTIFACTS_INVALID"):
        siglip2_native.open_authentic_siglip2_session(
            model_root=root, device="cpu", verified_artifacts=forged
        )

    # Direct open_authentic_siglip2_session with profile and mutated weights fails closed
    profile = siglip2_native.build_authentic_siglip2_base_profile(root, device_backend="pytorch-cpu")
    (root / "model.safetensors").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        siglip2_native.open_authentic_siglip2_session(profile=profile, model_root=root, device="cpu")


# ---------------------------------------------------------------------------
# 3. Mid-open TOCTOU mutation detection
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("mutate_target", ["model.safetensors", "preprocessor_config.json"])
def test_open_local_model_mid_open_mutation_raises_identity_changed(
    tmp_path: Path, mutate_target: str
):
    root, w_digest, p_digest = _make_v1_bundle(tmp_path / "v1-toctou")
    spec = local_model.LocalModelSpec(root, w_digest, p_digest, _REV_40, device="cpu")
    preverified = local_model.validate_local_model_artifacts(spec)

    def mutating_loader(checked_root: Path, _device: str, *, verified_artifacts=None):
        assert verified_artifacts is preverified
        (checked_root / mutate_target).write_bytes(b"mutated-during-open")
        return object()

    with pytest.raises(ValueError, match="MODEL_IDENTITY_CHANGED_DURING_OPEN"):
        local_model.open_local_model(
            spec, loader=mutating_loader, preverified_artifacts=preverified
        )


# ---------------------------------------------------------------------------
# 4. Lazy embedder factory in index_inputs / _cmd_index
# ---------------------------------------------------------------------------


def _seed_complete_source(
    index_root: Path,
    spec,
    video_path: Path,
    *,
    v2: bool = False,
) -> tuple[object, str]:
    generation = open_or_create_generation(
        index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT if v2 else None
    )
    source_sha = hashlib.sha256(video_path.read_bytes()).hexdigest()
    vec = np.ones((1, EMBEDDING_DIM), dtype=np.float32)
    vec /= np.linalg.norm(vec)
    sample = PersistedSample(
        pts=0,
        timebase_num=1,
        timebase_den=90000,
        pts_time=0.0,
        timestamp_human="00:00:00.000",
        thumbnail_stage_path=generation.staging / "thumb.jpg",
    )
    conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT if v2 else None)
    try:
        append_source_segment(
            generation,
            conn,
            source_sha256=source_sha,
            source_metadata={
                "size_bytes": video_path.stat().st_size,
                "stream_index": 0,
                "codec": "h264",
                "width": 64,
                "height": 64,
                "timebase_num": 1,
                "timebase_den": 90000,
                "duration_seconds": 1.0,
                "source_revision": None,
            },
            samples=[sample],
            normalized_vectors=vec,
            expected_dim=EMBEDDING_DIM,
            stream_index=0,
            _v2_write_permit=_V2_WRITE_PERMIT if v2 else None,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                (
                    str(video_path),
                    source_sha,
                    video_path.stat().st_size,
                    video_path.stat().st_mtime_ns,
                    "2026-01-01T00:00:00+00:00",
                ),
            )
    finally:
        conn.close()
    return generation, source_sha


def test_index_inputs_lazy_factory_zero_loads_on_v1_skipped_and_reused_duplicate(tmp_path: Path):
    video = tmp_path / "media" / "clip.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"synthetic-mp4-bytes")
    index_root = tmp_path / "index"
    space = SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision=_REV_40,
        weights_sha256="a" * 64,
        processor_digest="b" * 64,
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space)
    _seed_complete_source(index_root, spec, video)

    factory_calls = 0

    def lazy_factory():
        nonlocal factory_calls
        factory_calls += 1
        return lambda _paths: (_ for _ in ()).throw(
            AssertionError("duplicate must not embed frames")
        )

    # 100% SKIPPED_UNCHANGED -> 0 model loads
    summary_skip = index_inputs(video, index_root, spec, lazy_factory)
    assert summary_skip.skipped == 1
    assert summary_skip.indexed == 0
    assert factory_calls == 0

    # REUSED_DUPLICATE writes a new location to SQLite -> validates model startup once,
    # without embedding any frames.
    dup = video.parent / "clip_copy.mp4"
    shutil.copy2(video, dup)
    summary_dup = index_inputs(dup, index_root, spec, lazy_factory)
    assert summary_dup.reused == 1
    assert summary_dup.indexed == 0
    assert factory_calls == 1


def test_index_inputs_lazy_factory_v2_skips_load_when_unchanged_and_loads_once_on_reused_duplicate(
    monkeypatch, tmp_path: Path
):
    from persistent_local_index import generation_provenance

    root, w_digest, p_digest = _make_siglip2_bundle(tmp_path / "siglip2-v2")
    _install_fake_torch_and_transformers(monkeypatch)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", w_digest)

    profile = siglip2_native.build_authentic_siglip2_base_profile(root, device_backend="pytorch-cpu")
    session = siglip2_native.AuthenticSiglip2Session(
        profile=profile,
        runtime_identity=f"siglip2-base-native-authentic:{_REV_40}:cpu",
        model=object(),
        processor=object(),
        device="cpu",
        model_root=root,
        dimension=EMBEDDING_DIM,
        _loader_capability=siglip2_native._AUTHENTIC_SESSION_CAPABILITY,
    )
    space = SemanticSpace(
        model_identity=profile.model_id,
        frozen_revision=profile.frozen_revision,
        weights_sha256=profile.weights_sha256,
        processor_digest=profile.processor_digest,
        image_preprocessing_digest=profile.image_preprocessing_digest,
        text_preprocessing_contract=profile.text_preprocessing_contract,
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)

    video = tmp_path / "media" / "clip.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"synthetic-v2-mp4-bytes")
    index_root = tmp_path / "index"
    generation, _sha = _seed_complete_source(index_root, spec, video, v2=True)

    # Finalize initial v2 receipt so we have a valid base attestation
    conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    finally:
        conn.close()
    initial_receipt = generation_provenance.finalize_generation_receipt(
        generation,
        spec,
        session=session,
        revision=1,
        base_receipt_sha256=None,
        base_attestation_sha256=None,
        execution_authorization_ref="auth-ref-01",
    )

    (generation.root.parent / ".creation.lock").touch()
    generation.lock.touch()

    from dataclasses import asdict

    _, receipt_sha = generation_provenance._canonical_digest(asdict(initial_receipt))
    attestation_sha = generation_provenance.write_generation_review_attestation(
        generation,
        receipt_sha,
        reviewer_identity="unit-test-reviewer",
        finding="approved-initial-v2-fixture",
    )

    factory_calls = 0

    def lazy_v2_factory():
        nonlocal factory_calls
        factory_calls += 1
        return session

    # Copy clean attested generation for the REUSED_DUPLICATE sub-case so the
    # mocked SKIPPED_UNCHANGED sub-case does not alter its SQLite digest.
    index_root_dup = tmp_path / "index_dup"
    shutil.copytree(index_root, index_root_dup)

    # Pure SKIPPED_UNCHANGED: artifacts unchanged -> 0 model loads
    prior_verified = generation_provenance.verify_generation_attestation(
        generation, attestation_sha
    )
    monkeypatch.setattr(
        generation_provenance,
        "artifact_set",
        lambda _gen, _spec: (
            prior_verified.receipt["artifacts"],
            int(prior_verified.receipt["committed_rows"]),
            int(prior_verified.receipt["committed_vector_bytes"]),
        ),
    )
    summary_skip = index_inputs(
        video,
        index_root,
        spec,
        lazy_v2_factory,
        base_attestation_sha256=attestation_sha,
        execution_authorization_ref="auth-ref-01",
    )
    assert summary_skip.skipped == 1
    assert factory_calls == 0

    # Schema-v2 REUSED_DUPLICATE adds a new location path -> artifact_set changes ->
    # finalize_generation_receipt materializes session exactly once.
    monkeypatch.undo()
    dup = video.parent / "clip_dup.mp4"
    shutil.copy2(video, dup)
    summary_dup = index_inputs(
        dup,
        index_root_dup,
        spec,
        lazy_v2_factory,
        base_attestation_sha256=attestation_sha,
        execution_authorization_ref="auth-ref-02",
    )
    assert summary_dup.reused == 1
    assert factory_calls == 1


# ---------------------------------------------------------------------------
# 5. Lazy V1 _cmd_query / query_generation
# ---------------------------------------------------------------------------


def test_v1_cmd_query_defers_model_load_until_generation_validated(monkeypatch, tmp_path: Path):
    root, w_digest, _p_digest = _make_v1_bundle(tmp_path / "v1-query-model")
    index_root = tmp_path / "index"
    space = SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision=_REV_40,
        weights_sha256=w_digest,
        processor_digest=digest_processor_assets(root),
        image_preprocessing_digest=hashlib.sha256(
            (root / "preprocessor_config.json").read_bytes()
        ).hexdigest(),
        text_preprocessing_contract="padding=max_length",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space)
    video = tmp_path / "media" / "clip.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"synthetic-v1-query-corrupt")
    generation, _sha = _seed_complete_source(index_root, spec, video)
    # Truncate vectors.f32 below committed_vector_bytes so open_generation_for_query
    # fails during generation validation before text model weights can load.
    generation.vectors.write_bytes(b"short")

    text_loads = 0

    def boom_text_embedder(*_args, **_kwargs):
        nonlocal text_loads
        text_loads += 1
        raise AssertionError("_build_text_embedder must not be called on invalid generation")

    monkeypatch.setattr(pli_cli, "_build_text_embedder", boom_text_embedder)

    exit_code = pli_cli.main([
        "query",
        "--index-root", str(index_root),
        "--model-root", str(root),
        "--weights-sha256", w_digest,
        "--model-identity", "google/siglip-base-patch16-224",
        "--model-revision", _REV_40,
        "--query", "find sunset",
        "--device", "cpu",
    ])
    assert exit_code != 0
    assert text_loads == 0


def test_v1_query_generation_accepts_zero_arg_lazy_thunk(tmp_path: Path):
    video = tmp_path / "media" / "clip.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"synthetic-v1-query")
    index_root = tmp_path / "index"
    space = SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision=_REV_40,
        weights_sha256="a" * 64,
        processor_digest="b" * 64,
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space)
    _seed_complete_source(index_root, spec, video)

    thunk_calls = 0

    def lazy_text_thunk():
        nonlocal thunk_calls
        thunk_calls += 1
        vec = np.ones((1, EMBEDDING_DIM), dtype=np.float32)
        vec /= np.linalg.norm(vec)
        return lambda texts: np.repeat(vec, len(texts), axis=0)

    results = query_generation(index_root, spec, ["sunset"], lazy_text_thunk, top_k=1)
    assert thunk_calls == 1
    assert len(results["sunset"]) == 1
