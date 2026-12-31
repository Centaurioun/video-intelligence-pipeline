"""Canonical identity vs. per-query metadata separation for MCP retrieval history."""
from __future__ import annotations

import copy
from typing import Mapping

MAX_QUERY_HISTORY_PER_CANDIDATE = 32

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
    if _is_ambiguous_or_conflicting(current, incoming):
        return {"retrieval_history_status": "AMBIGUOUS"}
    merged = dict(incoming)
    merged["query_history"] = _append_bounded_query_history(current, incoming)
    merged["retrieval_history_status"] = "MATCHED"
    return merged
