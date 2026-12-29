"""Shared constants, dataclasses, file reads, and resource/expiry guards for local_v2_session."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import os
from pathlib import Path
import time
from types import SimpleNamespace
from typing import Mapping


_MAX_SESSION_SECONDS = 60.0
_TERMINATION_GRACE_SECONDS = 2.0
_MAX_QUERIES = 3
_MAX_ENCODED_INPUTS = 16
_MAX_RSS_BYTES = 6 * 1024**3
_MAX_MPS_DRIVER_BYTES = 8 * 1024**3
_MAX_TEMP_BYTES = 64 * 1024**2
_MAX_QUERY_CHARS = 16_384
_MAX_TOP_K = 100
_HEX_CHARS = frozenset("0123456789abcdef")


class LocalV2SessionError(ValueError):
    """A supervised local V2 session failed closed."""


def _is_hex_sha256(value: object) -> bool:
    return type(value) is str and len(value) == 64 and all(ch in _HEX_CHARS for ch in value)


def _read_config(raw: bytes, expected_sha256: str) -> bytes:
    if type(raw) is not bytes or not _is_hex_sha256(expected_sha256):
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_IDENTITY_INVALID")
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_DIGEST_MISMATCH")
    return raw


@dataclass(frozen=True)
class _ChildStartup:
    config_bytes: bytes
    expected_config_sha256: str
    local_v2_selected: bool
    test_fixture: bool = False


@dataclass(frozen=True)
class _PrivateModelFreeFixtureContext:
    limits: Mapping[str, int]
    constructor_calls: int
    temp_root: Path
    encoder: object


@dataclass(frozen=True)
class _ProductionContext:
    config: object
    commitment: object
    point_runtime: object
    video_runtime: object
    paths: object
    limits: Mapping[str, int]
    reservation: object
    authority_expires_at: datetime
    exact_query_commitment: object


@dataclass(frozen=True)
class _ResourceContext:
    temp_root: Path
    limits: Mapping[str, int]


def _require_exact_query_commitment(context: _ProductionContext, query: str) -> None:
    commitment = context.exact_query_commitment
    try:
        raw = query.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise LocalV2SessionError("LOCAL_V2_EXACT_QUERY_ENCODING_INVALID") from exc
    digest = hashlib.sha256(b"VIP07:LOCAL-V2-EXACT-QUERY:v1\x00" + raw).hexdigest()
    if (
        getattr(commitment, "schema_id", None) != "vip07.local-v2-exact-query.v1"
        or getattr(commitment, "algorithm", None) != "SHA-256"
        or not hmac.compare_digest(digest, getattr(commitment, "digest", ""))
    ):
        raise LocalV2SessionError("LOCAL_V2_EXACT_QUERY_COMMITMENT_MISMATCH")


def _grant_expiry(proof: object) -> datetime:
    try:
        value = proof.payload.expires_at
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (AttributeError, TypeError, ValueError) as exc:
        raise LocalV2SessionError("LOCAL_V2_AUTHORITY_EXPIRY_INVALID") from exc


def _is_aware_datetime(value: object) -> bool:
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def _minimum_authority_expiry(*proofs: object) -> datetime:
    expiries: list[datetime] = []
    for proof in proofs:
        if hasattr(proof, "valid_until"):
            expiries.append(proof.valid_until)
        if hasattr(proof, "trust_valid_until"):
            expiries.append(proof.trust_valid_until)
        if hasattr(proof, "payload"):
            expiries.append(_grant_expiry(proof))
    if not expiries or not all(_is_aware_datetime(value) for value in expiries):
        raise LocalV2SessionError("LOCAL_V2_AUTHORITY_EXPIRY_INVALID")
    return min(value.astimezone(timezone.utc) for value in expiries)


def _require_production_authority_unexpired(context: _ProductionContext, now: datetime) -> None:
    if not _is_aware_datetime(now) or now.astimezone(timezone.utc) >= context.authority_expires_at:
        raise LocalV2SessionError("LOCAL_V2_AUTHORITY_EXPIRED_DURING_OPERATION")


def _require_construction_deadline(started: float, max_seconds: int, authority_expires_at: datetime) -> None:
    if (
        time.monotonic() - started >= min(_MAX_SESSION_SECONDS, max_seconds)
        or datetime.now(timezone.utc) >= authority_expires_at
    ):
        raise LocalV2SessionError("LOCAL_V2_CONSTRUCTION_DEADLINE_EXCEEDED")


def _sample_context_resources(context: object, started: float) -> object:
    if type(context) is _PrivateModelFreeFixtureContext:
        return SimpleNamespace(peak_rss_bytes=0, mps_driver_bytes=0, temp_bytes=0)
    from .eg2_model_loader import sample_local_mps_resources

    if type(context) is _ResourceContext:
        temp_root = context.temp_root
    elif type(context) is _ProductionContext:
        temp_root = context.config.reservation_root
    else:
        raise LocalV2SessionError("LOCAL_V2_RESOURCE_CONTEXT_INVALID")
    return sample_local_mps_resources(started, temp_root)


def _enforce_sampled_resources(context: object, started: float) -> None:
    """Treat RSS/MPS/temp as measured thresholds and fail closed after observation."""
    snapshot = _sample_context_resources(context, started)
    limits = context.limits
    mps_exceeded = (
        snapshot.mps_driver_bytes is not None
        and snapshot.mps_driver_bytes > limits["max_mps_driver_bytes"]
    )
    if (
        snapshot.peak_rss_bytes > limits["max_rss_bytes"]
        or mps_exceeded
        or snapshot.temp_bytes > limits["max_temp_bytes"]
    ):
        raise LocalV2SessionError("LOCAL_V2_SAMPLED_RESOURCE_LIMIT_EXCEEDED")


def _read_regular_bounded_file(
    path: Path,
    *,
    max_bytes: int,
    unavailable_code: str,
    invalid_code: str,
) -> bytes:
    import stat

    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise LocalV2SessionError(unavailable_code) from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise LocalV2SessionError(invalid_code)
        return stream.read(max_bytes + 1)


def _read_pinned_file(path: object, expected_sha256: str) -> bytes:
    if not isinstance(path, Path) or not path.is_absolute():
        raise LocalV2SessionError("LOCAL_V2_PINNED_PATH_INVALID")
    raw = _read_regular_bounded_file(
        path,
        max_bytes=64 * 1024 * 1024,
        unavailable_code="LOCAL_V2_PINNED_FILE_UNAVAILABLE",
        invalid_code="LOCAL_V2_PINNED_FILE_INVALID",
    )
    if len(raw) > 64 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise LocalV2SessionError("LOCAL_V2_PINNED_FILE_DIGEST_MISMATCH")
    return raw


def _read_local_config_path(path: Path, digest: str) -> bytes:
    if not _is_hex_sha256(digest):
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_DIGEST_INVALID")
    raw = _read_regular_bounded_file(
        path,
        max_bytes=1024 * 1024,
        unavailable_code="LOCAL_V2_STARTUP_CONFIG_UNAVAILABLE",
        invalid_code="LOCAL_V2_STARTUP_CONFIG_INVALID",
    )
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != digest:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_DIGEST_MISMATCH")
    return raw
