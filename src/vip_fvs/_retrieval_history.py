"""Canonical identity vs. per-query metadata separation for MCP retrieval history."""
from __future__ import annotations

import copy
from collections.abc import Iterator, Mapping, MutableMapping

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
    "artifact_sha256",
    "receipt_sha256",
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
        or incoming.get("retrieval_history_status") == "AMBIGUOUS"
        or not canonical_identity_matches(current, incoming)
    )


def _retain_point_digest(
    record: Mapping[str, object],
    other: Mapping[str, object],
) -> Mapping[str, object]:
    """Hybrid text hits omit the source digest. Keep it only if the other identity fields match."""
    if ("point_key" in record and record.get("query_modality") == "TEXT"
            and "candidate_source_sha256" not in record and other.get("candidate_source_sha256")):
        return {**record, "candidate_source_sha256": other["candidate_source_sha256"]}
    return record


def merge_session_history_record(
    current: Mapping[str, object] | None,
    incoming: Mapping[str, object],
) -> dict[str, object]:
    """Merge a retrieval hit into session history; abstain only on canonical identity conflict."""
    if incoming.get("retrieval_history_status") == "AMBIGUOUS":
        return {"retrieval_history_status": "AMBIGUOUS"}
    if current is None:
        stored = dict(incoming)
        stored["query_history"] = (extract_query_entry(incoming),)
        stored["retrieval_history_status"] = "MATCHED"
        return stored
    current = _retain_point_digest(current, incoming)
    incoming = _retain_point_digest(incoming, current)
    if _is_ambiguous_or_conflicting(current, incoming):
        return {"retrieval_history_status": "AMBIGUOUS"}
    merged = dict(incoming)
    merged["query_history"] = _append_bounded_query_history(current, incoming)
    merged["retrieval_history_status"] = "MATCHED"
    return merged


def _normalize_occurrence_binding(item: object) -> dict[str, str] | None:
    if not isinstance(item, Mapping):
        return None
    entry: dict[str, str] = {}
    for field in ("occurrence_id", "source_revision_id"):
        value = item.get(field)
        if isinstance(value, str) and value:
            entry[field] = value
    digest = item.get("temporal_binding_sha256")
    if entry and isinstance(digest, str) and digest:
        entry["temporal_binding_sha256"] = digest
    return entry or None


def normalize_occurrence_bindings(bindings: object) -> tuple[dict[str, str], ...]:
    """Keep the occurrence pair and any temporal binding digest as canonical identity."""
    if not isinstance(bindings, (list, tuple)):
        return ()
    normalized = [_normalize_occurrence_binding(item) for item in bindings]
    return tuple(entry for entry in normalized if entry is not None)


def _is_ambiguous_record(record: Mapping[str, object] | None) -> bool:
    return record is not None and record.get("retrieval_history_status") == "AMBIGUOUS"


def _compose_single_record(record: Mapping[str, object]) -> dict[str, object]:
    if _is_ambiguous_record(record):
        return {"retrieval_history_status": "AMBIGUOUS"}
    return dict(record)


def _compose_key(
    text_rec: Mapping[str, object] | None,
    video_rec: Mapping[str, object] | None,
) -> tuple[dict[str, object], bool]:
    if text_rec is None and video_rec is not None:
        return _compose_single_record(video_rec), False
    if video_rec is None and text_rec is not None:
        return _compose_single_record(text_rec), False
    assert text_rec is not None and video_rec is not None
    merged = merge_session_history_record(text_rec, video_rec)
    is_conflict = _is_ambiguous_record(merged)
    return ({"retrieval_history_status": "AMBIGUOUS"} if is_conflict else merged), is_conflict


def compose_resolver_history(
    text_history: Mapping[str, Mapping[str, object]] | None,
    video_projection: Mapping[str, Mapping[str, object]] | None,
    ambiguous_keys: set[str] | frozenset[str] | None = None,
) -> dict[str, dict[str, object]]:
    """Compose a read-only resolver view from text/point and video-reference partitions."""
    text_map = text_history if text_history is not None else {}
    video_map = video_projection if video_projection is not None else {}
    sticky = ambiguous_keys if ambiguous_keys is not None else frozenset()
    all_keys = set(text_map) | set(video_map) | set(sticky)
    composed: dict[str, dict[str, object]] = {}
    for key in all_keys:
        if key in sticky:
            composed[key] = {"retrieval_history_status": "AMBIGUOUS"}
            continue
        record, is_conflict = _compose_key(text_map.get(key), video_map.get(key))
        if is_conflict and isinstance(ambiguous_keys, set):
            ambiguous_keys.add(key)
        composed[key] = record
    return composed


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
