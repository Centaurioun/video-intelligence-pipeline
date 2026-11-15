"""Non-authoritative video selection proposals without source filesystem I/O."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import tempfile
from typing import Any, Sequence
import unicodedata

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
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError(f"{label} must be a non-empty string")
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{label} must be valid UTF-8") from exc
    if len(encoded) > _MAX_LOCATOR_BYTES:
        raise ValueError(f"{label} exceeds {_MAX_LOCATOR_BYTES} UTF-8 bytes")
    if any(unicodedata.category(char) == "Cc" for char in value):
        raise ValueError(f"{label} contains a control character")
    if "\\" in value or "://" in value:
        raise ValueError(f"{label} must be a literal POSIX path, not a URI")
    return value


def _validate_root(root: object) -> str:
    value = _check_text(root, "root")
    if not value.startswith("/") or value.startswith("//") or value == "/":
        raise ValueError("root must be a specific absolute local POSIX path")
    if value != "/" and value.endswith("/"):
        raise ValueError("root must use normalized POSIX components")
    if any(part in {"", ".", ".."} for part in value.split("/")[1:] if value != "/"):
        raise ValueError("root must use normalized POSIX components")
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


def build_selection_proposal(sources: Sequence[tuple[str, str]]) -> SelectionProposal:
    """Validate ordered literal root/relative pairs without inspecting them."""
    if not isinstance(sources, Sequence) or isinstance(sources, (str, bytes)):
        raise ValueError("sources must be an ordered sequence of root/relative pairs")
    if not sources or len(sources) > _MAX_ENTRIES:
        raise ValueError(f"sources must contain between 1 and {_MAX_ENTRIES} entries")
    pairs: list[tuple[str, str]] = []
    for pair in sources:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError("each source must be a (root, relative locator) pair")
        pairs.append((_validate_root(pair[0]), _validate_relative(pair[1])))
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate root/relative source pair")

    normalized_pairs = tuple(pairs)
    body = _body(normalized_pairs)
    digest = hashlib.sha256(canonical_bytes(body)).hexdigest()
    entries = tuple(
        SelectionEntry(
            ordinal,
            root,
            relative,
            f"proposal_occurrence_{digest[:16]}_{ordinal:04d}",
        )
        for ordinal, (root, relative) in enumerate(normalized_pairs)
    )
    proposal = SelectionProposal(entries, digest, f"proposal_{digest}")
    if len(proposal.to_bytes()) > _MAX_DOCUMENT_BYTES:
        raise ValueError(f"serialized proposal exceeds {_MAX_DOCUMENT_BYTES} bytes")
    return proposal


def _validate_output_destination(destination: str | os.PathLike[str], proposal: SelectionProposal) -> Path:
    text = _check_text(os.fspath(destination), "output destination")
    if not text.startswith("/") or text == "/":
        raise ValueError("output destination must be an absolute local path")
    if text != "/" and text.endswith("/"):
        raise ValueError("output destination must use normalized POSIX components")
    if any(part in {"", ".", ".."} for part in text.split("/")[1:] if text != "/"):
        raise ValueError("output destination must use normalized POSIX components")
    target = Path(text)
    target_lexical = posixpath.normpath(text)
    for entry in proposal.entries:
        root = posixpath.normpath(entry.root)
        source = posixpath.normpath(posixpath.join(entry.root, entry.relative_locator))
        if (target_lexical == source or target_lexical == root
                or target_lexical.startswith(root.rstrip("/") + "/")
                or root.startswith(target_lexical.rstrip("/") + "/")):
            raise ValueError("output destination and selected source roots must be lexically disjoint")
    return target


def save_selection_proposal(proposal: SelectionProposal, destination: str | os.PathLike[str]) -> None:
    """Atomically publish a private proposal file without overwriting output."""
    if type(proposal) is not SelectionProposal:
        raise TypeError("proposal must be a SelectionProposal")
    if not isinstance(proposal.entries, tuple) or any(type(entry) is not SelectionEntry for entry in proposal.entries):
        raise ValueError("invalid proposal entries")
    verified = build_selection_proposal(
        tuple((entry.root, entry.relative_locator) for entry in proposal.entries)
    )
    if verified != proposal:
        raise ValueError("proposal identity or digest mismatch")
    target = _validate_output_destination(destination, proposal)
    payload = proposal.to_bytes()
    if len(payload) > _MAX_DOCUMENT_BYTES:
        raise ValueError(f"serialized proposal exceeds {_MAX_DOCUMENT_BYTES} bytes")
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary_name, target)
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate proposal JSON key")
        result[key] = value
    return result


def load_selection_proposal(source: str | os.PathLike[str]) -> SelectionProposal:
    """Read and strictly verify only an explicitly named proposal artifact."""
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
    entries = document.get("entries")
    if not isinstance(entries, list):
        raise ValueError("invalid proposal entries")
    pairs: list[tuple[str, str]] = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != set((*_ENTRY_KEYS, "proposal_occurrence_id")):
            raise ValueError("invalid proposal entry schema")
        pairs.append((entry.get("root"), entry.get("relative_locator")))
    proposal = build_selection_proposal(pairs)
    if proposal.to_bytes() != raw or proposal.to_dict() != document:
        raise ValueError("proposal canonical bytes, digest, or identity mismatch")
    return proposal
