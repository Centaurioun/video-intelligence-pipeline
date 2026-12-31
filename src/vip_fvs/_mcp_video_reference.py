"""Video reference admission, serialized session history and visual inspection."""
from __future__ import annotations

import copy
import re
from typing import Callable, Mapping

from ._mcp_errors import _error_response
from ._mcp_retrieval_records import _video_reference_projection
from ._retrieval_history import (
    _PER_QUERY_METADATA_FIELDS,
    canonical_identity_matches,
    extract_query_entry,
    merge_session_history_record,
)


def _is_video_reference_entry(entry: object) -> bool:
    return isinstance(entry, Mapping) and entry.get("query_modality") == "VIDEO_REFERENCE"


def _has_video_reference_provenance(record: Mapping[str, object]) -> bool:
    history = record.get("query_history")
    if isinstance(history, (list, tuple)):
        return any(_is_video_reference_entry(entry) for entry in history)
    return record.get("query_modality") == "VIDEO_REFERENCE"


def _remaining_non_video_history(record: Mapping[str, object]) -> tuple[dict[str, object], ...]:
    history = record.get("query_history")
    if isinstance(history, (list, tuple)):
        return tuple(entry for entry in history if not _is_video_reference_entry(entry))
    if record.get("query_modality") == "VIDEO_REFERENCE":
        return ()
    return (extract_query_entry(record),)


def _prune_expired_video_reference_entry(
    resolver_history: dict[str, dict[str, object]],
    key: str,
) -> None:
    current = resolver_history.get(key)
    if not isinstance(current, Mapping) or current.get("retrieval_history_status") == "AMBIGUOUS":
        return
    if not _has_video_reference_provenance(current):
        return
    remaining = _remaining_non_video_history(current)
    if not remaining:
        resolver_history.pop(key, None)
        return
    canonical = {
        field: value
        for field, value in current.items()
        if field not in _PER_QUERY_METADATA_FIELDS
    }
    resolver_history[key] = {
        **canonical,
        **copy.deepcopy(remaining[-1]),
        "query_history": remaining,
        "retrieval_history_status": "MATCHED",
    }


def _has_projected_query(
    current: Mapping[str, object],
    projected: Mapping[str, object],
) -> bool:
    query_id = projected.get("query_id")
    if not isinstance(query_id, str) or not query_id:
        return False
    modality = projected.get("query_modality")
    history = current.get("query_history")
    if not isinstance(history, (list, tuple)):
        return current.get("query_id") == query_id and current.get("query_modality") == modality
    return any(
        isinstance(entry, Mapping)
        and entry.get("query_id") == query_id
        and entry.get("query_modality") == modality
        for entry in history
    )


def _merge_projected_entry(
    resolver_history: dict[str, dict[str, object]],
    key: str,
    projected: Mapping[str, object],
) -> None:
    current = resolver_history.get(key)
    if (
        isinstance(current, Mapping)
        and current.get("retrieval_history_status") != "AMBIGUOUS"
        and projected.get("retrieval_history_status") != "AMBIGUOUS"
        and canonical_identity_matches(current, projected)
        and _has_projected_query(current, projected)
    ):
        return
    resolver_history[key] = merge_session_history_record(current, projected)


def _sync_video_reference_projection(
    resolver_history: dict[str, dict[str, object]],
    projection: Mapping[str, Mapping[str, object]],
    projected_keys: set[str],
) -> None:
    for key in (set(resolver_history) | projected_keys) - set(projection):
        _prune_expired_video_reference_entry(resolver_history, key)
    for key, projected in projection.items():
        _merge_projected_entry(resolver_history, key, projected)
    projected_keys.clear()
    projected_keys.update(projection)


def build_search_by_video_reference_tool(
    context: object,
    *,
    session_history: object,
    session_key: str,
    resolver_history: dict[str, dict[str, object]],
) -> Callable[..., dict[str, object]]:
    """Bind the MCP route to trusted P3 context and one server-owned history."""
    from .video_reference_session import VideoReferenceSessionHistory

    if not isinstance(session_history, VideoReferenceSessionHistory):
        raise TypeError("VIDEO_REFERENCE_SESSION_HISTORY_REQUIRED")
    if session_key != session_history.session_key:
        raise ValueError("VIDEO_REFERENCE_SESSION_KEY_MISMATCH")

    projected_keys: set[str] = set()
    pending_result: dict[str, object] | None = None

    def refresh_projection() -> None:
        projection = _video_reference_projection(session_history, session_key)
        _sync_video_reference_projection(resolver_history, projection, projected_keys)

    def search_by_video(reference_id: str, top_k: int = 10) -> dict[str, object]:
        nonlocal pending_result
        pending_result = None
        try:
            if type(reference_id) is not str or not reference_id:
                raise ValueError("REFERENCE_IDENTITY_INVALID")
            if type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("INVALID_TOP_K")
            from .video_serving import search_by_video_reference

            result = dict(search_by_video_reference(context, reference_id, top_k))
            if result.get("status") not in {"ERROR", "UNAVAILABLE", "NO_MATCH", "ABSTAIN"}:
                # Commit only after MCP has successfully serialized this exact response.
                pending_result = result
            return result
        except Exception as exc:
            return _error_response(exc)

    def discard_session_history() -> None:
        nonlocal pending_result
        pending_result = None

    def commit_session_history() -> None:
        nonlocal pending_result
        result, pending_result = pending_result, None
        if result is not None:
            session_history.record_search(session_key, "VIDEO_REFERENCE", result)
            refresh_projection()

    # The inspection builder calls this immediately before resolver invocation;
    # the canonical store, rather than a retained parallel copy, is authoritative.
    setattr(search_by_video, "refresh_resolver_projection", refresh_projection)
    setattr(search_by_video, "discard_session_history", discard_session_history)
    setattr(search_by_video, "commit_session_history", commit_session_history)
    return search_by_video


def build_visual_evidence_tool(
    loaded_context: object,
    *,
    session_history: dict[str, dict[str, object]] | None = None,
    refresh_session_history: Callable[[], None] | None = None,
) -> Callable[..., dict[str, object]]:
    """Expose bounded candidate-bound native-PTS visual evidence inspection."""
    import base64
    import hashlib
    import json
    from .visual_rag_contracts import LoadedServerVisualRagContext, VisualEvidenceRequest, VisualRagBudget
    from .visual_rag_evidence import inspect_visual_evidence, parse_candidate_lookup_requests

    if not isinstance(loaded_context, LoadedServerVisualRagContext):
        raise TypeError("LOADED_VISUAL_RAG_CONTEXT_REQUIRED")

    active_history_refresh = [refresh_session_history]

    def inspect_visual_evidence_tool(
        candidates: list[dict[str, object]] | tuple[dict[str, object], ...],
        include_images: bool = False,
        request_source_context_preview: str | None = None,
    ) -> dict[str, object]:
        try:
            if active_history_refresh[0] is not None:
                active_history_refresh[0]()
            parsed = parse_candidate_lookup_requests(candidates)
            bundle, image_bytes = inspect_visual_evidence(
                VisualEvidenceRequest(
                    candidates=parsed,
                    include_images=bool(include_images),
                    request_source_context_preview=request_source_context_preview,
                ),
                index_context=loaded_context.index_context,
                artifact_root=loaded_context.artifact_root,
                binding_manifest=loaded_context.binding_manifests,
                disclosure=loaded_context.disclosure,
                budget=loaded_context.budget,
                session_retrieval_history=session_history,
            )
            images_out: list[dict[str, object]] = []
            img_meta_by_ref: dict[str, dict[str, object]] = {}
            for item in bundle.get("items", ()):
                for art in item.get("visual_artifacts", ()):
                    ref = art.get("image_ref")
                    if isinstance(ref, str):
                        img_meta_by_ref[ref] = art
            for idx, raw in enumerate(image_bytes):
                ref = f"image_content[{idx}]"
                art_meta = img_meta_by_ref.get(ref, {})
                images_out.append(
                    {
                        "image_ref": ref,
                        "artifact_sha256": art_meta.get("artifact_sha256") or hashlib.sha256(raw).hexdigest(),
                        "mime_type": art_meta.get("mime_type", "image/png"),
                        "data_base64": base64.b64encode(raw).decode("ascii"),
                    }
                )
            max_resp = (
                loaded_context.budget.max_serialized_response_bytes
                if loaded_context.budget is not None
                else VisualRagBudget.max_serialized_response_bytes
            )
            meta_bytes = len(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            b64_bytes = sum(len(str(img["data_base64"]).encode("ascii")) for img in images_out)
            if meta_bytes + b64_bytes > max_resp:
                raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
            return {
                "status": "OK",
                "bundle": bundle,
                "images": images_out,
            }
        except Exception as exc:
            return _error_response(exc)

    setattr(
        inspect_visual_evidence_tool,
        "set_video_history_refresh",
        lambda callback: active_history_refresh.__setitem__(0, callback),
    )
    return inspect_visual_evidence_tool


def is_video_reference_context_enabled(context: object | None) -> bool:
    """Check the accepted Task1 capability's shape and internal startup bindings.

    The loader remains the sole registry-authority verifier. This adapter guard
    rejects absent, disabled, incomplete, or internally inconsistent contexts
    before registering a route; P3 retains its serving-time trust checks.
    """
    if context is None:
        return False
    try:
        import re
        from dataclasses import replace
        from pathlib import Path
        from .local_semantic import CheckedSyntheticEG2Runtime
        from .query_modality import QueryModality
        from .reference_admission import (
            ServerReferenceRegistry,
            TrustedServerStartupContext,
            verify_registry_snapshot,
        )
        from .video_serving import VideoReferenceServingContext
        from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

        if type(context) is not VideoReferenceServingContext:
            return False
        startup = context.startup_context
        registry = context.registry
        runtime = context.runtime
        spec = context.video_build_spec
        if (type(startup) is not TrustedServerStartupContext
                or type(registry) is not ServerReferenceRegistry
                or type(runtime) is not CheckedSyntheticEG2Runtime
                or type(spec) is not VideoBuildSpec):
            return False
        if (startup.allow_video_reference is not True
                or startup.operational_domain != "SYNTHETIC_ONLY"
                or startup.video_build_spec != spec
                or not isinstance(context.index_root, Path)
                or not context.expected_admission_receipt_sha256
                or re.fullmatch(r"[0-9a-f]{64}", context.expected_admission_receipt_sha256) is None):
            return False
        def thaw(value: object) -> object:
            if isinstance(value, Mapping):
                return {key: thaw(item) for key, item in value.items()}
            if isinstance(value, (tuple, list)):
                return tuple(thaw(item) for item in value)
            return value

        profile = runtime.profile
        mutable_spec = replace(
            spec,
            space=thaw(spec.space),
            policy=thaw(spec.policy),
            declared_inventory=thaw(spec.declared_inventory),
            expected_coverage=thaw(spec.expected_coverage),
        )
        identity = build_video_identity(runtime.bind_video_build_spec(mutable_spec))
        if (startup.expected_runtime_implementation_id != profile.profile_id
                or startup.expected_profile_fingerprint != profile.profile_fingerprint
                or startup.expected_generation_id != identity.video_generation_id
                or startup.expected_video_revision_id != identity.video_revision_id
                or startup.expected_space_id != identity.video_space_id
                or type(startup.expected_registry_snapshot_sha256) is not str
                or re.fullmatch(r"[0-9a-f]{64}", startup.expected_registry_snapshot_sha256) is None):
            return False
        entries = registry.entries
        if not isinstance(entries, Mapping) or not entries:
            return False
        verify_registry_snapshot(
            registry,
            expected_snapshot_sha256=startup.expected_registry_snapshot_sha256,
        )
        for entry in entries.values():
            if (getattr(entry, "modality", None) is not QueryModality.VIDEO_REFERENCE
                    or getattr(entry, "lifecycle_state", None) != "ACTIVE"
                    or getattr(entry, "synthetic_only", None) is not True
                    or getattr(entry, "authorization_scope", None) != "SYNTHETIC_LOCAL_TEST_CLIENT"):
                return False
        return True
    except Exception:
        return False
