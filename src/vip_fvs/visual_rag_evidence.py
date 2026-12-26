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
    LoadedServerVisualRagContext,
    NativePtsFrameBinding,
    NativePtsFrameBindingManifest,
    PointCandidateIdentity,
    RationalTimebase,
    ResolvedCandidate,
    ServerDisclosureContext,
    TrustedIndexContext,
    VideoWindowCandidateIdentity,
    VisualEvidenceRequest,
    VisualRagBudget,
    load_trusted_native_frame_binding_manifest,
    read_regular_file_bounded_nofollow,
    verify_temporal_attribution,
)


def _resolve_authoritative_point(
    cand: PointCandidateIdentity,
    index_context: TrustedIndexContext,
) -> ResolvedCandidate:
    from .lexical_sidecar import LexicalScope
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

    manifest_revs = {e.revision_id for e in manifest.entries}
    if not manifest_revs or cand.source_revision_id not in manifest_revs:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    expected_runtime_identity = (
        index_context.point_runtime_identity
        or getattr(spec, "runtime_identity", None)
    )
    if not expected_runtime_identity:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    expected_scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=cand.source_revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=expected_runtime_identity,
    )

    verified_snap = verify_point_metadata_snapshot(
        snapshot,
        expected_snapshot_sha256=index_context.expected_point_snapshot_sha256,
        expected_scope=expected_scope,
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
        authoritative_runtime_identity=verified_snap.scope.runtime_identity,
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
        authoritative_runtime_identity=snapshot.runtime_identity,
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
) -> list[tuple[NativePtsFrameBinding, str]]:
    matched: list[tuple[NativePtsFrameBinding, str]] = []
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
            matched.append((binding, manifest.manifest_sha256))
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


def _session_history_keys(resolved: ResolvedCandidate) -> tuple[str | tuple[str, str], ...]:
    cand = resolved.identity
    if isinstance(cand, PointCandidateIdentity):
        return (cand.point_key,)
    occ_id = resolved.authoritative_occurrence_id
    if isinstance(occ_id, str) and occ_id.strip():
        return ((cand.window_fingerprint, occ_id), cand.window_fingerprint)
    return (cand.window_fingerprint,)


def _matching_session_entries(
    resolved: ResolvedCandidate,
    session_history: Mapping[str | tuple[str, str], Mapping[str, Any]] | None,
) -> tuple[Mapping[str, Any], ...]:
    if session_history is None:
        return ()
    return tuple(session_history[k] for k in _session_history_keys(resolved) if k in session_history)


def _lookup_session_history(
    resolved: ResolvedCandidate,
    session_history: Mapping[str | tuple[str, str], Mapping[str, Any]] | None,
) -> tuple[Mapping[str, Any] | None, bool]:
    entries = _matching_session_entries(resolved, session_history)
    if any(e.get("retrieval_history_status") == "AMBIGUOUS" for e in entries):
        return None, True
    return next(iter(entries), None), False


def _retrieval_evidence_block(
    resolved: ResolvedCandidate,
    session_history: Mapping[str | tuple[str, str], Mapping[str, Any]] | None,
) -> tuple[dict[str, Any], bool]:
    """Build retrieval provenance strictly from trusted session history matching full identity (R63-05)."""
    cand = resolved.identity
    hist, is_ambiguous = _lookup_session_history(resolved, session_history)
    if is_ambiguous:
        return (
            {
                "evidence_class": None,
                "retrieval_history_status": "AMBIGUOUS",
                "original_query": None,
                "rank": None,
                "rrf_score": None,
                "dense_score": None,
                "channel_ranks": (),
                "exact_term_matches": (),
                "exact_term_provenance": (),
                "query_modality": None,
                "reference_id": None,
                "query_media_sha256": None,
                "binding_eligible": False,
            },
            False,
        )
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
            occ_match = (
                hist.get("source_revision_id") == resolved.authoritative_source_revision_id
                and hist.get("occurrence_id") == resolved.authoritative_occurrence_id
            )
            if not occ_match and isinstance(hist.get("occurrence_bindings"), (list, tuple)):
                occ_match = any(
                    isinstance(b, Mapping)
                    and b.get("occurrence_id") == resolved.authoritative_occurrence_id
                    and b.get("source_revision_id") == resolved.authoritative_source_revision_id
                    for b in hist["occurrence_bindings"]
                )
            matches_full = (
                hist.get("generation_id") == cand.generation_id
                and hist.get("index_revision_id") == cand.revision_id
                and hist.get("video_space_id") == cand.video_space_id
                and hist.get("profile_fingerprint") == cand.profile_fingerprint
                and hist.get("window_fingerprint") == cand.window_fingerprint
                and occ_match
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
                    "query_modality": hist.get("query_modality"),
                    "reference_id": hist.get("reference_id"),
                    "query_media_sha256": hist.get("query_media_sha256"),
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
            "query_modality": None,
            "reference_id": None,
            "query_media_sha256": None,
            "binding_eligible": False,
        },
        False,
    )


def _source_attribution_block(resolved: ResolvedCandidate) -> dict[str, Any]:
    cand = resolved.identity
    if isinstance(cand, PointCandidateIdentity):
        return {
            "generation_id": cand.generation_id,
            "semantic_space_id": cand.semantic_space_id,
            "point_key": cand.point_key,
            "source_revision_id": resolved.authoritative_source_revision_id,
            "runtime_identity": resolved.authoritative_runtime_identity,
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
        "video_space_id": cand.video_space_id,
        "window_fingerprint": cand.window_fingerprint,
        "source_revision_id": resolved.authoritative_source_revision_id,
        "profile_fingerprint": resolved.authoritative_runtime_identity,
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
    session_retrieval_history: Mapping[str | tuple[str, str], Mapping[str, Any]] | None = None,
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
            for binding, manifest_sha in matched_bindings:
                if not disclosure.allows_image_bytes or not request.include_images:
                    if not disclosure.allows_image_bytes:
                        abstention_reasons.append("DISCLOSURE_NOT_AUTHORIZED")
                    visual_artifacts.append(
                        {
                            "artifact_id": binding.binding_id,
                            "binding_manifest_sha256": manifest_sha,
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
                        "binding_manifest_sha256": manifest_sha,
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


def load_server_visual_rag_context(
    config_path: str | Path,
    *,
    allowed_root: str | Path | None = None,
) -> LoadedServerVisualRagContext:
    """Load TrustedIndexContext, ServerDisclosureContext, and binding manifests from server config only (I64-01)."""
    cfg_path = Path(config_path)
    raw_bytes, _ = read_regular_file_bounded_nofollow(
        cfg_path,
        allowed_root=Path(allowed_root) if allowed_root is not None else cfg_path.parent,
        max_bytes=1024 * 1024,
    )
    try:
        cfg = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        raise ValueError("VISUAL_RAG_CONFIG_INVALID") from exc
    if not isinstance(cfg, dict):
        raise ValueError("VISUAL_RAG_CONFIG_INVALID")

    disc_raw = cfg.get("disclosure")
    if not isinstance(disc_raw, dict):
        raise ValueError("DISCLOSURE_NOT_AUTHORIZED")
    scope_str = str(disc_raw.get("scope", "METADATA_ONLY"))
    scope_map = {s.value: s for s in DisclosureScope}
    if scope_str not in scope_map:
        raise ValueError("DISCLOSURE_NOT_AUTHORIZED")
    disclosure = ServerDisclosureContext(
        scope=scope_map[scope_str],
        authorized_synthetic_only=bool(disc_raw.get("authorized_synthetic_only", False)),
        authorized_generation_ids=frozenset(str(x) for x in disc_raw.get("authorized_generation_ids", ())),
        authorized_artifact_root=(
            Path(disc_raw["authorized_artifact_root"])
            if disc_raw.get("authorized_artifact_root") is not None
            else None
        ),
    )

    artifact_root_raw = cfg.get("artifact_root")
    artifact_root = Path(artifact_root_raw) if artifact_root_raw is not None else None

    manifests_list = []
    for entry in cfg.get("binding_manifests", ()):
        if not isinstance(entry, dict) or not entry.get("path") or not entry.get("expected_sha256"):
            raise ValueError("VISUAL_RAG_CONFIG_INVALID")
        m_path = Path(entry["path"])
        manifests_list.append(
            load_trusted_native_frame_binding_manifest(
                m_path,
                expected_manifest_sha256=str(entry["expected_sha256"]),
                allowed_root=Path(entry["allowed_root"]) if entry.get("allowed_root") else m_path.parent,
            )
        )

    pt_cfg = cfg.get("point_index")
    pt_index_root: Path | None = None
    pt_spec = None
    pt_manifest = None
    pt_snap = None
    pt_snap_sha: str | None = None
    pt_src_manifests: tuple[Path, ...] = ()
    pt_allowed_inv_root: Path | None = None
    pt_att_sha: str | None = None
    pt_qual: str | None = None
    pt_runtime_id: str | None = None

    if isinstance(pt_cfg, dict):
        from .lexical_sidecar import LexicalScope
        from .point_metadata_snapshot import (
            POINT_METADATA_SNAPSHOT_SCHEMA,
            PointMetadataSnapshot,
            PointMetadataSnapshotRecord,
        )
        from .semantic_index import SemanticSpace
        from persistent_local_index.model_space import build_generation_spec
        from .source_adapter import load_multi_source_manifest

        pt_index_root = Path(pt_cfg["index_root"])
        space_raw = dict(pt_cfg["semantic_space"])
        space_raw["embedding_dim"] = int(space_raw["embedding_dim"])
        pt_space = SemanticSpace(**space_raw)
        schema_version = pt_cfg.get("generation_schema_version", 1)
        provenance_version = pt_cfg.get("provenance_contract_version")
        if type(schema_version) is not int or schema_version not in (1, 2):
            raise ValueError("VISUAL_RAG_CONFIG_INVALID")
        if schema_version == 2:
            if type(provenance_version) is not int or provenance_version != 1:
                raise ValueError("VISUAL_RAG_CONFIG_INVALID")
            if type(pt_cfg.get("expected_generation_id")) is not str:
                raise ValueError("VISUAL_RAG_CONFIG_INVALID")
        elif provenance_version is not None:
            raise ValueError("VISUAL_RAG_CONFIG_INVALID")
        try:
            pt_spec = build_generation_spec(
                pt_space,
                schema_version=schema_version,
                provenance_contract_version=provenance_version,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("VISUAL_RAG_CONFIG_INVALID") from exc
        expected_generation_id = pt_cfg.get("expected_generation_id")
        if expected_generation_id is not None and expected_generation_id != pt_spec.generation_id:
            raise ValueError("VISUAL_RAG_CONFIG_INVALID")
        pt_manifest = load_multi_source_manifest(
            Path(pt_cfg["manifest_path"]),
            allowed_root=Path(pt_cfg.get("manifest_allowed_root", Path(pt_cfg["manifest_path"]).parent)),
        )
        snap_path = Path(pt_cfg["snapshot_path"])
        snap_bytes, _ = read_regular_file_bounded_nofollow(
            snap_path,
            allowed_root=Path(pt_cfg.get("snapshot_allowed_root", snap_path.parent)),
            max_bytes=2 * 1024 * 1024,
        )
        snap_data = json.loads(snap_bytes.decode("utf-8"))
        if snap_data.get("schema_id") != POINT_METADATA_SNAPSHOT_SCHEMA:
            raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
        sc_data = snap_data["scope"]
        snap_scope = LexicalScope(
            generation_id=sc_data["generation_id"],
            revision_id=sc_data["revision_id"],
            representation=sc_data["representation"],
            semantic_space_id=sc_data["semantic_space_id"],
            runtime_identity=sc_data["runtime_identity"],
        )
        records = tuple(PointMetadataSnapshotRecord(**rec) for rec in snap_data["records"])
        pt_snap = PointMetadataSnapshot(
            schema_id=snap_data["schema_id"],
            scope=snap_scope,
            manifest_digest=snap_data["manifest_digest"],
            expected_attestation_sha256=snap_data.get("expected_attestation_sha256"),
            records=records,
            snapshot_digest=snap_data["snapshot_digest"],
            synthetic_qualification=snap_data.get("synthetic_qualification", "SYNTHETIC_QUALIFIED_V1"),
        )
        pt_snap_sha = str(pt_cfg["expected_snapshot_sha256"])
        pt_src_manifests = tuple(Path(p) for p in pt_cfg.get("source_manifest_paths", ()))
        if pt_cfg.get("allowed_inventory_root") is not None:
            pt_allowed_inv_root = Path(pt_cfg["allowed_inventory_root"])
        pt_att_sha = pt_cfg.get("expected_attestation_sha256")
        pt_qual = pt_cfg.get("expected_synthetic_qualification")
        pt_runtime_id = pt_cfg.get("runtime_identity")
        if not pt_runtime_id and not getattr(pt_spec, "runtime_identity", None):
            raise ValueError("VISUAL_RAG_CONFIG_INVALID")

    vd_cfg = cfg.get("video_index")
    vd_index_root: Path | None = None
    vd_gen_id: str | None = None
    vd_rev_id: str | None = None
    vd_receipt_sha: str | None = None
    vd_expected_mode = "SYNTHETIC"
    if isinstance(vd_cfg, dict):
        vd_index_root = Path(vd_cfg["index_root"])
        vd_gen_id = str(vd_cfg["generation_id"])
        vd_rev_id = str(vd_cfg["revision_id"])
        vd_receipt_sha = str(vd_cfg["admission_receipt_sha256"])
        vd_expected_mode = str(vd_cfg.get("expected_mode", "SYNTHETIC"))

    index_context = TrustedIndexContext(
        point_index_root=pt_index_root,
        point_generation_spec=pt_spec,
        point_manifest=pt_manifest,
        point_metadata_snapshot=pt_snap,
        expected_point_snapshot_sha256=pt_snap_sha,
        point_source_manifest_paths=pt_src_manifests,
        allowed_inventory_root=pt_allowed_inv_root,
        expected_attestation_sha256=pt_att_sha,
        expected_synthetic_qualification=pt_qual,
        video_index_root=vd_index_root,
        video_generation_id=vd_gen_id,
        video_revision_id=vd_rev_id,
        video_admission_receipt_sha256=vd_receipt_sha,
        video_expected_mode=vd_expected_mode,
        trusted_coordinate_domain=str(cfg.get("trusted_coordinate_domain", "SYNTHETIC_PTS")),
        point_runtime_identity=pt_runtime_id,
    )

    budget: VisualRagBudget | None = None
    if isinstance(cfg.get("budget"), dict):
        b = cfg["budget"]
        budget = VisualRagBudget(
            max_candidates=int(b.get("max_candidates", VisualRagBudget.max_candidates)),
            max_frames_per_candidate=int(b.get("max_frames_per_candidate", VisualRagBudget.max_frames_per_candidate)),
            max_total_frames=int(b.get("max_total_frames", VisualRagBudget.max_total_frames)),
            max_total_raw_bytes=int(b.get("max_total_raw_bytes", VisualRagBudget.max_total_raw_bytes)),
            max_total_base64_bytes=int(b.get("max_total_base64_bytes", VisualRagBudget.max_total_base64_bytes)),
            max_metadata_bytes=int(b.get("max_metadata_bytes", VisualRagBudget.max_metadata_bytes)),
            max_serialized_response_bytes=int(
                b.get("max_serialized_response_bytes", VisualRagBudget.max_serialized_response_bytes)
            ),
        )

    return LoadedServerVisualRagContext(
        index_context=index_context,
        disclosure=disclosure,
        artifact_root=artifact_root,
        binding_manifests=tuple(manifests_list),
        budget=budget,
    )


def parse_candidate_lookup_requests(
    raw_candidates: Sequence[Mapping[str, Any]],
) -> tuple[PointCandidateIdentity | VideoWindowCandidateIdentity, ...]:
    """Parse caller-supplied candidate lookup identities, ignoring any untrusted rank/score/config fields."""
    if not isinstance(raw_candidates, (list, tuple)) or not raw_candidates:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    parsed: list[PointCandidateIdentity | VideoWindowCandidateIdentity] = []
    for item in raw_candidates:
        if not isinstance(item, Mapping):
            raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
        kind = str(item.get("candidate_type", "")).strip()
        tb = RationalTimebase(num=int(item["timebase_num"]), den=int(item["timebase_den"]))
        if kind == "POINT":
            parsed.append(
                PointCandidateIdentity(
                    generation_id=str(item["generation_id"]),
                    semantic_space_id=str(item["semantic_space_id"]),
                    point_key=str(item["point_key"]),
                    source_revision_id=str(item["source_revision_id"]),
                    source_sha256=str(item["source_sha256"]),
                    occurrence_id=str(item["occurrence_id"]),
                    selected_stream_index=int(item["selected_stream_index"]),
                    coordinate_domain=str(item["coordinate_domain"]),
                    source_sample_pts=int(item["source_sample_pts"]),
                    timebase=tb,
                )
            )
        elif kind == "VIDEO_WINDOW":
            parsed.append(
                VideoWindowCandidateIdentity(
                    generation_id=str(item["generation_id"]),
                    revision_id=str(item["revision_id"]),
                    video_space_id=str(item["video_space_id"]),
                    profile_fingerprint=str(item["profile_fingerprint"]),
                    window_fingerprint=str(item["window_fingerprint"]),
                    source_sha256=str(item["source_sha256"]),
                    occurrence_id=str(item["occurrence_id"]),
                    selected_stream_index=int(item["selected_stream_index"]),
                    coordinate_domain=str(item["coordinate_domain"]),
                    start_pts=int(item["start_pts"]),
                    end_pts_exclusive=int(item["end_pts_exclusive"]),
                    timebase=tb,
                )
            )
        else:
            raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    return tuple(parsed)
