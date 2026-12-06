"""Dedicated bounded P1.3 EmbeddingGemma 2 qualification harness.

Orchestrates preflight artifact verification, controlled single model load,
per-operation resource enforcement, text/image/video inference, provisional
point and video persistence/retrieval, and incompatible-identity refusal.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoWindow,
)


@dataclass(frozen=True)
class EG2ArtifactInventoryItem:
    path: str
    expected_sha256: str | None
    observed_sha256: str
    matched_prior_commitment: bool
    upstream_authenticity_established: bool = False


def _exercise_provisional_persistence_and_retrieval(
    *,
    work_root: Path,
    point_runtime: object,
    video_runtime: object,
    windows: Sequence[OrderedVideoWindow],
    image_vectors: np.ndarray,
    video_vectors: np.ndarray,
    query: str,
) -> tuple[dict[str, object], dict[str, object]]:
    from persistent_local_index.model_space import SemanticSpace, build_generation_spec
    from persistent_local_index.storage import (
        PersistedSample,
        _V2_WRITE_PERMIT,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation,
        VideoBuildSpec,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        read_admitted_video_revision,
        record_provisional_real_eg2_qualification,
        resume_video_finalization,
        temporal_binding_sha256,
        video_revision_paths,
    )
    from .eg2_runtime import ProcessorReceipt, ordered_video_window_fingerprint
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .video_retrieval import rank_provisional_real_eg2_video_windows

    # 1. Provisional POINT persistence + compatible retrieval
    pt_profile = point_runtime.profile
    pt_space = SemanticSpace(
        model_identity=pt_profile.model_identity,
        frozen_revision=pt_profile.model_revision,
        weights_sha256=pt_profile.weights_sha256,
        processor_digest=pt_profile.processor_digest,
        image_preprocessing_digest=hashlib.sha256(pt_profile.preprocessing_id.encode("utf-8")).hexdigest(),
        text_preprocessing_contract=pt_profile.prompt_name,
        embedding_dim=pt_profile.dimension,
        dtype="float32",
        normalization=pt_profile.normalization,
    )
    pt_spec = build_generation_spec(pt_space)
    pt_index_root = work_root / "point_index"
    pt_paths = open_or_create_generation(pt_index_root, pt_spec)
    pt_conn = connect_db(pt_paths)
    try:
        frame_file = work_root / "f.png"
        frame_file.write_bytes(b"synthetic")
        append_source_segment(
            pt_paths,
            pt_conn,
            source_sha256="e" * 64,
            source_metadata={"source_revision": None, "size_bytes": 1, "stream_index": 0, "codec": "synthetic", "width": 224, "height": 224, "timebase_num": 1, "timebase_den": 30, "duration_seconds": 1.0},
            samples=[PersistedSample(10, 1, 30, 10 / 30, "00:00:00.333", frame_file)],
            normalized_vectors=image_vectors[:1],
            expected_dim=pt_profile.dimension,
            stream_index=0,
        )
        pt_conn.execute(
            "INSERT INTO source_locations (path,source_sha256,last_observed_size,last_observed_mtime_ns,last_observed_at) "
            "VALUES (?,?,?,?,?)",
            (str(frame_file), "e" * 64, frame_file.stat().st_size, frame_file.stat().st_mtime_ns, "2026-12-06T00:00:00Z"),
        )
        pt_conn.commit()
    finally:
        pt_conn.close()
    pt_engine = PersistentLocalSemanticIndexEngine()
    pt_hits = pt_engine.query(pt_index_root, pt_spec, [query], point_runtime.embed_texts, top_k=1)

    # 2. Provisional VIDEO_WINDOW persistence + retrieval + synthetic isolation refusal
    vid_profile = video_runtime.profile
    w0 = windows[0]
    wf = ordered_video_window_fingerprint(w0)
    tb = temporal_binding_sha256(
        window_fingerprint=wf,
        occurrence_id="occ-p13",
        source_revision_id="rev-p13",
        source_sha256=w0.source_sha256,
        authorization_ref="p13-qual",
        stream_index=w0.stream_index,
        start_pts=w0.start_pts,
        end_pts_exclusive=w0.end_pts_exclusive,
        timebase_num=w0.timebase_num,
        timebase_den=w0.timebase_den,
    )
    vid_spec = VideoBuildSpec(
        runtime_identity=vid_profile.profile_fingerprint,
        space={
            "schema_id": "vip07.video-space.v1",
            "representation_kind": "VIDEO_WINDOW",
            "model_identity": vid_profile.model_identity,
            "processor_identity": vid_profile.processor_identity,
            "encoder_contract_id": vid_profile.encoder_contract_id,
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": vid_profile.dimension,
            "dtype": vid_profile.dtype,
            "normalization_tolerance": vid_profile.normalization_tolerance,
        },
        policy={
            "schema_id": "vip07.video-policy.v1",
            "window_construction_id": vid_profile.window_construction_id,
            "sampling_policy_id": vid_profile.sampling_policy_id,
            "sampling_policy_version": vid_profile.sampling_policy_version,
            "preprocessing_id": vid_profile.preprocessing_id,
            "stream_selection_policy_id": vid_profile.stream_selection_policy_id,
            "source_time_policy_id": vid_profile.source_time_policy_id,
        },
        declared_inventory=[{"inventory_ordinal": 0, "occurrence_id": "occ-p13", "source_revision_id": "rev-p13", "source_sha256": w0.source_sha256, "authorization_ref": "p13-qual"}],
        expected_coverage=[{"expected_ordinal": 0, "window_fingerprint": wf, "source_sha256": w0.source_sha256, "stream_index": w0.stream_index, "start_pts": w0.start_pts, "end_pts_exclusive": w0.end_pts_exclusive, "timebase_num": w0.timebase_num, "timebase_den": w0.timebase_den, "construction_id": vid_profile.window_construction_id, "sampling_policy_id": vid_profile.sampling_policy_id, "sampling_policy_version": vid_profile.sampling_policy_version, "occurrence_bindings": [{"occurrence_id": "occ-p13", "source_revision_id": "rev-p13", "authorization_ref": "p13-qual", "temporal_binding_sha256": tb}]}],
        qualification_mode="REAL_EG2",
    )
    vid_identity = build_video_identity(vid_spec)
    vid_paths = video_revision_paths(work_root / "video_index", vid_identity.video_generation_id, vid_identity.video_revision_id)
    receipt_obj = ProcessorReceipt(
        window_fingerprint=vid_spec.expected_coverage[0]["window_fingerprint"],
        frame_ids=tuple(f.frame_id for f in w0.frames),
        decoded_input_sha256s=tuple(f.decoded_input_sha256 for f in w0.frames),
        retained_frame_count=len(w0.frames),
        output_frame_ids=tuple(f.frame_id for f in w0.frames),
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    with open_video_revision(vid_paths, vid_identity, create=True) as store:
        append_video_window(
            store,
            w0,
            receipt_obj,
            vid_spec.expected_coverage[0]["occurrence_bindings"],
            video_vectors[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(vid_paths, vid_identity)
    _, prov_digest = record_provisional_real_eg2_qualification(vid_paths, seal, trusted_authorization_ref="p13-qual")
    prov_trust = AdmissionTrustExpectation(
        video_generation_id=vid_identity.video_generation_id,
        video_revision_id=vid_identity.video_revision_id,
        admission_receipt_sha256=prov_digest,
        provisional_qualification=True,
        expected_qualification_mode="REAL_EG2",
    )
    vid_result = rank_provisional_real_eg2_video_windows(
        vid_paths, vid_identity.video_generation_id, vid_identity.video_revision_id, prov_trust, video_runtime, query, top_k=1
    )

    synthetic_refused = False
    try:
        read_admitted_video_revision(
            vid_paths,
            AdmissionTrustExpectation(vid_identity.video_generation_id, vid_identity.video_revision_id, prov_digest),
        )
    except ValueError:
        synthetic_refused = True

    persistence_ev = {
        "point_generation_id": pt_spec.generation_id,
        "video_generation_id": vid_identity.video_generation_id,
        "video_revision_id": vid_identity.video_revision_id,
        "video_seal_sha256": seal.get("sqlite_file_sha256"),
        "provisional_receipt_sha256": prov_digest,
    }
    retrieval_ev = {
        "point_hit_count": len(pt_hits),
        "video_hit_count": len(vid_result.hits),
        "incompatible_synthetic_read_refused": synthetic_refused,
    }
    return persistence_ev, retrieval_ev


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
) -> dict[str, object]:
    """Execute the complete bounded P1.3 qualification campaign."""
    session = EG2QualificationSession(limits or EG2ResourceLimits(), campaign_id=campaign_id)
    session.check_resources(resource_sampler())
    artifact_inventory = list(artifact_verifier())
    session.check_resources(resource_sampler())
    point_runtime, video_runtime = session.execute_model_load(loader)

    query_list = tuple(queries)
    if not query_list or any(not isinstance(q, str) or not q.strip() for q in query_list):
        session.record_pre_invoke_refusal("text", reason="EG2_QUERY_TEXT_INVALID")
        raise ValueError("EG2_QUERY_TEXT_INVALID")

    session.check_resources(resource_sampler())
    session.execute_operation("text", len(query_list), lambda: point_runtime.embed_texts(query_list))
    session.check_resources(resource_sampler())

    image_list = tuple(images)
    image_vectors = session.execute_operation(
        "image",
        len(image_list),
        lambda: point_runtime.embed_images(image_list),
        evidence_scope="preflight",
    )
    session.check_resources(resource_sampler())

    window_list = tuple(windows)
    video_batch = session.execute_operation(
        "video",
        len(window_list),
        lambda: video_runtime.encode_video_windows(window_list),
        retained_frame_count=sum(len(w.frames) for w in window_list),
        evidence_scope="preflight",
    )
    session.check_resources(resource_sampler())

    persistence_ev, retrieval_ev = _exercise_provisional_persistence_and_retrieval(
        work_root=work_root,
        point_runtime=point_runtime,
        video_runtime=video_runtime,
        windows=window_list,
        image_vectors=image_vectors,
        video_vectors=video_batch.vectors,
        query=query_list[0],
    )
    session.check_resources(resource_sampler())

    return session.build_qualification_receipt(
        runtime=point_runtime,
        video_runtime=video_runtime,
        artifact_inventory=artifact_inventory,
        processor_observations=list(processor_observer()),
        persistence_evidence=persistence_ev,
        retrieval_evidence=retrieval_ev,
    )


def _main() -> int:
    import argparse
    from PIL import Image
    from .eg2_model_loader import (
        load_controlled_local_eg2_runtime,
        sample_local_mps_resources,
        verify_eg2_artifact_inventory,
    )
    from .eg2_runtime import OrderedVideoFrame

    parser = argparse.ArgumentParser(description="Bounded P1.3 EmbeddingGemma 2 Qualification")
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--campaign-id", default="vip07-p13-eg2-campaign-1")
    args = parser.parse_args()

    work_root = Path(args.work_root)
    work_root.mkdir(parents=True, exist_ok=True)
    start_t = time.monotonic()
    processor_obs: list[dict[str, object]] = []
    img = Image.new("RGB", (224, 224), color=(128, 64, 32))
    frames = tuple(
        OrderedVideoFrame(f"f{i}", i * 1000, "a" * 64, Image.new("RGB", (224, 224), color=(i * 20, 40, 80)))
        for i in range(4)
    )
    window = OrderedVideoWindow(
        source_sha256="b" * 64,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase_num=1,
        timebase_den=1000,
        construction_id="real-eg2-window-v1",
        sampling_policy_id="real-eg2-sampling-v1",
        sampling_policy_version=1,
        frames=frames,
    )
    receipt = run_bounded_eg2_qualification(
        campaign_id=args.campaign_id,
        work_root=work_root,
        artifact_verifier=lambda: verify_eg2_artifact_inventory(args.model_root),
        loader=lambda: load_controlled_local_eg2_runtime(
            model_root=args.model_root,
            model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            weights_sha256="197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
            processor_digest="168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
            processor_observations_out=processor_obs,
        ),
        queries=("arabesque", "pirouette"),
        images=(img,),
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
