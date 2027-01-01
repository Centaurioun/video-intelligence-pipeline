"""Project MCP retrieval results into session-local evidence records."""
from __future__ import annotations

from collections import ChainMap
from collections.abc import Mapping, MutableMapping
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .video_reference_session import VideoReferenceSessionHistory


class PendingTextHits(ChainMap[str, dict[str, object]]):
    """Stage only changed text keys until the adapter accepts the serialized reply."""

    def __init__(self, history: dict[str, dict[str, object]], video_history: VideoReferenceSessionHistory | None):
        super().__init__({}, history)
        self._video_history = video_history

    def commit(self) -> None:
        pending, history = self.maps
        history.update(pending)
        if pending and self._video_history is not None:
            self._video_history.observe_text_commit(pending.keys())
        pending.clear()


def _resolve_response_query_id(response: Mapping[str, object]) -> str:
    import uuid

    raw_query_id = response.get("query_id")
    if isinstance(raw_query_id, str) and raw_query_id:
        return raw_query_id
    return f"q-{uuid.uuid4().hex[:16]}"


def _first_non_none(mapping: Mapping[str, object], primary: str, fallback: str) -> object:
    value = mapping.get(primary)
    return value if value is not None else mapping.get(fallback)


def _build_candidate_history_record(
    cand: Mapping[str, object],
    query_ctx: tuple[str, str, int],
    point_ctx: tuple[str | None, str | None],
) -> tuple[str, dict[str, object]] | None:
    key = cand.get("point_key")
    if not isinstance(key, str) or not key:
        return None
    query, query_id, idx = query_ctx
    point_generation_id, point_semantic_space_id = point_ctx
    record = {
        "query_id": query_id,
        "query_modality": "TEXT",
        "generation_id": cand.get("generation_id") or point_generation_id,
        "semantic_space_id": cand.get("semantic_space_id") or point_semantic_space_id,
        "point_key": key,
        "source_revision_id": cand.get("source_revision_id"),
        "occurrence_id": cand.get("occurrence_id"),
        "selected_stream_index": cand.get("selected_stream_index"),
        "source_sample_pts": cand.get("source_sample_pts"),
        "source_timebase_num": _first_non_none(cand, "source_timebase_num", "timebase_num"),
        "source_timebase_den": _first_non_none(cand, "source_timebase_den", "timebase_den"),
        "timebase_num": _first_non_none(cand, "timebase_num", "source_timebase_num"),
        "timebase_den": _first_non_none(cand, "timebase_den", "source_timebase_den"),
        "original_query": query,
        "rank": cand.get("rank", idx),
        "rrf_score": _first_non_none(cand, "rrf_score", "score"),
        "dense_score": cand.get("dense_score"),
        "channel_ranks": cand.get("channel_ranks", ()),
        "exact_term_matches": cand.get("exact_term_matches", ()),
        "exact_term_provenance": cand.get("exact_term_provenance", ()),
    }
    digest = _first_non_none(cand, "candidate_source_sha256", "source_sha256")
    if digest is not None:
        record["candidate_source_sha256"] = digest
    return key, record


def _build_video_hit_history_record(
    hit: Mapping[str, object],
    query_ctx: tuple[str, str, int],
) -> tuple[str, dict[str, object]] | None:
    from ._retrieval_history import normalize_occurrence_bindings

    key = hit.get("window_fingerprint")
    if not isinstance(key, str) or not key:
        return None
    query, query_id, idx = query_ctx
    occ_bindings = normalize_occurrence_bindings(hit.get("occurrence_bindings"))
    sole_occ = occ_bindings[0] if len(occ_bindings) == 1 else {}
    record: dict[str, object] = {
        "query_id": query_id,
        "query_modality": "TEXT_VIDEO",
        "generation_id": hit.get("generation_id"),
        "index_revision_id": _first_non_none(hit, "index_revision_id", "revision_id"),
        "video_space_id": hit.get("video_space_id"),
        "profile_fingerprint": hit.get("profile_fingerprint"),
        "window_fingerprint": key,
        "source_revision_id": hit.get("source_revision_id") or sole_occ.get("source_revision_id"),
        "occurrence_id": hit.get("occurrence_id") or sole_occ.get("occurrence_id"),
        "occurrence_bindings": occ_bindings,
        "original_query": query,
        "rank": hit.get("rank", idx),
        "rrf_score": None,
        "dense_score": hit.get("score"),
        "channel_ranks": (("VIDEO_DENSE", hit.get("rank", idx)),),
        "exact_term_matches": (),
        "exact_term_provenance": (),
    }
    source_sha256 = hit.get("source_sha256")
    if source_sha256 is not None:
        record["source_sha256"] = source_sha256
    return key, record


def _store_if_present(
    session_history: MutableMapping[str, dict[str, object]],
    entry: tuple[str, dict[str, object]] | None,
) -> None:
    if entry is not None:
        _store_session_retrieval_history(session_history, entry[0], entry[1])


def _record_video_hits(response, query, query_id, session_history):
    for idx, hit in enumerate(response.get("hits", ()), start=1):
        entry = _build_video_hit_history_record(hit, (query, query_id, idx)) if isinstance(hit, Mapping) else None
        _store_if_present(session_history, entry)


def _record_session_retrieval_hits(
    session_history: MutableMapping[str, dict[str, object]],
    *,
    query: str,
    response: Mapping[str, object],
    point_generation_id: str | None = None,
    point_semantic_space_id: str | None = None,
) -> None:
    if response.get("status") in {"ERROR", "UNAVAILABLE", "NO_MATCH", "ABSTAIN"}:
        return
    query_id = _resolve_response_query_id(response)
    point_ctx = (point_generation_id, point_semantic_space_id)
    for idx, cand in enumerate(response.get("candidates", ()), start=1):
        entry = _build_candidate_history_record(cand, (query, query_id, idx), point_ctx) if isinstance(cand, Mapping) else None
        _store_if_present(session_history, entry)
    _record_video_hits(response, query, query_id, session_history)


def _store_session_retrieval_history(
    session_history: MutableMapping[str, dict[str, object]],
    key: str,
    record: dict[str, object],
) -> None:
    """Preserve benign repeat retrievals; abstain permanently on canonical identity conflict."""
    from ._retrieval_history import merge_session_history_record

    session_history[key] = merge_session_history_record(session_history.get(key), record)


def _video_reference_projection(session_history, session_key):
    projection = session_history.resolver_projection(session_key)
    for row in projection.values():
        _enrich_projection_row(row, session_history, session_key)
    return projection


def _enrich_projection_row(row, session_history, session_key):
    if row.get("retrieval_history_status") != "MATCHED":
        return
    lookup = session_history.resolve(session_key, row)
    if lookup.status != "MATCHED" or lookup.record is None:
        return
    for field in ("reference_id", "processor_receipt", "processor_receipt_sha256"):
        if field in lookup.record:
            row[field] = lookup.record[field]
