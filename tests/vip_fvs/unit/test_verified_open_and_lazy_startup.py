"""Cohesive unit tests for verified-open token enforcement and lazy query startup."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import (
    generation_provenance,
    local_model,
    model_space,
    siglip2_native,
)
from persistent_local_index.embedding import DeferredEncoder
from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    TEXT_PREPROCESSING_CONTRACT,
    SemanticSpace,
    build_generation_spec,
)
from persistent_local_index.search import query_generation_with_locations
from persistent_local_index.siglip2_native import open_authentic_siglip2_session
from persistent_local_index.storage import _V2_WRITE_PERMIT, open_or_create_generation


def _make_generation_spec() -> model_space.GenerationSpec:
    space = SemanticSpace(
        model_identity="google/siglip-base-patch16-384",
        frozen_revision="0" * 40,
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=EMBEDDING_DIM,
        dtype=EMBEDDING_DTYPE,
        normalization="l2",
    )
    return build_generation_spec(space, schema_version=2, provenance_contract_version=1)


def _make_siglip2_bundle(model_dir: Path, weights: bytes) -> tuple[str, str]:
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "model.safetensors").write_bytes(weights)
    for name in model_space.SIGLIP2_BASE_PROCESSOR_ASSETS:
        (model_dir / name).write_bytes(f"asset:{name}".encode("utf-8"))
    weights_digest = hashlib.sha256(weights).hexdigest()
    proc_digest = model_space.digest_processor_assets(
        model_dir, asset_names=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS
    )
    return weights_digest, proc_digest


def _install_fake_torch_and_transformers(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_float32 = object()
    fake_torch = SimpleNamespace(
        float32=fake_float32,
        device=lambda dev: dev,
        backends=SimpleNamespace(
            mps=SimpleNamespace(is_built=lambda: False, is_available=lambda: False)
        ),
    )

    class _FakeModel:
        def to(self, _device):
            return self

        def eval(self):
            return self

        def parameters(self):
            return iter((SimpleNamespace(dtype=fake_float32),))

    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
            AutoModel=SimpleNamespace(from_pretrained=lambda *a, **k: _FakeModel()),
        ),
    )


def test_open_authentic_session_direct_call_hashes_weights_once_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    model_dir = tmp_path / "direct_model"
    weights_digest, _ = _make_siglip2_bundle(model_dir, b"authentic-direct-weights")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    weight_hash_calls: list[str] = []
    orig_digest_file = model_space.digest_file

    def _counting_digest(path: Path) -> str:
        if Path(path).name == "model.safetensors":
            weight_hash_calls.append(Path(path).name)
        return orig_digest_file(path)

    monkeypatch.setattr(model_space, "digest_file", _counting_digest)
    _install_fake_torch_and_transformers(monkeypatch)

    session = open_authentic_siglip2_session(model_root=model_dir.resolve(), device="cpu")
    assert session.authentic is True
    assert session.is_loader_issued is True
    assert weight_hash_calls == ["model.safetensors"]


def test_open_authentic_session_rejects_forged_verified_open_token(tmp_path: Path) -> None:
    model_dir = tmp_path / "forged_token_model"
    weights_digest, proc_digest = _make_siglip2_bundle(model_dir, b"weights")
    forged = local_model._VerifiedOpenContext(
        model_root=model_dir.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="1" * 40,
        device="cpu",
        weights_name="model.safetensors",
        processor_assets=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS,
        _capability=object(),
    )
    with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
        open_authentic_siglip2_session(
            model_root=model_dir.resolve(), device="cpu", _verified_open=forged
        )


def test_query_generation_with_locations_defers_embedder_on_empty_queries_and_empty_generation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    spec = _make_generation_spec()
    index_root = tmp_path / "index"
    open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()
    monkeypatch.setattr(
        generation_provenance, "verify_generation_attestation", lambda _paths, _digest: object()
    )

    factory_calls: list[bool] = []
    deferred = DeferredEncoder(
        lambda: factory_calls.append(True)
        or (lambda texts: np.ones((len(texts), EMBEDDING_DIM), dtype=np.float32))
    )

    with pytest.raises(ValueError, match="NO_QUERIES"):
        query_generation_with_locations(
            index_root, spec, [], deferred, top_k=1, expected_attestation_sha256="a" * 64
        )
    assert factory_calls == []

    empty_hits = query_generation_with_locations(
        index_root, spec, ["hello"], deferred, top_k=1, expected_attestation_sha256="a" * 64
    )
    assert empty_hits == {"hello": ()}
    assert factory_calls == []
