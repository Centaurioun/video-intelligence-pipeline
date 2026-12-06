"""Shared read-only WP-NT-3 Grounded Visual RAG evidence resolver (NT3-P2)."""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
from pathlib import Path
from typing import Any

from .preview_catalog import preview_configuration
from .visual_rag_contracts import (
    BudgetAccountant,
    NativePtsFrameBinding,
    NativePtsFrameBindingManifest,
    PointCandidateIdentity,
    ServerDisclosureContext,
    VideoWindowCandidateIdentity,
    VisualEvidenceRequest,
    VisualRagBudget,
    base64_encoded_size,
    read_regular_file_bounded_nofollow,
    verify_temporal_attribution,
)


def _select_matching_bindings(
    candidate: PointCandidateIdentity | VideoWindowCandidateIdentity,
    manifest: NativePtsFrameBindingManifest | None,
) -> list[NativePtsFrameBinding]:
    if manifest is None:
        return []
    matched: list[NativePtsFrameBinding] = []
    for binding in manifest.bindings:
        try:
            verify_temporal_attribution(candidate, binding)
        except ValueError:
            continue
        matched.append(binding)
    return matched


def _retrieval_evidence_block(
    candidate: PointCandidateIdentity | VideoWindowCandidateIdentity,
    session_history: Mapping[str, Mapping[str, Any]] | None,
) -> dict[str, Any]:
    """Build retrieval provenance from trusted session history only (C61-03)."""
    key = candidate.point_key if isinstance(candidate, PointCandidateIdentity) else candidate.window_fingerprint
    hist = session_history.get(key) if session_history is not None else None
    if hist is not None:
        return {
            "evidence_class": "MATCHED",
            "retrieval_history_status": "AVAILABLE",
            "original_query": hist.get("original_query"),
            "rank": hist.get("rank"),
            "rrf_score": hist.get("rrf_score"),
            "dense_score": hist.get("dense_score"),
            "channel_ranks": hist.get("channel_ranks", ()),
            "exact_term_matches": hist.get("exact_term_matches", ()),
            "exact_term_provenance": hist.get("exact_term_provenance", ()),
            "binding_eligible": False,
        }
    return {
        "evidence_class": "MATCHED",
        "retrieval_history_status": "NOT_OBSERVED",
        "original_query": None,
        "rank": None,
        "rrf_score": None,
        "dense_score": None,
        "channel_ranks": (),
        "exact_term_matches": (),
        "exact_term_provenance": (),
        "binding_eligible": False,
    }


def _source_attribution_block(
    candidate: PointCandidateIdentity | VideoWindowCandidateIdentity,
) -> dict[str, Any]:
    if isinstance(candidate, PointCandidateIdentity):
        return {
            "source_revision_id": candidate.source_revision_id,
            "source_sha256": candidate.source_sha256,
            "occurrence_id": candidate.occurrence_id,
            "selected_stream_index": candidate.selected_stream_index,
            "coordinate_domain": candidate.coordinate_domain,
            "sample_pts": candidate.source_sample_pts,
            "timebase_num": candidate.timebase.num,
            "timebase_den": candidate.timebase.den,
        }
    return {
        "source_revision_id": candidate.revision_id,
        "source_sha256": candidate.source_sha256,
        "occurrence_id": candidate.occurrence_id,
        "selected_stream_index": candidate.selected_stream_index,
        "coordinate_domain": candidate.coordinate_domain,
        "start_pts": candidate.start_pts,
        "end_pts_exclusive": candidate.end_pts_exclusive,
        "timebase_num": candidate.timebase.num,
        "timebase_den": candidate.timebase.den,
    }


def inspect_visual_evidence(
    request: VisualEvidenceRequest,
    *,
    artifact_root: Path | None,
    binding_manifest: NativePtsFrameBindingManifest | None,
    disclosure: ServerDisclosureContext,
    preview_cache_root: Path | None = None,
    session_retrieval_history: Mapping[str, Mapping[str, Any]] | None = None,
    budget: VisualRagBudget | None = None,
) -> tuple[dict[str, Any], tuple[bytes, ...]]:
    """Resolve bounded, disclosure-gated visual evidence for verified candidates (NT3-P2)."""
    disclosure.require_metadata_allowed()

    active_budget = budget or VisualRagBudget()
    accountant = BudgetAccountant(active_budget)
    accountant.reserve_candidates(len(request.candidates))

    if request.request_source_context_preview is not None:
        # C61-05: 6-tile CONTACT_SHEET / FILMSTRIP is refused under the 4-frame ceiling
        cfg = preview_configuration(request.request_source_context_preview, 0)  # type: ignore[arg-type]
        accountant.reserve_frames(candidate_frames=int(cfg["sample_count"]))

    items: list[dict[str, Any]] = []
    image_bytes_out: list[bytes] = []

    for cand in request.candidates:
        cand_id = cand.point_key if isinstance(cand, PointCandidateIdentity) else cand.window_fingerprint
        cand_type = "POINT" if isinstance(cand, PointCandidateIdentity) else "VIDEO_WINDOW"
        matched_bindings = _select_matching_bindings(cand, binding_manifest)

        visual_artifacts: list[dict[str, Any]] = []
        abstention_reasons: list[str] = []

        if not matched_bindings:
            abstention_reasons.append("CANDIDATE_NATIVE_FRAME_UNBOUND")
            visual_artifacts.append(
                {
                    "artifact_id": None,
                    "evidence_scope": "CANDIDATE_BOUND_NATIVE_PTS",
                    "availability": "UNAVAILABLE",
                    "evidence_class": None,
                    "observation_status": "NOT_OBSERVED",
                    "timing_basis": "SOURCE_NATIVE_PTS",
                    "frame_count": 0,
                    "abstention_reasons": ["CANDIDATE_NATIVE_FRAME_UNBOUND"],
                }
            )
        else:
            accountant.reserve_frames(candidate_frames=len(matched_bindings))
            for binding in matched_bindings:
                if not disclosure.allows_image_bytes or not request.include_images:
                    if not disclosure.allows_image_bytes:
                        abstention_reasons.append("DISCLOSURE_NOT_AUTHORIZED")
                    visual_artifacts.append(
                        {
                            "artifact_id": binding.binding_id,
                            "evidence_scope": "CANDIDATE_BOUND_NATIVE_PTS",
                            "availability": "REDACTED" if not disclosure.allows_image_bytes else "METADATA_ONLY",
                            "evidence_class": None,
                            "observation_status": "NOT_OBSERVED",
                            "timing_basis": "SOURCE_NATIVE_PTS",
                            "frame_count": 1,
                            "sample_pts": binding.sample_pts,
                            "timebase_num": binding.timebase.num,
                            "timebase_den": binding.timebase.den,
                            "configuration_digest": binding.configuration_digest,
                            "expected_artifact_sha256": binding.artifact_sha256,
                            "mime_type": binding.mime_type,
                            "width": binding.width,
                            "height": binding.height,
                        }
                    )
                    continue

                if artifact_root is None:
                    raise ValueError("VISUAL_EVIDENCE_ARTIFACT_ROOT_REQUIRED")

                remaining_raw = active_budget.max_total_raw_bytes - accountant.observed_raw_bytes
                raw_bytes, measured_size = read_regular_file_bounded_nofollow(
                    Path(artifact_root) / binding.relative_path,
                    allowed_root=Path(artifact_root),
                    max_bytes=remaining_raw,
                )
                actual_sha = hashlib.sha256(raw_bytes).hexdigest()
                if actual_sha != binding.artifact_sha256:
                    raise ValueError("VISUAL_EVIDENCE_DIGEST_MISMATCH")
                accountant.reserve_artifact_bytes(measured_size)
                img_idx = len(image_bytes_out)
                image_bytes_out.append(raw_bytes)
                visual_artifacts.append(
                    {
                        "artifact_id": binding.binding_id,
                        "evidence_scope": "CANDIDATE_BOUND_NATIVE_PTS",
                        "availability": "AVAILABLE",
                        "evidence_class": "MEASURED",
                        "observation_status": "NOT_OBSERVED",
                        "timing_basis": "SOURCE_NATIVE_PTS",
                        "frame_count": 1,
                        "sample_pts": binding.sample_pts,
                        "timebase_num": binding.timebase.num,
                        "timebase_den": binding.timebase.den,
                        "configuration_digest": binding.configuration_digest,
                        "artifact_sha256": actual_sha,
                        "mime_type": binding.mime_type,
                        "width": binding.width,
                        "height": binding.height,
                        "byte_size": measured_size,
                        "image_ref": f"image_content[{img_idx}]",
                    }
                )

        items.append(
            {
                "candidate_id": cand_id,
                "candidate_type": cand_type,
                "source_attribution": _source_attribution_block(cand),
                "retrieval_evidence": _retrieval_evidence_block(cand, session_retrieval_history),
                "visual_artifacts": visual_artifacts,
                "grounding_constraints": {
                    "can_claim_retrieval_match": True,
                    "can_claim_visual_content_without_inspection": False,
                    "can_claim_interval_continuity": False,
                    "can_claim_audio_event": False,
                    "can_claim_exact_edit_boundary": False,
                    "audio_evidence_status": "NOT_OBSERVED",
                    "visual_inspection_status": "NOT_OBSERVED",
                    "abstention_reasons": sorted(set(abstention_reasons)),
                },
            }
        )

    metadata_payload = {
        "schema_id": "vip07.visual-rag-evidence-bundle.v1",
        "status": "OK",
        "budget": {
            "max_candidates": active_budget.max_candidates,
            "max_frames_per_candidate": active_budget.max_frames_per_candidate,
            "max_total_frames": active_budget.max_total_frames,
            "max_total_raw_bytes": active_budget.max_total_raw_bytes,
            "max_total_base64_bytes": active_budget.max_total_base64_bytes,
            "max_metadata_bytes": active_budget.max_metadata_bytes,
            "max_serialized_response_bytes": active_budget.max_serialized_response_bytes,
            "observed_candidates": accountant.observed_candidates,
            "observed_frames": accountant.observed_frames,
            "observed_raw_bytes": accountant.observed_raw_bytes,
            "observed_base64_bytes": accountant.observed_base64_bytes,
            "observed_metadata_bytes": 0,
        },
        "items": items,
    }
    meta_len = len(json.dumps(metadata_payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    if meta_len > active_budget.max_metadata_bytes:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    metadata_payload["budget"]["observed_metadata_bytes"] = meta_len
    total_serialized = meta_len + accountant.observed_base64_bytes
    if total_serialized > active_budget.max_serialized_response_bytes:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return metadata_payload, tuple(image_bytes_out)
