"""Dedicated bounded P1.3 EmbeddingGemma 2 qualification harness.

Orchestrates preflight artifact verification, controlled single model load,
per-operation resource enforcement, text/image/video inference, provisional
point and video persistence/retrieval, and incompatible-identity refusal.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
import hashlib
import io
import json
import math
from pathlib import Path
import signal
import subprocess
import threading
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
) -> tuple[dict[str, object], dict[str, object]]:
    from persistent_local_index.model_space import SemanticSpace, build_generation_spec
    from persistent_local_index.storage import (
        PersistedSample,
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
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .video_retrieval import rank_provisional_real_eg2_video_windows

    img_sha = hashlib.sha256(image_bytes).hexdigest()

    # 1. Provisional POINT persistence + session-accounted retrieval
    pt_profile = point_runtime.profile
    pt_space = SemanticSpace(
        model_identity=pt_profile.model_identity,
        frozen_revision=pt_profile.model_revision,
        weights_sha256=pt_profile.weights_sha256,
        processor_digest=pt_profile.processor_digest,
        image_preprocessing_digest=pt_profile.profile_fingerprint,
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

    def _accounted_point_embed(texts: Sequence[str]) -> np.ndarray:
        vals = tuple(texts)
        session.check_resources(resource_sampler())
        vecs = session.execute_operation("text", len(vals), lambda: point_runtime.embed_texts(vals))
        session.check_resources(resource_sampler())
        return vecs

    pt_engine = PersistentLocalSemanticIndexEngine()
    pt_hits_map = pt_engine.query(pt_index_root, pt_spec, [query], _accounted_point_embed, top_k=1)
    pt_candidates = pt_hits_map.get(query, ())
    if not pt_candidates:
        raise ValueError("REAL_EG2_POINT_RETRIEVAL_EMPTY")
    if pt_candidates[0].source_sha256 != img_sha or not math.isfinite(pt_candidates[0].score):
        raise ValueError("REAL_EG2_POINT_RETRIEVAL_IDENTITY_INVALID")

    # 2. Provisional VIDEO_WINDOW persistence + session-accounted retrieval + specific refusals
    vid_profile = video_runtime.profile
    w0 = windows[0]
    wf = w0.frames and video_batch.receipts[0].window_fingerprint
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
    if top_hit.window_fingerprint != wf or not math.isfinite(top_hit.score):
        raise ValueError("REAL_EG2_VIDEO_RETRIEVAL_IDENTITY_INVALID")

    synthetic_refused = False
    try:
        read_admitted_video_revision(
            vid_paths,
            AdmissionTrustExpectation(vid_identity.video_generation_id, vid_identity.video_revision_id, prov_digest),
        )
    except ValueError as exc:
        if "VIDEO_SEAL_RECEIPT_INVALID" in str(exc) or "VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED" in str(exc):
            synthetic_refused = True

    profile_refused = False
    try:
        wrong_profile = replace(vid_profile, profile_id="wrong-profile-id")
        wrong_rt = replace(video_runtime, profile=wrong_profile)
        rank_provisional_real_eg2_video_windows(
            vid_paths,
            vid_identity.video_generation_id,
            vid_identity.video_revision_id,
            prov_trust,
            wrong_rt,
            query,
            top_k=1,
            query_vector=vid_query_vec,
            allow_test_double_for_model_free_harness=allow_nonqualifying_test_double,
        )
    except ValueError as exc:
        if "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE" in str(exc):
            profile_refused = True

    persistence_ev = {
        "point_generation_id": pt_spec.generation_id,
        "point_profile_fingerprint": pt_profile.profile_fingerprint,
        "point_source_sha256": img_sha,
        "video_generation_id": vid_identity.video_generation_id,
        "video_revision_id": vid_identity.video_revision_id,
        "video_profile_fingerprint": vid_profile.profile_fingerprint,
        "video_source_kind": "synthetic_ordered_frame_sequence",
        "video_sqlite_file_sha256": seal.get("sqlite_file_sha256"),
        "video_seal_receipt_sha256": hashlib.sha256(vid_paths.seal_receipt.read_bytes()).hexdigest(),
        "provisional_receipt_sha256": prov_digest,
    }
    retrieval_ev = {
        "point_hit_count": len(pt_candidates),
        "point_top_score": float(pt_candidates[0].score),
        "video_hit_count": len(vid_result.hits),
        "video_top_score": float(top_hit.score),
        "incompatible_synthetic_read_refused": synthetic_refused,
        "incompatible_profile_read_refused": profile_refused,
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
    allow_nonqualifying_test_double: bool = False,
    image_bytes: bytes | None = None,
) -> dict[str, object]:
    """Execute the complete bounded P1.3 qualification campaign."""
    work_root = Path(work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")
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

    try:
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
        )
        session.check_resources(resource_sampler())

        return session.build_qualification_receipt(
            runtime=point_runtime,
            video_runtime=video_runtime,
            artifact_inventory=artifact_inventory,
            processor_observations=list(processor_observer()),
            persistence_evidence=persistence_ev,
            retrieval_evidence=retrieval_ev,
            allow_nonqualifying_test_double=allow_nonqualifying_test_double,
        )
    except Exception as exc:
        failure_receipt = session.build_failure_receipt(error_message=str(exc) or type(exc).__name__)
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
    work_root = Path(work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")
    proc = subprocess.Popen(
        list(command),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        stdout, stderr = proc.communicate(timeout=float(timeout_seconds))
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        proc.wait()
        work_root.mkdir(parents=True, exist_ok=True)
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

    parser = argparse.ArgumentParser(description="Bounded P1.3 EmbeddingGemma 2 Qualification")
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--campaign-id", default="vip07-p13-eg2-campaign-1")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--supervised-child", action="store_true")
    args = parser.parse_args()

    work_root = Path(args.work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")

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
