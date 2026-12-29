"""Shared synthetic EG2 artifact fixture helpers for unit tests."""
from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

_DEFAULT_SYNTHETIC_ARTIFACTS: dict[str, bytes] = {
    "config.json": b'{"architectures":["EmbeddingGemma2"]}',
    "model.safetensors": b"synthetic-eg2-weights-fixture",
    "modules.json": b"[]",
    "preprocessor_config.json": b"{}",
    "processor_config.json": b'{"processor_class":"EmbeddingGemma2Processor"}',
    "tokenizer.model": b"synthetic-tokenizer-model",
    "tokenizer_config.json": b"{}",
    "1_Pooling/config.json": b"{}",
    "2_Normalize/config.json": b"{}",
}


def _write_missing_artifacts(model_root: Path, artifacts: dict[str, bytes]) -> None:
    for rel_path, content in artifacts.items():
        target = model_root / rel_path
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)


def _pinned_digest_for(rel_path: str, weights_sha: str, processor_sha: str) -> str | None:
    if rel_path == "model.safetensors":
        return weights_sha
    if rel_path == "processor_config.json":
        return processor_sha
    return None


def populate_synthetic_eg2_artifacts(
    model_root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[str, str, str, str]:
    """Ensure all 12 required EG2 artifacts exist and pin synthetic digests."""
    from persistent_local_index.model_space import canonical_json

    from vip_fvs import eg2_model_loader
    from vip_fvs._eg2_artifact_io import compute_direct_modality_tokenizer_digest

    _write_missing_artifacts(model_root, _DEFAULT_SYNTHETIC_ARTIFACTS)
    weights_sha = hashlib.sha256((model_root / "model.safetensors").read_bytes()).hexdigest()
    processor_sha = hashlib.sha256((model_root / "processor_config.json").read_bytes()).hexdigest()
    patched = tuple(
        (rel, _pinned_digest_for(rel, weights_sha, processor_sha))
        for rel, _expected in eg2_model_loader.EG2_REQUIRED_ARTIFACTS
    )
    monkeypatch.setattr(eg2_model_loader, "EG2_REQUIRED_ARTIFACTS", patched)
    inventory = eg2_model_loader.verify_eg2_artifact_inventory(model_root)
    inventory_sha = hashlib.sha256(canonical_json(inventory).encode("utf-8")).hexdigest()
    tokenizer_sha = compute_direct_modality_tokenizer_digest(
        model_root, eg2_model_loader._DIRECT_MODALITY_TOKENIZER_NAMES,
    )
    return weights_sha, processor_sha, inventory_sha, tokenizer_sha


def bind_synthetic_eg2_identity(
    model_root: Path,
    identity: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Any, Any]:
    """Populate synthetic EG2 artifacts and return ``(identity, profiles)`` bound to them."""
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles

    weights_sha, processor_sha, inventory_sha, tokenizer_sha = populate_synthetic_eg2_artifacts(
        model_root, monkeypatch,
    )
    bound_identity = replace(
        identity,
        weights_sha256=weights_sha,
        processor_digest=processor_sha,
        model_inventory_sha256=inventory_sha,
        tokenizer_inventory_sha256=tokenizer_sha,
    )
    return bound_identity, _build_direct_modality_eg2_profiles(bound_identity)
