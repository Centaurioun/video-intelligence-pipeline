"""Chunked vector norm validation, cosine scoring, and hit materialization."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from gate0.canonical_json import canonical_bytes

from ._publication_cache import CacheKey, CacheMap, cache_touch
from ._publication_io import fstat_tuple

VECTOR_CHUNK_ROWS = 1024


def validated_row_norms(matrix: Any, *, chunk_rows: int = VECTOR_CHUNK_ROWS):
    import numpy as np

    rows = matrix.shape[0]
    norms = np.empty(rows, dtype=np.float64)
    for start in range(0, rows, chunk_rows):
        end = min(start + chunk_rows, rows)
        chunk = np.asarray(matrix[start:end], dtype=np.float64)
        if not np.isfinite(chunk).all():
            raise ValueError("LIBRARY_VECTOR_INVALID")
        chunk_norms = np.linalg.norm(chunk, axis=1)
        if not np.isfinite(chunk_norms).all() or np.any(chunk_norms == 0):
            raise ValueError("LIBRARY_VECTOR_INVALID")
        norms[start:end] = chunk_norms
    norms.setflags(write=False)
    return norms


def valid_cached_matrix(cached: dict[str, Any], vec_path: Path):
    try:
        if fstat_tuple(vec_path) != cached["artifact_stats"]["vectors"]:
            return None
        if cached.get("row_norms") is None:
            cached["row_norms"] = validated_row_norms(cached["matrix"])
        return cached["matrix"]
    except (OSError, ValueError, KeyError):
        return None


def cached_matrix_hit(cache: CacheMap, lock: Any, cache_key: CacheKey, vec_path: Path):
    with lock:
        cached = cache.get(cache_key)
        if cached is None or cached.get("matrix") is None:
            return None
        matrix = valid_cached_matrix(cached, vec_path)
        if matrix is not None:
            cache_touch(cache, cache_key)
            return matrix
        cache.pop(cache_key, None)
        return None


def cached_row_norms(cache: CacheMap, lock: Any, cache_key: CacheKey, matrix: Any):
    with lock:
        cached = cache.get(cache_key)
        if cached is not None and cached.get("matrix") is matrix:
            row_norms = cached.get("row_norms")
            if row_norms is not None:
                return row_norms
    return validated_row_norms(matrix)


def cosine_scores(matrix: Any, row_norms: Any, query_vec: Any, query_norm: Any):
    import numpy as np

    rows = matrix.shape[0]
    scores = np.empty(rows, dtype=np.float64)
    for start in range(0, rows, VECTOR_CHUNK_ROWS):
        end = min(start + VECTOR_CHUNK_ROWS, rows)
        chunk = np.asarray(matrix[start:end], dtype=np.float64)
        dots = chunk @ query_vec
        scores[start:end] = np.clip(dots / (row_norms[start:end] * query_norm), -1.0, 1.0)
    return scores


def candidate_rows(scores: Any, top_k: int):
    import numpy as np

    if len(scores) <= top_k:
        return range(len(scores))
    kth_idx = int(np.argpartition(scores, -top_k)[-top_k])
    threshold = float(scores[kth_idx])
    return np.flatnonzero(scores >= threshold)


def build_inventory_lookups(identity: Any, snapshot: Any):
    inventory_by_key = {
        (m["occurrence_id"], m["source_revision_id"]): m
        for m in identity.declared_inventory
    }
    snapshot_entries = snapshot.entries if snapshot is not None else ()
    snapshot_by_key = {
        (entry.occurrence_id, entry.source_revision_id): entry
        for entry in snapshot_entries
    }
    return inventory_by_key, snapshot_by_key


def resolve_hit_inventory_fields(
    inventory_by_key: dict[tuple[str, str], dict[str, Any]],
    snapshot_by_key: dict[tuple[str, str], Any],
    occ_id: str,
    src_rev_id: str,
) -> tuple[str, str]:
    key = (occ_id, src_rev_id)
    inv = inventory_by_key.get(key, {})
    entry = snapshot_by_key.get(key)
    relative_path = (entry.relative_path or "") if entry is not None else ""
    entry_sha256 = (entry.sha256 or "") if entry is not None else ""
    source_sha256 = inv.get("source_sha256") or entry_sha256
    return relative_path, source_sha256


def materialize_hits(
    identity: Any, scores: Any, rows: Any, snapshot: Any = None,
) -> list[dict[str, Any]]:
    inventory_by_key, snapshot_by_key = build_inventory_lookups(identity, snapshot)
    raw_hits: list[dict[str, Any]] = []
    for row_idx in rows:
        row = int(row_idx)
        window = identity.expected_coverage[row]
        score_val = float(scores[row])
        for binding in window["occurrence_bindings"]:
            occ_id = binding["occurrence_id"]
            src_rev_id = binding["source_revision_id"]
            relative_path, source_sha256 = resolve_hit_inventory_fields(
                inventory_by_key, snapshot_by_key, occ_id, src_rev_id,
            )
            raw_hits.append({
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
                "occurrence_id": occ_id,
                "source_revision_id": src_rev_id,
                "relative_path": relative_path,
                "source_sha256": source_sha256,
                "evidence_class": "MATCHED",
                "binding_eligible": False,
            })
    return raw_hits


def rank_hits(
    identity: Any, scores: Any, top_k: int, snapshot: Any = None,
) -> list[dict[str, Any]]:
    candidates = candidate_rows(scores, top_k)
    raw_hits = materialize_hits(identity, scores, candidates, snapshot)
    if len(raw_hits) < top_k and len(candidates) < len(scores):
        raw_hits = materialize_hits(identity, scores, range(len(scores)), snapshot)
    raw_hits.sort(key=lambda h: (
        -h["score"],
        h["window_fingerprint"],
        h["occurrence_id"],
        h["source_revision_id"],
    ))
    hits = raw_hits[:top_k]
    for rank, hit in enumerate(hits, start=1):
        hit["rank"] = rank
    return hits


def compatibility_digest(identity: Any) -> str:
    """Compute canonical compatibility SHA-256 over space, policy, and runtime identity."""
    return hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()


def build_search_response(
    manifest: Any, identity: Any, library_id: str, query: str,
) -> dict[str, Any]:
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    compatibility_sha256 = compatibility_digest(identity)
    return {
        "generation": manifest.sha256,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "library_id": library_id,
        "query_id": f"q-{query_sha256[:16]}",
        "query_sha256": query_sha256,
        "snapshot_sha256": manifest.sha256,
        "compatibility_sha256": compatibility_sha256,
        "coverage": manifest.coverage_state,
        "excluded": len(manifest.excluded_occurrences),
    }
