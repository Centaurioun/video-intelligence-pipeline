"""Image-reference lookup and session attribution."""
from __future__ import annotations

from typing import Callable

from ._mcp_retrieval_records import _store_session_retrieval_history


def build_search_by_image_tool(
    context: object,
    *,
    session_history: dict[str, dict[str, object]] | None = None,
) -> Callable[..., dict[str, object]]:
    """Bind an operator-owned IMAGE_REFERENCE capability to the accepted P2 operation."""
    from .query_modality import (
        QueryEnvelope,
        QueryModality,
        ReferenceCapabilityGate,
        ReferenceQuery,
    )
    from .reference_admission import project_public_reference_error
    from .lexical_sidecar import PointIdentity, stable_point_key

    if session_history is None:
        session_history = getattr(context, "session_history", None)

    pending_records: list[tuple[str, dict[str, object]]] = []

    def search_by_image(reference_id: str, top_k: int = 10) -> dict[str, object]:
        nonlocal pending_records
        pending_records = []
        if type(reference_id) is not str or not reference_id:
            raise ValueError("REFERENCE_IDENTITY_INVALID")
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise ValueError("INVALID_TOP_K")
        if getattr(context, "enabled", False) is not True:
            raise PermissionError("IMAGE_REFERENCE_DISABLED")

        registry = getattr(context, "registry", None)
        startup = getattr(context, "startup_context", None)
        entry = getattr(registry, "entries", {}).get(reference_id)
        if entry is None:
            raise PermissionError("REFERENCE_UNKNOWN_OR_EXPIRED")
        if entry.modality is not QueryModality.IMAGE_REFERENCE:
            raise PermissionError("REFERENCE_MODALITY_MISMATCH")

        gate = ReferenceCapabilityGate(
            allow_image_reference=bool(getattr(startup, "allow_image_reference", False)),
            allow_video_reference=False,
            runtime_identity=getattr(startup, "expected_profile_fingerprint", ""),
        )
        reference = ReferenceQuery(
            reference_id=entry.reference_id,
            provenance_ref=entry.provenance_ref,
            source_revision_ref=entry.source_revision_id,
        )
        request = QueryEnvelope.activate_reference(
            QueryModality.IMAGE_REFERENCE, reference, gate=gate,
        )
        try:
            result = context.engine.query_image_reference(
                context.index_root,
                context.generation_spec,
                request,
                registry=registry,
                startup_context=startup,
                runtime=context.runtime,
                expected_attestation_sha256=context.expected_attestation_sha256,
                metadata_snapshot=context.metadata_snapshot,
                expected_metadata_snapshot_sha256=context.expected_metadata_snapshot_sha256,
                expected_metadata_scope=context.expected_metadata_scope,
                expected_manifest_digest=context.expected_manifest_digest,
                top_k=top_k,
            )
        except Exception as exc:
            public = project_public_reference_error(exc)
            raise ValueError(public["error_code"]) from None

        hits: list[dict[str, object]] = []
        staged_records: list[tuple[str, dict[str, object]]] = []
        for item in result.candidates:
            identity = None
            point_key = None
            if (item.occurrence_identity_state == "VERIFIED"
                    and item.stream_attribution_state == "VERIFIED"
                    and item.source_revision_id and item.occurrence_id
                    and item.stream_index is not None and item.provenance_ref):
                point_identity = PointIdentity(
                    generation_id=result.target_generation_id,
                    source_revision_id=item.source_revision_id,
                    representation="POINT",
                    semantic_space_id=result.semantic_space_id,
                    runtime_identity=context.expected_metadata_scope.runtime_identity,
                    occurrence_id=item.occurrence_id,
                    source_sample_pts=item.source_sample_pts,
                    source_timebase_num=item.source_timebase_num,
                    source_timebase_den=item.source_timebase_den,
                    selected_stream_index=item.stream_index,
                    occurrence_identity_state=item.occurrence_identity_state,
                    stream_attribution_state=item.stream_attribution_state,
                )
                point_key = stable_point_key(point_identity)
                identity = {
                    "candidate_type": "POINT",
                    "generation_id": result.target_generation_id,
                    "semantic_space_id": result.semantic_space_id,
                    "point_key": point_key,
                    "source_revision_id": item.source_revision_id,
                    "source_sha256": item.candidate_source_sha256,
                    "occurrence_id": item.occurrence_id,
                    "selected_stream_index": item.stream_index,
                    "source_sample_pts": item.source_sample_pts,
                    "timebase_num": item.source_timebase_num,
                    "timebase_den": item.source_timebase_den,
                    "coordinate_domain": "SYNTHETIC_PTS",
                }
                if session_history is not None:
                    staged_records.append((point_key, {
                        "query_modality": "IMAGE_REFERENCE",
                        "reference_id": result.reference_id,
                        "query_media_sha256": result.reference_media_sha256,
                        "reference_source_revision_id": result.reference_source_revision_id,
                        "reference_provenance_ref": result.reference_provenance_ref,
                        "generation_id": result.target_generation_id,
                        "semantic_space_id": result.semantic_space_id,
                        "point_key": point_key,
                        "source_revision_id": item.source_revision_id,
                        "occurrence_id": item.occurrence_id,
                        "candidate_source_sha256": item.candidate_source_sha256,
                        "selected_stream_index": item.stream_index,
                        "source_sample_pts": item.source_sample_pts,
                        "source_timebase_num": item.source_timebase_num,
                        "source_timebase_den": item.source_timebase_den,
                        # The shared visual-evidence matcher consumes the
                        # unprefixed rational timebase names used by POINT
                        # retrieval history. Preserve source-prefixed fields
                        # above for explicit image-query provenance.
                        "timebase_num": item.source_timebase_num,
                        "timebase_den": item.source_timebase_den,
                        "rank": item.rank,
                        "rrf_score": None,
                        "dense_score": float(item.similarity_score),
                        "original_query": None,
                    }))
            hits.append({
                "rank": item.rank,
                "row_id": item.row_id,
                "dense_score": float(item.similarity_score),
                "candidate_source_sha256": item.candidate_source_sha256,
                "source_revision_id": item.source_revision_id,
                "occurrence_id": item.occurrence_id,
                "occurrence_identity_state": item.occurrence_identity_state,
                "stream_index": item.stream_index,
                "stream_attribution_state": item.stream_attribution_state,
                "source_sample_pts": item.source_sample_pts,
                "source_timebase": {
                    "num": item.source_timebase_num,
                    "den": item.source_timebase_den,
                },
                "provenance_ref": item.provenance_ref,
                "candidate_identity": identity,
            })
        pending_records = staged_records
        return {
            "status": "OK" if hits else "NO_MATCH",
            "operation": "search-by-image",
            "query_modality": "IMAGE_REFERENCE",
            "reference": {
                "reference_id": result.reference_id,
                "media_sha256": result.reference_media_sha256,
                "source_revision_id": result.reference_source_revision_id,
                "provenance_ref": result.reference_provenance_ref,
            },
            "target": {
                "representation": result.target_representation,
                "generation_id": result.target_generation_id,
                "semantic_space_id": result.semantic_space_id,
                "generation_attestation_sha256": result.generation_attestation_sha256,
                "metadata_snapshot_sha256": result.metadata_snapshot_sha256,
            },
            "hits": hits,
        }

    def discard_session_history() -> None:
        nonlocal pending_records
        pending_records = []

    def commit_session_history() -> None:
        nonlocal pending_records
        records, pending_records = pending_records, []
        if session_history is None:
            return
        for point_key, record in records:
            _store_session_retrieval_history(session_history, point_key, record)

    setattr(search_by_image, "discard_session_history", discard_session_history)
    setattr(search_by_image, "commit_session_history", commit_session_history)
    return search_by_image
