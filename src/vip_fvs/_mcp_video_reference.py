"""Video reference admission, serialized session history and visual inspection."""
from __future__ import annotations

import re
from typing import Callable, Mapping

from ._mcp_errors import _error_response
from ._mcp_retrieval_records import _video_reference_projection
from ._retrieval_history import canonical_identity_matches, compose_resolver_history


def build_search_by_video_reference_tool(
    context: object,
    *,
    session_history: object,
    session_key: str,
    resolver_history: dict[str, dict[str, object]] | None = None,
) -> Callable[..., dict[str, object]]:
    """Bind the MCP route to trusted P3 context and one server-owned history."""
    from .video_reference_session import VideoReferenceSessionHistory

    del resolver_history
    if not isinstance(session_history, VideoReferenceSessionHistory):
        raise TypeError("VIDEO_REFERENCE_SESSION_HISTORY_REQUIRED")
    if session_key != session_history.session_key:
        raise ValueError("VIDEO_REFERENCE_SESSION_KEY_MISMATCH")

    pending_result: dict[str, object] | None = None

    def get_resolver_projection() -> dict[str, dict[str, object]]:
        return _video_reference_projection(session_history, session_key)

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

    # Read-only projection supplier; the text/point resolver_history partition is never mutated.
    setattr(search_by_video, "get_resolver_projection", get_resolver_projection)
    setattr(search_by_video, "discard_session_history", discard_session_history)
    setattr(search_by_video, "commit_session_history", commit_session_history)
    return search_by_video


class _VisualHistoryState:
    """Read-time composed history state for one visual evidence tool instance."""

    def __init__(
        self,
        session_history: Mapping[str, Mapping[str, object]] | None,
        refresh_callback: Callable[[], None] | None,
        projection_supplier: Callable[[], Mapping[str, Mapping[str, object]]] | None,
    ) -> None:
        self._session_history = session_history
        self._refresh_callback = refresh_callback
        self._projection_supplier = projection_supplier
        self._ambiguous_keys: set[str] = set()

    def set_refresh(self, callback: Callable[[], None] | None) -> None:
        self._refresh_callback = callback
        if callback is None:
            self._projection_supplier = None

    def set_projection(
        self,
        supplier: Callable[[], Mapping[str, Mapping[str, object]]] | None,
    ) -> None:
        self._projection_supplier = supplier

    def clear_cache(self) -> None:
        self._ambiguous_keys.clear()

    def observe_commit(self, key: str, video_record: Mapping[str, object]) -> None:
        if self._projection_supplier is None or self._session_history is None:
            return
        text_record = self._session_history.get(key)
        if text_record is not None and not canonical_identity_matches(text_record, video_record):
            self._ambiguous_keys.add(key)

    def compose(self) -> Mapping[str, Mapping[str, object]] | None:
        if self._refresh_callback is not None:
            self._refresh_callback()
        if self._projection_supplier is None and not self._ambiguous_keys:
            return self._session_history
        video_projection = self._projection_supplier() if self._projection_supplier is not None else None
        return compose_resolver_history(self._session_history, video_projection, self._ambiguous_keys)


def build_visual_evidence_tool(
    loaded_context: object,
    *,
    session_history: dict[str, dict[str, object]] | None = None,
    refresh_session_history: Callable[[], None] | None = None,
    video_projection_supplier: Callable[[], Mapping[str, Mapping[str, object]]] | None = None,
) -> Callable[..., dict[str, object]]:
    """Expose bounded candidate-bound native-PTS visual evidence inspection."""
    import base64
    import hashlib
    import json
    from .visual_rag_contracts import LoadedServerVisualRagContext, VisualEvidenceRequest, VisualRagBudget
    from .visual_rag_evidence import inspect_visual_evidence, parse_candidate_lookup_requests

    if not isinstance(loaded_context, LoadedServerVisualRagContext):
        raise TypeError("LOADED_VISUAL_RAG_CONTEXT_REQUIRED")

    history_state = _VisualHistoryState(
        session_history, refresh_session_history, video_projection_supplier,
    )

    def inspect_visual_evidence_tool(
        candidates: list[dict[str, object]] | tuple[dict[str, object], ...],
        include_images: bool = False,
        request_source_context_preview: str | None = None,
    ) -> dict[str, object]:
        try:
            composed_history = history_state.compose()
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
                session_retrieval_history=composed_history,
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

    setattr(inspect_visual_evidence_tool, "set_video_history_refresh", history_state.set_refresh)
    setattr(inspect_visual_evidence_tool, "set_video_history_projection", history_state.set_projection)
    setattr(inspect_visual_evidence_tool, "clear_session_cache", history_state.clear_cache)
    setattr(inspect_visual_evidence_tool, "observe_history_commit", history_state.observe_commit)
    setattr(inspect_visual_evidence_tool, "get_composed_resolver_history", history_state.compose)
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
