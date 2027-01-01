"""Canonical identity vs. per-query metadata separation for MCP retrieval history."""
from __future__ import annotations

from collections.abc import Iterator, Mapping, MutableMapping
import copy

MAX_QUERY_HISTORY_PER_CANDIDATE = 32
_DELETED = object()

_PER_QUERY_METADATA_FIELDS = frozenset({
    "query_id",
    "original_query",
    "rank",
    "score",
    "dense_score",
    "rrf_score",
    "channel_ranks",
    "exact_term_matches",
    "exact_term_provenance",
    "query_modality",
    "reference_id",
    "query_media_sha256",
    "reference_source_revision_id",
    "reference_provenance_ref",
    "processor_receipt",
    "processor_receipt_sha256",
    "query_history",
    "retrieval_history_status",
})


def _freeze_value(value: object) -> object:
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_value(item) for item in value)
    if isinstance(value, Mapping):
        return tuple(sorted((str(k), _freeze_value(v)) for k, v in value.items()))
    return value


def extract_canonical_identity(record: Mapping[str, object]) -> dict[str, object]:
    """Return all canonical identity fields (everything outside per-query metadata)."""
    return {
        key: _freeze_value(value)
        for key, value in record.items()
        if key not in _PER_QUERY_METADATA_FIELDS
    }


def canonical_identity_matches(
    left: Mapping[str, object],
    right: Mapping[str, object],
) -> bool:
    """Return True iff two retrieval records represent the exact same canonical candidate."""
    return extract_canonical_identity(left) == extract_canonical_identity(right)


def extract_query_entry(record: Mapping[str, object]) -> dict[str, object]:
    """Project bounded per-query metadata from a retrieval record."""
    return {
        key: copy.deepcopy(record[key])
        for key in _PER_QUERY_METADATA_FIELDS
        if key in record and key not in {"query_history", "retrieval_history_status"}
    }


def _append_bounded_query_history(
    current: Mapping[str, object],
    incoming: Mapping[str, object],
) -> tuple[dict[str, object], ...]:
    existing = current.get("query_history")
    history = list(existing) if isinstance(existing, (list, tuple)) else [extract_query_entry(current)]
    history.append(extract_query_entry(incoming))
    if len(history) > MAX_QUERY_HISTORY_PER_CANDIDATE:
        history = history[-MAX_QUERY_HISTORY_PER_CANDIDATE:]
    return tuple(history)


def _is_ambiguous_or_conflicting(
    current: Mapping[str, object],
    incoming: Mapping[str, object],
) -> bool:
    return (
        current.get("retrieval_history_status") == "AMBIGUOUS"
        or not canonical_identity_matches(current, incoming)
    )


def merge_session_history_record(
    current: Mapping[str, object] | None,
    incoming: Mapping[str, object],
) -> dict[str, object]:
    """Merge a retrieval hit into session history; abstain only on canonical identity conflict."""
    if current is None:
        stored = dict(incoming)
        stored["query_history"] = (extract_query_entry(incoming),)
        return stored
    if _is_ambiguous_or_conflicting(current, incoming):
        return {"retrieval_history_status": "AMBIGUOUS"}
    merged = dict(incoming)
    merged["query_history"] = _append_bounded_query_history(current, incoming)
    return merged


class SessionHistoryTransactionStore(MutableMapping[str, dict[str, object]]):
    """Transactional MutableMapping overlay for server-managed session retrieval history."""

    def __init__(self, backing: dict[str, dict[str, object]] | None = None) -> None:
        self._committed: dict[str, dict[str, object]] = backing if backing is not None else {}
        self._staged: dict[str, object] = {}
        self._active = False

    @property
    def in_transaction(self) -> bool:
        return self._active

    def begin(self) -> None:
        if self._active:
            raise RuntimeError("SESSION_HISTORY_TRANSACTION_ALREADY_ACTIVE")
        self._staged.clear()
        self._active = True

    def commit(self) -> None:
        if not self._active:
            return
        for key, value in self._staged.items():
            if value is _DELETED:
                self._committed.pop(key, None)
            elif isinstance(value, dict):
                self._committed[key] = value
        self._staged.clear()
        self._active = False

    def rollback(self) -> None:
        self._staged.clear()
        self._active = False

    def clear(self) -> None:
        self.rollback()
        self._committed.clear()

    def __getitem__(self, key: str) -> dict[str, object]:
        if self._active and key in self._staged:
            staged = self._staged[key]
            if staged is _DELETED or not isinstance(staged, dict):
                raise KeyError(key)
            return staged
        return self._committed[key]

    def __setitem__(self, key: str, value: dict[str, object]) -> None:
        if self._active:
            self._staged[key] = value
        else:
            self._committed[key] = value

    def __delitem__(self, key: str) -> None:
        if not self._active:
            del self._committed[key]
            return
        if key not in self:
            raise KeyError(key)
        if key in self._committed:
            self._staged[key] = _DELETED
        else:
            del self._staged[key]

    def __iter__(self) -> Iterator[str]:
        if not self._active:
            return iter(self._committed)
        committed_keys = [
            key for key in self._committed
            if self._staged.get(key) is not _DELETED
        ]
        staged_only_keys = [
            key for key, value in self._staged.items()
            if key not in self._committed and value is not _DELETED
        ]
        return iter(committed_keys + staged_only_keys)

    def __len__(self) -> int:
        if not self._active:
            return len(self._committed)
        return sum(1 for _ in self)