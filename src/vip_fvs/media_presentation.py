"""Fail-closed admitted access to prepared stills for the UI-04 local path."""
from __future__ import annotations

import base64
from collections.abc import Sequence
import contextvars
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import threading
import time
from typing import Any
import weakref

from gate0.canonical_json import canonical_bytes
from .media_presentation_contracts import MediaSample, MediaScope, MediaState, SourceKey, choose_cover


class MediaPresentationDenied(ValueError):
    pass


_AUTHORITY_SEAL = object()
_ACTIVE_AUTHORITY: contextvars.ContextVar[object | None] = contextvars.ContextVar("vip_media_authority", default=None)
_PROJECTION_CAPTURE: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "vip_media_projection_capture", default=None,
)
_ISSUED_AUTHORITIES: dict[int, weakref.ReferenceType[VerifiedMediaPresentationAuthority]] = {}


def _root_identity(path: Path) -> tuple[int, int]:
    if not path.is_absolute() or any(part in {".", ".."} for part in path.parts):
        raise MediaPresentationDenied("MEDIA_ROOT_INVALID")
    current = Path("/")
    try:
        for part in path.parts[1:]:
            current = current / part
            info = os.lstat(current)
            if stat.S_ISLNK(info.st_mode):
                raise MediaPresentationDenied("MEDIA_ROOT_SYMLINK")
        info = os.stat(path, follow_symlinks=False)
    except OSError as exc:
        raise MediaPresentationDenied("MEDIA_ROOT_UNAVAILABLE") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise MediaPresentationDenied("MEDIA_ROOT_INVALID")
    return info.st_dev, info.st_ino


@dataclass(frozen=True)
class VerifiedMediaPresentationAuthority:
    workload: object
    source_key: SourceKey
    prepared_root: str
    prepared_identity: tuple[int, int]
    cache_root: str
    cache_identity: tuple[int, int]
    startup_identity_sha256: str
    completion_sha256: str
    terminal_record_sha256: str
    expires_at: float
    evidence_domain: str
    profiles: tuple[str, ...]
    allowed_operations: tuple[str, ...]
    status_snapshot_sha256: str
    max_encoded_bytes: int
    max_decoded_pixels: int
    max_parent_bytes: int
    max_decode_tasks: int
    decode_semaphore: threading.BoundedSemaphore
    grant_operations: tuple[str, ...] | None
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _AUTHORITY_SEAL:
            raise TypeError("media authority is verifier-issued")


_READ_MEDIA_OPERATIONS = ("MANIFEST", "READ_DERIVATIVE", "SUMMARY")
_PUBLISH_MEDIA_OPERATION = "PUBLISH_DERIVATIVE"
_PUBLISH_INPUT_READ_OPERATION = "READ_SAMPLE"
_MEDIA_RETENTION_SCOPE = "MEDIA_PRESENTATION_LOCAL"


def _operations_for_media_grant(operations: tuple[str, ...]) -> tuple[str, ...]:
    from .source_authority.contracts import GrantContractError

    if operations == ("MEDIA_PRESENTATION_READ",):
        return _READ_MEDIA_OPERATIONS
    if operations == ("MEDIA_DERIVATIVE_PUBLISH", "MEDIA_PRESENTATION_READ"):
        return (*_READ_MEDIA_OPERATIONS, _PUBLISH_INPUT_READ_OPERATION, _PUBLISH_MEDIA_OPERATION)
    if operations == ("MEDIA_DERIVATIVE_PUBLISH",):
        raise MediaPresentationDenied("MEDIA_GRANT_READ_PERMISSION_REQUIRED")
    raise GrantContractError("unsupported media presentation operation set")


def _synthetic_status_snapshot_sha256(*, startup_identity_sha256: str, completion_sha256: str,
                                      terminal_record_sha256: str, expires_at: float) -> str:
    return hashlib.sha256(canonical_bytes({
        "fixture_id": "vip-ui04-synthetic-media-status.v1", "state": "ACTIVE",
        "startup_identity_sha256": startup_identity_sha256,
        "completion_sha256": completion_sha256, "terminal_record_sha256": terminal_record_sha256,
        "expires_at": expires_at,
    })).hexdigest()


def _register_authority(authority: VerifiedMediaPresentationAuthority) -> None:
    authority_id = id(authority)
    _ISSUED_AUTHORITIES[authority_id] = weakref.ref(
        authority, lambda _ref, key=authority_id: _ISSUED_AUTHORITIES.pop(key, None))


def _issue_synthetic_fixture_authority_for_test(*, workload: object, prepared_artifact_root: Path,
        derivative_cache_root: Path, catalog_manifest: object,
        expires_at: float | None = None) -> VerifiedMediaPresentationAuthority:
    """Test fixture issuer. It accepts only the ordinary workload verifier's sealed result."""
    from .ordinary_v2_build import OrdinaryV2PreparedWorkload, _PREPARED_WORKLOAD_SEAL
    if (type(workload) is not OrdinaryV2PreparedWorkload or workload._seal is not _PREPARED_WORKLOAD_SEAL
            or workload.video_build_spec.qualification_mode != "SYNTHETIC"):
        raise MediaPresentationDenied("MEDIA_SYNTHETIC_WORKLOAD_NOT_VERIFIED")
    manifest = workload.manifest
    inventory = manifest["declared_inventory"]
    if len(inventory) != 1 or len(manifest["windows"]) != 1:
        raise MediaPresentationDenied("MEDIA_FIXTURE_SCOPE_AMBIGUOUS")
    from .reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from .source_adapter import (MultiSourceManifest, _canonical_manifest_bytes,
                                 _manifest_body)
    if (type(catalog_manifest) is not MultiSourceManifest
            or catalog_manifest.schema_version != MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
            or len(catalog_manifest.entries) != 1):
        raise MediaPresentationDenied("MEDIA_CATALOG_MANIFEST_INVALID")
    expected_manifest_digest = hashlib.sha256(_canonical_manifest_bytes(
        _manifest_body(catalog_manifest.entries, schema_version=catalog_manifest.schema_version)
    )).hexdigest()
    if catalog_manifest.manifest_digest != expected_manifest_digest:
        raise MediaPresentationDenied("MEDIA_CATALOG_MANIFEST_DIGEST_MISMATCH")
    entry = catalog_manifest.entries[0]
    window = manifest["windows"][0]["window"]
    occurrence = inventory[0].get("occurrence_id")
    source = manifest["source_identity"]
    expected_coverage = manifest["video_build_spec"]["expected_coverage"]
    coverage_bindings = (expected_coverage[0].get("occurrence_bindings", [])
                         if len(expected_coverage) == 1 else [])
    if (len(coverage_bindings) != 1
            or coverage_bindings[0].get("occurrence_id") != occurrence
            or coverage_bindings[0].get("source_revision_id") != source["source_revision_id"]
            or expected_coverage[0].get("source_sha256") != source["source_sha256"]
            or expected_coverage[0].get("stream_index") != window["stream_index"]
            or expected_coverage[0].get("timebase_num") != window["timebase_num"]
            or expected_coverage[0].get("timebase_den") != window["timebase_den"]
            or entry.occurrence_id != occurrence
            or entry.occurrence_identity_state != "VERIFIED"
            or entry.revision_id != source["source_revision_id"]
            or entry.source_sha256 != source["source_sha256"]
            or entry.selected_stream_index != window["stream_index"]):
        raise MediaPresentationDenied("MEDIA_CATALOG_SOURCE_BINDING_MISMATCH")
    source_key = SourceKey(catalog_manifest.manifest_digest, occurrence, source["source_revision_id"],
                           source["source_sha256"], window["stream_index"])
    if (any(part == ".." for part in Path(prepared_artifact_root).parts)
            or any(part == ".." for part in Path(derivative_cache_root).parts)):
        raise MediaPresentationDenied("MEDIA_ROOT_INVALID")
    prepared = Path(os.path.abspath(prepared_artifact_root))
    cache = Path(os.path.abspath(derivative_cache_root))
    prepared_identity = _root_identity(prepared)
    cache_identity = _root_identity(cache)
    if prepared == cache or prepared_identity == cache_identity:
        raise MediaPresentationDenied("MEDIA_ROOTS_NOT_SEPARATE")
    expiry = float(int(time.time() + 300)) if expires_at is None else expires_at
    if type(expiry) not in (int, float) or not math.isfinite(expiry):
        raise MediaPresentationDenied("MEDIA_RETENTION_INVALID")
    if expiry > time.time() + 300:
        raise MediaPresentationDenied("MEDIA_RETENTION_EXCEEDS_FIXTURE_POLICY")
    startup_identity_sha256 = hashlib.sha256(canonical_bytes({"fixture_id": "vip-ui04-t2-synthetic-startup.v1",
        "workload_sha256": workload.sha256, "pts_timebase_sha256": workload.pts_timebase_evidence_sha256,
        "source_key": source_key.to_dict(), "prepared_root_identity": prepared_identity,
        "cache_root_identity": cache_identity})).hexdigest()
    completion_sha256 = hashlib.sha256(canonical_bytes({"fixture_id": "vip-ui04-t2-synthetic-completion.v1",
        "state": "SUCCEEDED", "startup_identity_sha256": startup_identity_sha256,
        "workload_sha256": workload.sha256, "pts_timebase_sha256": workload.pts_timebase_evidence_sha256})).hexdigest()
    terminal_record_sha256 = hashlib.sha256(canonical_bytes({"fixture_id": "vip-ui04-t2-synthetic-terminal.v1",
        "state": "SUCCEEDED", "startup_identity_sha256": startup_identity_sha256,
        "completion_sha256": completion_sha256, "expires_at": float(expiry)})).hexdigest()
    from .media_derivatives import _MAX_BYTES, _MAX_DECODE_TASKS, _MAX_PARENT_BYTES, _MAX_PIXELS
    caps = {"max_encoded_bytes": _MAX_BYTES, "max_decoded_pixels": _MAX_PIXELS,
            "max_parent_bytes": _MAX_PARENT_BYTES, "max_decode_tasks": _MAX_DECODE_TASKS}
    status_snapshot_sha256 = _synthetic_status_snapshot_sha256(
        startup_identity_sha256=startup_identity_sha256, completion_sha256=completion_sha256,
        terminal_record_sha256=terminal_record_sha256, expires_at=float(expiry))
    authority = VerifiedMediaPresentationAuthority(
        workload, source_key, str(prepared), prepared_identity, str(cache), cache_identity,
        startup_identity_sha256, completion_sha256, terminal_record_sha256, float(expiry),
        "SYNTHETIC_FIXTURE", ("CARD", "SELECTED"),
        ("MANIFEST", "READ_SAMPLE", "PUBLISH_DERIVATIVE", "READ_DERIVATIVE", "SUMMARY"),
        status_snapshot_sha256,
        caps["max_encoded_bytes"], caps["max_decoded_pixels"], caps["max_parent_bytes"],
        caps["max_decode_tasks"], threading.BoundedSemaphore(caps["max_decode_tasks"]),
        None, _AUTHORITY_SEAL)
    _register_authority(authority)
    return authority


def _scope_bound_to_synthetic_authority(authority: VerifiedMediaPresentationAuthority, grant_scope: object):
    from .source_authority.contracts import MediaPresentationScope
    if type(grant_scope) is not MediaPresentationScope:
        raise MediaPresentationDenied("MEDIA_GRANT_SCOPE_INVALID")
    manifest = authority.workload.manifest
    source = manifest["source_identity"]
    windows = manifest["windows"]
    expected = MediaPresentationScope(
        schema_id="vip_fvs.media-presentation.v1",
        occurrence_id=authority.source_key.occurrence_id,
        startup_identity_sha256=authority.startup_identity_sha256,
        completion_sha256=authority.completion_sha256,
        terminal_commitment_sha256=authority.terminal_record_sha256,
        workload_sha256=authority.workload.sha256,
        pts_timebase_evidence_sha256=authority.workload.pts_timebase_evidence_sha256,
        source_id=source["source_id"], source_revision=source["source_revision_id"],
        source_sha256=authority.source_key.source_sha256,
        stream_index=authority.source_key.stream_index,
        window_fingerprints=tuple(row["window_fingerprint"] for row in windows),
        prepared_frame_ids=tuple(frame["frame_id"] for row in windows for frame in row["frames"]),
        prepared_root=authority.prepared_root, prepared_root_device=authority.prepared_identity[0],
        prepared_root_inode=authority.prepared_identity[1], derivative_cache_root=authority.cache_root,
        derivative_cache_root_device=authority.cache_identity[0], derivative_cache_root_inode=authority.cache_identity[1],
        status_snapshot_sha256=authority.status_snapshot_sha256, profiles=grant_scope.profiles,
        max_encoded_bytes=grant_scope.max_encoded_bytes,
        max_decoded_pixels=grant_scope.max_decoded_pixels,
        max_parent_bytes=grant_scope.max_parent_bytes, max_decode_tasks=grant_scope.max_decode_tasks,
        evidence_domain="SYNTHETIC_FIXTURE",
    )
    if expected != grant_scope:
        raise MediaPresentationDenied("MEDIA_GRANT_SCOPE_MISMATCH")
    return expected


def _load_synthetic_media_presentation_grant_for_test(*, authority: object,
        grant_envelope_bytes: bytes, trust_store: object, now: str | datetime | None = None) -> MediaPresentationService:
    """Bind an authenticated test grant to independently admitted synthetic fixture evidence."""
    from .source_authority.contracts import (
        ExpectedGrantScope, GrantContractError, MediaPresentationScope, parse_envelope,
    )
    from .source_authority.verify import verify_grant

    base = _validate_authority(authority, purpose="MANIFEST")
    if base.grant_operations is not None:
        raise MediaPresentationDenied("MEDIA_AUTHORITY_ALREADY_GRANT_BOUND")
    if type(grant_envelope_bytes) is not bytes:
        raise MediaPresentationDenied("MEDIA_GRANT_INVALID")
    try:
        parsed = parse_envelope(grant_envelope_bytes)
    except (GrantContractError, TypeError, ValueError) as exc:
        raise MediaPresentationDenied("MEDIA_GRANT_INVALID") from exc
    payload = parsed.payload
    if (payload.purpose != "MEDIA_PRESENTATION" or type(payload.scope) is not MediaPresentationScope
            or payload.scope.evidence_domain != "SYNTHETIC_FIXTURE"):
        raise MediaPresentationDenied("MEDIA_REAL_AUTHORITY_UNAVAILABLE")
    try:
        expiry = datetime.strptime(payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError) as exc:
        raise MediaPresentationDenied("MEDIA_GRANT_INVALID") from exc
    if expiry != base.expires_at:
        raise MediaPresentationDenied("MEDIA_GRANT_SCOPE_MISMATCH")
    expected_scope = _scope_bound_to_synthetic_authority(base, payload.scope)
    expected = ExpectedGrantScope(
        purpose="MEDIA_PRESENTATION", operations=payload.operations,
        artifact_types=("media_presentation",), retention_scope=_MEDIA_RETENTION_SCOPE,
        scope=expected_scope,
    )
    verification_time = now if now is not None else datetime.now(timezone.utc)
    try:
        verified = verify_grant(grant_envelope_bytes, trust_store, verification_time, expected)
    except Exception as exc:
        raise MediaPresentationDenied("MEDIA_GRANT_VERIFICATION_FAILED") from exc
    if (verified.signature_verified is not True
            or verified.authority_status != "UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER"
            or verified.revocation_checked is not False):
        raise MediaPresentationDenied("MEDIA_REAL_AUTHORITY_UNAVAILABLE")
    try:
        permitted = _operations_for_media_grant(verified.payload.operations)
    except (GrantContractError, MediaPresentationDenied) as exc:
        raise MediaPresentationDenied(str(exc)) from exc
    granted = verified.payload.scope
    from .media_derivatives import _MAX_BYTES, _MAX_DECODE_TASKS, _MAX_PARENT_BYTES, _MAX_PIXELS
    if (granted.max_encoded_bytes > _MAX_BYTES or granted.max_decoded_pixels > _MAX_PIXELS
            or granted.max_parent_bytes > _MAX_PARENT_BYTES or granted.max_decode_tasks > _MAX_DECODE_TASKS
            or granted.max_encoded_bytes > base.max_encoded_bytes
            or granted.max_decoded_pixels > base.max_decoded_pixels
            or granted.max_parent_bytes > base.max_parent_bytes
            or granted.max_decode_tasks > base.max_decode_tasks
            or set(granted.profiles) - set(base.profiles)):
        raise MediaPresentationDenied("MEDIA_GRANT_RESOURCE_LIMIT_INVALID")
    admitted = replace(
        base, profiles=granted.profiles, allowed_operations=permitted,
        max_encoded_bytes=granted.max_encoded_bytes, max_decoded_pixels=granted.max_decoded_pixels,
        max_parent_bytes=granted.max_parent_bytes, max_decode_tasks=granted.max_decode_tasks,
        decode_semaphore=threading.BoundedSemaphore(granted.max_decode_tasks),
        grant_operations=verified.payload.operations,
    )
    _register_authority(admitted)
    return MediaPresentationService(admitted)


def _validate_authority(authority: object, *, purpose: str) -> VerifiedMediaPresentationAuthority:
    issued_ref = _ISSUED_AUTHORITIES.get(id(authority))
    if (type(authority) is not VerifiedMediaPresentationAuthority or authority._seal is not _AUTHORITY_SEAL
            or issued_ref is None or issued_ref() is not authority):
        raise MediaPresentationDenied("MEDIA_AUTHORITY_UNVERIFIED")
    if authority.evidence_domain != "SYNTHETIC_FIXTURE" or purpose not in authority.allowed_operations:
        raise MediaPresentationDenied("MEDIA_AUTHORITY_OPERATION_DENIED")
    if authority.grant_operations is not None:
        try:
            expected_operations = _operations_for_media_grant(authority.grant_operations)
        except (ValueError, TypeError) as exc:
            raise MediaPresentationDenied("MEDIA_AUTHORITY_OPERATION_DENIED") from exc
        if expected_operations != authority.allowed_operations:
            raise MediaPresentationDenied("MEDIA_AUTHORITY_OPERATION_DENIED")
    if (authority.status_snapshot_sha256 != _synthetic_status_snapshot_sha256(
            startup_identity_sha256=authority.startup_identity_sha256,
            completion_sha256=authority.completion_sha256,
            terminal_record_sha256=authority.terminal_record_sha256,
            expires_at=authority.expires_at)):
        raise MediaPresentationDenied("MEDIA_AUTHORITY_STATUS_INVALID")
    if (type(authority.max_encoded_bytes) is not int or type(authority.max_decoded_pixels) is not int
            or type(authority.max_parent_bytes) is not int or type(authority.max_decode_tasks) is not int
            or not 1 <= authority.max_encoded_bytes <= 40_960
            or not 1 <= authority.max_decoded_pixels <= 1_000_000
            or not 1 <= authority.max_parent_bytes <= 20 * 1024 * 1024
            or not 1 <= authority.max_decode_tasks <= 2):
        raise MediaPresentationDenied("MEDIA_RESOURCE_LIMIT_INVALID")
    if time.time() >= authority.expires_at:
        raise MediaPresentationDenied("MEDIA_AUTHORITY_EXPIRED")
    if (_root_identity(Path(authority.prepared_root)) != authority.prepared_identity
            or _root_identity(Path(authority.cache_root)) != authority.cache_identity):
        raise MediaPresentationDenied("MEDIA_ROOT_IDENTITY_CHANGED")
    return authority


def _open_admitted_root(authority: VerifiedMediaPresentationAuthority, kind: str) -> int:
    import errno
    import sys
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    if kind == "prepared":
        path, expected = Path(authority.prepared_root), authority.prepared_identity
    elif kind == "cache":
        path, expected = Path(authority.cache_root), authority.cache_identity
    else:
        raise MediaPresentationDenied("MEDIA_ROOT_KIND_INVALID")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = -1
    try:
        try:
            fd = os.open("/", flags)
            for part in path.parts[1:]:
                next_fd = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = next_fd
        except OSError as exc:
            if fd >= 0:
                os.close(fd)
                fd = -1
            if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
                fd, _ = open_directory_sandbox_fallback_darwin(path.parts, flags=flags)
            else:
                raise
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) != expected:
            raise MediaPresentationDenied("MEDIA_ROOT_IDENTITY_CHANGED")
        opened, fd = fd, -1
        return opened
    finally:
        if fd >= 0:
            os.close(fd)


def load_media_presentation(config_raw: bytes, *, expected_sha256: str,
                            authority: VerifiedMediaPresentationAuthority) -> MediaPresentationService:
    if (type(config_raw) is not bytes or type(expected_sha256) is not str
            or hashlib.sha256(config_raw).hexdigest() != expected_sha256):
        raise MediaPresentationDenied("MEDIA_CONFIG_DIGEST_MISMATCH")
    try:
        config = json.loads(config_raw.decode("utf-8"))
        if type(config) is not dict or canonical_bytes(config) != config_raw or set(config) != {
            "schema_id", "prepared_artifact_root", "derivative_cache_root", "workload_raw_b64",
            "expected_workload_sha256", "expected_pts_timebase_evidence_sha256",
            "startup_identity_sha256", "completion_sha256", "terminal_record_sha256",
            "evidence_domain", "allowed_profiles", "expires_at"}:
            raise ValueError
        if config["schema_id"] != "vip-ui04-media-presentation-config.v1":
            raise ValueError
        for field in ("prepared_artifact_root", "derivative_cache_root"):
            if type(config[field]) is not str or not Path(config[field]).is_absolute() or ".." in Path(config[field]).parts:
                raise ValueError
        for field in ("expected_workload_sha256", "expected_pts_timebase_evidence_sha256",
                      "startup_identity_sha256", "completion_sha256", "terminal_record_sha256"):
            value = config[field]
            if type(value) is not str or len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
                raise ValueError
        if (type(config["allowed_profiles"]) is not list or any(type(item) is not str for item in config["allowed_profiles"])
                or type(config["evidence_domain"]) is not str
                or type(config["expires_at"]) not in (int, float) or not math.isfinite(config["expires_at"])):
            raise ValueError
        raw = base64.b64decode(config["workload_raw_b64"], validate=True)
        from .ordinary_v2_build import load_ordinary_v2_prepared_workload
        workload = load_ordinary_v2_prepared_workload(raw,
            expected_workload_sha256=config["expected_workload_sha256"],
            expected_pts_timebase_evidence_sha256=config["expected_pts_timebase_evidence_sha256"])
    except Exception as exc:
        raise MediaPresentationDenied("MEDIA_CONFIG_INVALID") from exc
    verified = _validate_authority(authority, purpose="MANIFEST")
    if (workload.sha256 != verified.workload.sha256 or workload.pts_timebase_evidence_sha256 != verified.workload.pts_timebase_evidence_sha256
            or os.path.abspath(config["prepared_artifact_root"]) != verified.prepared_root
            or os.path.abspath(config["derivative_cache_root"]) != verified.cache_root
            or config["startup_identity_sha256"] != verified.startup_identity_sha256
            or config["completion_sha256"] != verified.completion_sha256
            or config["terminal_record_sha256"] != verified.terminal_record_sha256
            or config["evidence_domain"] != verified.evidence_domain
            or tuple(config["allowed_profiles"]) != verified.profiles
            or config["expires_at"] != verified.expires_at):
        raise MediaPresentationDenied("MEDIA_AUTHORITY_CONFIG_MISMATCH")
    return MediaPresentationService(verified)


def read_verified_prepared_sample(workload: object, artifact_root: Path, frame_id: str, scope: MediaScope) -> bytes:
    authority = _ACTIVE_AUTHORITY.get()
    if (type(authority) is not VerifiedMediaPresentationAuthority or authority.workload is not workload
            or not _scope_matches_any(scope, authority) or type(frame_id) is not str):
        raise MediaPresentationDenied("MEDIA_SAMPLE_NOT_ADMITTED")
    authority = _validate_authority(authority, purpose="READ_SAMPLE")
    if Path(artifact_root).absolute() != Path(authority.prepared_root):
        raise MediaPresentationDenied("MEDIA_PREPARED_ROOT_MISMATCH")
    rows = workload.manifest["windows"]
    for row in rows:
        w = row["window"]
        if not _scope_matches_window(scope, authority.source_key, row):
            continue
        for frame in row["frames"]:
            if frame["frame_id"] != frame_id:
                continue
            try:
                root_fd = _open_admitted_root(authority, "prepared")
                try:
                    from .ordinary_v2_build import _read_prepared_artifact
                    raw = _read_prepared_artifact(root_fd, frame["artifact_locator"],
                        expected_bytes=frame["byte_length"], max_bytes=min(20 * 1024 * 1024,
                                                                            authority.max_parent_bytes))
                finally:
                    os.close(root_fd)
            except Exception as exc:
                raise MediaPresentationDenied("MEDIA_SAMPLE_UNAVAILABLE") from exc
            if hashlib.sha256(raw).hexdigest() != frame["artifact_sha256"]:
                raise MediaPresentationDenied("MEDIA_SAMPLE_DIGEST_MISMATCH")
            _validate_authority(authority, purpose="READ_SAMPLE")
            return raw
    raise MediaPresentationDenied("MEDIA_SAMPLE_OUT_OF_SCOPE")


def _scope_matches_window(scope: MediaScope, source_key: SourceKey, row: dict[str, Any]) -> bool:
    if type(scope) is not MediaScope:
        return False
    if scope.kind == "SOURCE":
        return scope.source == source_key
    if scope.kind == "WINDOW" and scope.hit is not None:
        hit, window = scope.hit, row["window"]
        return (hit.source_sha256 == source_key.source_sha256 and hit.occurrence_id == source_key.occurrence_id
            and hit.source_revision_id == source_key.source_revision_id and hit.stream_index == window["stream_index"]
            and hit.window_fingerprint == row["window_fingerprint"] and hit.start_pts == window["start_pts"]
            and hit.end_pts_exclusive == window["end_pts_exclusive"] and hit.timebase_num == window["timebase_num"]
            and hit.timebase_den == window["timebase_den"])
    return False


def _build_frame_indexes(
    authority: VerifiedMediaPresentationAuthority,
) -> tuple[
    dict[str, tuple[dict[str, Any], dict[str, Any]]],
    dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]],
]:
    by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    by_window: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] = {}
    for row in authority.workload.manifest["windows"]:
        window_fp = row["window_fingerprint"]
        for frame in row["frames"]:
            by_id.setdefault(frame["frame_id"], (row, frame))
            by_window.setdefault((window_fp, frame["frame_id"]), (row, frame))
    return by_id, by_window


def _compute_parent_commitment(
    authority: VerifiedMediaPresentationAuthority,
    row: dict[str, Any],
    frame: dict[str, Any],
    source_dict: dict[str, Any],
) -> str:
    return hashlib.sha256(canonical_bytes({
        "source": source_dict,
        "window": row["window_fingerprint"],
        "frame": frame,
        "workload": authority.workload.sha256,
        "pts_timebase": authority.workload.pts_timebase_evidence_sha256,
    })).hexdigest()


def _index_catalog_entries(
    entries: dict[str, Any],
    source_dict: dict[str, Any],
) -> dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]]:
    index: dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]] = {}
    for key, entry in entries.items():
        if type(entry) is not dict or entry.get("source") != source_dict:
            continue
        lookup_key = (
            entry.get("window"),
            entry.get("sample_id"),
            entry.get("parent_commitment_sha256"),
            entry.get("profile"),
        )
        if all(type(part) is str for part in lookup_key):
            index.setdefault(lookup_key, []).append((key, entry))
    return index


_REQUIRED_SAMPLE_ENTRY_FIELDS = (
    "artifact_sha256", "byte_length", "width", "height", "mime", "render",
    "relative_path", "evidence_domain", "expires_at",
)


def _is_hex_sha256(value: object) -> bool:
    return type(value) is str and len(value) == 64 and all(ch in "0123456789abcdef" for ch in value)


def _entry_dimensions_valid(
    authority: VerifiedMediaPresentationAuthority,
    entry: dict[str, Any],
    profile: str,
) -> bool:
    from .media_derivatives import _profile_allows_dimensions
    width, height = entry["width"], entry["height"]
    if not _profile_allows_dimensions(profile, width, height):
        return False
    return width * height <= authority.max_decoded_pixels


def _is_ready_catalog_entry(
    authority: VerifiedMediaPresentationAuthority,
    derivative_id: str,
    entry: dict[str, Any],
    identity_base: dict[str, Any],
) -> bool:
    if not all(key in entry for key in _REQUIRED_SAMPLE_ENTRY_FIELDS):
        return False
    render = {key: entry[key] for key in ("mime", "width", "height", "artifact_sha256")}
    expected_id = hashlib.sha256(canonical_bytes({**identity_base, "render": render})).hexdigest()
    checks = (
        _is_hex_sha256(entry["artifact_sha256"]),
        derivative_id == expected_id,
        entry["render"] == render,
        entry["relative_path"] == f"{expected_id}.jpg",
        entry["evidence_domain"] == authority.evidence_domain,
        entry["expires_at"] == authority.expires_at,
        type(entry["byte_length"]) is int and 0 < entry["byte_length"] <= authority.max_encoded_bytes,
        entry["mime"] == "image/jpeg",
        _entry_dimensions_valid(authority, entry, identity_base["profile"]),
    )
    return all(checks)


@dataclass(frozen=True)
class MediaPresentationService:
    authority: VerifiedMediaPresentationAuthority

    @property
    def source_key(self) -> SourceKey:
        return self.authority.source_key

    @property
    def default_scope(self) -> MediaScope:
        return MediaScope("SOURCE", source=self.source_key)

    @property
    def prepared_artifact_root(self) -> str:
        return self.authority.prepared_root

    def _manifest_projection(self, scope: MediaScope) -> tuple[list[dict[str, object]], str]:
        authority = _validate_authority(self.authority, purpose="MANIFEST")
        if (type(scope) is not MediaScope or scope.kind == "RETAINED_WINDOW"
                or not _scope_matches_any(scope, authority)):
            raise MediaPresentationDenied("MEDIA_SCOPE_MISMATCH")
        from .media_derivatives import _catalog
        _path, catalog = _catalog(authority)
        source_dict = authority.source_key.to_dict()
        by_id, by_window = _build_frame_indexes(authority)
        catalog_index = _index_catalog_entries(catalog["entries"], source_dict)
        capture = _PROJECTION_CAPTURE.get()
        if capture is not None:
            capture["entries"] = catalog["entries"]
            capture["frame_index"] = by_window
        samples: list[dict[str, object]] = []
        for window in authority.workload.manifest["windows"]:
            if not _scope_matches_window(scope, authority.source_key, window):
                continue
            win = window["window"]
            window_fp = window["window_fingerprint"]
            for frame in window["frames"]:
                parent_row, parent_frame = by_id[frame["frame_id"]]
                parent = _compute_parent_commitment(authority, parent_row, parent_frame, source_dict)
                for profile in authority.profiles:
                    matches = catalog_index.get((window_fp, frame["frame_id"], parent, profile), ())
                    if len(matches) > 1:
                        raise MediaPresentationDenied("MEDIA_CATALOG_RENDITION_AMBIGUOUS")
                    derivative_id, entry = matches[0] if matches else (None, None)
                    identity_base = {
                        "source": source_dict, "window": window_fp,
                        "sample_id": frame["frame_id"], "parent_commitment_sha256": parent,
                        "profile": profile,
                    }
                    ready = (entry is not None
                             and _is_ready_catalog_entry(authority, derivative_id, entry, identity_base))
                    samples.append(MediaSample(
                        sample_id=frame["frame_id"], pts=frame["pts"], timebase_num=win["timebase_num"],
                        timebase_den=win["timebase_den"], timing_basis="SOURCE_NATIVE_PTS",
                        requested_position=None, media_state=MediaState.READY if ready else MediaState.MISSING,
                        derivative_id=derivative_id if ready else None,
                        profile=profile, artifact_sha256=entry["artifact_sha256"] if ready else None,
                        mime=entry["mime"] if ready else None, byte_length=entry["byte_length"] if ready else None,
                        width=entry["width"] if ready else None, height=entry["height"] if ready else None,
                        parent_commitment_sha256=parent,
                    ).to_dict())
        samples.sort(key=lambda row: (row["pts"], row["sample_id"], 0 if row["profile"] == "CARD" else 1))
        commitment = hashlib.sha256(canonical_bytes({"scope": scope.to_dict(), "samples": samples})).hexdigest()
        return samples, commitment

    def manifest(self, scope: MediaScope, limit: int, offset: int) -> dict[str, object]:
        _validate_authority(self.authority, purpose="MANIFEST")
        if type(limit) is not int or not 1 <= limit <= 8 or type(offset) is not int or offset < 0:
            raise MediaPresentationDenied("MEDIA_PAGE_INVALID")
        rows, commitment = self._manifest_projection(scope)
        page = rows[offset:offset + limit]
        next_offset = offset + len(page) if offset + len(page) < len(rows) else None
        _validate_authority(self.authority, purpose="MANIFEST")
        return {"scope": scope.to_dict(), "samples": page, "manifest_commitment_sha256": commitment,
                "physical_sample_count": len({row["sample_id"] for row in rows}),
                "rendition_count": len(rows), "limit": limit, "offset": offset, "next_offset": next_offset}

    def parent_commitment(self, frame_id: str) -> str:
        authority = _validate_authority(self.authority, purpose="MANIFEST")
        by_id, _by_window = _build_frame_indexes(authority)
        located = by_id.get(frame_id)
        if located is None:
            raise MediaPresentationDenied("MEDIA_SAMPLE_UNKNOWN")
        row, frame = located
        return _compute_parent_commitment(authority, row, frame, authority.source_key.to_dict())

    def card_cover(self, scope: MediaScope) -> dict[str, object]:
        rows, commitment = self._manifest_projection(scope)
        eligible = tuple(MediaSample.from_dict(row) for row in rows
                         if row["profile"] == "CARD" and row["media_state"] == MediaState.READY.value)
        cover = choose_cover(eligible)
        if cover is None:
            raise MediaPresentationDenied("MEDIA_SAMPLE_UNAVAILABLE")
        return self.image(scope, cover.sample_id, cover.profile, commitment)

    def _project_with_capture(self, scope: MediaScope) -> tuple[list[dict[str, object]], str, dict[str, Any]]:
        capture: dict[str, Any] = {}
        token = _PROJECTION_CAPTURE.set(capture)
        try:
            rows, commitment = self._manifest_projection(scope)
        finally:
            _PROJECTION_CAPTURE.reset(token)
        return rows, commitment, capture

    def _deliver_matched_sample(
        self,
        scope: MediaScope,
        match: dict[str, object],
        commitment: str,
        capture: dict[str, Any],
    ) -> dict[str, object]:
        from .media_derivatives import ReadDerivativeContext, read_derivative
        derivative_id = match["derivative_id"]
        entries = capture.get("entries")
        context = ReadDerivativeContext(
            catalog_entry=entries.get(derivative_id) if type(entries) is dict else None,
            frame_index=capture.get("frame_index"),
        )
        raw = read_derivative(self.authority, derivative_id, scope, context)
        return {
            "scope": scope.to_dict(),
            "sample": match,
            "manifest_commitment_sha256": commitment,
            "image_bytes": raw,
            "artifact_sha256": hashlib.sha256(raw).hexdigest(),
        }

    def image(self, scope: MediaScope, sample_id: str, profile: str,
              expected_manifest_commitment_sha256: str) -> dict[str, object]:
        authority = _validate_authority(self.authority, purpose="READ_DERIVATIVE")
        if not _scope_matches_any(scope, authority):
            raise MediaPresentationDenied("MEDIA_SCOPE_MISMATCH")
        rows, commitment, capture = self._project_with_capture(scope)
        if commitment != expected_manifest_commitment_sha256:
            raise MediaPresentationDenied("MEDIA_MANIFEST_COMMITMENT_MISMATCH")
        matches = [row for row in rows if row["sample_id"] == sample_id and row["profile"] == profile]
        if len(matches) != 1 or matches[0]["media_state"] != MediaState.READY.value:
            raise MediaPresentationDenied("MEDIA_RENDITION_UNAVAILABLE")
        return self._deliver_matched_sample(scope, matches[0], commitment, capture)

    def image_by_derivative_id(self, scope: MediaScope, derivative_id: str) -> dict[str, object]:
        authority = _validate_authority(self.authority, purpose="READ_DERIVATIVE")
        if not _scope_matches_any(scope, authority):
            raise MediaPresentationDenied("MEDIA_SCOPE_MISMATCH")
        if type(derivative_id) is not str or not derivative_id:
            raise MediaPresentationDenied("MEDIA_DERIVATIVE_ID_INVALID")
        rows, commitment, capture = self._project_with_capture(scope)
        matches = [row for row in rows if row["derivative_id"] == derivative_id]
        if len(matches) != 1 or matches[0]["media_state"] != MediaState.READY.value:
            raise MediaPresentationDenied("MEDIA_RENDITION_UNAVAILABLE")
        return self._deliver_matched_sample(scope, matches[0], commitment, capture)

    def publish_derivatives(self, items: Sequence[tuple[str, str, bytes]]) -> list[str]:
        authority = _validate_authority(self.authority, purpose="PUBLISH_DERIVATIVE")
        if not items:
            return []
        from .media_derivatives import DerivativePublishItem, publish_derivatives
        by_id, _by_window = _build_frame_indexes(authority)
        source_dict = authority.source_key.to_dict()
        source_scope = MediaScope("SOURCE", source=authority.source_key)
        verified_parent_cache: dict[str, bytes] = {}
        batch: list[DerivativePublishItem] = []
        token = _ACTIVE_AUTHORITY.set(authority)
        try:
            for frame_id, profile, raw in items:
                parent_raw = verified_parent_cache.get(frame_id)
                if parent_raw is None:
                    parent_raw = read_verified_prepared_sample(
                        authority.workload, Path(authority.prepared_root), frame_id, source_scope,
                    )
                    verified_parent_cache[frame_id] = parent_raw
                if raw != parent_raw:
                    raise MediaPresentationDenied("MEDIA_PARENT_BYTES_MISMATCH")
                located = by_id.get(frame_id)
                if located is None:
                    raise MediaPresentationDenied("MEDIA_SAMPLE_UNKNOWN")
                row, frame = located
                parent = _compute_parent_commitment(authority, row, frame, source_dict)
                batch.append(DerivativePublishItem(frame_id, profile, raw, parent))
        finally:
            _ACTIVE_AUTHORITY.reset(token)
        return publish_derivatives(authority, batch)

    def publish_derivative(self, frame_id: str, profile: str, raw: bytes) -> str:
        return self.publish_derivatives(((frame_id, profile, raw),))[0]

    def summary(self, source: SourceKey) -> dict[str, object]:
        _validate_authority(self.authority, purpose="SUMMARY")
        if source != self.source_key:
            raise MediaPresentationDenied("MEDIA_SCOPE_MISMATCH")
        return {"source": source.to_dict(), "evidence_domain": self.authority.evidence_domain,
                "sample_count": sum(len(row["frames"]) for row in self.authority.workload.manifest["windows"])}

    def catalog_bytes(self) -> bytes:
        from .media_derivatives import catalog_bytes
        return catalog_bytes(self.authority)

    def catalog_seal_bytes(self) -> bytes:
        from .media_derivatives import catalog_seal_bytes
        return catalog_seal_bytes(self.authority)


def _scope_matches_any(scope: MediaScope, authority: VerifiedMediaPresentationAuthority) -> bool:
    return any(_scope_matches_window(scope, authority.source_key, row) for row in authority.workload.manifest["windows"])
