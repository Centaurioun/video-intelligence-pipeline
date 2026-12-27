"""Handle-returning and legacy snapshot admitted video revision openers."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from types import MappingProxyType
from typing import Any, Mapping

from ._video_artifact_capture import (
    SnapshotVerificationInputs,
    capture_admitted_video_artifacts,
    ensure_admitted_artifacts_unchanged,
    resolve_seal_artifact_metrics,
    resolve_snapshot_verification_inputs,
)
from ._video_revision_handle import (
    AdmittedVideoRevisionHandle,
    HandleInitPayload,
    _ADMITTED_VIDEO_HANDLE_SEAL,
)
from ._video_vector_validation import validate_committed_vectors_source

_ORDINARY_V2_REQUIRED_KWARGS = frozenset({
    "commitment",
    "source_rights",
    "output_evidence",
    "source_rights_trust",
    "output_trust",
    "source_rights_expected_scope",
    "output_expected_scope",
    "now_utc",
})


@dataclass(frozen=True)
class HandleOpenFlags:
    """Mode flags controlling which admitted video revision class is opened."""

    allow_provisional: bool = False
    allow_pilot: bool = False
    allow_actual_pilot: bool = False
    allow_ordinary_v2: bool = False


def open_verified_video_revision_handle(
    paths: Any, expected_trust: Any, flags: HandleOpenFlags,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified, fd-pinned, mmap-backed handle under shared WriterLock."""
    from .storage import WriterLock

    with WriterLock.existing_shared(paths.lock):
        captured = capture_admitted_video_artifacts(paths)
        return _build_handle_from_captured(paths, expected_trust, captured, flags)


def _build_handle_from_captured(
    paths: Any, expected_trust: Any, captured: Any, flags: HandleOpenFlags,
) -> AdmittedVideoRevisionHandle:
    transferred = False
    try:
        init = _verify_and_build_init_payload(paths, expected_trust, captured, flags)
        captured.database_fd = None
        captured.vectors_fd = None
        transferred = True
        return AdmittedVideoRevisionHandle(init, _seal=_ADMITTED_VIDEO_HANDLE_SEAL)
    finally:
        if not transferred:
            captured.close()


def _verify_and_build_init_payload(
    paths: Any, expected_trust: Any, captured: Any, flags: HandleOpenFlags,
) -> HandleInitPayload:
    from . import video_persistence as vp

    vp._verify_admitted_video_revision_snapshot(
        paths, expected_trust, captured=captured,
        allow_provisional=flags.allow_provisional,
        allow_pilot=flags.allow_pilot,
        allow_actual_pilot=flags.allow_actual_pilot,
        allow_ordinary_v2=flags.allow_ordinary_v2,
    )
    identity = vp._identity_from_persisted(
        paths, expected_trust.video_generation_id, expected_trust.video_revision_id,
        manifest_payload=captured.control_payloads["manifest"],
        database_fd=captured.database_fd,
    )
    seal = vp.parse_canonical_json(captured.control_payloads["seal"])
    vp.ensure_admitted_artifacts_unchanged(paths, captured.signatures)
    return HandleInitPayload(
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id,
        runtime_identity=identity.runtime_identity,
        space=vp._freeze_json_value(dict(identity.space)),
        policy=vp._freeze_json_value(dict(identity.policy)),
        generation=vp._freeze_json_value(dict(identity.generation)),
        seal=vp._freeze_json_value(seal),
        artifact_commitments=MappingProxyType(dict(captured.sha256s)),
        declared_inventory=tuple(vp._freeze_json_value(dict(item)) for item in identity.declared_inventory),
        expected_coverage=tuple(vp._freeze_json_value(dict(item)) for item in identity.expected_coverage),
        window_count=int(seal["committed_window_count"]),
        dimension=int(identity.space["dimension"]),
        database_fd=captured.database_fd,
        vectors_fd=captured.vectors_fd,
    )


def _open_typed_handle(
    paths: Any,
    expected_trust: Any,
    type_and_error: tuple[type, str],
    flags: HandleOpenFlags,
) -> AdmittedVideoRevisionHandle:
    expected_type, error_code = type_and_error
    if type(expected_trust) is not expected_type:
        raise ValueError(error_code)
    return open_verified_video_revision_handle(paths, expected_trust, flags)


def open_provisional_real_eg2_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Isolated qualification-only handle opener for provisional REAL_EG2 revisions."""
    if not getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_REAL_EG2_REQUIRED")
    if getattr(expected_trust, "expected_qualification_mode", "") != "REAL_EG2":
        raise ValueError("VIDEO_PROVISIONAL_REAL_EG2_REQUIRED")
    return open_verified_video_revision_handle(
        paths, expected_trust, HandleOpenFlags(allow_provisional=True),
    )


def open_admitted_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified, fd-pinned, mmap-backed handle to an admitted revision."""
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC") not in {"SYNTHETIC", "REAL_EG2"}:
        raise ValueError("VIDEO_ADMISSION_MODE_INVALID")
    return open_verified_video_revision_handle(paths, expected_trust, HandleOpenFlags())


def open_pilot_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified handle for a model-free pilot revision."""
    from .video_persistence import PilotAdmissionTrustExpectation

    return _open_typed_handle(
        paths, expected_trust,
        (PilotAdmissionTrustExpectation, "VIDEO_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED"),
        HandleOpenFlags(allow_pilot=True),
    )


def open_actual_pilot_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified handle for an actual-pilot revision after authority revalidation."""
    from .video_persistence import ActualPilotAdmissionTrustExpectation

    return _open_typed_handle(
        paths, expected_trust,
        (ActualPilotAdmissionTrustExpectation, "ACTUAL_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED"),
        HandleOpenFlags(allow_actual_pilot=True),
    )


def open_personal_local_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified handle for a pinned personal-local revision."""
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    return _open_typed_handle(
        paths, expected_trust,
        (PersonalLocalAdmissionTrustExpectation, "PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_REQUIRED"),
        HandleOpenFlags(),
    )


def read_provisional_real_eg2_video_revision(paths: Any, expected_trust: Any) -> Any:
    """Isolated qualification-only reader for provisional REAL_EG2 snapshots."""
    with open_provisional_real_eg2_video_revision_handle(paths, expected_trust) as handle:
        return handle.to_snapshot()


def read_admitted_video_revision(paths: Any, expected_trust: Any) -> Any:
    """Read an immutable snapshot from streaming-verified sealed payloads."""
    with open_admitted_video_revision_handle(paths, expected_trust) as handle:
        return handle.to_snapshot()


def read_pilot_video_revision(paths: Any, expected_trust: Any) -> Any:
    """Read a model-free pilot snapshot without granting ordinary admission."""
    with open_pilot_video_revision_handle(paths, expected_trust) as handle:
        return handle.to_snapshot()


def read_actual_pilot_video_revision(paths: Any, expected_trust: Any) -> Any:
    """Read actual-pilot output only after current operational authority revalidation."""
    with open_actual_pilot_video_revision_handle(paths, expected_trust) as handle:
        return handle.to_snapshot()


def read_personal_local_video_revision(paths: Any, expected_trust: Any) -> Any:
    """Read the pinned RC01 generation using local integrity anchors only."""
    with open_personal_local_video_revision_handle(paths, expected_trust) as handle:
        return handle.to_snapshot()


def _extract_ordinary_v2_kwargs(kwargs: Mapping[str, object]) -> Mapping[str, object]:
    missing = _ORDINARY_V2_REQUIRED_KWARGS - set(kwargs)
    if missing:
        raise TypeError(f"missing required keyword arguments: {sorted(missing)}")
    extra = set(kwargs) - _ORDINARY_V2_REQUIRED_KWARGS
    if extra:
        raise TypeError(f"unexpected keyword arguments: {sorted(extra)}")
    return kwargs


def _require_verifier_proof_types(commitment: object, source_rights: object, output_evidence: object) -> None:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1, OrdinaryV2AdmissionDenied,
        VerifiedOrdinaryV2OutputEvidence, VerifiedSourceRights,
    )

    if type(commitment) is not OrdinaryV2AdmissionCommitmentV1:
        raise OrdinaryV2AdmissionDenied("ordinary V2 reader requires verifier-issued proof inputs")
    if type(source_rights) is not VerifiedSourceRights:
        raise OrdinaryV2AdmissionDenied("ordinary V2 reader requires verifier-issued proof inputs")
    if type(output_evidence) is not VerifiedOrdinaryV2OutputEvidence:
        raise OrdinaryV2AdmissionDenied("ordinary V2 reader requires verifier-issued proof inputs")


def _validate_ordinary_v2_proofs(paths: Any, req: Mapping[str, object]) -> tuple[Any, Any, Any]:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionDenied,
        require_ordinary_v2_commitment_matches_proofs, verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )
    from . import video_persistence as vp

    commitment = req["commitment"]
    _require_verifier_proof_types(commitment, req["source_rights"], req["output_evidence"])
    rights = verify_ordinary_v2_source_rights(
        req["source_rights"].envelope_bytes, expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=req["source_rights_expected_scope"], trust=req["source_rights_trust"],
        now_utc=req["now_utc"],
    )
    output = verify_ordinary_v2_output_attestation(
        req["output_evidence"].envelope_bytes, expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=req["output_expected_scope"], trust=req["output_trust"],
        now_utc=req["now_utc"],
    )
    if rights.test_only or output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot authorize ordinary V2 snapshot reading")
    require_ordinary_v2_commitment_matches_proofs(commitment, rights, output)
    _check_ordinary_v2_canonical_root(paths, commitment)
    expected_trust = vp.AdmissionTrustExpectation(
        commitment.generation_id, commitment.revision_id, commitment.admission_receipt_sha256,
        provisional_qualification=False, expected_qualification_mode="REAL_EG2",
    )
    return rights, output, expected_trust


def _check_ordinary_v2_canonical_root(paths: Any, commitment: Any) -> None:
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    index_root = paths.root.parents[2]
    try:
        canonical_index_root = index_root.resolve(strict=True)
    except OSError as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 index root is unavailable") from exc
    if str(index_root) != str(canonical_index_root):
        raise OrdinaryV2AdmissionDenied("ordinary V2 commitment does not bind the canonical index root")
    if str(canonical_index_root) != commitment.index_root_id:
        raise OrdinaryV2AdmissionDenied("ordinary V2 commitment does not bind the canonical index root")


def _issue_ordinary_v2_capability(
    paths: Any, target: Any, proofs: tuple[Any, Any, Any],
) -> object:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionDenied, issue_ordinary_v2_admission_capability,
    )
    from .storage import WriterLock
    from . import video_persistence as vp

    commitment, rights, output = proofs
    receipt_bytes = paths.admission_receipt.read_bytes()
    if hashlib.sha256(receipt_bytes).hexdigest() != target.artifact_commitments.get("admission"):
        raise OrdinaryV2AdmissionDenied("ordinary V2 receipt changed after snapshot authentication")
    receipt = vp.parse_canonical_json(receipt_bytes)
    _check_ordinary_v2_receipt_matches(receipt, commitment)
    try:
        with WriterLock.existing_shared(paths.lock):
            vp._verify_persisted_ordinary_build_evidence(
                paths, output.payload.scope, receipt["artifact_inventory"],
                paths.seal_receipt.read_bytes(), rights,
            )
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 BUILD completion evidence changed after admission") from exc
    return issue_ordinary_v2_admission_capability(
        target, commitment=commitment, source_rights=rights, output_evidence=output,
    )


def _check_ordinary_v2_receipt_matches(receipt: Mapping[str, object], commitment: Any) -> None:
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    for field_name, expected_value in commitment.to_dict().items():
        if field_name == "admission_receipt_sha256":
            continue
        if receipt.get(field_name) != expected_value:
            raise OrdinaryV2AdmissionDenied("ordinary V2 receipt differs from independent commitment")


def open_admitted_ordinary_v2_video_revision_handle(
    paths: Any, *, handle_store: Any = None, **proof_kwargs: object,
) -> tuple[AdmittedVideoRevisionHandle, object]:
    """Reverify independent proofs and return an authenticated V2 handle with its capability."""
    req = _extract_ordinary_v2_kwargs(proof_kwargs)
    rights, output, expected_trust = _validate_ordinary_v2_proofs(paths, req)
    proofs = (req["commitment"], rights, output)
    if handle_store is not None:
        return _acquire_cached_ordinary_v2_handle(paths, expected_trust, handle_store, proofs)
    handle = open_verified_video_revision_handle(
        paths, expected_trust, HandleOpenFlags(allow_ordinary_v2=True),
    )
    try:
        return handle, _issue_ordinary_v2_capability(paths, handle, proofs)
    except BaseException:
        handle.close()
        raise


def read_admitted_ordinary_v2_video_revision(
    paths: Any, **proof_kwargs: object,
) -> tuple[Any, object]:
    """Reverify independent proofs and return the authenticated V2 snapshot with its capability."""
    req = _extract_ordinary_v2_kwargs(proof_kwargs)
    rights, output, expected_trust = _validate_ordinary_v2_proofs(paths, req)
    flags = HandleOpenFlags(allow_ordinary_v2=True)
    with open_verified_video_revision_handle(paths, expected_trust, flags) as handle:
        snapshot = handle.to_snapshot()
    capability = _issue_ordinary_v2_capability(paths, snapshot, (req["commitment"], rights, output))
    return snapshot, capability


def _acquire_cached_ordinary_v2_handle(
    paths: Any, expected_trust: Any, handle_store: Any, proofs: tuple[Any, Any, Any],
) -> tuple[AdmittedVideoRevisionHandle, object]:
    key = (
        str(paths.root),
        expected_trust.video_generation_id,
        expected_trust.video_revision_id,
        "ORDINARY_V2",
        expected_trust.admission_receipt_sha256,
    )
    flags = HandleOpenFlags(allow_ordinary_v2=True)
    handle = handle_store.acquire(
        key, lambda: open_verified_video_revision_handle(paths, expected_trust, flags),
    )
    try:
        return handle, _issue_ordinary_v2_capability(paths, handle, proofs)
    except BaseException:
        handle_store.evict(key)
        raise


__all__ = [
    "HandleOpenFlags",
    "SnapshotVerificationInputs",
    "open_actual_pilot_video_revision_handle",
    "open_admitted_ordinary_v2_video_revision_handle",
    "open_admitted_video_revision_handle",
    "open_personal_local_video_revision_handle",
    "open_pilot_video_revision_handle",
    "open_provisional_real_eg2_video_revision_handle",
    "open_verified_video_revision_handle",
    "read_actual_pilot_video_revision",
    "read_admitted_ordinary_v2_video_revision",
    "read_admitted_video_revision",
    "read_personal_local_video_revision",
    "read_pilot_video_revision",
    "read_provisional_real_eg2_video_revision",
    "resolve_seal_artifact_metrics",
    "resolve_snapshot_verification_inputs",
    "validate_committed_vectors_source",
]
