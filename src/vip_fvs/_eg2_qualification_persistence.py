"""Provisional point/video persistence and retrieval verification for EG2."""
from __future__ import annotations

from collections.abc import Callable, Sequence
import hashlib
import math
import os
from pathlib import Path

import numpy as np

from ._eg2_qualification_artifacts import prepare_direct_modality_index_identities
from ._eg2_qualification_probes import _run_negative_refusal_probes
from ._eg2_qualification_types import (
    _PersistenceContext,
    _VideoStageState,
    _vector_commitment,
)
from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceSnapshot,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)


def _accounted_text_embed(
    session: EG2QualificationSession,
    resource_sampler: Callable[[], EG2ResourceSnapshot],
    runtime: object,
    texts: Sequence[str],
) -> np.ndarray:
    vals = tuple(texts)
    session.check_resources(resource_sampler())
    vecs = session.execute_operation("text", len(vals), lambda: runtime.embed_texts(vals))
    session.check_resources(resource_sampler())
    return vecs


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
        "path": str(artifact_path),
        "format": "raw_little_endian_float32",
        "shape": list(array.shape),
        "dtype": str(array.dtype),
        "profile_fingerprint": profile_fingerprint,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size_bytes": len(raw),
    }


def _write_point_segment_to_db(ctx: _PersistenceContext, pt_paths: object, img_sha: str) -> None:
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
    )

    pt_conn = connect_db(pt_paths)
    try:
        frame_file = ctx.work_root / "f.png"
        frame_file.write_bytes(ctx.image_bytes)
        append_source_segment(
            pt_paths,
            pt_conn,
            source_sha256=img_sha,
            source_metadata={
                "source_revision": None,
                "size_bytes": len(ctx.image_bytes),
                "stream_index": 0,
                "codec": "synthetic",
                "width": 224,
                "height": 224,
                "timebase_num": 1,
                "timebase_den": 30,
                "duration_seconds": 1.0,
            },
            samples=[PersistedSample(10, 1, 30, 10 / 30, "00:00:00.333", frame_file)],
            normalized_vectors=ctx.image_vectors[:1],
            expected_dim=ctx.point_runtime.profile.dimension,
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


def _persist_point_generation(ctx: _PersistenceContext, img_sha: str) -> tuple[object, Path]:
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.storage import open_or_create_generation
    from .local_semantic import semantic_space_for_real_eg2_profile

    pt_profile = ctx.point_runtime.profile
    pt_spec = ctx.point_spec_override or build_generation_spec(semantic_space_for_real_eg2_profile(pt_profile))
    if ctx.point_generation_id is not None and pt_spec.generation_id != ctx.point_generation_id:
        raise ValueError("EG2_PRECALL_POINT_GENERATION_MISMATCH")

    pt_index_root = ctx.work_root / "point_index"
    pt_paths = open_or_create_generation(pt_index_root, pt_spec)
    _write_point_segment_to_db(ctx, pt_paths, img_sha)

    ctx.persistence_ev.update({
        "point_generation_id": pt_spec.generation_id,
        "point_profile_fingerprint": pt_profile.profile_fingerprint,
        "point_source_sha256": img_sha,
        "point_source_revision": None,
        "point_temporal_binding": {
            "stream_index": 0,
            "start_pts": 10,
            "end_pts_exclusive": 11,
            "timebase_num": 1,
            "timebase_den": 30,
        },
    })
    ctx.evidence_accumulator.setdefault("completed_stages", {})["point_persistence"] = True
    return pt_spec, pt_index_root


def _record_point_retrieval_results(
    ctx: _PersistenceContext,
    pt_spec: object,
    img_sha: str,
    pt_candidates: Sequence[object],
) -> None:
    pt_top_hit = pt_candidates[0]
    expected_identity = {
        "source_sha256": img_sha,
        "stream_index": 0,
        "pts": 10,
        "timebase_num": 1,
        "timebase_den": 30,
    }
    observed_identity = {
        "source_sha256": pt_top_hit.source_sha256,
        "stream_index": pt_top_hit.stream_index,
        "pts": pt_top_hit.pts,
        "timebase_num": pt_top_hit.timebase_num,
        "timebase_den": pt_top_hit.timebase_den,
    }
    ctx.retrieval_ev["point_retrieval_identity_check"] = {
        "expected": expected_identity,
        "observed": {**observed_identity, "row_id": pt_top_hit.row_id, "rank": pt_top_hit.rank},
    }
    if observed_identity != expected_identity or not math.isfinite(pt_top_hit.score):
        raise ValueError("REAL_EG2_POINT_RETRIEVAL_IDENTITY_INVALID")

    ctx.retrieval_ev.update({
        "point_hit_count": len(pt_candidates),
        "point_top_score": float(pt_top_hit.score),
        "point_hits": [{
            "source_sha256": hit.source_sha256,
            "rank": hit.rank,
            "score": float(hit.score),
            "row_id": hit.row_id,
            "generation_id": pt_spec.generation_id,
            "source_revision": None,
            "stream_index": hit.stream_index,
            "pts": hit.pts,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
        } for hit in pt_candidates],
    })


def _persist_and_query_point_index(ctx: _PersistenceContext) -> None:
    from .semantic_index import PersistentLocalSemanticIndexEngine

    img_sha = hashlib.sha256(ctx.image_bytes).hexdigest()
    pt_profile = ctx.point_runtime.profile
    pt_spec, pt_index_root = _persist_point_generation(ctx, img_sha)

    point_query_vectors = _accounted_text_embed(ctx.session, ctx.resource_sampler, ctx.point_runtime, [ctx.query])
    point_query_artifact = _persist_query_vector(
        ctx.work_root,
        name="point_query",
        vectors=point_query_vectors,
        profile_fingerprint=pt_profile.profile_fingerprint,
    )
    ctx.evidence_accumulator.setdefault("query_vector_artifacts", []).append(point_query_artifact)
    ctx.retrieval_ev.update({
        "point_query_vector": {
            **_vector_commitment(point_query_vectors),
            "profile_fingerprint": pt_profile.profile_fingerprint,
        },
        "point_query_vector_artifact": point_query_artifact,
    })

    pt_engine = PersistentLocalSemanticIndexEngine()
    pt_hits_map = pt_engine.query(pt_index_root, pt_spec, [ctx.query], lambda _texts: point_query_vectors, top_k=1)
    pt_candidates = pt_hits_map.get(ctx.query, ())
    if not pt_candidates:
        raise ValueError("REAL_EG2_POINT_RETRIEVAL_EMPTY")
    _record_point_retrieval_results(ctx, pt_spec, img_sha, pt_candidates)
    ctx.evidence_accumulator.setdefault("completed_stages", {})["point_retrieval"] = True


def _verify_expected_video_identity_pins(ctx: _PersistenceContext, vid_identity: object) -> None:
    if (
        ctx.expected_video_generation_id is not None
        and vid_identity.video_generation_id != ctx.expected_video_generation_id
    ):
        raise ValueError("EG2_PRECALL_VIDEO_GENERATION_MISMATCH")
    if (
        ctx.expected_video_space_id is not None
        and vid_identity.video_space_id != ctx.expected_video_space_id
    ):
        raise ValueError("EG2_PRECALL_VIDEO_SPACE_MISMATCH")


def _resolve_video_spec_and_identity(ctx: _PersistenceContext, w0: OrderedVideoWindow) -> tuple[object, object, str]:
    from persistent_local_index.video_persistence import build_video_identity

    vid_spec = ctx.video_spec_override
    if vid_spec is None:
        _, vid_spec, _ = prepare_direct_modality_index_identities(
            point_profile=ctx.point_runtime.profile,
            video_profile=ctx.video_runtime.profile,
            window=w0,
            video_revision_id=ctx.video_revision_id or "123e4567-e89b-42d3-a456-426614174000",
        )
    wf = ordered_video_window_fingerprint(w0)
    if not ctx.video_batch.receipts or ctx.video_batch.receipts[0].window_fingerprint != wf:
        raise ValueError("EG2_VIDEO_WINDOW_FINGERPRINT_MISMATCH")
    vid_identity = build_video_identity(vid_spec)
    _verify_expected_video_identity_pins(ctx, vid_identity)
    return vid_spec, vid_identity, wf


def _persist_video_revision(
    ctx: _PersistenceContext, w0: OrderedVideoWindow,
) -> tuple[object, object, str, str]:
    from persistent_local_index.video_persistence import (
        append_video_window,
        begin_video_finalization,
        open_video_revision,
        record_provisional_real_eg2_qualification,
        resume_video_finalization,
        video_revision_paths,
    )

    vid_profile = ctx.video_runtime.profile
    vid_spec, vid_identity, wf = _resolve_video_spec_and_identity(ctx, w0)
    vid_paths = video_revision_paths(
        ctx.work_root / "video_index",
        vid_identity.video_generation_id,
        vid_identity.video_revision_id,
    )
    with open_video_revision(vid_paths, vid_identity, create=True) as store:
        append_video_window(
            store,
            w0,
            ctx.video_batch.receipts[0],
            vid_spec.expected_coverage[0]["occurrence_bindings"],
            ctx.video_batch.vectors[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(vid_paths, vid_identity)
    _, prov_digest = record_provisional_real_eg2_qualification(
        vid_paths, seal, trusted_authorization_ref="p13-qual",
    )
    ctx.persistence_ev.update({
        "video_generation_id": vid_identity.video_generation_id,
        "video_revision_id": vid_identity.video_revision_id,
        "video_space_id": vid_identity.video_space_id,
        "video_profile_fingerprint": vid_profile.profile_fingerprint,
        "video_source_kind": "synthetic_ordered_frame_sequence",
        "video_source_sha256": w0.source_sha256,
        "video_temporal_binding": {
            "stream_index": w0.stream_index,
            "start_pts": w0.start_pts,
            "end_pts_exclusive": w0.end_pts_exclusive,
            "timebase_num": w0.timebase_num,
            "timebase_den": w0.timebase_den,
            "window_fingerprint": wf,
        },
        "video_sqlite_file_sha256": seal.get("sqlite_file_sha256"),
        "video_seal_receipt_sha256": hashlib.sha256(vid_paths.seal_receipt.read_bytes()).hexdigest(),
        "provisional_receipt_sha256": prov_digest,
    })
    ctx.evidence_accumulator.setdefault("completed_stages", {})["video_persistence"] = True
    return vid_identity, vid_paths, wf, prov_digest


def _video_hit_identity_dict(hit: object) -> dict[str, object]:
    return {
        "window_fingerprint": hit.window_fingerprint,
        "generation_id": hit.generation_id,
        "revision_id": hit.revision_id,
        "video_space_id": hit.video_space_id,
        "profile_fingerprint": hit.profile_fingerprint,
        "source_sha256": hit.source_sha256,
        "stream_index": hit.stream_index,
        "start_pts": hit.start_pts,
        "end_pts_exclusive": hit.end_pts_exclusive,
        "timebase_num": hit.timebase_num,
        "timebase_den": hit.timebase_den,
    }


def _record_video_retrieval_results(
    ctx: _PersistenceContext,
    vid_identity: object,
    w0: OrderedVideoWindow,
    wf: str,
    hits: Sequence[object],
) -> None:
    top_hit = hits[0]
    expected_identity = {
        "window_fingerprint": wf,
        "generation_id": vid_identity.video_generation_id,
        "revision_id": vid_identity.video_revision_id,
        "video_space_id": vid_identity.video_space_id,
        "profile_fingerprint": ctx.video_runtime.profile.profile_fingerprint,
        "source_sha256": w0.source_sha256,
        "stream_index": w0.stream_index,
        "start_pts": w0.start_pts,
        "end_pts_exclusive": w0.end_pts_exclusive,
        "timebase_num": w0.timebase_num,
        "timebase_den": w0.timebase_den,
    }
    observed_identity = _video_hit_identity_dict(top_hit)
    ctx.retrieval_ev["video_retrieval_identity_check"] = {
        "expected": expected_identity,
        "observed": {**observed_identity, "vector_row_id": top_hit.vector_row_id, "rank": top_hit.rank},
    }
    if observed_identity != expected_identity or not math.isfinite(top_hit.score):
        raise ValueError("REAL_EG2_VIDEO_RETRIEVAL_IDENTITY_INVALID")

    ctx.retrieval_ev.update({
        "video_hit_count": len(hits),
        "video_top_score": float(top_hit.score),
        "video_hits": [{
            **_video_hit_identity_dict(hit),
            "rank": hit.rank,
            "score": float(hit.score),
            "vector_row_id": hit.vector_row_id,
        } for hit in hits],
    })


def _persist_and_query_video_index(ctx: _PersistenceContext) -> _VideoStageState:
    from persistent_local_index.video_persistence import AdmissionTrustExpectation
    from .video_retrieval import rank_provisional_real_eg2_video_windows

    vid_profile = ctx.video_runtime.profile
    w0 = ctx.windows[0]
    vid_identity, vid_paths, wf, prov_digest = _persist_video_revision(ctx, w0)

    prov_trust = AdmissionTrustExpectation(
        video_generation_id=vid_identity.video_generation_id,
        video_revision_id=vid_identity.video_revision_id,
        admission_receipt_sha256=prov_digest,
        provisional_qualification=True,
        expected_qualification_mode="REAL_EG2",
    )
    vid_query_vec = _accounted_text_embed(ctx.session, ctx.resource_sampler, ctx.video_runtime, [ctx.query])
    video_query_artifact = _persist_query_vector(
        ctx.work_root,
        name="video_window_query",
        vectors=vid_query_vec,
        profile_fingerprint=vid_profile.profile_fingerprint,
    )
    ctx.evidence_accumulator.setdefault("query_vector_artifacts", []).append(video_query_artifact)
    ctx.retrieval_ev.update({
        "video_query_vector": {
            **_vector_commitment(vid_query_vec),
            "profile_fingerprint": vid_profile.profile_fingerprint,
        },
        "video_query_vector_artifact": video_query_artifact,
    })

    vid_result = rank_provisional_real_eg2_video_windows(
        vid_paths,
        vid_identity.video_generation_id,
        vid_identity.video_revision_id,
        prov_trust,
        ctx.video_runtime,
        ctx.query,
        top_k=1,
        query_vector=vid_query_vec,
        allow_test_double_for_model_free_harness=ctx.allow_nonqualifying_test_double,
    )
    if not vid_result.hits:
        raise ValueError("REAL_EG2_VIDEO_RETRIEVAL_EMPTY")
    _record_video_retrieval_results(ctx, vid_identity, w0, wf, vid_result.hits)
    ctx.evidence_accumulator.setdefault("completed_stages", {})["video_retrieval"] = True
    return _VideoStageState(
        vid_identity=vid_identity,
        vid_paths=vid_paths,
        prov_digest=prov_digest,
        prov_trust=prov_trust,
        vid_query_vec=vid_query_vec,
    )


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
    persistence_ev = evidence_accumulator.setdefault("persistence_evidence", {})
    retrieval_ev = evidence_accumulator.setdefault("retrieval_evidence", {})
    if not isinstance(persistence_ev, dict) or not isinstance(retrieval_ev, dict):
        raise ValueError("EG2_EVIDENCE_ACCUMULATOR_INVALID")

    ctx = _PersistenceContext(
        session=session,
        resource_sampler=resource_sampler,
        work_root=work_root,
        point_runtime=point_runtime,
        video_runtime=video_runtime,
        windows=windows,
        image_bytes=image_bytes,
        image_vectors=image_vectors,
        video_batch=video_batch,
        query=query,
        allow_nonqualifying_test_double=allow_nonqualifying_test_double,
        point_generation_id=point_generation_id,
        video_revision_id=video_revision_id,
        point_spec_override=point_spec_override,
        video_spec_override=video_spec_override,
        expected_video_generation_id=expected_video_generation_id,
        expected_video_space_id=expected_video_space_id,
        evidence_accumulator=evidence_accumulator,
        persistence_ev=persistence_ev,
        retrieval_ev=retrieval_ev,
    )
    _persist_and_query_point_index(ctx)
    video_state = _persist_and_query_video_index(ctx)
    _run_negative_refusal_probes(ctx, video_state)
    return persistence_ev, retrieval_ev
