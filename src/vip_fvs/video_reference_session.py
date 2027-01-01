"""Bounded, ephemeral VIDEO_REFERENCE retrieval provenance for one adapter instance."""
from __future__ import annotations

from dataclasses import dataclass
import copy
import json
import math
import secrets
import time
from typing import AbstractSet, Callable, Mapping

from ._retrieval_history import canonical_identity_matches, normalize_occurrence_bindings


MAX_CANDIDATE_RECORDS = 1024
MAX_HISTORY_BYTES = 4 * 1024 * 1024
RETENTION_SECONDS = 30 * 60

_IDENTITY_FIELDS = (
    "generation_id", "index_revision_id", "video_space_id",
    "profile_fingerprint", "window_fingerprint",
)
_OPTIONAL_VERIFY_IDENTITY_FIELDS = ("source_sha256", "occurrence_id")
_SCALAR_FIELDS = frozenset({
    *_IDENTITY_FIELDS, "revision_id", "source_revision_id", "occurrence_id", "original_query", "rank",
    "score", "dense_score", "rrf_score", "query_modality", "reference_id",
    "query_id", "query_media_sha256", "source_sha256", "video_manifest_sha256",
    "artifact_sha256", "receipt_sha256", "processor_receipt_sha256",
})
_SEQUENCE_FIELDS = frozenset({"occurrence_bindings", "ordered_frame_digests", "ordered_frame_pts"})


@dataclass(frozen=True)
class VideoReferenceLookup:
    status: str
    record: Mapping[str, object] | None = None


def _safe_projection(value: object, depth: int = 0) -> object:
    """Copy a small JSON-compatible receipt fragment; never retain arbitrary objects."""
    if depth > 3:
        return None
    if value is None or type(value) in (str, int, float, bool):
        if type(value) is str:
            return value[:2048]
        if type(value) is int and not -(2**63) <= value < 2**63:
            return None
        if type(value) is float and not math.isfinite(value):
            return None
        return value
    if isinstance(value, (tuple, list)):
        return [_safe_projection(v, depth + 1) for v in value[:64]]
    if isinstance(value, Mapping):
        out: dict[str, object] = {}
        for key, item in list(value.items())[:64]:
            if type(key) is str and (
                key.endswith("sha256")
                or key in {"evidence_scope", "retained_frame_count", "source_revision_id", "occurrence_id"}
            ):
                safe = _safe_projection(item, depth + 1)
                if safe is not None:
                    out[key] = safe
        return out
    return None


def _candidate_records(result: Mapping[str, object], modality: str) -> list[dict[str, object]]:
    hits = result.get("hits")
    if not isinstance(hits, (list, tuple)):
        return []
    query = result.get("query_provenance")
    query = query if isinstance(query, Mapping) else {}
    records: list[dict[str, object]] = []
    for hit in hits:
        if not isinstance(hit, Mapping):
            continue
        row: dict[str, object] = {}
        for field in _SCALAR_FIELDS:
            value = hit.get(field)
            if value is None and field in {"generation_id", "revision_id", "video_space_id", "profile_fingerprint"}:
                value = result.get(field)
            safe = _safe_projection(value)
            if safe is not None:
                row[field] = safe
        if "index_revision_id" not in row and "revision_id" in row:
            row["index_revision_id"] = row["revision_id"]
        for field in _SEQUENCE_FIELDS:
            if field in hit:
                row[field] = _safe_projection(hit[field])
        bindings = row.get("occurrence_bindings")
        if isinstance(bindings, list) and len(bindings) == 1 and isinstance(bindings[0], Mapping):
            for field in ("source_revision_id", "occurrence_id"):
                value = _safe_projection(bindings[0].get(field))
                if field not in row and value is not None:
                    row[field] = value
        for field in ("original_query", "query_modality", "reference_id", "query_media_sha256", "processor_receipt"):
            value = query.get(field, result.get(field))
            safe = _safe_projection(value)
            if safe is not None:
                row[field] = safe
        row["query_modality"] = modality
        if "rank" not in row:
            continue
        records.append(row)
    return records


def _nonempty_str(value: object) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


def _extract_result_query_id(result: Mapping[str, object]) -> str | None:
    direct = _nonempty_str(result.get("query_id"))
    if direct is not None:
        return direct
    qp = result.get("query_provenance")
    if isinstance(qp, Mapping):
        return _nonempty_str(qp.get("query_id"))
    return None


def _optional_field_conflicts(
    candidate_identity: Mapping[str, object],
    record: Mapping[str, object],
    field: str,
) -> bool:
    if field not in candidate_identity or field not in record:
        return False
    return candidate_identity.get(field) != record.get(field)


def _matches_source_revision(
    candidate: Mapping[str, object],
    record: Mapping[str, object],
) -> bool:
    revision = candidate.get("source_revision_id")
    if record.get("source_revision_id") is not None:
        return revision == record["source_revision_id"]
    bindings = normalize_occurrence_bindings(record.get("occurrence_bindings"))
    occurrence = candidate.get("occurrence_id")
    if revision is None and occurrence is None:
        # Projection enrichment uses the complete set, without a preferred occurrence.
        return bool(bindings) and normalize_occurrence_bindings(candidate.get("occurrence_bindings")) == bindings
    return bool(revision and occurrence) and any(
        revision == b.get("source_revision_id") and occurrence == b.get("occurrence_id") for b in bindings
    )


def _identity_matches_record(
    candidate_identity: Mapping[str, object],
    record: Mapping[str, object],
) -> bool:
    if any(candidate_identity.get(k) != record.get(k) for k in _IDENTITY_FIELDS):
        return False
    if not _matches_source_revision(candidate_identity, record):
        return False
    return not any(
        _optional_field_conflicts(candidate_identity, record, field)
        for field in _OPTIONAL_VERIFY_IDENTITY_FIELDS
    )


def _matches_for_query(
    matches: list[dict[str, object]],
    query_id: str,
) -> list[dict[str, object]]:
    return [r for r in matches if r.get("query_id") == query_id]


def _select_query_match(
    matches: list[dict[str, object]],
    query_id: str | None,
) -> tuple[str, dict[str, object] | None]:
    if query_id is None:
        return "MATCHED", matches[-1]
    scoped = _matches_for_query(matches, query_id)
    if not scoped:
        return "NOT_OBSERVED", None
    if len(scoped) != 1:
        return "AMBIGUOUS", None
    return "MATCHED", scoped[0]


class VideoReferenceSessionHistory:
    """One isolated server-instance history. Overflow/loss poisons matches until expiry."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._created = clock()
        self._session_key = secrets.token_urlsafe(32)
        self._records: list[dict[str, object]] = []
        # Canonical JSON list framing: opening and closing brackets.
        self._serialized_bytes = 2
        self._poisoned = False
        self._closed = False
        self._query_seq = 0
        self._ambiguous_fingerprints: set[str] = set()
        self._clear_listeners: list[Callable[[], None]] = []
        self._commit_listeners: list[Callable[[str, Mapping[str, object]], None]] = []

    @property
    def session_key(self) -> str:
        """Opaque server-generated instance key; adapters never expose it to requests."""
        return self._session_key

    def register_clear_listener(self, callback: Callable[[], None]) -> None:
        """Register a teardown callback invoked on explicit clear/close, not expiry."""
        self._clear_listeners.append(callback)

    def register_commit_listener(self, callback: Callable[[str, Mapping[str, object]], None]) -> None:
        """Expose overlapping canonical entries while both partitions are still live."""
        self._commit_listeners.append(callback)

    def observe_text_commit(self, keys: AbstractSet[str]) -> None:
        if self._commit_listeners and self._active(self._session_key):
            for row in self._records:
                fingerprint = row.get("window_fingerprint")
                if isinstance(fingerprint, str) and fingerprint in keys:
                    self._notify_commit(row)

    def _notify_commit(self, row: Mapping[str, object]) -> None:
        fingerprint = row.get("window_fingerprint")
        if not self._commit_listeners or not isinstance(fingerprint, str):
            return
        entry = self._project_record(fingerprint, row)
        if entry is not None:
            for callback in self._commit_listeners:
                callback(fingerprint, entry)

    def _clear_records(self) -> None:
        self._records.clear()
        self._ambiguous_fingerprints.clear()
        self._serialized_bytes = 2

    def clear(self) -> None:
        """Deterministically clear all session-scoped retrieval records."""
        self._clear_records()
        for callback in tuple(self._clear_listeners):
            callback()

    def close(self) -> None:
        """Close the session and clear all retained history."""
        self.clear()
        self._closed = True

    def _active(self, session_key: str) -> bool:
        if self._closed:
            return False
        if self._clock() - self._created >= RETENTION_SECONDS:
            self._clear_records()
            self._poisoned = True
        return (type(session_key) is str and secrets.compare_digest(session_key, self._session_key)
                and not self._poisoned)

    def _next_query_id(self, result: Mapping[str, object]) -> str:
        existing = _extract_result_query_id(result)
        if existing is not None:
            return existing
        self._query_seq += 1
        return f"q-{self._query_seq}"

    def record_search(self, session_key: str, modality: str, result: Mapping[str, object]) -> None:
        if self._closed or not secrets.compare_digest(session_key if type(session_key) is str else "", self._session_key):
            return
        if self._clock() - self._created >= RETENTION_SECONDS:
            self._clear_records()
            self._poisoned = True
            return
        if self._poisoned:
            return
        if modality not in {"VIDEO_REFERENCE", "POINT", "TEXT_VIDEO"} or not isinstance(result, Mapping):
            return
        rows = _candidate_records(result, modality)
        query_id = self._next_query_id(result)
        for row in rows:
            row["query_id"] = query_id
        encoded = [json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") for row in rows]
        separators = len(rows) if self._records else max(0, len(rows) - 1)
        if (len(self._records) + len(rows) > MAX_CANDIDATE_RECORDS
                or self._serialized_bytes + sum(map(len, encoded)) + separators > MAX_HISTORY_BYTES):
            self._poisoned = True
            self._clear_records()
            return
        for row, raw in zip(rows, encoded):
            self._serialized_bytes += len(raw) + (1 if self._records else 0)
            self._records.append(row)
            fingerprint = row.get("window_fingerprint")
            if isinstance(fingerprint, str):
                prior = [r for r in self._records[:-1] if r.get("window_fingerprint") == fingerprint]
                if prior and any(not canonical_identity_matches(r, row) for r in prior):
                    self._ambiguous_fingerprints.add(fingerprint)
        for row in rows:
            self._notify_commit(row)

    def resolve(
        self,
        session_key: str,
        candidate_identity: Mapping[str, object],
        *,
        query_id: str | None = None,
    ) -> VideoReferenceLookup:
        if not self._active(session_key) or not isinstance(candidate_identity, Mapping):
            return VideoReferenceLookup("NOT_OBSERVED")
        fp = candidate_identity.get("window_fingerprint")
        if not isinstance(fp, str):
            return VideoReferenceLookup("NOT_OBSERVED")
        matches = [r for r in self._records if r.get("window_fingerprint") == fp]
        if not matches:
            return VideoReferenceLookup("NOT_OBSERVED")
        if fp in self._ambiguous_fingerprints:
            return VideoReferenceLookup("AMBIGUOUS")
        status, record = _select_query_match(matches, query_id)
        if record is None:
            return VideoReferenceLookup(status)
        if not _identity_matches_record(candidate_identity, record):
            return VideoReferenceLookup("NOT_OBSERVED")
        return VideoReferenceLookup("MATCHED", copy.deepcopy(record))

    def _project_record(self, fingerprint: str, row: Mapping[str, object]) -> dict[str, object] | None:
        if fingerprint in self._ambiguous_fingerprints:
            return {"retrieval_history_status": "AMBIGUOUS"}
        return _build_projection_entry(row)

    def resolver_projection(self, session_key: str) -> dict[str, dict[str, object]]:
        """Build the existing resolver view from canonical records at inspection time."""
        if not self._active(session_key):
            return {}
        grouped: dict[str, list[dict[str, object]]] = {}
        for record in self._records:
            fp = record.get("window_fingerprint")
            if isinstance(fp, str):
                grouped.setdefault(fp, []).append(record)
        projection: dict[str, dict[str, object]] = {}
        for fp, rows in grouped.items():
            entry = self._project_record(fp, rows[-1])
            if entry is not None:
                projection[fp] = entry
        return projection


def _has_valid_occurrence(row: Mapping[str, object], bindings: tuple[dict[str, str], ...]) -> bool:
    if _nonempty_str(row.get("source_revision_id")) and _nonempty_str(row.get("occurrence_id")):
        return True
    return any("source_revision_id" in b and "occurrence_id" in b for b in bindings)


def _copy_optional_projection_fields(entry: dict[str, object], row: Mapping[str, object]) -> None:
    if row.get("source_sha256") is not None:
        entry["source_sha256"] = row["source_sha256"]
    for key in ("query_media_sha256", "processor_receipt_sha256", "artifact_sha256"):
        if key in row:
            entry[key] = row[key]
    if "processor_receipt" in row:
        entry["processor_receipt"] = copy.deepcopy(row["processor_receipt"])


def _has_identity_fields(row: Mapping[str, object]) -> bool:
    return all(isinstance(row.get(field), str) and row.get(field) for field in _IDENTITY_FIELDS)


def _build_projection_entry(row: Mapping[str, object]) -> dict[str, object] | None:
    bindings = normalize_occurrence_bindings(row.get("occurrence_bindings"))
    if not _has_identity_fields(row) or not _has_valid_occurrence(row, bindings):
        return None
    entry: dict[str, object] = {
        **{k: row[k] for k in _IDENTITY_FIELDS if k in row},
        "source_revision_id": row.get("source_revision_id"),
        "occurrence_id": row.get("occurrence_id"),
        "occurrence_bindings": bindings,
        "original_query": row.get("original_query"),
        "rank": row.get("rank"),
        "score": row.get("score"),
        "dense_score": row.get("dense_score"),
        "rrf_score": row.get("rrf_score"),
        "query_modality": row.get("query_modality"),
        "query_id": row.get("query_id"),
        "retrieval_history_status": "MATCHED",
    }
    _copy_optional_projection_fields(entry, row)
    return copy.deepcopy(entry)


VideoReferenceSessionLedger = VideoReferenceSessionHistory
