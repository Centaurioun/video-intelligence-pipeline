"""Query-only search over one completed sealed Personal Local generation."""
from __future__ import annotations

from ._implementation_sources import READ_MODULES

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import time

from gate0.canonical_json import canonical_bytes

from ._personal_local_search_auth import (
    ConsumedSearchAuthorization,
    PersonalLocalSearchAuthorization,
    PersonalLocalSearchDenied,
    _AUTH_SEAL,
    _CONSUMED_SEAL,
    _DIGEST,
    _FIELDS,
    _ID,
    _RESOURCE_LIMIT_NAMES,
    _parse_time,
    _unique_fields,
    consume_search_authorization_impl,
)
from ._personal_local_search_gate import (
    PersonalLocalSearchConstructionGate,
    PersonalLocalSearchEvidence,
    PersonalLocalSearchExecutionEvidence,
    PersonalLocalSearchPreparation,
    _CONSTRUCTION_GATE_SEAL,
    _PREPARATION_SEAL,
    _build_personal_local_search_evidence,
)


_QUERY_IMPLEMENTATION_MODULES = (
    *READ_MODULES,
    "src/vip_fvs/cli.py", "src/vip_fvs/eg2_model_loader.py", "src/vip_fvs/local_semantic.py",
    "src/vip_fvs/ordinary_v2_output_evidence.py", "src/vip_fvs/personal_local_search.py",
    "src/vip_fvs/_personal_local_search_auth.py",
    "src/vip_fvs/_personal_local_search_gate.py",
    "src/vip_fvs/video_retrieval.py",
)


def current_personal_local_search_implementation_sha256() -> str:
    """Digest the current query path, verifier, runtime adapters and controlled loader."""
    root = Path(__file__).resolve().parents[2]
    rows = []
    for name in _QUERY_IMPLEMENTATION_MODULES:
        path = root / name
        rows.append({"path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return hashlib.sha256(canonical_bytes(rows)).hexdigest()


def _utc_now() -> datetime:
    """Resolve current UTC time via this module's datetime binding for monkeypatch compatibility."""
    return datetime.now(timezone.utc)


def _create_personal_local_search_construction_gate(
    authorization: PersonalLocalSearchAuthorization,
    consumed: "ConsumedSearchAuthorization",
) -> PersonalLocalSearchConstructionGate:
    return PersonalLocalSearchConstructionGate(authorization, consumed, _seal=_CONSTRUCTION_GATE_SEAL)


def _validate_paths_and_query(
    paths: object,
    authorization: PersonalLocalSearchAuthorization,
    query: str,
) -> None:
    from persistent_local_index.video_persistence import video_revision_paths

    if type(authorization) is not PersonalLocalSearchAuthorization:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REQUIRED")
    expected_paths_type = type(
        video_revision_paths(Path("/tmp"), authorization.generation_id, authorization.revision_id)
    )
    if type(paths) is not expected_paths_type:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_PATHS_INVALID")
    if type(query) is not str or not query.strip():
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_MISMATCH")
    if hashlib.sha256(query.encode("utf-8")).hexdigest() != authorization.query_sha256:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_MISMATCH")


def _validate_evidence_digest(raw: bytes, expected_sha256: str, authorized_sha256: str, code: str) -> None:
    if hashlib.sha256(raw).hexdigest() != expected_sha256 or expected_sha256 != authorized_sha256:
        raise PersonalLocalSearchDenied(code)


def _validate_search_limits_against_startup(
    authorization: PersonalLocalSearchAuthorization,
    startup_raw: bytes,
    expected_startup_sha256: str,
) -> None:
    from .personal_local_video import PersonalLocalStartupConfig

    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=expected_startup_sha256,
    )
    startup_limits = startup.resource_ceilings
    if authorization.max_wall_clock_seconds > startup.max_wall_clock_seconds:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LIMIT_EXCEEDS_STARTUP")
    if any(getattr(authorization, name) > startup_limits[name] for name in _RESOURCE_LIMIT_NAMES):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LIMIT_EXCEEDS_STARTUP")


def _read_authorized_snapshot(
    paths: object,
    authorization: PersonalLocalSearchAuthorization,
    completion_raw: bytes,
    expected_completion_sha256: str,
    startup_raw: bytes,
    expected_startup_sha256: str,
) -> tuple[object, object]:
    from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot

    return read_persistent_personal_local_video_snapshot(
        paths,
        generation_id=authorization.generation_id,
        revision_id=authorization.revision_id,
        completion_raw=completion_raw,
        expected_completion_sha256=expected_completion_sha256,
        expected_artifact_inventory_sha256=authorization.artifact_inventory_sha256,
        startup_raw=startup_raw,
        expected_startup_sha256=expected_startup_sha256,
        attempt_id=authorization.attempt_id,
        expected_reservation_sha256=authorization.reservation_sha256,
    )


def prepare_persistent_personal_local_search(
    *,
    paths: object,
    authorization: PersonalLocalSearchAuthorization,
    completion_raw: bytes,
    expected_completion_sha256: str,
    startup_raw: bytes,
    expected_startup_sha256: str,
    query: str,
) -> PersonalLocalSearchPreparation:
    """Verify completed historical evidence and consume query authority before loader entry."""
    _validate_paths_and_query(paths, authorization, query)
    _validate_evidence_digest(
        completion_raw, expected_completion_sha256, authorization.build_evidence_sha256,
        "PERSONAL_LOCAL_SEARCH_BUILD_EVIDENCE_MISMATCH",
    )
    _validate_evidence_digest(
        startup_raw, expected_startup_sha256, authorization.startup_sha256,
        "PERSONAL_LOCAL_SEARCH_STARTUP_EVIDENCE_MISMATCH",
    )
    _validate_search_limits_against_startup(authorization, startup_raw, expected_startup_sha256)
    now = _utc_now()
    if not (_parse_time(authorization.issued_at) <= now < _parse_time(authorization.expires_at)):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_EXPIRED")
    if (paths.root.parent.name, paths.root.name) != (authorization.generation_id, authorization.revision_id):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_GENERATION_MISMATCH")
    snapshot, observed = _read_authorized_snapshot(
        paths, authorization, completion_raw, expected_completion_sha256, startup_raw, expected_startup_sha256,
    )
    if snapshot.runtime_identity != authorization.runtime_identity:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_SNAPSHOT_PROFILE_MISMATCH")
    consumed = consume_search_authorization(paths.root.parents[2], authorization)
    return PersonalLocalSearchPreparation(
        paths=paths,
        authorization=authorization,
        completion_raw=completion_raw,
        completion_sha256=expected_completion_sha256,
        startup_raw=startup_raw,
        startup_sha256=expected_startup_sha256,
        query=query,
        snapshot=snapshot,
        observed_output=observed,
        construction_gate=_create_personal_local_search_construction_gate(authorization, consumed),
        started_monotonic=time.monotonic(),
        _seal=_PREPARATION_SEAL,
    )


def prepare_personal_local_search_authorization(
    *,
    authorization_mode: str,
    authorization_reference: str,
    authorization_id: str,
    query_attempt_id: str,
    generation_id: str,
    revision_id: str,
    attempt_id: str,
    startup_sha256: str,
    reservation_sha256: str,
    build_evidence_sha256: str,
    artifact_inventory_sha256: str,
    runtime_identity: str,
    model_identity: str,
    query: str,
    top_k: int,
    max_wall_clock_seconds: float,
    max_rss_bytes: int,
    max_mps_driver_bytes: int,
    max_temp_bytes: int,
    expires_at: str,
) -> PersonalLocalSearchAuthorization:
    """Prepare one stable, digest-pinned query grant from a delegated owner declaration."""
    if type(query) is not str or not query.strip():
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_INVALID")
    issued_at = _utc_now().isoformat().replace("+00:00", "Z")
    value = {
        "schema_id": "vip.personal-local.search-authorization.v2",
        "authorization_mode": authorization_mode,
        "authorization_reference": authorization_reference,
        "authorization_id": authorization_id,
        "query_attempt_id": query_attempt_id,
        "generation_id": generation_id,
        "revision_id": revision_id,
        "attempt_id": attempt_id,
        "startup_sha256": startup_sha256,
        "reservation_sha256": reservation_sha256,
        "build_evidence_sha256": build_evidence_sha256,
        "artifact_inventory_sha256": artifact_inventory_sha256,
        "runtime_identity": runtime_identity,
        "model_identity": model_identity,
        "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
        "top_k": top_k,
        "query_implementation_sha256": current_personal_local_search_implementation_sha256(),
        "query_budget": 1,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "max_wall_clock_seconds": max_wall_clock_seconds,
        "max_rss_bytes": max_rss_bytes,
        "max_mps_driver_bytes": max_mps_driver_bytes,
        "max_temp_bytes": max_temp_bytes,
    }
    raw = canonical_bytes(value)
    return PersonalLocalSearchAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )


def consume_search_authorization(
    output_root: Path,
    authorization: PersonalLocalSearchAuthorization,
) -> ConsumedSearchAuthorization:
    """Durably consume a one-query authorization outside the sealed generation."""
    return consume_search_authorization_impl(output_root, authorization, now_fn=_utc_now)


def search_persistent_personal_local_generation(
    *,
    paths: object,
    authorization: PersonalLocalSearchAuthorization,
    completion_raw: bytes,
    expected_completion_sha256: str,
    startup_raw: bytes,
    expected_startup_sha256: str,
    query: str,
    runtime: object,
) -> tuple[object, PersonalLocalSearchEvidence]:
    """Validate one query grant, reopen sealed vectors, and encode only query text."""
    preparation = prepare_persistent_personal_local_search(
        paths=paths,
        authorization=authorization,
        completion_raw=completion_raw,
        expected_completion_sha256=expected_completion_sha256,
        startup_raw=startup_raw,
        expected_startup_sha256=expected_startup_sha256,
        query=query,
    )
    return execute_prepared_personal_local_search(preparation, runtime)


def _claim_prepared_search(preparation: PersonalLocalSearchPreparation) -> None:
    if type(preparation) is not PersonalLocalSearchPreparation or preparation._seal is not _PREPARATION_SEAL:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_PREPARATION_INVALID")
    if preparation._used:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_PREPARATION_ALREADY_USED")
    preparation._used = True


def _validate_runtime_profile_binding(
    preparation: PersonalLocalSearchPreparation,
    runtime: object,
) -> None:
    from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime

    if type(runtime) not in (CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CHECKED_RUNTIME_REQUIRED")
    authorization = preparation.authorization
    profile = runtime.profile
    if profile.profile_fingerprint != authorization.runtime_identity:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RUNTIME_MISMATCH")
    if getattr(profile, "representation_kind", "VIDEO_WINDOW") != "VIDEO_WINDOW":
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RUNTIME_MISMATCH")
    if profile.profile_fingerprint != preparation.snapshot.runtime_identity:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_SNAPSHOT_PROFILE_MISMATCH")
    if profile.model_identity != authorization.model_identity:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_SNAPSHOT_PROFILE_MISMATCH")


def _configure_search_gate_budget(
    preparation: PersonalLocalSearchPreparation,
    resource_sampler: object,
) -> PersonalLocalSearchConstructionGate:
    gate = preparation.construction_gate
    if gate._started is None:
        gate.configure_execution_budget(
            started_monotonic=preparation.started_monotonic,
            resource_sampler=resource_sampler,
        )
    elif resource_sampler is not None and resource_sampler is not gate._resource_sampler:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_SAMPLER_MISMATCH")
    return gate


def _revalidate_search_snapshot(
    preparation: PersonalLocalSearchPreparation,
    gate: PersonalLocalSearchConstructionGate,
    validation_calls: int,
) -> None:
    authorization = preparation.authorization
    if time.monotonic() - preparation.started_monotonic > authorization.max_wall_clock_seconds:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_DEADLINE_EXCEEDED")
    if validation_calls == 2:
        gate.check_boundary("after_query_encoding")
    _, current = _read_authorized_snapshot(
        preparation.paths,
        authorization,
        preparation.completion_raw,
        preparation.completion_sha256,
        preparation.startup_raw,
        preparation.startup_sha256,
    )
    if current._payload_sha256 != preparation.observed_output._payload_sha256:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_OUTPUT_CHANGED")


def execute_prepared_personal_local_search(
    preparation: PersonalLocalSearchPreparation,
    runtime: object,
    *,
    resource_sampler: object = None,
) -> tuple[object, PersonalLocalSearchEvidence]:
    from .video_retrieval import search_video_window_snapshot

    _claim_prepared_search(preparation)
    _validate_runtime_profile_binding(preparation, runtime)
    gate = _configure_search_gate_budget(preparation, resource_sampler)
    validation_calls = 0

    def revalidate() -> None:
        nonlocal validation_calls
        validation_calls += 1
        _revalidate_search_snapshot(preparation, gate, validation_calls)

    def query_attempt(count: int) -> None:
        gate.check_boundary("before_query_encoding")
        preparation.query_encoding_attempts += count

    def query_success(count: int) -> None:
        preparation.query_encoding_successes += count

    result = search_video_window_snapshot(
        snapshot=preparation.snapshot,
        runtime=runtime,
        query=preparation.query,
        top_k=preparation.authorization.top_k,
        revalidate=revalidate,
        on_query_attempt=query_attempt,
        on_query_success=query_success,
    )
    evidence = _build_personal_local_search_evidence(preparation, runtime, result, gate)
    # The success boundary is after ranking and evidence assembly, immediately
    # before the service returns a publishable result.
    gate.check_boundary("before_success_return")
    if evidence.execution.resource_observations is not None:
        evidence.execution.resource_observations.clear()
        evidence.execution.resource_observations.update(gate.resource_report())
    return result, evidence
