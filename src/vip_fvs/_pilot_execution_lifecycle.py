"""Supervised BUILD-to-RETRIEVAL child lifecycle orchestration for pilot_execution."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
import os
from pathlib import Path
import time
from typing import Any, Callable, Mapping, Sequence

from ._pilot_execution_io import (
    PilotAttemptError,
    _OPERATIONAL_DEADLINE_ENV,
    _mapping_matches,
    _read_checkpoint_json,
    _signed_handoff_payload,
    _valid_digest,
)


@dataclass(frozen=True)
class _ActualPilotLifecycleRequest:
    runtime_startup: Mapping[str, object]
    spec: object
    windows: Sequence[object]
    index_root: str | Path
    query: str
    top_k: int = 10


@dataclass(frozen=True)
class _VerifiedChildAttemptContext:
    startup: dict[str, object]
    release: Any
    directory: Path
    namespace: str
    attempt_id: str
    deadline: float


def _execute_pilot_lifecycle_stages(
    callbacks: tuple[
        Callable[[], object],
        Callable[[object], object],
        Callable[[object, object], object],
        Callable[[object, object, object], object],
        Callable[[object, object, object], object],
        Callable[[object, object, object, object], object],
    ],
    deadline_check: Callable[[], None],
) -> tuple[object, object, object, object, object, object]:
    start_rt, build_seal, verify_out, admit_out, authorize_ret, retrieve_same = callbacks
    deadline_check()
    runtime = start_rt()
    deadline_check()
    build = build_seal(runtime)
    expected_budget = getattr(runtime, "run_budget", object())
    if getattr(build, "runtime", None) is not runtime or getattr(build, "run_budget", None) is not expected_budget:
        raise PilotAttemptError("PILOT_LIFECYCLE_RUNTIME_IDENTITY_CHANGED_AFTER_BUILD")
    deadline_check()
    verified_output = verify_out(runtime, build)
    deadline_check()
    admission = admit_out(runtime, build, verified_output)
    deadline_check()
    retrieval_authority = authorize_ret(runtime, build, admission)
    if getattr(retrieval_authority, "run_budget", None) is not getattr(runtime, "run_budget", object()):
        raise PilotAttemptError("PILOT_LIFECYCLE_BUDGET_CHANGED_BEFORE_RETRIEVAL")
    deadline_check()
    result = retrieve_same(runtime, build, admission, retrieval_authority)
    if getattr(result, "execution_budget", None) is not getattr(runtime, "run_budget", object()):
        raise PilotAttemptError("PILOT_LIFECYCLE_BUDGET_CHANGED_DURING_RETRIEVAL")
    deadline_check()
    return runtime, build, verified_output, admission, retrieval_authority, result


def _read_supervisor_deadline_from_env() -> float:
    try:
        deadline = float(os.environ[_OPERATIONAL_DEADLINE_ENV])
    except (KeyError, TypeError, ValueError) as exc:
        raise PilotAttemptError("OPERATIONAL_SUPERVISOR_DEADLINE_REQUIRED") from exc
    if not math.isfinite(deadline) or deadline <= time.monotonic():
        raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_EXPIRED")
    return deadline


def _extract_verified_operational_release(
    runtime_startup: object,
) -> tuple[dict[str, object], Any]:
    from .pilot_authority import VerifiedPilotOperationalRelease

    if not isinstance(runtime_startup, Mapping):
        raise PilotAttemptError("ACTUAL_PILOT_RUNTIME_STARTUP_INPUTS_REQUIRED")
    startup = dict(runtime_startup)
    release = startup.get("operational_release")
    if type(release) is not VerifiedPilotOperationalRelease or release.test_only:
        raise PilotAttemptError("ACTUAL_PILOT_VERIFIED_RELEASE_REQUIRED")
    if startup.get("execution_mode") != "ACTUAL_PILOT":
        raise PilotAttemptError("ACTUAL_PILOT_VERIFIED_RELEASE_REQUIRED")
    return startup, release


def _attempt_record_matches_release(
    attempt: Mapping[str, object], release: Any, namespace: str, attempt_id: str,
) -> bool:
    bound = attempt.get("operational_reservation")
    if not isinstance(bound, Mapping):
        return False
    payload = release.payload
    bound_expected = {
        "release_sha256": release.digest,
        "reservation_id": payload.get("reservation_id"),
        "workload_sha256": payload.get("workload_sha256"),
        "evidence_namespace": namespace,
    }
    return _mapping_matches(attempt, {"status": "RUNNING", "attempt_id": attempt_id}) and _mapping_matches(bound, bound_expected)


def _prepare_child_attempt_context(req: _ActualPilotLifecycleRequest) -> _VerifiedChildAttemptContext:
    deadline = _read_supervisor_deadline_from_env()
    startup, release = _extract_verified_operational_release(req.runtime_startup)
    namespace, attempt_id = release.payload.get("evidence_namespace"), release.payload.get("attempt_id")
    if type(namespace) is not str or type(attempt_id) is not str:
        raise PilotAttemptError("ACTUAL_PILOT_ATTEMPT_BINDING_INVALID")
    directory = Path(namespace)
    attempt = _read_checkpoint_json(directory / f"{attempt_id}.json")
    if not _attempt_record_matches_release(attempt, release, namespace, attempt_id):
        raise PilotAttemptError("ACTUAL_PILOT_SUPERVISED_ATTEMPT_BINDING_INVALID")
    return _VerifiedChildAttemptContext(startup, release, directory, namespace, attempt_id, deadline)


def _start_qualified_pilot_runtime(ctx: _VerifiedChildAttemptContext) -> Any:
    from .pilot_runtime import PilotRuntime, load_receipt_first_pilot_runtime

    runtime = load_receipt_first_pilot_runtime(**ctx.startup)
    if type(runtime) is not PilotRuntime or runtime.operational_release is not ctx.release:
        raise PilotAttemptError("ACTUAL_PILOT_QUALIFIED_RUNTIME_REQUIRED")
    if runtime.run_budget is not runtime.phase_build_authority.run_budget or runtime.phase_build_authority.test_only:
        raise PilotAttemptError("ACTUAL_PILOT_QUALIFIED_RUNTIME_REQUIRED")
    return runtime


def _is_valid_sealed_pilot_build(runtime: Any, build: Any, obs_cls: type) -> bool:
    if build.runtime is not runtime or build.run_budget is not runtime.run_budget:
        return False
    if build.build_authority is not runtime.phase_build_authority:
        return False
    return type(build.output_observation) is obs_cls and bool(build.execution_checkpoint_sha256)


def _build_and_seal_pilot_stage(req: _ActualPilotLifecycleRequest, runtime: Any) -> Any:
    from .pilot_authority import revalidate_pinned_pilot_build_authority
    from .pilot_index import build_actual_pilot_index
    from .pilot_output_evidence import ObservedPilotBuildOutput

    build = build_actual_pilot_index(
        runtime, req.spec, req.windows, req.index_root,
        authority_revalidator=revalidate_pinned_pilot_build_authority,
    )
    if not _is_valid_sealed_pilot_build(runtime, build, ObservedPilotBuildOutput):
        runtime.run_budget.terminate("ACTUAL_PILOT_BUILD_HANDOFF_INVALID")
        raise PilotAttemptError("ACTUAL_PILOT_BUILD_HANDOFF_INVALID")
    return build


def _verify_output_pilot_stage(
    ctx: _VerifiedChildAttemptContext, runtime: Any, build: Any,
    handoff_reader: Callable[..., tuple[bytes, str]],
) -> Any:
    from .pilot_authority import verify_pinned_pilot_output_attestation

    output_raw, _ = handoff_reader(
        ctx.directory, evidence_namespace=ctx.namespace, attempt_id=ctx.attempt_id,
        kind="output-attestation", deadline_monotonic=ctx.deadline,
    )
    output_payload, output_digest = _signed_handoff_payload(output_raw)
    return verify_pinned_pilot_output_attestation(
        output_raw, expected_digest=output_digest, expected_payload=output_payload,
        operational_release=ctx.release, build_authority=runtime.phase_build_authority,
        observed_output=build.output_observation, now=datetime.now(timezone.utc),
    )


def _is_valid_pilot_admission_handoff(
    admission_receipt: Mapping[str, Any], admission_sha: str, build: Any,
) -> bool:
    expected = {
        "decision": "ACTUAL_PILOT_ONLY_ADMITTED",
        "generation_id": build.identity.video_generation_id,
        "revision_id": build.identity.video_revision_id,
    }
    return _mapping_matches(admission_receipt, expected) and _valid_digest(admission_sha)


def _admit_output_pilot_stage(runtime: Any, build: Any, output_attestation: Any) -> tuple[Any, str, Any]:
    from persistent_local_index.video_persistence import publish_actual_pilot_video_admission
    from .pilot_authority import verify_actual_pilot_operational_authority

    admission_receipt, admission_sha = publish_actual_pilot_video_admission(
        build.paths, build.seal, operational_authorization=output_attestation,
        operational_authority_verifier=verify_actual_pilot_operational_authority,
        output_evidence_sha256=build.output_observation.execution_output_evidence_sha256,
    )
    if not _is_valid_pilot_admission_handoff(admission_receipt, admission_sha, build):
        runtime.run_budget.terminate("ACTUAL_PILOT_ADMISSION_HANDOFF_INVALID")
        raise PilotAttemptError("ACTUAL_PILOT_ADMISSION_HANDOFF_INVALID")
    return admission_receipt, admission_sha, output_attestation


def _retrieval_authority_matches_handoff(
    retrieval_authority: Any, runtime: Any, release: Any, admission_info: tuple[Mapping[str, Any], str],
) -> bool:
    from .pilot_authority import PilotRetrievalAuthority

    admission_receipt, admission_sha = admission_info
    if type(retrieval_authority) is not PilotRetrievalAuthority or retrieval_authority.test_only:
        return False
    if retrieval_authority.build_authority is not runtime.phase_build_authority:
        return False
    if retrieval_authority.run_budget is not runtime.run_budget or retrieval_authority.operational_release is not release:
        return False
    expected = {
        "pilot_admission_receipt_sha256": admission_sha,
        "artifact_inventory": admission_receipt.get("artifact_inventory"),
    }
    return _mapping_matches(retrieval_authority.payload, expected)


def _authorize_retrieval_pilot_stage(
    ctx: _VerifiedChildAttemptContext, runtime: Any, admission: tuple[Any, str, Any],
    handoff_reader: Callable[..., tuple[bytes, str]],
) -> Any:
    from .pilot_authority import verify_pinned_pilot_retrieval_authority

    admission_receipt, admission_sha, _ = admission
    retrieval_raw, _ = handoff_reader(
        ctx.directory, evidence_namespace=ctx.namespace, attempt_id=ctx.attempt_id,
        kind="retrieval-authority", deadline_monotonic=ctx.deadline,
    )
    retrieval_payload, retrieval_digest = _signed_handoff_payload(retrieval_raw)
    retrieval_authority = verify_pinned_pilot_retrieval_authority(
        retrieval_raw, expected_digest=retrieval_digest, expected_payload=retrieval_payload,
        build_authority=runtime.phase_build_authority, operational_release=ctx.release,
        now=datetime.now(timezone.utc),
    )
    if not _retrieval_authority_matches_handoff(retrieval_authority, runtime, ctx.release, (admission_receipt, admission_sha)):
        runtime.run_budget.terminate("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_HANDOFF_INVALID")
        raise PilotAttemptError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_HANDOFF_INVALID")
    return retrieval_authority


def _retrieve_same_session_pilot_stage(
    req: _ActualPilotLifecycleRequest, runtime: Any,
    build_and_admission: tuple[Any, tuple[Any, str, Any]], retrieval_authority: Any,
) -> Any:
    from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation
    from .pilot_authority import verify_actual_pilot_operational_authority
    from .pilot_retrieval import authenticate_actual_pilot_video_snapshot, retrieve_actual_pilot_video_windows

    build, (_, admission_sha, output_attestation) = build_and_admission
    trust = ActualPilotAdmissionTrustExpectation(
        build.identity.video_generation_id, build.identity.video_revision_id,
        admission_sha, output_attestation, verify_actual_pilot_operational_authority,
    )
    authenticated = authenticate_actual_pilot_video_snapshot(req.index_root, retrieval_authority, trust)
    result = retrieve_actual_pilot_video_windows(
        authenticated, runtime, req.query, retrieval_authority, top_k=req.top_k,
    )
    if result.execution_budget is not runtime.run_budget:
        runtime.run_budget.terminate("ACTUAL_PILOT_RETRIEVAL_BUDGET_HANDOFF_INVALID")
        raise PilotAttemptError("ACTUAL_PILOT_RETRIEVAL_BUDGET_HANDOFF_INVALID")
    return result


def _run_actual_pilot_lifecycle(
    req: _ActualPilotLifecycleRequest,
    *,
    handoff_reader: Callable[..., tuple[bytes, str]],
    sequence_fn: Callable[..., tuple[object, object, object, object, object, object]],
) -> object:
    ctx = _prepare_child_attempt_context(req)

    def before_deadline() -> None:
        if time.monotonic() >= ctx.deadline:
            raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_EXPIRED")

    _, _, _, _, _, result = sequence_fn(
        start_runtime=lambda: _start_qualified_pilot_runtime(ctx),
        build_and_seal=lambda rt: _build_and_seal_pilot_stage(req, rt),
        verify_output=lambda rt, bld: _verify_output_pilot_stage(ctx, rt, bld, handoff_reader),
        admit_output=_admit_output_pilot_stage,
        authorize_retrieval=lambda rt, _bld, adm: _authorize_retrieval_pilot_stage(ctx, rt, adm, handoff_reader),
        retrieve_same_session=lambda rt, bld, adm, auth: _retrieve_same_session_pilot_stage(req, rt, (bld, adm), auth),
        deadline_check=before_deadline,
    )
    return result
