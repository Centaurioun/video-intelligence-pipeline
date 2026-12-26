"""Unit tests for chunked SHA-256 weight verification in LocalSiglipEmbeddingAdapter."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from gate0.adapters.siglip_local import _HASH_CHUNK_BYTES, LocalSiglipEmbeddingAdapter


class _SpyBinaryReader:
    def __init__(self, wrapped: Any, read_sizes: list[int]) -> None:
        self._wrapped = wrapped
        self._read_sizes = read_sizes

    def read(self, size: int = -1) -> bytes:
        self._read_sizes.append(size)
        return self._wrapped.read(size)

    def __enter__(self) -> "_SpyBinaryReader":
        self._wrapped.__enter__()
        return self

    def __exit__(self, *exc_info: Any) -> Any:
        return self._wrapped.__exit__(*exc_info)


class _FakeModel:
    def __init__(self) -> None:
        self.device_calls: list[str] = []
        self.eval_called = False

    def to(self, device: str) -> "_FakeModel":
        self.device_calls.append(device)
        return self

    def eval(self) -> "_FakeModel":
        self.eval_called = True
        return self


def _fake_transformers_module(load_kwargs: list[dict[str, Any]]) -> ModuleType:
    module = ModuleType("transformers")

    class _FakeSiglipModel:
        @classmethod
        def from_pretrained(cls, path: str, **kwargs: Any) -> _FakeModel:
            load_kwargs.append({"kind": "model", "path": path, **kwargs})
            return _FakeModel()

    class _FakeSiglipProcessor:
        @classmethod
        def from_pretrained(cls, path: str, **kwargs: Any) -> object:
            load_kwargs.append({"kind": "processor", "path": path, **kwargs})
            return object()

    module.SiglipModel = _FakeSiglipModel  # type: ignore[attr-defined]
    module.SiglipProcessor = _FakeSiglipProcessor  # type: ignore[attr-defined]
    return module


def test_load_cpu_streams_weights_in_1mib_chunks_without_read_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    model_root = tmp_path / "siglip-v1"
    model_root.mkdir()
    weights = model_root / "model.safetensors"
    payload = (b"v1-weight-chunk-" * ((_HASH_CHUNK_BYTES // 16) * 2)) + b"tail-bytes"
    weights.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()

    original_read_bytes = Path.read_bytes
    original_open = Path.open
    read_sizes: list[int] = []

    def guarded_read_bytes(self: Path) -> bytes:
        if self == weights:
            pytest.fail("weights.read_bytes() must not be called")
        return original_read_bytes(self)

    def spy_open(self: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        handle = original_open(self, mode, *args, **kwargs)
        if self == weights and "b" in mode:
            return _SpyBinaryReader(handle, read_sizes)
        return handle

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)
    monkeypatch.setattr(Path, "open", spy_open)

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        LocalSiglipEmbeddingAdapter.load_cpu(model_root, expected_weights_sha256="0" * 64)

    assert len(read_sizes) >= 3
    assert all(size == _HASH_CHUNK_BYTES for size in read_sizes)

    read_sizes.clear()
    load_kwargs: list[dict[str, Any]] = []
    monkeypatch.setitem(sys.modules, "transformers", _fake_transformers_module(load_kwargs))

    adapter = LocalSiglipEmbeddingAdapter.load_cpu(
        model_root, expected_weights_sha256=expected_sha, revision="rev-v1",
    )
    assert adapter.device == "cpu"
    assert adapter.asset_identity is not None
    assert adapter.asset_identity.weights_sha256 == expected_sha
    assert adapter.asset_identity.revision == "rev-v1"
    assert os.environ["HF_HUB_OFFLINE"] == "1"
    assert os.environ["TRANSFORMERS_OFFLINE"] == "1"
    assert len(read_sizes) >= 3
    assert all(size == _HASH_CHUNK_BYTES for size in read_sizes)
    assert load_kwargs == [
        {
            "kind": "model",
            "path": str(model_root),
            "local_files_only": True,
            "trust_remote_code": False,
            "use_safetensors": True,
        },
        {
            "kind": "processor",
            "path": str(model_root),
            "local_files_only": True,
            "trust_remote_code": False,
        },
    ]
