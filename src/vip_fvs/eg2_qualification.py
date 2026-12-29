"""Dedicated bounded P1.3 EmbeddingGemma 2 qualification harness.

Orchestrates preflight artifact verification, controlled single model load,
per-operation resource enforcement, text/image/video inference, provisional
point and video persistence/retrieval, and incompatible-identity refusal.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
import hashlib
import io
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

import numpy as np

from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)


def prepare_direct_modality_index_identities(
    *, point_profile: object, video_profile: object, window: OrderedVideoWindow,
    video_revision_id: str,
) -> tuple[object, object, object]:
    """Derive exact POINT and VIDEO_WINDOW identities before model invocation."""
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from .local_semantic import RealEG2Profile, semantic_space_for_real_eg2_profile
    from persistent_local_index.video_persistence import temporal_binding_sha256

    if (type(point_profile) is not RealEG2Profile or point_profile.representation_kind != "POINT"
            or type(video_profile) is not RealEG2Profile or video_profile.representation_kind != "VIDEO_WINDOW"
            or not isinstance(window, OrderedVideoWindow)):
        raise ValueError("EG2_PRECALL_PROFILE_OR_WINDOW_INVALID")
    point_spec = build_generation_spec(semantic_space_for_real_eg2_profile(point_profile))
    frame_fp = ordered_video_window_fingerprint(window)
    temporal_binding = temporal_binding_sha256(
        window_fingerprint=frame_fp,
        occurrence_id="occ-p13",
        source_revision_id="rev-p13",
        source_sha256=window.source_sha256,
        authorization_ref="p13-qual",
        stream_index=window.stream_index,
        start_pts=window.start_pts,
        end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    spec = VideoBuildSpec(
        runtime_identity=video_profile.profile_fingerprint,
        space={
            "schema_id": "vip07.video-space.v1", "representation_kind": "VIDEO_WINDOW",
            "model_identity": video_profile.model_identity,
            "processor_identity": video_profile.processor_identity,
            "encoder_contract_id": video_profile.encoder_contract_id,
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": video_profile.dimension, "dtype": video_profile.dtype,
            "normalization_tolerance": video_profile.normalization_tolerance,
        },
        policy={
            "schema_id": "vip07.video-policy.v1",
            "window_construction_id": video_profile.window_construction_id,
            "sampling_policy_id": video_profile.sampling_policy_id,
            "sampling_policy_version": video_profile.sampling_policy_version,
            "preprocessing_id": video_profile.preprocessing_id,
            "stream_selection_policy_id": video_profile.stream_selection_policy_id,
            "source_time_policy_id": video_profile.source_time_policy_id,
        },
        declared_inventory=[{"inventory_ordinal": 0, "occurrence_id": "occ-p13",
            "source_revision_id": "rev-p13", "source_sha256": window.source_sha256,
            "authorization_ref": "p13-qual"}],
        expected_coverage=[{"expected_ordinal": 0, "window_fingerprint": frame_fp,
            "source_sha256": window.source_sha256, "stream_index": window.stream_index,
            "start_pts": window.start_pts, "end_pts_exclusive": window.end_pts_exclusive,
            "timebase_num": window.timebase_num, "timebase_den": window.timebase_den,
            "construction_id": video_profile.window_construction_id,
            "sampling_policy_id": video_profile.sampling_policy_id,
            "sampling_policy_version": video_profile.sampling_policy_version,
            "occurrence_bindings": [{"occurrence_id": "occ-p13",
                "source_revision_id": "rev-p13", "authorization_ref": "p13-qual",
                "temporal_binding_sha256": temporal_binding}]}],
        qualification_mode="REAL_EG2", revision_id=video_revision_id,
    )
    return point_spec, spec, build_video_identity(spec)


@dataclass(frozen=True)
class EG2ArtifactInventoryItem:
    path: str
    expected_sha256: str | None
    observed_sha256: str
    matched_prior_commitment: bool
    upstream_authenticity_established: bool = False


def _exercise_provisional_persistence_and_retrieval(
    *,
    session: EG2QualificationSession,
    resource_sampler: Callable[[], EG2ResourceSnapshot],
    work_root: Path,
    point_runtime: object,
    video_runtime: object,
    windows: Sequence[OrderedVideoWindow],
    image_bytes: bytes,
    image_vectors: np.ndarray,
    video_batch: object,
    query: str,
    allow_nonqualifying_test_double: bool,
    point_generation_id: str | None = None,
    video_revision_id: str | None = None,
    point_spec_override: object | None = None,
    video_spec_override: object | None = None,
    expected_video_generation_id: str | None = None,
    expected_video_space_id: str | None = None,
    evidence_accumulator: dict[str, object],
) -> tuple[dict[str, object], dict[str, object]]:
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        read_admitted_video_revision,
        record_provisional_real_eg2_qualification,
        resume_video_finalization,
        video_revision_paths,
    )
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .video_retrieval import rank_provisional_real_eg2_video_windows

    img_sha = hashlib.sha256(image_bytes).hexdigest()
    persistence_ev = evidence_accumulator.setdefault("persistence_evidence", {})
    retrieval_ev = evidence_accumulator.setdefault("retrieval_evidence", {})
    if not isinstance(persistence_ev, dict) or not isinstance(retrieval_ev, dict):
        raise ValueError("EG2_EVIDENCE_ACCUMULATOR_INVALID")

    # 1. Provisional POINT persistence + session-accounted retrieval
    pt_profile = point_runtime.profile
    from .local_semantic import semantic_space_for_real_eg2_profile

    pt_space = semantic_space_for_real_eg2_profile(pt_profile)
    pt_spec = point_spec_override or build_generation_spec(pt_space)
    if point_generation_id is not None and pt_spec.generation_id != point_generation_id:
        raise ValueError("EG2_PRECALL_POINT_GENERATION_MISMATCH")
    pt_index_root = work_root / "point_index"
    pt_paths = open_or_create_generation(pt_index_root, pt_spec)
    pt_conn = connect_db(pt_paths)
    try:
        frame_file = work_root / "f.png"
        frame_file.write_bytes(image_bytes)
        append_source_segment(
            pt_paths,
            pt_conn,
            source_sha256=img_sha,
            source_metadata={
                "source_revision": None,
                "size_bytes": len(image_bytes),
                "stream_index": 0,
                "codec": "synthetic",
                "width": 224,
                "height": 224,
                "timebase_num": 1,
                "timebase_den": 30,
                "duration_seconds": 1.0,
            },
            samples=[PersistedSample(10, 1, 30, 10 / 30, "00:00:00.333", frame_file)],
            normalized_vectors=image_vectors[:1],
            expected_dim=pt_profile.dimension,
            stream_index=0,
        )
        pt_conn.execute(
            "INSERT INTO source_locations (path,source_sha256,last_observed_size,last_observed_mtime_ns,last_observed_at) "
            "VALUES (?,?,?,?,?)",
            (str(frame_file), img_sha, frame_file.stat().st_size, frame_file.stat().st_mtime_ns, "2026-12-06T00:00:00Z"),
        )
        pt_conn.commit()
    finally:
        pt_conn.close()

    persistence_ev.update({
        "point_generation_id": pt_spec.generation_id,
        "point_profile_fingerprint": pt_profile.profile_fingerprint,
        "point_source_sha256": img_sha,
        "point_source_revision": None,
        "point_temporal_binding": {"stream_index": 0, "start_pts": 10, "end_pts_exclusive": 11,
                                    "timebase_num": 1, "timebase_den": 30},
    })
    evidence_accumulator.setdefault("completed_stages", {})["point_persistence"] = True

    def _accounted_point_embed(texts: Sequence[str]) -> np.ndarray:
        vals = tuple(texts)
        session.check_resources(resource_sampler())
        vecs = session.execute_operation("text", len(vals), lambda: point_runtime.embed_texts(vals))
        session.check_resources(resource_sampler())
        return vecs

    pt_engine = PersistentLocalSemanticIndexEngine()
    point_query_vectors = _accounted_point_embed([query])
    point_query_commitment = _vector_commitment(point_query_vectors)
    point_query_artifact = _persist_query_vector(
        work_root, name="point_query", vectors=point_query_vectors,
        profile_fingerprint=pt_profile.profile_fingerprint,
    )
    evidence_accumulator.setdefault("query_vector_artifacts", []).append(point_query_artifact)
    retrieval_ev.update({
        "point_query_vector": {**point_query_commitment, "profile_fingerprint": pt_profile.profile_fingerprint},
        "point_query_vector_artifact": point_query_artifact,
    })
    pt_hits_map = pt_engine.query(pt_index_root, pt_spec, [query], lambda _texts: point_query_vectors, top_k=1)
    pt_candidates = pt_hits_map.get(query, ())
    if not pt_candidates:
        raise ValueError("REAL_EG2_POINT_RETRIEVAL_EMPTY")
    pt_top_hit = pt_candidates[0]
    retrieval_ev["point_retrieval_identity_check"] = {
        "expected": {"source_sha256": img_sha, "stream_index": 0, "pts": 10,
                     "timebase_num": 1, "timebase_den": 30},
        "observed": {"source_sha256": pt_top_hit.source_sha256, "stream_index": pt_top_hit.stream_index,
                     "pts": pt_top_hit.pts, "timebase_num": pt_top_hit.timebase_num,
                     "timebase_den": pt_top_hit.timebase_den, "row_id": pt_top_hit.row_id,
                     "rank": pt_top_hit.rank},
    }
    if (
        pt_top_hit.source_sha256 != img_sha
        or pt_top_hit.stream_index != 0
        or pt_top_hit.pts != 10
        or pt_top_hit.timebase_num != 1
        or pt_top_hit.timebase_den != 30
        or not math.isfinite(pt_top_hit.score)
    ):
        raise ValueError("REAL_EG2_POINT_RETRIEVAL_IDENTITY_INVALID")
    retrieval_ev.update({
        "point_hit_count": len(pt_candidates), "point_top_score": float(pt_top_hit.score),
        "point_hits": [{"source_sha256": hit.source_sha256, "rank": hit.rank, "score": float(hit.score),
                        "row_id": hit.row_id, "generation_id": pt_spec.generation_id,
                        "source_revision": None, "stream_index": hit.stream_index, "pts": hit.pts,
                        "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den}
                       for hit in pt_candidates],
    })
    evidence_accumulator.setdefault("completed_stages", {})["point_retrieval"] = True

    # 2. Provisional VIDEO_WINDOW persistence + session-accounted retrieval + specific refusals
    vid_profile = video_runtime.profile
    w0 = windows[0]
    vid_spec = video_spec_override
    if vid_spec is None:
        _, vid_spec, _ = prepare_direct_modality_index_identities(
            point_profile=pt_profile, video_profile=vid_profile, window=w0,
            video_revision_id=video_revision_id or "123e4567-e89b-42d3-a456-426614174000",
        )
    wf = ordered_video_window_fingerprint(w0)
    if not video_batch.receipts or video_batch.receipts[0].window_fingerprint != wf:
        raise ValueError("EG2_VIDEO_WINDOW_FINGERPRINT_MISMATCH")
    vid_identity = build_video_identity(vid_spec)
    if (expected_video_generation_id is not None
            and vid_identity.video_generation_id != expected_video_generation_id):
        raise ValueError("EG2_PRECALL_VIDEO_GENERATION_MISMATCH")
    if expected_video_space_id is not None and vid_identity.video_space_id != expected_video_space_id:
        raise ValueError("EG2_PRECALL_VIDEO_SPACE_MISMATCH")
    vid_paths = video_revision_paths(work_root / "video_index", vid_identity.video_generation_id, vid_identity.video_revision_id)
    with open_video_revision(vid_paths, vid_identity, create=True) as store:
        append_video_window(
            store,
            w0,
            video_batch.receipts[0],
            vid_spec.expected_coverage[0]["occurrence_bindings"],
            video_batch.vectors[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(vid_paths, vid_identity)
    _, prov_digest = record_provisional_real_eg2_qualification(vid_paths, seal, trusted_authorization_ref="p13-qual")
    persistence_ev.update({
        "video_generation_id": vid_identity.video_generation_id,
        "video_revision_id": vid_identity.video_revision_id,
        "video_space_id": vid_identity.video_space_id,
        "video_profile_fingerprint": vid_profile.profile_fingerprint,
        "video_source_kind": "synthetic_ordered_frame_sequence",
        "video_source_sha256": w0.source_sha256,
        "video_temporal_binding": {
            "stream_index": w0.stream_index, "start_pts": w0.start_pts,
            "end_pts_exclusive": w0.end_pts_exclusive,
            "timebase_num": w0.timebase_num, "timebase_den": w0.timebase_den,
            "window_fingerprint": wf,
        },
        "video_sqlite_file_sha256": seal.get("sqlite_file_sha256"),
        "video_seal_receipt_sha256": hashlib.sha256(vid_paths.seal_receipt.read_bytes()).hexdigest(),
        "provisional_receipt_sha256": prov_digest,
    })
    evidence_accumulator.setdefault("completed_stages", {})["video_persistence"] = True
    prov_trust = AdmissionTrustExpectation(
        video_generation_id=vid_identity.video_generation_id,
        video_revision_id=vid_identity.video_revision_id,
        admission_receipt_sha256=prov_digest,
        provisional_qualification=True,
        expected_qualification_mode="REAL_EG2",
    )
    session.check_resources(resource_sampler())
    vid_query_vec = session.execute_operation("text", 1, lambda: video_runtime.embed_texts([query]))
    session.check_resources(resource_sampler())
    video_query_artifact = _persist_query_vector(
        work_root, name="video_window_query", vectors=vid_query_vec,
        profile_fingerprint=vid_profile.profile_fingerprint,
    )
    evidence_accumulator.setdefault("query_vector_artifacts", []).append(video_query_artifact)
    retrieval_ev.update({
        "video_query_vector": {**_vector_commitment(vid_query_vec), "profile_fingerprint": vid_profile.profile_fingerprint},
        "video_query_vector_artifact": video_query_artifact,
    })
    vid_result = rank_provisional_real_eg2_video_windows(
        vid_paths,
        vid_identity.video_generation_id,
        vid_identity.video_revision_id,
        prov_trust,
        video_runtime,
        query,
        top_k=1,
        query_vector=vid_query_vec,
        allow_test_double_for_model_free_harness=allow_nonqualifying_test_double,
    )
    if not vid_result.hits:
        raise ValueError("REAL_EG2_VIDEO_RETRIEVAL_EMPTY")
    top_hit = vid_result.hits[0]
    retrieval_ev["video_retrieval_identity_check"] = {
        "expected": {"window_fingerprint": wf, "generation_id": vid_identity.video_generation_id,
                     "revision_id": vid_identity.video_revision_id, "video_space_id": vid_identity.video_space_id,
                     "profile_fingerprint": vid_profile.profile_fingerprint, "source_sha256": w0.source_sha256,
                     "stream_index": w0.stream_index, "start_pts": w0.start_pts,
                     "end_pts_exclusive": w0.end_pts_exclusive,
                     "timebase_num": w0.timebase_num, "timebase_den": w0.timebase_den},
        "observed": {"window_fingerprint": top_hit.window_fingerprint, "generation_id": top_hit.generation_id,
                     "revision_id": top_hit.revision_id, "video_space_id": top_hit.video_space_id,
                     "profile_fingerprint": top_hit.profile_fingerprint, "source_sha256": top_hit.source_sha256,
                     "stream_index": top_hit.stream_index, "start_pts": top_hit.start_pts,
                     "end_pts_exclusive": top_hit.end_pts_exclusive,
                     "timebase_num": top_hit.timebase_num, "timebase_den": top_hit.timebase_den,
                     "vector_row_id": top_hit.vector_row_id, "rank": top_hit.rank},
    }
    if (
        top_hit.window_fingerprint != wf
        or top_hit.generation_id != vid_identity.video_generation_id
        or top_hit.revision_id != vid_identity.video_revision_id
        or top_hit.video_space_id != vid_identity.video_space_id
        or top_hit.profile_fingerprint != vid_profile.profile_fingerprint
        or top_hit.source_sha256 != w0.source_sha256
        or top_hit.stream_index != w0.stream_index
        or top_hit.start_pts != w0.start_pts
        or top_hit.end_pts_exclusive != w0.end_pts_exclusive
        or top_hit.timebase_num != w0.timebase_num
        or top_hit.timebase_den != w0.timebase_den
        or not math.isfinite(top_hit.score)
    ):
        raise ValueError("REAL_EG2_VIDEO_RETRIEVAL_IDENTITY_INVALID")
    retrieval_ev.update({
        "video_hit_count": len(vid_result.hits), "video_top_score": float(top_hit.score),
        "video_hits": [{
            "window_fingerprint": hit.window_fingerprint, "rank": hit.rank, "score": float(hit.score),
            "vector_row_id": hit.vector_row_id,
            "generation_id": hit.generation_id, "revision_id": hit.revision_id,
            "video_space_id": hit.video_space_id, "profile_fingerprint": hit.profile_fingerprint,
            "source_sha256": hit.source_sha256, "stream_index": hit.stream_index,
            "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
        } for hit in vid_result.hits],
    })
    evidence_accumulator.setdefault("completed_stages", {})["video_retrieval"] = True

    probe_results: dict[str, dict[str, object]] = {}
    versioned = vid_profile.representation_identity is not None
    constructor_probe = _observe_refusal_probe(
        name="invalid_outer_profile_id", boundary="profile_constructor",
        expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["invalid_outer_profile_id"]["expected_refusal_codes"],
        operation=lambda: replace(vid_profile, profile_id="wrong-profile-id"),
    )
    if versioned:
        probe_results["invalid_outer_profile_id"] = constructor_probe

    if versioned:
        wrong_identity = replace(
            vid_profile.representation_identity,
            encoder_implementation_sha256=(
                "0" * 64 if vid_profile.representation_identity.encoder_implementation_sha256 != "0" * 64
                else "1" * 64
            ),
        )
        wrong_profile = replace(vid_profile, representation_identity=wrong_identity)
    else:
        wrong_profile = replace(vid_profile, encoder_contract_id=vid_profile.encoder_contract_id + ":incompatible")
    wrong_rt = replace(video_runtime, profile=wrong_profile)
    probe_results["valid_alternative_video_profile"] = _observe_refusal_probe(
        name="valid_alternative_video_profile", boundary="video_retrieval_compatibility",
        expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["valid_alternative_video_profile"]["expected_refusal_codes"],
        operation=lambda: rank_provisional_real_eg2_video_windows(
            vid_paths, vid_identity.video_generation_id, vid_identity.video_revision_id,
            prov_trust, wrong_rt, query, top_k=1, query_vector=vid_query_vec,
            allow_test_double_for_model_free_harness=True,
        ),
    )
    if versioned:
        probe_results["point_runtime_against_video_generation"] = _observe_refusal_probe(
            name="point_runtime_against_video_generation", boundary="video_retrieval_compatibility",
            expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["point_runtime_against_video_generation"]["expected_refusal_codes"],
            operation=lambda: rank_provisional_real_eg2_video_windows(
                vid_paths, vid_identity.video_generation_id, vid_identity.video_revision_id,
                prov_trust, point_runtime, query, top_k=1, query_vector=vid_query_vec,
                allow_test_double_for_model_free_harness=True,
            ),
        )
        probe_results["correct_profile_against_wrong_generation"] = _observe_refusal_probe(
            name="correct_profile_against_wrong_generation", boundary="video_retrieval_compatibility",
            expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["correct_profile_against_wrong_generation"]["expected_refusal_codes"],
            operation=lambda: rank_provisional_real_eg2_video_windows(
                vid_paths, "0" * 64, vid_identity.video_revision_id, prov_trust,
                video_runtime, query, top_k=1, query_vector=vid_query_vec,
                allow_test_double_for_model_free_harness=True,
            ),
        )
        from .local_semantic import resolve_real_eg2_runtime
        from .eg2_model_loader import _build_real_eg2_profiles
        _, historical_video_profile = _build_real_eg2_profiles(
            model_revision=vid_profile.model_revision, weights_sha256=vid_profile.weights_sha256,
            processor_digest=vid_profile.processor_digest,
            artifact_inventory_sha256=vid_profile.artifact_inventory_sha256,
        )
        probe_encoder_calls: list[str] = []
        def _tripwire_text(_texts):
            probe_encoder_calls.append("text")
            raise AssertionError("R224_HISTORICAL_PROFILE_PROBE_MUST_NOT_ENCODE")
        def _tripwire_video(_windows):
            probe_encoder_calls.append("video")
            raise AssertionError("R224_HISTORICAL_PROFILE_PROBE_MUST_NOT_ENCODE")
        historical_video_runtime = resolve_real_eg2_runtime(
            profile=historical_video_profile,
            text_encoder=_tripwire_text,
            video_encoder=_tripwire_video,
        )
        probe_results["historical_p13_profile_against_v2_generation"] = _observe_refusal_probe(
            name="historical_p13_profile_against_v2_generation", boundary="video_retrieval_compatibility",
            expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["historical_p13_profile_against_v2_generation"]["expected_refusal_codes"],
            operation=lambda: rank_provisional_real_eg2_video_windows(
                vid_paths, vid_identity.video_generation_id, vid_identity.video_revision_id,
                prov_trust, historical_video_runtime, query, top_k=1, query_vector=vid_query_vec,
                # Probe-only: the deliberately nonqualifying runtime has
                # tripwire encoders and receives the already computed vector.
                allow_test_double_for_model_free_harness=True,
            ),
        )
        if probe_encoder_calls:
            probe_results["historical_p13_profile_against_v2_generation"]["actual_outcome"] = "UNEXPECTED_ERROR"
            probe_results["historical_p13_profile_against_v2_generation"]["actual_refusal_code"] = "ENCODER_TRIPWIRE_FIRED"

    normal_admission_probe = _observe_refusal_probe(
        name="provisional_generation_against_normal_admission", boundary="normal_video_admission",
        expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["provisional_generation_against_normal_admission"]["expected_refusal_codes"],
        operation=lambda: read_admitted_video_revision(
            vid_paths,
            AdmissionTrustExpectation(vid_identity.video_generation_id, vid_identity.video_revision_id, prov_digest),
        ),
    )
    if versioned:
        probe_results["provisional_generation_against_normal_admission"] = normal_admission_probe
    retrieval_ev.update({
        "incompatible_synthetic_read_refused": normal_admission_probe["actual_outcome"] == "REFUSED",
        "incompatible_synthetic_read_outcome": normal_admission_probe["actual_refusal_code"],
        "incompatible_profile_read_refused": probe_results["valid_alternative_video_profile"]["actual_outcome"] == "REFUSED",
        "incompatible_profile_read_outcome": probe_results["valid_alternative_video_profile"]["actual_refusal_code"],
        "negative_probe_results": probe_results,
        "video_admission_receipt_sha256": prov_digest,
    })
    evidence_accumulator.setdefault("completed_stages", {})["negative_probes"] = True
    return persistence_ev, retrieval_ev


def _vector_commitment(vectors: np.ndarray) -> dict[str, object]:
    array = np.ascontiguousarray(vectors)
    return {"shape": list(array.shape), "dtype": str(array.dtype),
            "sha256": hashlib.sha256(array.view(np.uint8).tobytes()).hexdigest()}


def _persist_query_vector(
    work_root: Path, *, name: str, vectors: np.ndarray, profile_fingerprint: str,
) -> dict[str, object]:
    """Persist the already computed synthetic query vector outside Git for replay."""
    array = np.ascontiguousarray(vectors, dtype="<f4")
    artifact_root = work_root / "query_vectors"
    artifact_root.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_root / f"{name}.float32"
    raw = array.tobytes(order="C")
    with artifact_path.open("xb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    return {
        "path": str(artifact_path), "format": "raw_little_endian_float32",
        "shape": list(array.shape), "dtype": str(array.dtype),
        "profile_fingerprint": profile_fingerprint,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size_bytes": len(raw),
    }


_REQUIRED_V2_NEGATIVE_PROBES: dict[str, dict[str, object]] = {
    "invalid_outer_profile_id": {"boundary": "profile_constructor", "expected_refusal_codes": ["REAL_EG2_PROFILE_INCOMPATIBLE"]},
    "valid_alternative_video_profile": {"boundary": "video_retrieval_compatibility", "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"]},
    "point_runtime_against_video_generation": {"boundary": "video_retrieval_compatibility", "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"]},
    "correct_profile_against_wrong_generation": {"boundary": "video_retrieval_compatibility", "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"]},
    "historical_p13_profile_against_v2_generation": {"boundary": "video_retrieval_compatibility", "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"]},
    "provisional_generation_against_normal_admission": {
        "boundary": "normal_video_admission",
        "expected_refusal_codes": ["VIDEO_SEAL_RECEIPT_INVALID", "VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED"],
    },
}


def _observe_refusal_probe(
    *, name: str, boundary: str, expected_codes: Sequence[str], operation: Callable[[], object],
) -> dict[str, object]:
    """Record accepted, refused and unexpected-error outcomes without masking them."""
    try:
        operation()
    except Exception as exc:
        code = str(exc).split(":", 1)[0] or type(exc).__name__
        matched = code in expected_codes
        return {
            "boundary": boundary, "expected_refusal_codes": list(expected_codes),
            "actual_outcome": "REFUSED" if matched else "UNEXPECTED_ERROR",
            "actual_refusal_code": code, "exception_type": type(exc).__name__,
        }
    return {
        "boundary": boundary, "expected_refusal_codes": list(expected_codes),
        "actual_outcome": "ACCEPTED_UNEXPECTEDLY", "actual_refusal_code": None,
    }


def _v2_negative_probe_predicates(probe_results: object) -> dict[str, bool]:
    """Return one fail-closed named predicate per required v2 refusal probe."""
    results = probe_results if isinstance(probe_results, dict) else {}
    predicates = {"required_v2_negative_probe_set_complete": set(results) == set(_REQUIRED_V2_NEGATIVE_PROBES)}
    for probe_id, contract in _REQUIRED_V2_NEGATIVE_PROBES.items():
        result = results.get(probe_id)
        predicates[f"negative_probe:{probe_id}"] = (
            isinstance(result, dict)
            and result.get("boundary") == contract["boundary"]
            and result.get("actual_outcome") == "REFUSED"
            and result.get("actual_refusal_code") in contract["expected_refusal_codes"]
        )
    return predicates


def run_bounded_eg2_qualification(
    *,
    campaign_id: str,
    work_root: Path,
    artifact_verifier: Callable[[], Sequence[dict[str, object]]],
    loader: Callable[[], tuple[object, object]],
    queries: Sequence[str],
    images: Sequence[object],
    windows: Sequence[OrderedVideoWindow],
    processor_observer: Callable[[], Sequence[dict[str, object]]],
    resource_sampler: Callable[[], EG2ResourceSnapshot],
    limits: EG2ResourceLimits | None = None,
    allow_nonqualifying_test_double: bool = False,
    image_bytes: bytes | None = None,
    expected_point_generation_id: str | None = None,
    expected_video_revision_id: str | None = None,
    precall_binding: object | None = None,
    expected_binding_digest: str | None = None,
    expected_binding_values: dict[str, object] | None = None,
    precomputed_index_identities: tuple[object, object, object] | None = None,
    model_entry_observations: Sequence[dict[str, object]] = (),
) -> dict[str, object]:
    """Execute the complete bounded P1.3 qualification campaign."""
    work_root = Path(work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")
    direct_modality = precall_binding is not None
    if direct_modality:
        from .eg2_candidate_identity import (
            EG2CandidatePrecallBinding,
            validate_qualification_candidate,
        )

        if (type(precall_binding) is not EG2CandidatePrecallBinding
                or precomputed_index_identities is None
                or not isinstance(expected_binding_values, dict)):
            raise ValueError("EG2_PRECALL_BINDING_OR_INDEX_IDENTITIES_REQUIRED")
        point_spec, video_spec, video_identity = precomputed_index_identities
        expected_derived = {
            "point_generation_id": point_spec.generation_id,
            "point_space_id": point_spec.space_id,
            "video_generation_id": video_identity.video_generation_id,
            "video_revision_id": video_identity.video_revision_id,
            "video_space_id": video_identity.video_space_id,
        }
        if any(expected_binding_values.get(name) != value for name, value in expected_derived.items()):
            raise ValueError("EG2_PRECALL_INDEX_IDENTITY_MISMATCH")
        validate_qualification_candidate(
            precall_binding,
            expected_digest=str(expected_binding_digest or ""),
            expected_values=expected_binding_values,
        )
    work_root.mkdir(parents=True, exist_ok=False)

    active_limits = limits or EG2ResourceLimits()
    session = EG2QualificationSession(active_limits, campaign_id=campaign_id)

    old_handler = None
    using_itimer = threading.current_thread() is threading.main_thread() and hasattr(signal, "setitimer")
    if using_itimer:
        def _timeout_handler(_signum, _frame):
            raise TimeoutError("EG2_WALL_CLOCK_WATCHDOG_EXPIRED")

        old_handler = signal.signal(signal.SIGALRM, _timeout_handler)
        signal.setitimer(signal.ITIMER_REAL, float(active_limits.max_wall_clock_seconds))

    persistence_ev: dict[str, object] | None = None
    retrieval_ev: dict[str, object] | None = None
    operation_embedding_evidence: dict[str, object] = {}
    evidence_accumulator: dict[str, object] = {
        "persistence_evidence": {}, "retrieval_evidence": {},
        "query_vector_artifacts": [], "completed_stages": {},
    }
    try:
        session.check_resources(resource_sampler())
        artifact_inventory = list(artifact_verifier())
        session.check_resources(resource_sampler())
        point_runtime, video_runtime = session.execute_model_load(loader)
        if direct_modality:
            if (point_runtime.profile.profile_fingerprint != expected_binding_values.get("point_profile_fingerprint")
                    or video_runtime.profile.profile_fingerprint != expected_binding_values.get("video_profile_fingerprint")):
                raise ValueError("EG2_LOADED_PROFILE_BINDING_MISMATCH")

        query_list = tuple(queries)
        if not query_list or any(not isinstance(q, str) or not q.strip() for q in query_list):
            session.record_pre_invoke_refusal("text", reason="EG2_QUERY_TEXT_INVALID")
            raise ValueError("EG2_QUERY_TEXT_INVALID")

        session.check_resources(resource_sampler())
        initial_text_vectors = session.execute_operation("text", len(query_list), lambda: point_runtime.embed_texts(query_list))
        operation_embedding_evidence["initial_text"] = {
            **_vector_commitment(initial_text_vectors), "profile_fingerprint": point_runtime.profile.profile_fingerprint,
        }
        session.check_resources(resource_sampler())

        image_list = tuple(images)
        resolved_image_bytes = (
            bytes(image_bytes)
            if image_bytes is not None
            else (bytes(image_list[0]) if isinstance(image_list[0], (bytes, bytearray)) else b"\x89PNG\r\n\x1a\n")
        )
        image_vectors = session.execute_operation(
            "image",
            len(image_list),
            lambda: point_runtime.embed_images(image_list),
            evidence_scope="preflight",
        )
        operation_embedding_evidence["image"] = {
            **_vector_commitment(image_vectors), "profile_fingerprint": point_runtime.profile.profile_fingerprint,
        }
        session.check_resources(resource_sampler())

        window_list = tuple(windows)
        video_batch = session.execute_operation(
            "video",
            len(window_list),
            lambda: video_runtime.encode_video_windows(window_list),
            retained_frame_count=sum(len(w.frames) for w in window_list),
            evidence_scope="preflight",
        )
        operation_embedding_evidence["video"] = {
            **_vector_commitment(video_batch.vectors), "profile_fingerprint": video_runtime.profile.profile_fingerprint,
        }
        session.check_resources(resource_sampler())

        persistence_ev, retrieval_ev = _exercise_provisional_persistence_and_retrieval(
            session=session,
            resource_sampler=resource_sampler,
            work_root=work_root,
            point_runtime=point_runtime,
            video_runtime=video_runtime,
            windows=window_list,
            image_bytes=resolved_image_bytes,
            image_vectors=image_vectors,
            video_batch=video_batch,
            query=query_list[0],
            allow_nonqualifying_test_double=allow_nonqualifying_test_double,
            point_generation_id=expected_point_generation_id,
            video_revision_id=expected_video_revision_id,
            point_spec_override=(precomputed_index_identities[0] if direct_modality else None),
            video_spec_override=(precomputed_index_identities[1] if direct_modality else None),
            expected_video_generation_id=(precomputed_index_identities[2].video_generation_id if direct_modality else None),
            expected_video_space_id=(precomputed_index_identities[2].video_space_id if direct_modality else None),
            evidence_accumulator=evidence_accumulator,
        )
        session.check_resources(resource_sampler())

        return session.build_qualification_receipt(
            runtime=point_runtime,
            video_runtime=video_runtime,
            artifact_inventory=artifact_inventory,
            processor_observations=list(processor_observer()),
            persistence_evidence=persistence_ev,
            retrieval_evidence=retrieval_ev,
            operation_embedding_evidence=operation_embedding_evidence,
            query_vector_artifacts=evidence_accumulator["query_vector_artifacts"],
            completed_stages=evidence_accumulator["completed_stages"],
            allow_nonqualifying_test_double=allow_nonqualifying_test_double,
            candidate_binding_sha256=(precall_binding.sha256 if direct_modality else None),
            expected_point_generation_id=(precomputed_index_identities[0].generation_id if direct_modality else None),
            expected_video_generation_id=(precomputed_index_identities[2].video_generation_id if direct_modality else None),
            expected_video_revision_id=(precomputed_index_identities[2].video_revision_id if direct_modality else None),
            model_entry_observations=model_entry_observations,
        )
    except Exception as exc:
        failure_receipt = session.build_failure_receipt(
            error_message=str(exc) or type(exc).__name__,
            processor_observations=tuple(processor_observer()),
            model_entry_observations=tuple(model_entry_observations),
            persistence_evidence=(evidence_accumulator["persistence_evidence"] or persistence_ev),
            retrieval_evidence=(evidence_accumulator["retrieval_evidence"] or retrieval_ev),
            operation_embedding_evidence=operation_embedding_evidence,
            query_vector_artifacts=evidence_accumulator["query_vector_artifacts"],
            completed_stages=evidence_accumulator["completed_stages"],
            qualification_predicates=getattr(session, "last_qualification_predicates", {}),
        )
        if direct_modality:
            failure_receipt.update({
                "schema_id": "vip07.real-eg2-direct-modality-failure-receipt.v2",
                "operational_scope": "SYNTHETIC_ONLY",
                "candidate_binding_sha256": precall_binding.sha256,
                "expected_index_identities": {
                    "point_generation_id": precomputed_index_identities[0].generation_id,
                    "video_generation_id": precomputed_index_identities[2].video_generation_id,
                    "video_revision_id": precomputed_index_identities[2].video_revision_id,
                },
            })
        (work_root / "eg2_failure_receipt.json").write_text(
            json.dumps(failure_receipt, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        raise
    finally:
        if using_itimer:
            signal.setitimer(signal.ITIMER_REAL, 0.0)
            if old_handler is not None:
                signal.signal(signal.SIGALRM, old_handler)


def run_with_process_watchdog(
    command: Sequence[str],
    *,
    timeout_seconds: float,
    work_root: Path,
    campaign_id: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Supervise a single qualification subprocess with an external wall-clock timeout."""
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
        raise ValueError("EG2_WATCHDOG_TIMEOUT_INVALID")
    bounded_timeout = float(timeout_seconds)
    if not math.isfinite(bounded_timeout) or bounded_timeout <= 0:
        raise ValueError("EG2_WATCHDOG_TIMEOUT_INVALID")
    work_root = Path(work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")
    proc = subprocess.Popen(
        list(command),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=float(timeout_seconds))
    except subprocess.TimeoutExpired as exc:
        if os.name == "posix":
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            proc.kill()
        proc.wait(timeout=2)
        work_root.mkdir(parents=True, exist_ok=True)
        partial_stdout = exc.stdout.encode("utf-8", errors="replace") if isinstance(exc.stdout, str) else (exc.stdout or b"")
        partial_stderr = exc.stderr.encode("utf-8", errors="replace") if isinstance(exc.stderr, str) else (exc.stderr or b"")
        (work_root / "stdout.partial.log").write_bytes(partial_stdout)
        (work_root / "stderr.partial.log").write_bytes(partial_stderr)
        (work_root / "eg2_failure_receipt.json").write_text(
            json.dumps(
                {
                    "schema_id": "vip07.real-eg2-failure-receipt.v1",
                    "campaign_id": campaign_id,
                    "terminal_stopped": True,
                    "stop_reason": "EG2_WATCHDOG_PROCESS_TIMEOUT",
                    "timeout_seconds": float(timeout_seconds),
                },
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        raise TimeoutError("EG2_WATCHDOG_PROCESS_TIMEOUT") from exc
    return subprocess.CompletedProcess(list(command), proc.returncode, stdout, stderr)


def _r221_execution_log_paths(log_root: Path, binding_sha256: str, *, op06: bool = False) -> tuple[Path, Path]:
    """Return candidate-bound logs without colliding with prior evidence."""
    if (len(binding_sha256) != 64
            or any(char not in "0123456789abcdef" for char in binding_sha256)):
        raise ValueError("R221_EXECUTION_LOG_BINDING_DIGEST_INVALID")
    prefix = ("attempt-001-" if op06 else "attempt-007-") + binding_sha256
    return log_root / f"{prefix}.stdout.log", log_root / f"{prefix}.stderr.log"


def _verify_candidate_source_implementation_digests(
    repo: Path,
    expected: object,
) -> dict[str, str]:
    """Verify the closed source set, including the observer entrypoint, by bytes."""
    paths = {
        "local_semantic": repo / "src/vip_fvs/local_semantic.py",
        "model_loader": repo / "src/vip_fvs/eg2_model_loader.py",
        "qualification": repo / "src/vip_fvs/eg2_qualification.py",
        "observer": repo / "scripts/vip-eg2-direct-modality-qualification.py",
    }
    if not isinstance(expected, dict) or set(expected) != set(paths):
        raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH")
    observed: dict[str, str] = {}
    for name, path in paths.items():
        if path.is_symlink() or not path.is_file():
            raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_UNAVAILABLE")
        observed[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if observed != expected:
        raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH")
    return observed


def _load_trusted_b12_qualification_binding(
    path: str | Path,
    expected_digest: str,
):
    """Read one externally pinned B12 binding without following links."""
    import stat
    from .eg2_candidate_identity import B12SyntheticQualificationPrecallBinding

    if (not isinstance(expected_digest, str) or len(expected_digest) != 64
            or any(character not in "0123456789abcdef" for character in expected_digest)):
        raise ValueError("EG2_B12_QUALIFICATION_TRUSTED_DIGEST_INVALID")
    try:
        fd = os.open(Path(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_PATH_INVALID") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_PATH_INVALID")
        binding = B12SyntheticQualificationPrecallBinding.from_json(stream.read())
    if binding.sha256 != expected_digest:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_DIGEST_MISMATCH")
    return binding


def _validate_candidate_bound_b12_harness(binding: object, observer_sha256: str) -> None:
    """Bind the one-shot B12 authorization to the candidate's exact observer bytes."""
    if (not isinstance(observer_sha256, str) or len(observer_sha256) != 64
            or getattr(binding, "harness_sha256", None) != observer_sha256):
        raise ValueError("EG2_B12_QUALIFICATION_HARNESS_MISMATCH")


_EG2_GIT_TIMEOUT_SECONDS = 15.0


def _git_rev_parse(repo: Path, *argv: str, timeout: float) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), *argv], text=True, timeout=timeout,
        ).strip()
    except subprocess.TimeoutExpired as exc:
        raise ValueError("EG2_CANDIDATE_GIT_TIMEOUT") from exc


def _verify_candidate_git_identity(
    repo: Path,
    release: Mapping[str, object],
    record: Mapping[str, object],
    *,
    timeout: float = _EG2_GIT_TIMEOUT_SECONDS,
) -> str:
    observed_commit = _git_rev_parse(repo, "rev-parse", "HEAD", timeout=timeout)
    observed_tree = _git_rev_parse(repo, "rev-parse", "HEAD^{tree}", timeout=timeout)
    expected_commit = (release["candidate_commit"], record["source_commit"])
    expected_tree = (release["candidate_tree"], record["source_tree"])
    if (observed_commit, observed_commit) != expected_commit or (observed_tree, observed_tree) != expected_tree:
        raise ValueError("EG2_CANDIDATE_SOURCE_IDENTITY_MISMATCH")
    try:
        subprocess.check_call(
            ["git", "-C", str(repo), "verify-commit", observed_commit],
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("EG2_CANDIDATE_GIT_TIMEOUT") from exc
    return observed_commit


def _run_direct_modality_attempt(args: object) -> int:
    """Validate a mode-bound R223 release before either preflight or execution."""
    import importlib.metadata
    import platform
    import stat
    from .eg2_candidate_identity import (
        b12_synthetic_qualification_loader_scope,
        load_trusted_precall_binding,
        validate_mode_bound_release,
        validate_qualification_candidate,
    )
    from .eg2_model_loader import (
        PINNED_EG2_MODEL_REVISION,
        _build_direct_modality_eg2_profiles,
        load_controlled_local_eg2_runtime,
        sample_local_mps_resources,
        verify_eg2_artifact_inventory,
    )
    from .eg2_runtime import OrderedVideoFrame
    from .local_semantic import DirectModalityEG2Identity
    if (os.environ.get("HF_HUB_OFFLINE") != "1"
            or os.environ.get("TRANSFORMERS_OFFLINE") != "1"
            or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1"):
        raise ValueError("R215_RESTRICTED_ENVIRONMENT_REQUIRED")
    b12_args = (
        getattr(args, "b12_qualification_binding", None),
        getattr(args, "expected_b12_binding_sha256", None),
        getattr(args, "b12_authority_binding", None),
        getattr(args, "expected_b12_authority_sha256", None),
    )
    if args.execution_mode == "actual-qualification" and not all(b12_args):
        raise ValueError("R221_B12_QUALIFICATION_AUTHORITY_REQUIRED")
    if args.execution_mode == "preflight-only" and any(b12_args):
        raise ValueError("R221_B12_QUALIFICATION_AUTHORITY_FORBIDDEN_FOR_PREFLIGHT")
    repo = Path(__file__).resolve().parents[2]
    binding_path = Path(args.precall_binding)
    release_path = Path(args.execution_release)
    for path, error in ((binding_path, "EG2_PRECALL_BINDING_PATH_INVALID"),
                        (release_path, "R221_EXECUTION_RELEASE_PATH_INVALID")):
        st = path.lstat()
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError(error)
    if release_path.stat().st_mode & 0o222:
        raise ValueError("R221_EXECUTION_RELEASE_NOT_IMMUTABLE")
    release = json.loads(release_path.read_text(encoding="utf-8"))
    if (type(release) is not dict
            or set(release) != {"schema_id", "execution_mode", "binding_sha256", "candidate_commit",
                               "candidate_tree", "command", "expected_binding_values"}
            or release.get("schema_id") != "vip07.r221-execution-release.v1"
            or release.get("execution_mode") not in {"preflight-only", "actual-qualification"}
            or args.execution_mode != release.get("execution_mode")):
        raise ValueError("R221_EXECUTION_RELEASE_INVALID_OR_MODE_MISMATCH")
    if args.expected_binding_sha256 != release["binding_sha256"]:
        raise ValueError("R221_EXECUTION_RELEASE_BINDING_DIGEST_MISMATCH")
    binding = load_trusted_precall_binding(binding_path, expected_digest=release["binding_sha256"])
    validate_mode_bound_release(
        binding, requested_mode=args.execution_mode, release_mode=release["execution_mode"],
    )
    record = binding.canonical_record()
    if (release.get("expected_binding_values") != record
            or release.get("candidate_commit") != record["source_commit"]
            or release.get("candidate_tree") != record["source_tree"]):
        raise ValueError("R221_EXECUTION_RELEASE_BINDING_MISMATCH")
    if (args.campaign_id != binding.campaign_id
            or Path(args.work_root).resolve() != Path(record["output_root"])
            or Path(args.model_root).resolve() != Path(record["model_root"])):
        raise ValueError("R221_EXECUTION_ARGUMENT_MISMATCH")
    if Path(args.work_root).exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")

    _verify_candidate_git_identity(repo, release, record)
    source_digests = _verify_candidate_source_implementation_digests(
        repo, record["source_implementation_digests"],
    )
    if args.execution_mode == "actual-qualification":
        b12_binding = _load_trusted_b12_qualification_binding(
            args.b12_qualification_binding, args.expected_b12_binding_sha256,
        )
        _validate_candidate_bound_b12_harness(b12_binding, source_digests["observer"])
        if args.campaign_id == "vip-op06-b12" and (
            b12_binding.release_id != record["task_id"] or b12_binding.attempt_id != record["attempt_id"]
            or b12_binding.attempt_marker_path != str(Path(record["output_root"]).with_suffix(".marker"))
        ):
            raise ValueError("EG2_B12_QUALIFICATION_ATTEMPT_MISMATCH")
        if b12_binding.authority_binding_sha256 != args.expected_b12_authority_sha256:
            raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH")
    else:
        b12_binding = None

    runtime_cfg = json.loads((repo / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json").read_text())
    runtime = runtime_cfg["runtime"]
    registry = json.loads(Path("/Users/yusuf/VIP-Workspace/runtime/registry/resources.json").read_text())
    registry_entry = registry.get("resources", {}).get("eg2_runtime_v2")
    if (runtime["lock_sha256"] != record["runtime_lock_sha256"]
            or runtime["id"] != record["runtime_identity"]
            or runtime_cfg["model"]["canonical_inventory_sha256"] != record["model_inventory_sha256"]
            or hashlib.sha256((repo / runtime["lock_path"]).read_bytes()).hexdigest() != runtime["lock_sha256"]
            or not isinstance(registry_entry, dict)
            or registry_entry.get("lock_sha256") != runtime["lock_sha256"]
            or registry_entry.get("path") != record["environment_prefix"]
            or registry_entry.get("python") != record["lexical_interpreter"]
            or registry_entry.get("logical_id") != Path(record["environment_prefix"]).name
            or registry_entry.get("status") != "ENV_READY_MODEL_FREE"):
        raise ValueError("EG2_V2_RUNTIME_IDENTITY_MISMATCH")
    dist = {}
    for package in importlib.metadata.distributions():
        name = package.metadata.get("Name")
        if name:
            dist[name.lower().replace("_", "-")] = package.version
    if len(dist) != 49:
        raise ValueError("EG2_V2_PACKAGE_COUNT_MISMATCH")
    package_sha = hashlib.sha256(json.dumps(dist, sort_keys=True, separators=(",", ":"),
                                   ensure_ascii=True).encode()).hexdigest()
    interpreter = Path(sys.executable).absolute()
    interpreter_sha = hashlib.sha256(interpreter.read_bytes()).hexdigest()
    prefix = str(Path(sys.prefix).resolve())
    observed_platform = f"{platform.system().lower()}-{platform.machine().lower()}"
    if (str(interpreter) != record["lexical_interpreter"]
            or interpreter_sha != record["lexical_interpreter_sha256"]
            or prefix != record["environment_prefix"]
            or sys.version.split()[0] != record["python_version"]
            or observed_platform != record["platform"]
            or record["device"] != "mps" or record["weight_dtype"] != "bfloat16"
            or package_sha != record["package_set_sha256"]):
        raise ValueError("EG2_V2_EXECUTION_RUNTIME_MISMATCH")

    model_root = Path(args.model_root)
    if model_root.is_symlink() or str(model_root.resolve()) != record["model_root"]:
        raise ValueError("EG2_MODEL_ROOT_BINDING_MISMATCH")
    artifact_inventory = verify_eg2_artifact_inventory(model_root)
    inventory_sha = hashlib.sha256(json.dumps(artifact_inventory, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()
    if (inventory_sha != record["model_inventory_sha256"]
            or len(artifact_inventory) != 12):
        raise ValueError("EG2_MODEL_INVENTORY_BINDING_MISMATCH")
    prompts = json.loads((model_root / "config_sentence_transformers.json").read_text()).get("prompts", {})
    prompt_text = prompts.get("Retrieval-query")
    if not isinstance(prompt_text, str) or not prompt_text:
        raise ValueError("EG2_DIRECT_MODALITY_PROMPT_MISMATCH")
    sentence_cfg = json.loads((model_root / "sentence_bert_config.json").read_text())
    modality = sentence_cfg.get("modality_config")
    if not isinstance(modality, dict) or "message" not in modality:
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_INVALID")
    effective_config = {key: value for key, value in modality.items() if key != "message"}
    effective_sha = hashlib.sha256(json.dumps(effective_config, sort_keys=True,
                                     separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    tokenizer_names = {"tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
                       "spiece.model", "tokenizer.model", "added_tokens.json"}
    tokenizer_entries = [{"path": path.relative_to(model_root).as_posix(),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                         for path in sorted(model_root.rglob("*"))
                         if path.is_file() and not path.is_symlink() and path.name in tokenizer_names]
    tokenizer_sha = hashlib.sha256(json.dumps(tokenizer_entries, sort_keys=True,
                                      separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    weights_sha = next(item["observed_sha256"] for item in artifact_inventory
                       if item["path"] == "model.safetensors")
    processor_sha = next(item["observed_sha256"] for item in artifact_inventory
                         if item["path"] == "processor_config.json")

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision=PINNED_EG2_MODEL_REVISION,
        model_inventory_sha256=inventory_sha,
        weights_sha256=weights_sha,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=processor_sha,
        tokenizer_inventory_sha256=tokenizer_sha,
        effective_modality_config_sha256=effective_sha,
        runtime_lock_sha256=runtime["lock_sha256"],
        runtime_identity=runtime["id"],
        package_set_sha256=package_sha,
        lexical_interpreter_sha256=interpreter_sha,
        encoder_contract_id="vip07-real-eg2-point-direct-modality-contract-v2",
        encoder_implementation_sha256=source_digests["model_loader"],
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text=prompt_text,
        route_contract_id="vip07-eg2-direct-modality-route-v2",
        preprocessing_policy_id="vip07-real-eg2-point-direct-modality-preprocessing-v2",
        capability_kind="POINT",
    )
    point_profile, video_profile = _build_direct_modality_eg2_profiles(identity)
    if (record["point_profile_fingerprint"] != point_profile.profile_fingerprint
            or record["video_profile_fingerprint"] != video_profile.profile_fingerprint):
        raise ValueError("EG2_PRECALL_PROFILE_FINGERPRINT_MISMATCH")

    from PIL import Image
    image = Image.new("RGB", (224, 224), color=(128, 64, 32))
    img_buf = io.BytesIO()
    image.save(img_buf, format="PNG")
    image_bytes = img_buf.getvalue()
    frame_list = []
    frame_digests = []
    for i in range(4):
        frame = Image.new("RGB", (224, 224), color=(i * 20, 40, 80))
        buf = io.BytesIO()
        frame.save(buf, format="PNG")
        payload = buf.getvalue()
        frame_sha = hashlib.sha256(payload).hexdigest()
        frame_digests.append(frame_sha)
        frame_list.append(OrderedVideoFrame(f"r215-f{i}", i * 1000, frame_sha, frame))
    video_source_sha = hashlib.sha256(json.dumps(frame_digests, separators=(",", ":")).encode()).hexdigest()
    window = OrderedVideoWindow(
        source_sha256=video_source_sha, stream_index=0, start_pts=0, end_pts_exclusive=4000,
        timebase_num=1, timebase_den=1000,
        construction_id=video_profile.window_construction_id,
        sampling_policy_id=video_profile.sampling_policy_id,
        sampling_policy_version=video_profile.sampling_policy_version,
        frames=tuple(frame_list),
    )
    prepared = prepare_direct_modality_index_identities(
        point_profile=point_profile, video_profile=video_profile, window=window,
        video_revision_id=record["video_revision_id"],
    )
    point_spec, video_spec, video_identity = prepared
    from persistent_local_index.model_space import canonical_json as model_canonical_json
    from dataclasses import asdict as dataclass_asdict
    point_config_sha = hashlib.sha256(model_canonical_json(dataclass_asdict(point_spec)).encode()).hexdigest()
    video_config_sha = hashlib.sha256(model_canonical_json(video_identity.manifest).encode()).hexdigest()
    fixture_inventory = {
        "image_sha256": hashlib.sha256(image_bytes).hexdigest(),
        "ordered_frame_sha256s": frame_digests,
        "video_source_sha256": video_source_sha,
        "query_sha256": hashlib.sha256("Sahnenin ortasında piruet yapan balerini bul.".encode()).hexdigest(),
    }
    fixture_sha = hashlib.sha256(json.dumps(fixture_inventory, sort_keys=True,
                                    separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    live = {
        **record,
        "source_commit": observed_commit, "source_tree": observed_tree,
        "source_implementation_digests": source_digests,
        "model_revision": PINNED_EG2_MODEL_REVISION,
        "model_inventory_sha256": inventory_sha, "weights_sha256": weights_sha,
        "processor_digest": processor_sha, "tokenizer_inventory_sha256": tokenizer_sha,
        "runtime_lock_sha256": runtime["lock_sha256"], "package_set_sha256": package_sha,
        "lexical_interpreter": str(interpreter), "lexical_interpreter_sha256": interpreter_sha,
        "runtime_identity": runtime["id"], "environment_prefix": prefix,
        "python_version": sys.version.split()[0], "platform": observed_platform,
        "device": "mps", "weight_dtype": "bfloat16",
        "effective_modality_config_sha256": effective_sha,
        "point_profile_fingerprint": point_profile.profile_fingerprint,
        "video_profile_fingerprint": video_profile.profile_fingerprint,
        "point_space_id": point_spec.space_id, "point_generation_id": point_spec.generation_id,
        "point_config_sha256": point_config_sha,
        "video_space_id": video_identity.video_space_id,
        "video_generation_id": video_identity.video_generation_id,
        "video_config_sha256": video_config_sha,
        "fixture_inventory_sha256": fixture_sha,
        "expected_coverage_sha256": video_identity.expected_coverage_sha256,
    }
    validate_qualification_candidate(binding, expected_digest=release["binding_sha256"],
                                     expected_values=live)
    expected_command = list(release["command"])
    if type(expected_command) is not list or any(not isinstance(part, str) for part in expected_command):
            raise ValueError("R221_EXECUTION_RELEASE_COMMAND_INVALID")
    bound_command = list(expected_command)
    try:
        digest_index = bound_command.index("--expected-binding-sha256")
    except ValueError as exc:
        raise ValueError("R215_EXECUTION_RELEASE_COMMAND_INVALID") from exc
    if bound_command[digest_index + 1] != release["binding_sha256"]:
        raise ValueError("R221_EXECUTION_RELEASE_COMMAND_BINDING_MISMATCH")
    bound_command[digest_index:digest_index + 2] = []
    if bound_command != record["command"]:
        raise ValueError("R221_EXECUTION_RELEASE_COMMAND_BINDING_MISMATCH")
    observed_command = list(sys.orig_argv)
    if observed_command and observed_command[0] != record["lexical_interpreter"]:
        raise ValueError("R221_EXECUTION_COMMAND_INTERPRETER_MISMATCH")
    if "--supervised-child" in observed_command:
        observed_command.remove("--supervised-child")
    if observed_command != expected_command:
        raise ValueError("R221_EXECUTION_COMMAND_MISMATCH")

    if args.execution_mode == "preflight-only":
        # This branch is native to the bound CLI and is reached only after every
        # trusted identity, source, artifact, profile, fixture and command check.
        # It deliberately precedes the model factory, qualification runner and
        # work-root creation.
        preflight_path = Path(record["output_root"]).parent / f"{record['attempt_id']}-preflight-result-{observed_commit}.json"
        if preflight_path.exists() or preflight_path.is_symlink():
            raise ValueError("R221_PREFLIGHT_RESULT_ALREADY_EXISTS")
        preflight = {
            "schema_id": "vip07.r223-model-free-preflight-result.v1",
            "campaign_id": binding.campaign_id,
            "attempt_id": record["attempt_id"],
            "execution_mode": "preflight-only",
            "binding_sha256": binding.sha256,
            "candidate_commit": observed_commit,
            "candidate_tree": observed_tree,
            "validated_source_implementation_digests": source_digests,
            "model_loads": 0,
            "inference_calls": 0,
            "index_writes": 0,
            "qualification_runner_called": False,
            "internal_model_consumption": "NOT_OBSERVED",
            "status": "MODEL_FREE_PREFLIGHT_VALIDATED",
        }
        with preflight_path.open("x", encoding="utf-8") as output_file:
            output_file.write(json.dumps(preflight, indent=2, sort_keys=True) + "\n")
        print(str(preflight_path))
        return 0
    processor_obs: list[dict[str, object]] = []
    model_entry_obs: list[dict[str, object]] = []
    started = time.monotonic()

    def load():
        return load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=PINNED_EG2_MODEL_REVISION,
            weights_sha256=weights_sha, processor_digest=processor_sha,
            processor_observations_out=processor_obs,
            artifact_inventory_sha256=inventory_sha,
            representation_version="direct-modality-v2",
            direct_modality_identity=identity,
            expected_profile_fingerprints=(point_profile.profile_fingerprint, video_profile.profile_fingerprint),
            b12_qualification_binding=b12_binding,
            model_entry_observations_out=model_entry_obs,
        )

    with b12_synthetic_qualification_loader_scope(
        binding=b12_binding,
        authority_binding_path=args.b12_authority_binding,
        expected_trusted_binding_sha256=args.expected_b12_authority_sha256,
    ):
        receipt = run_bounded_eg2_qualification(
            campaign_id=binding.campaign_id, work_root=Path(args.work_root),
            artifact_verifier=lambda: artifact_inventory, loader=load,
            queries=("Sahnenin ortasında piruet yapan balerini bul.",),
            images=(image,), image_bytes=image_bytes, windows=(window,),
            processor_observer=lambda: processor_obs,
            resource_sampler=lambda: sample_local_mps_resources(started, Path(args.work_root)),
            limits=EG2ResourceLimits(), expected_point_generation_id=point_spec.generation_id,
            expected_video_revision_id=video_identity.video_revision_id,
            precall_binding=binding, expected_binding_digest=release["binding_sha256"],
            expected_binding_values=live, precomputed_index_identities=prepared,
            model_entry_observations=model_entry_obs,
        )
    output = Path(args.work_root) / "eg2_direct_modality_qualification_receipt.json"
    output.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(str(output))
    return 0


def _main() -> int:
    import argparse
    import sys
    from PIL import Image
    from .eg2_model_loader import (
        load_controlled_local_eg2_runtime,
        sample_local_mps_resources,
        verify_eg2_artifact_inventory,
    )
    from .eg2_runtime import OrderedVideoFrame

    parser = argparse.ArgumentParser(description="Bounded EmbeddingGemma 2 Qualification")
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--campaign-id", default="vip07-p13-eg2-campaign-1")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--supervised-child", action="store_true")
    parser.add_argument("--representation-version", choices=("p13-v1", "direct-modality-v2"), default="p13-v1")
    parser.add_argument("--precall-binding")
    parser.add_argument("--expected-binding-sha256")
    parser.add_argument("--execution-release")
    parser.add_argument("--execution-mode", choices=("preflight-only", "actual-qualification"))
    parser.add_argument("--b12-qualification-binding")
    parser.add_argument("--expected-b12-binding-sha256")
    parser.add_argument("--b12-authority-binding")
    parser.add_argument("--expected-b12-authority-sha256")
    args = parser.parse_args()

    b12_args = (
        args.b12_qualification_binding,
        args.expected_b12_binding_sha256,
        args.b12_authority_binding,
        args.expected_b12_authority_sha256,
    )
    if args.representation_version != "direct-modality-v2" and any(b12_args):
        raise ValueError("R221_B12_QUALIFICATION_REQUIRES_DIRECT_MODALITY_V2")

    work_root = Path(args.work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")

    if args.representation_version == "direct-modality-v2":
        if (not all((args.precall_binding, args.expected_binding_sha256, args.execution_release))
                or args.execution_mode not in {"preflight-only", "actual-qualification"}):
            raise ValueError("R221_MODE_BOUND_PRECALL_ARGUMENTS_REQUIRED")
        if args.timeout_seconds != 60.0 or args.campaign_id not in {"vip07-r223-eg2-shared-retrieval-007", "vip-op06-b12"}:
            raise ValueError("R221_EXECUTION_CAMPAIGN_OR_TIMEOUT_MISMATCH")
        b12_args = (
            args.b12_qualification_binding,
            args.expected_b12_binding_sha256,
            args.b12_authority_binding,
            args.expected_b12_authority_sha256,
        )
        if args.execution_mode == "actual-qualification" and not all(b12_args):
            raise ValueError("R221_B12_QUALIFICATION_AUTHORITY_REQUIRED")
        if args.execution_mode == "preflight-only" and any(b12_args):
            raise ValueError("R221_B12_QUALIFICATION_AUTHORITY_FORBIDDEN_FOR_PREFLIGHT")
        if not args.supervised_child:
            command = [
                sys.executable, "-m", "vip_fvs.eg2_qualification",
                "--representation-version", "direct-modality-v2",
                "--model-root", args.model_root, "--work-root", args.work_root,
                "--campaign-id", args.campaign_id, "--timeout-seconds", "60",
                "--precall-binding", args.precall_binding,
                "--expected-binding-sha256", args.expected_binding_sha256,
                "--execution-release", args.execution_release,
                "--execution-mode", args.execution_mode,
            ]
            for option, value in (
                ("--b12-qualification-binding", args.b12_qualification_binding),
                ("--expected-b12-binding-sha256", args.expected_b12_binding_sha256),
                ("--b12-authority-binding", args.b12_authority_binding),
                ("--expected-b12-authority-sha256", args.expected_b12_authority_sha256),
            ):
                if value is not None:
                    command.extend([option, value])
            env = os.environ.copy()
            env.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                        "PYTHONDONTWRITEBYTECODE": "1"})
            completed = run_with_process_watchdog(
                [*command, "--supervised-child"], timeout_seconds=60.0,
                work_root=work_root, campaign_id=args.campaign_id, env=env,
            )
            log_root = Path(args.work_root).parent
            log_root.mkdir(parents=True, exist_ok=True)
            log_paths = _r221_execution_log_paths(log_root, args.expected_binding_sha256, op06=args.campaign_id == "vip-op06-b12")
            for log_path, content in zip(log_paths, (completed.stdout, completed.stderr), strict=True):
                if log_path.exists() or log_path.is_symlink():
                    raise ValueError("R221_EXECUTION_LOG_ALREADY_EXISTS")
                log_path.write_text(content, encoding="utf-8")
            if completed.stdout:
                print(completed.stdout, end="")
            if completed.stderr:
                print(completed.stderr, end="", file=sys.stderr)
            return int(completed.returncode)
        return _run_direct_modality_attempt(args)

    if not args.supervised_child:
        cmd = [
            sys.executable,
            "-m",
            "vip_fvs.eg2_qualification",
            "--supervised-child",
            "--model-root",
            args.model_root,
            "--work-root",
            args.work_root,
            "--campaign-id",
            args.campaign_id,
            "--timeout-seconds",
            str(args.timeout_seconds),
        ]
        completed = run_with_process_watchdog(
            cmd,
            timeout_seconds=float(args.timeout_seconds),
            work_root=work_root,
            campaign_id=args.campaign_id,
        )
        if completed.stdout:
            print(completed.stdout, end="")
        if completed.stderr:
            print(completed.stderr, end="", file=sys.stderr)
        return int(completed.returncode)

    start_t = time.monotonic()
    processor_obs: list[dict[str, object]] = []

    def _png_bytes(image: Image.Image) -> bytes:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        return buf.getvalue()

    img = Image.new("RGB", (224, 224), color=(128, 64, 32))
    img_bytes = _png_bytes(img)

    frame_list: list[OrderedVideoFrame] = []
    frame_digests: list[str] = []
    for i in range(4):
        frame_img = Image.new("RGB", (224, 224), color=(i * 20, 40, 80))
        frame_sha = hashlib.sha256(_png_bytes(frame_img)).hexdigest()
        frame_digests.append(frame_sha)
        frame_list.append(OrderedVideoFrame(f"f{i}", i * 1000, frame_sha, frame_img))
    video_seq_sha = hashlib.sha256(
        json.dumps(frame_digests, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    window = OrderedVideoWindow(
        source_sha256=video_seq_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase_num=1,
        timebase_den=1000,
        construction_id="real-eg2-window-v1",
        sampling_policy_id="real-eg2-sampling-v1",
        sampling_policy_version=1,
        frames=tuple(frame_list),
    )
    inventory_box: list[dict[str, object]] = []

    def _verify():
        inv = verify_eg2_artifact_inventory(args.model_root)
        inventory_box.extend(inv)
        return inv

    def _load():
        inv_sha = hashlib.sha256(
            json.dumps(inventory_box, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return load_controlled_local_eg2_runtime(
            model_root=args.model_root,
            model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            weights_sha256="197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
            processor_digest="168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
            processor_observations_out=processor_obs,
            artifact_inventory_sha256=inv_sha,
        )

    receipt = run_bounded_eg2_qualification(
        campaign_id=args.campaign_id,
        work_root=work_root,
        artifact_verifier=_verify,
        loader=_load,
        queries=("arabesque", "pirouette"),
        images=(img,),
        image_bytes=img_bytes,
        windows=(window,),
        processor_observer=lambda: processor_obs,
        resource_sampler=lambda: sample_local_mps_resources(start_t, work_root),
        limits=EG2ResourceLimits(),
    )
    out_path = work_root / "eg2_qualification_receipt.json"
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
