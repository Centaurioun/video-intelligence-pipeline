"""Shared read-only product boundary for admitted ordered-video retrieval."""
from __future__ import annotations

import hashlib
import math
import re
import sqlite3
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import numpy as np

from persistent_local_index.video_persistence import (
    AdmissionTrustExpectation,
    open_admitted_video_revision_handle,
    read_admitted_video_revision as _DEFAULT_READ_ADMITTED_VIDEO_REVISION,
    video_revision_paths,
)
from ._video_handle_store import VideoRevisionHandleStore
from .local_semantic import (
    CheckedRealEG2Runtime,
    CheckedSyntheticEG2Runtime,
    is_controlled_real_runtime,
)

_PERSONAL_LOCAL_SOURCE_REVISION = re.compile(
    r"(?:sha256:[0-9a-f]{64}|[A-Za-z0-9][A-Za-z0-9._-]{0,127})\Z"
)


@dataclass(frozen=True)
class VideoReferenceServingContext:
    """Startup-owned authority for VIDEO_REFERENCE to VIDEO_WINDOW retrieval."""

    registry: object
    runtime: object
    startup_context: object
    video_build_spec: object
    index_root: Path
    expected_admission_receipt_sha256: str
    handle_store: VideoRevisionHandleStore | None = None


def search_by_video_reference(
    context: VideoReferenceServingContext, reference_id: str, top_k: int = 10,
) -> Mapping[str, object]:
    """Consume one registered video reference and rank one trusted captured snapshot."""
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation,
        build_video_identity,
        read_admitted_video_revision,
        video_revision_paths,
    )
    from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
    from .local_semantic import CheckedSyntheticEG2Runtime
    from .public_projection import json_safe_value
    from .query_modality import QueryEnvelope, QueryModality, ReferenceCapabilityGate, ReferenceQuery
    from .reference_admission import (
        ServerReferenceRegistry,
        TrustedServerStartupContext,
        prepare_and_consume_reference_query,
        project_public_reference_error,
    )

    if type(reference_id) is not str or not reference_id:
        raise ValueError("REFERENCE_IDENTITY_INVALID")
    if type(top_k) is not int or not 1 <= top_k <= 100:
        raise ValueError("INVALID_TOP_K")
    if not isinstance(context, VideoReferenceServingContext):
        raise ValueError("VIDEO_REFERENCE_SERVING_CONTEXT_REQUIRED")
    if type(context.registry) is not ServerReferenceRegistry:
        raise ValueError("REFERENCE_REGISTRY_REQUIRED")
    if type(context.startup_context) is not TrustedServerStartupContext:
        raise ValueError("REFERENCE_TRUSTED_CONTEXT_REQUIRED")
    if type(context.runtime) is not CheckedSyntheticEG2Runtime:
        raise ValueError("VIDEO_WINDOW_REQUIRES_CHECKED_SYNTHETIC_EG2_RUNTIME")
    startup = context.startup_context
    runtime = context.runtime
    profile = runtime.profile
    if not startup.allow_video_reference:
        raise ValueError("VIDEO_REFERENCE_DISABLED")
    entry = context.registry.entries.get(reference_id)
    if entry is None:
        raise ValueError("REFERENCE_NOT_REGISTERED")
    if entry.modality is not QueryModality.VIDEO_REFERENCE:
        raise ValueError("REFERENCE_MODALITY_MISMATCH")
    if entry.lifecycle_state != "ACTIVE":
        raise ValueError("REFERENCE_NOT_ACTIVE")
    if entry.synthetic_only is not True or entry.authorization_scope != "SYNTHETIC_LOCAL_TEST_CLIENT":
        raise ValueError("REFERENCE_SCOPE_NOT_AUTHORIZED")
    if context.video_build_spec is None or startup.video_build_spec is None:
        raise ValueError("REFERENCE_VIDEO_BUILD_SPEC_REQUIRED")
    if context.video_build_spec != startup.video_build_spec:
        raise ValueError("REFERENCE_VIDEO_BUILD_SPEC_MISMATCH")
    if startup.expected_runtime_implementation_id != profile.profile_id:
        raise ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")
    if startup.expected_profile_fingerprint != profile.profile_fingerprint:
        raise ValueError("REFERENCE_PROFILE_FINGERPRINT_MISMATCH")
    if (type(context.expected_admission_receipt_sha256) is not str
            or re.fullmatch(r"[0-9a-f]{64}", context.expected_admission_receipt_sha256) is None):
        raise ValueError("VIDEO_QUERY_ADMISSION_IDENTITY_INVALID")

    _validate_index_root(Path(context.index_root))
    owned_handle = None
    try:
        bound_spec = runtime.bind_video_build_spec(context.video_build_spec)
        identity = build_video_identity(bound_spec)
        if (identity.video_generation_id != startup.expected_generation_id
                or identity.video_revision_id != startup.expected_video_revision_id
                or identity.video_space_id != startup.expected_space_id):
            raise ValueError("REFERENCE_VIDEO_TARGET_IDENTITY_MISMATCH")
        paths = video_revision_paths(
            Path(context.index_root), identity.video_generation_id, identity.video_revision_id
        )
        trust = AdmissionTrustExpectation(
            identity.video_generation_id,
            identity.video_revision_id,
            context.expected_admission_receipt_sha256,
            expected_qualification_mode="SYNTHETIC",
        )
        if context.handle_store is not None:
            key = (
                str(paths.root),
                identity.video_generation_id,
                identity.video_revision_id,
                "SYNTHETIC",
                context.expected_admission_receipt_sha256,
            )
            snapshot = context.handle_store.acquire(
                key, lambda: open_admitted_video_revision_handle(paths, trust),
            )
        elif read_admitted_video_revision is _DEFAULT_READ_ADMITTED_VIDEO_REVISION:
            owned_handle = open_admitted_video_revision_handle(paths, trust)
            snapshot = owned_handle
        else:
            snapshot = read_admitted_video_revision(paths, trust)
        _validate_video_reference_snapshot(snapshot, identity, runtime)

        gate = ReferenceCapabilityGate(
            allow_video_reference=True,
            runtime_identity=profile.profile_fingerprint,
        )
        request = QueryEnvelope.activate_reference(
            QueryModality.VIDEO_REFERENCE,
            ReferenceQuery(
                reference_id=entry.reference_id,
                provenance_ref=entry.provenance_ref,
                source_revision_ref=entry.source_revision_id,
            ),
            gate=gate,
        )
        prepared = prepare_and_consume_reference_query(
            request,
            registry=context.registry,
            startup_context=startup,
            runtime=runtime,
        )
        _validate_prepared_video_reference(prepared, entry, startup, identity, profile)
        ordered_reference_media_sha256 = hashlib.sha256(
            "".join(frame.expected_sha256 for frame in entry.frames).encode("ascii")
        ).hexdigest()
        query_vector = np.asarray(prepared.embedding, dtype=np.float32)
        if (query_vector.shape != (profile.dimension,) or not np.isfinite(query_vector).all()):
            raise ValueError("REFERENCE_EMBEDDING_DIM_INVALID")
        norm = float(np.linalg.norm(query_vector.astype(np.float64, copy=False)))
        if not math.isfinite(norm) or norm == 0 or abs(norm - 1.0) > profile.normalization_tolerance:
            raise ValueError("REFERENCE_EMBEDDING_UNNORMALIZED")

        from .video_retrieval import _score_video_window_snapshot
        scored = _score_video_window_snapshot(snapshot, query_vector, profile, top_k)
        projected_hits = []
        for hit in scored:
            projected_hits.append({
                "rank": hit.rank,
                "score": hit.score,
                "dense_score": hit.score,
                "rrf_score": None,
                "representation_kind": "VIDEO_WINDOW",
                "generation_id": hit.generation_id,
                "revision_id": hit.revision_id,
                "video_space_id": hit.video_space_id,
                "profile_fingerprint": hit.profile_fingerprint,
                "vector_row_id": hit.vector_row_id,
                "expected_ordinal": hit.expected_ordinal,
                "window_fingerprint": hit.window_fingerprint,
                "source_sha256": hit.source_sha256,
                "stream_index": hit.stream_index,
                "start_pts": hit.start_pts,
                "end_pts_exclusive": hit.end_pts_exclusive,
                "timebase_num": hit.timebase_num,
                "timebase_den": hit.timebase_den,
                "occurrence_bindings": json_safe_value(hit.occurrence_bindings),
                "frames": json_safe_value(hit.frames),
                "policy": json_safe_value(hit.policy),
                "processor_receipt": json_safe_value(hit.processor_receipt),
                "evidence_class": hit.evidence_class,
                "binding_eligible": hit.binding_eligible,
            })
        receipt = prepared.processor_receipt
        query_provenance = {
            "query_modality": "VIDEO_REFERENCE",
            "reference_id": prepared.reference_id,
            "query_media_sha256": entry.expected_sha256,
            "ordered_reference_media_sha256": ordered_reference_media_sha256,
            "query_stream_index": entry.stream_index,
            "query_timebase_num": entry.timebase.num,
            "query_timebase_den": entry.timebase.den,
            "query_start_pts": entry.start_pts,
            "query_end_pts_exclusive": entry.end_pts_exclusive,
            "source_revision_id": prepared.source_revision_id,
            "source_sha256": prepared.source_sha256,
            "video_manifest_sha256": prepared.video_manifest_sha256,
            "ordered_frame_digests": prepared.ordered_frame_digests,
            "ordered_frame_pts": prepared.ordered_frame_pts,
            "generation_id": prepared.generation_id,
            "revision_id": prepared.video_revision_id,
            "video_space_id": prepared.space_id,
            "profile_fingerprint": prepared.profile_fingerprint,
            "runtime_identity": prepared.runtime_implementation_id,
            "processor_receipt": json_safe_value(receipt),
            "original_query": None,
            "rrf_score": None,
        }
        return {
            "operation": "search_by_video",
            "status": "OK" if projected_hits else "NO_MATCH",
            "query": None,
            "original_query": None,
            "query_modality": "VIDEO_REFERENCE",
            "query_media_sha256": entry.expected_sha256,
            "rrf_score": None,
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "video_space_id": identity.video_space_id,
            "profile_fingerprint": profile.profile_fingerprint,
            "representation_kind": "VIDEO_WINDOW",
            "query_provenance": query_provenance,
            "hits": projected_hits,
        }
    except Exception as exc:
        public = project_public_reference_error(exc)
        raise ValueError(public["error_code"]) from None
    finally:
        if owned_handle is not None:
            owned_handle.close()


def _validate_video_reference_snapshot(snapshot: object, identity: object, runtime: object) -> None:
    profile = runtime.profile
    expected_d01 = getattr(
        profile, "d01_fingerprint",
        "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
    )
    if (snapshot.generation_id != identity.video_generation_id
            or snapshot.revision_id != identity.video_revision_id
            or snapshot.video_space_id != identity.video_space_id
            or snapshot.runtime_identity != profile.profile_fingerprint
            or snapshot.space.get("representation_kind") != "VIDEO_WINDOW"
            or snapshot.space.get("model_identity") != profile.model_identity
            or snapshot.space.get("processor_identity") != profile.processor_identity
            or snapshot.space.get("encoder_contract_id") != profile.encoder_contract_id
            or snapshot.space.get("d01_fingerprint") != expected_d01
            or snapshot.space.get("dimension") != profile.dimension
            or snapshot.space.get("dtype") != "<f4"
            or snapshot.space.get("normalization_tolerance") != profile.normalization_tolerance
            or snapshot.policy.get("window_construction_id") != profile.window_construction_id
            or snapshot.policy.get("sampling_policy_id") != profile.sampling_policy_id
            or snapshot.policy.get("sampling_policy_version") != profile.sampling_policy_version
            or snapshot.policy.get("preprocessing_id") != profile.preprocessing_id
            or snapshot.policy.get("stream_selection_policy_id") != profile.stream_selection_policy_id
            or snapshot.policy.get("source_time_policy_id") != profile.source_time_policy_id):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")


def _validate_prepared_video_reference(prepared, entry, startup, identity, profile) -> None:
    from .query_modality import QueryModality
    from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
    expected_admitted_media_sha256 = hashlib.sha256(
        "".join(frame.expected_sha256 for frame in entry.frames).encode("ascii")
    ).hexdigest()
    if (prepared.reference_id != entry.reference_id
            or prepared.modality != QueryModality.VIDEO_REFERENCE.value
            or prepared.target_representation != "VIDEO_WINDOW"
            or prepared.expected_registry_snapshot_sha256 != startup.expected_registry_snapshot_sha256
            or prepared.reference_media_sha256 != expected_admitted_media_sha256
            or prepared.source_revision_id != entry.source_revision_id
            or prepared.source_sha256 != entry.source_sha256
            or prepared.runtime_implementation_id != profile.runtime_identity
            or prepared.profile_fingerprint != profile.profile_fingerprint
            or prepared.space_id != identity.video_space_id
            or prepared.generation_id != identity.video_generation_id
            or prepared.video_revision_id != identity.video_revision_id
            or prepared.video_manifest_sha256 != entry.expected_manifest_sha256
            or prepared.embedding_dim != profile.dimension):
        raise ValueError("VIDEO_REFERENCE_PREPARED_RESULT_MISMATCH")
    receipt = prepared.processor_receipt
    expected_frame_ids = tuple(frame.frame_id for frame in entry.frames)
    expected_window = OrderedVideoWindow(
        source_sha256=entry.source_sha256,
        stream_index=entry.stream_index,
        start_pts=entry.start_pts,
        end_pts_exclusive=entry.end_pts_exclusive,
        timebase_num=entry.timebase.num,
        timebase_den=entry.timebase.den,
        construction_id=entry.construction_id,
        sampling_policy_id=entry.sampling_policy_id,
        sampling_policy_version=entry.sampling_policy_version,
        frames=tuple(
            OrderedVideoFrame(frame.frame_id, frame.pts, decoded_digest, None)
            for frame, decoded_digest in zip(entry.frames, prepared.ordered_frame_digests)
        ),
    )
    expected_window_fingerprint = ordered_video_window_fingerprint(expected_window)
    if (receipt is None or getattr(receipt, "evidence_scope", None) != "preflight"
            or getattr(receipt, "window_fingerprint", None) != expected_window_fingerprint
            or tuple(getattr(receipt, "frame_ids", ())) != expected_frame_ids
            or tuple(getattr(receipt, "decoded_input_sha256s", ())) != prepared.ordered_frame_digests
            or tuple(getattr(receipt, "output_frame_ids", ())) != expected_frame_ids
            or getattr(receipt, "retained_frame_count", None) != len(expected_frame_ids)
            or prepared.ordered_frame_pts != tuple(frame.pts for frame in entry.frames)):
        raise ValueError("REFERENCE_VIDEO_PREFLIGHT_RECEIPT_REQUIRED")


def search_admitted_video(
    *,
    index_root: Path,
    generation_id: str,
    revision_id: str,
    admission_receipt_sha256: str,
    runtime: CheckedSyntheticEG2Runtime | CheckedRealEG2Runtime,
    query: str,
    top_k: int = 10,
    handle_store: VideoRevisionHandleStore | None = None,
    _allow_test_double_control_flow: bool = False,
) -> Mapping[str, object]:
    """Validate trust inputs and return the path-free admitted-window contract."""
    if type(runtime) is CheckedSyntheticEG2Runtime:
        expected_mode = "SYNTHETIC"
    elif type(runtime) is CheckedRealEG2Runtime:
        if not _allow_test_double_control_flow and not is_controlled_real_runtime(runtime):
            raise ValueError("REAL_EG2_CONTROLLED_RUNTIME_REQUIRED")
        if runtime.profile.representation_kind != "VIDEO_WINDOW":
            raise ValueError("REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED")
        expected_mode = "REAL_EG2"
    else:
        raise ValueError("VIDEO_QUERY_CHECKED_RUNTIME_REQUIRED")
    if (type(generation_id) is not str or not re.fullmatch(r"[0-9a-f]{64}", generation_id)
            or type(revision_id) is not str
            or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", revision_id)
            or type(admission_receipt_sha256) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", admission_receipt_sha256)):
        raise ValueError("VIDEO_QUERY_ADMISSION_IDENTITY_INVALID")
    _validate_index_root(Path(index_root))
    paths = video_revision_paths(Path(index_root), generation_id, revision_id)
    trust = AdmissionTrustExpectation(
        generation_id,
        revision_id,
        admission_receipt_sha256,
        expected_qualification_mode=expected_mode,
    )
    from .video_retrieval import rank_admitted_video_windows

    try:
        result = rank_admitted_video_windows(
            paths,
            generation_id,
            revision_id,
            trust,
            runtime,
            query,
            top_k=top_k,
            handle_store=handle_store,
            _allow_test_double_control_flow=_allow_test_double_control_flow,
        )
    except sqlite3.DatabaseError as exc:
        raise ValueError("VIDEO_QUERY_STORAGE_UNAVAILABLE") from exc

    from .public_projection import json_safe_value

    return {
        "operation": "query-video",
        "status": "OK" if result.hits else "NO_MATCH",
        "query": result.query,
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "representation_kind": "VIDEO_WINDOW",
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": [
            {
                "rank": hit.rank,
                "score": hit.score,
                "representation_kind": "VIDEO_WINDOW",
                "generation_id": hit.generation_id,
                "revision_id": hit.revision_id,
                "video_space_id": hit.video_space_id,
                "profile_fingerprint": hit.profile_fingerprint,
                "vector_row_id": hit.vector_row_id,
                "expected_ordinal": hit.expected_ordinal,
                "window_fingerprint": hit.window_fingerprint,
                "source_sha256": hit.source_sha256,
                "stream_index": hit.stream_index,
                "start_pts": hit.start_pts,
                "end_pts_exclusive": hit.end_pts_exclusive,
                "timebase_num": hit.timebase_num,
                "timebase_den": hit.timebase_den,
                "occurrence_bindings": json_safe_value(hit.occurrence_bindings),
                "frames": json_safe_value(hit.frames),
                "policy": json_safe_value(hit.policy),
                "processor_receipt": json_safe_value(hit.processor_receipt),
                "evidence_class": hit.evidence_class,
                "binding_eligible": hit.binding_eligible,
            }
            for hit in result.hits
        ],
    }


def search_admitted_ordinary_v2_video(
    *,
    paths: object,
    commitment: object,
    source_rights: object,
    output_evidence: object,
    source_rights_trust: object,
    output_trust: object,
    source_rights_expected_scope: object,
    output_expected_scope: object,
    runtime: CheckedRealEG2Runtime,
    query: str,
    top_k: int = 10,
    now_utc: object,
    handle_store: VideoRevisionHandleStore | None = None,
) -> Mapping[str, object]:
    """Reverify ordinary-V2 proof inputs, then serve only its authenticated handle."""
    from persistent_local_index.video_persistence import (
        VideoRevisionPaths,
        open_admitted_ordinary_v2_video_revision_handle,
    )
    from .local_semantic import is_controlled_real_runtime
    from .video_retrieval import search_admitted_ordinary_v2_video_snapshot

    if type(paths) is not VideoRevisionPaths:
        raise ValueError("ORDINARY_V2_VIDEO_REVISION_PATHS_REQUIRED")
    if type(runtime) is not CheckedRealEG2Runtime or not is_controlled_real_runtime(runtime):
        raise ValueError("REAL_EG2_CONTROLLED_RUNTIME_REQUIRED")
    if runtime.profile.representation_kind != "VIDEO_WINDOW":
        raise ValueError("REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED")
    if type(top_k) is not int or not 1 <= top_k <= 100:
        raise ValueError("INVALID_TOP_K")
    owned_handle = None
    try:
        handle, capability = open_admitted_ordinary_v2_video_revision_handle(
            paths, commitment=commitment, source_rights=source_rights,
            output_evidence=output_evidence, source_rights_trust=source_rights_trust,
            output_trust=output_trust, source_rights_expected_scope=source_rights_expected_scope,
            output_expected_scope=output_expected_scope, now_utc=now_utc,
            handle_store=handle_store,
        )
        if handle_store is None:
            owned_handle = handle
        result = search_admitted_ordinary_v2_video_snapshot(
            snapshot=handle, capability=capability, runtime=runtime, query=query, top_k=top_k,
        )
    except sqlite3.DatabaseError as exc:
        raise ValueError("VIDEO_QUERY_STORAGE_UNAVAILABLE") from exc
    finally:
        if owned_handle is not None:
            owned_handle.close()
    return project_video_window_search_result(result)


def project_video_window_search_result(result: object) -> Mapping[str, object]:
    """Project the original Strict ordered-video response contract."""
    from .video_retrieval import VideoWindowSearchResult
    from .public_projection import json_safe_value

    if type(result) is not VideoWindowSearchResult:
        raise ValueError("VIDEO_SEARCH_RESULT_REQUIRED")

    return {
        "operation": "query-video",
        "status": "OK" if result.hits else "NO_MATCH",
        "query": result.query,
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "representation_kind": "VIDEO_WINDOW",
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": [
            {
                "rank": hit.rank, "score": hit.score,
                "representation_kind": "VIDEO_WINDOW", "generation_id": hit.generation_id,
                "revision_id": hit.revision_id, "video_space_id": hit.video_space_id,
                "profile_fingerprint": hit.profile_fingerprint, "vector_row_id": hit.vector_row_id,
                "expected_ordinal": hit.expected_ordinal, "window_fingerprint": hit.window_fingerprint,
                "source_sha256": hit.source_sha256, "stream_index": hit.stream_index,
                "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
                "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
                "occurrence_bindings": json_safe_value(hit.occurrence_bindings),
                "frames": json_safe_value(hit.frames), "policy": json_safe_value(hit.policy),
                "processor_receipt": json_safe_value(hit.processor_receipt),
                "evidence_class": hit.evidence_class, "binding_eligible": hit.binding_eligible,
            }
            for hit in result.hits
        ],
    }


def project_personal_local_video_window_search_result(result: object) -> Mapping[str, object]:
    """Project Personal Local provenance without exposing unsafe authorization references."""
    from .video_retrieval import VideoWindowSearchResult
    from .public_projection import json_safe_value

    if type(result) is not VideoWindowSearchResult:
        raise ValueError("VIDEO_SEARCH_RESULT_REQUIRED")

    def project_occurrence_binding(binding: object, source_sha256: str) -> Mapping[str, object]:
        source_revision_id = binding.source_revision_id
        if (type(source_revision_id) is not str
                or _PERSONAL_LOCAL_SOURCE_REVISION.fullmatch(source_revision_id) is None):
            raise ValueError("VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER")
        projected = json_safe_value({
            "occurrence_id": binding.occurrence_id,
            "temporal_binding_sha256": binding.temporal_binding_sha256,
            "source_sha256": source_sha256,
        })
        projected["source_revision_id"] = source_revision_id
        try:
            projected["authorization_ref"] = json_safe_value(
                binding.authorization_ref, field_name="authorization_ref",
            )
        except ValueError:
            # Personal Local authorization references stay in the authenticated index.
            pass
        return projected

    return {
        "operation": "query-video",
        "status": "OK" if result.hits else "NO_MATCH",
        "query": result.query,
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "representation_kind": "VIDEO_WINDOW",
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": [
            {
                "rank": hit.rank, "score": hit.score,
                "representation_kind": "VIDEO_WINDOW", "generation_id": hit.generation_id,
                "revision_id": hit.revision_id, "video_space_id": hit.video_space_id,
                "profile_fingerprint": hit.profile_fingerprint, "vector_row_id": hit.vector_row_id,
                "expected_ordinal": hit.expected_ordinal, "window_fingerprint": hit.window_fingerprint,
                "source_sha256": hit.source_sha256, "stream_index": hit.stream_index,
                "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
                "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
                "occurrence_bindings": [
                    project_occurrence_binding(binding, hit.source_sha256)
                    for binding in hit.occurrence_bindings
                ],
                "frames": json_safe_value(hit.frames), "policy": json_safe_value(hit.policy),
                "processor_receipt": json_safe_value(hit.processor_receipt),
                "evidence_class": hit.evidence_class, "binding_eligible": hit.binding_eligible,
            }
            for hit in result.hits
        ],
    }


def build_personal_local_playback_link(
    projected_hit: object, *, player_mapping: object = None,
) -> Mapping[str, object]:
    """Compatibility export for the Personal Local source-native playback projection."""
    from .personal_local_video import build_personal_local_playback_link as build_link

    return build_link(projected_hit, player_mapping=player_mapping)


def _validate_index_root(path: Path) -> None:
    """Enforce the shared boundary's existing no-follow root checks."""
    text = str(path)
    if "\x00" in text:
        raise ValueError("INDEX_ROOT_PATH_NUL_REFUSED")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError("INDEX_ROOT_UNREADABLE") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("INDEX_ROOT_NOT_DIRECTORY")


__all__ = ["VideoRevisionHandleStore", "search_admitted_video", "search_admitted_ordinary_v2_video",
           "project_video_window_search_result", "project_personal_local_video_window_search_result",
           "build_personal_local_playback_link"]
