"""Private symlink-safe I/O and atomic evidence sealing helpers for preview authorization.

Provides canonical JSON serialization, symlink-ancestor rejection, O_NOFOLLOW
regular-file reading, and atomic evidence publication in small, flat helpers.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

_DARWIN_SYSTEM_ALIASES = frozenset({(os.sep, "tmp"), (os.sep, "var"), (os.sep, "etc")})


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize ``value`` as canonical UTF-8 JSON bytes without NaN."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _read_symlink_target(path: Path) -> str:
    try:
        return os.readlink(path)
    except OSError:
        return ""


def _is_darwin_alias_candidate(ancestors: tuple[str, ...]) -> bool:
    if sys.platform != "darwin":
        return False
    return ancestors[:2] in _DARWIN_SYSTEM_ALIASES


def _is_private_symlink(component: str) -> bool:
    target_link = _read_symlink_target(Path(os.sep, component))
    return target_link in (f"private/{component}", f"/private/{component}")


def _resolve_darwin_alias(root: str, component: str) -> tuple[Path, int]:
    if _is_private_symlink(component):
        return Path(os.sep, "private", component), 2
    return Path(root), 1


def _darwin_private_alias(ancestors: tuple[str, ...]) -> tuple[Path, int]:
    """Skip macOS system root aliases (/tmp, /var, /etc -> /private/*) when safe."""
    if not _is_darwin_alias_candidate(ancestors):
        return Path(ancestors[0]), 1
    return _resolve_darwin_alias(ancestors[0], ancestors[1])


def _handle_missing_ancestor(
    cur: Path,
    *,
    label: str,
    allow_missing: bool,
    exc: OSError,
) -> None:
    if not allow_missing:
        raise ValueError(f"cannot stat {label} parent: {cur}") from exc


def _lstat_ancestor(cur: Path, *, label: str, allow_missing: bool) -> os.stat_result | None:
    try:
        return os.lstat(cur)
    except FileNotFoundError as exc:
        _handle_missing_ancestor(cur, label=label, allow_missing=allow_missing, exc=exc)
        return None
    except OSError as exc:
        raise ValueError(f"cannot stat {label} parent: {cur}") from exc


def _reject_symlink_mode(st_mode: int, message: str) -> None:
    if stat.S_ISLNK(st_mode):
        raise ValueError(message)


def _check_ancestor_component(cur: Path, *, label: str, allow_missing: bool) -> None:
    """Ensure a single ancestor path component is not a symlink."""
    info = _lstat_ancestor(cur, label=label, allow_missing=allow_missing)
    if info is None:
        return
    _reject_symlink_mode(info.st_mode, f"{label} parent is a symlink: {cur}")


def _absolute_raw_path(target: Path) -> Path:
    if target.is_absolute():
        return target
    return Path(os.getcwd()) / target


def _walk_ancestors(
    ancestors: tuple[str, ...],
    *,
    label: str,
    allow_missing: bool,
) -> None:
    cur, start_idx = _darwin_private_alias(ancestors)
    for comp in ancestors[start_idx:]:
        cur = cur / comp
        _check_ancestor_component(cur, label=label, allow_missing=allow_missing)


def reject_symlink_ancestors(
    target: Path,
    *,
    label: str = "preview evidence",
    allow_missing: bool = False,
) -> None:
    """Reject any symlink in ancestor directory components of ``target``."""
    parts = _absolute_raw_path(target).parts
    if len(parts) <= 2:
        return
    _walk_ancestors(parts[:-1], label=label, allow_missing=allow_missing)


def _raise_open_error(exc: OSError, target: Path, *, label: str) -> None:
    if exc.errno == errno.ELOOP:
        raise ValueError(f"{label} path is a symlink: {target}") from exc
    raise ValueError(f"cannot open {label} file: {target}") from exc


def _handle_missing_open(
    exc: OSError,
    target: Path,
    *,
    label: str,
    allow_missing: bool,
) -> None:
    if not allow_missing:
        raise ValueError(f"cannot open {label} file: {target}") from exc


def _open_nofollow_readonly(
    target: Path,
    *,
    label: str,
    allow_missing: bool = False,
) -> int | None:
    """Open ``target`` read-only without following symlinks or blocking on FIFOs."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        return os.open(os.fspath(target), flags)
    except FileNotFoundError as exc:
        _handle_missing_open(exc, target, label=label, allow_missing=allow_missing)
        return None
    except OSError as exc:
        _raise_open_error(exc, target, label=label)
        return None


def _close_fd_safely(fd: int) -> None:
    if fd >= 0:
        os.close(fd)


def _assert_regular_fd(fd: int, target: Path, *, label: str) -> None:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"{label} path must be a regular file: {target}")


def _read_regular_fd(fd: int, target: Path, *, label: str) -> bytes:
    """Verify ``fd`` refers to a regular file, read all bytes, and always close ``fd``."""
    try:
        _assert_regular_fd(fd, target, label=label)
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            return stream.read()
    finally:
        _close_fd_safely(fd)


def read_regular_nofollow_bytes(target: Path, *, label: str) -> bytes:
    """Reject symlink ancestors, open ``target`` with O_NOFOLLOW, and read regular file bytes."""
    reject_symlink_ancestors(target, label=label)
    fd = _open_nofollow_readonly(target, label=label)
    if fd is None:
        raise ValueError(f"cannot open {label} file: {target}")
    return _read_regular_fd(fd, target, label=label)


def _hash_regular_fd(fd: int, target: Path, *, label: str) -> tuple[int, str]:
    """Verify ``fd`` is a regular file, stream SHA-256 and byte count, and always close ``fd``."""
    try:
        _assert_regular_fd(fd, target, label=label)
        digest = hashlib.sha256()
        total = 0
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                total += len(chunk)
                digest.update(chunk)
        return total, digest.hexdigest()
    finally:
        _close_fd_safely(fd)


def sha256_regular_nofollow(target: Path, *, label: str) -> tuple[int, str]:
    """Reject symlink ancestors, open ``target`` with O_NOFOLLOW, and return (size, sha256)."""
    reject_symlink_ancestors(target, label=label)
    fd = _open_nofollow_readonly(target, label=label)
    if fd is None:
        raise ValueError(f"cannot open {label} file: {target}")
    return _hash_regular_fd(fd, target, label=label)


def _assert_matching_bytes(existing: bytes, expected_data: bytes, target: Path) -> None:
    if existing != expected_data:
        raise ValueError(f"sealed preview evidence differs: {target}")


def _verify_existing_evidence_target(target: Path, expected_data: bytes) -> bool:
    """Return True if ``target`` already holds ``expected_data``, False if absent."""
    fd = _open_nofollow_readonly(target, label="preview evidence target", allow_missing=True)
    if fd is None:
        return False
    existing = _read_regular_fd(fd, target, label="preview evidence target")
    _assert_matching_bytes(existing, expected_data, target)
    return True


def _lstat_if_exists(path: Path) -> os.stat_result | None:
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None


def lstat_path_exists(target: Path) -> bool:
    """Return True if ``target`` exists as any directory entry (including symlinks)."""
    return _lstat_if_exists(target) is not None


def _reject_symlink_root(root_path: Path) -> None:
    root_lstat = _lstat_if_exists(root_path)
    if root_lstat is None:
        return
    _reject_symlink_mode(root_lstat.st_mode, f"authorized_output_root is a symlink: {root_path}")


def _reject_parent_traversal(target: Path) -> None:
    if ".." in target.parts:
        raise ValueError(f"preview evidence path outside authorized output root: {target}")


def ensure_within_output_root(
    target: Path,
    authorized_output_root: str | os.PathLike[str],
) -> None:
    """Reject symlinked roots and paths escaping ``authorized_output_root``."""
    _reject_parent_traversal(target)
    root_path = Path(authorized_output_root)
    reject_symlink_ancestors(root_path, label="preview evidence", allow_missing=True)
    _reject_symlink_root(root_path)
    candidate = target.parent.resolve() / target.name
    try:
        candidate.relative_to(root_path.resolve())
    except ValueError as exc:
        raise ValueError(f"preview evidence path outside authorized output root: {target}") from exc


def prepare_sealed_parent(target: Path) -> None:
    """Create parent directory if needed and verify it is a real directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    parent_stat = os.lstat(target.parent)
    msg = f"preview evidence parent must be a real directory: {target.parent}"
    _reject_symlink_mode(parent_stat.st_mode, msg)
    if not stat.S_ISDIR(parent_stat.st_mode):
        raise ValueError(msg)


def fsync_directory(directory: Path) -> None:
    """Fsync ``directory`` after linking a sealed artifact without swallowing failures."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    directory_fd = os.open(directory, flags)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def _confirm_existing_evidence(target: Path, data: bytes) -> None:
    if not _verify_existing_evidence_target(target, data):
        raise ValueError(f"sealed preview evidence conflict: {target}")


def _link_or_verify_existing(temporary: str, target: Path, data: bytes) -> None:
    try:
        os.link(temporary, target)
    except FileExistsError:
        _confirm_existing_evidence(target, data)


def _unlink_if_exists(path: str) -> None:
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def _write_temp_and_link(target: Path, data: bytes) -> None:
    """Write ``data`` to a sibling temp file, fsync, and link exclusively to ``target``."""
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = -1
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _link_or_verify_existing(temporary, target, data)
    finally:
        _close_fd_safely(fd)
        _unlink_if_exists(temporary)


def _serialize_evidence_record(record: Mapping[str, Any]) -> bytes:
    if not isinstance(record, Mapping):
        raise TypeError("evidence record must be a mapping")
    return canonical_json_bytes(dict(record)) + b"\n"


def _check_optional_output_root(
    target: Path,
    authorized_output_root: str | os.PathLike[str] | None,
) -> None:
    if authorized_output_root is not None:
        ensure_within_output_root(target, authorized_output_root)


def seal_regular_file_bytes(
    data: bytes,
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
    label: str = "preview evidence",
) -> Path:
    """Publish raw bytes atomically without following symlinks and fsync parent dir."""
    target = Path(path)
    reject_symlink_ancestors(target, label=label, allow_missing=True)
    _check_optional_output_root(target, authorized_output_root)
    prepare_sealed_parent(target)
    if not _verify_existing_evidence_target(target, data):
        _write_temp_and_link(target, data)
    fsync_directory(target.parent)
    return target


def seal_preview_evidence_file(
    record: Mapping[str, Any],
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> Path:
    """Publish one canonical JSON preview evidence file atomically without following symlinks."""
    data = _serialize_evidence_record(record)
    return seal_regular_file_bytes(
        data,
        path,
        authorized_output_root=authorized_output_root,
        label="preview evidence",
    )


def _extract_optional_attempt_id(record: Mapping[str, Any], label: str) -> str | None:
    if "attempt_id" not in record:
        return None
    value = record["attempt_id"]
    if not isinstance(value, str):
        raise ValueError(f"{label} attempt_id must be a non-empty string")  # noqa: TRY004
    if not value.strip():
        raise ValueError(f"{label} attempt_id must be a non-empty string")
    return value


def _validate_pair_attempt_ids(
    verifier: Mapping[str, Any],
    technical_qc: Mapping[str, Any],
) -> None:
    verifier_attempt = _extract_optional_attempt_id(verifier, "verifier")
    qc_attempt = _extract_optional_attempt_id(technical_qc, "technical_qc")
    if verifier_attempt is None:
        return
    if qc_attempt is None:
        return
    if verifier_attempt != qc_attempt:
        raise ValueError("preview evidence pair attempt_id mismatch")


def seal_preview_evidence_pair(
    verifier: Mapping[str, Any],
    technical_qc: Mapping[str, Any],
    *,
    output_root: Path,
) -> tuple[Path, Path]:
    """Seal verifier.json and technical-qc.json atomically inside ``output_root``."""
    _validate_pair_attempt_ids(verifier, technical_qc)
    verifier_path = seal_preview_evidence_file(
        verifier, output_root / "verifier.json", authorized_output_root=output_root,
    )
    qc_path = seal_preview_evidence_file(
        technical_qc, output_root / "technical-qc.json", authorized_output_root=output_root,
    )
    return verifier_path, qc_path


def prepare_receipt_target(
    target: Path,
    authorized_output_root: str | os.PathLike[str] | None,
) -> None:
    """Reject symlink ancestors, enforce root containment, and prepare the receipt parent dir."""
    reject_symlink_ancestors(target, label="preview receipt", allow_missing=True)
    _check_optional_output_root(target, authorized_output_root)
    prepare_sealed_parent(target)


def fsync_receipt_parent(
    target: Path,
    durability_error_cls: type[Exception],
) -> None:
    """Confirm parent-directory durability without rolling back a visible receipt."""
    try:
        fsync_directory(target.parent)
    except OSError as exc:
        raise durability_error_cls(
            f"RECEIPT_VISIBLE_DURABILITY_UNCONFIRMED: receipt visibly committed at {target} "
            f"but parent-directory fsync failed: {exc}",
            receipt_path=target,
            receipt_visible=True,
            durability_confirmed=False,
        ) from exc


def _write_temp_bytes(target: Path, data: bytes) -> str:
    """Write ``data`` to a sibling temporary file and fsync it before linking."""
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = -1
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        _close_fd_safely(fd)
        _unlink_if_exists(temporary)
        raise
    return temporary


def _link_or_verify_receipt(temporary: str, target: Path, verify_existing: Any) -> None:
    try:
        os.link(temporary, target)
    except FileExistsError:
        verify_existing(target)


def write_sealed_receipt_bytes(
    target: Path,
    data: bytes,
    *,
    verify_existing: Any,
    durability_error_cls: type[Exception],
) -> Path:
    """Publish sealed receipt bytes atomically with collision checks and parent fsync."""
    if lstat_path_exists(target):
        verify_existing(target)
        fsync_receipt_parent(target, durability_error_cls)
        return target
    temporary = _write_temp_bytes(target, data)
    try:
        _link_or_verify_receipt(temporary, target, verify_existing)
    finally:
        _unlink_if_exists(temporary)
    fsync_receipt_parent(target, durability_error_cls)
    return target


def _check_optional_evidence_field(
    evidence: Mapping[str, Any],
    key: str,
    allowed_values: set[Any],
    error_message: str,
) -> None:
    if key not in evidence:
        return
    if evidence[key] not in allowed_values:
        raise ValueError(error_message)


def check_evidence_source_identity(
    evidence: Mapping[str, Any],
    receipt_value: Mapping[str, Any],
    name: str,
) -> None:
    """Validate source and output identity fields when present in evidence JSON."""
    source_err = f"SUCCEEDED preview {name} source identity mismatch"
    _check_optional_evidence_field(
        evidence,
        "source_revision_id",
        {receipt_value["source"]["source_revision_id"]},
        source_err,
    )
    _check_optional_evidence_field(
        evidence,
        "source_sha256",
        {
            receipt_value["source"]["source_sha256"],
            receipt_value["preview"]["source_sha256_before"],
        },
        source_err,
    )
    _check_optional_evidence_field(
        evidence,
        "output_sha256",
        {receipt_value["preview"]["output_sha256"]},
        f"SUCCEEDED preview {name} output digest mismatch",
    )


def _require_non_empty_str(value: Any, error_message: str) -> str:
    if not isinstance(value, str):
        raise ValueError(error_message)  # noqa: TRY004
    if not value.strip():
        raise ValueError(error_message)
    return value


def require_pass_evidence_payload(
    payload: Any,
    attempt_id: str,
    error_message: str,
) -> Mapping[str, Any]:
    """Verify an evidence JSON payload is a PASS mapping bound to ``attempt_id``."""
    if not isinstance(payload, Mapping):
        raise ValueError(error_message)  # noqa: TRY004
    if payload.get("status") != "PASS":
        raise ValueError(error_message)
    supplied = _require_non_empty_str(payload.get("attempt_id"), error_message)
    if supplied != attempt_id:
        raise ValueError(error_message)
    return payload


def check_fixture_evidence(
    value: Mapping[str, Any],
    attempt_id: str,
    receipt_value: Mapping[str, Any] | None = None,
    name: str = "evidence",
) -> None:
    """Re-read one sealed fixture attestation without symlinks and require PASS."""
    raw = read_regular_nofollow_bytes(
        Path(value["artifact_ref"]), label=f"fixture preview {name}",
    )
    payload = require_pass_evidence_payload(
        json.loads(raw.decode("utf-8")),
        attempt_id,
        "fixture preview attestation status or attempt mismatch",
    )
    if receipt_value is not None:
        check_evidence_source_identity(payload, receipt_value, name)


def _validate_succeeded_source_headers(value: Mapping[str, Any]) -> None:
    _require_non_empty_str(
        value["source"]["source_revision_id"],
        "SUCCEEDED preview source_revision_id must be non-empty",
    )
    preview = value["preview"]
    if preview["source_sha256_before"] != preview["source_sha256_after"]:
        raise ValueError("SUCCEEDED preview source identity mismatch")
    if preview["source_byte_count_before"] != preview["source_byte_count_after"]:
        raise ValueError("SUCCEEDED preview source identity mismatch")


def _validate_succeeded_attestation_headers(value: Mapping[str, Any]) -> None:
    for name in ("verifier", "technical_qc"):
        if value[name]["status"] != "PASS":
            raise ValueError("SUCCEEDED preview receipt requires verifier and technical QC PASS")
        if value[name]["attempt_id"] != value["attempt_id"]:
            raise ValueError("SUCCEEDED preview receipt attempt identity mismatch")


def _load_succeeded_evidence(value: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    try:
        raw = read_regular_nofollow_bytes(
            Path(value[name]["artifact_ref"]), label=f"SUCCEEDED preview {name}",
        )
        evidence = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"SUCCEEDED preview {name} artifact is unreadable") from exc
    checked = require_pass_evidence_payload(
        evidence, value["attempt_id"], f"SUCCEEDED preview {name} attempt/status mismatch",
    )
    check_evidence_source_identity(checked, value, name)
    return checked


def _check_verification_lineage(
    artifact_id: Any,
    qc_verify_id: Any,
    receipt_error_cls: type[Exception],
) -> None:
    if artifact_id is None:
        return
    if qc_verify_id is None:
        return
    if qc_verify_id != artifact_id:
        raise receipt_error_cls("REAL_PREVIEW_RECEIPT_UPSTREAM_LINEAGE_MISMATCH")


def _validate_succeeded_evidence_lineage(
    verifier_evidence: Mapping[str, Any],
    qc_evidence: Mapping[str, Any],
    receipt_error_cls: type[Exception],
) -> None:
    if verifier_evidence.get("independent_of_producer", True) is not True:
        raise receipt_error_cls("REAL_PREVIEW_RECEIPT_NON_PASS_EVIDENCE")
    _check_verification_lineage(
        verifier_evidence.get("artifact_id"),
        qc_evidence.get("verification_artifact_id"),
        receipt_error_cls,
    )


def validate_succeeded_real_receipt(
    value: Mapping[str, Any],
    *,
    authorized_output_root: str | os.PathLike[str] | None,
    boundary_checker: Any,
    receipt_error_cls: type[Exception],
) -> None:
    """Validate source identity, attestations, artifacts, and lineage for a SUCCEEDED receipt."""
    _validate_succeeded_source_headers(value)
    _validate_succeeded_attestation_headers(value)
    boundary_checker(value, authorized_output_root=authorized_output_root)
    verifier_evidence = _load_succeeded_evidence(value, "verifier")
    qc_evidence = _load_succeeded_evidence(value, "technical_qc")
    _validate_succeeded_evidence_lineage(verifier_evidence, qc_evidence, receipt_error_cls)
