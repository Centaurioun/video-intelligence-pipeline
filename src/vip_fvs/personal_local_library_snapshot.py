"""Closed immutable manifests for bounded Personal Local libraries."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
import uuid
from types import MappingProxyType
from typing import Any

from gate0.canonical_json import canonical_bytes


_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_ARTIFACTS = (
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json",
)
_COMPATIBILITY_FIELDS = frozenset({
    "video_space_id", "runtime_identity", "profile_fingerprint", "representation_kind",
    "model_identity", "processor_identity", "encoder_contract", "d01_fingerprint",
    "semantic_space_id", "dimension", "dtype", "normalization_tolerance",
    "window_construction", "sampling_policy", "preprocessing", "stream_selection",
    "source_time_policy",
})
_MEMBER_FIELDS = frozenset({
    "attempt_id", "video_generation_id", "video_revision_id", "startup_sha256",
    "startup_config", "workload_manifest_sha256", "reservation_sha256", "completion_sha256",
    "completion_record", "terminal_sha256",
    "finished_at", "artifact_inventory", "artifact_sizes", "occurrence_id",
    "source_revision_id", "source_sha256", "temporal_binding_sha256", "persisted_window_count",
})
_MAX_SAFE_INTEGER = (1 << 63) - 1


def _require_digest(value: object, name: str) -> str:
    if type(value) is not str or _DIGEST.fullmatch(value) is None:
        raise ValueError(f"{name}_INVALID")
    return value


def _require_identifier(value: object, name: str) -> str:
    if type(value) is not str or _ID.fullmatch(value) is None:
        raise ValueError(f"{name}_INVALID")
    return value


def _require_text(value: object, name: str) -> str:
    if (type(value) is not str or not value or len(value.encode("utf-8")) > 512
            or any(ord(character) < 0x20 for character in value)):
        raise ValueError(f"{name}_INVALID")
    return value


def _checked_sum(values: tuple[int, ...]) -> int:
    total = 0
    for value in values:
        if value < 0 or total > _MAX_SAFE_INTEGER - value:
            raise ValueError("LIBRARY_SIZE_ARITHMETIC_OVERFLOW")
        total += value
    return total


def _closed_json(value: object, expected: frozenset[str], name: str) -> dict[str, Any]:
    if type(value) is not dict or frozenset(value) != expected:
        raise ValueError(f"{name}_FIELDS_INVALID")
    return value


def _freeze_json(value: object) -> object:
    if type(value) is dict:
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(_freeze_json(item) for item in value)
    return value


def _thaw_json(value: object) -> object:
    if isinstance(value, MappingProxyType):
        return {key: _thaw_json(item) for key, item in value.items()}
    if type(value) is tuple:
        return [_thaw_json(item) for item in value]
    return value


@dataclass(frozen=True, slots=True)
class PersonalLocalLibraryPreparationBounds:
    max_members: int
    max_manifest_bytes: int
    max_member_artifact_bytes: int
    max_total_artifact_bytes: int
    max_window_rows: int
    max_result_candidates: int
    max_vector_bytes: int

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            value = getattr(self, name)
            if type(value) is not int or not 0 < value <= _MAX_SAFE_INTEGER:
                raise ValueError(f"LIBRARY_PREPARATION_BOUND_{name.upper()}_INVALID")
        if self.max_result_candidates > self.max_window_rows:
            raise ValueError("LIBRARY_PREPARATION_CANDIDATE_BOUND_EXCEEDS_ROWS")
        if self.max_vector_bytes > self.max_total_artifact_bytes:
            raise ValueError("LIBRARY_PREPARATION_VECTOR_BOUND_EXCEEDS_TOTAL")

    def to_dict(self) -> dict[str, int]:
        return {name: getattr(self, name) for name in self.__dataclass_fields__}


@dataclass(frozen=True, slots=True)
class PersonalLocalLibraryReadBounds:
    max_member_artifact_bytes: int
    max_total_artifact_bytes: int
    max_window_rows: int
    max_result_candidates: int
    max_vector_bytes: int

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            value = getattr(self, name)
            if type(value) is not int or not 0 < value <= _MAX_SAFE_INTEGER:
                raise ValueError(f"LIBRARY_READ_BOUND_{name.upper()}_INVALID")
        if self.max_result_candidates > self.max_window_rows:
            raise ValueError("LIBRARY_READ_CANDIDATE_BOUND_EXCEEDS_ROWS")
        if self.max_vector_bytes > self.max_member_artifact_bytes:
            raise ValueError("LIBRARY_READ_VECTOR_BOUND_EXCEEDS_MEMBER")


@dataclass(frozen=True, slots=True, init=False)
class LibraryMemberRef:
    attempt_id: str
    video_generation_id: str
    video_revision_id: str
    startup_sha256: str
    startup_config: tuple[tuple[str, object], ...]
    workload_manifest_sha256: str
    reservation_sha256: str
    completion_sha256: str
    completion_record: tuple[tuple[str, object], ...]
    terminal_sha256: str
    finished_at: str
    artifact_inventory: tuple[tuple[str, str], ...]
    artifact_sizes: tuple[tuple[str, int], ...]
    occurrence_id: str
    source_revision_id: str
    source_sha256: str
    temporal_binding_sha256: str
    persisted_window_count: int

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("LIBRARY_MEMBER_REFS_REQUIRE_CANONICAL_VALIDATION")

    @classmethod
    def from_dict(cls, value: object) -> "LibraryMemberRef":
        item = _closed_json(value, _MEMBER_FIELDS, "LIBRARY_MEMBER")
        attempt = _require_identifier(item["attempt_id"], "LIBRARY_MEMBER_ATTEMPT_ID")
        generation = _require_digest(item["video_generation_id"], "LIBRARY_MEMBER_GENERATION_ID")
        revision = item["video_revision_id"]
        try:
            parsed_revision = uuid.UUID(revision) if type(revision) is str else None
        except ValueError as exc:
            raise ValueError("LIBRARY_MEMBER_REVISION_ID_INVALID") from exc
        if parsed_revision is None or parsed_revision.version != 4 or str(parsed_revision) != revision:
            raise ValueError("LIBRARY_MEMBER_REVISION_ID_INVALID")
        inventory = item["artifact_inventory"]
        sizes = item["artifact_sizes"]
        if (type(inventory) is not dict or frozenset(inventory) != frozenset(_ARTIFACTS)
                or type(sizes) is not dict or frozenset(sizes) != frozenset(_ARTIFACTS)):
            raise ValueError("LIBRARY_MEMBER_ARTIFACT_SET_INVALID")
        checked_inventory = tuple((name, _require_digest(inventory[name], "LIBRARY_MEMBER_ARTIFACT_DIGEST"))
                                  for name in _ARTIFACTS)
        checked_sizes: list[tuple[str, int]] = []
        for name in _ARTIFACTS:
            size = sizes[name]
            if type(size) is not int or not 0 < size <= _MAX_SAFE_INTEGER:
                raise ValueError("LIBRARY_MEMBER_ARTIFACT_SIZE_INVALID")
            checked_sizes.append((name, size))
        rows = item["persisted_window_count"]
        if type(rows) is not int or not 0 < rows <= _MAX_SAFE_INTEGER:
            raise ValueError("LIBRARY_MEMBER_ROW_COUNT_INVALID")
        finished = item["finished_at"]
        if type(finished) is not str or not finished.endswith("Z"):
            raise ValueError("LIBRARY_MEMBER_FINISHED_AT_INVALID")
        startup_config = item["startup_config"]
        completion_record = item["completion_record"]
        if (type(startup_config) is not dict or type(completion_record) is not dict
                or hashlib.sha256(canonical_bytes(startup_config)).hexdigest() != item["startup_sha256"]
                or hashlib.sha256(canonical_bytes(completion_record)).hexdigest() != item["completion_sha256"]
                or startup_config.get("schema_id") != "vip.personal-local.startup.v1"
                or startup_config.get("workload_manifest_sha256") != item["workload_manifest_sha256"]
                or completion_record.get("schema_id") != "vip.personal-local.completion.v1"
                or completion_record.get("attempt_id") != attempt
                or completion_record.get("terminal_disposition") != "SUCCEEDED"):
            raise ValueError("LIBRARY_MEMBER_STARTUP_OR_COMPLETION_BINDING_INVALID")
        completion_inventory = {
            "manifest": inventory["manifest.json"], "database": inventory["index.sqlite"],
            "vectors": inventory["vectors.f32"], "committed_mirror": inventory["committed-mirror.json"],
            "finalization_intent": inventory["finalization-intent.json"], "seal": inventory["seal-receipt.json"],
        }
        if (completion_record.get("artifact_inventory_sha256")
                != hashlib.sha256(canonical_bytes(completion_inventory)).hexdigest()
                or completion_record.get("source_identity") != item["occurrence_id"]
                or completion_record.get("source_revision_id") != item["source_revision_id"]
                or completion_record.get("source_sha256") != item["source_sha256"]
                or completion_record.get("temporal_binding_sha256") != item["temporal_binding_sha256"]):
            raise ValueError("LIBRARY_MEMBER_COMPLETION_EVIDENCE_MISMATCH")
        terminal_record = {
            "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": attempt,
            "disposition": "SUCCEEDED", "reservation_sha256": item["reservation_sha256"],
            "finished_at": finished, "completion_sha256": item["completion_sha256"],
        }
        if hashlib.sha256(canonical_bytes(terminal_record)).hexdigest() != item["terminal_sha256"]:
            raise ValueError("LIBRARY_MEMBER_TERMINAL_BINDING_INVALID")
        values = {
            "attempt_id": attempt, "video_generation_id": generation, "video_revision_id": revision,
            "startup_sha256": _require_digest(item["startup_sha256"], "LIBRARY_MEMBER_STARTUP"),
            "startup_config": tuple(sorted((key, _freeze_json(value)) for key, value in startup_config.items())),
            "workload_manifest_sha256": _require_digest(item["workload_manifest_sha256"], "LIBRARY_MEMBER_WORKLOAD"),
            "reservation_sha256": _require_digest(item["reservation_sha256"], "LIBRARY_MEMBER_RESERVATION"),
            "completion_sha256": _require_digest(item["completion_sha256"], "LIBRARY_MEMBER_COMPLETION"),
            "completion_record": tuple(sorted((key, _freeze_json(value)) for key, value in completion_record.items())),
            "terminal_sha256": _require_digest(item["terminal_sha256"], "LIBRARY_MEMBER_TERMINAL"),
            "finished_at": finished, "artifact_inventory": checked_inventory,
            "artifact_sizes": tuple(checked_sizes),
            "occurrence_id": _require_identifier(item["occurrence_id"], "LIBRARY_MEMBER_OCCURRENCE"),
            "source_revision_id": _require_identifier(item["source_revision_id"], "LIBRARY_MEMBER_SOURCE_REVISION"),
            "source_sha256": _require_digest(item["source_sha256"], "LIBRARY_MEMBER_SOURCE"),
            "temporal_binding_sha256": _require_digest(item["temporal_binding_sha256"], "LIBRARY_MEMBER_TEMPORAL"),
            "persisted_window_count": rows,
        }
        member = object.__new__(cls)
        for name, value in values.items():
            object.__setattr__(member, name, value)
        return member

    def to_dict(self) -> dict[str, object]:
        return {
            "attempt_id": self.attempt_id,
            "video_generation_id": self.video_generation_id,
            "video_revision_id": self.video_revision_id,
            "startup_sha256": self.startup_sha256,
            "startup_config": {key: _thaw_json(value) for key, value in self.startup_config},
            "workload_manifest_sha256": self.workload_manifest_sha256,
            "reservation_sha256": self.reservation_sha256,
            "completion_sha256": self.completion_sha256,
            "completion_record": {key: _thaw_json(value) for key, value in self.completion_record},
            "terminal_sha256": self.terminal_sha256,
            "finished_at": self.finished_at,
            "artifact_inventory": dict(self.artifact_inventory),
            "artifact_sizes": dict(self.artifact_sizes),
            "occurrence_id": self.occurrence_id,
            "source_revision_id": self.source_revision_id,
            "source_sha256": self.source_sha256,
            "temporal_binding_sha256": self.temporal_binding_sha256,
            "persisted_window_count": self.persisted_window_count,
        }

    @property
    def identity(self) -> tuple[str, str, str]:
        return self.attempt_id, self.video_generation_id, self.video_revision_id


@dataclass(frozen=True, slots=True, init=False)
class VideoWindowCompatibility:
    _canonical: bytes

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("VIDEO_WINDOW_COMPATIBILITY_REQUIRES_CANONICAL_VALIDATION")

    @classmethod
    def from_dict(cls, value: object) -> "VideoWindowCompatibility":
        item = _closed_json(value, _COMPATIBILITY_FIELDS, "VIDEO_WINDOW_COMPATIBILITY")
        if item["representation_kind"] != "VIDEO_WINDOW":
            raise ValueError("VIDEO_WINDOW_COMPATIBILITY_KIND_INVALID")
        for name in ("video_space_id", "runtime_identity", "model_identity", "processor_identity",
                     "encoder_contract", "semantic_space_id"):
            _require_text(item[name], "VIDEO_WINDOW_COMPATIBILITY_" + name.upper())
        if item["dtype"] != "<f4":
            raise ValueError("VIDEO_WINDOW_COMPATIBILITY_DTYPE_INVALID")
        _require_text(item["profile_fingerprint"], "VIDEO_WINDOW_COMPATIBILITY_PROFILE_FINGERPRINT")
        _require_digest(item["d01_fingerprint"], "VIDEO_WINDOW_COMPATIBILITY_D01_FINGERPRINT")
        if type(item["dimension"]) is not int or not 0 < item["dimension"] <= 1_000_000:
            raise ValueError("VIDEO_WINDOW_COMPATIBILITY_DIMENSION_INVALID")
        tolerance = item["normalization_tolerance"]
        if type(tolerance) not in (int, float) or type(tolerance) is bool or not 0 < tolerance < 1:
            raise ValueError("VIDEO_WINDOW_COMPATIBILITY_TOLERANCE_INVALID")
        for name in ("window_construction", "sampling_policy", "preprocessing", "stream_selection", "source_time_policy"):
            if type(item[name]) is not dict or not item[name]:
                raise ValueError("VIDEO_WINDOW_COMPATIBILITY_POLICY_INVALID")
        raw = canonical_bytes(item)
        compatibility = object.__new__(cls)
        object.__setattr__(compatibility, "_canonical", raw)
        return compatibility

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._canonical).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return json.loads(self._canonical)


@dataclass(frozen=True, slots=True, init=False)
class VerifiedLibrarySnapshot:
    members: tuple[LibraryMemberRef, ...]
    compatibility: VideoWindowCompatibility
    sha256: str
    canonical_bytes: bytes

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("VERIFIED_LIBRARY_SNAPSHOT_REQUIRES_CANONICAL_VALIDATION")

    def to_canonical_bytes(self) -> bytes:
        return self.canonical_bytes


def _verified_snapshot(members: tuple[LibraryMemberRef, ...], compatibility: VideoWindowCompatibility,
                       raw: bytes) -> VerifiedLibrarySnapshot:
    snapshot = object.__new__(VerifiedLibrarySnapshot)
    object.__setattr__(snapshot, "members", members)
    object.__setattr__(snapshot, "compatibility", compatibility)
    object.__setattr__(snapshot, "sha256", hashlib.sha256(raw).hexdigest())
    object.__setattr__(snapshot, "canonical_bytes", raw)
    return snapshot

    def to_canonical_bytes(self) -> bytes:
        return self.canonical_bytes


PublishedLibrarySnapshot = VerifiedLibrarySnapshot


def _snapshot_document(members: tuple[LibraryMemberRef, ...], compatibility: VideoWindowCompatibility) -> dict[str, object]:
    return {
        "schema_id": "vip.personal-local.library-snapshot.v1",
        "compatibility": compatibility.to_dict(),
        "members": [member.to_dict() for member in members],
    }


def create_library_snapshot(
    members: tuple[LibraryMemberRef, ...], compatibility: VideoWindowCompatibility, *,
    bounds: PersonalLocalLibraryPreparationBounds,
) -> VerifiedLibrarySnapshot:
    if type(bounds) is not PersonalLocalLibraryPreparationBounds:
        raise TypeError("LIBRARY_PREPARATION_BOUNDS_REQUIRED")
    if type(members) is not tuple or not members or len(members) > bounds.max_members:
        raise ValueError("LIBRARY_MEMBER_COUNT_OUT_OF_BOUNDS")
    if type(compatibility) is not VideoWindowCompatibility:
        raise TypeError("VIDEO_WINDOW_COMPATIBILITY_REQUIRED")
    if any(type(member) is not LibraryMemberRef for member in members):
        raise TypeError("LIBRARY_MEMBER_REF_REQUIRED")
    ordered = tuple(sorted(members, key=lambda member: tuple(part.encode("utf-8") for part in member.identity)))
    if len({member.identity for member in ordered}) != len(ordered):
        raise ValueError("LIBRARY_MEMBER_IDENTITY_DUPLICATE")
    if len({member.occurrence_id for member in ordered}) != len(ordered):
        raise ValueError("LIBRARY_MEMBER_OCCURRENCE_DUPLICATE")
    rows = _checked_sum(tuple(member.persisted_window_count for member in ordered))
    vector_size = _checked_sum(tuple(dict(member.artifact_sizes)["vectors.f32"] for member in ordered))
    total_size = _checked_sum(tuple(_checked_sum(tuple(size for _, size in member.artifact_sizes))
                                    for member in ordered))
    if (rows > bounds.max_window_rows or rows > bounds.max_result_candidates
            or vector_size > bounds.max_vector_bytes or total_size > bounds.max_total_artifact_bytes
            or any(size > bounds.max_member_artifact_bytes
                   for member in ordered for _, size in member.artifact_sizes)):
        raise ValueError("LIBRARY_PREPARATION_BOUNDS_EXCEEDED")
    for member in ordered:
        vector_bytes = dict(member.artifact_sizes)["vectors.f32"]
        if vector_bytes != member.persisted_window_count * compatibility.to_dict()["dimension"] * 4:
            raise ValueError("LIBRARY_VECTOR_SHAPE_MISMATCH")
    raw = canonical_bytes(_snapshot_document(ordered, compatibility))
    if len(raw) > bounds.max_manifest_bytes:
        raise ValueError("LIBRARY_MANIFEST_BYTE_BOUND_EXCEEDED")
    return _verified_snapshot(ordered, compatibility, raw)


def read_library_snapshot_document(
    raw: bytes, *, expected_sha256: str,
    bounds: PersonalLocalLibraryPreparationBounds,
) -> VerifiedLibrarySnapshot:
    if type(bounds) is not PersonalLocalLibraryPreparationBounds:
        raise TypeError("LIBRARY_PREPARATION_BOUNDS_REQUIRED")
    if type(raw) is not bytes or len(raw) > bounds.max_manifest_bytes:
        raise ValueError("LIBRARY_MANIFEST_BYTE_BOUND_EXCEEDED")
    _require_digest(expected_sha256, "LIBRARY_SNAPSHOT_EXPECTED_DIGEST")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("LIBRARY_SNAPSHOT_DIGEST_MISMATCH")
    try:
        document = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LIBRARY_SNAPSHOT_JSON_INVALID") from exc
    _closed_json(document, frozenset({"schema_id", "compatibility", "members"}), "LIBRARY_SNAPSHOT")
    if canonical_bytes(document) != raw:
        raise ValueError("LIBRARY_SNAPSHOT_NOT_CANONICAL")
    if document["schema_id"] != "vip.personal-local.library-snapshot.v1":
        raise ValueError("LIBRARY_SNAPSHOT_SCHEMA_INVALID")
    raw_members = document["members"]
    if type(raw_members) is not list or not raw_members or len(raw_members) > bounds.max_members:
        raise ValueError("LIBRARY_MEMBER_COUNT_OUT_OF_BOUNDS")
    compatibility = VideoWindowCompatibility.from_dict(document["compatibility"])
    members = tuple(LibraryMemberRef.from_dict(member) for member in raw_members)
    snapshot = create_library_snapshot(members, compatibility, bounds=bounds)
    if snapshot.canonical_bytes != raw or snapshot.sha256 != expected_sha256:
        raise ValueError("LIBRARY_SNAPSHOT_CANONICAL_IDENTITY_MISMATCH")
    return snapshot
