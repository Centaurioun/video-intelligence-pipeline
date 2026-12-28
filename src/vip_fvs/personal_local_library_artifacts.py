"""Bounded verification and immutable publication of Personal Local snapshots."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import secrets
import stat

from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import video_revision_paths

from .ordinary_v2_output_evidence import (
    OrdinaryV2OutputInspectionDenied,
    _require_persistent_search_retention,
    read_persistent_personal_local_video_snapshot,
)
from .personal_local_library_snapshot import (
    LibraryMemberRef,
    PersonalLocalLibraryPreparationBounds,
    PersonalLocalLibraryReadBounds,
    PublishedLibrarySnapshot,
    VerifiedLibrarySnapshot,
    VideoWindowCompatibility,
    _checked_sum,
    create_library_snapshot,
    read_library_snapshot_document,
)
from .personal_local_video import (
    PersonalLocalCompletionReceipt,
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    _open_personal_local_directory,
    _read_regular_file_at,
    _attempt_directory,
)


_ARTIFACT_NAMES = {
    "manifest": "manifest.json", "database": "index.sqlite", "vectors": "vectors.f32",
    "committed_mirror": "committed-mirror.json", "finalization_intent": "finalization-intent.json",
    "seal": "seal-receipt.json",
}


def _read_regular_at(path: Path, maximum: int) -> bytes:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size < 0 or before.st_size > maximum:
            raise ValueError("LIBRARY_FILE_SIZE_OR_TYPE_INVALID")
        chunks: list[bytes] = []
        read_size = 0
        while True:
            chunk = os.read(fd, min(1024 * 1024, maximum + 1 - read_size))
            if not chunk:
                break
            read_size += len(chunk)
            if read_size > maximum:
                raise ValueError("LIBRARY_FILE_BYTE_BOUND_EXCEEDED")
            chunks.append(chunk)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise ValueError("LIBRARY_FILE_CHANGED_DURING_READ")
        return b"".join(chunks)
    finally:
        os.close(fd)


def _state_root(startup: PersonalLocalStartupConfig) -> Path:
    if type(startup) is not PersonalLocalStartupConfig:
        raise TypeError("PERSONAL_LOCAL_STARTUP_REQUIRED")
    return Path(startup.output_root)


def _verify_state_root_binding(state_root: Path, startup: PersonalLocalStartupConfig) -> None:
    """Prove the supplied root and startup root traverse without following any symlink."""
    requested_fd = None
    try:
        requested_fd = _open_personal_local_directory(state_root, create=False)
        startup_fd = _open_personal_local_directory(_state_root(startup), create=False)
        try:
            requested, pinned = os.fstat(requested_fd), os.fstat(startup_fd)
            if (requested.st_dev, requested.st_ino) != (pinned.st_dev, pinned.st_ino):
                raise ValueError("LIBRARY_MEMBER_STATE_ROOT_MISMATCH")
        finally:
            os.close(startup_fd)
    except PersonalLocalContractError as exc:
        raise ValueError("LIBRARY_MEMBER_DIRECTORY_UNSAFE") from exc
    finally:
        if requested_fd is not None:
            os.close(requested_fd)


def _paths_for_member(state_root: Path, member: LibraryMemberRef) -> tuple[PersonalLocalStartupConfig, Path, object]:
    startup_raw = canonical_bytes(dict(member.startup_config))
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=member.startup_sha256,
    )
    _verify_state_root_binding(state_root, startup)
    attempt_root = _attempt_directory(startup, member.attempt_id)
    paths = video_revision_paths(attempt_root, member.video_generation_id, member.video_revision_id)
    return startup, attempt_root, paths


def _open_member_directories(state_root: Path, startup: PersonalLocalStartupConfig,
                             attempt_root: Path, paths: object) -> tuple[int, int]:
    _verify_state_root_binding(state_root, startup)
    try:
        attempt_fd = _open_personal_local_directory(attempt_root, create=False)
        try:
            revision_fd = _open_personal_local_directory(paths.root, create=False)
        except BaseException:
            os.close(attempt_fd)
            raise
        return attempt_fd, revision_fd
    except PersonalLocalContractError as exc:
        raise ValueError("LIBRARY_MEMBER_DIRECTORY_UNSAFE") from exc


def _member_file_sizes(paths: object, maximum: int, directory_fd: int) -> dict[str, int]:
    result: dict[str, int] = {}
    for logical_name, filename in _ARTIFACT_NAMES.items():
        fd = os.open(filename, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                     dir_fd=directory_fd)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size <= 0 or info.st_size > maximum:
                raise ValueError("LIBRARY_MEMBER_ARTIFACT_SIZE_OR_TYPE_INVALID")
            result[filename] = info.st_size
        finally:
            os.close(fd)
    return result


def _authenticate_member_artifacts(paths: object, expected: dict[str, str], sizes: dict[str, int],
                                   maximum: int, directory_fd: int) -> dict[str, str]:
    actual: dict[str, str] = {}
    for filename in _ARTIFACT_NAMES.values():
        fd = os.open(filename, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                     dir_fd=directory_fd)
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_size != sizes[filename]
                    or before.st_size > maximum):
                raise ValueError("LIBRARY_MEMBER_ARTIFACT_CHANGED_DURING_PREFLIGHT")
            hasher = hashlib.sha256()
            total = 0
            while True:
                chunk = os.read(fd, 1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > maximum:
                    raise ValueError("LIBRARY_MEMBER_ARTIFACT_SIZE_OR_TYPE_INVALID")
                hasher.update(chunk)
            after = os.fstat(fd)
            if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                    != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
                    or total != sizes[filename]):
                raise ValueError("LIBRARY_MEMBER_ARTIFACT_COMMITMENT_MISMATCH")
            actual[filename] = hasher.hexdigest()
            if filename in expected and actual[filename] != expected[filename]:
                raise ValueError("LIBRARY_MEMBER_ARTIFACT_COMMITMENT_MISMATCH")
        finally:
            os.close(fd)
    if expected and actual != expected:
        raise ValueError("LIBRARY_MEMBER_ARTIFACT_COMMITMENT_MISMATCH")
    return actual


def _preflight_members(
    state_root: Path, members: tuple[LibraryMemberRef, ...], bounds: PersonalLocalLibraryPreparationBounds,
) -> tuple[tuple[PersonalLocalStartupConfig, Path, object, dict[str, int]], ...]:
    if type(bounds) is not PersonalLocalLibraryPreparationBounds:
        raise TypeError("LIBRARY_PREPARATION_BOUNDS_REQUIRED")
    if type(members) is not tuple or not members or len(members) > bounds.max_members:
        raise ValueError("LIBRARY_MEMBER_COUNT_OUT_OF_BOUNDS")
    root_fd = _open_personal_local_directory(state_root, create=False)
    os.close(root_fd)
    preflight = []
    total = 0
    total_rows = 0
    total_vectors = 0
    for member in members:
        if type(member) is not LibraryMemberRef:
            raise TypeError("LIBRARY_MEMBER_REF_REQUIRED")
        startup, attempt_root, paths = _paths_for_member(state_root, member)
        attempt_fd, revision_fd = _open_member_directories(state_root, startup, attempt_root, paths)
        try:
            sizes = _member_file_sizes(paths, bounds.max_member_artifact_bytes, revision_fd)
        finally:
            os.close(attempt_fd)
            os.close(revision_fd)
        expected_sizes = dict(member.artifact_sizes)
        if sizes != expected_sizes:
            raise ValueError("LIBRARY_MEMBER_ARTIFACT_SIZE_CHANGED")
        member_size = _checked_sum(tuple(sizes.values()))
        if member_size > bounds.max_member_artifact_bytes:
            raise ValueError("LIBRARY_MEMBER_TOTAL_BYTES_EXCEEDED")
        total = _checked_sum((total, member_size))
        total_rows = _checked_sum((total_rows, member.persisted_window_count))
        total_vectors = _checked_sum((total_vectors, sizes["vectors.f32"]))
        if (total > bounds.max_total_artifact_bytes or total_rows > bounds.max_window_rows
                or total_rows > bounds.max_result_candidates or total_vectors > bounds.max_vector_bytes):
            raise ValueError("LIBRARY_PREPARATION_BOUNDS_EXCEEDED")
        preflight.append((startup, attempt_root, paths, sizes))
    # Authenticate every member's six files before any database, record, or vector parsing.
    for member, (startup, attempt_root, paths, sizes) in zip(members, preflight, strict=True):
        attempt_fd, revision_fd = _open_member_directories(state_root, startup, attempt_root, paths)
        try:
            _authenticate_member_artifacts(
                paths, dict(member.artifact_inventory), sizes, bounds.max_member_artifact_bytes, revision_fd,
            )
        finally:
            os.close(attempt_fd)
            os.close(revision_fd)
    return tuple(preflight)


def _compatibility_from_snapshot(snapshot: object) -> VideoWindowCompatibility:
    space = dict(snapshot.space)
    policy = dict(snapshot.policy)
    return VideoWindowCompatibility.from_dict({
        "video_space_id": snapshot.video_space_id,
        "runtime_identity": snapshot.runtime_identity,
        "profile_fingerprint": snapshot.runtime_identity,
        "representation_kind": space["representation_kind"],
        "model_identity": space["model_identity"],
        "processor_identity": space["processor_identity"],
        "encoder_contract": space["encoder_contract_id"],
        "d01_fingerprint": space["d01_fingerprint"],
        "semantic_space_id": snapshot.video_space_id,
        "dimension": space["dimension"],
        "dtype": space["dtype"],
        "normalization_tolerance": space["normalization_tolerance"],
        "window_construction": {"id": policy["window_construction_id"]},
        "sampling_policy": {"id": policy["sampling_policy_id"], "version": policy["sampling_policy_version"]},
        "preprocessing": {"id": policy["preprocessing_id"]},
        "stream_selection": {"id": policy["stream_selection_policy_id"]},
        "source_time_policy": {"id": policy["source_time_policy_id"]},
    })


def _verify_member(
    state_root: Path, member: LibraryMemberRef, bounds: PersonalLocalLibraryPreparationBounds,
    preflight: tuple[PersonalLocalStartupConfig, Path, object, dict[str, int]],
    expected_compatibility: VideoWindowCompatibility | None,
) -> tuple[object, object]:
    startup, attempt_root, paths, _sizes = preflight
    completion_raw = canonical_bytes(dict(member.completion_record))
    completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
        completion_raw, expected_sha256=member.completion_sha256,
    )
    attempt_fd, revision_fd = _open_member_directories(state_root, startup, attempt_root, paths)
    try:
        terminal_raw = _read_regular_file_at(attempt_fd, "terminal.json", max_bytes=bounds.max_manifest_bytes)
    finally:
        os.close(revision_fd)
        os.close(attempt_fd)
    if hashlib.sha256(terminal_raw).hexdigest() != member.terminal_sha256:
        raise ValueError("LIBRARY_MEMBER_TERMINAL_CHANGED")
    terminal = json.loads(terminal_raw)
    if (type(terminal) is not dict or terminal.get("disposition") != "SUCCEEDED"
            or terminal.get("attempt_id") != member.attempt_id
            or terminal.get("reservation_sha256") != member.reservation_sha256
            or terminal.get("finished_at") != member.finished_at
            or terminal.get("completion_sha256") != member.completion_sha256):
        raise ValueError("LIBRARY_MEMBER_TERMINAL_BINDING_INVALID")
    _require_persistent_search_retention(startup.retention_policy, member.finished_at)
    observed_snapshot, observed = read_persistent_personal_local_video_snapshot(
        paths, generation_id=member.video_generation_id, revision_id=member.video_revision_id,
        completion_raw=completion_raw, expected_completion_sha256=member.completion_sha256,
        expected_artifact_inventory_sha256=completion.artifact_inventory_sha256,
        startup_raw=canonical_bytes(dict(member.startup_config)), expected_startup_sha256=member.startup_sha256,
        attempt_id=member.attempt_id, expected_reservation_sha256=member.reservation_sha256,
        aggregate_read_bounds=PersonalLocalLibraryReadBounds(
            max_member_artifact_bytes=bounds.max_member_artifact_bytes,
            max_total_artifact_bytes=bounds.max_total_artifact_bytes,
            max_window_rows=bounds.max_window_rows,
            max_result_candidates=bounds.max_result_candidates,
            max_vector_bytes=min(bounds.max_vector_bytes, bounds.max_member_artifact_bytes),
        ),
    )
    expected_inventory = dict(member.artifact_inventory)
    actual_inventory = {filename: observed.artifact_inventory[logical]
                        for logical, filename in _ARTIFACT_NAMES.items()}
    if actual_inventory != expected_inventory:
        raise ValueError("LIBRARY_MEMBER_ARTIFACT_COMMITMENT_MISMATCH")
    if (observed.attempt_id != member.attempt_id
            or observed.workload_manifest_sha256 != member.workload_manifest_sha256
            or observed.source_identity != member.occurrence_id
            or observed.source_revision_id != member.source_revision_id
            or observed.source_sha256 != member.source_sha256
            or observed.temporal_binding_sha256 != member.temporal_binding_sha256
            or observed.persisted_window_count != member.persisted_window_count):
        raise ValueError("LIBRARY_MEMBER_SOURCE_OR_COMPLETION_MISMATCH")
    actual_compatibility = _compatibility_from_snapshot(observed_snapshot)
    if expected_compatibility is not None and actual_compatibility != expected_compatibility:
        raise ValueError("LIBRARY_MEMBER_COMPATIBILITY_MISMATCH")
    return observed_snapshot, actual_compatibility


def verify_library_member(
    *, state_root: str | Path, generation_id: str, revision_id: str, startup_raw: bytes,
    expected_startup_sha256: str, completion_raw: bytes, expected_completion_sha256: str,
    attempt_id: str, expected_reservation_sha256: str,
    preparation_bounds: PersonalLocalLibraryPreparationBounds,
) -> tuple[LibraryMemberRef, VideoWindowCompatibility]:
    """Create a member ref only after reopening its successful persisted artifact."""
    if type(preparation_bounds) is not PersonalLocalLibraryPreparationBounds:
        raise TypeError("LIBRARY_PREPARATION_BOUNDS_REQUIRED")
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=expected_startup_sha256,
    )
    completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
        completion_raw, expected_sha256=expected_completion_sha256,
    )
    supplied_root = Path(state_root)
    _verify_state_root_binding(supplied_root, startup)
    attempt_root = _attempt_directory(startup, attempt_id)
    paths = video_revision_paths(attempt_root, generation_id, revision_id)
    attempt_fd, revision_fd = _open_member_directories(supplied_root, startup, attempt_root, paths)
    try:
        pre = _member_file_sizes(paths, preparation_bounds.max_member_artifact_bytes, revision_fd)
        actual_inventory = _authenticate_member_artifacts(
            paths, {}, pre, preparation_bounds.max_member_artifact_bytes, revision_fd,
        )
        completion_inventory = {
            "manifest": actual_inventory["manifest.json"], "database": actual_inventory["index.sqlite"],
            "vectors": actual_inventory["vectors.f32"],
            "committed_mirror": actual_inventory["committed-mirror.json"],
            "finalization_intent": actual_inventory["finalization-intent.json"],
            "seal": actual_inventory["seal-receipt.json"],
        }
        if hashlib.sha256(canonical_bytes(completion_inventory)).hexdigest() != completion.artifact_inventory_sha256:
            raise ValueError("LIBRARY_MEMBER_ARTIFACT_COMMITMENT_MISMATCH")
        terminal_raw = _read_regular_file_at(
            attempt_fd, "terminal.json", max_bytes=preparation_bounds.max_manifest_bytes,
        )
    finally:
        os.close(revision_fd)
        os.close(attempt_fd)
    terminal = json.loads(terminal_raw)
    if (type(terminal) is not dict or terminal.get("disposition") != "SUCCEEDED"
            or terminal.get("completion_sha256") != expected_completion_sha256
            or terminal.get("reservation_sha256") != expected_reservation_sha256):
        raise ValueError("LIBRARY_MEMBER_TERMINAL_BINDING_INVALID")
    observed_snapshot, observed = read_persistent_personal_local_video_snapshot(
        paths, generation_id=generation_id, revision_id=revision_id,
        completion_raw=completion_raw, expected_completion_sha256=expected_completion_sha256,
        expected_artifact_inventory_sha256=completion.artifact_inventory_sha256,
        startup_raw=startup_raw, expected_startup_sha256=expected_startup_sha256,
        attempt_id=attempt_id, expected_reservation_sha256=expected_reservation_sha256,
        aggregate_read_bounds=PersonalLocalLibraryReadBounds(
            max_member_artifact_bytes=preparation_bounds.max_member_artifact_bytes,
            max_total_artifact_bytes=preparation_bounds.max_total_artifact_bytes,
            max_window_rows=preparation_bounds.max_window_rows,
            max_result_candidates=preparation_bounds.max_result_candidates,
            max_vector_bytes=min(preparation_bounds.max_vector_bytes,
                                 preparation_bounds.max_member_artifact_bytes),
        ),
    )
    artifact_inventory = {filename: observed.artifact_inventory[logical]
                          for logical, filename in _ARTIFACT_NAMES.items()}
    source = observed_snapshot.records[0].occurrence_bindings
    if len(source) != 1:
        raise ValueError("LIBRARY_MEMBER_SINGLE_OCCURRENCE_REQUIRED")
    occurrence = source[0]
    member_payload = {
        "attempt_id": attempt_id, "video_generation_id": generation_id, "video_revision_id": revision_id,
        "startup_sha256": expected_startup_sha256,
        "startup_config": json.loads(startup_raw),
        "workload_manifest_sha256": startup.workload_manifest_sha256,
        "reservation_sha256": expected_reservation_sha256,
        "completion_sha256": expected_completion_sha256, "completion_record": json.loads(completion_raw),
        "terminal_sha256": hashlib.sha256(terminal_raw).hexdigest(),
        "finished_at": terminal["finished_at"], "artifact_inventory": artifact_inventory,
        "artifact_sizes": pre, "occurrence_id": occurrence.occurrence_id,
        "source_revision_id": observed.source_revision_id, "source_sha256": observed.source_sha256,
        "temporal_binding_sha256": observed.temporal_binding_sha256,
        "persisted_window_count": observed.persisted_window_count,
    }
    return LibraryMemberRef.from_dict(member_payload), _compatibility_from_snapshot(observed_snapshot)


def _ensure_snapshot_directory(state_root: Path) -> Path:
    root_info = state_root.lstat()
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("LIBRARY_STATE_ROOT_UNSAFE")
    directory = state_root / "library-snapshots-v1"
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        pass
    info = directory.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("LIBRARY_SNAPSHOT_DIRECTORY_UNSAFE")
    return directory


def _existing_snapshot_directory(state_root: Path) -> Path:
    root_info = state_root.lstat()
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("LIBRARY_STATE_ROOT_UNSAFE")
    directory = state_root / "library-snapshots-v1"
    info = directory.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("LIBRARY_SNAPSHOT_DIRECTORY_UNSAFE")
    return directory


def _publish_bytes(directory: Path, digest: str, raw: bytes, *, max_bytes: int) -> None:
    final_name = digest + ".json"
    directory_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    temp_name = f".{digest}.{secrets.token_hex(12)}.tmp"
    try:
        temp_fd = os.open(temp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                          0o600, dir_fd=directory_fd)
        try:
            view = memoryview(raw)
            while view:
                written = os.write(temp_fd, view)
                if written <= 0:
                    raise OSError("LIBRARY_SNAPSHOT_SHORT_WRITE")
                view = view[written:]
            os.fsync(temp_fd)
        finally:
            os.close(temp_fd)
        try:
            os.link(temp_name, final_name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd,
                    follow_symlinks=False)
            os.fsync(directory_fd)
        except FileExistsError:
            existing = _read_regular_file_at(directory_fd, final_name, max_bytes=max_bytes)
            if existing != raw:
                raise ValueError("LIBRARY_SNAPSHOT_EXISTING_BYTES_MISMATCH")
        finally:
            try:
                os.unlink(temp_name, dir_fd=directory_fd)
            except FileNotFoundError:
                pass
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def publish_library_snapshot(
    *, state_root: str | Path, members: tuple[LibraryMemberRef, ...],
    compatibility: VideoWindowCompatibility,
    preparation_bounds: PersonalLocalLibraryPreparationBounds,
) -> PublishedLibrarySnapshot:
    if type(preparation_bounds) is not PersonalLocalLibraryPreparationBounds:
        raise TypeError("LIBRARY_PREPARATION_BOUNDS_REQUIRED")
    root = Path(state_root)
    preflights = _preflight_members(root, members, preparation_bounds)
    compatibility_seen: VideoWindowCompatibility | None = None
    for member, preflight in zip(members, preflights, strict=True):
        _snapshot, actual = _verify_member(root, member, preparation_bounds, preflight, compatibility)
        compatibility_seen = actual
    if compatibility_seen is None or compatibility_seen != compatibility:
        raise ValueError("LIBRARY_COMPATIBILITY_REQUIRED")
    snapshot = create_library_snapshot(members, compatibility, bounds=preparation_bounds)
    directory = _ensure_snapshot_directory(root)
    _publish_bytes(directory, snapshot.sha256, snapshot.canonical_bytes,
                   max_bytes=preparation_bounds.max_manifest_bytes)
    return snapshot


def read_library_snapshot(
    *, state_root: str | Path, expected_snapshot_sha256: str,
    preparation_bounds: PersonalLocalLibraryPreparationBounds,
) -> VerifiedLibrarySnapshot:
    if type(preparation_bounds) is not PersonalLocalLibraryPreparationBounds:
        raise TypeError("LIBRARY_PREPARATION_BOUNDS_REQUIRED")
    from .personal_local_library_snapshot import _require_digest
    _require_digest(expected_snapshot_sha256, "LIBRARY_SNAPSHOT_EXPECTED_DIGEST")
    root = Path(state_root)
    directory = _existing_snapshot_directory(root)
    raw = _read_regular_at(directory / (expected_snapshot_sha256 + ".json"),
                           preparation_bounds.max_manifest_bytes)
    snapshot = read_library_snapshot_document(
        raw, expected_sha256=expected_snapshot_sha256, bounds=preparation_bounds,
    )
    preflights = _preflight_members(root, snapshot.members, preparation_bounds)
    for member, preflight in zip(snapshot.members, preflights, strict=True):
        _verify_member(root, member, preparation_bounds, preflight, snapshot.compatibility)
    return snapshot
