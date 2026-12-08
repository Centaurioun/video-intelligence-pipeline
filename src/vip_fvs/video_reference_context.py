"""Closed synthetic-only bootstrap for P3 video-reference serving."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
from typing import TYPE_CHECKING

from .eg2_runtime import EncodeVideoWindows

if TYPE_CHECKING:
    from .video_serving import VideoReferenceServingContext


_SHA256 = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
_MAX_CONFIG_BYTES = 1_048_576
_CONFIG_FIELDS = {
    "schema_id", "enabled", "operational_domain", "expected_registry_snapshot_sha256",
    "allowed_roots", "entries", "serving_context",
}
_ENTRY_FIELDS = {
    "reference_id", "relative_path", "expected_sha256", "source_revision_id",
    "provenance_ref", "authorization_scope", "lifecycle_state", "synthetic_only",
    "root_id", "expected_manifest_sha256", "stream_index", "timebase", "start_pts",
    "end_pts_exclusive", "sampling_policy_id", "sampling_policy_version", "frames",
    "source_sha256", "occurrence_id", "construction_id",
}
_SERVING_FIELDS = {
    "index_root", "video_generation_id", "video_revision_id", "video_space_id",
    "expected_admission_receipt_sha256", "expected_runtime_implementation_id",
    "expected_profile_fingerprint",
}


@dataclass(frozen=True)
class SyntheticVideoReferenceBootstrapAuthority:
    """Independent synthetic bootstrap commitment supplied by the caller."""

    expected_registry_snapshot_sha256: str

    def __post_init__(self) -> None:
        if (type(self.expected_registry_snapshot_sha256) is not str
                or _SHA256.fullmatch(self.expected_registry_snapshot_sha256) is None):
            raise ValueError("VIDEO_REFERENCE_BOOTSTRAP_AUTHORITY_INVALID")


def load_synthetic_video_reference_context(
    config_path: str | Path,
    *,
    authority: SyntheticVideoReferenceBootstrapAuthority,
    synthetic_video_encoder: EncodeVideoWindows | None = None,
) -> VideoReferenceServingContext | None:
    """Load an immutable P3 context from a closed synthetic fixture config.

    The independently injected authority is the only trusted source of the
    registry commitment. This loader never opens a registered reference file.
    """
    from .video_serving import VideoReferenceServingContext

    if type(authority) is not SyntheticVideoReferenceBootstrapAuthority:
        raise ValueError("VIDEO_REFERENCE_BOOTSTRAP_AUTHORITY_REQUIRED")
    config_path = Path(config_path)
    raw = _read_config_nofollow(config_path)
    try:
        config = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("VIDEO_REFERENCE_CONFIG_INVALID") from exc
    if type(config) is not dict or set(config) != _CONFIG_FIELDS:
        raise ValueError("VIDEO_REFERENCE_CONFIG_SHAPE_INVALID")
    if config["schema_id"] != "vip07.video-reference-serving-config.v1":
        raise ValueError("VIDEO_REFERENCE_CONFIG_SCHEMA_UNSUPPORTED")
    if type(config["enabled"]) is not bool:
        raise ValueError("VIDEO_REFERENCE_CONFIG_ENABLED_INVALID")
    if not config["enabled"]:
        return None
    if config["operational_domain"] != "SYNTHETIC_ONLY":
        raise ValueError("VIDEO_REFERENCE_SYNTHETIC_ONLY")
    configured_commitment = config["expected_registry_snapshot_sha256"]
    if (type(configured_commitment) is not str or _SHA256.fullmatch(configured_commitment) is None
            or configured_commitment != authority.expected_registry_snapshot_sha256):
        raise ValueError("REFERENCE_REGISTRY_COMMITMENT_MISMATCH")

    from .local_semantic import (
        CheckedSyntheticEG2Runtime, SyntheticEG2Profile, resolve_synthetic_eg2_runtime,
    )
    from .query_modality import QueryModality
    from .reference_admission import (
        ReferenceFrameSpec, RegisteredReferenceEntry, ServerReferenceRegistry,
        TrustedServerStartupContext,
    )
    from .retrieval_adapter import fake_text_embedder
    from .visual_rag_contracts import RationalTimebase
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

    roots_data = config["allowed_roots"]
    entries_data = config["entries"]
    if (type(roots_data) is not dict or not roots_data or type(entries_data) is not list
            or not entries_data):
        raise ValueError("VIDEO_REFERENCE_CONFIG_REGISTRY_INVALID")
    roots: dict[str, Path] = {}
    for key, value in roots_data.items():
        if type(key) is not str or not key or type(value) is not str or not value:
            raise ValueError("VIDEO_REFERENCE_CONFIG_ROOT_INVALID")
        root = Path(value)
        _validate_directory_nofollow(root, "VIDEO_REFERENCE_ROOT")
        roots[key] = root

    entries = {}
    for item in entries_data:
        if type(item) is not dict or set(item) != _ENTRY_FIELDS:
            raise ValueError("VIDEO_REFERENCE_CONFIG_ENTRY_INVALID")
        if (item["lifecycle_state"] != "ACTIVE" or item["synthetic_only"] is not True
                or item["authorization_scope"] != "SYNTHETIC_LOCAL_TEST_CLIENT"):
            raise ValueError("VIDEO_REFERENCE_FIXTURE_SCOPE_INVALID")
        if item["root_id"] not in roots:
            raise ValueError("VIDEO_REFERENCE_CONFIG_ROOT_INVALID")
        _validate_relative(item["relative_path"])
        timebase = item["timebase"]
        if type(timebase) is not dict or set(timebase) != {"num", "den"}:
            raise ValueError("VIDEO_REFERENCE_CONFIG_ENTRY_INVALID")
        if type(item["frames"]) is not list or not item["frames"]:
            raise ValueError("VIDEO_REFERENCE_CONFIG_ENTRY_INVALID")
        frames = []
        for frame in item["frames"]:
            if (type(frame) is not dict
                    or set(frame) != {"frame_id", "relative_path", "expected_sha256", "pts"}):
                raise ValueError("VIDEO_REFERENCE_CONFIG_ENTRY_INVALID")
            _validate_relative(frame["relative_path"])
            frames.append(ReferenceFrameSpec(**frame))
        entry = RegisteredReferenceEntry(
            reference_id=item["reference_id"], modality=QueryModality.VIDEO_REFERENCE,
            relative_path=item["relative_path"], expected_sha256=item["expected_sha256"],
            source_revision_id=item["source_revision_id"], provenance_ref=item["provenance_ref"],
            authorization_scope=item["authorization_scope"], lifecycle_state=item["lifecycle_state"],
            synthetic_only=item["synthetic_only"], root_id=item["root_id"],
            expected_manifest_sha256=item["expected_manifest_sha256"],
            stream_index=item["stream_index"],
            timebase=RationalTimebase(timebase["num"], timebase["den"]),
            start_pts=item["start_pts"], end_pts_exclusive=item["end_pts_exclusive"],
            sampling_policy_id=item["sampling_policy_id"],
            sampling_policy_version=item["sampling_policy_version"], frames=tuple(frames),
            source_sha256=item["source_sha256"], occurrence_id=item["occurrence_id"],
            construction_id=item["construction_id"],
        )
        if entry.reference_id in entries:
            raise ValueError("VIDEO_REFERENCE_CONFIG_DUPLICATE_REFERENCE")
        entries[entry.reference_id] = entry
    registry = ServerReferenceRegistry(allowed_roots=roots, entries=entries)
    from .reference_admission import verify_registry_snapshot
    verify_registry_snapshot(registry, expected_snapshot_sha256=authority.expected_registry_snapshot_sha256)

    binding = config["serving_context"]
    if type(binding) is not dict or set(binding) != _SERVING_FIELDS:
        raise ValueError("VIDEO_REFERENCE_SERVING_CONTEXT_INVALID")
    if any(type(binding[k]) is not str or not binding[k] for k in _SERVING_FIELDS):
        raise ValueError("VIDEO_REFERENCE_SERVING_CONTEXT_INVALID")
    for field in ("video_space_id", "expected_admission_receipt_sha256", "expected_profile_fingerprint"):
        if _SHA256.fullmatch(binding[field]) is None:
            raise ValueError("VIDEO_REFERENCE_SERVING_CONTEXT_INVALID")

    profile = SyntheticEG2Profile(
        profile_id="p3-synthetic-video-reference-profile-v1",
        model_identity="p3-synthetic-model-v1",
        processor_identity="p3-synthetic-processor-v1",
        encoder_contract_id="p3-synthetic-video-window-v1",
        preprocessing_id="p3-synthetic-preprocess-v1",
        dimension=2,
        normalization_tolerance=1e-6,
    )

    def unavailable_video_encoder(_windows):
        raise ValueError("SYNTHETIC_REFERENCE_CONTEXT_ENCODER_UNAVAILABLE")

    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=fake_text_embedder,
        video_encoder=(synthetic_video_encoder if synthetic_video_encoder is not None
                       else unavailable_video_encoder),
    )
    if (binding["expected_runtime_implementation_id"] != profile.profile_id
            or binding["expected_profile_fingerprint"] != profile.profile_fingerprint):
        raise ValueError("VIDEO_REFERENCE_RUNTIME_IDENTITY_MISMATCH")
    build_spec = runtime.bind_video_build_spec(VideoBuildSpec.synthetic_fixture())
    identity = build_video_identity(build_spec)
    if (binding["video_generation_id"] != identity.video_generation_id
            or binding["video_revision_id"] != identity.video_revision_id
            or binding["video_space_id"] != identity.video_space_id):
        raise ValueError("VIDEO_REFERENCE_TARGET_IDENTITY_MISMATCH")
    build_spec = _freeze_build_spec(build_spec)
    index_root = Path(binding["index_root"])
    _validate_index_root(index_root)
    startup = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=authority.expected_registry_snapshot_sha256,
        expected_runtime_implementation_id=profile.profile_id,
        expected_profile_fingerprint=profile.profile_fingerprint,
        expected_space_id=identity.video_space_id,
        expected_generation_id=identity.video_generation_id,
        expected_video_revision_id=identity.video_revision_id,
        allow_video_reference=True,
        video_build_spec=build_spec,
    )
    return VideoReferenceServingContext(
        registry=registry, runtime=runtime, startup_context=startup,
        video_build_spec=build_spec, index_root=index_root,
        expected_admission_receipt_sha256=binding["expected_admission_receipt_sha256"],
    )


def _read_config_nofollow(path: Path) -> bytes:
    try:
        before = path.lstat()
    except OSError as exc:
        raise ValueError("VIDEO_REFERENCE_CONFIG_UNAVAILABLE") from exc
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("VIDEO_REFERENCE_CONFIG_LINK_OR_TYPE_REFUSED")
    if before.st_size > _MAX_CONFIG_BYTES:
        raise ValueError("VIDEO_REFERENCE_CONFIG_TOO_LARGE")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as handle:
            after = os.fstat(handle.fileno())
            if (not stat.S_ISREG(after.st_mode) or after.st_nlink != 1
                    or (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino)):
                raise ValueError("VIDEO_REFERENCE_CONFIG_LINK_OR_TYPE_REFUSED")
            raw = handle.read(_MAX_CONFIG_BYTES + 1)
    except OSError as exc:
        raise ValueError("VIDEO_REFERENCE_CONFIG_UNAVAILABLE") from exc
    if len(raw) > _MAX_CONFIG_BYTES:
        raise ValueError("VIDEO_REFERENCE_CONFIG_TOO_LARGE")
    return raw


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("VIDEO_REFERENCE_CONFIG_DUPLICATE_KEY")
        obj[key] = value
    return obj


def _validate_relative(value: object) -> None:
    if (type(value) is not str or not value or "\x00" in value
            or Path(value).is_absolute() or ".." in Path(value).parts):
        raise ValueError("VIDEO_REFERENCE_PATH_INVALID")


def _validate_directory_nofollow(path: Path, label: str) -> None:
    try:
        info = path.lstat()
    except OSError as exc:
        raise ValueError(f"{label}_UNAVAILABLE") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"{label}_SYMLINK_REFUSED")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"{label}_NOT_DIRECTORY")


def _validate_index_root(path: Path) -> None:
    from .video_serving import _validate_index_root as validate
    validate(path)


def _freeze_build_spec(spec):
    """Freeze the mappings nested in the otherwise frozen VideoBuildSpec."""
    from dataclasses import replace

    def freeze(value):
        if isinstance(value, dict):
            return MappingProxyType({key: freeze(item) for key, item in value.items()})
        if isinstance(value, (tuple, list)):
            return tuple(freeze(item) for item in value)
        return value

    return replace(
        spec,
        space=freeze(dict(spec.space)),
        policy=freeze(dict(spec.policy)),
        declared_inventory=freeze(tuple(spec.declared_inventory)),
        expected_coverage=freeze(tuple(spec.expected_coverage)),
    )


__all__ = [
    "SyntheticVideoReferenceBootstrapAuthority",
    "load_synthetic_video_reference_context",
]
