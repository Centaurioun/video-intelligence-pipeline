"""Fail-closed boundary for an already-local semantic model.

This module is deliberately a loader *boundary*, not a model implementation.  It
validates the complete local identity before opening a runtime and validates it
again immediately after the open.  Tests can provide a loader stub; no
Transformers/Torch import or model acquisition is performed here.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

from .model_space import (
    PROCESSOR_ASSETS,
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    V1_PROCESSOR_ASSETS,
    build_processor_asset_digests,
    canonical_json,
    digest_image_preprocessing_assets,
    digest_processor_assets,
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REVISION = re.compile(r"^[0-9a-f]{40}$")
_SUPPORTED_DEVICES = frozenset({"cpu", "mps"})
_VERIFIED_ARTIFACTS_CAPABILITY = object()


@dataclass(frozen=True)
class LocalModelSpec:
    """The immutable identity required to open a local model."""

    model_root: Path
    weights_sha256: str
    processor_digest: str
    frozen_revision: str
    device: str = "cpu"
    offline_only: bool = True
    weights_name: str = "model.safetensors"
    processor_assets: tuple[str, ...] | None = None


@dataclass(frozen=True)
class VerifiedModelArtifacts:
    """Boundary-verified provenance receipt captured in one 1 MiB streaming pass."""

    model_root: Path
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    frozen_revision: str
    processor_assets: tuple[str, ...] | None = None
    processor_asset_digests: tuple[tuple[str, str], ...] | None = None
    _boundary_capability: object | None = field(default=None, repr=False, compare=False)

    @property
    def is_boundary_verified(self) -> bool:
        return self._boundary_capability is _VERIFIED_ARTIFACTS_CAPABILITY

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.weights_sha256, self.processor_digest, self.frozen_revision)


def is_boundary_verified_artifacts(
    receipt: object,
    *,
    spec: LocalModelSpec | None = None,
    model_root: Path | None = None,
    weights_sha256: str | None = None,
    processor_digest: str | None = None,
    frozen_revision: str | None = None,
) -> bool:
    """Return True only when ``receipt`` was issued by this boundary and matches expected bindings."""
    if (
        type(receipt) is not VerifiedModelArtifacts
        or receipt._boundary_capability is not _VERIFIED_ARTIFACTS_CAPABILITY
    ):
        return False
    if spec is not None:
        expected_root = Path(spec.model_root)
        if receipt.model_root != expected_root:
            return False
        if receipt.weights_sha256 != spec.weights_sha256:
            return False
        if receipt.processor_digest != spec.processor_digest:
            return False
        if receipt.frozen_revision != spec.frozen_revision:
            return False
        expected_assets = spec.processor_assets
        if expected_assets is not None and receipt.processor_assets != tuple(expected_assets):
            return False
    if model_root is not None:
        if receipt.model_root != Path(model_root).resolve(strict=False):
            return False
    if weights_sha256 is not None and receipt.weights_sha256 != weights_sha256:
        return False
    if processor_digest is not None and receipt.processor_digest != processor_digest:
        return False
    if frozen_revision is not None and receipt.frozen_revision != frozen_revision:
        return False
    return True


@dataclass(frozen=True)
class LocalModelHandle:
    """Opened runtime plus the identity that was checked around the open."""

    runtime: Any
    spec: LocalModelSpec
    identity: tuple[str, str, str]
    artifacts: VerifiedModelArtifacts | None = None

    # Compatibility-facing identity fields.  Keeping these as properties means
    # callers can use the small ``load_local_model`` contract without losing
    # the richer immutable ``LocalModelSpec`` used by ``open_local_model``.
    @property
    def model_root(self) -> Path:
        return self.spec.model_root

    @property
    def frozen_revision(self) -> str:
        return self.spec.frozen_revision

    @property
    def weights_sha256(self) -> str:
        return self.spec.weights_sha256

    @property
    def processor_digest(self) -> str:
        return self.spec.processor_digest


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _revision_on_disk(root: Path) -> str | None:
    """Read a revision from the small, local manifest forms used by fixtures."""
    for name in ("revision.txt", "revision", "model_revision"):
        candidate = root / name
        if candidate.is_file():
            value = candidate.read_text(encoding="utf-8").strip()
            if value:
                return value
    manifest = root / "manifest.json"
    if manifest.is_file():
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError("MODEL_MANIFEST_INVALID") from exc
        if isinstance(payload, Mapping):
            for key in ("revision", "frozen_revision", "commit", "model_revision"):
                value = payload.get(key)
                if isinstance(value, str) and value:
                    return value
    return None


def _validate_hex(value: str, field: str) -> None:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ValueError(f"{field}_MUST_BE_LOWERCASE_SHA256")


def _processor_digests_for_spec(
    root: Path, processor_assets: tuple[str, ...] | None
) -> tuple[str, str, tuple[tuple[str, str], ...]]:
    """Compute processor_digest, image_preprocessing_digest, and asset digests in one pass."""
    target_assets = V1_PROCESSOR_ASSETS if processor_assets is None else tuple(processor_assets)
    try:
        asset_digests = build_processor_asset_digests(root, target_assets)
    except ValueError as exc:
        raise ValueError(
            str(exc).replace("PROCESSOR_ASSET_MISSING", "MODEL_PROCESSOR_ASSET_MISSING", 1)
        ) from exc

    if processor_assets is None or tuple(processor_assets) == V1_PROCESSOR_ASSETS:
        hasher = hashlib.sha256()
        for name, file_digest in asset_digests:
            hasher.update(name.encode("utf-8"))
            hasher.update(b"\0")
            hasher.update(file_digest.encode("ascii"))
            hasher.update(b"\n")
        observed_processor = hasher.hexdigest()
    else:
        items = [{"name": name, "sha256": file_digest} for name, file_digest in asset_digests]
        payload = canonical_json({"identity_mapping": "vip-processor-assets-v1", "assets": items})
        observed_processor = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    digest_map = dict(asset_digests)
    image_preprocessing_digest = digest_map.get("preprocessor_config.json")
    if image_preprocessing_digest is None:
        try:
            image_preprocessing_digest = digest_image_preprocessing_assets(root)
        except ValueError as exc:
            raise ValueError(
                str(exc).replace("PROCESSOR_ASSET_MISSING", "MODEL_PROCESSOR_ASSET_MISSING", 1)
            ) from exc
    return observed_processor, image_preprocessing_digest, asset_digests


def _validate_spec_scalars(spec: LocalModelSpec) -> Path:
    root = Path(spec.model_root)
    if not root.is_absolute():
        raise ValueError("MODEL_ROOT_MUST_BE_ABSOLUTE")
    if root != root.resolve(strict=False):
        raise ValueError("MODEL_ROOT_MUST_BE_CANONICAL")
    if not root.is_dir():
        raise ValueError("MODEL_ROOT_NOT_FOUND")
    if spec.device not in _SUPPORTED_DEVICES:
        raise ValueError(f"UNSUPPORTED_DEVICE:{spec.device!r}")
    if spec.offline_only is not True:
        raise ValueError("MODEL_MUST_BE_OFFLINE_ONLY")
    _validate_hex(spec.weights_sha256, "WEIGHTS_DIGEST")
    _validate_hex(spec.processor_digest, "PROCESSOR_DIGEST")
    if not isinstance(spec.frozen_revision, str) or not _REVISION.fullmatch(spec.frozen_revision):
        raise ValueError("MODEL_REVISION_MUST_BE_40_HEX")
    if not isinstance(spec.weights_name, str) or Path(spec.weights_name).name != spec.weights_name:
        raise ValueError("WEIGHTS_NAME_MUST_BE_BASENAME")
    return root


def validate_local_model_artifacts(spec: LocalModelSpec) -> VerifiedModelArtifacts:
    """Validate root, weights, processor assets, and revision in one streaming pass."""
    root = _validate_spec_scalars(spec)
    weights = root / spec.weights_name
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    observed_weights = _sha256(weights)
    if observed_weights != spec.weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    observed_processor, image_preprocessing_digest, asset_digests = _processor_digests_for_spec(
        root, spec.processor_assets
    )
    if observed_processor != spec.processor_digest:
        raise ValueError("MODEL_PROCESSOR_DIGEST_MISMATCH")
    observed_revision = _revision_on_disk(root)
    # Some approved immutable acquisition roots carry the revision in their
    # canonical directory name rather than a mutable sidecar file.  Accept
    # that form only when it exactly equals the explicit frozen revision;
    # arbitrary roots without revision metadata remain fail-closed.
    if observed_revision is None and root.name == spec.frozen_revision:
        observed_revision = spec.frozen_revision
    if observed_revision is None:
        raise ValueError("MODEL_REVISION_NOT_FOUND")
    if observed_revision != spec.frozen_revision:
        raise ValueError("MODEL_REVISION_MISMATCH")
    return VerifiedModelArtifacts(
        model_root=root,
        weights_sha256=observed_weights,
        processor_digest=observed_processor,
        image_preprocessing_digest=image_preprocessing_digest,
        frozen_revision=observed_revision,
        processor_assets=tuple(spec.processor_assets) if spec.processor_assets is not None else None,
        processor_asset_digests=asset_digests,
        _boundary_capability=_VERIFIED_ARTIFACTS_CAPABILITY,
    )


def validate_local_model(spec: LocalModelSpec) -> tuple[str, str, str]:
    """Validate root, exact weights/processor/revision, device, and offline mode.

    The returned tuple is the observed ``(weights, processor, revision)``
    identity and is suitable for an immediately-before/after comparison.
    """
    return validate_local_model_artifacts(spec).identity


def _loader_accepts_verified_artifacts(loader: Callable[..., Any]) -> bool:
    try:
        sig = inspect.signature(loader)
    except (TypeError, ValueError):
        return False
    for name, param in sig.parameters.items():
        if param.kind is inspect.Parameter.VAR_KEYWORD:
            return True
        if name == "verified_artifacts" and param.kind in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        ):
            return True
    return False


def open_local_model(
    spec: LocalModelSpec,
    loader: Callable[..., Any] | None = None,
    *,
    preverified_artifacts: VerifiedModelArtifacts | None = None,
) -> LocalModelHandle:
    """Open through an injected loader, with runtime-open identity revalidation.

    ``loader`` is intentionally required for a real open; omitting it returns a
    handle with a ``None`` runtime for dry-run/contract tests and never loads a
    model.  A mutation during the injected open fails closed.
    """
    if preverified_artifacts is not None:
        _validate_spec_scalars(spec)
        if not is_boundary_verified_artifacts(preverified_artifacts, spec=spec):
            raise ValueError("MODEL_VERIFIED_ARTIFACTS_INVALID")
        before_artifacts = preverified_artifacts
    else:
        before_artifacts = validate_local_model_artifacts(spec)

    if loader is None:
        runtime = None
    elif _loader_accepts_verified_artifacts(loader):
        runtime = loader(spec.model_root, spec.device, verified_artifacts=before_artifacts)
    else:
        runtime = loader(spec.model_root, spec.device)

    try:
        after_artifacts = validate_local_model_artifacts(spec)
    except (OSError, ValueError) as exc:
        raise ValueError("MODEL_IDENTITY_CHANGED_DURING_OPEN") from exc
    if before_artifacts.identity != after_artifacts.identity:
        raise ValueError("MODEL_IDENTITY_CHANGED_DURING_OPEN")
    return LocalModelHandle(
        runtime=runtime,
        spec=spec,
        identity=after_artifacts.identity,
        artifacts=after_artifacts,
    )


def _mps_available() -> bool:
    """Return MPS availability without making runtime loading mandatory."""
    try:
        import torch  # type: ignore[import-not-found]
    except ImportError:
        return False
    return bool(torch.backends.mps.is_available())


def _load_runtime(
    model_root: Path,
    *,
    device: str,
    local_files_only: bool,
    revision: str,
) -> Any:
    """Runtime seam; the production runtime is intentionally not bundled here."""
    raise RuntimeError("LOCAL_MODEL_RUNTIME_UNAVAILABLE")


def _validate_compat_identity(
    model_root: Path,
    *,
    expected_weights_sha256: str,
    expected_revision: str,
    processor_assets: tuple[str, ...] | None = None,
) -> tuple[str, str, str]:
    """Validate the RED-test compatibility API, including non-hex fixture revisions."""
    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("MODEL_ROOT_MUST_BE_ABSOLUTE")
    if root != root.resolve(strict=False):
        raise ValueError("MODEL_ROOT_MUST_BE_CANONICAL")
    if not root.is_dir():
        raise ValueError("MODEL_ROOT_NOT_FOUND")
    _validate_hex(expected_weights_sha256, "WEIGHTS_DIGEST")
    if not isinstance(expected_revision, str) or not expected_revision:
        raise ValueError("MODEL_REVISION_REQUIRED")
    weights = root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    observed_weights = _sha256(weights)
    if observed_weights != expected_weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    # Keep the exact processor error for this public compatibility seam.
    observed_processor = digest_processor_assets(root, asset_names=processor_assets)
    observed_revision = _revision_on_disk(root)
    if observed_revision is None and root.name == expected_revision:
        observed_revision = expected_revision
    if observed_revision is None:
        raise ValueError("MODEL_REVISION_NOT_FOUND")
    if observed_revision != expected_revision:
        raise ValueError("MODEL_REVISION_MISMATCH")
    return observed_weights, observed_processor, observed_revision


def load_local_model(
    model_root: Path,
    *,
    expected_weights_sha256: str,
    expected_revision: str,
    device: str = "cpu",
    offline: bool = True,
) -> LocalModelHandle:
    """Load a frozen local bundle through an injectable, offline-only runtime seam.

    All byte/processor/revision checks and device availability checks happen
    before ``_load_runtime``.  Requested MPS is never silently changed to CPU.
    """
    if offline is not True:
        raise ValueError("OFFLINE_REQUIRED")
    if device not in _SUPPORTED_DEVICES:
        raise ValueError(f"UNSUPPORTED_DEVICE:{device!r}")
    if device == "mps" and not _mps_available():
        raise RuntimeError("MPS_REQUESTED_BUT_UNAVAILABLE")
    identity = _validate_compat_identity(
        model_root,
        expected_weights_sha256=expected_weights_sha256,
        expected_revision=expected_revision,
    )
    spec = LocalModelSpec(
        model_root=Path(model_root).resolve(),
        weights_sha256=identity[0],
        processor_digest=identity[1],
        frozen_revision=identity[2],
        device=device,
        offline_only=True,
    )
    runtime = _load_runtime(
        spec.model_root,
        device=device,
        local_files_only=True,
        revision=expected_revision,
    )
    try:
        after = _validate_compat_identity(
            spec.model_root,
            expected_weights_sha256=spec.weights_sha256,
            expected_revision=spec.frozen_revision,
        )
    except (OSError, ValueError) as exc:
        raise ValueError("MODEL_REVALIDATION_FAILED") from exc
    if after != identity:
        raise ValueError("MODEL_REVALIDATION_FAILED")
    return LocalModelHandle(runtime=runtime, spec=spec, identity=after)


def revalidate_local_model(handle: LocalModelHandle) -> LocalModelHandle:
    """Recheck a previously opened compatibility handle and return it."""
    try:
        observed = _validate_compat_identity(
            handle.spec.model_root,
            expected_weights_sha256=handle.spec.weights_sha256,
            expected_revision=handle.spec.frozen_revision,
            processor_assets=handle.spec.processor_assets,
        )
    except (OSError, ValueError) as exc:
        raise ValueError("MODEL_REVALIDATION_FAILED") from exc
    if observed != handle.identity:
        raise ValueError("MODEL_REVALIDATION_FAILED")
    return handle


# Short aliases make the boundary convenient without hiding the explicit checks.
validate_model = validate_local_model
open_model = open_local_model

__all__ = [
    "LocalModelHandle",
    "LocalModelSpec",
    "PROCESSOR_ASSETS",
    "SIGLIP2_BASE_PROCESSOR_ASSETS",
    "V1_PROCESSOR_ASSETS",
    "VerifiedModelArtifacts",
    "is_boundary_verified_artifacts",
    "open_local_model",
    "open_model",
    "load_local_model",
    "revalidate_local_model",
    "validate_local_model",
    "validate_local_model_artifacts",
    "validate_model",
]
