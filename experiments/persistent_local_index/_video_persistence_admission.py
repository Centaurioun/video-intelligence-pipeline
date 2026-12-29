"""Admitted video revision identity, seal chain, database, and anchor verification."""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ._video_persistence_constants import (
    _VIDEO_MANIFEST_DOMAIN,
    _VIDEO_SEAL_RECEIPT_DOMAIN,
    _GENERATION_FIELDS,
    canonical_json_bytes,
    _domain_sha,
    _require_digest,
    _MANIFEST_TOP_LEVEL_FIELDS,
)
from ._video_persistence_types import (
    observed_pilot_artifact_identities,
    VideoRevisionPaths,
    VideoIdentity,
    AdmissionTrustExpectation,
)
from ._video_persistence_db import (
    VideoStore,
    _video_committed_counts,
    _require_video_geometry,
    _open_video_database_snapshot,
    _identity_from_persisted,
)
from ._video_persistence_validation import _validate_complete_revision
from ._video_persistence_seals import (
    _logical_records_sha256,
    _expected_seal_identity_fields,
    _require_seal_digests,
    _validate_seal_payload,
)
from ._video_persistence_pilot_reconcile import _reconcile_actual_pilot_output_commitments
from ._video_persistence_admission_receipts import (
    _AdmissionModeFlags,
    _LoadedAdmittedPayloads,
    _admission_trust_flags,
    _check_admission_paths,
    _load_admitted_payload_bundle,
    _compute_expected_admission_digest,
    _resolve_expected_qualification_mode,
    _expected_admission_key_set,
    _check_admission_keys,
    _validate_admission_receipt_by_mode,
)

def _check_manifest_identity(manifest: Mapping[str, object], expected_trust: Any) -> None:
    if (manifest.get("video_generation_id"), manifest.get("video_revision_id")) != (
        expected_trust.video_generation_id, expected_trust.video_revision_id,
    ):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")
    if set(manifest) != _MANIFEST_TOP_LEVEL_FIELDS or manifest.get("schema_id") != "vip07.video-manifest.v1":
        raise ValueError("VIDEO_MANIFEST_FIELDS_INVALID")
    generation = manifest.get("generation")
    is_valid_gen = (
        type(generation) is dict
        and set(generation) == set(_GENERATION_FIELDS)
        and generation.get("schema_id") == "vip07.video-generation.v1"
    )
    if not is_valid_gen:
        raise ValueError("VIDEO_GENERATION_FIELDS_INVALID")


def _check_runtime_profile(
    admission: Mapping[str, object],
    identity: VideoIdentity,
    paths: VideoRevisionPaths,
    allow_ordinary_v2: bool,
) -> None:
    _require_digest(admission.get("profile_fingerprint"), "REAL_EG2_PROFILE_FINGERPRINT")
    if identity.generation.get("runtime_identity") != admission.get("profile_fingerprint"):
        raise ValueError("VIDEO_REAL_EG2_PROFILE_FINGERPRINT_MISMATCH")
    if allow_ordinary_v2:
        _require_digest(admission.get("model_inventory_sha256"), "ORDINARY_V2_MODEL_INVENTORY_SHA256")
        _require_digest(admission.get("weights_sha256"), "ORDINARY_V2_WEIGHTS_SHA256")
        _require_digest(admission.get("processor_digest"), "ORDINARY_V2_PROCESSOR_DIGEST")
        if admission.get("index_root_id") != str(paths.root.parents[2]):
            raise ValueError("VIDEO_ORDINARY_V2_INDEX_ROOT_MISMATCH")
    else:
        _require_digest(admission.get("qualification_receipt_sha256"), "REAL_EG2_QUALIFICATION_RECEIPT_SHA256")


def _check_seal_fields(
    seal: Mapping[str, object],
    identity: VideoIdentity,
    expected_trust: Any,
) -> None:
    if (seal.get("generation_id"), seal.get("revision_id")) != (
        expected_trust.video_generation_id, expected_trust.video_revision_id,
    ):
        raise ValueError("VIDEO_SEAL_IDENTITY_MISMATCH")
    expected_seal_fields = {
        **_expected_seal_identity_fields(identity),
        "coverage_state": "COMPLETE",
        "qualification_mode": identity.generation["qualification_mode"],
    }
    if any(seal.get(k) != v or type(seal.get(k)) is not type(v) for k, v in expected_seal_fields.items()):
        raise ValueError("VIDEO_SEAL_IDENTITY_INVALID")
    for key in ("committed_window_count", "committed_vector_bytes"):
        val = seal.get(key)
        if type(val) is not int or val < 0:
            raise ValueError("VIDEO_SEAL_COUNT_INVALID")
    _require_seal_digests(seal)


def _check_admission_identity(
    admission: Mapping[str, object],
    identity: VideoIdentity,
    seal: Mapping[str, object],
) -> None:
    actual = (
        admission.get("generation_id"),
        admission.get("revision_id"),
        admission.get("immutable_manifest_sha256"),
        admission.get("logical_records_sha256"),
        admission.get("coverage_state"),
    )
    expected = (
        identity.video_generation_id,
        identity.video_revision_id,
        identity.immutable_manifest_sha256,
        seal.get("logical_records_sha256"),
        "COMPLETE",
    )
    if actual != expected:
        raise ValueError("VIDEO_ADMISSION_IDENTITY_INVALID")
    if _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(seal)) != admission.get("seal_receipt_sha256"):
        raise ValueError("VIDEO_SEAL_RECEIPT_DIGEST_MISMATCH")


def _verify_loaded_artifact_inventory(
    loaded: _LoadedAdmittedPayloads,
    allow_ordinary_v2: bool,
) -> dict[str, str]:
    inventory = loaded.admission.get("artifact_inventory")
    actual_inventory = {
        "manifest": hashlib.sha256(loaded.manifest_bytes).hexdigest(),
        "database": hashlib.sha256(loaded.database_bytes).hexdigest(),
        "vectors": hashlib.sha256(loaded.vector_bytes).hexdigest(),
        "seal": hashlib.sha256(loaded.seal_bytes).hexdigest(),
    }
    if type(inventory) is not dict or inventory != actual_inventory:
        raise ValueError("VIDEO_ADMITTED_ARTIFACT_INVENTORY_MISMATCH")
    if allow_ordinary_v2:
        inv_sha = hashlib.sha256(canonical_json_bytes(actual_inventory)).hexdigest()
        if inv_sha != loaded.admission.get("output_inventory_sha256"):
            raise ValueError("VIDEO_ORDINARY_V2_OUTPUT_INVENTORY_MISMATCH")
    return actual_inventory


def _check_personal_anchor(
    expected_trust: Any,
    actual_inventory: Mapping[str, str],
    identity: VideoIdentity,
    admission: Mapping[str, object],
) -> None:
    expected_pairs = (
        (dict(actual_inventory), expected_trust.artifact_commitments),
        (expected_trust.video_generation_id, identity.video_generation_id),
        (expected_trust.video_revision_id, identity.video_revision_id),
        (expected_trust.model_identity, identity.generation.get("runtime_identity")),
        (admission.get("runtime_representation_identity_sha256"), expected_trust.model_identity),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("PERSONAL_LOCAL_INDEX_ANCHOR_MISMATCH")


def _verify_actual_pilot_admitted_commitments(
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
    actual_inventory: Mapping[str, str],
    verified_authority: Mapping[str, object],
) -> None:
    observed = observed_pilot_artifact_identities(
        runtime_identity=str(identity.generation["runtime_identity"]),
        space=identity.space,
        policy=identity.policy,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        seal=loaded.seal,
        artifact_inventory=actual_inventory,
    )
    reconciled = _reconcile_actual_pilot_output_commitments(verified_authority, observed)
    if any(loaded.admission.get(key) != value for key, value in reconciled.items()):
        raise ValueError("VIDEO_ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")


def _validate_admitted_sealed_database(
    paths: VideoRevisionPaths,
    database_fd: int | None,
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
) -> None:
    db = (
        _open_video_database_snapshot(database_fd)
        if database_fd is not None
        else sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    )
    db.row_factory = sqlite3.Row
    seal = loaded.seal
    try:
        state = db.execute("SELECT * FROM video_generation_state WHERE singleton=1").fetchone()
        rows, committed_vector_bytes = _video_committed_counts(db)
        row_width = int(seal["vector_dimension"]) * 4  # type: ignore[arg-type]
        _require_video_geometry(rows, committed_vector_bytes, row_width)
        state_tuple = (state["qualification_mode"], rows, committed_vector_bytes)
        expected_tuple = (
            identity.generation["qualification_mode"],
            seal["committed_window_count"],
            seal["committed_vector_bytes"],
        )
        if state_tuple != expected_tuple:
            raise ValueError("VIDEO_SEALED_STATE_MISMATCH")
        store = VideoStore(paths, identity, db, object())
        _validate_complete_revision(
            store,
            rows,
            committed_vector_bytes,
            vector_payload=loaded.vector_bytes if loaded.from_memory else None,
        )
        observed_len = len(loaded.vector_bytes) if loaded.from_memory else paths.vectors.stat().st_size
        expected_len = rows * int(identity.space["dimension"]) * 4  # type: ignore[arg-type]
        if observed_len != committed_vector_bytes or committed_vector_bytes != expected_len:
            raise ValueError("VIDEO_SEALED_VECTOR_LENGTH_MISMATCH")
        if _logical_records_sha256(db) != seal.get("logical_records_sha256"):
            raise ValueError("VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH")
    finally:
        db.close()


def _verify_captured_payload_digests(loaded: _LoadedAdmittedPayloads) -> None:
    # The bytes captured at admission must still match the seal even when
    # the independent validation above reads the live filesystem.
    db_ok = hashlib.sha256(loaded.database_bytes).hexdigest() == loaded.seal.get("sqlite_file_sha256")
    vec_ok = hashlib.sha256(loaded.vector_bytes).hexdigest() == loaded.seal.get("vector_file_sha256")
    if not db_ok or not vec_ok:
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")


def _validate_admitted_seal(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
    database_fd: int | None,
) -> None:
    snapshot = loaded if loaded.from_memory else None
    _validate_seal_payload(
        paths,
        identity,
        loaded.seal,
        manifest_payload=snapshot.manifest_bytes if snapshot is not None else None,
        seal_payload=snapshot.seal_bytes if snapshot is not None else None,
        database_payload=snapshot.database_bytes if snapshot is not None else None,
        vector_payload=snapshot.vector_bytes if snapshot is not None else None,
        database_fd=database_fd,
    )


def _verify_admitted_identity_and_seal_chain(
    paths: VideoRevisionPaths,
    expected_trust: Any,
    loaded: _LoadedAdmittedPayloads,
    ctx: tuple[_AdmissionModeFlags, str, int | None],
) -> VideoIdentity:
    flags, expected_mode, database_fd = ctx
    _check_manifest_identity(loaded.manifest, expected_trust)
    identity = _identity_from_persisted(
        paths,
        expected_trust.video_generation_id,
        expected_trust.video_revision_id,
        manifest_payload=loaded.manifest_bytes if loaded.from_memory else None,
        database_payload=loaded.database_bytes if loaded.from_memory else None,
        database_fd=database_fd,
    )
    if identity.generation.get("qualification_mode") != expected_mode:
        raise ValueError("VIDEO_GENERATION_MODE_MISMATCH")
    needs_profile_check = (
        expected_mode == "REAL_EG2"
        and not any((flags.allow_provisional, flags.actual_pilot, flags.personal_local))
    )
    if needs_profile_check:
        _check_runtime_profile(loaded.admission, identity, paths, flags.allow_ordinary_v2)
    if _domain_sha(_VIDEO_MANIFEST_DOMAIN, canonical_json_bytes(loaded.manifest)) != loaded.seal.get("immutable_manifest_sha256"):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    _validate_admitted_seal(paths, identity, loaded, database_fd)
    _check_seal_fields(loaded.seal, identity, expected_trust)
    _check_admission_identity(loaded.admission, identity, loaded.seal)
    _verify_captured_payload_digests(loaded)
    return identity


def _verify_admitted_inventory_and_anchors(
    expected_trust: Any,
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
    flags_and_authority: tuple[_AdmissionModeFlags, dict[str, object] | None],
) -> None:
    flags, verified_authority = flags_and_authority
    if not any((flags.pilot, flags.actual_pilot, flags.personal_local, flags.allow_ordinary_v2)):
        return
    actual_inventory = _verify_loaded_artifact_inventory(loaded, flags.allow_ordinary_v2)
    if flags.personal_local:
        _check_personal_anchor(expected_trust, actual_inventory, identity, loaded.admission)
    if flags.actual_pilot:
        assert verified_authority is not None
        _verify_actual_pilot_admitted_commitments(
            identity, loaded, actual_inventory, verified_authority,
        )


@dataclass(frozen=True)
class _SnapshotReadOptions:
    allow_provisional: bool = False
    allow_pilot: bool = False
    allow_actual_pilot: bool = False
    allow_ordinary_v2: bool = False
    database_fd: int | None = None


def _verify_admitted_video_revision_snapshot(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
    payloads: Mapping[str, bytes] | None = None,
    options: _SnapshotReadOptions | None = None,
) -> dict[str, object]:
    opts = options or _SnapshotReadOptions()
    database_fd = opts.database_fd
    pilot, actual_pilot, personal_local = _admission_trust_flags(
        expected_trust, opts.allow_pilot, opts.allow_actual_pilot,
    )
    flags = _AdmissionModeFlags(
        allow_provisional=opts.allow_provisional,
        allow_pilot=opts.allow_pilot,
        allow_actual_pilot=opts.allow_actual_pilot,
        allow_ordinary_v2=opts.allow_ordinary_v2,
        pilot=pilot,
        actual_pilot=actual_pilot,
        personal_local=personal_local,
    )
    _check_admission_paths(paths, expected_trust, payloads)
    loaded = _load_admitted_payload_bundle(paths, payloads)
    if _compute_expected_admission_digest(loaded.admission, flags) != expected_trust.admission_receipt_sha256:
        raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
    expected_mode = _resolve_expected_qualification_mode(expected_trust, flags)
    _check_admission_keys(
        loaded.seal, loaded.admission, expected_mode, _expected_admission_key_set(flags, expected_mode),
    )
    verified_authority = _validate_admission_receipt_by_mode(
        expected_trust, loaded.admission, flags, expected_mode,
    )
    identity = _verify_admitted_identity_and_seal_chain(
        paths, expected_trust, loaded, (flags, expected_mode, database_fd),
    )
    _verify_admitted_inventory_and_anchors(
        expected_trust, identity, loaded, (flags, verified_authority),
    )
    _validate_admitted_sealed_database(paths, database_fd, identity, loaded)
    return {
        "generation_id": expected_trust.video_generation_id,
        "revision_id": expected_trust.video_revision_id,
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
    }


def verify_admitted_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> dict[str, object]:
    return _verify_admitted_video_revision_snapshot(paths, expected_trust)
