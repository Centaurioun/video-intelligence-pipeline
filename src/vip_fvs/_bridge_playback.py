"""Playback resolution, preview delivery, media image paging, and startup fingerprinting."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Callable

from ._bridge_protocol import (
    _MAX_MEDIA_IMAGE_BYTES,
    _is_nonempty_str,
    _structured_error_code,
)

_KNOWN_PLAYBACK_ERROR_CODES = frozenset({
    "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
    "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
    "SOURCE_PLAYBACK_UNAVAILABLE",
})


def _format_personal_local_hit(hit: Any) -> dict[str, Any]:
    occurrences = [
        {
            "occurrence_id": binding.occurrence_id,
            "source_revision_id": binding.source_revision_id,
        }
        for binding in hit.occurrence_bindings
    ]
    return {
        "rank": hit.rank,
        "score": hit.score,
        "generation_id": hit.generation_id,
        "revision_id": hit.revision_id,
        "video_space_id": hit.video_space_id,
        "vector_row_id": hit.vector_row_id,
        "expected_ordinal": hit.expected_ordinal,
        "window_fingerprint": hit.window_fingerprint,
        "source_sha256": hit.source_sha256,
        "stream_index": hit.stream_index,
        "start_pts": hit.start_pts,
        "end_pts_exclusive": hit.end_pts_exclusive,
        "timebase_num": hit.timebase_num,
        "timebase_den": hit.timebase_den,
        "occurrences": occurrences,
        "evidence_class": hit.evidence_class,
        "binding_eligible": hit.binding_eligible,
        "playback_state": "NOT_REQUESTED",
    }


def _format_personal_local_hits(result: Any, evidence: Any) -> dict[str, Any]:
    hits = [_format_personal_local_hit(hit) for hit in result.hits]
    return {
        "status": "OK" if hits else "NO_MATCH",
        "query": result.query,
        "hits": hits,
        "evidence": {
            "query_attempt_id": evidence.query_attempt_id,
            "generation_id": evidence.generation_id,
            "revision_id": evidence.revision_id,
            "hit_count": evidence.hit_count,
        },
    }


def _run_guarded_search(fn: Callable[[], dict[str, Any]], fallback_code: str) -> dict[str, Any]:
    try:
        return fn()
    except ValueError as exc:
        return {"status": "ERROR", "error_code": _structured_error_code(str(exc), fallback_code), "hits": []}
    except Exception:
        return {"status": "ERROR", "error_code": fallback_code, "hits": []}


def _collect_media_derivative_matches(
    media_presentation: Any, scope: Any, derivative_id: str,
) -> tuple[list[dict[str, Any]], Any]:
    offset = 0
    matches: list[dict[str, Any]] = []
    commitment = None
    while True:
        page = media_presentation.manifest(scope, 8, offset)
        if commitment is not None and commitment != page["manifest_commitment_sha256"]:
            raise ValueError("MEDIA_MANIFEST_CHANGED")
        commitment = page["manifest_commitment_sha256"]
        matches.extend(row for row in page["samples"] if row["derivative_id"] == derivative_id)
        if page["next_offset"] is None:
            return matches, commitment
        offset = page["next_offset"]


def _resolve_media_image_delivery(
    media_presentation: Any, scope: Any, derivative_id: str,
) -> tuple[dict[str, Any], Any, dict[str, Any]]:
    image_by_id = getattr(media_presentation, "image_by_derivative_id", None)
    if callable(image_by_id):
        delivered = image_by_id(scope, derivative_id)
        return delivered["sample"], delivered["manifest_commitment_sha256"], delivered
    matches, commitment = _collect_media_derivative_matches(media_presentation, scope, derivative_id)
    if len(matches) != 1 or matches[0]["media_state"] != "READY":
        raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
    match = matches[0]
    delivered = media_presentation.image(scope, match["sample_id"], match["profile"], commitment)
    return match, commitment, delivered


def _deliver_media_image(media_presentation: Any, scope: Any, derivative_id: object) -> dict[str, Any]:
    if not _is_nonempty_str(derivative_id):
        raise ValueError("MEDIA_DERIVATIVE_ID_INVALID")
    assert isinstance(derivative_id, str)
    match, commitment, delivered = _resolve_media_image_delivery(
        media_presentation, scope, derivative_id,
    )
    raw = delivered["image_bytes"]
    if type(raw) is not bytes or len(raw) > _MAX_MEDIA_IMAGE_BYTES:
        raise ValueError("MEDIA_IMAGE_TOO_LARGE")
    return {
        "status": "OK",
        "scope": scope.to_dict(),
        "sample": match,
        "manifest_commitment_sha256": commitment,
        "image_bytes_base64": base64.b64encode(raw).decode("ascii"),
        "image_byte_length": len(raw),
    }


def _resolve_optional_path(value: Any) -> str | None:
    return str(Path(value).resolve()) if value is not None else None


def _qualified_type_name(instance: object) -> str:
    return f"{type(instance).__module__}.{type(instance).__qualname__}"


def _first_defined_profile_id(video_profile: object, video_runtime: object, video_space: object) -> Any:
    primary = getattr(video_profile, "profile_id", None) or getattr(video_runtime, "profile_id", None)
    return primary or getattr(video_space, "profile_id", None)


def _video_config_fingerprint(video_config: dict[str, Any] | None) -> dict[str, Any] | None:
    if video_config is None:
        return None
    video_runtime = video_config.get("runtime")
    video_profile = getattr(video_runtime, "profile", None)
    video_space = getattr(video_runtime, "video_space", None)
    return {
        "index_root": str(Path(video_config["index_root"]).resolve()),
        "generation_id": video_config.get("generation_id"),
        "revision_id": video_config.get("revision_id"),
        "admission_receipt_sha256": video_config.get("admission_receipt_sha256"),
        "runtime_type": _qualified_type_name(video_runtime) if video_runtime is not None else None,
        "runtime_identity": getattr(video_runtime, "runtime_identity", None),
        "runtime_fake": getattr(video_runtime, "fake", None),
        "profile_id": _first_defined_profile_id(video_profile, video_runtime, video_space),
        "profile_fingerprint": getattr(video_profile, "profile_fingerprint", None),
        "video_space_id": getattr(video_space, "video_space_id", None),
    }


def _serialize_semantic_space(semantic_space: Any) -> dict[str, Any]:
    if is_dataclass(semantic_space) and not isinstance(semantic_space, type):
        return asdict(semantic_space)
    if isinstance(semantic_space, dict):
        return semantic_space
    return {"type": _qualified_type_name(semantic_space)}


def _recovery_fingerprint_fields(recovery_startup: dict[str, Any] | None) -> dict[str, Any]:
    if recovery_startup is None:
        return {
            "recovery_enabled": False,
            "recovery_journal_path": None,
            "recovery_previous_manifest_digest": None,
        }
    return {
        "recovery_enabled": True,
        "recovery_journal_path": str(Path(recovery_startup["journal_path"]).resolve()),
        "recovery_previous_manifest_digest": getattr(
            recovery_startup.get("previous_manifest"), "manifest_digest", None
        ),
    }


def _startup_config_fingerprint(
    context: object,
    collections_path: str | None,
    recovery_startup: dict[str, Any] | None,
    video_config: dict[str, Any] | None = None,
) -> str:
    """Fingerprint effective startup bindings without including ephemeral run identity."""
    manifest = getattr(context, "manifest", None)
    runtime = getattr(context, "runtime", None)
    source_manifest_paths = getattr(context, "source_manifest_paths", ())
    payload = {
        "index_root": _resolve_optional_path(getattr(context, "index_root", None)),
        "manifest_digest": getattr(manifest, "manifest_digest", None),
        "semantic_space": _serialize_semantic_space(getattr(context, "semantic_space", None)),
        "collections_path": collections_path,
        "preview_cache_root": _resolve_optional_path(getattr(context, "preview_cache_root", None)),
        "source_manifest_paths": sorted(str(Path(path).resolve()) for path in source_manifest_paths),
        "allowed_inventory_root": _resolve_optional_path(getattr(context, "allowed_inventory_root", None)),
        "expected_attestation_sha256": getattr(context, "expected_attestation_sha256", None),
        "allow_verified_multi_occurrence_attribution": bool(
            getattr(context, "allow_verified_multi_occurrence_attribution", False)
        ),
        "source_playback_egress_manifest_digest": getattr(
            context, "source_playback_egress_manifest_digest", None
        ),
        **_recovery_fingerprint_fields(recovery_startup),
        "runtime_type": _qualified_type_name(runtime),
        "runtime_identity": getattr(runtime, "runtime_identity", None),
        "runtime_fake": getattr(runtime, "fake", None),
        "engine_type": _qualified_type_name(getattr(context, "engine", None)),
        "expected_point_snapshot_sha256": getattr(context, "expected_point_snapshot_sha256", None),
        "derived_storage_root": _resolve_optional_path(getattr(context, "derived_storage_root", None)),
        "point_sidecar_path": _resolve_optional_path(getattr(context, "point_sidecar_path", None)),
        "video_config": _video_config_fingerprint(video_config),
    }
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False, default=str,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _unavailable_source_playback_payload(code: str) -> dict[str, Any]:
    return {
        "status": "ERROR" if code.startswith("DISCOVERY_") else "UNAVAILABLE",
        "availability": "UNAVAILABLE",
        "source_verification_state": "UNAVAILABLE",
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": code,
        "source_locator": None,
    }


def _source_playback_response(resolver: Any, context: object, candidate_ref: str) -> dict[str, Any]:
    try:
        path = resolver(context, candidate_ref)
        return {
            "status": "OK",
            "availability": "AVAILABLE",
            "source_verification_state": "VERIFIED_AT_ADMISSION",
            "playback_identity_continuity": "NOT_ESTABLISHED",
            "error_code": None,
            "source_locator": str(path),
        }
    except ValueError as exc:
        raw_code = str(exc).partition(":")[0]
        code = raw_code if raw_code in _KNOWN_PLAYBACK_ERROR_CODES else "SOURCE_PLAYBACK_UNAVAILABLE"
        return _unavailable_source_playback_payload(code)
    except Exception:
        return _unavailable_source_playback_payload("SOURCE_PLAYBACK_UNAVAILABLE")


def _cached_preview_response(
    resolver: Any, context: object, candidate_ref: str, preview_kind: str,
) -> dict[str, Any]:
    try:
        metadata, artifact = resolver(context, candidate_ref, preview_kind)
        return {
            "status": "OK",
            "availability": "AVAILABLE",
            **metadata,
            "preview_bytes_base64": base64.b64encode(artifact).decode("ascii"),
            "error_code": None,
        }
    except Exception:
        return {
            "status": "UNAVAILABLE",
            "availability": "UNAVAILABLE",
            "preview_bytes_base64": None,
            "preview_kind": preview_kind,
            "error_code": "CACHED_PREVIEW_UNAVAILABLE",
        }


def _remove_selection(workspace: object, arguments: dict[str, Any]) -> dict[str, Any]:
    workspace.collections.remove_selection(arguments["collection_id"], arguments["selection_id"])
    return {"status": "OK"}


def _unavailable_identity_playback() -> dict[str, Any]:
    return {
        "status": "UNAVAILABLE",
        "availability": "UNAVAILABLE",
        "source_locator": None,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
    }


def _identity_playback_response(
    context: object, occurrence_id: str, *, expected_source_revision_id: str | None = None,
) -> dict[str, Any]:
    try:
        from .discovery_service import resolve_source_identity_playback_binding

        path, revision_id = resolve_source_identity_playback_binding(
            context,
            occurrence_id,
            expected_source_revision_id=expected_source_revision_id,
        )
        return {
            "status": "OK",
            "availability": "AVAILABLE",
            "source_locator": str(path),
            "occurrence_id": occurrence_id,
            "occurrence_identity_state": "VERIFIED",
            "custody_state": "PRESERVED",
            "source_revision_id": revision_id,
            "playback_identity_continuity": "NOT_ESTABLISHED",
        }
    except Exception:
        return _unavailable_identity_playback()


def _window_binds_occurrence(window: dict[str, Any], occurrence_id: str, source_revision_id: str) -> bool:
    return any(
        b["occurrence_id"] == occurrence_id and b["source_revision_id"] == source_revision_id
        for b in window["occurrence_bindings"]
    )


def _find_matching_window(
    expected_coverage: Any,
    occurrence_id: str,
    source_revision_id: str,
) -> dict[str, Any] | None:
    for window in expected_coverage:
        if _window_binds_occurrence(window, occurrence_id, source_revision_id):
            return window
    return None


def _entry_matches_playback_target(
    entry: Any, occurrence_id: str, expected_source_revision_id: str | None,
) -> bool:
    if entry.occurrence_id != occurrence_id:
        return False
    return expected_source_revision_id is None or entry.source_revision_id == expected_source_revision_id


def _load_verified_library_generation(service: Any, library_id: Any) -> tuple[Any, Any] | None:
    from .personal_delivery import _is_synthetic_identity
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity

    try:
        _manifest, identity, snapshot = completed_generation_with_inventory(
            service.index, library_id, service.jobs
        )
    except FileNotFoundError:
        return None
    if not _is_synthetic_identity(identity):
        validate_identity(identity)
    return identity, snapshot


def _collect_library_playback_matches(
    service: Any,
    item: Any,
    occurrence_id: str,
    expected_source_revision_id: str | None,
) -> list[tuple[Any, Any, dict[str, Any]]]:
    loaded = _load_verified_library_generation(service, item.library_id)
    if loaded is None:
        return []
    identity, snapshot = loaded
    matches: list[tuple[Any, Any, dict[str, Any]]] = []
    for entry in snapshot.entries:
        if not _entry_matches_playback_target(entry, occurrence_id, expected_source_revision_id):
            continue
        matched_window = _find_matching_window(
            identity.expected_coverage, entry.occurrence_id, entry.source_revision_id,
        )
        if matched_window is not None:
            matches.append((item, entry, matched_window))
    return matches


def _find_personal_playback_matches(
    service: Any,
    occurrence_id: str,
    expected_source_revision_id: str | None,
) -> list[tuple[Any, Any, dict[str, Any]]]:
    allowed = getattr(service, "allowed", None)
    matches: list[tuple[Any, Any, dict[str, Any]]] = []
    for item in service.registry.libraries():
        if allowed is not None and Path(item.root_path) != allowed:
            continue
        matches.extend(
            _collect_library_playback_matches(service, item, occurrence_id, expected_source_revision_id)
        )
    return matches


def _verify_restored_inventory_root(service: Any, item: Any) -> Any | None:
    from .personal_library_inventory import InventoryRoot

    if not service.restore(item):
        return None
    root = InventoryRoot.create(Path(item.root_path), item.library_id)
    if root.path not in service._roots:
        return None
    if not os.path.samestat(root._selected, service._roots[root.path]):
        return None
    return root


def _enrich_personal_playback_window(window: dict[str, Any], entry: Any) -> dict[str, Any] | None:
    enriched = dict(window)
    if enriched.get("relative_path") and enriched["relative_path"] != entry.relative_path:
        return None
    if enriched.get("source_sha256") and enriched["source_sha256"] != entry.sha256:
        return None
    enriched["relative_path"] = entry.relative_path
    enriched["source_sha256"] = entry.sha256
    return enriched


def _format_personal_playback_payload(
    playback: dict[str, Any], entry: Any, window: dict[str, Any],
) -> dict[str, Any]:
    return {
        "status": "OK",
        "availability": "AVAILABLE",
        "source_locator": playback["source_path"],
        "source_path": playback["source_path"],
        "source_pts": playback["source_pts"],
        "stream_start_pts": playback["stream_start_pts"],
        "relative_pts": playback["relative_pts"],
        "stream_index": int(window["stream_index"]),
        "timebase_num": playback["timebase_num"],
        "timebase_den": playback["timebase_den"],
        "occurrence_id": entry.occurrence_id,
        "occurrence_identity_state": "VERIFIED",
        "custody_state": "PRESERVED",
        "source_revision_id": entry.source_revision_id,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": None,
    }


def _resolve_single_personal_playback(
    service: Any, occurrence_id: str, expected_source_revision_id: str | None,
) -> dict[str, Any] | None:
    from .personal_delivery import resolve_playback

    matches = _find_personal_playback_matches(service, occurrence_id, expected_source_revision_id)
    if len(matches) != 1:
        return None
    item, entry, window = matches[0]
    root = _verify_restored_inventory_root(service, item)
    enriched = _enrich_personal_playback_window(window, entry) if root is not None else None
    if root is None or enriched is None:
        return None
    stage_dir = service.state / "stage"
    stage_dir.mkdir(exist_ok=True, mode=0o700)
    playback = resolve_playback(
        root, entry.occurrence_id, entry.source_revision_id, enriched, stage=stage_dir,
    )
    return _format_personal_playback_payload(playback, entry, window)


def _personal_identity_playback_response(
    library_management: object | None,
    personal_workspace: object | None,
    occurrence_id: str,
    *,
    expected_source_revision_id: str | None = None,
) -> dict[str, Any]:
    unavailable = _unavailable_identity_playback()
    service = library_management or getattr(personal_workspace, "_service", None)
    if service is None or not _is_nonempty_str(occurrence_id):
        return unavailable
    try:
        resolved = _resolve_single_personal_playback(service, occurrence_id, expected_source_revision_id)
        return resolved if resolved is not None else unavailable
    except Exception:
        return unavailable


def _identity_preview_response(context: object, occurrence_id: str, preview_kind: str) -> dict[str, Any]:
    try:
        from .discovery_service import resolve_source_identity_cached_preview

        metadata, artifact = resolve_source_identity_cached_preview(context, occurrence_id, preview_kind)
        return {
            "status": "OK",
            "availability": "AVAILABLE",
            **metadata,
            "preview_bytes_base64": base64.b64encode(artifact).decode("ascii"),
            "error_code": None,
        }
    except Exception:
        return {
            "status": "UNAVAILABLE",
            "availability": "UNAVAILABLE",
            "preview_kind": preview_kind,
            "preview_bytes_base64": None,
            "error_code": "CACHED_PREVIEW_UNAVAILABLE",
        }
