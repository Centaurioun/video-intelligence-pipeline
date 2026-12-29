"""Search query validation, similarity scoring, and ranking for published libraries."""
from __future__ import annotations

import hashlib
from typing import Any

from gate0.canonical_json import canonical_bytes


class MissingSearchPublication(FileNotFoundError):
    """A publication file was absent while loading the generation."""


def _require_query(condition: bool, code: str = "LIBRARY_QUERY_INVALID") -> None:
    if not condition:
        raise ValueError(code)


def validate_library_query(query: object, top_k: object) -> None:
    _require_query(type(query) is str and bool(query.strip()))
    _require_query(type(top_k) is int and 1 <= top_k <= 100)
    _require_query(len(query.encode("utf-8")) <= 1024, "LIBRARY_QUERY_TOO_LONG")


def validate_search_options(mode: object, offset: object, include_relative_path: object) -> None:
    _require_query(type(mode) is str and mode in ("MOMENT", "VIDEO"))
    _require_query(type(offset) is int and offset >= 0)
    _require_query(type(include_relative_path) is bool)


def _best_per_video(ranked: list[dict[str, Any]], limit: int | None = None) -> list[dict[str, Any]]:
    """Keep the first ranked window for each occurrence and revision."""
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for hit in ranked:
        key = (hit["occurrence_id"], hit["source_revision_id"])
        best.setdefault(key, hit)
        if limit is not None and len(best) == limit:
            break
    return list(best.values())


def _validate_search_profile(identity: Any, client: Any) -> None:
    from ._query_vector_lru import unwrap_query_vector_client

    raw_client = unwrap_query_vector_client(client)
    if identity.generation["qualification_mode"] == "PERSONAL_LOCAL":
        from .personal_model_client import PersonalModelExecutionClient
        from .personal_production import production_release

        is_valid = (
            type(raw_client) is PersonalModelExecutionClient
            and raw_client._release == production_release()
        )
        _require_query(is_valid, "LIBRARY_CLIENT_PROFILE_MISMATCH")
        return
    release = getattr(raw_client, "_release", None)
    _require_query(not getattr(release, "production_images", False), "LIBRARY_INDEX_PROFILE_MISMATCH")


def _validated_query_vector(client: Any, query: str, expected_dim: int):
    import numpy as np

    from ._query_vector_lru import embed_query_vector, evict_query_vector

    text = np.asarray(
        embed_query_vector(client, query, timeout=10, expected_dim=expected_dim),
        dtype=np.float64,
    )
    valid_shape = text.shape == (1, expected_dim) and bool(np.isfinite(text).all())
    valid_norm = valid_shape and bool(np.isclose(np.linalg.norm(text), 1.0, atol=1e-6))
    if not valid_norm:
        evict_query_vector(client, query)
        raise ValueError("QUERY_VECTOR_INVALID")
    return text


def _similarities(matrix: Any, client: Any, query: str):
    import numpy as np

    text = _validated_query_vector(client, query, int(matrix.shape[1]))
    lengths = np.linalg.norm(matrix.astype(np.float64), axis=1)
    valid_lengths = bool(np.isfinite(lengths).all()) and not bool(np.any(lengths == 0))
    _require_query(valid_lengths, "LIBRARY_VECTOR_INVALID")
    return np.clip((matrix @ text[0]) / (lengths * np.linalg.norm(text)), -1.0, 1.0)


def _binding_hit(
    identity: Any,
    window_ctx: tuple[dict[str, Any], int, float, bool],
    binding: dict[str, Any],
    inv: dict[str, Any],
) -> dict[str, Any]:
    window, row, score_val, binding_eligible = window_ctx
    return {
        "score": score_val,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "video_space_id": identity.video_space_id,
        "window_fingerprint": window["window_fingerprint"],
        "expected_ordinal": window.get("expected_ordinal", row),
        "vector_row_id": row,
        "stream_index": window["stream_index"],
        "start_pts": window["start_pts"],
        "end_pts_exclusive": window["end_pts_exclusive"],
        "timebase_num": window["timebase_num"],
        "timebase_den": window["timebase_den"],
        "occurrence_id": binding["occurrence_id"],
        "source_revision_id": binding["source_revision_id"],
        "source_sha256": inv.get("source_sha256", ""),
        "evidence_class": "MATCHED",
        "binding_eligible": binding_eligible,
    }


def _hit_with_optional_path(
    hit: dict[str, Any],
    inv: dict[str, Any],
    include_relative_path: bool,
) -> dict[str, Any]:
    if include_relative_path:
        hit["relative_path"] = inv.get("relative_path", "")
    return hit


def _hit_sort_key(hit: dict[str, Any]) -> tuple[float, str, str, str]:
    return (
        -hit["score"],
        hit["window_fingerprint"],
        hit["occurrence_id"],
        hit["source_revision_id"],
    )


def _ranked_windows(
    identity: Any,
    scores: Any,
    *,
    include_relative_path: bool = False,
) -> list[dict[str, Any]]:
    inventory_by_occ = {m["occurrence_id"]: m for m in identity.declared_inventory}
    raw_hits: list[dict[str, Any]] = []
    for row in range(len(scores)):
        window = identity.expected_coverage[row]
        bindings = window["occurrence_bindings"]
        ctx = (window, row, float(scores[row]), len(bindings) == 1)
        for binding in bindings:
            inv = inventory_by_occ.get(binding["occurrence_id"], {})
            hit = _binding_hit(identity, ctx, binding, inv)
            raw_hits.append(_hit_with_optional_path(hit, inv, include_relative_path))
    raw_hits.sort(key=_hit_sort_key)
    return raw_hits


def _select_hits(
    raw_hits: list[dict[str, Any]],
    top_k: int,
    mode: str,
    *,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    ordered = _best_per_video(raw_hits) if mode == "VIDEO" else raw_hits
    page = ordered[offset:offset + top_k]
    hits = [{**hit, "rank": rank} for rank, hit in enumerate(page, start=offset + 1)]
    return hits, len(ordered)


def _compatibility_sha256(identity: Any) -> str:
    return hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()


def _build_search_response(
    manifest: Any,
    identity: Any,
    query: str,
    page: tuple[str, list[dict[str, Any]], int],
) -> dict[str, Any]:
    library_id, hits, total = page
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    return {
        "generation": manifest.sha256,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "library_id": library_id,
        "query_id": f"q-{query_sha256[:16]}",
        "query_sha256": query_sha256,
        "snapshot_sha256": manifest.sha256,
        "compatibility_sha256": _compatibility_sha256(identity),
        "coverage": manifest.coverage_state,
        "excluded": len(manifest.excluded_occurrences),
        "total": total,
        "hits": hits,
    }


def execute_search(
    manifest: Any,
    identity: Any,
    matrix: Any,
    request: tuple[str, Any, str, int, str, int, bool],
) -> dict[str, Any]:
    """Score and rank windows for a validated search generation and vector matrix."""
    library_id, client, query, top_k, mode, offset, include_relative_path = request
    scores = _similarities(matrix, client, query)
    ranked = _ranked_windows(identity, scores, include_relative_path=include_relative_path)
    hits, total = _select_hits(ranked, top_k, mode, offset=offset)
    return _build_search_response(manifest, identity, query, (library_id, hits, total))
