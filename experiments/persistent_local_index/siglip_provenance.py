"""Cohesive V1 SigLIP provenance, config-dimension, and space-binding helpers.

Kept outside frozen ``src/gate0`` so local V1 indexing/query sessions record
verified SHA-256 processor/preprocessing digests, separate configuration-declared
dimensions from runtime-observed output dimensions, and bind fail-closed to
independently sourced ``SemanticSpace`` / ``ModelProfile`` identities.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    SemanticSpace,
    TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
    VECTOR_NORMALIZATION,
    digest_image_preprocessing_assets,
    digest_processor_assets,
)

#: `padding="max_length"` is SigLIP's trained text contract, not a preference.
#: The preserved spike showed that omitting it produced 7/7 MISS on a real source.
TEXT_PADDING = "max_length"

#: SigLIP's trained text token window; explicit truncation prevents >64-token
#: queries from silently overflowing or raising positional-embedding errors.
TEXT_MAX_LENGTH = 64
TEXT_TRUNCATION = True

_SUBCONFIG_DIM_ATTRS = ("projection_size", "projection_dim", "hidden_size")
_TOPLEVEL_DIM_ATTRS = ("projection_dim", "projection_size", "hidden_size")


@dataclass(frozen=True)
class LocalSiglipProvenance:
    """Verified local asset provenance captured outside frozen ``src/gate0``.

    ``config_dimension`` records the dimension declared by model configuration
    when present (or ``None`` on synthetic doubles without config metadata).
    It is kept distinct from ``LocalSiglipSession.observed_output_dimension``,
    which is populated only after runtime output rows are validated.
    """

    model_root: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    dimension: int
    config_dimension: int | None = None
    model_identity: str | None = None
    frozen_revision: str | None = None
    profile_id: str | None = None
    text_preprocessing_contract: str = TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
    text_padding: str = TEXT_PADDING
    text_max_length: int = TEXT_MAX_LENGTH
    text_truncation: bool = TEXT_TRUNCATION


@dataclass(frozen=True)
class SiglipIdentitySpec:
    """Independently supplied model identity and frozen revision for V1 spaces."""

    model_identity: str
    frozen_revision: str


@dataclass(frozen=True)
class V1LoadBinding:
    """Authoritative caller-supplied profile and/or space binding for V1 loads."""

    profile: Any = None
    expected_space: SemanticSpace | None = None


@dataclass(frozen=True)
class V1AssetDigests:
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    config_dimension: int | None


def _validate_positive_int(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError(f"INVALID_MODEL_CONFIG_DIMENSION:{value!r}")
    if not isinstance(value, int):
        raise ValueError(f"INVALID_MODEL_CONFIG_DIMENSION:{value!r}")
    if value <= 0:
        raise ValueError(f"INVALID_MODEL_CONFIG_DIMENSION:{value!r}")
    return value


def _get_field(container: Any, name: str) -> Any:
    if container is None:
        return None
    if isinstance(container, Mapping):
        return container.get(name)
    return getattr(container, name, None)


def _extract_dim(container: Any, attrs: tuple[str, ...]) -> int | None:
    if container is None:
        return None
    for attr in attrs:
        value = _get_field(container, attr)
        if value is not None:
            return _validate_positive_int(value)
    return None


def _merge_dims(
    first: int | None,
    second: int | None,
    labels: tuple[str, str],
) -> int | None:
    if first is None:
        return second
    if second is None:
        return first
    if first != second:
        raise ValueError(
            f"MODEL_CONFIG_DIMENSION_MISMATCH:{labels[0]}={first}:{labels[1]}={second}"
        )
    return first


def _resolve_dim_from_container(container: Any) -> int | None:
    if container is None:
        return None
    vision_dim = _extract_dim(_get_field(container, "vision_config"), _SUBCONFIG_DIM_ATTRS)
    text_dim = _extract_dim(_get_field(container, "text_config"), _SUBCONFIG_DIM_ATTRS)
    modality_dim = _merge_dims(vision_dim, text_dim, ("vision", "text"))
    if modality_dim is not None:
        return modality_dim
    return _extract_dim(container, _TOPLEVEL_DIM_ATTRS)


def resolve_config_file_dimension(model_root: Path) -> int | None:
    """Derive declared embedding dimension from ``model_root/config.json`` if valid JSON.

    Returns ``None`` when ``config.json`` is absent, non-JSON synthetic stub
    bytes, or does not declare dimension keys. Fails closed on invalid or
    mismatched vision/text config dimensions.
    """
    config_path = Path(model_root) / "config.json"
    if not config_path.is_file():
        return None
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(payload, Mapping):
        return None
    return _resolve_dim_from_container(payload)


def resolve_adapter_config_dimension(adapter: Any) -> int | None:
    """Derive declared embedding dimension from ``adapter.model.config`` when present."""
    model = getattr(adapter, "model", None)
    return _resolve_dim_from_container(getattr(model, "config", None))


def read_v1_assets(model_root: Path, expected_weights_sha256: str) -> V1AssetDigests:
    return V1AssetDigests(
        weights_sha256=expected_weights_sha256,
        processor_digest=digest_processor_assets(model_root),
        image_preprocessing_digest=digest_image_preprocessing_assets(model_root),
        config_dimension=resolve_config_file_dimension(model_root),
    )


def _validate_optional_nonempty(value: str | None, error_code: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(error_code)
    return value


def _check_optional_match(actual: object | None, expected: object, error_code: str) -> None:
    if actual is not None and actual != expected:
        raise ValueError(error_code)


def _validate_v1_profile_checks(profile: Any, assets: V1AssetDigests) -> None:
    from .model_profile import validate_model_profile

    validate_model_profile(profile)
    checks = (
        (profile.family == "siglip", "MODEL_PROFILE_UNSUPPORTED:family"),
        (profile.weights_sha256 == assets.weights_sha256, "MODEL_PROFILE_WEIGHTS_MISMATCH"),
        (profile.processor_digest == assets.processor_digest, "MODEL_PROFILE_PROCESSOR_DIGEST_MISMATCH"),
        (
            profile.image_preprocessing_digest == assets.image_preprocessing_digest,
            "MODEL_PROFILE_IMAGE_PREPROCESSING_DIGEST_MISMATCH",
        ),
        (
            profile.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
            "MODEL_PROFILE_TEXT_CONTRACT_MISMATCH",
        ),
    )
    for ok, error_code in checks:
        if not ok:
            raise ValueError(error_code)


def bind_v1_identity_and_profile(
    assets: V1AssetDigests,
    profile: Any,
    identity: SiglipIdentitySpec | None = None,
) -> tuple[str | None, str | None, str | None, int | None]:
    raw_identity = identity.model_identity if identity is not None else None
    raw_revision = identity.frozen_revision if identity is not None else None
    checked_identity = _validate_optional_nonempty(raw_identity, "MODEL_IDENTITY_INVALID")
    checked_revision = _validate_optional_nonempty(raw_revision, "MODEL_REVISION_INVALID")
    if profile is None:
        return checked_identity, checked_revision, None, None
    _validate_v1_profile_checks(profile, assets)
    _check_optional_match(checked_identity, profile.model_id, "MODEL_IDENTITY_MISMATCH")
    _check_optional_match(checked_revision, profile.frozen_revision, "MODEL_REVISION_MISMATCH")
    _check_optional_match(
        assets.config_dimension,
        profile.embedding_dim,
        f"MODEL_PROFILE_DIMENSION_MISMATCH:profile={profile.embedding_dim}:config={assets.config_dimension}",
    )
    return profile.model_id, profile.frozen_revision, profile.profile_id, profile.embedding_dim


def resolve_session_dimension(
    file_config_dim: int | None,
    adapter_config_dim: int | None,
    profile_dim: int | None,
) -> tuple[int | None, int]:
    config_dimension = _merge_dims(file_config_dim, adapter_config_dim, ("config_file", "adapter"))
    _check_optional_match(
        config_dimension,
        profile_dim,
        f"MODEL_PROFILE_DIMENSION_MISMATCH:profile={profile_dim}:config={config_dimension}",
    ) if profile_dim is not None else None
    if config_dimension is not None:
        return config_dimension, config_dimension
    if profile_dim is not None:
        return None, profile_dim
    return None, EMBEDDING_DIM


def _assert_optional_dim_matches(field: str, actual: int | None, expected: int) -> None:
    if actual is not None and actual != expected:
        raise ValueError(
            f"SESSION_SPACE_MISMATCH:{field}:expected={expected!r}:actual={actual!r}"
        )


def assert_session_matches_space(session: Any, expected_space: SemanticSpace) -> None:
    """Fail closed unless a ``LocalSiglipSession`` matches an independently sourced space."""
    prov = getattr(session, "provenance", None)
    if not isinstance(prov, LocalSiglipProvenance):
        raise ValueError("SESSION_PROVENANCE_MISSING")
    checks: tuple[tuple[str, object, object], ...] = (
        ("model_identity", expected_space.model_identity, prov.model_identity),
        ("frozen_revision", expected_space.frozen_revision, prov.frozen_revision),
        ("weights_sha256", expected_space.weights_sha256, prov.weights_sha256),
        ("processor_digest", expected_space.processor_digest, prov.processor_digest),
        (
            "image_preprocessing_digest",
            expected_space.image_preprocessing_digest,
            prov.image_preprocessing_digest,
        ),
        (
            "text_preprocessing_contract",
            expected_space.text_preprocessing_contract,
            prov.text_preprocessing_contract,
        ),
        ("embedding_dim", expected_space.embedding_dim, getattr(session, "dimension", None)),
        ("provenance_dimension", expected_space.embedding_dim, prov.dimension),
        ("dtype", EMBEDDING_DTYPE, expected_space.dtype),
        ("normalization", VECTOR_NORMALIZATION, expected_space.normalization),
    )
    for field, expected, actual in checks:
        if actual != expected:
            raise ValueError(
                f"SESSION_SPACE_MISMATCH:{field}:expected={expected!r}:actual={actual!r}"
            )
    _assert_optional_dim_matches(
        "config_dimension", prov.config_dimension, expected_space.embedding_dim
    )
    _assert_optional_dim_matches(
        "observed_output_dimension",
        getattr(session, "observed_output_dimension", None),
        expected_space.embedding_dim,
    )


def build_verified_siglip_space(
    model_root: Path,
    expected_weights_sha256: str,
    *,
    profile: Any = None,
    identity: SiglipIdentitySpec | None = None,
) -> SemanticSpace:
    """Build an authoritative V1 ``SemanticSpace`` from independently supplied identity/profile.

    Identity is sourced strictly from caller-supplied ``identity`` and/or validated
    ``ModelProfile`` plus verified on-disk assets—never reconstructed from a candidate
    runtime session. Uses ``TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64`` so truncated
    preprocessing is never assigned the historical ``padding=max_length`` identity.
    """
    from .embedding import _verify_session_weights

    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    _verify_session_weights(root, expected_weights_sha256)
    assets = read_v1_assets(root, expected_weights_sha256)
    bound_identity, bound_revision, _, profile_dim = bind_v1_identity_and_profile(
        assets, profile, identity
    )
    if bound_identity is None:
        raise ValueError("MODEL_IDENTITY_REQUIRED")
    if bound_revision is None:
        raise ValueError("MODEL_REVISION_REQUIRED")
    target_dim = EMBEDDING_DIM if profile_dim is None else profile_dim
    _check_optional_match(
        assets.config_dimension,
        target_dim,
        f"MODEL_CONFIG_DIMENSION_MISMATCH:expected={target_dim}:config={assets.config_dimension}",
    )
    return SemanticSpace(
        model_identity=bound_identity,
        frozen_revision=bound_revision,
        weights_sha256=expected_weights_sha256,
        processor_digest=assets.processor_digest,
        image_preprocessing_digest=assets.image_preprocessing_digest,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
        embedding_dim=target_dim,
        dtype=EMBEDDING_DTYPE,
        normalization=VECTOR_NORMALIZATION,
    )


def unwrap_v1_binding(
    profile: Any,
) -> tuple[Any, SemanticSpace | None]:
    if isinstance(profile, V1LoadBinding):
        return profile.profile, profile.expected_space
    if isinstance(profile, SemanticSpace):
        return None, profile
    return profile, None
