"""Bounded, ephemeral VIDEO_REFERENCE retrieval provenance for one adapter instance."""
from __future__ import annotations

from dataclasses import dataclass
import copy
import json
import math
import secrets
import time
from typing import Callable, Mapping


MAX_CANDIDATE_RECORDS = 1024
MAX_HISTORY_BYTES = 4 * 1024 * 1024
RETENTION_SECONDS = 30 * 60

_IDENTITY_FIELDS = (
    "generation_id", "index_revision_id", "video_space_id",
    "profile_fingerprint", "window_fingerprint", "source_revision_id",
)
_SCALAR_FIELDS = frozenset({
    *_IDENTITY_FIELDS, "revision_id", "occurrence_id", "original_query", "rank",
    "score", "dense_score", "rrf_score", "query_modality", "reference_id",
    "query_media_sha256", "source_sha256", "video_manifest_sha256",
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


_CANONICAL_RECORD_IDENTITY_FIELDS = (
    *_IDENTITY_FIELDS,
    "occurrence_id",
    "occurrence_bindings",
)


def _canonical_identity_matches(
    existing: Mapping[str, object],
    incoming: Mapping[str, object],
) -> bool:
    return all(existing.get(field) == incoming.get(field) for field in _CANONICAL_RECORD_IDENTITY_FIELDS)


class VideoReferenceSessionHistory:
    """One isolated server-instance history. Overflow/loss poisons matches until expiry."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._created = clock()
        self._session_key = secrets.token_urlsafe(32)
        self._records: list[dict[str, object]] = []
        self._record_bytes: list[int] = []
        # Canonical JSON list framing: opening and closing brackets.
        self._serialized_bytes = 2
        self._poisoned = False
        self._ambiguous_fingerprints: set[str] = set()

    @property
    def session_key(self) -> str:
        """Opaque server-generated instance key; adapters never expose it to requests."""
        return self._session_key

    def _clear_and_poison(self) -> None:
        self._records.clear()
        self._record_bytes.clear()
        self._ambiguous_fingerprints.clear()
        self._serialized_bytes = 2
        self._poisoned = True

    def _active(self, session_key: str) -> bool:
        if self._clock() - self._created >= RETENTION_SECONDS:
            self._clear_and_poison()
        return (type(session_key) is str and secrets.compare_digest(session_key, self._session_key)
                and not self._poisoned)

    def _append_record(self, row: dict[str, object], raw_len: int) -> None:
        separator = 1 if self._records else 0
        self._serialized_bytes += raw_len + separator
        self._records.append(row)
        self._record_bytes.append(raw_len)

    def _replace_record(self, idx: int, row: dict[str, object], raw_len: int) -> None:
        self._serialized_bytes += raw_len - self._record_bytes[idx]
        self._records[idx] = row
        self._record_bytes[idx] = raw_len

    def _fingerprint_indices(self, fingerprint: str) -> list[int]:
        return [
            idx for idx, existing in enumerate(self._records)
            if existing.get("window_fingerprint") == fingerprint
        ]

    def _matches_single_prior(self, prior_indices: list[int], row: dict[str, object]) -> bool:
        if len(prior_indices) != 1:
            return False
        return _canonical_identity_matches(self._records[prior_indices[0]], row)

    def _upsert_record(self, row: dict[str, object], raw_len: int) -> None:
        fingerprint = row.get("window_fingerprint")
        if not isinstance(fingerprint, str):
            self._append_record(row, raw_len)
            return
        if fingerprint in self._ambiguous_fingerprints:
            return
        prior_indices = self._fingerprint_indices(fingerprint)
        if not prior_indices:
            self._append_record(row, raw_len)
            return
        if self._matches_single_prior(prior_indices, row):
            self._replace_record(prior_indices[0], row, raw_len)
            return
        self._ambiguous_fingerprints.add(fingerprint)

    def record_search(self, session_key: str, modality: str, result: Mapping[str, object]) -> None:
        if not secrets.compare_digest(session_key if type(session_key) is str else "", self._session_key):
            return
        if self._clock() - self._created >= RETENTION_SECONDS:
            self._clear_and_poison()
            return
        if self._poisoned:
            return
        if modality not in {"VIDEO_REFERENCE", "POINT", "TEXT_VIDEO"} or not isinstance(result, Mapping):
            return
        rows = _candidate_records(result, modality)
        encoded = [json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") for row in rows]
        separators = len(rows) if self._records else max(0, len(rows) - 1)
        if (len(self._records) + len(rows) > MAX_CANDIDATE_RECORDS
                or self._serialized_bytes + sum(map(len, encoded)) + separators > MAX_HISTORY_BYTES):
            self._clear_and_poison()
            return
        for row, raw in zip(rows, encoded):
            self._upsert_record(row, len(raw))

    def resolve(self, session_key: str, candidate_identity: Mapping[str, object]) -> VideoReferenceLookup:
        if not self._active(session_key):
            return VideoReferenceLookup("NOT_OBSERVED")
        if not isinstance(candidate_identity, Mapping):
            return VideoReferenceLookup("NOT_OBSERVED")
        fp = candidate_identity.get("window_fingerprint")
        matches = [r for r in self._records if r.get("window_fingerprint") == fp and isinstance(fp, str)]
        if not matches:
            return VideoReferenceLookup("NOT_OBSERVED")
        if fp in self._ambiguous_fingerprints or len(matches) != 1:
            return VideoReferenceLookup("AMBIGUOUS")
        record = matches[0]
        if any(candidate_identity.get(k) != record.get(k) for k in _IDENTITY_FIELDS):
            return VideoReferenceLookup("NOT_OBSERVED")
        return VideoReferenceLookup("MATCHED", copy.deepcopy(record))

    def resolver_projection(self, session_key: str) -> dict[str, dict[str, object]]:
        """Build the existing resolver view from canonical records at inspection time."""
        if not self._active(session_key):
            return {}
        projection: dict[str, dict[str, object]] = {}
        grouped: dict[str, list[dict[str, object]]] = {}
        for record in self._records:
            fp = record.get("window_fingerprint")
            if isinstance(fp, str):
                grouped.setdefault(fp, []).append(record)
        for fp, rows in grouped.items():
            if fp in self._ambiguous_fingerprints or len(rows) != 1:
                projection[fp] = {"retrieval_history_status": "AMBIGUOUS"}
                continue
            row = rows[0]
            bindings = row.get("occurrence_bindings")
            has_occurrence = (
                isinstance(row.get("source_revision_id"), str)
                and isinstance(row.get("occurrence_id"), str)
            ) or any(
                isinstance(binding, Mapping)
                and isinstance(binding.get("source_revision_id"), str)
                and isinstance(binding.get("occurrence_id"), str)
                for binding in (bindings if isinstance(bindings, list) else ())
            )
            if not all(isinstance(row.get(field), str) and row.get(field) for field in _IDENTITY_FIELDS) or not has_occurrence:
                continue
            projection[fp] = {
                **{k: row[k] for k in _IDENTITY_FIELDS if k in row},
                "revision_id": row.get("index_revision_id"),
                "source_revision_id": row.get("source_revision_id"),
                "occurrence_id": row.get("occurrence_id"),
                "occurrence_bindings": row.get("occurrence_bindings"),
                "original_query": row.get("original_query"), "rank": row.get("rank"),
                "score": row.get("score"), "dense_score": row.get("dense_score"),
                "rrf_score": row.get("rrf_score"), "query_modality": row.get("query_modality"),
                "retrieval_history_status": "MATCHED",
            }
            projection[fp] = copy.deepcopy(projection[fp])
            for key in ("query_media_sha256", "processor_receipt_sha256", "artifact_sha256"):
                if key in row:
                    projection[fp][key] = row[key]
            if "processor_receipt" in row:
                projection[fp]["processor_receipt"] = copy.deepcopy(row["processor_receipt"])
        return projection
