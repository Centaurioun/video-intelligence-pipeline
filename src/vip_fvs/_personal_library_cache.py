"""In-memory generation and vector-matrix cache for personal library publications."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from ._personal_library_storage import fstat_tuple
from ._personal_library_streaming import load_verified_matrix
from ._personal_publication_records import _PUBLICATION_RECORD_V2_SCHEMA
from .personal_library_inventory import SOURCE_REVISION_DERIVATION_ID

_GENERATION_CACHE_LOCK = threading.RLock()
_GENERATION_CACHE: dict[tuple[str, str, str], dict[str, Any]] = {}
_LOAD_CONTEXT = threading.local()


def _current_stat_matches(
    cached: dict[str, Any],
    current_stat: tuple[int, int, int, int, int] | None,
) -> bool:
    cached_stat = cached["current_stat"]
    if current_stat is None or cached_stat is None:
        return True
    return current_stat == cached_stat


def cache_metadata_matches(
    cached: dict[str, Any],
    token: str,
    current_stat: tuple[int, int, int, int, int] | None,
) -> bool:
    """Check whether cached publication metadata matches the target token and pointer stat."""
    if not _current_stat_matches(cached, current_stat):
        return False
    expected = (_PUBLICATION_RECORD_V2_SCHEMA, token, cached["manifest"].sha256)
    actual = (
        cached.get("schema_id"),
        cached.get("record_token"),
        cached.get("manifest_sha256"),
    )
    return actual == expected


def sidecar_stats_match(cached: dict[str, Any], directory: Path) -> bool:
    """Verify every recorded sidecar file stat still matches disk."""
    items = cached.get("sidecar_stats", {}).items()
    return all(fstat_tuple(directory / rel) == expected for rel, expected in items)


def _artifact_stats_match(cached: dict[str, Any], directory: Path) -> bool:
    return all(
        fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
        for a in cached["manifest"].artifacts
    )


def _within_cached_limits(
    cached: dict[str, Any],
    rec_stat: tuple[int, int, int, int, int],
    limits: tuple[int, int],
) -> bool:
    record_limit, manifest_limit = limits
    if rec_stat != cached["record_stat"] or rec_stat[2] > record_limit:
        return False
    manifest_len = cached.get("manifest_byte_len", 0)
    return bool(cached.get("manifest_is_sidecar", False) or manifest_len <= manifest_limit)


def cache_stats_match(
    cached: dict[str, Any],
    directory: Path,
    token: str,
    limits: tuple[int, int],
) -> bool:
    """Verify record, sidecar, and sealed artifact stats still match disk within limits."""
    rec_stat = fstat_tuple(directory / token)
    if not _within_cached_limits(cached, rec_stat, limits):
        return False
    return sidecar_stats_match(cached, directory) and _artifact_stats_match(cached, directory)


def validate_cached_entry(
    cached: dict[str, Any],
    directory: Path,
    token: str,
    lookup_ctx: tuple[tuple[int, int, int, int, int] | None, tuple[int, int]],
) -> bool:
    """Safely validate a cached generation entry against on-disk stats and limits."""
    current_stat, limits = lookup_ctx
    try:
        return cache_metadata_matches(cached, token, current_stat) and cache_stats_match(
            cached, directory, token, limits
        )
    except (OSError, ValueError, KeyError):
        return False


def _verify_cached_compat(
    cache_key: tuple[str, str, str],
    cached: dict[str, Any],
    verify_compat,
) -> None:
    try:
        verify_compat(
            cache_key[1],
            cached["snapshot"],
            cached.get("source_revision_derivation_id"),
        )
    except ValueError:
        _GENERATION_CACHE.pop(cache_key, None)
        raise


def _cached_result_tuple(
    cached: dict[str, Any],
    token: str,
    current_stat: tuple[int, int, int, int, int] | None,
):
    if current_stat is not None and cached["current_stat"] is None:
        cached["current_stat"] = current_stat
    _LOAD_CONTEXT.last = (cached["manifest"].sha256, token)
    return (
        cached["manifest"],
        cached["identity"],
        cached["job_id"],
        cached["snapshot"],
        token,
    )


def lookup_cached_generation(
    cache_key: tuple[str, str, str],
    directory: Path,
    lookup_ctx: tuple[tuple[int, int, int, int, int] | None, tuple[int, int]],
    verify_compat,
):
    """Return a validated cached generation tuple, or None on miss/invalidation."""
    token = cache_key[2]
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None:
            return None
        if not validate_cached_entry(cached, directory, token, lookup_ctx):
            _GENERATION_CACHE.pop(cache_key, None)
            return None
        _verify_cached_compat(cache_key, cached, verify_compat)
        return _cached_result_tuple(cached, token, lookup_ctx[0])


def build_cache_entry(
    token: str,
    current_stat: tuple[int, int, int, int, int] | None,
    loaded: tuple[Any, ...],
) -> dict[str, Any]:
    """Assemble a generation cache entry dictionary from an uncached load tuple."""
    (
        manifest,
        identity,
        job_id,
        snapshot,
        record_stat,
        artifact_stats,
        sidecar_stats,
        manifest_is_sidecar,
        manifest_byte_len,
    ) = loaded
    return {
        "record_token": token,
        "schema_id": _PUBLICATION_RECORD_V2_SCHEMA,
        "source_revision_derivation_id": SOURCE_REVISION_DERIVATION_ID,
        "manifest_sha256": manifest.sha256,
        "manifest": manifest,
        "identity": identity,
        "job_id": job_id,
        "snapshot": snapshot,
        "current_stat": current_stat,
        "record_stat": record_stat,
        "artifact_stats": artifact_stats,
        "sidecar_stats": sidecar_stats,
        "manifest_is_sidecar": manifest_is_sidecar,
        "manifest_byte_len": manifest_byte_len,
        "matrix": None,
    }


def store_cached_generation(cache_key: tuple[str, str, str], entry: dict[str, Any]) -> None:
    """Store a generation entry in the in-memory cache."""
    with _GENERATION_CACHE_LOCK:
        _GENERATION_CACHE[cache_key] = entry


def _cached_matrix_if_fresh(cache_key: tuple[str, str, str], vec_path: Path):
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None or cached["matrix"] is None:
            return None
        try:
            expected = cached["artifact_stats"]["vectors"]
            return cached["matrix"] if fstat_tuple(vec_path) == expected else None
        except (OSError, ValueError, KeyError):
            return None


def _store_cached_matrix(cache_key: tuple[str, str, str], matrix) -> None:
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            cached["matrix"] = matrix


def _vectors_artifact(manifest):
    return next(a for a in manifest.artifacts if a.kind == "vectors")


def load_cached_matrix(index: Path, manifest, identity, *, record_token: str | None = None):
    """Load and cache the verified vector matrix for a sealed publication."""
    artifact = _vectors_artifact(manifest)
    resolved_index = index.resolve()
    vec_path = resolved_index / artifact.relative_path
    token = manifest.sha256 if record_token is None else record_token
    cache_key = (str(resolved_index), manifest.library_id, token)
    cached_matrix = _cached_matrix_if_fresh(cache_key, vec_path)
    if cached_matrix is not None:
        return cached_matrix
    matrix = load_verified_matrix(vec_path, artifact.sha256, len(identity.expected_coverage))
    _store_cached_matrix(cache_key, matrix)
    return matrix
