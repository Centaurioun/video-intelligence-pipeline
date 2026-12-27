"""Search validation, space binding, scoring, and top-K hit helpers for publication."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from gate0.canonical_json import canonical_bytes

_SCORE_ERROR_MAP = {
    "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID": "QUERY_VECTOR_INVALID",
    "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID": "LIBRARY_VECTOR_INVALID",
    "VIDEO_RETRIEVAL_SCORE_NONFINITE": "LIBRARY_VECTOR_INVALID",
    "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE": "LIBRARY_CLIENT_PROFILE_MISMATCH",
}


@dataclass(frozen=True)
class SearchHitContext:
    scores: list[float]
    identity: Any
    inventory_by_key: dict[tuple[str, str], dict[str, Any]]
    snapshot_by_key: dict[tuple[str, str], Any]


def validate_library_query(query, top_k) -> None:
    if (type(query) is not str or not query.strip()
            or type(top_k) is not int or not 1 <= top_k <= 100):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if len(query.encode("utf-8")) > 1024:
        raise ValueError("LIBRARY_QUERY_TOO_LONG")


def compatibility_digest(identity) -> str:
    """Compute canonical compatibility SHA-256 over space, policy, and runtime identity."""
    return hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()


def _binding_from_space(runtime_identity, video_space_id, space):
    from .video_retrieval import video_space_binding_from_space

    try:
        return video_space_binding_from_space(
            runtime_identity, space, video_space_id=video_space_id,
        )
    except ValueError as exc:
        if str(exc) == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE":
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH") from exc
        raise


def _production_space_binding():
    from .personal_production import production_profile
    from .video_retrieval import video_space_binding_from_space

    space, _policy, runtime_identity = production_profile()
    return video_space_binding_from_space(runtime_identity, space)


def _synthetic_client_binding(client):
    from .video_retrieval import VideoSpaceBinding

    explicit = getattr(client, "video_space_binding", None)
    if isinstance(explicit, VideoSpaceBinding):
        return explicit
    video_space_id = getattr(client, "video_space_id", None)
    if video_space_id is None:
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    return _binding_from_space(
        getattr(client, "runtime_identity", None),
        video_space_id,
        getattr(client, "space", None),
    )


def _require_production_client(client):
    from .personal_model_client import PersonalModelExecutionClient
    from .personal_production import production_release

    if type(client) is not PersonalModelExecutionClient:
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    if client._release != production_release():
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    return _production_space_binding()


def _resolve_search_binding(identity, client):
    generation = getattr(identity, "generation", None)
    mode = getattr(generation, "get", lambda _k: None)("qualification_mode")
    if mode == "PERSONAL_LOCAL":
        return _require_production_client(client)
    if getattr(getattr(client, "_release", None), "production_images", False):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    if mode != "SYNTHETIC":
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    return _synthetic_client_binding(client)


def _validate_search_compatibility(identity, binding) -> None:
    from .video_retrieval import validate_video_space_compatibility

    try:
        validate_video_space_compatibility(
            getattr(identity, "runtime_identity", None),
            getattr(identity, "video_space_id", None),
            getattr(identity, "space", None),
            binding,
        )
    except ValueError as exc:
        if str(exc) == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE":
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH") from exc
        raise


def _parse_query_vector(query_batch, dimension: int):
    import numpy as np

    try:
        text = np.asarray(query_batch, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("QUERY_VECTOR_INVALID") from exc
    if text.shape != (1, dimension):
        raise ValueError("QUERY_VECTOR_INVALID")
    return text[0]


def _score_search_vectors(query_batch, matrix, binding) -> list[float]:
    from .video_retrieval import score_video_window_vectors

    query_vec = _parse_query_vector(query_batch, binding.dimension)
    try:
        scored = score_video_window_vectors(query_vec, matrix, binding)
    except ValueError as exc:
        translated = _SCORE_ERROR_MAP.get(str(exc))
        if translated is not None:
            raise ValueError(translated) from exc
        raise
    return [max(-1.0, min(1.0, score)) for score, _ordinal in scored]


def _select_candidate_rows(scores, expected_coverage, top_k: int):
    import numpy as np

    scores_arr = np.asarray(scores, dtype=np.float64)
    total_rows = len(scores_arr)
    if total_rows <= top_k:
        return range(total_rows)
    threshold = float(np.partition(scores_arr, total_rows - top_k)[total_rows - top_k])
    candidate_rows = np.flatnonzero(scores_arr >= threshold).tolist()
    if sum(len(expected_coverage[r]["occurrence_bindings"]) for r in candidate_rows) < top_k:
        return range(total_rows)
    return candidate_rows


def _iter_candidate_keys(scores, expected_coverage, candidate_rows):
    for row in candidate_rows:
        window = expected_coverage[row]
        neg_score = -float(scores[row])
        window_fp = window["window_fingerprint"]
        for binding_idx, occ_binding in enumerate(window["occurrence_bindings"]):
            yield (
                neg_score,
                window_fp,
                occ_binding["occurrence_id"],
                occ_binding["source_revision_id"],
                row,
                binding_idx,
            )


def _build_hit_context(scores: list[float], identity, snapshot) -> SearchHitContext:
    inventory_by_key = {
        (m["occurrence_id"], m["source_revision_id"]): m
        for m in identity.declared_inventory
    }
    snapshot_by_key = {
        (entry.occurrence_id, entry.source_revision_id): entry
        for entry in snapshot.entries
    }
    return SearchHitContext(
        scores=scores,
        identity=identity,
        inventory_by_key=inventory_by_key,
        snapshot_by_key=snapshot_by_key,
    )


def _resolve_hit_inventory_fields(
    ctx: SearchHitContext,
    occ_id: str,
    src_rev_id: str,
) -> tuple[str, str]:
    key = (occ_id, src_rev_id)
    inv = ctx.inventory_by_key.get(key, {})
    entry = ctx.snapshot_by_key.get(key)
    relative_path = (entry.relative_path or "") if entry is not None else ""
    entry_sha256 = (entry.sha256 or "") if entry is not None else ""
    source_sha256 = inv.get("source_sha256") or entry_sha256
    return relative_path, source_sha256


def _build_search_hit(rank: int, candidate: tuple[Any, ...], ctx: SearchHitContext) -> dict[str, Any]:
    _neg, _fp, occ_id, src_rev_id, row, _bidx = candidate
    window = ctx.identity.expected_coverage[row]
    relative_path, source_sha256 = _resolve_hit_inventory_fields(ctx, occ_id, src_rev_id)
    return {
        "rank": rank,
        "score": float(ctx.scores[row]),
        "generation_id": ctx.identity.video_generation_id,
        "revision_id": ctx.identity.video_revision_id,
        "video_space_id": ctx.identity.video_space_id,
        "window_fingerprint": window["window_fingerprint"],
        "expected_ordinal": window.get("expected_ordinal", row),
        "vector_row_id": row,
        "stream_index": window["stream_index"],
        "start_pts": window["start_pts"],
        "end_pts_exclusive": window["end_pts_exclusive"],
        "timebase_num": window["timebase_num"],
        "timebase_den": window["timebase_den"],
        "occurrence_id": occ_id,
        "source_revision_id": src_rev_id,
        "relative_path": relative_path,
        "source_sha256": source_sha256,
        "evidence_class": "MATCHED",
        "binding_eligible": False,
    }
