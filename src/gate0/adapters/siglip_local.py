"""Local, offline, CPU-only SigLIP adapter for the Stage-A feasibility run.

The adapter intentionally targets the frozen Transformers 5.17 API.  In that
API the feature methods return ``BaseModelOutputWithPooling``; only its
``pooler_output`` member is part of the embedding seam.
"""
from __future__ import annotations

import hashlib
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gate0.adapters.embedding import EmbeddingAdapter, EmbeddingResult


_V1_PROCESSOR_ASSETS: tuple[str, ...] = (
    "config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "spiece.model",
    "tokenizer.json",
    "tokenizer_config.json",
)
_TOKENIZER_MODEL_PROCESSOR_ASSETS: tuple[str, ...] = (
    "config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer.model",
    "tokenizer_config.json",
)
_DEFAULT_TEXT_MAX_LENGTH = 64


def _digest_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _select_processor_assets(model_root: Path) -> tuple[str, ...]:
    if (model_root / "tokenizer.model").is_file() and not (model_root / "spiece.model").is_file():
        return _TOKENIZER_MODEL_PROCESSOR_ASSETS
    return _V1_PROCESSOR_ASSETS


def _digest_processor_assets(model_root: Path) -> str:
    hasher = hashlib.sha256()
    for name in sorted(_select_processor_assets(model_root)):
        asset = model_root / name
        if not asset.is_file():
            raise ValueError(f"PROCESSOR_ASSET_MISSING:{name}")
        hasher.update(name.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(_digest_file(asset).encode("ascii"))
        hasher.update(b"\n")
    return hasher.hexdigest()


def _digest_preprocessing_config(model_root: Path) -> str:
    asset = model_root / "preprocessor_config.json"
    if not asset.is_file():
        raise ValueError("PROCESSOR_ASSET_MISSING:preprocessor_config.json")
    return _digest_file(asset)


def _resolve_model_dimension(model: Any) -> int:
    config = getattr(model, "config", None)
    if config is None:
        raise ValueError("MODEL_DIMENSION_UNRESOLVED")
    candidates = (
        getattr(config, "projection_dim", None),
        getattr(getattr(config, "text_config", None), "hidden_size", None),
        getattr(getattr(config, "vision_config", None), "hidden_size", None),
    )
    for candidate in candidates:
        if candidate is None:
            continue
        if isinstance(candidate, int) and not isinstance(candidate, bool) and candidate > 0:
            return candidate
        raise ValueError("MODEL_DIMENSION_UNRESOLVED")
    raise ValueError("MODEL_DIMENSION_UNRESOLVED")


def _resolve_text_max_length(model: Any) -> int:
    config = getattr(model, "config", None)
    text_config = getattr(config, "text_config", None)
    max_length = getattr(text_config, "max_position_embeddings", None)
    if isinstance(max_length, int) and not isinstance(max_length, bool) and max_length > 0:
        return max_length
    return _DEFAULT_TEXT_MAX_LENGTH


@dataclass(frozen=True)
class SiglipAssetIdentity:
    model_root: str
    revision: str
    weights_sha256: str
    processor_digest: str
    preprocessing_digest: str
    dimension: int


class LocalSiglipEmbeddingAdapter(EmbeddingAdapter):
    """Run frozen SigLIP feature extraction using an explicitly local model."""

    def __init__(self, model: Any, processor: Any, *, device: str = "cpu", asset_identity: SiglipAssetIdentity | None = None):
        if device != "cpu":
            raise ValueError("CPU_ONLY")
        self.model = model
        self.processor = processor
        self.device = device
        self.asset_identity = asset_identity

    @classmethod
    def load_cpu(cls, model_root: Path, *, expected_weights_sha256: str, revision: str = "") -> "LocalSiglipEmbeddingAdapter":
        root = Path(model_root)
        if not root.is_absolute():
            raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
        if not root.is_dir():
            raise ValueError("MODEL_ROOT_NOT_FOUND")
        weights = root / "model.safetensors"
        if not weights.is_file():
            raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
        digest = _digest_file(weights)
        if digest != expected_weights_sha256:
            raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
        processor_digest = _digest_processor_assets(root)
        preprocessing_digest = _digest_preprocessing_config(root)

        # Offline flags are an explicit loading invariant, not a fallback.
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        try:
            from transformers import SiglipModel, SiglipProcessor
        except ImportError as exc:  # pragma: no cover - exercised by environment
            raise RuntimeError("TRANSFORMERS_REQUIRED") from exc
        model = SiglipModel.from_pretrained(
            str(root), local_files_only=True, trust_remote_code=False, use_safetensors=True
        )
        processor = SiglipProcessor.from_pretrained(
            str(root), local_files_only=True, trust_remote_code=False
        )
        model = model.to("cpu")
        model.eval()
        dimension = _resolve_model_dimension(model)
        return cls(
            model,
            processor,
            device="cpu",
            asset_identity=SiglipAssetIdentity(
                str(root),
                revision,
                digest,
                processor_digest,
                preprocessing_digest,
                dimension,
            ),
        )

    @staticmethod
    def _failure(reason: str) -> EmbeddingResult:
        return EmbeddingResult(None, "FAILED", reason)

    def _result_from_output(self, output: Any) -> EmbeddingResult:
        pooled = getattr(output, "pooler_output", None)
        if pooled is None:
            return self._failure("MISSING_POOLER_OUTPUT")
        device = getattr(getattr(pooled, "device", None), "type", "cpu")
        if device != "cpu":
            return self._failure("NON_CPU_POOLER_OUTPUT")
        # Do not accept the complete model-output object, lists, or scalars.
        if not (hasattr(pooled, "detach") and hasattr(pooled, "tolist")):
            return self._failure("POOLER_OUTPUT_NOT_TENSOR")
        try:
            values = pooled.detach().to("cpu").reshape(-1).tolist()
            # Real torch tensors are flat after reshape; this recursive
            # normalization also keeps the seam deterministic for lightweight
            # tensor fakes used by unit tests.
            while isinstance(values, (list, tuple)) and values and isinstance(values[0], (list, tuple)):
                values = [item for row in values for item in row]
            vector = tuple(float(value) for value in values)
        except (AttributeError, TypeError, ValueError, RuntimeError):
            return self._failure("POOLER_OUTPUT_NOT_NUMERIC")
        if not vector or any(not math.isfinite(value) for value in vector):
            return self._failure("NON_FINITE_POOLER_OUTPUT")
        if all(value == 0.0 for value in vector):
            return self._failure("ZERO_POOLER_OUTPUT")
        return EmbeddingResult(vector)

    def embed(self, kind: str, value: Any) -> EmbeddingResult:
        if kind not in ("text", "pixels"):
            return self._failure("UNSUPPORTED_KIND")
        if kind == "text" and not isinstance(value, str):
            return self._failure("INVALID_TEXT_INPUT")
        if kind == "pixels" and not isinstance(value, (bytes, bytearray, memoryview)):
            return self._failure("INVALID_PIXELS_INPUT")
        try:
            if kind == "text":
                max_length = _resolve_text_max_length(self.model)
                inputs = self.processor(
                    text=value,
                    padding="max_length",
                    max_length=max_length,
                    truncation=True,
                    return_tensors="pt",
                )
                with self._inference_mode():
                    output = self.model.get_text_features(**dict(inputs))
            else:
                from PIL import Image
                from io import BytesIO

                image = Image.open(BytesIO(bytes(value))).convert("RGB")
                inputs = self.processor(images=image, return_tensors="pt")
                with self._inference_mode():
                    output = self.model.get_image_features(**dict(inputs))
            return self._result_from_output(output)
        except Exception as exc:
            if isinstance(exc, (ValueError, TypeError)) and str(exc) in {"CPU_ONLY"}:
                raise
            return self._failure(f"FEATURE_EXTRACTION_FAILED:{type(exc).__name__}")

    @staticmethod
    def _inference_mode():
        try:
            import torch
            return torch.inference_mode()
        except ImportError:
            from contextlib import nullcontext
            return nullcontext()
