"""Authority and preconstruction validation helpers for pilot_runtime."""
from __future__ import annotations

import hashlib
from typing import Callable, Mapping

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from ._pilot_runtime_evidence import pilot_preconstruction_snapshot_digest
from ._pilot_runtime_types import (
    PilotRuntimeError,
    VerifiedPilotAuthority,
    VerifiedPilotBuildPreconstruction,
    VerifiedPilotPreconstruction,
    _canonical,
    _digest,
    _issue_verified_authority,
    _plain,
)


def _authority_runtime_identity(
    authority: VerifiedPilotAuthority,
    record: Mapping[str, object],
    profiles: tuple[object, object],
) -> None:
    """Require the independently verified operation scope to pin this exact R223 runtime."""
    scope = getattr(authority, "runtime_scope", None)
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_RUNTIME_SCOPE_MISSING")
    pair_digest = hashlib.sha256(
        _canonical(
            {
                "point_profile_fingerprint": profiles[0].profile_fingerprint,
                "video_profile_fingerprint": profiles[1].profile_fingerprint,
            }
        )
    ).hexdigest()
    code_digest = hashlib.sha256(_canonical(record["source_implementation_digests"])).hexdigest()
    expected = {
        "representation_pair_digest": pair_digest,
        "model_inventory_digest": record["model_inventory_sha256"],
        "processor_digest": record["processor_digest"],
        "tokenizer_inventory_digest": record["tokenizer_inventory_sha256"],
        "lock_digest": record["runtime_lock_sha256"],
        "package_set_digest": record["package_set_sha256"],
        "code_identity_digest": code_digest,
    }
    if any(scope.get(key) != value for key, value in expected.items()):
        raise PilotRuntimeError("PILOT_AUTHORITY_RUNTIME_SCOPE_MISMATCH")


def validate_authority_index_identity(
    authority: VerifiedPilotAuthority,
    profiles: tuple[object, object],
    schema_digest_fn: Callable[[], str],
) -> None:
    scope = authority.index_scope
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_MISSING")
    if scope.get("video_profile_fingerprint") != profiles[1].profile_fingerprint:
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_PROFILE_MISMATCH")
    if scope.get("schema_compatibility_digest") != schema_digest_fn():
        raise PilotRuntimeError("PILOT_AUTHORITY_SCHEMA_COMPATIBILITY_MISMATCH")
    for key in ("video_window_generation_id", "video_space_id", "admission_receipt_sha256"):
        if not _digest(scope.get(key)):
            raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")
    if type(scope.get("video_window_revision_id")) is not str or not scope["video_window_revision_id"]:
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")


def validate_authority_build_index_identity(
    authority: VerifiedPilotAuthority,
    record: Mapping[str, object],
    schema_digest_fn: Callable[[], str],
) -> None:
    """Validate pre-build index identity without requiring a future admission receipt."""
    scope = authority.index_scope
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_MISSING")
    try:
        identity = {
            "video_window_generation_id": record["video_generation_id"],
            "video_window_revision_id": record["video_revision_id"],
            "video_space_id": record["video_space_id"],
            "video_profile_fingerprint": record["video_profile_fingerprint"],
            "schema_compatibility_digest": schema_digest_fn(),
        }
    except KeyError as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_BUILD_INDEX_IDENTITY_MISSING") from exc
    if any(scope.get(key) != value for key, value in identity.items()):
        raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_INDEX_IDENTITY_MISMATCH")
    windows = scope.get("window_fingerprints")
    if (
        type(windows) not in {tuple, list}
        or not windows
        or any(not _digest(item) for item in windows)
        or len(windows) != len(set(windows))
    ):
        raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_WINDOW_SCOPE_INVALID")


def _snapshot_matches_index_scope(
    authenticated_snapshot: object,
    authority: VerifiedPilotAuthority,
    video_profile: object,
    query_sha256: str,
) -> bool:
    snapshot = authenticated_snapshot.snapshot
    index = authority.index_scope
    checks = (
        snapshot.generation_id == index.get("video_window_generation_id"),
        snapshot.revision_id == index.get("video_window_revision_id"),
        snapshot.video_space_id == index.get("video_space_id"),
        snapshot.runtime_identity == index.get("video_profile_fingerprint"),
        getattr(video_profile, "profile_fingerprint", None) == index.get("video_profile_fingerprint"),
        authenticated_snapshot.admission_receipt_sha256 == index.get("admission_receipt_sha256"),
        query_sha256 == authority.run_budget.query_sha256,
    )
    return all(checks)


def verify_pilot_preconstruction(
    authority: VerifiedPilotAuthority,
    authenticated_snapshot: object,
    video_profile: object,
    query: str,
) -> VerifiedPilotPreconstruction:
    """Issue a startup token only after exact authenticated snapshot validation."""
    from .pilot_retrieval import AuthenticatedPilotVideoSnapshot

    if type(authority) is not VerifiedPilotAuthority:
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot:
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SNAPSHOT_NOT_AUTHENTICATED")
    if authenticated_snapshot.authority_sha256 != authority.authority_sha256:
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH")
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if not _snapshot_matches_index_scope(authenticated_snapshot, authority, video_profile, query_sha256):
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH")
    snapshot = authenticated_snapshot.snapshot
    windows = tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)
    if windows != authority.index_scope.get("window_fingerprints") or not windows or len(windows) != len(set(windows)):
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH")
    assets = tuple(
        (record.metadata.get("source_sha256"), binding.source_revision_id)
        for record in snapshot.records
        for binding in record.occurrence_bindings
    )
    try:
        authority.run_budget.bind_assets(assets)
    except ValueError as exc:
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH") from exc
    scope = {
        "authority_sha256": authority.authority_sha256,
        "snapshot_generation_id": snapshot.generation_id,
        "snapshot_revision_id": snapshot.revision_id,
        "snapshot_space_id": snapshot.video_space_id,
        "profile_fingerprint": getattr(video_profile, "profile_fingerprint", None),
        "query_sha256": query_sha256,
    }
    return VerifiedPilotPreconstruction(
        authority.authority_sha256,
        pilot_preconstruction_snapshot_digest(snapshot),
        hashlib.sha256(_canonical(scope)).hexdigest(),
        _seal=VerifiedPilotPreconstruction._SEAL,
    )


def _verify_build_release_status(operational_release: object) -> Mapping[str, object]:
    from . import pilot_authority

    if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
    try:
        status = pilot_authority.verify_operational_release_snapshot(operational_release)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_UNVERIFIED") from exc
    if status.get("test_only") is not False:
        raise PilotRuntimeError("PILOT_BUILD_TEST_ONLY_RELEASE")
    return status


def _build_preconstruction_scope_matches(
    status: Mapping[str, object],
    record: Mapping[str, object],
    operational_release: object,
) -> bool:
    release = record["operational_execution"]["release"]
    workload = record["operational_execution"]["source_workload"]
    checks = (
        status.get("release_sha256") == release.get("release_sha256"),
        status.get("operational_scope_sha256") == release.get("operational_scope_sha256"),
        status.get("workload_sha256") == workload.get("workload_sha256"),
        status.get("attempt_id") == record.get("attempt_id"),
        status.get("reservation_id") == workload.get("reservation_id"),
        status.get("evidence_namespace") == workload.get("evidence_namespace"),
        release.get("test_only") is status.get("test_only"),
        operational_release.digest == release.get("release_sha256"),
    )
    return all(checks)


def verify_pilot_build_preconstruction_impl(
    authority: VerifiedPilotAuthority,
    binding: EG2CandidatePrecallBinding,
    operational_release: object,
    profiles: tuple[object, object],
    schema_digest_fn: Callable[[], str],
) -> VerifiedPilotBuildPreconstruction:
    """Validate BUILD authority before an index exists; RETRIEVAL needs a later proof."""
    status = _verify_build_release_status(operational_release)
    if (
        type(authority) is not VerifiedPilotAuthority
        or type(binding) is not EG2CandidatePrecallBinding
        or type(profiles) is not tuple
        or len(profiles) != 2
    ):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_AUTHORITY_INVALID")
    record = binding.canonical_record()
    if tuple(getattr(profile, "profile_fingerprint", None) for profile in profiles) != (
        record.get("point_profile_fingerprint"),
        record.get("video_profile_fingerprint"),
    ):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_PROFILE_MISMATCH")
    if (
        record.get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"
        or record.get("operational_scope") != "REAL_EG2_PILOT"
        or operational_release.payload.get("operation") != "BUILD"
    ):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_SCOPE_INVALID")
    if not _build_preconstruction_scope_matches(status, record, operational_release):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_SCOPE_MISMATCH")
    try:
        _authority_runtime_identity(authority, record, profiles)
        validate_authority_build_index_identity(authority, record, schema_digest_fn)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_AUTHORITY_MISMATCH") from exc
    workload = record["operational_execution"]["source_workload"]
    return VerifiedPilotBuildPreconstruction(
        authority.authority_sha256,
        binding.sha256,
        operational_release.digest,
        str(workload["workload_sha256"]),
        _seal=VerifiedPilotBuildPreconstruction._SEAL,
    )


def issue_runtime_authority_from_pilot(authority: object) -> VerifiedPilotAuthority:
    """Bind startup to the exact digest and runtime commitments of a verified pilot authority."""
    from .pilot_authority import PilotAuthority

    if type(authority) is not PilotAuthority:
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    return _issue_verified_authority(
        authority.authority_id,
        authority.digest,
        hashlib.sha256(
            _canonical(
                {
                    "corpus": _plain(authority.corpus),
                    "queries": _plain(authority.queries),
                    "runtime": _plain(authority.runtime),
                    "index": _plain(authority.index),
                }
            )
        ).hexdigest(),
        runtime_scope=authority.runtime,
        index_scope=authority.index,
        run_budget=authority.run_budget,
    )


def _extract_build_scopes(
    authority: object,
    binding: EG2CandidatePrecallBinding,
    operational_release: object,
    profiles: tuple[object, object],
    schema_digest_fn: Callable[[], str],
) -> tuple[Mapping[str, object], Mapping[str, object], dict[str, object], dict[str, object]]:
    from . import pilot_authority

    status = pilot_authority.verify_operational_release_snapshot(operational_release)
    record = binding.canonical_record()
    phase = authority.payload
    planned = phase["planned_index"]
    planned_identity = planned["identity"]
    if tuple(getattr(profile, "profile_fingerprint", None) for profile in profiles) != (
        record["point_profile_fingerprint"],
        record["video_profile_fingerprint"],
    ):
        raise ValueError("profile pair does not match operational binding")
    runtime_scope = {
        "representation_pair_digest": hashlib.sha256(
            _canonical(
                {
                    "point_profile_fingerprint": profiles[0].profile_fingerprint,
                    "video_profile_fingerprint": profiles[1].profile_fingerprint,
                }
            )
        ).hexdigest(),
        "model_inventory_digest": record["model_inventory_sha256"],
        "processor_digest": record["processor_digest"],
        "tokenizer_inventory_digest": record["tokenizer_inventory_sha256"],
        "lock_digest": record["runtime_lock_sha256"],
        "package_set_digest": record["package_set_sha256"],
        "code_identity_digest": hashlib.sha256(_canonical(record["source_implementation_digests"])).hexdigest(),
    }
    index_scope = {
        "video_window_generation_id": planned_identity["generation_id"],
        "video_window_revision_id": planned_identity["revision_id"],
        "video_space_id": planned_identity["space_id"],
        "video_profile_fingerprint": phase["representation"]["profile_fingerprint"],
        "schema_compatibility_digest": schema_digest_fn(),
        "window_fingerprints": tuple(planned["window_fingerprints"]),
    }
    return status, record, runtime_scope, index_scope


def _build_authority_matches_release(
    authority: object,
    operational_release: object,
    status: Mapping[str, object],
) -> bool:
    from . import pilot_authority

    if status.get("test_only"):
        return True
    return (
        not authority.test_only
        and type(authority.operational_release) is pilot_authority.VerifiedPilotOperationalRelease
        and authority.operational_release.digest == operational_release.digest
        and authority.trust_config_sha256 == operational_release.trust_config_sha256
    )


def _build_runtime_scope_matches(
    authority: object,
    record: Mapping[str, object],
    operational_release: object,
    status: Mapping[str, object],
    technical_identity_sha256: str,
    profiles: tuple[object, object],
) -> bool:
    execution = record["operational_execution"]
    release = execution["release"]
    workload = execution["source_workload"]
    build = execution["build_authority"]
    phase = authority.payload
    planned_identity = phase["planned_index"]["identity"]
    checks = (
        record.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1",
        build.get("operation") == "BUILD",
        build.get("envelope_sha256") == authority.digest,
        operational_release.payload.get("build_authority_sha256") == authority.digest,
        _build_authority_matches_release(authority, operational_release, status),
        release.get("release_sha256") == operational_release.digest,
        release.get("test_only") is status.get("test_only"),
        status.get("workload_sha256") == workload.get("workload_sha256"),
        phase["representation"].get("profile_fingerprint") == profiles[1].profile_fingerprint,
        phase["representation"].get("technical_identity_sha256") == technical_identity_sha256,
        planned_identity.get("generation_id") == record.get("video_generation_id"),
        planned_identity.get("revision_id") == record.get("video_revision_id"),
        planned_identity.get("space_id") == record.get("video_space_id"),
        planned_identity.get("declared_inventory_sha256") == record.get("fixture_inventory_sha256"),
        planned_identity.get("expected_coverage_sha256") == record.get("expected_coverage_sha256"),
        {item.get("authorization_ref") for item in phase["corpus"]["assets"]}
        == set(workload.get("authorization_refs", ())),
    )
    return all(checks)


def issue_runtime_authority_from_pilot_build_impl(
    authority: object,
    binding: EG2CandidatePrecallBinding,
    operational_release: object,
    technical_identity_sha256: str,
    profiles: tuple[object, object],
    schema_digest_fn: Callable[[], str],
) -> VerifiedPilotAuthority:
    """Project one phase BUILD proof into the frozen loader contract without a second budget."""
    from . import pilot_authority

    if (
        type(authority) is not pilot_authority.PilotBuildAuthority
        or type(binding) is not EG2CandidatePrecallBinding
        or not _digest(technical_identity_sha256)
        or type(profiles) is not tuple
        or len(profiles) != 2
        or type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
    ):
        raise PilotRuntimeError("PILOT_BUILD_RUNTIME_AUTHORITY_REQUIRED")
    try:
        status, record, runtime_scope, index_scope = _extract_build_scopes(
            authority, binding, operational_release, profiles, schema_digest_fn
        )
    except Exception as exc:
        raise PilotRuntimeError("PILOT_BUILD_RUNTIME_SCOPE_INVALID") from exc
    if not _build_runtime_scope_matches(
        authority, record, operational_release, status, technical_identity_sha256, profiles
    ):
        raise PilotRuntimeError("PILOT_BUILD_RUNTIME_SCOPE_MISMATCH")
    scope_digest = hashlib.sha256(
        _canonical(
            {
                "build_authority_sha256": authority.digest,
                "binding_sha256": binding.sha256,
                "release_sha256": operational_release.digest,
            }
        )
    ).hexdigest()
    return _issue_verified_authority(
        authority.authority_id,
        authority.digest,
        scope_digest,
        runtime_scope=runtime_scope,
        index_scope=index_scope,
        run_budget=authority.run_budget,
        test_only=(status.get("test_only") is True or authority.test_only),
        phase_build_authority=authority,
    )
