"""Unit tests for vip_fvs.cli single-pass model verification and preflight ordering.

Covers:
- _validate_real_model_space_with_artifacts + _real_runtime hashes model.safetensors
  exactly 2 times total (1 pre-open + 1 post-open TOCTOU), not 5-6 times.
- _prepare_real rejects semantic_space_id authorization mismatch with 0 model loads.
- _handle_real_analyze_local rejects REPORT_OUTPUT_EXISTS with 0 model loads.
- _product_runtime returns a lazy CheckedLocalSemanticRuntime that performs 0 model
  loads until an embedder is actually invoked, and 2 weight hashes total once invoked.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import embedding, local_model, model_space, siglip2_native
from persistent_local_index.model_space import (
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    V1_PROCESSOR_ASSETS,
    digest_processor_assets,
)
from vip_fvs import cli
from vip_fvs.core_analysis import CoreAnalysisRefusal
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime


_REV_40 = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"


def _make_v1_model_dir(root: Path, *, weights: bytes = b"vip-v1-weights") -> tuple[Path, str]:
    root.mkdir(parents=True, exist_ok=True)
    for name in V1_PROCESSOR_ASSETS:
        (root / name).write_bytes(f"v1:{name}".encode("utf-8"))
    (root / "revision.txt").write_text(_REV_40, encoding="utf-8")
    (root / "model.safetensors").write_bytes(weights)
    return root.resolve(), hashlib.sha256(weights).hexdigest()


def _make_siglip2_model_dir(root: Path, *, weights: bytes = b"vip-siglip2-weights") -> tuple[Path, str]:
    root.mkdir(parents=True, exist_ok=True)
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (root / name).write_bytes(f"siglip2:{name}".encode("utf-8"))
    (root / "revision.txt").write_text(_REV_40, encoding="utf-8")
    (root / "model.safetensors").write_bytes(weights)
    return root.resolve(), hashlib.sha256(weights).hexdigest()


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


def _install_weight_hash_counter(monkeypatch) -> list[str]:
    calls: list[str] = []
    orig_local = local_model._sha256
    orig_embed = embedding._digest_file
    orig_ms = model_space.digest_file
    orig_read_bytes = Path.read_bytes

    def wrap(tag: str, fn):
        def _wrapped(path: Path) -> str:
            if Path(path).name == "model.safetensors":
                calls.append(tag)
            return fn(path)
        return _wrapped

    def guarded_read_bytes(self: Path) -> bytes:
        if self.name == "model.safetensors":
            raise AssertionError("unbuffered weights.read_bytes() must not be called")
        return orig_read_bytes(self)

    monkeypatch.setattr(local_model, "_sha256", wrap("local_model", orig_local))
    monkeypatch.setattr(embedding, "_digest_file", wrap("embedding", orig_embed))
    monkeypatch.setattr(model_space, "digest_file", wrap("model_space", orig_ms))
    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)
    return calls


@pytest.mark.parametrize("is_siglip2", [False, True])
def test_vip_fvs_real_runtime_hashes_weights_twice_total(monkeypatch, tmp_path: Path, is_siglip2: bool):
    _install_fake_torch_and_transformers(monkeypatch)
    if is_siglip2:
        root, w_digest = _make_siglip2_model_dir(tmp_path / "siglip2")
        monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", w_digest)
        model_id = "google/siglip2-base-patch16-224"
    else:
        root, w_digest = _make_v1_model_dir(tmp_path / "v1")
        model_id = "google/siglip-base-patch16-224"

    args = SimpleNamespace(
        model_root=str(root),
        model_identity=model_id,
        model_revision=_REV_40,
        weights_sha256=w_digest,
        device="cpu",
    )
    hash_calls = _install_weight_hash_counter(monkeypatch)

    verified = cli._validate_real_model_space_with_artifacts(args)
    assert hash_calls == ["local_model"]

    runtime = cli._real_runtime(args, verified_model=verified)
    assert isinstance(runtime, CheckedLocalSemanticRuntime)
    assert runtime.fake is False
    # Exactly 2 total: 1 pre-open + 1 post-open TOCTOU
    assert hash_calls == ["local_model", "local_model"]


def test_prepare_real_refuses_semantic_space_mismatch_with_zero_model_loads(
    monkeypatch, tmp_path: Path
):
    root, w_digest = _make_v1_model_dir(tmp_path / "model")
    source = tmp_path / "source.mp4"
    source.write_bytes(b"real-prepare-source")
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    index_root = tmp_path / "index"
    output_root = tmp_path / "out"
    query = "target phrase"

    owner = SimpleNamespace(
        authorization_id="owner-space-mismatch",
        source_path=source.resolve(),
        source_sha256=source_sha,
        source_revision_id="rev-01",
        purpose="REAL_SOURCE_PREPARATION",
        model_root=root,
        model_identity="google/siglip-base-patch16-224",
        model_revision=_REV_40,
        weights_sha256=w_digest,
        runtime_root=(tmp_path / "runtime").resolve(),
        index_root=index_root.resolve(),
        index_digest=hashlib.sha256(json.dumps(str(index_root.resolve()), separators=(",", ":")).encode()).hexdigest(),
        output_root=output_root.resolve(),
        allowed_stages=("decode", "embed", "index", "probe", "retrieve", "refine"),
        query_digest=hashlib.sha256(json.dumps(query, separators=(",", ":")).encode()).hexdigest(),
        semantic_space_id="wrong-space-id",
        local_only=True,
        expires_at="2099-01-01T00:00:00+00:00",
        revoked=False,
        selected_stream_index=0,
        policy_digest="b" * 64,
        scope_digest="c" * 64,
        record_digest="d" * 64,
    )
    args = SimpleNamespace(
        source=str(source),
        query=query,
        index_root=str(index_root),
        output_root=str(output_root),
        run_dir=str(tmp_path / "run"),
        source_revision_id="rev-01",
        attempt_id="attempt-01",
        pilot_authorization=str(tmp_path / "owner.json"),
        model_root=str(root),
        model_identity="google/siglip-base-patch16-224",
        model_revision=_REV_40,
        weights_sha256=w_digest,
        selected_stream_index=0,
        probe_executable="/usr/bin/ffprobe",
        device="cpu",
        source_snapshot_root=str(tmp_path / "snapshots"),
        max_source_bytes=1024,
        max_store_bytes=8192,
    )
    monkeypatch.setattr("vip_fvs.pilot_authorization.load_pilot_authorization", lambda _p: owner)

    load_calls = 0

    def fail_if_loaded(*_a, **_k):
        nonlocal load_calls
        load_calls += 1
        raise AssertionError("load_session must not be called when semantic_space_id mismatches")

    monkeypatch.setattr(embedding, "load_session", fail_if_loaded)

    with pytest.raises(SystemExit, match="PREPARE_RUNTIME_SEMANTIC_SPACE_INVALID"):
        cli._prepare_real(args)

    assert load_calls == 0


def test_handle_real_analyze_local_refuses_report_output_exists_with_zero_model_loads(
    monkeypatch, tmp_path: Path
):
    root, w_digest = _make_v1_model_dir(tmp_path / "model")
    source = tmp_path / "source.mp4"
    source.write_bytes(b"real-analyze-source")
    output_root = tmp_path / "out"
    output_root.mkdir()
    report_path = output_root / "report.json"
    report_path.write_text("{}", encoding="utf-8")

    args = SimpleNamespace(
        source=str(source),
        query="find person",
        index_root=str(tmp_path / "index"),
        output_root=str(output_root),
        report_path=str(report_path),
        attempt_id="attempt-01",
        source_revision_id="rev-01",
        authorization=str(tmp_path / "auth.json"),
        model_root=str(root),
        model_identity="google/siglip-base-patch16-224",
        model_revision=_REV_40,
        weights_sha256=w_digest,
        source_snapshot_root=str(tmp_path / "snapshots"),
        max_source_bytes=1024,
        max_store_bytes=8192,
        selected_stream_index=0,
        top_k=5,
        device="cpu",
        real_mode=True,
        fake_embedder=False,
        provenance=None,
    )
    load_calls = 0
    monkeypatch.setattr(
        embedding,
        "load_session",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("model must not load")),
    )
    hash_calls = _install_weight_hash_counter(monkeypatch)

    with pytest.raises(CoreAnalysisRefusal, match="REPORT_OUTPUT_EXISTS"):
        cli._handle_real_analyze_local(args)

    assert load_calls == 0
    assert hash_calls == []


def test_product_runtime_is_lazy_and_hashes_twice_once_materialized(monkeypatch, tmp_path: Path):
    _install_fake_torch_and_transformers(monkeypatch)
    root, w_digest = _make_v1_model_dir(tmp_path / "v1-product")

    args = SimpleNamespace(
        fake_embedder=False,
        model_profile_json=None,
        pilot_authorization=None,
        output_root=None,
        model_root=str(root),
        model_identity="google/siglip-base-patch16-224",
        model_revision=_REV_40,
        weights_sha256=w_digest,
        device="cpu",
    )
    hash_calls = _install_weight_hash_counter(monkeypatch)

    load_calls = 0
    orig_load_session = embedding.load_session

    def spied_load_session(*a, **k):
        nonlocal load_calls
        load_calls += 1
        return orig_load_session(*a, **k)

    monkeypatch.setattr(embedding, "load_session", spied_load_session)
    monkeypatch.setattr(
        embedding,
        "embed_texts",
        lambda _session, texts: np.ones((len(texts), 768), dtype=np.float32),
    )

    runtime, auth = cli._product_runtime(args, index_operation=False)
    assert auth is None
    assert isinstance(runtime, CheckedLocalSemanticRuntime)
    assert runtime.fake is False
    # Preflight hashed once, zero model loads yet
    assert load_calls == 0
    assert hash_calls == ["local_model"]

    # First embed call materializes runtime once and runs post-open TOCTOU recheck (total = 2 hashes)
    out1 = runtime.text_embedder(["hello"])
    out2 = runtime.text_embedder(["world"])
    assert out1.shape == (1, 768)
    assert out2.shape == (1, 768)
    assert load_calls == 1
    assert hash_calls == ["local_model", "local_model"]
