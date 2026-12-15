"""Fail-closed admitted access to prepared stills for the UI-04 local path."""
from __future__ import annotations

import base64
import contextvars
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import time
from typing import Any
import weakref

from gate0.canonical_json import canonical_bytes
from .media_presentation_contracts import MediaScope, MediaState, SourceKey


class MediaPresentationDenied(ValueError):
    pass


_AUTHORITY_SEAL = object()
_ACTIVE_AUTHORITY: contextvars.ContextVar[object | None] = contextvars.ContextVar("vip_media_authority", default=None)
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
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _AUTHORITY_SEAL:
            raise TypeError("media authority is verifier-issued")


def _issue_synthetic_fixture_authority_for_test(*, workload: object, prepared_artifact_root: Path,
        derivative_cache_root: Path, expires_at: float | None = None) -> VerifiedMediaPresentationAuthority:
    """Test fixture issuer. It accepts only the ordinary workload verifier's sealed result."""
    from .ordinary_v2_build import OrdinaryV2PreparedWorkload, _PREPARED_WORKLOAD_SEAL
    if (type(workload) is not OrdinaryV2PreparedWorkload or workload._seal is not _PREPARED_WORKLOAD_SEAL
            or workload.video_build_spec.qualification_mode != "SYNTHETIC"):
        raise MediaPresentationDenied("MEDIA_SYNTHETIC_WORKLOAD_NOT_VERIFIED")
    manifest = workload.manifest
    inventory = manifest["declared_inventory"]
    if len(inventory) != 1 or len(manifest["windows"]) != 1:
        raise MediaPresentationDenied("MEDIA_FIXTURE_SCOPE_AMBIGUOUS")
    window = manifest["windows"][0]["window"]
    occurrence = inventory[0]["occurrence_id"]
    source = manifest["source_identity"]
    source_key = SourceKey(workload.sha256, occurrence, source["source_revision_id"],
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
    expiry = time.time() + 300 if expires_at is None else expires_at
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
    authority = VerifiedMediaPresentationAuthority(workload, source_key, str(prepared), prepared_identity,
        str(cache), cache_identity, startup_identity_sha256, completion_sha256,
        terminal_record_sha256, float(expiry),
        "SYNTHETIC_FIXTURE", ("CARD", "SELECTED"),
        ("MANIFEST", "READ_SAMPLE", "PUBLISH_DERIVATIVE", "READ_DERIVATIVE", "SUMMARY"), _AUTHORITY_SEAL)
    authority_id = id(authority)
    _ISSUED_AUTHORITIES[authority_id] = weakref.ref(
        authority, lambda _ref, key=authority_id: _ISSUED_AUTHORITIES.pop(key, None))
    return authority


def _validate_authority(authority: object, *, purpose: str) -> VerifiedMediaPresentationAuthority:
    issued_ref = _ISSUED_AUTHORITIES.get(id(authority))
    if (type(authority) is not VerifiedMediaPresentationAuthority or authority._seal is not _AUTHORITY_SEAL
            or issued_ref is None or issued_ref() is not authority):
        raise MediaPresentationDenied("MEDIA_AUTHORITY_UNVERIFIED")
    if authority.evidence_domain != "SYNTHETIC_FIXTURE" or purpose not in authority.allowed_operations:
        raise MediaPresentationDenied("MEDIA_AUTHORITY_OPERATION_DENIED")
    if time.time() >= authority.expires_at:
        raise MediaPresentationDenied("MEDIA_AUTHORITY_EXPIRED")
    if (_root_identity(Path(authority.prepared_root)) != authority.prepared_identity
            or _root_identity(Path(authority.cache_root)) != authority.cache_identity):
        raise MediaPresentationDenied("MEDIA_ROOT_IDENTITY_CHANGED")
    return authority


def _open_admitted_root(authority: VerifiedMediaPresentationAuthority, kind: str) -> int:
    if kind == "prepared":
        path, expected = Path(authority.prepared_root), authority.prepared_identity
    elif kind == "cache":
        path, expected = Path(authority.cache_root), authority.cache_identity
    else:
        raise MediaPresentationDenied("MEDIA_ROOT_KIND_INVALID")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open("/", flags)
    try:
        for part in path.parts[1:]:
            next_fd = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) != expected:
            raise MediaPresentationDenied("MEDIA_ROOT_IDENTITY_CHANGED")
        return fd
    except Exception:
        os.close(fd)
        raise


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
                        expected_bytes=frame["byte_length"], max_bytes=20 * 1024 * 1024)
                finally:
                    os.close(root_fd)
            except Exception as exc:
                raise MediaPresentationDenied("MEDIA_SAMPLE_UNAVAILABLE") from exc
            if hashlib.sha256(raw).hexdigest() != frame["artifact_sha256"]:
                raise MediaPresentationDenied("MEDIA_SAMPLE_DIGEST_MISMATCH")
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

    def manifest(self, scope: MediaScope, limit: int, offset: int) -> dict[str, object]:
        authority = _validate_authority(self.authority, purpose="MANIFEST")
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or offset < 0:
            raise MediaPresentationDenied("MEDIA_PAGE_INVALID")
        rows = []
        for window in authority.workload.manifest["windows"]:
            if not _scope_matches_window(scope, authority.source_key, window):
                continue
            w = window["window"]
            for frame in window["frames"]:
                rows.append({"sample_id": frame["frame_id"], "pts": frame["pts"],
                    "timebase_num": w["timebase_num"], "timebase_den": w["timebase_den"],
                    "timing_basis": "SOURCE_NATIVE_PTS", "media_state": MediaState.PENDING.value,
                    "window_fingerprint": window["window_fingerprint"]})
        return {"samples": rows[offset:offset + limit], "total": len(rows)}

    def parent_commitment(self, frame_id: str) -> str:
        _validate_authority(self.authority, purpose="MANIFEST")
        for row in self.authority.workload.manifest["windows"]:
            for frame in row["frames"]:
                if frame["frame_id"] == frame_id:
                    return hashlib.sha256(canonical_bytes({"source": self.source_key.to_dict(),
                        "window": row["window_fingerprint"], "frame": frame,
                        "workload": self.authority.workload.sha256,
                        "pts_timebase": self.authority.workload.pts_timebase_evidence_sha256})).hexdigest()
        raise MediaPresentationDenied("MEDIA_SAMPLE_UNKNOWN")

    def card_cover(self, scope: MediaScope) -> bytes:
        manifest = self.manifest(scope, 1, 0)
        samples = manifest["samples"]
        if not samples:
            raise MediaPresentationDenied("MEDIA_SAMPLE_UNAVAILABLE")
        token = _ACTIVE_AUTHORITY.set(self.authority)
        try:
            raw = read_verified_prepared_sample(self.authority.workload,
                Path(self.authority.prepared_root), samples[0]["sample_id"], scope)
        finally:
            _ACTIVE_AUTHORITY.reset(token)
        from .media_derivatives import render_derivative
        return render_derivative(raw, "CARD", self.parent_commitment(samples[0]["sample_id"])).raw

    def image(self, scope: MediaScope, derivative_id: str) -> bytes:
        authority = _validate_authority(self.authority, purpose="READ_DERIVATIVE")
        if not _scope_matches_any(scope, authority):
            raise MediaPresentationDenied("MEDIA_SCOPE_MISMATCH")
        from .media_derivatives import read_derivative
        return read_derivative(authority, derivative_id, scope)

    def publish_derivative(self, frame_id: str, profile: str, raw: bytes) -> str:
        authority = _validate_authority(self.authority, purpose="PUBLISH_DERIVATIVE")
        token = _ACTIVE_AUTHORITY.set(authority)
        try:
            parent_raw = read_verified_prepared_sample(authority.workload, Path(authority.prepared_root), frame_id,
                MediaScope("SOURCE", source=authority.source_key))
        finally:
            _ACTIVE_AUTHORITY.reset(token)
        from .media_derivatives import publish_derivative
        if raw != parent_raw:
            raise MediaPresentationDenied("MEDIA_PARENT_BYTES_MISMATCH")
        return publish_derivative(authority, frame_id, profile, raw, self.parent_commitment(frame_id))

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
