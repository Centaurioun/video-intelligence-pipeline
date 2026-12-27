"""Handle-returning admitted video revision openers (re-exported by video_persistence)."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Sequence

from ._video_revision_handle import (
    AdmittedVideoRevisionHandle,
    CapturedAdmittedArtifacts,
    HandleInitPayload,
    _ADMITTED_VIDEO_HANDLE_SEAL,
    _safe_close_resource,
    capture_admitted_video_artifacts,
    map_vectors_readonly,
    validate_vectors_chunked,
)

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
    from . import video_persistence as vp

    with WriterLock.existing_shared(paths.lock):
        captured = capture_admitted_video_artifacts(paths)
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

    if type(expected_trust) is not PilotAdmissionTrustExpectation:
        raise ValueError("VIDEO_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return open_verified_video_revision_handle(
        paths, expected_trust, HandleOpenFlags(allow_pilot=True),
    )


def open_actual_pilot_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified handle for an actual-pilot revision after authority revalidation."""
    from .video_persistence import ActualPilotAdmissionTrustExpectation

    if type(expected_trust) is not ActualPilotAdmissionTrustExpectation:
        raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return open_verified_video_revision_handle(
        paths, expected_trust, HandleOpenFlags(allow_actual_pilot=True),
    )


def open_personal_local_video_revision_handle(
    paths: Any, expected_trust: Any,
) -> AdmittedVideoRevisionHandle:
    """Open a streaming-verified handle for a pinned personal-local revision."""
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    if type(expected_trust) is not PersonalLocalAdmissionTrustExpectation:
        raise ValueError("PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return open_verified_video_revision_handle(paths, expected_trust, HandleOpenFlags())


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
    source_rights = req["source_rights"]
    output_evidence = req["output_evidence"]
    _require_verifier_proof_types(commitment, source_rights, output_evidence)
    rights = verify_ordinary_v2_source_rights(
        source_rights.envelope_bytes, expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=req["source_rights_expected_scope"], trust=req["source_rights_trust"],
        now_utc=req["now_utc"],
    )
    output = verify_ordinary_v2_output_attestation(
        output_evidence.envelope_bytes, expected_sha256=commitment.output_attestation_sha256,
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
        if field_name != "admission_receipt_sha256" and receipt.get(field_name) != expected_value:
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


def validate_committed_vectors_source(
    vectors_path: Path,
    source_pair: tuple[bytes | None, int | None],
    expected_sha256s: Sequence[str],
    dim_and_tol: tuple[int, float],
) -> None:
    """Validate committed vectors from payload bytes, pinned fd, or file path."""
    vector_payload, vectors_fd = source_pair
    dimension, tolerance = dim_and_tol
    if vector_payload is not None:
        validate_vectors_chunked(vector_payload, expected_sha256s, dimension, tolerance)
        return
    if vectors_fd is not None:
        _validate_vectors_from_fd(vectors_fd, expected_sha256s, dimension, tolerance)
        return
    with vectors_path.open("rb") as vector_handle:
        validate_vectors_chunked(vector_handle, expected_sha256s, dimension, tolerance)


def _validate_vectors_from_fd(
    vectors_fd: int, expected_sha256s: Sequence[str], dimension: int, tolerance: float,
) -> None:
    mapping, matrix = map_vectors_readonly(vectors_fd, len(expected_sha256s), dimension)
    try:
        validate_vectors_chunked(matrix, expected_sha256s, dimension, tolerance)
    finally:
        del matrix
        _safe_close_resource(mapping)


def resolve_seal_artifact_metrics(
    paths: Any,
    captured: CapturedAdmittedArtifacts | None,
    database_payload: bytes | None,
    vector_payload: bytes | None,
) -> tuple[str, str, int, int | None]:
    """Return (db_sha256, vec_sha256, vectors_size, vectors_fd) for seal validation."""
    if captured is not None:
        return (
            captured.sha256s["database"],
            captured.sha256s["vectors"],
            captured.sizes["vectors"],
            captured.vectors_fd,
        )
    persisted_db = paths.database.read_bytes() if database_payload is None else database_payload
    persisted_vec = paths.vectors.read_bytes() if vector_payload is None else vector_payload
    vectors_size = len(persisted_vec) if vector_payload is not None else paths.vectors.stat().st_size
    return (
        hashlib.sha256(persisted_db).hexdigest(),
        hashlib.sha256(persisted_vec).hexdigest(),
        vectors_size,
        None,
    )


@dataclass(frozen=True)
class SnapshotVerificationInputs:
    """Normalized artifact bytes, SHA-256 digests, sizes, and fds for snapshot verification."""

    manifest_bytes: bytes
    seal_bytes: bytes
    admission_bytes: bytes
    database_bytes: bytes | None
    vector_bytes: bytes | None
    db_sha256: str
    vec_sha256: str
    manifest_sha256: str
    seal_sha256: str
    vectors_size: int
    database_fd: int | None
    vectors_fd: int | None


def _load_artifact_bytes_from_disk(paths: Any) -> tuple[dict[str, bytes], int]:
    loaded = {
        "manifest": paths.manifest.read_bytes(),
        "database": paths.database.read_bytes(),
        "vectors": paths.vectors.read_bytes(),
        "seal": paths.seal_receipt.read_bytes(),
        "admission": paths.admission_receipt.read_bytes(),
    }
    return loaded, paths.vectors.stat().st_size


def resolve_snapshot_verification_inputs(
    paths: Any,
    captured: CapturedAdmittedArtifacts | None,
    payloads: Mapping[str, bytes] | None,
    database_fd: int | None,
) -> SnapshotVerificationInputs:
    """Resolve verification inputs from streaming capture, in-memory payloads, or disk paths."""
    if captured is not None:
        return SnapshotVerificationInputs(
            manifest_bytes=captured.control_payloads["manifest"],
            seal_bytes=captured.control_payloads["seal"],
            admission_bytes=captured.control_payloads["admission"],
            database_bytes=None,
            vector_bytes=None,
            db_sha256=captured.sha256s["database"],
            vec_sha256=captured.sha256s["vectors"],
            manifest_sha256=captured.sha256s["manifest"],
            seal_sha256=captured.sha256s["seal"],
            vectors_size=captured.sizes["vectors"],
            database_fd=captured.database_fd,
            vectors_fd=captured.vectors_fd,
        )
    raw_map, vectors_size = (
        (payloads, len(payloads["vectors"]))
        if payloads is not None
        else _load_artifact_bytes_from_disk(paths)
    )
    return SnapshotVerificationInputs(
        manifest_bytes=raw_map["manifest"],
        seal_bytes=raw_map["seal"],
        admission_bytes=raw_map["admission"],
        database_bytes=raw_map["database"],
        vector_bytes=raw_map["vectors"],
        db_sha256=hashlib.sha256(raw_map["database"]).hexdigest(),
        vec_sha256=hashlib.sha256(raw_map["vectors"]).hexdigest(),
        manifest_sha256=hashlib.sha256(raw_map["manifest"]).hexdigest(),
        seal_sha256=hashlib.sha256(raw_map["seal"]).hexdigest(),
        vectors_size=vectors_size,
        database_fd=database_fd,
        vectors_fd=None,
    )
