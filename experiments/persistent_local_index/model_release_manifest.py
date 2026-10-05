"""Strict reader and digest helpers for protected model release manifests."""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from .model_space import canonical_json


V1_SCHEMA_VERSION = "protected-model-release-manifest.v1"
V2_SCHEMA_VERSION = "protected-model-release-manifest.v2"
V2_SCHEMA_SHA256 = "9acf61218db300d305c898b4f988893aa96284277f062518094470aa24ddc994"
_VERSION_PATTERN = re.compile(r"^protected-model-release-manifest\.v[0-9]+$")
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_REVISION_PATTERN = re.compile(r"^[0-9a-f]{40}$")
_PROCESSOR_PATHS = tuple(sorted((
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
)))


@dataclass(frozen=True)
class V1Manifest:
    value: Mapping[str, object]
    raw_bytes: bytes
    raw_bytes_sha256: str
    schema_version: str = V1_SCHEMA_VERSION

    @property
    def weights_sha256(self) -> str:
        return str(self.value["weights_sha256"])


@dataclass(frozen=True)
class V2Manifest:
    value: Mapping[str, object]
    raw_bytes: bytes
    raw_bytes_sha256: str
    schema_version: str = V2_SCHEMA_VERSION


class _NonFiniteNumber(ValueError):
    pass


def _pairs_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"DUPLICATE_JSON_KEY:{key}")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> object:
    raise _NonFiniteNumber(f"NON_FINITE_NUMBER:{value}")


def _decode_manifest(raw: bytes) -> dict[str, object]:
    if not isinstance(raw, bytes):
        raise ValueError("MANIFEST_INPUT_NOT_BYTES")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_pairs_without_duplicates,
            parse_constant=_reject_non_finite,
        )
    except _NonFiniteNumber as exc:
        raise ValueError(str(exc)) from exc
    except UnicodeDecodeError as exc:
        raise ValueError("INVALID_MANIFEST_UTF8") from exc
    except ValueError as exc:
        if str(exc).startswith("DUPLICATE_JSON_KEY:"):
            raise
        raise ValueError("INVALID_MANIFEST_JSON") from exc
    if not isinstance(value, dict):
        raise ValueError("MANIFEST_NOT_OBJECT")
    return value


def _version_of(value: Mapping[str, object]) -> str:
    if "schema_version" not in value:
        raise ValueError("MISSING_SCHEMA_VERSION")
    version = value["schema_version"]
    if not isinstance(version, str):
        raise ValueError("MALFORMED_SCHEMA_VERSION")
    if version in (V1_SCHEMA_VERSION, V2_SCHEMA_VERSION):
        return version
    if _VERSION_PATTERN.fullmatch(version):
        raise ValueError(f"UNKNOWN_SCHEMA_VERSION:{version}")
    raise ValueError("MALFORMED_SCHEMA_VERSION")


def _digest_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _check_finite_json(value: object) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("NON_FINITE_NUMBER")
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("JSON_OBJECT_KEY_NOT_STRING")
            _check_finite_json(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check_finite_json(item)


def canonical_manifest_json(value: object) -> bytes:
    """Encode with the established ``model_space.canonical_json`` contract."""
    _check_finite_json(value)
    try:
        return canonical_json(value).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ValueError("CANONICAL_JSON_ENCODING_FAILED") from exc


def _ordered_records(records: object, fields: tuple[str, ...]) -> list[dict[str, object]]:
    if not isinstance(records, (list, tuple)):
        raise ValueError("DIGEST_RECORDS_NOT_SEQUENCE")
    projection: list[dict[str, object]] = []
    seen_paths: set[str] = set()
    seen_collision_keys: dict[str, str] = {}
    for record in records:
        if not isinstance(record, Mapping) or any(field not in record for field in fields):
            raise ValueError("DIGEST_RECORD_FIELD_MISSING")
        item = {field: record[field] for field in fields}
        path = item.get("relative_path")
        if not isinstance(path, str):
            raise ValueError("DIGEST_RECORD_PATH_NOT_STRING")
        if (
            not path
            or path.startswith("/")
            or "\\" in path
            or "\x00" in path
            or any(part in ("", ".", "..") for part in path.split("/"))
        ):
            raise ValueError("INVALID_DIGEST_PATH")
        try:
            path.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise ValueError("INVALID_DIGEST_PATH") from exc
        if path in seen_paths:
            raise ValueError("DUPLICATE_DIGEST_PATH")
        collision_key = unicodedata.normalize(
            "NFC", unicodedata.normalize("NFC", path).casefold()
        )
        prior_path = seen_collision_keys.get(collision_key)
        if prior_path is not None:
            raise ValueError("DIGEST_PATH_COLLISION")
        seen_paths.add(path)
        seen_collision_keys[collision_key] = path
        projection.append(item)
    projection.sort(key=lambda record: record["relative_path"].encode("utf-8"))
    return projection


def _require_closed_object(value: object, required: set[str], name: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"V1_SCHEMA_VALIDATION_FAILED:{name}:not_object")
    if set(value) != required:
        raise ValueError(f"V1_SCHEMA_VALIDATION_FAILED:{name}:closed_properties")
    return value


def _is_digest(value: object) -> bool:
    return isinstance(value, str) and _SHA256_PATTERN.fullmatch(value) is not None


def _valid_v1_file_record(record: object, name: str) -> Mapping[str, object]:
    item = _require_closed_object(record, {"relative_path", "byte_size", "sha256"}, name)
    path = item["relative_path"]
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path or "\x00" in path:
        raise ValueError(f"V1_SCHEMA_VALIDATION_FAILED:{name}:relative_path")
    components = path.split("/")
    if any(part in ("", ".", "..") for part in components):
        raise ValueError(f"V1_SCHEMA_VALIDATION_FAILED:{name}:relative_path")
    if type(item["byte_size"]) is not int or item["byte_size"] < 0 or not _is_digest(item["sha256"]):
        raise ValueError(f"V1_SCHEMA_VALIDATION_FAILED:{name}:record_values")
    return item


def _validate_v1(value: Mapping[str, object]) -> None:
    required = {
        "schema_version", "model_identity", "frozen_revision", "model_family",
        "weight_shards", "weights_sha256", "processor_tokenizer_assets", "processor_digest",
        "image_preprocessing_digest", "text_preprocessing_contract", "embedding_dim", "dtype",
        "normalization", "space_id", "selection_authority", "artifact_source_provenance",
        "source_path_identity", "protected_release_path", "publication_generation", "network_policy",
    }
    _require_closed_object(value, required, "manifest")
    if (
        value["schema_version"] != V1_SCHEMA_VERSION
        or not isinstance(value["model_identity"], str)
        or not 1 <= len(value["model_identity"]) <= 512
        or not isinstance(value["frozen_revision"], str)
        or _REVISION_PATTERN.fullmatch(value["frozen_revision"]) is None
        or value["model_family"] != "SigLIP"
        or not _is_digest(value["weights_sha256"])
        or not _is_digest(value["processor_digest"])
        or not _is_digest(value["image_preprocessing_digest"])
        or not _is_digest(value["space_id"])
        or value["text_preprocessing_contract"] != "padding=max_length"
        or value["embedding_dim"] != 768 or type(value["embedding_dim"]) is not int
        or value["dtype"] != "float32" or value["normalization"] != "l2"
    ):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:manifest:property_value")
    shards = value["weight_shards"]
    assets = value["processor_tokenizer_assets"]
    if not isinstance(shards, list) or not shards:
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:weight_shards")
    shard_paths = [_valid_v1_file_record(item, "weight_shards")["relative_path"] for item in shards]
    if shard_paths != sorted(shard_paths, key=lambda path: path.encode("utf-8")) or len(set(shard_paths)) != len(shard_paths):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:weight_shards:path_order")
    if not isinstance(assets, list) or len(assets) != len(_PROCESSOR_PATHS):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:processor_tokenizer_assets")
    asset_paths = [_valid_v1_file_record(item, "processor_tokenizer_assets")["relative_path"] for item in assets]
    if tuple(asset_paths) != _PROCESSOR_PATHS:
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:processor_tokenizer_assets:path_set")
    nested_fields = {
        "selection_authority": {"authority_source_ref", "authority_source_sha256", "expected_model_identity", "expected_frozen_revision", "expected_weights_sha256", "expected_processor_digest", "expected_image_preprocessing_digest", "expected_space_id"},
        "artifact_source_provenance": {"source_kind", "provenance_ref", "provenance_sha256", "source_revision"},
        "source_path_identity": {"canonical_absolute_path", "device_id", "inode", "owner_uid", "owner_gid", "mode_octal", "symlink_free"},
        "network_policy": {"offline_required", "downloads_allowed", "network_fallback_allowed", "caller_cache_or_path_override_allowed"},
    }
    nested = {
        name: _require_closed_object(value[name], fields, name)
        for name, fields in nested_fields.items()
    }
    authority = nested["selection_authority"]
    if (
        not isinstance(authority["authority_source_ref"], str)
        or not authority["authority_source_ref"]
        or not _is_digest(authority["authority_source_sha256"])
        or not isinstance(authority["expected_model_identity"], str)
        or not 1 <= len(authority["expected_model_identity"]) <= 512
        or not isinstance(authority["expected_frozen_revision"], str)
        or _REVISION_PATTERN.fullmatch(authority["expected_frozen_revision"]) is None
        or any(not _is_digest(authority[field]) for field in (
            "expected_weights_sha256", "expected_processor_digest",
            "expected_image_preprocessing_digest", "expected_space_id",
        ))
    ):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:selection_authority:property_value")
    provenance = nested["artifact_source_provenance"]
    if (
        provenance["source_kind"] != "already_present_local_bytes"
        or not isinstance(provenance["provenance_ref"], str) or not provenance["provenance_ref"]
        or not _is_digest(provenance["provenance_sha256"])
        or not isinstance(provenance["source_revision"], str) or not provenance["source_revision"]
    ):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:artifact_source_provenance:property_value")
    identity = nested["source_path_identity"]
    if (
        not isinstance(identity["canonical_absolute_path"], str)
        or not identity["canonical_absolute_path"].startswith("/")
        or any(type(identity[field]) is not int or identity[field] < 0 for field in (
            "device_id", "inode", "owner_uid", "owner_gid",
        ))
        or not isinstance(identity["mode_octal"], str)
        or re.fullmatch(r"0[0-7]{3,4}", identity["mode_octal"]) is None
        or identity["symlink_free"] is not True
    ):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:source_path_identity:property_value")
    network = nested["network_policy"]
    network_policy_types = {
        "offline_required": True,
        "downloads_allowed": False,
        "network_fallback_allowed": False,
        "caller_cache_or_path_override_allowed": False,
    }
    if any(type(network[key]) is not bool or network[key] is not expected
           for key, expected in network_policy_types.items()):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:network_policy:property_value")
    if (
        not isinstance(value["protected_release_path"], str)
        or not value["protected_release_path"].startswith("/")
        or type(value["publication_generation"]) is not int
        or value["publication_generation"] < 1
    ):
        raise ValueError("V1_SCHEMA_VALIDATION_FAILED:publication_generation")


def _validate_v2(value: Mapping[str, object]) -> None:
    schema_path = Path(__file__).resolve().parents[2] / "schemas" / "protected-model-release-manifest.v2.json"
    try:
        schema_bytes = schema_path.read_bytes()
    except OSError as exc:
        raise ValueError("V2_SCHEMA_UNAVAILABLE") from exc
    if _digest_bytes(schema_bytes) != V2_SCHEMA_SHA256:
        raise ValueError("V2_SCHEMA_CONTRACT_MISMATCH")
    try:
        import jsonschema
    except ImportError as exc:
        raise ValueError("V2_SCHEMA_VALIDATOR_UNAVAILABLE") from exc
    try:
        schema = json.loads(schema_bytes.decode("utf-8"), object_pairs_hook=_pairs_without_duplicates)
        validator = jsonschema.Draft202012Validator(schema)
        error = next(validator.iter_errors(value), None)
    except (ValueError, jsonschema.SchemaError) as exc:
        raise ValueError("V2_SCHEMA_INVALID") from exc
    if error is not None:
        location = ".".join(str(part) for part in error.absolute_path) or "$"
        raise ValueError(f"SCHEMA_VALIDATION_FAILED:{location}:{error.validator}")
    for field in ("source_file_set", "release_file_set"):
        ordered = _ordered_records(value[field], ("relative_path", "role", "byte_size", "sha256"))
        actual_paths = [record["relative_path"] for record in value[field]]
        ordered_paths = [record["relative_path"] for record in ordered]
        if actual_paths != ordered_paths:
            raise ValueError(f"FILE_SET_PATH_ORDER_INVALID:{field}")
    release_weights = [
        record for record in value["release_file_set"]
        if record["role"] == "runtime_weight"
    ]
    if (len(release_weights) == 1) != (value["raw_weights_content_sha256"] is not None):
        raise ValueError("RAW_WEIGHT_DIGEST_NULLABILITY_INVALID")
    if value["source_release_transformation"] is None:
        fields = ("relative_path", "role", "byte_size", "sha256")
        source_projection = [
            {field: record[field] for field in fields}
            for record in value["source_file_set"]
        ]
        release_projection = [
            {field: record[field] for field in fields}
            for record in value["release_file_set"]
        ]
        if source_projection != release_projection:
            raise ValueError("TRANSFORMATION_NULL_REQUIRES_IDENTICAL_FILE_SETS")


def load_release_manifest(raw: bytes, *, enable_v2: bool) -> V1Manifest | V2Manifest:
    value = _decode_manifest(raw)
    version = _version_of(value)
    if version == V1_SCHEMA_VERSION:
        _validate_v1(value)
        return V1Manifest(value, raw, _digest_bytes(raw))
    if not enable_v2:
        raise ValueError("V2_DISABLED")
    _validate_v2(value)
    return V2Manifest(value, raw, _digest_bytes(raw))


def load_v1_manifest(raw: bytes) -> V1Manifest:
    value = _decode_manifest(raw)
    if _version_of(value) != V1_SCHEMA_VERSION:
        raise ValueError("NOT_V1_MANIFEST")
    _validate_v1(value)
    return V1Manifest(value, raw, _digest_bytes(raw))


def load_v2_manifest(raw: bytes) -> V2Manifest:
    value = _decode_manifest(raw)
    if _version_of(value) != V2_SCHEMA_VERSION:
        raise ValueError("NOT_V2_MANIFEST")
    _validate_v2(value)
    return V2Manifest(value, raw, _digest_bytes(raw))


def compute_raw_weights_content_sha256(raw: bytes) -> str:
    if not isinstance(raw, bytes):
        raise ValueError("WEIGHT_CONTENT_NOT_BYTES")
    return _digest_bytes(raw)


def compute_weight_set_manifest_digest(weight_records: object) -> str:
    projection = _ordered_records(weight_records, ("relative_path", "byte_size", "sha256"))
    return _digest_bytes(canonical_manifest_json(projection))


def compute_role_assignment_digest(records: object) -> str:
    projection = _ordered_records(records, ("relative_path", "role"))
    return _digest_bytes(canonical_manifest_json(projection))


def compute_source_file_set_digest(records: object) -> str:
    projection = _ordered_records(records, ("relative_path", "role", "byte_size", "sha256"))
    return _digest_bytes(canonical_manifest_json(projection))


def compute_release_file_set_digest(records: object) -> str:
    projection = _ordered_records(records, ("relative_path", "role", "byte_size", "sha256"))
    return _digest_bytes(canonical_manifest_json(projection))


def compute_full_release_manifest_digest(manifest: object) -> str:
    if not isinstance(manifest, Mapping):
        raise ValueError("MANIFEST_NOT_OBJECT")
    if "full_release_manifest_digest" not in manifest:
        raise ValueError("FULL_RELEASE_MANIFEST_DIGEST_MISSING")
    projection = dict(manifest)
    projection.pop("full_release_manifest_digest", None)
    return _digest_bytes(canonical_manifest_json(projection))
