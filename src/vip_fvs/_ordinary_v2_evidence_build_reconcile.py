"""Ordinary V2 sealed build output expectations and evidence reconciliation."""
from __future__ import annotations

from contextlib import nullcontext
import hashlib
import os
from pathlib import Path
import stat
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes

from ._ordinary_v2_evidence_stable_read import (
    _read_fd_stable,
    _read_published_evidence_stable,
    _read_stable,
    _resolve_open_regular_nofollow,
)
from ._ordinary_v2_evidence_types import (
    ObservedOrdinaryV2BuildOutput,
    OrdinaryV2OutputInspectionDenied,
    _CORE_ARTIFACT_FILES,
    _EXPECTED_FILES,
    _MODEL_SCOPE_FIELDS,
    _OBSERVATION_CEILING_PAIRS,
    _OBSERVATION_SEAL,
    _OrdinaryBuildEvidenceExpectations,
    _OrdinaryInspectionContext,
    _SEAL_RECEIPT_DOMAIN_PREFIX,
    _compute_ordinary_artifact_inventory,
    _expected_resource_ceilings,
    _is_aware_datetime,
    _is_hex64,
    _parse_canonical,
    _require_safe_empty_staging,
)


def _verify_operational_resource_observations(
    observations: Mapping[str, object], ceilings: Mapping[str, object],
) -> None:
    for name, ceiling_name in _OBSERVATION_CEILING_PAIRS:
        value = observations[name]
        if type(value) is not int:
            raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
        if value < 0 or value > ceilings[ceiling_name]:
            raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")


def _reconcile_build_execution_accounting(record: Mapping[str, object], expected_scope: object) -> None:
    """Reconcile successful BUILD counts and sampled resource observations to signed ceilings."""
    ceilings = _expected_resource_ceilings(expected_scope)
    observations = record.get("resource_observations")
    expected_counts = ("SUCCEEDED", len(expected_scope.window_fingerprints), 1, ceilings)
    actual_counts = (
        record.get("terminal_disposition"),
        record.get("encoded_input_count"),
        record.get("constructor_count"),
        record.get("resource_ceilings"),
    )
    if actual_counts != expected_counts:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    if not isinstance(observations, dict) or set(observations) != {"rss_bytes", "mps_driver_bytes", "temp_bytes"}:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    if record.get("classification") == "OPERATIONAL":
        _verify_operational_resource_observations(observations, ceilings)


def _validate_ordinary_build_core_inputs(
    paths: object, expected_scope: object, independently_pinned_workload: object,
) -> None:
    from persistent_local_index.video_persistence import VideoIdentity, VideoRevisionPaths
    from .source_authority.contracts import OrdinaryV2BuildScope
    if type(paths) is not VideoRevisionPaths or type(expected_scope) is not OrdinaryV2BuildScope:
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    if type(independently_pinned_workload) is not VideoIdentity:
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")


def _validate_ordinary_build_rights_and_clock(
    expected_scope: Any, source_rights_proof: object, now_utc: object,
) -> None:
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .source_authority.contracts import OrdinaryV2SourceRightsScope
    if type(source_rights_proof) is not VerifiedSourceRights or source_rights_proof._seal is not _PROOF_SEAL:
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    if not _is_aware_datetime(now_utc):
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    rights_scope = source_rights_proof.payload.scope
    if type(rights_scope) is not OrdinaryV2SourceRightsScope:
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    if source_rights_proof.envelope_sha256 != expected_scope.source_rights_grant_sha256:
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    actual_source = (rights_scope.source_id, rights_scope.source_revision, rights_scope.source_sha256)
    expected_source = (expected_scope.source_id, expected_scope.source_revision, expected_scope.source_sha256)
    if actual_source != expected_source or "READ_FOR_INDEX" not in rights_scope.permitted_operations:
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")


def _verify_ordinary_output_root(paths: Any, expected_scope: Any) -> None:
    try:
        output_root = Path(expected_scope.output_root).resolve(strict=True)
        index_root = paths.root.parents[2].resolve(strict=True)
        root_info = paths.root.lstat()
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ROOT_UNAVAILABLE") from exc
    if output_root != index_root or stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_NAMESPACE_OR_ROOT_MISMATCH")
    if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ALREADY_ADMITTED")


def _validate_ordinary_build_workload_and_root(
    paths: Any, expected_scope: Any, identity: Any,
) -> None:
    actual_ids = (identity.video_generation_id, identity.video_revision_id)
    expected_ids = (expected_scope.generation_id, expected_scope.revision_id)
    actual_fps = tuple(item.get("window_fingerprint") for item in identity.expected_coverage)
    if actual_ids != expected_ids or actual_fps != expected_scope.window_fingerprints:
        raise OrdinaryV2OutputInspectionDenied("WORKLOAD_EXPECTATION_MISMATCH")
    _verify_ordinary_output_root(paths, expected_scope)


def _validate_build_release_and_reservation_expectations(
    expected_scope: Any, ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL, _reservation_identity,
    )
    if not _is_hex64(ev.expected_build_evidence_sha256) or not _is_hex64(ev.binding_sha256):
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
    if type(ev.build_release) is not VerifiedOrdinaryV2BuildRelease or ev.build_release._seal is not _RELEASE_SEAL:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
    if type(ev.reservation) is not OrdinaryV2BuildReservation or ev.reservation._seal is not _RESERVATION_SEAL:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
    actual_auth = (
        ev.build_release.payload.scope, ev.reservation.release_sha256,
        ev.reservation.attempt_id, ev.reservation.reservation_id,
    )
    expected_auth = (
        expected_scope, ev.build_release.release_sha256,
        expected_scope.attempt_id, _reservation_identity(ev.build_release),
    )
    if actual_auth != expected_auth:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_AUTHORITY_EXPECTATION_MISMATCH")


def _validate_provisional_build_evidence(ev: _OrdinaryBuildEvidenceExpectations) -> None:
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    if ev.expected_build_evidence_sha256 is None:
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")
    if type(ev.provisional_build_evidence) is not OrdinaryV2BuildCompletionEvidence:
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")
    if ev.provisional_build_evidence.sha256 != ev.expected_build_evidence_sha256:
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")


def _validate_ordinary_build_evidence_expectations(
    expected_scope: Any, ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    if ev.expected_build_evidence_sha256 is not None:
        _validate_build_release_and_reservation_expectations(expected_scope, ev)
    if ev.provisional_build_evidence is not None:
        _validate_provisional_build_evidence(ev)


def _check_locked_ordinary_build_directory(paths: Any, ev: _OrdinaryBuildEvidenceExpectations) -> None:
    try:
        children = {entry.name for entry in paths.root.iterdir()}
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_UNAVAILABLE") from exc
    if ev.expected_build_evidence_sha256 is None or ev.provisional_build_evidence is not None:
        expected_files = _EXPECTED_FILES
    else:
        expected_files = _EXPECTED_FILES | {"ordinary-build-evidence.json"}
    if children != expected_files:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
    if any(Path(str(paths.database) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise OrdinaryV2OutputInspectionDenied("SQLITE_SIDECAR_REMAINS")
    _require_safe_empty_staging(paths.staging, "STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")


def _reconcile_evidence_authority_fields(
    evidence_record: Mapping[str, Any], expected_scope: Any,
    source_rights_proof: Any, ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    expected_class = "TEST_ONLY_NONQUALIFYING" if ev.build_release.test_only else "OPERATIONAL"
    actual = (
        evidence_record["classification"], evidence_record["terminal_disposition"],
        evidence_record["release_sha256"], evidence_record["source_rights_sha256"],
        evidence_record["source_rights_trust_config_sha256"],
        evidence_record["source_rights_trust_status_sha256"],
        evidence_record["source_id"], evidence_record["source_revision"],
        evidence_record["build_trust_config_sha256"], evidence_record["build_trust_status_sha256"],
        evidence_record["attempt_id"], evidence_record["derived_reservation_id"],
        evidence_record["signed_reservation_id"], evidence_record["precall_binding_sha256"],
    )
    expected = (
        expected_class, "SUCCEEDED",
        ev.build_release.release_sha256, source_rights_proof.envelope_sha256,
        source_rights_proof.trust_config_sha256, source_rights_proof.status_sha256,
        expected_scope.source_id, expected_scope.source_revision,
        ev.build_release.trust_config_sha256, ev.build_release.status_sha256,
        expected_scope.attempt_id, ev.reservation.reservation_id,
        expected_scope.reservation_id, ev.binding_sha256,
    )
    if actual != expected:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _reconcile_evidence_workload_and_model(
    evidence_record: Mapping[str, Any], expected_scope: Any,
) -> None:
    actual_workload = (
        evidence_record["workload_sha256"], tuple(evidence_record["window_fingerprints"]),
        tuple(evidence_record["prepared_frame_ids"]), evidence_record["pts_timebase_evidence_sha256"],
        evidence_record["application_commit"], evidence_record["application_tree"],
        evidence_record["implementation_digests"],
    )
    expected_workload = (
        expected_scope.workload_sha256, expected_scope.window_fingerprints,
        expected_scope.prepared_frame_ids, expected_scope.pts_timebase_evidence_sha256,
        expected_scope.application_commit, expected_scope.application_tree,
        dict(expected_scope.implementation_digests),
    )
    if actual_workload != expected_workload:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")
    actual_model = tuple(evidence_record[name] for name in _MODEL_SCOPE_FIELDS)
    expected_model = tuple(getattr(expected_scope, name) for name in _MODEL_SCOPE_FIELDS)
    if actual_model != expected_model or evidence_record["resource_ceilings"] != _expected_resource_ceilings(expected_scope):
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _reconcile_evidence_reservation_and_claims(
    evidence_record: Mapping[str, Any], expected_scope: Any,
    ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    reservation_path = Path(ev.reservation.record_path)
    reservation_raw, _ = _read_stable(reservation_path)
    claim_path = reservation_path.with_name(ev.reservation.reservation_id + ".constructor-claim.json")
    claim_raw, _ = _read_stable(claim_path)
    reservation_record = _parse_canonical(reservation_raw)
    claim_record = _parse_canonical(claim_raw)
    expected_reservation_record = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": ev.reservation.reservation_id,
        "signed_reservation_id": expected_scope.reservation_id,
        "release_sha256": ev.build_release.release_sha256,
        "trust_config_sha256": ev.build_release.trust_config_sha256,
        "status_sha256": ev.build_release.status_sha256,
        "attempt_id": expected_scope.attempt_id, "issuer_ref": ev.build_release.payload.issuer_ref,
        "grant_id": ev.build_release.payload.grant_id, "reserved_at": ev.reservation.reserved_at,
        "test_only": ev.build_release.test_only,
    }
    expected_claim_record = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1",
        "purpose": "ORDINARY_V2_BUILD", "reservation_id": ev.reservation.reservation_id,
        "release_sha256": ev.build_release.release_sha256, "attempt_id": expected_scope.attempt_id,
        "binding_sha256": ev.binding_sha256, "claimed_at": claim_record.get("claimed_at"),
        "test_only": ev.build_release.test_only,
    }
    actual_hashes = (
        evidence_record["reservation_record_sha256"],
        evidence_record["reservation_record_sha256"],
        evidence_record["constructor_claim_sha256"],
    )
    expected_hashes = (
        hashlib.sha256(reservation_raw).hexdigest(),
        ev.reservation.record_sha256,
        hashlib.sha256(claim_raw).hexdigest(),
    )
    if actual_hashes != expected_hashes or reservation_record != expected_reservation_record or claim_record != expected_claim_record:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _reconcile_published_or_provisional_evidence(
    ctx: _OrdinaryInspectionContext,
    payloads: Mapping[str, bytes],
) -> None:
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    ev = ctx.ev
    if ev.provisional_build_evidence is not None:
        evidence = ev.provisional_build_evidence
    else:
        # Two-phase parent build publication holds the output lock while
        # staging-linking `ordinary-build-evidence.json` (st_nlink == 2)
        # before final authority checks unlink the pending staging link.
        evidence_raw, _ = _read_published_evidence_stable(
            ctx.paths.root / "ordinary-build-evidence.json",
            max_nlink=2 if ev.output_lock_held else 1,
        )
        evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(_parse_canonical(evidence_raw))
    evidence_record = dict(evidence.to_mapping())
    _reconcile_build_execution_accounting(evidence_record, ctx.expected_scope)
    if evidence.sha256 != ev.expected_build_evidence_sha256:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")
    _reconcile_evidence_authority_fields(evidence_record, ctx.expected_scope, ctx.source_rights_proof, ev)
    _reconcile_evidence_workload_and_model(evidence_record, ctx.expected_scope)
    _reconcile_evidence_reservation_and_claims(evidence_record, ctx.expected_scope, ev)
    inventory_sha = hashlib.sha256(canonical_bytes(_compute_ordinary_artifact_inventory(payloads))).hexdigest()
    actual_output = (
        evidence_record["generation_id"], evidence_record["revision_id"],
        evidence_record["output_root"], evidence_record["output_inventory_sha256"],
        evidence_record["seal_raw_sha256"],
    )
    expected_output = (
        ctx.identity.video_generation_id, ctx.identity.video_revision_id,
        ctx.expected_scope.output_root, inventory_sha,
        hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    )
    if actual_output != expected_output:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _read_and_validate_ordinary_payloads(ctx: _OrdinaryInspectionContext) -> dict[str, bytes]:
    from persistent_local_index.video_persistence import _validate_seal_payload
    paths, identity = ctx.paths, ctx.identity
    payloads: dict[str, bytes] = {}
    database_fd, database_before = _resolve_open_regular_nofollow()(paths.database)
    try:
        for name in _CORE_ARTIFACT_FILES:
            payloads[name], _ = _read_stable(paths.root / name)
        payloads["index.sqlite"], _ = _read_fd_stable(database_fd, paths.database, database_before)
        mirror = _parse_canonical(payloads["committed-mirror.json"])
        expected_mirror = {
            "video_generation_id": identity.video_generation_id,
            "video_revision_id": identity.video_revision_id,
            "committed_window_count": len(identity.expected_coverage),
            "committed_vector_bytes": len(identity.expected_coverage) * identity.space["dimension"] * 4,
        }
        if mirror != expected_mirror:
            raise OrdinaryV2OutputInspectionDenied("COMMITTED_MIRROR_MISMATCH")
        seal_record = _parse_canonical(payloads["seal-receipt.json"])
        _validate_seal_payload(
            paths, identity, seal_record, manifest_payload=payloads["manifest.json"],
            seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
            vector_payload=payloads["vectors.f32"], database_fd=database_fd,
        )
        if ctx.ev.expected_build_evidence_sha256 is not None:
            _reconcile_published_or_provisional_evidence(ctx, payloads)
        return payloads
    except OrdinaryV2OutputInspectionDenied:
        raise
    except Exception as exc:
        raise OrdinaryV2OutputInspectionDenied("SEALED_OUTPUT_VALIDATION_FAILED") from exc
    finally:
        os.close(database_fd)


def inspect_sealed_ordinary_v2_build_output(
    paths: object,
    *,
    expected_scope: object,
    independently_pinned_workload: object,
    source_rights_proof: object,
    now_utc: object,
    expected_build_evidence_sha256: str | None = None,
    build_release: object | None = None,
    reservation: object | None = None,
    binding_sha256: str | None = None,
    provisional_build_evidence: object | None = None,
    output_lock_held: bool = False,
) -> ObservedOrdinaryV2BuildOutput:
    """Recompute stable artifact identity and validate an unadmitted seal.

    `independently_pinned_workload` is the caller's independently constructed
    `VideoIdentity`; it is never reconstructed from the output manifest.
    """
    from persistent_local_index.storage import WriterLock

    _validate_ordinary_build_core_inputs(paths, expected_scope, independently_pinned_workload)
    _validate_ordinary_build_rights_and_clock(expected_scope, source_rights_proof, now_utc)
    identity = independently_pinned_workload
    _validate_ordinary_build_workload_and_root(paths, expected_scope, identity)
    ev = _OrdinaryBuildEvidenceExpectations(
        expected_build_evidence_sha256=expected_build_evidence_sha256,
        build_release=build_release, reservation=reservation,
        binding_sha256=binding_sha256,
        provisional_build_evidence=provisional_build_evidence,
        output_lock_held=output_lock_held,
    )
    _validate_ordinary_build_evidence_expectations(expected_scope, ev)
    ctx = _OrdinaryInspectionContext(
        paths=paths, expected_scope=expected_scope, identity=identity,
        source_rights_proof=source_rights_proof, ev=ev,
    )
    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        _check_locked_ordinary_build_directory(paths, ev)
        payloads = _read_and_validate_ordinary_payloads(ctx)

    artifact_inventory = _compute_ordinary_artifact_inventory(payloads)
    seal_domain_sha = hashlib.sha256(_SEAL_RECEIPT_DOMAIN_PREFIX + payloads["seal-receipt.json"]).hexdigest()
    provenance = "RECONCILED" if expected_build_evidence_sha256 is not None else "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    return ObservedOrdinaryV2BuildOutput(
        identity.video_generation_id, identity.video_revision_id,
        expected_scope.attempt_id, expected_scope.reservation_id, expected_scope.workload_sha256,
        artifact_inventory, hashlib.sha256(canonical_bytes(artifact_inventory)).hexdigest(),
        seal_domain_sha, identity.immutable_manifest_sha256,
        str(_parse_canonical(payloads["seal-receipt.json"])["logical_records_sha256"]),
        "COMPLETE", source_rights_proof.test_only,
        provenance_disposition=provenance,
        _seal=_OBSERVATION_SEAL,
    )
