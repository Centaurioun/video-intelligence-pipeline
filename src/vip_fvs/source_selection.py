"""Non-authoritative video selection proposals without source filesystem I/O."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import secrets
import stat
import unicodedata
from typing import Any, Sequence

from gate0.canonical_json import canonical_bytes

_SCHEMA = "vip_fvs.selection_proposal.v1"
_STATUS = "UNVERIFIED_SELECTION_PROPOSAL"
_NEXT_STEP = "AUTHENTICATED_DISCOVER_AUTHORITY_REQUIRED"
_MAX_ENTRIES = 128
_MAX_LOCATOR_BYTES = 4096
_MAX_DOCUMENT_BYTES = 1024 * 1024
_BODY_KEYS = ("authority", "entries", "next_step", "schema_version", "source_observation", "status")
_ENTRY_KEYS = ("ordinal", "root", "relative_locator")
_PROPOSAL_KEYS = (*_BODY_KEYS, "proposal_digest", "proposal_id")


@dataclass(frozen=True)
class SelectionEntry:
    ordinal: int
    root: str
    relative_locator: str
    proposal_occurrence_id: str

    def to_dict(self) -> dict[str, object]:
        return {
            "ordinal": self.ordinal,
            "proposal_occurrence_id": self.proposal_occurrence_id,
            "relative_locator": self.relative_locator,
            "root": self.root,
        }


@dataclass(frozen=True)
class SelectionProposal:
    entries: tuple[SelectionEntry, ...]
    proposal_digest: str
    proposal_id: str

    def to_dict(self) -> dict[str, object]:
        return {
            "authority": "NONE",
            "entries": [entry.to_dict() for entry in self.entries],
            "next_step": _NEXT_STEP,
            "proposal_digest": self.proposal_digest,
            "proposal_id": self.proposal_id,
            "schema_version": _SCHEMA,
            "source_observation": "NOT_OBSERVED",
            "status": _STATUS,
        }

    def to_bytes(self) -> bytes:
        return canonical_bytes(self.to_dict())


def _check_text(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a non-empty string")
    if not value or "\x00" in value:
        raise ValueError(f"{label} must be a non-empty string")
    return _validate_text_value(value, label)


def _validate_text_value(value: str, label: str) -> str:
    encoded = _encode_utf8(value, label)
    _check_text_size(encoded, label)
    _check_text_controls(value, label)
    _check_literal_path_text(value, label)
    return value


def _encode_utf8(value: str, label: str) -> bytes:
    try:
        return value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{label} must be valid UTF-8") from exc


def _check_text_size(encoded: bytes, label: str) -> None:
    if len(encoded) > _MAX_LOCATOR_BYTES:
        raise ValueError(f"{label} exceeds {_MAX_LOCATOR_BYTES} UTF-8 bytes")


def _check_text_controls(value: str, label: str) -> None:
    if any(unicodedata.category(char) == "Cc" for char in value):
        raise ValueError(f"{label} contains a control character")


def _check_literal_path_text(value: str, label: str) -> None:
    if "\\" in value or "://" in value:
        raise ValueError(f"{label} must be a literal POSIX path, not a URI")


def _validate_root(root: object) -> str:
    value = _check_text(root, "root")
    return _validate_absolute_path(value, "root")


def _validate_absolute_path(value: str, label: str) -> str:
    checks = (
        (not value.startswith("/"), f"{label} must be a specific absolute local POSIX path"),
        (value.startswith("//"), f"{label} must be a specific absolute local POSIX path"),
        (value == "/", f"{label} must be a specific absolute local POSIX path"),
        (posixpath.normpath(value) != value, f"{label} must use normalized POSIX components"),
    )
    for invalid, message in checks:
        if invalid:
            raise ValueError(message)
    return value


def _validate_relative(locator: object) -> str:
    value = _check_text(locator, "relative locator")
    if value.startswith("/") or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value):
        raise ValueError("relative locator must not be absolute or drive-qualified")
    if any(part in {"", ".", ".."} for part in value.split("/")):
        raise ValueError("relative locator must use normalized POSIX components")
    return value


def _body(pairs: tuple[tuple[str, str], ...]) -> dict[str, object]:
    return {
        "authority": "NONE",
        "entries": [
            {"ordinal": ordinal, "relative_locator": relative, "root": root}
            for ordinal, (root, relative) in enumerate(pairs)
        ],
        "next_step": _NEXT_STEP,
        "schema_version": _SCHEMA,
        "source_observation": "NOT_OBSERVED",
        "status": _STATUS,
    }


def _validate_source_pairs(sources: Sequence[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    _require_ordered_sources(sources)
    _require_source_count(sources)
    pairs = tuple(_validate_source_pair(pair) for pair in sources)
    _require_unique_source_pairs(pairs)
    return pairs


def _require_ordered_sources(sources: object) -> None:
    if not isinstance(sources, Sequence) or isinstance(sources, (str, bytes)):
        raise ValueError("sources must be an ordered sequence of root/relative pairs")


def _require_source_count(sources: Sequence[tuple[str, str]]) -> None:
    if not sources or len(sources) > _MAX_ENTRIES:
        raise ValueError(f"sources must contain between 1 and {_MAX_ENTRIES} entries")


def _require_unique_source_pairs(pairs: tuple[tuple[str, str], ...]) -> None:
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate root/relative source pair")


def _validate_source_pair(pair: object) -> tuple[str, str]:
    if not isinstance(pair, (tuple, list)) or len(pair) != 2:
        raise ValueError("each source must be a (root, relative locator) pair")
    return _validate_root(pair[0]), _validate_relative(pair[1])


def _selection_digest(pairs: tuple[tuple[str, str], ...]) -> str:
    return hashlib.sha256(canonical_bytes(_body(pairs))).hexdigest()


def _selection_entries(pairs: tuple[tuple[str, str], ...], digest: str) -> tuple[SelectionEntry, ...]:
    return tuple(
        SelectionEntry(ordinal, root, relative, f"proposal_occurrence_{digest[:16]}_{ordinal:04d}")
        for ordinal, (root, relative) in enumerate(pairs)
    )


def build_selection_proposal(sources: Sequence[tuple[str, str]]) -> SelectionProposal:
    """Validate ordered literal root/relative pairs without inspecting them."""
    pairs = _validate_source_pairs(sources)
    digest = _selection_digest(pairs)
    entries = _selection_entries(pairs, digest)
    proposal = SelectionProposal(entries, digest, f"proposal_{digest}")
    if len(proposal.to_bytes()) > _MAX_DOCUMENT_BYTES:
        raise ValueError(f"serialized proposal exceeds {_MAX_DOCUMENT_BYTES} bytes")
    return proposal


def _validate_output_destination(destination: str | os.PathLike[str], proposal: SelectionProposal) -> Path:
    text = _check_text(os.fspath(destination), "output destination")
    _validate_absolute_path(text, "output destination")
    target = Path(text)
    target_lexical = posixpath.normpath(text)
    if any(_paths_overlap(target_lexical, posixpath.normpath(entry.root)) for entry in proposal.entries):
        raise ValueError("output destination and selected source roots must be lexically disjoint")
    return target


def _paths_overlap(first: str, second: str) -> bool:
    return (
        first == second
        or first.startswith(second.rstrip("/") + "/")
        or second.startswith(first.rstrip("/") + "/")
    )


def _require_output_capabilities() -> None:
    checks = (
        (all(callable(getattr(os, name, None)) for name in ("open", "mkdir", "link", "unlink")),
         "safe output publication is unavailable"),
        (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"),
         "safe no-follow output publication is unavailable"),
        (callable(getattr(os, "geteuid", None)),
         "safe descriptor-relative output publication is unavailable"),
    )
    for supported, message in checks:
        if not supported:
            raise RuntimeError(message)


def _open_output_directory(parent_fd: int, component: str, flags: int) -> int:
    try:
        return os.open(component, flags, dir_fd=parent_fd)
    except FileNotFoundError:
        try:
            os.mkdir(component, 0o700, dir_fd=parent_fd)
        except FileExistsError:
            pass
        try:
            return os.open(component, flags, dir_fd=parent_fd)
        except OSError as exc:
            _raise_unsafe_output_parent(exc)
    except OSError as exc:
        _raise_unsafe_output_parent(exc)


def _raise_unsafe_output_parent(error: OSError) -> None:
    if error.errno in {errno.ELOOP, errno.ENOTDIR}:
        raise ValueError("output parent must contain only non-symlink directories") from error
    raise error


def _open_validated_output_directory(parent_fd: int, component: str, flags: int) -> int:
    child_fd = _open_output_directory(parent_fd, component, flags)
    try:
        _validate_output_directory(child_fd)
    except BaseException:
        os.close(child_fd)
        raise
    return child_fd


def _check_output_directory_stat(directory: os.stat_result) -> None:
    if directory.st_uid not in {os.geteuid(), 0}:
        raise ValueError("output parent must be owned by the current user or root")
    if directory.st_mode & 0o022 and not directory.st_mode & stat.S_ISVTX:
        raise ValueError("output parent must be private or sticky-protected")


def _open_output_parent(target: Path) -> int:
    import sys
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    _require_output_capabilities()
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent_fd = -1
    try:
        try:
            parent_fd = os.open("/", flags)
            _validate_output_directory(parent_fd)
            for component in target.parts[1:-1]:
                child_fd = _open_validated_output_directory(parent_fd, component, flags)
                previous_fd, parent_fd = parent_fd, child_fd
                os.close(previous_fd)
        except OSError as exc:
            if parent_fd >= 0:
                os.close(parent_fd)
                parent_fd = -1
            if sys.platform == "darwin" and exc.errno in {errno.EPERM, errno.EACCES}:
                try:
                    parent_fd, remaining = open_directory_sandbox_fallback_darwin(
                        target.parts[:-1],
                        flags=flags,
                        allow_missing_suffix=True,
                        check_ancestor=_check_output_directory_stat,
                        verify_opened_fd=_validate_output_directory,
                    )
                except OSError as fb_exc:
                    _raise_unsafe_output_parent(fb_exc)
                for component in remaining:
                    child_fd = _open_validated_output_directory(parent_fd, component, flags)
                    previous_fd, parent_fd = parent_fd, child_fd
                    os.close(previous_fd)
            else:
                raise
        opened, parent_fd = parent_fd, -1
        return opened
    finally:
        if parent_fd >= 0:
            os.close(parent_fd)


def _validate_output_directory(directory_fd: int) -> None:
    _check_output_directory_stat(os.fstat(directory_fd))


def _proposal_source_pairs(proposal: SelectionProposal) -> tuple[tuple[str, str], ...]:
    if type(proposal) is not SelectionProposal:
        raise TypeError("proposal must be a SelectionProposal")
    if not isinstance(proposal.entries, tuple) or any(type(entry) is not SelectionEntry for entry in proposal.entries):
        raise ValueError("invalid proposal entries")
    return tuple((entry.root, entry.relative_locator) for entry in proposal.entries)


def _proposal_payload(proposal: SelectionProposal) -> bytes:
    if build_selection_proposal(_proposal_source_pairs(proposal)) != proposal:
        raise ValueError("proposal identity or digest mismatch")
    payload = proposal.to_bytes()
    if len(payload) > _MAX_DOCUMENT_BYTES:
        raise ValueError(f"serialized proposal exceeds {_MAX_DOCUMENT_BYTES} bytes")
    return payload


def _reserve_private_temp(parent_fd: int, target_name: str) -> tuple[str, int]:
    for _ in range(16):
        temporary_name = f".{target_name}.{secrets.token_hex(16)}.tmp"
        try:
            descriptor = os.open(
                temporary_name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=parent_fd,
            )
            return temporary_name, descriptor
        except FileExistsError:
            continue
    raise FileExistsError("could not reserve a private proposal temp file")


def _unlink_private_temp(parent_fd: int, temporary_name: str) -> None:
    try:
        os.unlink(temporary_name, dir_fd=parent_fd)
    except FileNotFoundError:
        pass


def _write_private_temp(parent_fd: int, target_name: str, payload: bytes) -> str:
    temporary_name, descriptor = _reserve_private_temp(parent_fd, target_name)
    try:
        stream = os.fdopen(descriptor, "wb")
    except BaseException:
        try:
            os.close(descriptor)
        except OSError:
            pass
        _unlink_private_temp(parent_fd, temporary_name)
        raise
    try:
        with stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        _unlink_private_temp(parent_fd, temporary_name)
        raise
    return temporary_name


def _publish_exclusive(parent_fd: int, temporary_name: str, target_name: str) -> None:
    os.link(temporary_name, target_name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd, follow_symlinks=False)


def _close_output_parent(parent_fd: int, temporary_name: str) -> None:
    try:
        if temporary_name:
            _unlink_private_temp(parent_fd, temporary_name)
    finally:
        os.close(parent_fd)


def save_selection_proposal(proposal: SelectionProposal, destination: str | os.PathLike[str]) -> None:
    """Atomically publish a private proposal file without overwriting output."""
    payload = _proposal_payload(proposal)
    target = _validate_output_destination(destination, proposal)
    parent_fd = _open_output_parent(target)
    temporary_name = ""
    try:
        temporary_name = _write_private_temp(parent_fd, target.name, payload)
        _publish_exclusive(parent_fd, temporary_name, target.name)
    finally:
        _close_output_parent(parent_fd, temporary_name)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate proposal JSON key")
        result[key] = value
    return result


def _read_proposal_document(source: str | os.PathLike[str]) -> tuple[dict[str, Any], bytes]:
    with Path(source).open("rb") as stream:
        raw = stream.read(_MAX_DOCUMENT_BYTES + 1)
    if len(raw) > _MAX_DOCUMENT_BYTES:
        raise ValueError(f"proposal exceeds {_MAX_DOCUMENT_BYTES} bytes")
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid proposal JSON") from exc
    if not isinstance(document, dict) or set(document) != set(_PROPOSAL_KEYS):
        raise ValueError("invalid proposal schema")
    return document, raw


def _document_source_pairs(document: dict[str, Any]) -> list[tuple[str, str]]:
    entries = document.get("entries")
    if not isinstance(entries, list):
        raise ValueError("invalid proposal entries")
    pairs: list[tuple[str, str]] = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != set((*_ENTRY_KEYS, "proposal_occurrence_id")):
            raise ValueError("invalid proposal entry schema")
        pairs.append((entry.get("root"), entry.get("relative_locator")))
    return pairs


def load_selection_proposal(source: str | os.PathLike[str]) -> SelectionProposal:
    """Read and strictly verify only an explicitly named proposal artifact."""
    document, raw = _read_proposal_document(source)
    pairs = _document_source_pairs(document)
    proposal = build_selection_proposal(pairs)
    if proposal.to_bytes() != raw or proposal.to_dict() != document:
        raise ValueError("proposal canonical bytes, digest, or identity mismatch")
    return proposal
