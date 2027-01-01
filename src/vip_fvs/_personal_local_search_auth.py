"""Authorization decoding, validation, and durable consumption for Personal Local search."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from types import MappingProxyType
from typing import Callable

from gate0.canonical_json import canonical_bytes


_FIELDS = frozenset({
    "schema_id", "authorization_mode", "authorization_reference", "authorization_id",
    "query_attempt_id", "generation_id", "revision_id", "attempt_id",
    "startup_sha256", "reservation_sha256", "build_evidence_sha256",
    "artifact_inventory_sha256", "runtime_identity", "model_identity", "query_sha256", "top_k",
    "query_implementation_sha256",
    "query_budget", "issued_at", "expires_at", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_AUTH_SEAL = object()
_CONSUMED_SEAL = object()
_RESOURCE_LIMIT_NAMES = ("max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes")
_PRIMARY_DIGEST_FIELDS = (
    ("generation_id", "GENERATION_ID"),
    ("build_evidence_sha256", "BUILD_EVIDENCE_SHA256"),
    ("artifact_inventory_sha256", "ARTIFACT_INVENTORY_SHA256"),
    ("query_sha256", "QUERY_DIGEST"),
    ("query_implementation_sha256", "IMPLEMENTATION_DIGEST"),
)
_REQUIRED_TEXT_FIELDS = (
    "revision_id", "attempt_id", "query_attempt_id", "runtime_identity", "model_identity",
)
_SECONDARY_DIGEST_FIELDS = ("startup_sha256", "reservation_sha256")


class PersonalLocalSearchDenied(ValueError):
    """A query-only Personal Local search failed its closed contract."""


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_FIELD")
        result[key] = value
    return result


def _parse_time(value: object) -> datetime:
    if type(value) is not str:
        raise ValueError("TIMESTAMP_TYPE")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("TIMESTAMP_TIMEZONE")
    return parsed.astimezone(timezone.utc)


def _is_digest_str(value: object) -> bool:
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _is_id_str(value: object) -> bool:
    return type(value) is str and _ID.fullmatch(value) is not None


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _parse_authorization_json(raw: bytes) -> dict[str, object]:
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_JSON_INVALID") from exc
    if type(value) is not dict or set(value) != _FIELDS:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_FIELDS_INVALID")
    if canonical_bytes(value) != raw:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_NONCANONICAL")
    return value


def _decode_authorization_dict(raw: bytes, expected_sha256: str) -> dict[str, object]:
    if type(raw) is not bytes or len(raw) > 65536:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_BYTES_INVALID")
    if not _is_digest_str(expected_sha256):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_DIGEST_INVALID")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_DIGEST_MISMATCH")
    return _parse_authorization_json(raw)


def _is_valid_reference(reference: object) -> bool:
    if type(reference) is not str or not reference.strip():
        return False
    return len(reference) <= 512 and not any(ord(ch) < 0x20 for ch in reference)


def _validate_authorization_header(value: dict[str, object]) -> None:
    if value["schema_id"] != "vip.personal-local.search-authorization.v2":
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_SCHEMA_INVALID")
    if value["authorization_mode"] != "DELEGATED_OWNER_AUTHORIZED":
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_MODE_INVALID")
    if not _is_valid_reference(value["authorization_reference"]):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REFERENCE_INVALID")


def _validate_authorization_digests(value: dict[str, object]) -> None:
    for name, label in _PRIMARY_DIGEST_FIELDS:
        if not _is_digest_str(value[name]):
            raise PersonalLocalSearchDenied(f"PERSONAL_LOCAL_SEARCH_{label}_INVALID")


def _validate_authorization_required_texts_and_ids(value: dict[str, object]) -> None:
    for name in _REQUIRED_TEXT_FIELDS:
        if type(value[name]) is not str or not value[name]:
            raise PersonalLocalSearchDenied(f"PERSONAL_LOCAL_SEARCH_{name.upper()}_INVALID")
    if not _is_id_str(value["query_attempt_id"]):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_ATTEMPT_ID_INVALID")
    if not _is_id_str(value["authorization_id"]):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_ID_INVALID")


def _validate_authorization_digests_and_ids(value: dict[str, object]) -> None:
    _validate_authorization_digests(value)
    _validate_authorization_required_texts_and_ids(value)
    for name in _SECONDARY_DIGEST_FIELDS:
        if not _is_digest_str(value[name]):
            raise PersonalLocalSearchDenied(f"PERSONAL_LOCAL_SEARCH_{name.upper()}_INVALID")


def _validate_authorization_expiry(value: dict[str, object]) -> None:
    try:
        issued = _parse_time(value["issued_at"])
        expires = _parse_time(value["expires_at"])
    except (TypeError, ValueError) as exc:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_EXPIRY_INVALID") from exc
    if expires <= issued:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_EXPIRY_INVALID")


def _is_positive_number(value: object) -> bool:
    return type(value) in (int, float) and value > 0


def _validate_authorization_limits_and_expiry(value: dict[str, object]) -> None:
    if not _is_positive_int(value["top_k"]) or type(value["query_budget"]) is not int or value["query_budget"] != 1:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_BUDGET_OR_TOP_K_INVALID")
    if not _is_positive_number(value["max_wall_clock_seconds"]):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_WALL_CLOCK_INVALID")
    if any(not _is_positive_int(value[name]) for name in _RESOURCE_LIMIT_NAMES):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_LIMIT_INVALID")
    _validate_authorization_expiry(value)


@dataclass(frozen=True)
class PersonalLocalSearchAuthorization:
    _raw: bytes
    _value: dict[str, object]
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _AUTH_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_NOT_VERIFIED")

    @classmethod
    def from_canonical_bytes(
        cls,
        raw: bytes,
        *,
        expected_sha256: str,
    ) -> PersonalLocalSearchAuthorization:
        value = _decode_authorization_dict(raw, expected_sha256)
        _validate_authorization_header(value)
        _validate_authorization_digests_and_ids(value)
        _validate_authorization_limits_and_expiry(value)
        return cls(raw, MappingProxyType(value), _AUTH_SEAL)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self._value[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


@dataclass(frozen=True)
class ConsumedSearchAuthorization:
    authorization_sha256: str
    authorization_reference: str
    query_attempt_id: str
    path: Path
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _CONSUMED_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_CONSUMPTION_NOT_VERIFIED")

    def verify(self) -> None:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.path, flags)
            with os.fdopen(fd, "rb") as stream:
                raw = stream.read(65537)
        except OSError as exc:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_MARKER_UNAVAILABLE") from exc
        try:
            marker = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_MARKER_INVALID") from exc
        expected = canonical_bytes({
            "authorization_sha256": self.authorization_sha256,
            "authorization_reference": self.authorization_reference,
            "query_attempt_id": self.query_attempt_id,
            "consumed_at": marker.get("consumed_at") if type(marker) is dict else None,
        })
        if raw != expected:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_MARKER_INVALID")


def _write_consumption_marker(
    state_fd: int,
    filename: str,
    payload: bytes,
) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(filename, flags, 0o600, dir_fd=state_fd)
    except FileExistsError as exc:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REPLAY") from exc
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(fd)
        os.fsync(state_fd)
    finally:
        os.close(fd)


def _open_attempts_dir(root_fd: int, flags_dir: int) -> int:
    try:
        os.mkdir("personal-local-search-attempts", 0o700, dir_fd=root_fd)
    except FileExistsError:
        pass
    return os.open("personal-local-search-attempts", flags_dir, dir_fd=root_fd)


def consume_search_authorization_impl(
    output_root: Path,
    authorization: PersonalLocalSearchAuthorization,
    *,
    now_fn: Callable[[], datetime],
) -> ConsumedSearchAuthorization:
    """Durably consume a one-query authorization outside the sealed generation."""
    if not isinstance(output_root, Path) or type(authorization) is not PersonalLocalSearchAuthorization:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_INPUT_INVALID")
    flags_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        root_fd = os.open(output_root, flags_dir)
    except OSError as exc:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_OUTPUT_ROOT_UNSAFE") from exc
    try:
        state_fd = _open_attempts_dir(root_fd, flags_dir)
        try:
            payload = canonical_bytes({
                "authorization_sha256": authorization.sha256,
                "authorization_reference": authorization.authorization_reference,
                "query_attempt_id": authorization.query_attempt_id,
                "consumed_at": now_fn().isoformat(),
            })
            _write_consumption_marker(state_fd, f"{authorization.query_attempt_id}.json", payload)
        finally:
            os.close(state_fd)
    finally:
        os.close(root_fd)
    marker = output_root / "personal-local-search-attempts" / f"{authorization.query_attempt_id}.json"
    return ConsumedSearchAuthorization(
        authorization_sha256=authorization.sha256,
        authorization_reference=authorization.authorization_reference,
        query_attempt_id=authorization.query_attempt_id,
        path=marker,
        _seal=_CONSUMED_SEAL,
    )
