"""Bounded qualification execution, failure receipts, and process watchdog for EG2."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import threading

from ._eg2_qualification_persistence import (
    _accounted_text_embed,
    _exercise_provisional_persistence_and_retrieval,
)
from ._eg2_qualification_types import _vector_commitment
from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoWindow,
)


def _validate_direct_modality_precall(
    precall_binding: object,
    expected_binding_digest: str | None,
    expected_binding_values: dict[str, object] | None,
    precomputed_index_identities: tuple[object, object, object] | None,
) -> None:
    from .eg2_candidate_identity import (
        EG2CandidatePrecallBinding,
        validate_qualification_candidate,
    )

    if (
        type(precall_binding) is not EG2CandidatePrecallBinding
        or precomputed_index_identities is None
        or not isinstance(expected_binding_values, dict)
    ):
        raise ValueError("EG2_PRECALL_BINDING_OR_INDEX_IDENTITIES_REQUIRED")
    point_spec, _video_spec, video_identity = precomputed_index_identities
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


@contextmanager
def _wall_clock_itimer(max_wall_clock_seconds: float) -> Iterator[None]:
    using_itimer = threading.current_thread() is threading.main_thread() and hasattr(signal, "setitimer")
    old_handler = None
    if using_itimer:
        def _timeout_handler(_signum, _frame):
            raise TimeoutError("EG2_WALL_CLOCK_WATCHDOG_EXPIRED")

        old_handler = signal.signal(signal.SIGALRM, _timeout_handler)
        signal.setitimer(signal.ITIMER_REAL, float(max_wall_clock_seconds))
    try:
        yield
    finally:
        if using_itimer:
            signal.setitimer(signal.ITIMER_REAL, 0.0)
            if old_handler is not None:
                signal.signal(signal.SIGALRM, old_handler)


def _resolve_image_bytes(image_bytes: bytes | None, image_list: tuple[object, ...]) -> bytes:
    if image_bytes is not None:
        return bytes(image_bytes)
    if isinstance(image_list[0], (bytes, bytearray)):
        return bytes(image_list[0])
    return b"\x89PNG\r\n\x1a\n"


def _write_qualification_failure_receipt(
    work_root: Path,
    session: EG2QualificationSession,
    exc: Exception,
    failure_ctx: Mapping[str, object],
) -> None:
    evidence_accumulator = failure_ctx["evidence_accumulator"]
    failure_receipt = session.build_failure_receipt(
        error_message=str(exc) or type(exc).__name__,
        processor_observations=tuple(failure_ctx["processor_observer"]()),
        model_entry_observations=tuple(failure_ctx["model_entry_observations"]),
        persistence_evidence=(evidence_accumulator["persistence_evidence"] or failure_ctx["persistence_ev"]),
        retrieval_evidence=(evidence_accumulator["retrieval_evidence"] or failure_ctx["retrieval_ev"]),
        operation_embedding_evidence=failure_ctx["operation_embedding_evidence"],
        query_vector_artifacts=evidence_accumulator["query_vector_artifacts"],
        completed_stages=evidence_accumulator["completed_stages"],
        qualification_predicates=getattr(session, "last_qualification_predicates", {}),
    )
    precall_binding = failure_ctx["precall_binding"]
    if precall_binding is not None:
        precomputed = failure_ctx["precomputed_index_identities"]
        failure_receipt.update({
            "schema_id": "vip07.real-eg2-direct-modality-failure-receipt.v2",
            "operational_scope": "SYNTHETIC_ONLY",
            "candidate_binding_sha256": precall_binding.sha256,
            "expected_index_identities": {
                "point_generation_id": precomputed[0].generation_id,
                "video_generation_id": precomputed[2].video_generation_id,
                "video_revision_id": precomputed[2].video_revision_id,
            },
        })
    (work_root / "eg2_failure_receipt.json").write_text(
        json.dumps(failure_receipt, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _verify_loaded_profile_binding(
    point_runtime: object,
    video_runtime: object,
    expected_binding_values: Mapping[str, object],
) -> None:
    point_match = point_runtime.profile.profile_fingerprint == expected_binding_values.get("point_profile_fingerprint")
    video_match = video_runtime.profile.profile_fingerprint == expected_binding_values.get("video_profile_fingerprint")
    if not (point_match and video_match):
        raise ValueError("EG2_LOADED_PROFILE_BINDING_MISMATCH")


def _run_preflight_embeddings(
    session: EG2QualificationSession,
    resource_sampler: Callable[[], EG2ResourceSnapshot],
    runtimes: tuple[object, object],
    inputs: Mapping[str, object],
) -> tuple[tuple[str, ...], bytes, object, tuple[OrderedVideoWindow, ...], object]:
    point_runtime, video_runtime = runtimes
    operation_embedding_evidence: dict[str, object] = inputs["operation_embedding_evidence"]  # type: ignore[assignment]
    query_list = tuple(inputs["queries"])  # type: ignore[arg-type]
    if not query_list or any(not isinstance(q, str) or not q.strip() for q in query_list):
        session.record_pre_invoke_refusal("text", reason="EG2_QUERY_TEXT_INVALID")
        raise ValueError("EG2_QUERY_TEXT_INVALID")

    initial_text_vectors = _accounted_text_embed(session, resource_sampler, point_runtime, query_list)
    operation_embedding_evidence["initial_text"] = {
        **_vector_commitment(initial_text_vectors),
        "profile_fingerprint": point_runtime.profile.profile_fingerprint,
    }

    image_list = tuple(inputs["images"])  # type: ignore[arg-type]
    resolved_image_bytes = _resolve_image_bytes(inputs["image_bytes"], image_list)  # type: ignore[arg-type]
    image_vectors = session.execute_operation(
        "image",
        len(image_list),
        lambda: point_runtime.embed_images(image_list),
        evidence_scope="preflight",
    )
    operation_embedding_evidence["image"] = {
        **_vector_commitment(image_vectors),
        "profile_fingerprint": point_runtime.profile.profile_fingerprint,
    }
    session.check_resources(resource_sampler())

    window_list = tuple(inputs["windows"])  # type: ignore[arg-type]
    video_batch = session.execute_operation(
        "video",
        len(window_list),
        lambda: video_runtime.encode_video_windows(window_list),
        retained_frame_count=sum(len(w.frames) for w in window_list),
        evidence_scope="preflight",
    )
    operation_embedding_evidence["video"] = {
        **_vector_commitment(video_batch.vectors),
        "profile_fingerprint": video_runtime.profile.profile_fingerprint,
    }
    session.check_resources(resource_sampler())
    return query_list, resolved_image_bytes, image_vectors, window_list, video_batch


def _execute_bounded_qualification_body(
    session: EG2QualificationSession,
    work_root: Path,
    run_cfg: Mapping[str, object],
    evidence_accumulator: dict[str, object],
    operation_embedding_evidence: dict[str, object],
) -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
    resource_sampler = run_cfg["resource_sampler"]
    direct_modality = bool(run_cfg["direct_modality"])
    session.check_resources(resource_sampler())
    artifact_inventory = list(run_cfg["artifact_verifier"]())
    session.check_resources(resource_sampler())
    point_runtime, video_runtime = session.execute_model_load(run_cfg["loader"])
    if direct_modality:
        _verify_loaded_profile_binding(point_runtime, video_runtime, run_cfg["expected_binding_values"])

    query_list, resolved_image_bytes, image_vectors, window_list, video_batch = _run_preflight_embeddings(
        session,
        resource_sampler,
        (point_runtime, video_runtime),
        {
            "queries": run_cfg["queries"],
            "images": run_cfg["images"],
            "image_bytes": run_cfg["image_bytes"],
            "windows": run_cfg["windows"],
            "operation_embedding_evidence": operation_embedding_evidence,
        },
    )

    precomputed = run_cfg["precomputed_index_identities"]
    point_spec_ov, video_spec_ov, vid_id_ov = precomputed if direct_modality else (None, None, None)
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
        allow_nonqualifying_test_double=bool(run_cfg["allow_nonqualifying_test_double"]),
        point_generation_id=run_cfg["expected_point_generation_id"],
        video_revision_id=run_cfg["expected_video_revision_id"],
        point_spec_override=point_spec_ov,
        video_spec_override=video_spec_ov,
        expected_video_generation_id=(vid_id_ov.video_generation_id if vid_id_ov else None),
        expected_video_space_id=(vid_id_ov.video_space_id if vid_id_ov else None),
        evidence_accumulator=evidence_accumulator,
    )
    session.check_resources(resource_sampler())

    precall_binding = run_cfg["precall_binding"]
    receipt = session.build_qualification_receipt(
        runtime=point_runtime,
        video_runtime=video_runtime,
        artifact_inventory=artifact_inventory,
        processor_observations=list(run_cfg["processor_observer"]()),
        persistence_evidence=persistence_ev,
        retrieval_evidence=retrieval_ev,
        operation_embedding_evidence=operation_embedding_evidence,
        query_vector_artifacts=evidence_accumulator["query_vector_artifacts"],
        completed_stages=evidence_accumulator["completed_stages"],
        allow_nonqualifying_test_double=bool(run_cfg["allow_nonqualifying_test_double"]),
        candidate_binding_sha256=(precall_binding.sha256 if direct_modality else None),
        expected_point_generation_id=(point_spec_ov.generation_id if point_spec_ov else None),
        expected_video_generation_id=(vid_id_ov.video_generation_id if vid_id_ov else None),
        expected_video_revision_id=(vid_id_ov.video_revision_id if vid_id_ov else None),
        model_entry_observations=run_cfg["model_entry_observations"],
    )
    return receipt, persistence_ev, retrieval_ev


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
        _validate_direct_modality_precall(
            precall_binding,
            expected_binding_digest,
            expected_binding_values,
            precomputed_index_identities,
        )
    work_root.mkdir(parents=True, exist_ok=False)

    active_limits = limits or EG2ResourceLimits()
    session = EG2QualificationSession(active_limits, campaign_id=campaign_id)
    operation_embedding_evidence: dict[str, object] = {}
    evidence_accumulator: dict[str, object] = {
        "persistence_evidence": {},
        "retrieval_evidence": {},
        "query_vector_artifacts": [],
        "completed_stages": {},
    }
    run_cfg: dict[str, object] = {
        "artifact_verifier": artifact_verifier,
        "loader": loader,
        "queries": queries,
        "images": images,
        "windows": windows,
        "processor_observer": processor_observer,
        "resource_sampler": resource_sampler,
        "allow_nonqualifying_test_double": allow_nonqualifying_test_double,
        "image_bytes": image_bytes,
        "expected_point_generation_id": expected_point_generation_id,
        "expected_video_revision_id": expected_video_revision_id,
        "precall_binding": precall_binding,
        "expected_binding_values": expected_binding_values,
        "precomputed_index_identities": precomputed_index_identities,
        "model_entry_observations": model_entry_observations,
        "direct_modality": direct_modality,
    }

    with _wall_clock_itimer(active_limits.max_wall_clock_seconds):
        try:
            receipt, _persistence_ev, _retrieval_ev = _execute_bounded_qualification_body(
                session, work_root, run_cfg, evidence_accumulator, operation_embedding_evidence,
            )
            return receipt
        except Exception as exc:
            _write_qualification_failure_receipt(
                work_root,
                session,
                exc,
                {
                    "processor_observer": processor_observer,
                    "model_entry_observations": model_entry_observations,
                    "evidence_accumulator": evidence_accumulator,
                    "persistence_ev": None,
                    "retrieval_ev": None,
                    "operation_embedding_evidence": operation_embedding_evidence,
                    "precall_binding": precall_binding,
                    "precomputed_index_identities": precomputed_index_identities,
                },
            )
            raise


def _validate_watchdog_timeout(timeout_seconds: float) -> float:
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
        raise ValueError("EG2_WATCHDOG_TIMEOUT_INVALID")
    bounded_timeout = float(timeout_seconds)
    if not math.isfinite(bounded_timeout) or bounded_timeout <= 0:
        raise ValueError("EG2_WATCHDOG_TIMEOUT_INVALID")
    return bounded_timeout


def _terminate_timed_out_process(proc: subprocess.Popen[str]) -> None:
    if os.name == "posix":
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        proc.kill()
    proc.wait(timeout=2)


def _encode_partial_stream(chunk: str | bytes | None) -> bytes:
    if isinstance(chunk, str):
        return chunk.encode("utf-8", errors="replace")
    return chunk or b""


def _record_watchdog_timeout(
    exc: subprocess.TimeoutExpired,
    work_root: Path,
    campaign_id: str,
    bounded_timeout: float,
) -> None:
    work_root.mkdir(parents=True, exist_ok=True)
    (work_root / "stdout.partial.log").write_bytes(_encode_partial_stream(exc.stdout))
    (work_root / "stderr.partial.log").write_bytes(_encode_partial_stream(exc.stderr))
    (work_root / "eg2_failure_receipt.json").write_text(
        json.dumps(
            {
                "schema_id": "vip07.real-eg2-failure-receipt.v1",
                "campaign_id": campaign_id,
                "terminal_stopped": True,
                "stop_reason": "EG2_WATCHDOG_PROCESS_TIMEOUT",
                "timeout_seconds": bounded_timeout,
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )


def run_with_process_watchdog(
    command: Sequence[str],
    *,
    timeout_seconds: float,
    work_root: Path,
    campaign_id: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Supervise a single qualification subprocess with an external wall-clock timeout."""
    bounded_timeout = _validate_watchdog_timeout(timeout_seconds)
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
        stdout, stderr = proc.communicate(timeout=bounded_timeout)
    except subprocess.TimeoutExpired as exc:
        _terminate_timed_out_process(proc)
        _record_watchdog_timeout(exc, work_root, campaign_id, bounded_timeout)
        raise TimeoutError("EG2_WATCHDOG_PROCESS_TIMEOUT") from exc
    return subprocess.CompletedProcess(list(command), proc.returncode, stdout, stderr)
