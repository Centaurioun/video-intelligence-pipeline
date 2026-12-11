"""Read-only structural inspection of one sealed, unadmitted ordinary V2 revision.

Inspection proves byte and persistence consistency only. It cannot sign output
attestation, publish admission, load a model, or assert semantic quality.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Mapping

from gate0.canonical_json import canonical_bytes


_OBSERVATION_SEAL = object()
_EXPECTED_FILES = frozenset({
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json", "staging",
})


def _parse_canonical(raw: bytes) -> object:
    value = json.loads(raw.decode("utf-8", "strict"))
    if canonical_bytes(value) != raw:
        raise ValueError("noncanonical JSON")
    return value


class OrdinaryV2OutputInspectionDenied(ValueError):
    """The sealed output could not be reconciled to independent expectations."""


@dataclass(frozen=True)
class ObservedOrdinaryV2BuildOutput:
    generation_id: str
    revision_id: str
    expected_attempt_id: str
    expected_signed_reservation_id: str
    expected_workload_sha256: str
    artifact_inventory: Mapping[str, str]
    output_inventory_sha256: str
    seal_sha256: str
    immutable_manifest_sha256: str
    logical_records_sha256: str
    coverage_state: str
    test_only: bool
    semantic_quality: str = "NOT_OBSERVED"
    provenance_disposition: str = "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _OBSERVATION_SEAL:
            raise TypeError("ordinary V2 output observations are inspector-issued")


def _open_regular_nofollow(path: Path) -> tuple[int, os.stat_result]:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_UNAVAILABLE_OR_UNSAFE") from exc
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_NOT_REGULAR")
    return fd, info


def _read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)):
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
        return b"".join(chunks), after
    finally:
        os.close(fd)


def inspect_sealed_ordinary_v2_build_output(
    paths: object,
    *,
    expected_scope: object,
    independently_pinned_workload: object,
    source_rights_proof: object,
    now_utc: object,
) -> ObservedOrdinaryV2BuildOutput:
    """Recompute stable artifact identity and validate an unadmitted seal.

    `independently_pinned_workload` is the caller's independently constructed
    `VideoIdentity`; it is never reconstructed from the output manifest.
    """
    from persistent_local_index.video_persistence import (
        VideoIdentity, VideoRevisionPaths, _validate_seal_payload,
    )
    from persistent_local_index.storage import WriterLock
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .source_authority.contracts import OrdinaryV2BuildScope, OrdinaryV2SourceRightsScope

    if (type(paths) is not VideoRevisionPaths or type(expected_scope) is not OrdinaryV2BuildScope
            or type(independently_pinned_workload) is not VideoIdentity
            or type(source_rights_proof) is not VerifiedSourceRights
            or source_rights_proof._seal is not _PROOF_SEAL
            or not isinstance(now_utc, datetime) or now_utc.tzinfo is None or now_utc.utcoffset() is None):
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    rights_scope = source_rights_proof.payload.scope
    if (type(rights_scope) is not OrdinaryV2SourceRightsScope
            or source_rights_proof.envelope_sha256 != expected_scope.source_rights_grant_sha256
            or (rights_scope.source_id, rights_scope.source_revision, rights_scope.source_sha256)
            != (expected_scope.source_id, expected_scope.source_revision, expected_scope.source_sha256)
            or "READ_FOR_INDEX" not in rights_scope.permitted_operations):
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    identity = independently_pinned_workload
    if ((identity.video_generation_id, identity.video_revision_id)
            != (expected_scope.generation_id, expected_scope.revision_id)
            or tuple(item.get("window_fingerprint") for item in identity.expected_coverage)
            != expected_scope.window_fingerprints):
        raise OrdinaryV2OutputInspectionDenied("WORKLOAD_EXPECTATION_MISMATCH")
    try:
        output_root = Path(expected_scope.output_root).resolve(strict=True)
        index_root = paths.root.parents[2].resolve(strict=True)
        root_info = paths.root.lstat()
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ROOT_UNAVAILABLE") from exc
    if (output_root != index_root or stat.S_ISLNK(root_info.st_mode)
            or not stat.S_ISDIR(root_info.st_mode)):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_NAMESPACE_OR_ROOT_MISMATCH")
    if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ALREADY_ADMITTED")

    with WriterLock.existing_shared(paths.lock):
        try:
            children = {entry.name for entry in paths.root.iterdir()}
        except OSError as exc:
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_UNAVAILABLE") from exc
        if children != _EXPECTED_FILES:
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
        if any(path.exists() for suffix in ("-wal", "-shm", "-journal")
               for path in (Path(str(paths.database) + suffix),)):
            raise OrdinaryV2OutputInspectionDenied("SQLITE_SIDECAR_REMAINS")
        staging_info = paths.staging.lstat()
        if not stat.S_ISDIR(staging_info.st_mode) or paths.staging.is_symlink() or any(paths.staging.iterdir()):
            raise OrdinaryV2OutputInspectionDenied("STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")

        payloads: dict[str, bytes] = {}
        database_fd, database_before = _open_regular_nofollow(paths.database)
        try:
            for name in ("manifest.json", "vectors.f32", "committed-mirror.json",
                         "finalization-intent.json", "seal-receipt.json"):
                payloads[name], _ = _read_stable(paths.root / name)
            os.lseek(database_fd, 0, os.SEEK_SET)
            database_bytes = bytearray()
            while chunk := os.read(database_fd, 1024 * 1024):
                database_bytes.extend(chunk)
            database_after = os.fstat(database_fd)
            if ((database_before.st_dev, database_before.st_ino, database_before.st_size, database_before.st_mtime_ns)
                    != (database_after.st_dev, database_after.st_ino, database_after.st_size, database_after.st_mtime_ns)):
                raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
            payloads["index.sqlite"] = bytes(database_bytes)
            mirror = _parse_canonical(payloads["committed-mirror.json"])
            if mirror != {
                "video_generation_id": identity.video_generation_id,
                "video_revision_id": identity.video_revision_id,
                "committed_window_count": len(identity.expected_coverage),
                "committed_vector_bytes": len(identity.expected_coverage) * identity.space["dimension"] * 4,
            }:
                raise OrdinaryV2OutputInspectionDenied("COMMITTED_MIRROR_MISMATCH")
            seal_record = _parse_canonical(payloads["seal-receipt.json"])
            _validate_seal_payload(
                paths, identity, seal_record, manifest_payload=payloads["manifest.json"],
                seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
                vector_payload=payloads["vectors.f32"], database_fd=database_fd,
            )
        except OrdinaryV2OutputInspectionDenied:
            raise
        except Exception as exc:
            raise OrdinaryV2OutputInspectionDenied("SEALED_OUTPUT_VALIDATION_FAILED") from exc
        finally:
            os.close(database_fd)

    artifact_inventory = {
        "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
        "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
        "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
        "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }
    seal_domain_sha = hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + payloads["seal-receipt.json"]).hexdigest()
    return ObservedOrdinaryV2BuildOutput(
        identity.video_generation_id, identity.video_revision_id,
        expected_scope.attempt_id, expected_scope.reservation_id, expected_scope.workload_sha256,
        artifact_inventory, hashlib.sha256(canonical_bytes(artifact_inventory)).hexdigest(),
        seal_domain_sha, identity.immutable_manifest_sha256,
        str(_parse_canonical(payloads["seal-receipt.json"])["logical_records_sha256"]),
        "COMPLETE", source_rights_proof.test_only, _seal=_OBSERVATION_SEAL,
    )


__all__ = [
    "OrdinaryV2OutputInspectionDenied", "ObservedOrdinaryV2BuildOutput",
    "inspect_sealed_ordinary_v2_build_output",
]
