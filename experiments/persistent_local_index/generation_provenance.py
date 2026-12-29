"""Versioned, content-addressed operational provenance for generation v2."""
from __future__ import annotations

import errno
import hashlib
import json
import os
import secrets
import sqlite3
import stat
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import NoReturn

from persistent_local_index.model_space import (
    GenerationSpec,
    canonical_json,
    generation_spec_from_manifest,
    load_manifest,
    validate_manifest_compatibility,
)
from persistent_local_index.siglip2_native import authentic_session_matches_space
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    read_committed_counts,
    read_generation_state,
    require_committed_geometry,
)

_HEX_DIGITS = frozenset("0123456789abcdef")
_EXCLUDED_SOURCE_DIRS = frozenset({"tests", "__pycache__"})


@dataclass(frozen=True)
class GenerationArtifactReceipt:
    schema_version: int
    provenance_contract_version: int
    artifact_revision: int
    base_receipt_sha256: str | None
    base_attestation_sha256: str | None
    generation_id: str
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
    model_identity: str
    model_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    runtime_identity: str
    device: str
    execution_authorization_ref: str
    producer_source_sha: str
    producer_source_tree_sha256: str
    source_sha256s: tuple[str, ...]
    committed_rows: int
    committed_vector_bytes: int
    artifacts: Mapping[str, Mapping[str, object]]


@dataclass(frozen=True)
class VerifiedGenerationAttestation:
    attestation_sha256: str
    generation_id: str
    receipt_sha256: str
    receipt: Mapping[str, object]
    reviewer_identity: str


@dataclass(frozen=True)
class VerifiedGenerationReceipt:
    receipt_sha256: str
    generation_id: str
    receipt: Mapping[str, object]


@dataclass(frozen=True)
class GenerationReviewAttestation:
    attestation_contract_version: int
    generation_id: str
    artifact_revision: int
    receipt_sha256: str
    artifacts: Mapping[str, Mapping[str, object]]
    reviewer_identity: str
    finding: str


def _canonical_digest(payload: Mapping[str, object]) -> tuple[bytes, str]:
    raw = canonical_json(payload).encode("utf-8")
    return raw, hashlib.sha256(raw).hexdigest()


def _fsync_directory(directory: Path) -> None:
    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    dir_fd = os.open(directory, flags)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


_DEFAULT_FSYNC_DIRECTORY = _fsync_directory


def _require_safe_dirfd_support() -> tuple[int, int]:
    """Fail closed unless POSIX no-follow and dir_fd primitives are supported."""
    required_ops = (os.open, os.mkdir, os.link, os.unlink, os.stat)
    o_directory = getattr(os, "O_DIRECTORY", None)
    o_nofollow = getattr(os, "O_NOFOLLOW", None)
    if o_directory is None or o_nofollow is None:
        raise ValueError("PROVENANCE_UNSUPPORTED_DIRFD_PLATFORM")
    if not all(op in os.supports_dir_fd for op in required_ops):
        raise ValueError("PROVENANCE_UNSUPPORTED_DIRFD_PLATFORM")
    if os.stat not in os.supports_follow_symlinks:
        raise ValueError("PROVENANCE_UNSUPPORTED_DIRFD_PLATFORM")
    o_cloexec = getattr(os, "O_CLOEXEC", 0)
    dir_flags = os.O_RDONLY | o_directory | o_nofollow | o_cloexec
    file_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | o_nofollow | o_cloexec
    return dir_flags, file_flags


def _validate_path_component(name: str, *, label: str) -> str:
    forbidden = ("/", os.sep, "\x00")
    if not name or name in (".", ".."):
        raise ValueError(f"PROVENANCE_UNSAFE_PATH:{label}:{name}")
    if any(sep in name for sep in forbidden):
        raise ValueError(f"PROVENANCE_UNSAFE_PATH:{label}:{name}")
    return name


def _verify_dir_fd(fd: int, label: str) -> int:
    if not stat.S_ISDIR(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError(f"PROVENANCE_UNSAFE_PATH:{label}")
    return fd


def _open_root_dir_fd(root: Path, dir_flags: int) -> int:
    try:
        fd = os.open(os.fspath(root), dir_flags)
    except OSError as exc:
        raise ValueError(f"PROVENANCE_UNSAFE_PATH:root:{root}") from exc
    return _verify_dir_fd(fd, f"root:{root}")


def _open_existing_child_dir_fd(parent_fd: int, name: str, dir_flags: int) -> int | None:
    try:
        return os.open(name, dir_flags, dir_fd=parent_fd)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError(f"PROVENANCE_UNSAFE_PATH:{name}") from exc


def _ensure_child_dir_at(parent_fd: int, name: str) -> None:
    try:
        os.mkdir(name, 0o755, dir_fd=parent_fd)
    except FileExistsError:
        return


def _open_child_dir_fd_strict(parent_fd: int, name: str, dir_flags: int) -> int:
    try:
        return os.open(name, dir_flags, dir_fd=parent_fd)
    except OSError as exc:
        raise ValueError(f"PROVENANCE_UNSAFE_PATH:{name}") from exc


def _open_or_create_child_dir_fd(parent_fd: int, name: str, dir_flags: int) -> int:
    _validate_path_component(name, label="ancestor")
    fd = _open_existing_child_dir_fd(parent_fd, name, dir_flags)
    if fd is None:
        _ensure_child_dir_at(parent_fd, name)
        fd = _open_child_dir_fd_strict(parent_fd, name, dir_flags)
    return _verify_dir_fd(fd, name)


def _open_publication_dir_chain(
    generation_root: Path, relative_dirs: tuple[str, ...], dir_flags: int
) -> list[int]:
    fds: list[int] = []
    try:
        current_fd = _open_root_dir_fd(generation_root, dir_flags)
        fds.append(current_fd)
        for name in relative_dirs:
            current_fd = _open_or_create_child_dir_fd(current_fd, name, dir_flags)
            fds.append(current_fd)
        return fds
    except BaseException:
        for fd in reversed(fds):
            os.close(fd)
        raise


def _verify_parent_chain(dir_fds: Sequence[int]) -> None:
    """Verify each opened child directory still has its validated parent as '..'."""
    for parent_fd, child_fd in zip(dir_fds, dir_fds[1:]):
        parent_st = os.fstat(parent_fd)
        dotdot_st = os.stat("..", dir_fd=child_fd, follow_symlinks=False)
        if (dotdot_st.st_dev, dotdot_st.st_ino) != (parent_st.st_dev, parent_st.st_ino):
            raise ValueError("PROVENANCE_DIRECTORY_RELOCATED")


def _refuse_existing_target(
    dir_fd: int, filename: str, *, already_exists_error: str
) -> None:
    try:
        st = os.stat(filename, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    if stat.S_ISREG(st.st_mode):
        raise ValueError(already_exists_error)
    raise ValueError(f"PROVENANCE_UNSAFE_TARGET:{filename}")


def _create_staged_temp_fd(dir_fd: int, stem: str, file_flags: int) -> tuple[int, str]:
    for _ in range(16):
        tmp_name = f".{stem}-{secrets.token_hex(12)}.tmp"
        try:
            fd = os.open(tmp_name, file_flags, 0o600, dir_fd=dir_fd)
            return fd, tmp_name
        except FileExistsError:
            continue
    raise OSError(errno.EEXIST, "Unable to allocate unique provenance staging file")


def _unlink_if_present_at(dir_fd: int, name: str) -> None:
    try:
        os.unlink(name, dir_fd=dir_fd)
    except FileNotFoundError:
        pass


def _stage_temp_file_at(
    dir_fd: int, stem: str, raw: bytes, file_flags: int
) -> str:
    fd, tmp_name = _create_staged_temp_fd(dir_fd, stem, file_flags)
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = -1
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchmod(stream.fileno(), 0o444)
    except BaseException:
        if fd >= 0:
            os.close(fd)
        _unlink_if_present_at(dir_fd, tmp_name)
        raise
    return tmp_name


def _link_staged_file_at(
    dir_fds: Sequence[int], tmp_name: str, filename: str, *, already_exists_error: str
) -> None:
    _verify_parent_chain(dir_fds)
    target_fd = dir_fds[-1]
    try:
        os.link(tmp_name, filename, src_dir_fd=target_fd, dst_dir_fd=target_fd)
    except FileExistsError as exc:
        _refuse_existing_target(target_fd, filename, already_exists_error=already_exists_error)
        raise ValueError(already_exists_error) from exc


def _write_immutable_exclusive(
    generation_root: Path,
    relative_dirs: tuple[str, ...],
    filename: str,
    raw: bytes,
    *,
    already_exists_error: str,
) -> None:
    """Stage immutable bytes and publish via dir_fd-relative exclusive hard link.

    Traverses from ``generation_root`` through ``relative_dirs`` using
    ``O_DIRECTORY | O_NOFOLLOW`` descriptors, then stages, links, unlinks, and
    fsyncs strictly relative to the validated publication directory descriptor.
    """
    _validate_path_component(filename, label="filename")
    dir_flags, file_flags = _require_safe_dirfd_support()
    dir_fds = _open_publication_dir_chain(generation_root, relative_dirs, dir_flags)
    try:
        target_fd = dir_fds[-1]
        _verify_parent_chain(dir_fds)
        _refuse_existing_target(target_fd, filename, already_exists_error=already_exists_error)
        tmp_name = _stage_temp_file_at(target_fd, Path(filename).stem, raw, file_flags)
        try:
            _link_staged_file_at(
                dir_fds, tmp_name, filename, already_exists_error=already_exists_error
            )
        finally:
            _unlink_if_present_at(target_fd, tmp_name)
        os.fsync(target_fd)
        if _fsync_directory is not _DEFAULT_FSYNC_DIRECTORY:
            _fsync_directory(generation_root.joinpath(*relative_dirs))
    finally:
        for fd in reversed(dir_fds):
            os.close(fd)


def _artifact(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{path.name}")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            size += len(block)
            digest.update(block)
    return {"sha256": digest.hexdigest(), "size_bytes": size}


def artifact_set(paths: GenerationPaths, spec: GenerationSpec) -> tuple[dict[str, object], int, int]:
    validate_manifest_compatibility(load_manifest(paths.manifest), spec)
    if Path(str(paths.database) + "-wal").exists() or Path(str(paths.database) + "-shm").exists():
        raise ValueError("PROVENANCE_SQLITE_WAL_AMBIGUOUS")
    conn = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows, vector_bytes = read_committed_counts(conn)
        state = read_generation_state(conn)
        require_committed_geometry(rows, vector_bytes, spec.space.embedding_dim * 4)
        expected_state = {
            "generation_id": spec.generation_id,
            "schema_version": spec.schema_version,
            "space_id": spec.space_id,
            "sampling_policy_id": spec.sampling_policy_id,
            "sampling_policy_version": spec.sampling_policy_version,
            "sampling_interval_seconds": spec.sampling_interval_seconds,
            "provenance_contract_version": spec.provenance_contract_version,
        }
        if any(state.get(key) != value for key, value in expected_state.items()):
            raise ValueError("PROVENANCE_DATABASE_IDENTITY_MISMATCH")
    finally:
        conn.close()
    vector_size = paths.vectors.stat().st_size if paths.vectors.exists() else 0
    if vector_size != vector_bytes:
        raise ValueError(f"PROVENANCE_VECTOR_PREFIX_MISMATCH:{vector_size}!={vector_bytes}")
    return ({"manifest": _artifact(paths.manifest), "database": _artifact(paths.database),
             "vectors": _artifact(paths.vectors)}, rows, vector_bytes)


def _complete_source_hashes(paths: GenerationPaths) -> tuple[str, ...]:
    conn = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    try:
        return tuple(row[0] for row in conn.execute(
            "SELECT DISTINCT source_sha256 FROM source_objects WHERE state='COMPLETE' ORDER BY source_sha256"
        ))
    finally:
        conn.close()


def _is_lowercase_hex(value: object, length: int) -> bool:
    return (
        isinstance(value, str)
        and len(value) == length
        and set(value) <= _HEX_DIGITS
    )


def _producer_source_root() -> Path:
    return Path(__file__).resolve().parent


_GIT_REVISION_TIMEOUT_SECONDS = 10.0


def _producer_source_sha() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parents[2],
            check=True,
            capture_output=True,
            text=True,
            timeout=_GIT_REVISION_TIMEOUT_SECONDS,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError("PRODUCER_SOURCE_REVISION_UNAVAILABLE") from exc


def _is_excluded_source_entry(name: str) -> bool:
    return name.startswith(".") or name in _EXCLUDED_SOURCE_DIRS


def _prune_source_dirnames(dirnames: list[str]) -> list[str]:
    return sorted(name for name in dirnames if not _is_excluded_source_entry(name))


def _relative_source_error_target(package_root: Path, filename: object) -> str:
    if not isinstance(filename, (str, os.PathLike)):
        return "."
    target = Path(filename)
    if target.is_relative_to(package_root):
        return target.relative_to(package_root).as_posix()
    return target.name or "."


def _raise_source_tree_traversal_error(
    package_root: Path, exc: OSError
) -> NoReturn:
    rel_target = _relative_source_error_target(package_root, exc.filename)
    raise ValueError(f"PRODUCER_SOURCE_TREE_TRAVERSAL_FAILED:{rel_target}") from exc


def _lstat_source_mode(path: Path, rel_posix: str) -> int:
    try:
        return os.lstat(path).st_mode
    except OSError as exc:
        raise ValueError(
            f"PRODUCER_SOURCE_TREE_TRAVERSAL_FAILED:{rel_posix}"
        ) from exc


def _require_regular_source_file(path: Path, rel_posix: str) -> None:
    mode = _lstat_source_mode(path, rel_posix)
    if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
        raise ValueError(f"PRODUCER_SOURCE_TREE_NON_REGULAR_FILE:{rel_posix}")


def _require_regular_source_dir(path: Path, rel_posix: str) -> None:
    mode = _lstat_source_mode(path, rel_posix)
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        raise ValueError(f"PRODUCER_SOURCE_TREE_SYMLINK_DIR:{rel_posix}")


def _validate_source_directories(
    package_root: Path, directory: Path, dirnames: list[str]
) -> None:
    for name in dirnames:
        full_path = directory / name
        rel_posix = full_path.relative_to(package_root).as_posix()
        _require_regular_source_dir(full_path, rel_posix)


def _directory_python_entries(
    package_root: Path, directory: Path, names: list[str]
) -> list[tuple[str, Path]]:
    entries: list[tuple[str, Path]] = []
    for name in names:
        if name.startswith(".") or not name.endswith(".py"):
            continue
        full_path = directory / name
        rel_posix = full_path.relative_to(package_root).as_posix()
        _require_regular_source_file(full_path, rel_posix)
        entries.append((rel_posix, full_path))
    return entries


def _collect_producer_source_files(package_root: Path) -> list[tuple[str, Path]]:
    discovered: list[tuple[str, Path]] = []
    for current_dir, dirnames, filenames in os.walk(
        package_root,
        followlinks=False,
        onerror=lambda exc: _raise_source_tree_traversal_error(package_root, exc),
    ):
        dirnames[:] = _prune_source_dirnames(dirnames)
        current_path = Path(current_dir)
        _validate_source_directories(package_root, current_path, dirnames)
        discovered.extend(
            _directory_python_entries(
                package_root, current_path, filenames + dirnames
            )
        )
    if not discovered:
        raise ValueError("PRODUCER_SOURCE_TREE_EMPTY")
    return sorted(discovered, key=lambda item: item[0])


def _producer_source_tree_sha256(package_root: Path) -> str:
    hasher = hashlib.sha256()
    for rel_posix, full_path in _collect_producer_source_files(package_root):
        content = full_path.read_bytes()
        header = f"{rel_posix}\0{len(content)}\0".encode()
        hasher.update(header)
        hasher.update(content)
    return hasher.hexdigest()


def _validate_finalize_session(spec: GenerationSpec, session: object) -> None:
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")


def _validate_finalize_metadata(
    revision: int, execution_authorization_ref: str
) -> None:
    if revision < 1:
        raise ValueError("PROVENANCE_REVISION_INVALID")
    if not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")


def finalize_generation_receipt(
    paths: GenerationPaths, spec: GenerationSpec, session: object, *, revision: int,
    base_receipt_sha256: str | None = None, base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
) -> GenerationArtifactReceipt:
    _validate_finalize_session(spec, session)
    _validate_finalize_metadata(revision, execution_authorization_ref)
    artifacts, rows, vector_bytes = artifact_set(paths, spec)
    profile = session.profile
    source_sha256s = _complete_source_hashes(paths)
    producer_source_sha = _producer_source_sha()
    producer_source_tree_sha256 = _producer_source_tree_sha256(_producer_source_root())
    receipt = GenerationArtifactReceipt(
        spec.schema_version, 1, revision, base_receipt_sha256, base_attestation_sha256,
        spec.generation_id, spec.space_id, spec.sampling_policy_id,
        spec.sampling_policy_version, spec.sampling_interval_seconds,
        spec.selected_stream_policy, profile.model_id, profile.frozen_revision,
        profile.weights_sha256, profile.processor_digest, profile.image_preprocessing_digest,
        session.runtime_identity, session.device, execution_authorization_ref,
        producer_source_sha, producer_source_tree_sha256, source_sha256s,
        rows, vector_bytes, artifacts,
    )
    payload = asdict(receipt)
    raw, digest = _canonical_digest(payload)
    _write_immutable_exclusive(
        paths.root,
        ("provenance", "receipts"),
        f"{digest}.json",
        raw,
        already_exists_error="PROVENANCE_RECEIPT_ALREADY_EXISTS",
    )
    return receipt


def _read_receipt_bytes(
    paths: GenerationPaths, receipt_sha256: str
) -> tuple[bytes, object]:
    if not _is_lowercase_hex(receipt_sha256, 64):
        raise ValueError("RECEIPT_DIGEST_INVALID")
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha256}.json"
    try:
        raw = receipt_path.read_bytes()
        return raw, json.loads(raw)
    except (OSError, ValueError) as exc:
        raise ValueError("RECEIPT_NOT_FOUND_OR_INVALID") from exc


def _load_verified_receipt_json(
    paths: GenerationPaths, receipt_sha256: str
) -> dict[str, object]:
    raw, receipt = _read_receipt_bytes(paths, receipt_sha256)
    canonical_receipt = canonical_json(receipt).encode()
    if (
        raw != canonical_receipt
        or hashlib.sha256(canonical_receipt).hexdigest() != receipt_sha256
    ):
        raise ValueError("RECEIPT_DIGEST_MISMATCH")
    if not isinstance(receipt, dict) or receipt.get("generation_id") != paths.root.name:
        raise ValueError("RECEIPT_GENERATION_MISMATCH")
    return receipt


def _expected_receipt_fields(
    spec: GenerationSpec, rows: int, vector_bytes: int
) -> dict[str, object]:
    return {
        "schema_version": spec.schema_version,
        "provenance_contract_version": 1,
        "space_id": spec.space_id,
        "generation_id": spec.generation_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "model_identity": spec.space.model_identity,
        "model_revision": spec.space.frozen_revision,
        "weights_sha256": spec.space.weights_sha256,
        "processor_digest": spec.space.processor_digest,
        "image_preprocessing_digest": spec.space.image_preprocessing_digest,
        "committed_rows": rows,
        "committed_vector_bytes": vector_bytes,
    }


def _receipt_metadata_valid(
    receipt: Mapping[str, object],
    expected_fields: Mapping[str, object],
    current_artifacts: Mapping[str, object],
) -> bool:
    revision = receipt.get("artifact_revision")
    return (
        all(receipt.get(key) == value for key, value in expected_fields.items())
        and isinstance(revision, int)
        and not isinstance(revision, bool)
        and revision >= 1
        and bool(receipt.get("runtime_identity"))
        and bool(receipt.get("execution_authorization_ref"))
        and receipt.get("artifacts") == current_artifacts
    )


def _receipt_digests_valid(
    receipt: Mapping[str, object], current_source_shas: tuple[str, ...]
) -> bool:
    producer_sha = receipt.get("producer_source_sha")
    tree_sha = receipt.get("producer_source_tree_sha256")
    source_shas = receipt.get("source_sha256s")
    valid_producer = _is_lowercase_hex(producer_sha, 40) or _is_lowercase_hex(
        producer_sha, 64
    )
    valid_sources = (
        isinstance(source_shas, list)
        and all(_is_lowercase_hex(value, 64) for value in source_shas)
        and tuple(source_shas) == current_source_shas
    )
    return valid_producer and _is_lowercase_hex(tree_sha, 64) and valid_sources


def _verify_generation_receipt(
    paths: GenerationPaths, receipt_sha256: str,
) -> VerifiedGenerationReceipt:
    receipt = _load_verified_receipt_json(paths, receipt_sha256)
    spec = generation_spec_from_manifest(load_manifest(paths.manifest))
    current_artifacts, rows, vector_bytes = artifact_set(paths, spec)
    current_source_shas = _complete_source_hashes(paths)
    expected_fields = _expected_receipt_fields(spec, rows, vector_bytes)
    if not (
        _receipt_metadata_valid(receipt, expected_fields, current_artifacts)
        and _receipt_digests_valid(receipt, current_source_shas)
    ):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationReceipt(receipt_sha256, paths.root.name, receipt)


def write_generation_review_attestation(
    paths: GenerationPaths, receipt_sha256: str, *, reviewer_identity: str, finding: str,
) -> str:
    """Persist a separate review record after verifying the provisional receipt bytes.

    Reviewer identity and finding are supplied evidence; this API does not
    authenticate the reviewer. The Owner-approved digest remains the trust input.
    """
    identity = reviewer_identity.strip()
    review_finding = finding.strip()
    if not identity or not review_finding:
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    root_lock_path = paths.root.parent / ".creation.lock"
    with WriterLock.existing_shared(root_lock_path):
        with WriterLock.existing_shared(paths.lock):
            verified = _verify_generation_receipt(paths, receipt_sha256)
            attestation = GenerationReviewAttestation(
                1, verified.generation_id,
                int(verified.receipt["artifact_revision"]), receipt_sha256,
                verified.receipt["artifacts"], identity, review_finding,
            )
            raw, digest = _canonical_digest(asdict(attestation))
            _write_immutable_exclusive(
                paths.root,
                ("provenance", "attestations"),
                f"{digest}.json",
                raw,
                already_exists_error="PROVENANCE_ATTESTATION_ALREADY_EXISTS",
            )
    return digest


def verify_generation_attestation(
    paths: GenerationPaths, expected_attestation_sha256: str,
) -> VerifiedGenerationAttestation:
    if len(expected_attestation_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_attestation_sha256):
        raise ValueError("ATTESTATION_DIGEST_INVALID")
    att_path = paths.root / "provenance" / "attestations" / f"{expected_attestation_sha256}.json"
    try:
        att_raw = att_path.read_bytes()
        att = json.loads(att_raw)
    except (OSError, ValueError) as exc:
        raise ValueError("ATTESTATION_NOT_FOUND_OR_INVALID") from exc
    canonical_att = canonical_json(att).encode("utf-8")
    if att_raw != canonical_att or hashlib.sha256(canonical_att).hexdigest() != expected_attestation_sha256:
        raise ValueError("ATTESTATION_DIGEST_MISMATCH")
    required_fields = {
        "attestation_contract_version", "generation_id", "artifact_revision",
        "receipt_sha256", "artifacts", "reviewer_identity", "finding",
    }
    if not isinstance(att, dict) or not required_fields <= set(att):
        raise ValueError("ATTESTATION_SHAPE_INVALID")
    if (att["attestation_contract_version"] != 1
            or not isinstance(att["reviewer_identity"], str)
            or not att["reviewer_identity"].strip()
            or not isinstance(att["finding"], str)
            or not att["finding"].strip()):
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    if att["generation_id"] != paths.root.name:
        raise ValueError("ATTESTATION_GENERATION_MISMATCH")
    receipt_sha = str(att["receipt_sha256"])
    verified_receipt = _verify_generation_receipt(paths, receipt_sha)
    receipt = verified_receipt.receipt
    if (att.get("artifact_revision") != receipt.get("artifact_revision")
            or receipt.get("artifacts") != att.get("artifacts")):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationAttestation(
        expected_attestation_sha256, paths.root.name, receipt_sha, receipt,
        att["reviewer_identity"])
