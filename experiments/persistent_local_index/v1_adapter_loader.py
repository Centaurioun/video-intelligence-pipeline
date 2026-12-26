"""Chunked SHA-256 V1 SigLIP adapter loader outside frozen ``src/gate0/``.

Streams ``model.safetensors`` in 1 MiB chunks before constructing
``LocalSiglipEmbeddingAdapter`` directly, keeping the hash-frozen Gate-0 tree
unmodified while preserving offline-only, fail-closed weight verification.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from typing import Any

from persistent_local_index.model_space import EMBEDDING_DIM

HASH_CHUNK_BYTES = 1 << 20


def digest_file_chunked(path: Path) -> str:
    """Compute SHA-256 hex digest of ``path`` in fixed 1 MiB chunks."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_BYTES), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _require_model_root(model_root: Path) -> Path:
    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    if not root.is_dir():
        raise ValueError("MODEL_ROOT_NOT_FOUND")
    return root


def _verify_weights_digest(root: Path, expected_weights_sha256: str) -> str:
    weights = root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    digest = digest_file_chunked(weights)
    if digest != expected_weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    return digest


def _import_gate0_siglip_types() -> tuple[Any, Any]:
    repository_root = Path(__file__).resolve().parents[2]
    source_root = str(repository_root / "src")
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter, SiglipAssetIdentity

    return LocalSiglipEmbeddingAdapter, SiglipAssetIdentity


def _import_transformers_siglip() -> tuple[Any, Any]:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        from transformers import SiglipModel, SiglipProcessor
    except ImportError as exc:  # pragma: no cover - exercised by environment
        raise RuntimeError("TRANSFORMERS_REQUIRED") from exc
    return SiglipModel, SiglipProcessor


def load_v1_adapter(
    model_root: Path,
    expected_weights_sha256: str,
    *,
    revision: str = "",
) -> Any:
    """Verify V1 weights in 1 MiB chunks and construct the CPU SigLIP adapter."""
    root = _require_model_root(model_root)
    digest = _verify_weights_digest(root, expected_weights_sha256)
    adapter_cls, identity_cls = _import_gate0_siglip_types()
    siglip_model_cls, siglip_processor_cls = _import_transformers_siglip()

    model = siglip_model_cls.from_pretrained(
        str(root), local_files_only=True, trust_remote_code=False, use_safetensors=True
    )
    processor = siglip_processor_cls.from_pretrained(
        str(root), local_files_only=True, trust_remote_code=False
    )
    model = model.to("cpu")
    model.eval()
    return adapter_cls(
        model,
        processor,
        device="cpu",
        asset_identity=identity_cls(
            str(root), revision, digest, "NOT_OBSERVED", "NOT_OBSERVED", EMBEDDING_DIM
        ),
    )
