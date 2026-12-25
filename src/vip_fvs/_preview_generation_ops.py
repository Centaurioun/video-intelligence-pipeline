"""Preview cache generation rekey and discard helpers."""
from __future__ import annotations

import os
from pathlib import Path
import time
import uuid


def validate_generation_id(generation_id: str) -> str:
    if type(generation_id) is not str or not generation_id:
        raise ValueError("INVALID_PREVIEW_GENERATION_ID")
    return generation_id


def resolve_sink_generation_id(generation_id: str | None) -> str:
    if generation_id is None:
        return f"pending:{uuid.uuid4().hex}"
    return validate_generation_id(generation_id)


def _update_generation_order(
    order: list[str],
    source_id: str,
    target_id: str | None = None,
) -> list[str]:
    updated = [gen for gen in order if gen != source_id]
    if target_id is not None and target_id not in updated:
        updated.append(target_id)
    return updated


def _is_valid_regular_file(target: Path | None) -> bool:
    if target is None or target.is_symlink():
        return False
    return target.is_file()


def _rekey_single_entry(
    cache,
    entry: dict,
    target_generation_id: str,
    now_ns: int,
) -> tuple[str, dict] | None:
    from .personal_preview_adapter import compute_derivative_id

    old_rel = str(entry.get("rel_path", ""))
    old_target = cache.root / old_rel if old_rel else None
    if not _is_valid_regular_file(old_target):
        return None
    new_derivative_id = compute_derivative_id(
        library_id=str(entry.get("library_id", cache.library_id)),
        generation_id=target_generation_id,
        source_revision_id=str(entry.get("source_revision_id", "")),
        source_sha256=str(entry.get("source_sha256", "")),
        stream_index=int(entry.get("stream_index", 0)),
        window_fingerprint=str(entry.get("window_fingerprint", "")),
        sample_id=str(entry.get("sample_id", "")),
        pts=int(entry.get("pts", 0)),
        timebase_num=int(entry.get("timebase_num", 1)),
        timebase_den=int(entry.get("timebase_den", 1)),
        profile=str(entry["profile"]),
        render_sha256=str(entry["render_sha256"]),
    )
    new_rel_path = f"{new_derivative_id}.jpg"
    new_target = cache.root / new_rel_path
    if old_target != new_target:
        os.replace(old_target, new_target)
    new_entry = dict(entry)
    new_entry.update(
        derivative_id=new_derivative_id,
        generation_id=target_generation_id,
        rel_path=new_rel_path,
        last_access_ns=now_ns,
    )
    return new_derivative_id, new_entry


def rekey_cache_generation(
    cache,
    source_generation_id: str,
    target_generation_id: str,
) -> int:
    """Atomically rebind cached derivatives from a staging generation to a sealed generation."""
    validate_generation_id(source_generation_id)
    validate_generation_id(target_generation_id)
    if source_generation_id == target_generation_id:
        return 0
    with cache._lock:
        manifest = cache._load_manifest()
        matching = [
            (key, entry)
            for key, entry in list(manifest.items())
            if entry.get("generation_id") == source_generation_id
        ]
        if not matching:
            cache._generation_order = _update_generation_order(
                cache._generation_order, source_generation_id
            )
            return 0
        rekeyed = _apply_rekey_entries(cache, manifest, matching, target_generation_id)
        cache._generation_order = _update_generation_order(
            cache._generation_order, source_generation_id, target_generation_id
        )
        cache._prune_locked(manifest, current_generation=target_generation_id)
        cache._save_manifest(manifest)
        return rekeyed


def _apply_rekey_entries(
    cache,
    manifest: dict[str, dict],
    matching: list[tuple[str, dict]],
    target_generation_id: str,
) -> int:
    rekeyed = 0
    now_ns = time.monotonic_ns()
    for old_key, entry in matching:
        manifest.pop(old_key, None)
        result = _rekey_single_entry(cache, entry, target_generation_id, now_ns)
        if result is not None:
            new_key, new_entry = result
            manifest[new_key] = new_entry
            rekeyed += 1
    return rekeyed


def _unlink_entry_file(root: Path, entry: dict) -> None:
    rel_path = entry.get("rel_path")
    if not isinstance(rel_path, str) or not rel_path:
        return
    try:
        (root / rel_path).unlink(missing_ok=True)
    except OSError:
        pass


def discard_cache_generation(cache, generation_id: str) -> int:
    """Remove all cached derivatives belonging to a cancelled or failed generation."""
    validate_generation_id(generation_id)
    with cache._lock:
        manifest = cache._load_manifest()
        matching = [
            (key, entry)
            for key, entry in list(manifest.items())
            if entry.get("generation_id") == generation_id
        ]
        cache._generation_order = _update_generation_order(
            cache._generation_order, generation_id
        )
        if not matching:
            return 0
        for key, entry in matching:
            _unlink_entry_file(cache.root, entry)
            manifest.pop(key, None)
        cache._save_manifest(manifest)
        return len(matching)
