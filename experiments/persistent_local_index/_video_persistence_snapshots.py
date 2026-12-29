"""Read-only bounded snapshot capture and authenticated revision snapshot readers."""

from __future__ import annotations

import hashlib
import os
import stat
from collections.abc import Mapping
from typing import Any
from pathlib import Path
from dataclasses import replace
from types import MappingProxyType

from ._video_persistence_constants import (
    parse_canonical_json,
    _freeze_json_value,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    VideoIdentity,
    AdmissionTrustExpectation,
    PilotAdmissionTrustExpectation,
    ActualPilotAdmissionTrustExpectation,
    MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES,
    VideoWindowOccurrence,
    AdmittedVideoWindowRecord,
    AdmittedVideoRevisionSnapshot,
    _ADMITTED_VIDEO_SNAPSHOT_SEAL,
    _authenticated_snapshot_digest,
)
from ._video_persistence_db import (
    _open_video_database_snapshot,
    _identity_from_persisted,
)
from ._video_persistence_evidence import (
    _OrdinaryBuildEvidenceInputs,
    _verify_persisted_ordinary_build_evidence,
    _OrdinaryV2ProofInputs,
    _require_ordinary_v2_proof_types,
    _verify_ordinary_v2_envelopes,
    _require_canonical_ordinary_v2_index_root,
)
from ._video_persistence_admission import (
    _SnapshotReadOptions,
    _verify_admitted_video_revision_snapshot,
)

def _stat_signature(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _file_signature(path: Path) -> tuple[int, int, int, int, int]:
    info = path.stat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    return _stat_signature(info)


def _close_snapshot_descriptor(fd: int | None) -> None:
    if fd is not None:
        os.close(fd)


def _named_revision_artifact_paths(paths: VideoRevisionPaths) -> dict[str, Path]:
    return {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }


def _read_bounded_fd_chunks(fd: int, remaining_limit: int) -> bytes:
    chunks: list[bytes] = []
    remaining = remaining_limit + 1
    while remaining:
        chunk = os.read(fd, min(1024 * 1024, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_verified_snapshot_fd(
    fd: int,
    expected_signature: tuple[int, int, int, int, int],
    captured_bytes: int,
    path: Path,
) -> tuple[bytes, tuple[int, int, int, int, int]]:
    before = os.fstat(fd)
    before_signature = _stat_signature(before)
    if not stat.S_ISREG(before.st_mode) or before_signature != expected_signature:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    remaining_limit = MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES - captured_bytes
    if before.st_size > remaining_limit:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    raw = _read_bounded_fd_chunks(fd, remaining_limit)
    after_signature = _stat_signature(os.fstat(fd))
    unchanged = (
        len(raw) == before.st_size
        and before_signature == after_signature
        and _file_signature(path) == before_signature
    )
    if not unchanged:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    return raw, before_signature


def _open_and_capture_single_artifact(
    key: str,
    path: Path,
    expected_signature: tuple[int, int, int, int, int],
    captured_bytes: int,
) -> tuple[bytes, tuple[int, int, int, int, int], int | None]:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    keep_fd = key == "database"
    try:
        raw, before_signature = _read_verified_snapshot_fd(
            fd, expected_signature, captured_bytes, path,
        )
        return raw, before_signature, (fd if keep_fd else None)
    except BaseException:
        os.close(fd)
        raise
    finally:
        if not keep_fd:
            try:
                os.close(fd)
            except OSError:
                pass


def _validate_initial_snapshot_files(
    named_paths: Mapping[str, Path],
) -> dict[str, tuple[int, int, int, int, int]]:
    if any(not named_paths[key].is_file() for key in ("manifest", "database", "vectors")):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if any(not named_paths[key].is_file() for key in ("seal", "admission")):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")
    initial = {key: _file_signature(path) for key, path in named_paths.items()}
    if sum(sig[2] for sig in initial.values()) > MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    return initial


def _capture_admitted_video_payloads(
    paths: VideoRevisionPaths,
) -> tuple[dict[str, bytes], dict[str, tuple[int, int, int, int, int]], int]:
    named_paths = _named_revision_artifact_paths(paths)
    initial = _validate_initial_snapshot_files(named_paths)
    payloads: dict[str, bytes] = {}
    signatures: dict[str, tuple[int, int, int, int, int]] = {}
    captured_bytes = 0
    database_fd: int | None = None
    try:
        for key, path in named_paths.items():
            raw, before_sig, kept_fd = _open_and_capture_single_artifact(
                key, path, initial[key], captured_bytes,
            )
            if kept_fd is not None:
                database_fd = kept_fd
            payloads[key] = raw
            signatures[key] = before_sig
            captured_bytes += len(raw)
        if captured_bytes > MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES:
            raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
        if database_fd is None:
            raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
        return payloads, signatures, database_fd
    except BaseException:
        _close_snapshot_descriptor(database_fd)
        raise


def _ensure_admitted_payloads_unchanged(
    paths: VideoRevisionPaths,
    signatures: Mapping[str, tuple[int, int, int, int, int]],
) -> None:
    named_paths = _named_revision_artifact_paths(paths)
    if any(_file_signature(named_paths[key]) != signature for key, signature in signatures.items()):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def read_provisional_real_eg2_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Isolated qualification-only reader for provisional REAL_EG2 snapshots."""
    is_provisional = bool(getattr(expected_trust, "provisional_qualification", False))
    is_real_eg2 = getattr(expected_trust, "expected_qualification_mode", "") == "REAL_EG2"
    if not is_provisional or not is_real_eg2:
        raise ValueError("VIDEO_PROVISIONAL_REAL_EG2_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, _SnapshotReadOptions(allow_provisional=True),
    )


def read_admitted_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read a bounded immutable snapshot from exactly the authenticated sealed payloads."""
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC") not in {"SYNTHETIC", "REAL_EG2"}:
        raise ValueError("VIDEO_ADMISSION_MODE_INVALID")
    return _read_verified_video_revision_snapshot(paths, expected_trust, _SnapshotReadOptions())


def read_pilot_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: PilotAdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read a model-free pilot snapshot without granting ordinary admission."""
    if type(expected_trust) is not PilotAdmissionTrustExpectation:
        raise ValueError("VIDEO_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, _SnapshotReadOptions(allow_pilot=True),
    )


def read_actual_pilot_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: ActualPilotAdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read actual-pilot output only after current operational authority revalidation."""
    if type(expected_trust) is not ActualPilotAdmissionTrustExpectation:
        raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, _SnapshotReadOptions(allow_actual_pilot=True),
    )


def read_personal_local_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: object,
) -> AdmittedVideoRevisionSnapshot:
    """Read the pinned RC01 generation using local integrity anchors only."""
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    if type(expected_trust) is not PersonalLocalAdmissionTrustExpectation:
        raise ValueError("PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, _SnapshotReadOptions(),  # type: ignore[arg-type]
    )


def _verify_ordinary_v2_external_proofs_for_read(
    inputs: _OrdinaryV2ProofInputs,
) -> tuple[Any, Any]:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionDenied,
        require_ordinary_v2_commitment_matches_proofs,
    )

    _require_ordinary_v2_proof_types(
        inputs, "ordinary V2 reader requires verifier-issued proof inputs",
    )
    rights, output = _verify_ordinary_v2_envelopes(inputs)
    if rights.test_only or output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot authorize ordinary V2 snapshot reading")
    require_ordinary_v2_commitment_matches_proofs(inputs.commitment, rights, output)
    return rights, output


def _verify_ordinary_v2_post_read_evidence(
    paths: VideoRevisionPaths,
    snapshot: AdmittedVideoRevisionSnapshot,
    commitment: Any,
    rights_and_output: tuple[Any, Any],
) -> None:
    from persistent_local_index.storage import WriterLock
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    rights, output = rights_and_output
    receipt_bytes = paths.admission_receipt.read_bytes()
    if hashlib.sha256(receipt_bytes).hexdigest() != snapshot.artifact_commitments.get("admission"):
        raise OrdinaryV2AdmissionDenied("ordinary V2 receipt changed after snapshot authentication")
    receipt = parse_canonical_json(receipt_bytes)
    mismatch = any(
        field_name != "admission_receipt_sha256" and receipt.get(field_name) != expected_val
        for field_name, expected_val in commitment.to_dict().items()
    )
    if mismatch:
        raise OrdinaryV2AdmissionDenied("ordinary V2 receipt differs from independent commitment")
    try:
        with WriterLock.existing_shared(paths.lock):
            _verify_persisted_ordinary_build_evidence(
                paths,
                _OrdinaryBuildEvidenceInputs(
                    output_scope=output.payload.scope,
                    artifact_inventory=receipt["artifact_inventory"],  # type: ignore[arg-type]
                    seal_bytes=paths.seal_receipt.read_bytes(),
                    source_rights=rights,
                ),
            )
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise OrdinaryV2AdmissionDenied(
            "ordinary V2 BUILD completion evidence changed after admission"
        ) from exc


def read_admitted_ordinary_v2_video_revision(
    paths: VideoRevisionPaths,
    *,
    commitment: object,
    source_rights: object,
    output_evidence: object,
    source_rights_trust: object,
    output_trust: object,
    source_rights_expected_scope: object,
    output_expected_scope: object,
    now_utc: object,
) -> tuple[AdmittedVideoRevisionSnapshot, "VerifiedOrdinaryV2AdmissionCapability"]:
    """Reverify independent proofs and return the authenticated V2 snapshot with its capability."""
    from vip_fvs.ordinary_v2_admission import issue_ordinary_v2_admission_capability

    inputs = _OrdinaryV2ProofInputs(
        commitment=commitment,
        source_rights=source_rights,
        output_evidence=output_evidence,
        source_rights_trust=source_rights_trust,
        output_trust=output_trust,
        source_rights_expected_scope=source_rights_expected_scope,
        output_expected_scope=output_expected_scope,
        now_utc=now_utc,
    )
    rights, output = _verify_ordinary_v2_external_proofs_for_read(inputs)
    _require_canonical_ordinary_v2_index_root(
        paths,
        inputs.commitment.index_root_id,
        "ordinary V2 commitment does not bind the canonical index root",
    )
    expected_trust = AdmissionTrustExpectation(
        inputs.commitment.generation_id,
        inputs.commitment.revision_id,
        inputs.commitment.admission_receipt_sha256,
        provisional_qualification=False,
        expected_qualification_mode="REAL_EG2",
    )
    snapshot = _read_verified_video_revision_snapshot(
        paths, expected_trust, _SnapshotReadOptions(allow_ordinary_v2=True),
    )
    _verify_ordinary_v2_post_read_evidence(paths, snapshot, inputs.commitment, (rights, output))
    capability = issue_ordinary_v2_admission_capability(
        snapshot, commitment=commitment, source_rights=rights, output_evidence=output,
    )
    return snapshot, capability


def _load_snapshot_records_and_vectors(
    database_fd: int,
    identity: VideoIdentity,
    vector_bytes: bytes,
) -> tuple[tuple[AdmittedVideoWindowRecord, ...], tuple[bytes, ...]]:
    db = _open_video_database_snapshot(database_fd)
    try:
        expected_ordinals = {
            item["window_fingerprint"]: int(item["expected_ordinal"])  # type: ignore[arg-type]
            for item in identity.expected_coverage
        }
        records: list[AdmittedVideoWindowRecord] = []
        vectors: list[bytes] = []
        row_width = int(identity.space["dimension"]) * 4  # type: ignore[arg-type]
        for row in db.execute(
            "SELECT w.vector_row_id,w.window_fingerprint,w.metadata_json,r.canonical_json "
            "FROM video_windows w JOIN video_processor_receipts r USING(vector_row_id) "
            "ORDER BY w.vector_row_id"
        ):
            row_id = int(row["vector_row_id"])
            bindings = tuple(
                VideoWindowOccurrence(*binding)
                for binding in db.execute(
                    "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                    "FROM video_window_occurrences WHERE vector_row_id=? ORDER BY occurrence_id",
                    (row_id,),
                )
            )
            records.append(AdmittedVideoWindowRecord(
                vector_row_id=row_id,
                expected_ordinal=expected_ordinals[row["window_fingerprint"]],
                metadata=_freeze_json_value(parse_canonical_json(bytes(row["metadata_json"]))),
                occurrence_bindings=bindings,
                processor_receipt=_freeze_json_value(parse_canonical_json(bytes(row["canonical_json"]))),
            ))
            offset = row_id * row_width
            vectors.append(vector_bytes[offset:offset + row_width])
        return tuple(records), tuple(vectors)
    finally:
        db.close()


def _build_authenticated_revision_snapshot(
    identity: VideoIdentity,
    payloads: Mapping[str, bytes],
    records_and_vectors: tuple[tuple[AdmittedVideoWindowRecord, ...], tuple[bytes, ...]],
) -> AdmittedVideoRevisionSnapshot:
    records, vectors = records_and_vectors
    commitments = MappingProxyType({
        key: hashlib.sha256(payloads[key]).hexdigest()
        for key in ("manifest", "database", "vectors", "seal", "admission")
    })
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id,
        runtime_identity=identity.runtime_identity,
        space=_freeze_json_value(dict(identity.space)),
        policy=_freeze_json_value(dict(identity.policy)),
        records=records,
        vectors=vectors,
        declared_inventory=tuple(_freeze_json_value(dict(item)) for item in identity.declared_inventory),
        expected_coverage=tuple(_freeze_json_value(dict(item)) for item in identity.expected_coverage),
        generation=_freeze_json_value(dict(identity.generation)),
        seal=_freeze_json_value(parse_canonical_json(payloads["seal"])),
        artifact_commitments=commitments,
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    return replace(snapshot, authentication_sha256=_authenticated_snapshot_digest(snapshot))


def _read_verified_video_revision_snapshot(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
    options: _SnapshotReadOptions | None = None,
) -> AdmittedVideoRevisionSnapshot:
    from persistent_local_index.storage import WriterLock

    base_options = options or _SnapshotReadOptions()
    with WriterLock.existing_shared(paths.lock):
        payloads, signatures, database_fd = _capture_admitted_video_payloads(paths)
        try:
            _verify_admitted_video_revision_snapshot(
                paths,
                expected_trust,
                payloads,
                replace(base_options, database_fd=database_fd),
            )
            identity = _identity_from_persisted(
                paths,
                expected_trust.video_generation_id,
                expected_trust.video_revision_id,
                manifest_payload=payloads["manifest"],
                database_payload=payloads["database"],
                database_fd=database_fd,
            )
            records_and_vectors = _load_snapshot_records_and_vectors(
                database_fd, identity, payloads["vectors"],
            )
            _ensure_admitted_payloads_unchanged(paths, signatures)
            return _build_authenticated_revision_snapshot(identity, payloads, records_and_vectors)
        finally:
            os.close(database_fd)
