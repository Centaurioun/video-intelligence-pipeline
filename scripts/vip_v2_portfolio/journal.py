"""Canonical append-only journal over an injected expected-head ref store.

This module never performs Git operations. The store must provide atomic
expected-head publication; ordinary read-then-write stores are refused.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import json
from typing import Protocol


class JournalError(RuntimeError):
    """Base class for journal refusals."""


class JournalConflict(JournalError):
    """The caller's expected head is stale or another writer won."""


class JournalCorrupt(JournalError):
    """Stored bytes do not form a canonical, valid journal."""


class JournalPublishError(JournalError):
    """The store refused publication; the prior state remains authoritative."""


class UnsupportedRefStore(JournalError):
    """The store does not explicitly promise atomic expected-head publishing."""


@dataclass(frozen=True, slots=True)
class RefSnapshot:
    head: str | None
    content: bytes


class GitRefStore(Protocol):
    supports_atomic_expected_head: bool

    def read(self, ref: str) -> RefSnapshot: ...

    def publish(
        self, ref: str, *, expected_head: str | None, new_head: str, content: bytes
    ) -> bool: ...


_ZERO_HASH = "0" * 64
_ENTRY_KEYS = frozenset({"sequence", "previous_hash", "payload", "entry_hash"})


def _canonical_json(value: object) -> bytes:
    def validate_object_keys(item: object) -> None:
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):
                raise JournalCorrupt("JSON object keys must be strings")
            for child in item.values():
                validate_object_keys(child)
        elif isinstance(item, (list, tuple)):
            for child in item:
                validate_object_keys(child)

    try:
        validate_object_keys(value)
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise JournalCorrupt("value is not representable as canonical UTF-8 JSON") from exc


def _decode_object(line: bytes) -> dict[str, object]:
    def no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    try:
        value = json.loads(line.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise JournalCorrupt("journal contains invalid UTF-8 or JSON") from exc
    if not isinstance(value, dict):
        raise JournalCorrupt("journal entries must be JSON objects")
    if _canonical_json(value) != line:
        raise JournalCorrupt("journal entry is not canonical JSON")
    return value


def _entry_digest(sequence: int, previous_hash: str, payload: dict[str, object]) -> str:
    body = {"payload": payload, "previous_hash": previous_hash, "sequence": sequence}
    return hashlib.sha256(_canonical_json(body)).hexdigest()


class AppendOnlyJournal:
    """Read, validate, and append canonical JSONL entries through a ref store."""

    def __init__(self, store: GitRefStore, ref: str) -> None:
        if getattr(store, "supports_atomic_expected_head", False) is not True:
            raise UnsupportedRefStore("atomic expected-head publication is required")
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError("ref must be a non-empty string")
        self._store = store
        self._ref = ref

    def _snapshot(self) -> RefSnapshot:
        snapshot = self._store.read(self._ref)
        if not isinstance(snapshot, RefSnapshot):
            raise JournalCorrupt("store returned an invalid ref snapshot")
        if not isinstance(snapshot.content, bytes):
            raise JournalCorrupt("store content must be bytes")
        if not snapshot.content:
            if snapshot.head is not None:
                raise JournalCorrupt("empty journal must have a null head")
            return snapshot
        if not isinstance(snapshot.head, str) or hashlib.sha256(snapshot.content).hexdigest() != snapshot.head:
            raise JournalCorrupt("ref head does not match journal bytes")
        return snapshot

    @staticmethod
    def _entries_from_snapshot(snapshot: RefSnapshot) -> tuple[dict[str, object], ...]:
        if not isinstance(snapshot, RefSnapshot) or not isinstance(snapshot.content, bytes):
            raise JournalCorrupt("store returned an invalid ref snapshot")
        if not snapshot.content:
            if snapshot.head is not None:
                raise JournalCorrupt("empty journal must have a null head")
            return ()
        if not isinstance(snapshot.head, str) or hashlib.sha256(snapshot.content).hexdigest() != snapshot.head:
            raise JournalCorrupt("ref head does not match journal bytes")
        if not snapshot.content.endswith(b"\n"):
            raise JournalCorrupt("journal has a truncated final line")

        decoded: list[dict[str, object]] = []
        previous_hash = _ZERO_HASH
        for expected_sequence, raw_line in enumerate(snapshot.content.splitlines(), start=1):
            row = _decode_object(raw_line)
            if set(row) != _ENTRY_KEYS:
                raise JournalCorrupt("entry has missing or unknown fields")
            sequence = row["sequence"]
            if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence != expected_sequence:
                raise JournalCorrupt("journal sequence has a gap or invalid value")
            if row["previous_hash"] != previous_hash:
                raise JournalCorrupt("entry previous hash does not match the preceding entry")
            payload = row["payload"]
            if not isinstance(payload, dict):
                raise JournalCorrupt("entry payload must be a JSON object")
            expected_hash = _entry_digest(sequence, previous_hash, payload)
            if row["entry_hash"] != expected_hash:
                raise JournalCorrupt("entry hash does not match its canonical content")
            previous_hash = expected_hash
            decoded.append(row)
        return tuple(decoded)

    def entries(self) -> tuple[dict[str, object], ...]:
        return self._entries_from_snapshot(self._snapshot())

    def append(self, payload: Mapping[str, object], *, expected_head: str | None) -> str:
        snapshot = self._snapshot()
        if snapshot.head != expected_head:
            raise JournalConflict("current journal head differs from expected_head")
        current = self._entries_from_snapshot(snapshot)
        normalized = dict(payload)
        # Validate JSON representability before constructing/publishing bytes.
        _canonical_json(normalized)
        previous_hash = current[-1]["entry_hash"] if current else _ZERO_HASH
        sequence = len(current) + 1
        row = {
            "sequence": sequence,
            "previous_hash": previous_hash,
            "payload": normalized,
            "entry_hash": _entry_digest(sequence, previous_hash, normalized),
        }
        content = snapshot.content + _canonical_json(row) + b"\n"
        new_head = hashlib.sha256(content).hexdigest()
        try:
            published = self._store.publish(
                self._ref,
                expected_head=expected_head,
                new_head=new_head,
                content=content,
            )
        except Exception as exc:
            raise JournalPublishError("store publish failed; previous head remains authoritative") from exc
        if published is not True:
            raise JournalConflict("expected-head publication was refused")
        return new_head
