"""Deterministic semantic-space and generation identity for the persistent index.

Authority: `docs/superpowers/specs/2026-09-15-persistent-local-semantic-index-design.md`
(approved design), sections 6 and 19.  A generation is immutable with respect to
its semantic embedding space and sampling policy; any change to either requires a
new generation.  Identity is derived, never wall-clock based, so two independent
builds of the same frozen assets agree.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence

# --------------------------------------------------------------------------
# v1 fixed policy values (approved design section 19 / plan Task 1)
# --------------------------------------------------------------------------

SCHEMA_VERSION = 1
SAMPLING_POLICY_ID = "coarse-pts-4.5s"
SAMPLING_POLICY_VERSION = 1
SAMPLING_INTERVAL_SECONDS = 4.5
SELECTED_STREAM_POLICY = "first-video-stream"

#: Exact SigLIP text-preprocessing contract proven by the preserved spike.
#: `padding="max_length"` is the trained contract; omitting it caused 7/7 MISS.
TEXT_PREPROCESSING_CONTRACT = "padding=max_length"

EMBEDDING_DIM = 768
EMBEDDING_DTYPE = "float32"
VECTOR_NORMALIZATION = "l2"

#: Required local processor/config assets whose identity participates in the
#: processor digest.  Hashed in lexical filename order, name plus content.
V1_PROCESSOR_ASSETS: tuple[str, ...] = (
    "config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "spiece.model",
    "tokenizer.json",
    "tokenizer_config.json",
)
PROCESSOR_ASSETS: tuple[str, ...] = V1_PROCESSOR_ASSETS

SIGLIP2_BASE_PROCESSOR_ASSETS: tuple[str, ...] = (
    "config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer.model",
    "tokenizer_config.json",
)

MANIFEST_SCHEMA_PATH = "manifest.json"
_V2_MANIFEST_WRITE_PERMIT = object()


@dataclass(frozen=True)
class SemanticSpace:
    """Immutable identity of the embedding space a generation was built in."""

    model_identity: str
    frozen_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    text_preprocessing_contract: str
    embedding_dim: int
    dtype: str
    normalization: str
    device_backend: str | None = None
    precision_policy_id: str | None = None
    precision_policy_version: int | None = None


@dataclass(frozen=True)
class GenerationSpec:
    """Immutable generation identity: semantic space plus sampling policy."""

    schema_version: int
    generation_id: str
    space: SemanticSpace
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
    provenance_contract_version: int | None = None

    def __post_init__(self) -> None:
        if self.schema_version == 1 and self.provenance_contract_version is not None:
            raise ValueError("PROVENANCE_VERSION_REQUIRES_SCHEMA_V2")
        if self.schema_version == 2 and self.provenance_contract_version != 1:
            raise ValueError("SCHEMA_V2_REQUIRES_PROVENANCE_CONTRACT_V1")
        if self.schema_version not in (1, 2):
            raise ValueError(f"UNSUPPORTED_SCHEMA_VERSION:{self.schema_version}")


# --------------------------------------------------------------------------
# digests
# --------------------------------------------------------------------------


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_json(payload: object) -> str:
    """Canonical JSON: sorted keys, no insignificant whitespace, UTF-8 safe."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest_file(path: Path) -> str:
    """SHA-256 of the exact bytes of ``path``."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"FILE_NOT_FOUND:{path.name}")
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def digest_processor_assets(
    model_root: Path,
    asset_names: Sequence[str] | None = None,
    *,
    mapping_version: str | None = None,
) -> str:
    """Digest of the required local processor assets, name- and content-bound.

    Missing required assets fail closed with ``PROCESSOR_ASSET_MISSING:<name>``
    rather than silently producing a weaker identity.
    """
    root = Path(model_root)
    if (asset_names is None or tuple(asset_names) == V1_PROCESSOR_ASSETS) and mapping_version is None:
        hasher = hashlib.sha256()
        for name in sorted(V1_PROCESSOR_ASSETS):
            asset = root / name
            if not asset.is_file():
                raise ValueError(f"PROCESSOR_ASSET_MISSING:{name}")
            hasher.update(name.encode("utf-8"))
            hasher.update(b"\0")
            hasher.update(digest_file(asset).encode("ascii"))
            hasher.update(b"\n")
        return hasher.hexdigest()

    version = mapping_version or "vip-processor-assets-v1"
    target_assets = SIGLIP2_BASE_PROCESSOR_ASSETS if asset_names is None else asset_names
    items = [
        {"name": name, "sha256": digest}
        for name, digest in build_processor_asset_digests(root, target_assets)
    ]
    payload = canonical_json({"identity_mapping": version, "assets": items})
    return _sha256_bytes(payload.encode("utf-8"))


def build_processor_asset_digests(
    model_root: Path,
    asset_names: Sequence[str] = SIGLIP2_BASE_PROCESSOR_ASSETS,
) -> tuple[tuple[str, str], ...]:
    """Return sorted (name, sha256) digest pairs for the given processor assets."""
    root = Path(model_root)
    items = []
    for name in sorted(asset_names):
        asset = root / name
        if not asset.is_file():
            raise ValueError(f"PROCESSOR_ASSET_MISSING:{name}")
        items.append((name, digest_file(asset)))
    return tuple(items)


def digest_image_preprocessing_assets(model_root: Path) -> str:
    """``image_preprocessing_digest`` is the digest of ``preprocessor_config.json``."""
    asset = Path(model_root) / "preprocessor_config.json"
    if not asset.is_file():
        raise ValueError("PROCESSOR_ASSET_MISSING:preprocessor_config.json")
    return digest_file(asset)


# --------------------------------------------------------------------------
# identity derivation
# --------------------------------------------------------------------------


def _space_payload(space: SemanticSpace) -> dict[str, object]:
    """Serialize a SemanticSpace, omitting None optional V2 fields to preserve V1 hashes."""
    payload = asdict(space)
    for field in _V2_SPACE_FIELDS:
        if payload[field] is None:
            del payload[field]
    return payload


def semantic_space_id(space: SemanticSpace) -> str:
    """Deterministic 64-hex identity of a semantic space."""
    return _sha256_bytes(canonical_json(_space_payload(space)).encode("utf-8"))


def generation_id_for(
    *,
    space_id: str,
    schema_version: int,
    sampling_policy_id: str,
    sampling_policy_version: int,
    sampling_interval_seconds: float,
    selected_stream_policy: str,
    provenance_contract_version: int | None = None,
) -> str:
    """Deterministic generation identity from semantic space + sampling policy."""
    payload = {
                "space_id": space_id,
                "schema_version": schema_version,
                "sampling_policy_id": sampling_policy_id,
                "sampling_policy_version": sampling_policy_version,
                "sampling_interval_seconds": sampling_interval_seconds,
                "selected_stream_policy": selected_stream_policy,
            }
    if provenance_contract_version is not None:
        payload["provenance_contract_version"] = provenance_contract_version
    return _sha256_bytes(canonical_json(payload).encode("utf-8"))


def build_generation_spec(
    space: SemanticSpace, *, sampling_interval_seconds: float = SAMPLING_INTERVAL_SECONDS,
    schema_version: int = SCHEMA_VERSION,
    provenance_contract_version: int | None = None,
) -> GenerationSpec:
    """Build a versioned generation spec without changing semantic-space identity."""
    if schema_version == 1 and provenance_contract_version is not None:
        raise ValueError("PROVENANCE_VERSION_REQUIRES_SCHEMA_V2")
    if schema_version == 2 and provenance_contract_version != 1:
        raise ValueError("SCHEMA_V2_REQUIRES_PROVENANCE_CONTRACT_V1")
    if schema_version not in (1, 2):
        raise ValueError(f"UNSUPPORTED_SCHEMA_VERSION:{schema_version}")
    space_id = semantic_space_id(space)
    return GenerationSpec(
        schema_version=schema_version,
        generation_id=generation_id_for(
            space_id=space_id,
            schema_version=schema_version,
            sampling_policy_id=SAMPLING_POLICY_ID,
            sampling_policy_version=SAMPLING_POLICY_VERSION,
            sampling_interval_seconds=sampling_interval_seconds,
            selected_stream_policy=SELECTED_STREAM_POLICY,
            provenance_contract_version=provenance_contract_version,
        ),
        space=space,
        space_id=space_id,
        sampling_policy_id=SAMPLING_POLICY_ID,
        sampling_policy_version=SAMPLING_POLICY_VERSION,
        sampling_interval_seconds=sampling_interval_seconds,
        selected_stream_policy=SELECTED_STREAM_POLICY,
        provenance_contract_version=provenance_contract_version,
    )


# --------------------------------------------------------------------------
# fail-closed compatibility
# --------------------------------------------------------------------------

_BASE_SPACE_FIELDS: tuple[str, ...] = (
    "model_identity",
    "frozen_revision",
    "weights_sha256",
    "processor_digest",
    "image_preprocessing_digest",
    "text_preprocessing_contract",
    "embedding_dim",
    "dtype",
    "normalization",
)

_V2_SPACE_FIELDS: tuple[str, ...] = (
    "device_backend",
    "precision_policy_id",
    "precision_policy_version",
)

_SPACE_FIELDS: tuple[str, ...] = _BASE_SPACE_FIELDS + _V2_SPACE_FIELDS


def assert_same_space(expected: SemanticSpace, live: SemanticSpace) -> None:
    """Fail closed naming the *first* mismatched semantic-space field."""
    for field in _SPACE_FIELDS:
        left = getattr(expected, field)
        right = getattr(live, field)
        if left != right:
            raise ValueError(
                f"SEMANTIC_SPACE_MISMATCH:{field}:expected={left!r}:live={right!r}"
            )


# --------------------------------------------------------------------------
# manifest
# --------------------------------------------------------------------------


def _manifest_payload(spec: GenerationSpec, committed_rows: int) -> dict[str, object]:
    payload = {
        "schema_version": spec.schema_version,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "space": _space_payload(spec.space),
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "embedding_dim": spec.space.embedding_dim,
        "dtype": spec.space.dtype,
        "normalization": spec.space.normalization,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "committed_rows": int(committed_rows),
    }
    if spec.provenance_contract_version is not None:
        payload["provenance_contract_version"] = spec.provenance_contract_version
    return payload


def write_manifest(
    path: Path, spec: GenerationSpec, committed_rows: int, *,
    _v2_write_permit: object | None = None,
) -> None:
    """Atomically write the generation manifest.

    Atomicity is via write-to-temp + ``os.replace`` in the same directory, so a
    crash mid-write cannot leave a truncated manifest.
    """
    path = Path(path)
    if spec.schema_version == 2 and _v2_write_permit is not _V2_MANIFEST_WRITE_PERMIT:
        raise ValueError("V2_MANIFEST_WRITE_GATE_REQUIRED")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = _manifest_payload(spec, committed_rows)
    if path.is_file():
        # Preserve the original created_at across refreshes; this field is
        # informational and must not appear to move on every commit.
        try:
            prior = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(prior, dict) and prior.get("created_at"):
                payload["created_at"] = prior["created_at"]
        except (OSError, ValueError):
            pass
    encoded = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    handle, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".manifest-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def read_manifest_committed_rows(manifest: Mapping[str, object]) -> int:
    """Read the informational committed-row mirror from a loaded manifest."""
    value = manifest.get("committed_rows")
    if not isinstance(value, int):
        raise ValueError("MANIFEST_COMMITTED_ROWS_NOT_INTEGER")
    return value


def load_manifest(path: Path) -> dict[str, object]:
    """Load and structurally validate a generation manifest."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"MANIFEST_MISSING:{path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"MANIFEST_UNREADABLE:{path.name}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"MANIFEST_NOT_OBJECT:{path.name}")
    if not isinstance(payload.get("space"), dict):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    return payload


def validate_manifest_compatibility(
    manifest: Mapping[str, object], live: GenerationSpec
) -> None:
    """Fail closed naming the first mismatched generation field.

    The manifest is immutable semantic/sampling identity; it is deliberately not
    an authority for crash recovery or the current append boundary.
    """
    scalars: tuple[tuple[str, object], ...] = (
        ("schema_version", live.schema_version),
        ("generation_id", live.generation_id),
        ("space_id", live.space_id),
        ("sampling_policy_id", live.sampling_policy_id),
        ("sampling_policy_version", live.sampling_policy_version),
        ("sampling_interval_seconds", live.sampling_interval_seconds),
        ("selected_stream_policy", live.selected_stream_policy),
    )
    if live.provenance_contract_version is not None:
        scalars += (("provenance_contract_version", live.provenance_contract_version),)
    for field, expected in scalars:
        if field not in manifest:
            raise ValueError(f"MANIFEST_FIELD_MISSING:{field}")
        if manifest[field] != expected:
            raise ValueError(
                f"MANIFEST_MISMATCH:{field}:expected={expected!r}:found={manifest[field]!r}"
            )

    space = manifest.get("space")
    if not isinstance(space, Mapping):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    for field in _BASE_SPACE_FIELDS:
        if field not in space:
            raise ValueError(f"MANIFEST_FIELD_MISSING:space.{field}")
        expected_value = getattr(live.space, field)
        if space[field] != expected_value or type(space[field]) is not type(expected_value):
            raise ValueError(
                f"MANIFEST_MISMATCH:{field}:"
                f"expected={expected_value!r}:found={space[field]!r}"
            )
    for field in _V2_SPACE_FIELDS:
        expected_value = getattr(live.space, field)
        if live.schema_version == 2:
            if field not in space or space[field] is None:
                raise ValueError(f"MANIFEST_FIELD_MISSING:space.{field}")
            if space[field] != expected_value or type(space[field]) is not type(expected_value):
                raise ValueError(
                    f"MANIFEST_MISMATCH:{field}:"
                    f"expected={expected_value!r}:found={space[field]!r}"
                )
        elif expected_value is not None:
            if field not in space:
                raise ValueError(f"MANIFEST_FIELD_MISSING:space.{field}")
            if space[field] != expected_value or type(space[field]) is not type(expected_value):
                raise ValueError(
                    f"MANIFEST_MISMATCH:{field}:"
                    f"expected={expected_value!r}:found={space[field]!r}"
                )
        elif field in space and space[field] is not None:
            raise ValueError(
                f"MANIFEST_MISMATCH:{field}:"
                f"expected={expected_value!r}:found={space[field]!r}"
            )


def generation_spec_from_manifest(manifest: Mapping[str, object]) -> GenerationSpec:
    """Reconstruct the immutable spec pinned by a manifest.

    Used by the writer's mirror refresh so that refreshing ``committed_rows``
    reuses the manifest's exact recorded identity instead of re-deriving it; a
    mirror refresh must never be able to rewrite generation identity.
    """
    space_payload = manifest.get("space")
    if not isinstance(space_payload, Mapping):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    schema_version = int(manifest["schema_version"])
    missing = [field for field in _BASE_SPACE_FIELDS if field not in space_payload]
    if schema_version == 2:
        missing.extend(
            field for field in _V2_SPACE_FIELDS
            if field not in space_payload or space_payload[field] is None
        )
    if missing:
        raise ValueError(f"MANIFEST_FIELD_MISSING:space.{missing[0]}")
    precision_version = space_payload.get("precision_policy_version")
    if precision_version is not None and type(precision_version) is not int:
        raise ValueError("MANIFEST_FIELD_INVALID:space.precision_policy_version")
    return GenerationSpec(
        schema_version=schema_version,
        generation_id=str(manifest["generation_id"]),
        space=SemanticSpace(**{field: space_payload.get(field) for field in _SPACE_FIELDS}),
        space_id=str(manifest["space_id"]),
        sampling_policy_id=str(manifest["sampling_policy_id"]),
        sampling_policy_version=int(manifest["sampling_policy_version"]),
        sampling_interval_seconds=float(manifest["sampling_interval_seconds"]),
        selected_stream_policy=str(manifest["selected_stream_policy"]),
        provenance_contract_version=(
            int(manifest["provenance_contract_version"])
            if "provenance_contract_version" in manifest else None
        ),
    )
