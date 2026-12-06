"""Shared read-only WP-NT-3 Grounded Visual RAG evidence resolver (NT3-P2)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import hashlib
import io
import json
from pathlib import Path
from typing import Any

from PIL import Image

from .preview_catalog import preview_configuration
from .visual_rag_contracts import (
    BudgetAccountant,
    DisclosureScope,
    NativePtsFrameBinding,
    NativePtsFrameBindingManifest,
    PointCandidateIdentity,
    ResolvedCandidate,
    ServerDisclosureContext,
    TrustedIndexContext,
    VideoWindowCandidateIdentity,
    VisualEvidenceRequest,
    VisualRagBudget,
    read_regular_file_bounded_nofollow,
    verify_temporal_attribution,
)


def _resolve_authoritative_point(
    cand: PointCandidateIdentity,
    index_context: TrustedIndexContext,
) -> ResolvedCandidate:
    from .point_metadata_snapshot import (
        SYNTHETIC_QUALIFICATION_V1,
        stable_point_key,
        verify_canonical_point_evidence,
        verify_point_metadata_snapshot,
    )

    spec = index_context.point_generation_spec
    manifest = index_context.point_manifest
    snapshot = index_context.point_metadata_snapshot
    if (
        index_context.point_index_root is None
        or spec is None
        or manifest is None
        or snapshot is None
        or not index_context.expected_point_snapshot_sha256
        or getattr(spec, "generation_id", None) != cand.generation_id
        or getattr(spec, "space_id", None) != cand.semantic_space_id
    ):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    if cand.coordinate_domain != index_context.trusted_coordinate_domain:
        raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")

    verified_snap = verify_point_metadata_snapshot(
        snapshot,
        expected_snapshot_sha256=index_context.expected_point_snapshot_sha256,
        expected_scope=snapshot.scope,
        expected_manifest_digest=manifest.manifest_digest,
        expected_attestation_sha256=index_context.expected_attestation_sha256,
        expected_synthetic_qualification=(
            index_context.expected_synthetic_qualification or SYNTHETIC_QUALIFICATION_V1
        ),
    )

    matched_rec = None
    matched_identity = None
    for rec in verified_snap.records:
        pt_id = rec.to_point_identity(verified_snap.scope)
        if stable_point_key(pt_id) == cand.point_key:
            matched_rec = rec
            matched_identity = pt_id
            break
    if matched_rec is None or matched_identity is None:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    if (
        matched_rec.source_revision_id != cand.source_revision_id
        or matched_rec.occurrence_id != cand.occurrence_id
        or matched_rec.source_digest != cand.source_sha256
        or matched_rec.selected_stream_index != cand.selected_stream_index
        or matched_rec.source_sample_pts != cand.source_sample_pts
        or matched_rec.source_timebase_num != cand.timebase.num
        or matched_rec.source_timebase_den != cand.timebase.den
    ):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")

    verify_canonical_point_evidence(
        Path(index_context.point_index_root),
        cand.generation_id,
        manifest,
        expected_revision_id=cand.source_revision_id,
        identities=[matched_identity],
        spec=spec,
        expected_attestation_sha256=index_context.expected_attestation_sha256,
        source_digests=[matched_rec.source_digest],
        source_manifest_paths=index_context.point_source_manifest_paths,
        allowed_inventory_root=index_context.allowed_inventory_root,
    )

    return ResolvedCandidate(
        identity=cand,
        authoritative_source_revision_id=matched_rec.source_revision_id,
        authoritative_occurrence_id=matched_rec.occurrence_id,
        trusted_coordinate_domain=index_context.trusted_coordinate_domain,
    )


def _resolve_authoritative_video_window(
    cand: VideoWindowCandidateIdentity,
    index_context: TrustedIndexContext,
) -> ResolvedCandidate:
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation,
        read_admitted_video_revision,
        video_revision_paths,
    )

    if (
        index_context.video_index_root is None
        or index_context.video_generation_id != cand.generation_id
        or index_context.video_revision_id != cand.revision_id
        or not index_context.video_admission_receipt_sha256
    ):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    if cand.coordinate_domain != index_context.trusted_coordinate_domain:
        raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")

    paths = video_revision_paths(Path(index_context.video_index_root), cand.generation_id, cand.revision_id)
    trust = AdmissionTrustExpectation(
        cand.generation_id,
        cand.revision_id,
        index_context.video_admission_receipt_sha256,
        expected_qualification_mode=index_context.video_expected_mode,
    )
    snapshot = read_admitted_video_revision(paths, trust)
    if (
        snapshot.generation_id != cand.generation_id
        or snapshot.revision_id != cand.revision_id
        or snapshot.video_space_id != cand.video_space_id
        or snapshot.runtime_identity != cand.profile_fingerprint
    ):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")

    matched_win = None
    for w in snapshot.records:
        if w.metadata.get("window_fingerprint") == cand.window_fingerprint:
            matched_win = w
            break
    if matched_win is None:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    meta = matched_win.metadata
    if (
        meta.get("source_sha256") != cand.source_sha256
        or meta.get("stream_index") != cand.selected_stream_index
        or meta.get("start_pts") != cand.start_pts
        or meta.get("end_pts_exclusive") != cand.end_pts_exclusive
        or meta.get("timebase_num") != cand.timebase.num
        or meta.get("timebase_den") != cand.timebase.den
    ):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")

    auth_source_rev: str | None = None
    for occ in matched_win.occurrence_bindings:
        if occ.occurrence_id == cand.occurrence_id:
            auth_source_rev = str(occ.source_revision_id or "")
            break
    if not auth_source_rev:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")

    return ResolvedCandidate(
        identity=cand,
        authoritative_source_revision_id=auth_source_rev,
        authoritative_occurrence_id=cand.occurrence_id,
        trusted_coordinate_domain=index_context.trusted_coordinate_domain,
    )


def _resolve_candidate(
    cand: PointCandidateIdentity | VideoWindowCandidateIdentity,
    index_context: TrustedIndexContext,
) -> ResolvedCandidate:
    if isinstance(cand, PointCandidateIdentity):
        return _resolve_authoritative_point(cand, index_context)
    if isinstance(cand, VideoWindowCandidateIdentity):
        return _resolve_authoritative_video_window(cand, index_context)
    raise TypeError("CANDIDATE_IDENTITY_UNVERIFIED")


def _select_matching_bindings(
    resolved: ResolvedCandidate,
    manifests: Sequence[NativePtsFrameBindingManifest],
) -> list[NativePtsFrameBinding]:
    matched: list[NativePtsFrameBinding] = []
    for manifest in manifests:
        if manifest.generation_id != resolved.identity.generation_id:
            continue
        for binding in manifest.bindings:
            try:
                verify_temporal_attribution(
                    resolved.identity,
                    binding,
                    expected_source_revision_id=resolved.authoritative_source_revision_id,
                )
            except ValueError:
                continue
            matched.append(binding)
    return matched


def _verify_image_bytes(
    raw_bytes: bytes,
    *,
    expected_mime: str,
    expected_width: int,
    expected_height: int,
) -> None:
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img_v:
            img_v.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if getattr(img, "n_frames", 1) != 1 or getattr(img, "is_animated", False):
                raise ValueError("VISUAL_EVIDENCE_MULTIFRAME_REFUSED")
            actual_mime = Image.MIME.get(img.format or "")
            actual_w, actual_h = img.size
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("VISUAL_EVIDENCE_IMAGE_MISMATCH") from exc
    if actual_mime != expected_mime or actual_w != expected_width or actual_h != expected_height:
        raise ValueError("VISUAL_EVIDENCE_IMAGE_MISMATCH")


def _retrieval_evidence_block(
    resolved: ResolvedCandidate,
    session_history: Mapping[str, Mapping[str, Any]] | None,
) -> tuple[dict[str, Any], bool]:
    """Build retrieval provenance strictly from trusted session history matching full identity (R63-05)."""
    cand = resolved.identity
    key = cand.point_key if isinstance(cand, PointCandidateIdentity) else cand.window_fingerprint
    hist = session_history.get(key) if session_history is not None else None
    if hist is not None:
        if isinstance(cand, PointCandidateIdentity):
            matches_full = (
                hist.get("generation_id") == cand.generation_id
                and hist.get("semantic_space_id") == cand.semantic_space_id
                and hist.get("point_key") == cand.point_key
                and hist.get("source_revision_id") == resolved.authoritative_source_revision_id
                and hist.get("occurrence_id") == resolved.authoritative_occurrence_id
                and hist.get("selected_stream_index") == cand.selected_stream_index
                and hist.get("source_sample_pts") == cand.source_sample_pts
                and hist.get("timebase_num") == cand.timebase.num
                and hist.get("timebase_den") == cand.timebase.den
            )
        else:
            matches_full = (
                hist.get("generation_id") == cand.generation_id
                and hist.get("index_revision_id") == cand.revision_id
                and hist.get("video_space_id") == cand.video_space_id
                and hist.get("profile_fingerprint") == cand.profile_fingerprint
                and hist.get("window_fingerprint") == cand.window_fingerprint
                and hist.get("source_revision_id") == resolved.authoritative_source_revision_id
                and hist.get("occurrence_id") == resolved.authoritative_occurrence_id
            )
        if matches_full:
            return (
                {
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
                },
                True,
            )
    return (
        {
            "evidence_class": None,
            "retrieval_history_status": "NOT_OBSERVED",
            "original_query": None,
            "rank": None,
            "rrf_score": None,
            "dense_score": None,
            "channel_ranks": (),
            "exact_term_matches": (),
            "exact_term_provenance": (),
            "binding_eligible": False,
        },
        False,
    )


def _source_attribution_block(resolved: ResolvedCandidate) -> dict[str, Any]:
    cand = resolved.identity
    if isinstance(cand, PointCandidateIdentity):
        return {
            "generation_id": cand.generation_id,
            "source_revision_id": resolved.authoritative_source_revision_id,
            "source_sha256": cand.source_sha256,
            "occurrence_id": resolved.authoritative_occurrence_id,
            "selected_stream_index": cand.selected_stream_index,
            "coordinate_domain": resolved.trusted_coordinate_domain,
            "sample_pts": cand.source_sample_pts,
            "timebase_num": cand.timebase.num,
            "timebase_den": cand.timebase.den,
        }
    return {
        "generation_id": cand.generation_id,
        "index_revision_id": cand.revision_id,
        "source_revision_id": resolved.authoritative_source_revision_id,
        "source_sha256": cand.source_sha256,
        "occurrence_id": resolved.authoritative_occurrence_id,
        "selected_stream_index": cand.selected_stream_index,
        "coordinate_domain": resolved.trusted_coordinate_domain,
        "start_pts": cand.start_pts,
        "end_pts_exclusive": cand.end_pts_exclusive,
        "timebase_num": cand.timebase.num,
        "timebase_den": cand.timebase.den,
    }


def inspect_visual_evidence(
    request: VisualEvidenceRequest,
    *,
    index_context: TrustedIndexContext,
    artifact_root: Path | None,
    binding_manifest: NativePtsFrameBindingManifest | Sequence[NativePtsFrameBindingManifest] | None,
    disclosure: ServerDisclosureContext,
    preview_cache_root: Path | None = None,
    session_retrieval_history: Mapping[str, Mapping[str, Any]] | None = None,
    budget: VisualRagBudget | None = None,
) -> tuple[dict[str, Any], tuple[bytes, ...]]:
    """Resolve authoritatively verified, disclosure-gated visual evidence (NT3-P2)."""
    disclosure.require_metadata_allowed()

    active_budget = budget or VisualRagBudget()
    accountant = BudgetAccountant(active_budget)
    accountant.reserve_candidates(len(request.candidates))

    if request.request_source_context_preview is not None:
        cfg = preview_configuration(request.request_source_context_preview, 0)  # type: ignore[arg-type]
        accountant.reserve_frames(candidate_frames=int(cfg["sample_count"]))

    if binding_manifest is None:
        manifests: tuple[NativePtsFrameBindingManifest, ...] = ()
    elif isinstance(binding_manifest, NativePtsFrameBindingManifest):
        manifests = (binding_manifest,)
    else:
        manifests = tuple(binding_manifest)

    resolved_candidates = [_resolve_candidate(c, index_context) for c in request.candidates]

    if disclosure.scope == DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT:
        for resolved in resolved_candidates:
            disclosure.require_synthetic_image_disclosure(
                generation_id=resolved.identity.generation_id,
                coordinate_domain=resolved.trusted_coordinate_domain,
                artifact_root=artifact_root,
            )

    items: list[dict[str, Any]] = []
    image_bytes_out: list[bytes] = []

    for resolved in resolved_candidates:
        cand = resolved.identity
        cand_id = cand.point_key if isinstance(cand, PointCandidateIdentity) else cand.window_fingerprint
        cand_type = "POINT" if isinstance(cand, PointCandidateIdentity) else "VIDEO_WINDOW"
        matched_bindings = _select_matching_bindings(resolved, manifests)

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

                raw_bytes, measured_size = read_regular_file_bounded_nofollow(
                    Path(artifact_root) / binding.relative_path,
                    allowed_root=Path(artifact_root),
                    max_bytes=accountant.remaining_raw_allowance(),
                    pre_read_validator=accountant.check_pre_read_bytes,
                )
                actual_sha = hashlib.sha256(raw_bytes).hexdigest()
                if actual_sha != binding.artifact_sha256:
                    raise ValueError("VISUAL_EVIDENCE_DIGEST_MISMATCH")
                _verify_image_bytes(
                    raw_bytes,
                    expected_mime=binding.mime_type,
                    expected_width=binding.width,
                    expected_height=binding.height,
                )
                accountant.reserve_artifact_bytes(measured_size)
                accountant.verified_frames += 1
                accountant.delivered_frames += 1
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

        retrieval_ev, can_claim_match = _retrieval_evidence_block(resolved, session_retrieval_history)
        items.append(
            {
                "candidate_id": cand_id,
                "candidate_type": cand_type,
                "candidate_existence": {
                    "evidence_class": "MEASURED",
                    "index_admitted": True,
                    "generation_id": cand.generation_id,
                },
                "source_attribution": _source_attribution_block(resolved),
                "retrieval_evidence": retrieval_ev,
                "visual_artifacts": visual_artifacts,
                "grounding_constraints": {
                    "can_claim_retrieval_match": can_claim_match,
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

    metadata_payload: dict[str, Any] = {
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
            "declared_frames": accountant.declared_frames,
            "verified_frames": accountant.verified_frames,
            "delivered_frames": accountant.delivered_frames,
            "observed_raw_bytes": accountant.observed_raw_bytes,
            "observed_base64_bytes": accountant.observed_base64_bytes,
            "observed_metadata_bytes": 0,
        },
        "items": items,
    }
    for _ in range(3):
        meta_len = len(json.dumps(metadata_payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        if metadata_payload["budget"]["observed_metadata_bytes"] == meta_len:
            break
        metadata_payload["budget"]["observed_metadata_bytes"] = meta_len
    meta_len = len(json.dumps(metadata_payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    if meta_len > active_budget.max_metadata_bytes:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    if meta_len + accountant.observed_base64_bytes > active_budget.max_serialized_response_bytes:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return metadata_payload, tuple(image_bytes_out)
