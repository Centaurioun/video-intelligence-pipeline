"""Private helpers for compound MCP session-history key derivation and recording."""
from __future__ import annotations

from typing import Mapping


def _nonempty_str(value: object) -> str | None:
    return value if type(value) is str and value.strip() else None


def _video_hit_history_key(
    window_fingerprint: str,
    occurrence_id: object,
) -> str | tuple[str, str]:
    occ_id = _nonempty_str(occurrence_id)
    if occ_id is not None:
        return (window_fingerprint, occ_id)
    return window_fingerprint


def _store_session_retrieval_history(
    session_history: dict[str | tuple[str, str], dict[str, object]],
    key: str | tuple[str, str],
    record: dict[str, object],
) -> None:
    """Keep one unambiguous provenance row per identity; conflicts permanently abstain."""
    current = session_history.get(key)
    if current is None:
        session_history[key] = record
        return
    if current.get("retrieval_history_status") == "AMBIGUOUS":
        return
    if current != record:
        session_history[key] = {"retrieval_history_status": "AMBIGUOUS"}


def _mark_occurrences_ambiguous(
    session_history: dict[str | tuple[str, str], dict[str, object]],
    wf: str,
    occ_ids: set[str],
) -> None:
    for occ_id in occ_ids:
        session_history[(wf, occ_id)] = {"retrieval_history_status": "AMBIGUOUS"}


def _validated_binding_pair(mapping: Mapping[str, object]) -> tuple[str, str] | None:
    occ_id = _nonempty_str(mapping.get("occurrence_id"))
    src_rev = _nonempty_str(mapping.get("source_revision_id"))
    if occ_id is None or src_rev is None:
        return None
    return occ_id, src_rev


def _validated_nested_binding(item: object) -> dict[str, object] | None:
    if not isinstance(item, Mapping):
        return None
    pair = _validated_binding_pair(item)
    if pair is None:
        return None
    return {**item, "occurrence_id": pair[0], "source_revision_id": pair[1]}


def _validated_nested_bindings(
    raw_bindings: object,
) -> tuple[dict[str, object], ...] | None:
    if raw_bindings is None:
        return ()
    if not isinstance(raw_bindings, (list, tuple)):
        return None
    validated: list[dict[str, object]] = []
    for item in raw_bindings:
        parsed = _validated_nested_binding(item)
        if parsed is None:
            return None
        validated.append(parsed)
    return tuple(validated)


def _validated_top_level_binding(
    hit: Mapping[str, object],
) -> tuple[dict[str, object] | None, bool]:
    if hit.get("occurrence_id") is None:
        return None, True
    pair = _validated_binding_pair(hit)
    if pair is None:
        return None, False
    return {"occurrence_id": pair[0], "source_revision_id": pair[1]}, True


def _extract_validated_hit_bindings(
    hit: Mapping[str, object],
) -> tuple[str, dict[str, object] | None, tuple[dict[str, object], ...]] | None:
    wf = _nonempty_str(hit.get("window_fingerprint"))
    if wf is None:
        return None
    nested = _validated_nested_bindings(hit.get("occurrence_bindings"))
    if nested is None:
        return None
    top_binding, top_ok = _validated_top_level_binding(hit)
    if not top_ok:
        return None
    return wf, top_binding, nested


def _reconcile_top_and_nested_bindings(
    session_history: dict[str | tuple[str, str], dict[str, object]],
    wf: str,
    top_binding: dict[str, object],
    nested: tuple[dict[str, object], ...],
) -> tuple[dict[str, object], ...]:
    top_occ = str(top_binding["occurrence_id"])
    matched_revs = {
        b["source_revision_id"] for b in nested if b["occurrence_id"] == top_occ
    }
    if matched_revs == {top_binding["source_revision_id"]}:
        return nested
    occ_ids = {str(b["occurrence_id"]) for b in nested} | {top_occ}
    _mark_occurrences_ambiguous(session_history, wf, occ_ids)
    return ()


def _select_hit_bindings(
    session_history: dict[str | tuple[str, str], dict[str, object]],
    wf: str,
    top_binding: dict[str, object] | None,
    nested: tuple[dict[str, object], ...],
) -> tuple[dict[str, object], ...]:
    if top_binding is None:
        return nested
    if not nested:
        return (top_binding,)
    return _reconcile_top_and_nested_bindings(session_history, wf, top_binding, nested)


def _base_video_hit_record(
    hit: Mapping[str, object],
    query: str,
    idx: int,
) -> dict[str, object]:
    rank = hit.get("rank", idx)
    return {
        "generation_id": hit.get("generation_id"),
        "index_revision_id": hit.get("revision_id"),
        "video_space_id": hit.get("video_space_id"),
        "profile_fingerprint": hit.get("profile_fingerprint"),
        "window_fingerprint": hit["window_fingerprint"],
        "source_revision_id": hit.get("source_revision_id"),
        "occurrence_id": None,
        "occurrence_bindings": (),
        "original_query": query,
        "rank": rank,
        "rrf_score": None,
        "dense_score": hit.get("score"),
        "channel_ranks": (("VIDEO_DENSE", rank),),
        "exact_term_matches": (),
        "exact_term_provenance": (),
    }


def _bound_video_hit_record(
    hit: Mapping[str, object],
    query: str,
    idx: int,
    binding: Mapping[str, object],
) -> dict[str, object]:
    record = _base_video_hit_record(hit, query, idx)
    record["source_revision_id"] = binding["source_revision_id"]
    record["occurrence_id"] = binding["occurrence_id"]
    record["occurrence_bindings"] = (dict(binding),)
    return record


def _record_video_hit(
    session_history: dict[str | tuple[str, str], dict[str, object]],
    hit: Mapping[str, object],
    query: str,
    idx: int,
) -> None:
    extracted = _extract_validated_hit_bindings(hit)
    if extracted is None:
        return
    wf, top_binding, nested = extracted
    if not nested and top_binding is None:
        _store_session_retrieval_history(
            session_history, wf, _base_video_hit_record(hit, query, idx),
        )
        return
    for binding in _select_hit_bindings(session_history, wf, top_binding, nested):
        key = _video_hit_history_key(wf, binding["occurrence_id"])
        _store_session_retrieval_history(
            session_history, key, _bound_video_hit_record(hit, query, idx, binding),
        )
