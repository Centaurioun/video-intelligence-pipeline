"""Synthetic startup boundaries. No checkpoint, model library or provider is opened."""
from pathlib import Path
import shutil
from types import SimpleNamespace
import hashlib
import os

import numpy as np
import pytest

from persistent_local_index import local_model, siglip2_native, generation_provenance
from persistent_local_index.model_space import (
    EMBEDDING_DIM, SIGLIP2_BASE_PROCESSOR_ASSETS, V1_PROCESSOR_ASSETS, SemanticSpace,
    build_generation_spec, digest_processor_assets,
)
from persistent_local_index.indexer import index_inputs
from persistent_local_index.search import query_generation
from persistent_local_index.storage import (
    _V2_WRITE_PERMIT, PersistedSample, append_source_segment, connect_db, open_or_create_generation,
)
from persistent_local_index import cli as index_cli


REVISION = "a" * 40


def bundle(tmp_path):
    root = tmp_path / "model"
    root.mkdir()
    for name in V1_PROCESSOR_ASSETS:
        (root / name).write_bytes(name.encode())
    (root / "revision.txt").write_text(REVISION)
    weights = b"dummy-weights"
    (root / "model.safetensors").write_bytes(weights)
    return local_model.LocalModelSpec(
        root, hashlib.sha256(weights).hexdigest(), digest_processor_assets(root), REVISION
    )


def test_ms01_missing_weights_never_loads(tmp_path):
    spec = bundle(tmp_path)
    (spec.model_root / spec.weights_name).unlink()
    calls = []
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_NOT_FOUND"):
        local_model.open_local_model(spec, loader=lambda *_: calls.append(True))
    assert not calls


def test_ms02_same_size_restored_mtime_never_loads(tmp_path):
    spec = bundle(tmp_path)
    path = spec.model_root / spec.weights_name
    before = path.stat()
    path.write_bytes(b"x" * before.st_size)
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    calls = []
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        local_model.open_local_model(spec, loader=lambda *_: calls.append(True))
    assert not calls


def test_ms03_mutation_during_open_is_rejected(tmp_path):
    spec = bundle(tmp_path)
    def mutate(root, _device):
        (root / spec.weights_name).write_bytes(b"changed-by-loader")
        return object()
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH|MODEL_IDENTITY_CHANGED_DURING_OPEN"):
        local_model.open_local_model(spec, loader=mutate)


def test_ms04_processor_mutation_never_loads(tmp_path):
    spec = bundle(tmp_path)
    (spec.model_root / V1_PROCESSOR_ASSETS[0]).write_bytes(b"altered")
    calls = []
    with pytest.raises(ValueError, match="MODEL_PROCESSOR_DIGEST_MISMATCH"):
        local_model.open_local_model(spec, loader=lambda *_: calls.append(True))
    assert not calls


def test_ms05_cli_index_passes_lazy_factory(monkeypatch, tmp_path):
    calls = []
    args = SimpleNamespace(input=str(tmp_path), device="cpu", fake_embedder=False,
                           model_identity="test", model_revision=REVISION,
                           model_root=str(tmp_path), weights_sha256="b" * 64,
                           index_root=str(tmp_path / "index"))
    monkeypatch.setattr(index_cli, "_build_space", lambda _: object())
    monkeypatch.setattr(index_cli, "_is_siglip2", lambda *_: False)
    monkeypatch.setattr(index_cli, "build_generation_spec", lambda *_a, **_k: object())
    monkeypatch.setattr(index_cli, "_build_image_embedder", lambda *_: calls.append(True))
    def skip(_input, _root, _spec, embedder, **_kwargs):
        assert callable(embedder)
        import inspect
        assert not inspect.signature(embedder).parameters
        return SimpleNamespace(failed=0, generation_id="test", indexed=0, skipped=1, reused=0, results=())
    monkeypatch.setattr(index_cli, "index_inputs", skip)
    assert index_cli._cmd_index(args) == 0
    assert not calls


def test_ms06_open_checks_bytes_before_and_after_loader(monkeypatch, tmp_path):
    spec = bundle(tmp_path)
    calls = []
    original = local_model._sha256
    def count(path):
        calls.append(path.name)
        return original(path)
    monkeypatch.setattr(local_model, "_sha256", count)
    local_model.open_local_model(spec, loader=lambda *_: object())
    assert calls == [spec.weights_name, spec.weights_name]


def test_ms07_missing_processor_never_loads(tmp_path):
    spec = bundle(tmp_path)
    (spec.model_root / V1_PROCESSOR_ASSETS[0]).unlink()
    calls = []
    with pytest.raises(ValueError, match="MODEL_PROCESSOR_ASSET_MISSING"):
        local_model.open_local_model(spec, loader=lambda *_: calls.append(True))
    assert not calls

# Synthetic persisted generation for real skip/reuse paths.
_REV_40 = REVISION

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
                (str(video_path), source_sha, video_path.stat().st_size, video_path.stat().st_mtime_ns, "2026-01-01T00:00:00+00:00"),
            )
    finally:
        conn.close()
    return generation, source_sha


def test_index_inputs_lazy_factory_skips_unchanged_and_validates_duplicate_write(tmp_path: Path):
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
        return lambda paths: pytest.fail("duplicate must not embed frames")

    # 100% SKIPPED_UNCHANGED -> 0 model loads
    summary_skip = index_inputs(video, index_root, spec, lazy_factory)
    assert summary_skip.skipped == 1
    assert summary_skip.indexed == 0
    assert factory_calls == 0

    # A new location changes the database and requires factory validation.
    dup = video.parent / "clip_copy.mp4"
    shutil.copy2(video, dup)
    summary_dup = index_inputs(dup, index_root, spec, lazy_factory)
    assert summary_dup.reused == 1
    assert summary_dup.indexed == 0
    assert factory_calls == 1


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

def test_cli_rejects_mutation_after_model_space_validation(monkeypatch, tmp_path):
    from vip_fvs import cli
    spec = bundle(tmp_path)
    args = SimpleNamespace(model_root=str(spec.model_root), model_identity="google/siglip-base-patch16-224",
                           model_revision=REVISION, weights_sha256=spec.weights_sha256, device="cpu")
    verified = cli._validate_real_model_space(args)
    path = spec.model_root / spec.weights_name
    original = path.stat()
    path.write_bytes(b"x" * original.st_size)
    os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
    calls = []
    monkeypatch.setattr("persistent_local_index.embedding.load_session", lambda *_a, **_k: calls.append(True))
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        cli._real_runtime(args, verified_model=verified)
    assert not calls


def test_lazy_encoder_failure_is_preserved():
    from persistent_local_index.search import _resolve_verified_encoder
    def refused():
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        _resolve_verified_encoder(refused)


def test_v2_untrusted_factory_cannot_create_generation(tmp_path):
    space = SemanticSpace(
        model_identity="google/siglip2-base-patch16-224",
        frozen_revision=REVISION,
        weights_sha256="a" * 64,
        processor_digest="b" * 64,
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"synthetic")
    root = tmp_path / "index"
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        index_inputs(video, root, spec, lambda: object(), execution_authorization_ref="test-ref")
    assert not root.exists()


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


def test_index_inputs_lazy_factory_v2_skips_load_when_unchanged_and_loads_once_on_reused_duplicate(
    monkeypatch, tmp_path: Path
):
    from persistent_local_index import generation_provenance

    root, w_digest, p_digest = _make_siglip2_bundle(tmp_path / "siglip2-v2")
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
        device_backend=profile.device_backend,
        precision_policy_id=profile.precision_policy_id,
        precision_policy_version=profile.precision_policy_version,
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

    # Exercise the real artifact hash without mocking the attestation.
    original_database = hashlib.sha256(generation.database.read_bytes()).hexdigest()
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
    assert hashlib.sha256(generation.database.read_bytes()).hexdigest() == original_database

    # Schema-v2 REUSED_DUPLICATE adds a new location path -> artifact_set changes ->
    # finalize_generation_receipt materializes session exactly once.
    dup = video.parent / "clip_dup.mp4"
    shutil.copy2(video, dup)
    copied_db = index_root_dup / generation.database.relative_to(index_root)
    before_refusal = hashlib.sha256(copied_db.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        index_inputs(
            dup, index_root_dup, spec, lambda: object(),
            base_attestation_sha256=attestation_sha,
            execution_authorization_ref="auth-ref-refused",
        )
    assert hashlib.sha256(copied_db.read_bytes()).hexdigest() == before_refusal
    generation_provenance.verify_generation_attestation(
        __import__("persistent_local_index.storage", fromlist=["generation_paths"]).generation_paths(
            copied_db.parent
        ), attestation_sha
    )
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


def test_empty_generation_query_never_materializes_encoder(tmp_path):
    space = SemanticSpace(
        model_identity="synthetic", frozen_revision=REVISION, weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic", embedding_dim=EMBEDDING_DIM,
        dtype="float32", normalization="l2",
    )
    spec = build_generation_spec(space)
    root = tmp_path / "index"
    open_or_create_generation(root, spec)
    def forbidden():
        raise AssertionError("empty generation must not load a model")
    assert query_generation(root, spec, ["query"], forbidden, top_k=1) == {"query": ()}


def test_query_loader_rejects_processor_change_after_space_build(monkeypatch, tmp_path):
    spec = bundle(tmp_path)
    args = SimpleNamespace(model_root=str(spec.model_root), model_identity="google/siglip-base-patch16-224",
                           model_revision=REVISION, weights_sha256=spec.weights_sha256,
                           fake_embedder=False, device="cpu")
    space = index_cli._build_space(args)
    (spec.model_root / V1_PROCESSOR_ASSETS[0]).write_bytes(b"changed after space build")
    calls = []
    monkeypatch.setattr(index_cli, "load_session", lambda *_a, **_k: calls.append(True))
    with pytest.raises(ValueError, match="MODEL_SPACE_BINDING_MISMATCH"):
        index_cli._build_text_embedder(spec.model_root, spec.weights_sha256, "cpu", REVISION, space)
    assert not calls


def test_query_loader_rejects_mismatched_authentic_profile(monkeypatch, tmp_path):
    from dataclasses import replace

    root, weights_digest, _ = _make_siglip2_bundle(tmp_path / REVISION)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)
    profile = siglip2_native.build_authentic_siglip2_base_profile(root, device_backend="pytorch-cpu")
    args = SimpleNamespace(model_root=str(root), model_identity=profile.model_id,
                           model_revision=REVISION, weights_sha256=weights_digest,
                           fake_embedder=False, device="cpu")
    space = index_cli._build_space(args)
    session = siglip2_native.AuthenticSiglip2Session(
        profile=replace(profile, processor_digest="0" * 64),
        runtime_identity="synthetic-profile-mismatch",
        model=object(), processor=object(), device="cpu", model_root=root,
        dimension=EMBEDDING_DIM,
        _loader_capability=siglip2_native._AUTHENTIC_SESSION_CAPABILITY,
    )
    calls = []

    def fake_open(spec, *, loader):
        calls.append(spec)
        return SimpleNamespace(runtime=session)

    monkeypatch.setattr(index_cli, "open_local_model", fake_open)
    with pytest.raises(ValueError, match="MODEL_SPACE_BINDING_MISMATCH"):
        index_cli._build_text_embedder(root, weights_digest, "cpu", REVISION, space)
    assert len(calls) == 1


def test_lazy_refusal_does_not_create_or_modify_generation(tmp_path):
    space = SemanticSpace(
        model_identity="synthetic", frozen_revision=REVISION, weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic", embedding_dim=EMBEDDING_DIM,
        dtype="float32", normalization="l2",
    )
    spec = build_generation_spec(space)
    first = tmp_path / "first.mp4"
    first.write_bytes(b"first")
    root = tmp_path / "index"

    def refuse():
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        index_inputs(first, root, spec, refuse)
    assert not root.exists()
    generation, _ = _seed_complete_source(root, spec, first)
    before = generation.database.read_bytes()
    second = tmp_path / "second.mp4"
    second.write_bytes(b"second")
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        index_inputs(second, root, spec, refuse)
    assert generation.database.read_bytes() == before


def test_optional_and_variadic_query_encoders_are_not_factories():
    from persistent_local_index.search import _resolve_verified_encoder

    def optional(texts=None):
        return texts

    def variadic(*texts):
        return texts

    assert _resolve_verified_encoder(optional) is optional
    assert _resolve_verified_encoder(variadic) is variadic


def test_lazy_factory_keeps_source_errors_per_source(monkeypatch, tmp_path):
    from persistent_local_index import indexer

    space = SemanticSpace(
        model_identity="synthetic", frozen_revision=REVISION, weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic", embedding_dim=EMBEDDING_DIM,
        dtype="float32", normalization="l2",
    )
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"invalid synthetic media")
    def bad_probe(_snapshot):
        raise ValueError("SYNTHETIC_MEDIA_ERROR")
    monkeypatch.setattr(indexer, "probe_stream", bad_probe)
    summary = index_inputs(video, tmp_path / "index", build_generation_spec(space),
                           lambda: lambda paths: pytest.fail("unexpected embedding"))
    assert summary.failed == 1
    assert "SYNTHETIC_MEDIA_ERROR" in summary.results[0].error


@pytest.mark.parametrize("remove", [False, True])
def test_lazy_noop_rejects_short_or_missing_vectors(tmp_path, remove):
    space = SemanticSpace(
        model_identity="synthetic", frozen_revision=REVISION, weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic", embedding_dim=EMBEDDING_DIM,
        dtype="float32", normalization="l2",
    )
    spec = build_generation_spec(space)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"synthetic")
    root = tmp_path / "index"
    generation, _ = _seed_complete_source(root, spec, video)
    if remove:
        generation.vectors.unlink()
    else:
        generation.vectors.write_bytes(b"short")
    with pytest.raises(ValueError, match="VECTOR_FILE_SHORTER_THAN_COMMITTED"):
        index_inputs(video, root, spec, lambda: pytest.fail("must not open a model"))


def test_lazy_noop_does_not_create_sqlite_sidecars(tmp_path):
    space = SemanticSpace(
        model_identity="synthetic", frozen_revision=REVISION, weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic", embedding_dim=EMBEDDING_DIM,
        dtype="float32", normalization="l2",
    )
    spec = build_generation_spec(space)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"synthetic")
    root = tmp_path / "index"
    generation, _ = _seed_complete_source(root, spec, video)
    assert index_inputs(video, root, spec, lambda: pytest.fail("unexpected load")).skipped == 1
    assert not Path(str(generation.database) + "-wal").exists()
    assert not Path(str(generation.database) + "-shm").exists()


@pytest.mark.parametrize("artifact", ["wal", "shm", "excess_vector"])
def test_lazy_noop_defers_recovery_when_artifacts_are_ambiguous(tmp_path, artifact):
    from persistent_local_index.indexer import _unchanged_inputs

    space = SemanticSpace(
        model_identity="synthetic", frozen_revision=REVISION, weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="synthetic", embedding_dim=EMBEDDING_DIM,
        dtype="float32", normalization="l2",
    )
    spec = build_generation_spec(space)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"synthetic")
    root = tmp_path / "index"
    generation, _ = _seed_complete_source(root, spec, video)
    if artifact == "excess_vector":
        with generation.vectors.open("ab") as stream:
            stream.write(b"tail")
    else:
        Path(str(generation.database) + "-" + artifact).write_bytes(b"unobserved")
    assert _unchanged_inputs(video, root, spec, None) is None
