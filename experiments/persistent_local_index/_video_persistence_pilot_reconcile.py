"""Actual-pilot output commitment, authenticated snapshot reconciliation, and pilot authority checks."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from typing import Any

from ._video_persistence_constants import (
    _WINDOW_METADATA_COORD_FIELDS,
    _SEAL_RECEIPT_FIELDS,
    _is_nonempty_str,
    canonical_json_bytes,
    _detached_json_value,
    parse_canonical_json,
    _require_digest,
    _ACTUAL_PILOT_AUTHORITY_FIELDS,
)
from ._video_persistence_types import (
    observed_pilot_artifact_identities,
    VideoRevisionPaths,
    AdmittedVideoRevisionSnapshot,
    _ADMITTED_VIDEO_SNAPSHOT_SEAL,
    _authenticated_snapshot_digest,
)
from ._video_persistence_db import _identity_from_persisted
from ._video_persistence_seals import (
    _validate_seal_payload,
    _hash_four_sealed_artifacts,
)

def _reconcile_actual_pilot_output_commitments(
    verified_authority: Mapping[str, object],
    observed_output: Mapping[str, object],
) -> dict[str, str]:
    """Keep the five R239/R240 commitments distinct and bind signed output to observed bytes."""
    observed_fields = {
        "observed_index_representation_sha256",
        "observed_inventory_coverage_sha256",
        "execution_output_evidence_sha256",
    }
    if set(verified_authority) != _ACTUAL_PILOT_AUTHORITY_FIELDS:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID")
    if set(observed_output) != observed_fields:
        raise ValueError("ACTUAL_PILOT_OBSERVED_OUTPUT_IDENTITY_INVALID")
    authority_claim_keys = (
        "runtime_representation_identity_sha256",
        "source_window_authorization_sha256",
        "output_evidence_sha256",
    )
    claims: dict[str, Any] = {key: verified_authority[key] for key in authority_claim_keys}
    claims.update(observed_output)
    checked = {key: _require_digest(val, "ACTUAL_PILOT_" + key.upper()) for key, val in claims.items()}
    if checked["output_evidence_sha256"] != checked["execution_output_evidence_sha256"]:
        raise ValueError("ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
    return checked


def _snapshot_row_matches_expected_coverage(row: Any, expected: Mapping[str, Any]) -> bool:
    if row.expected_ordinal != expected["expected_ordinal"]:
        return False
    coverage_fields = ("window_fingerprint",) + _WINDOW_METADATA_COORD_FIELDS
    if any(row.metadata.get(key) != expected[key] for key in coverage_fields):
        return False
    observed_bindings = tuple(
        sorted(
            (
                vars(item)["occurrence_id"],
                vars(item)["source_revision_id"],
                vars(item)["authorization_ref"],
                vars(item)["temporal_binding_sha256"],
            )
            for item in row.occurrence_bindings
        )
    )
    expected_bindings = tuple(
        sorted(
            (
                item["occurrence_id"],
                item["source_revision_id"],
                item["authorization_ref"],
                item["temporal_binding_sha256"],
            )
            for item in expected["occurrence_bindings"]
        )
    )
    return observed_bindings == expected_bindings


def _check_pilot_window_scope(
    payload: Mapping[str, Any],
    snapshot: "AdmittedVideoRevisionSnapshot",
    coverage: Sequence[Mapping[str, Any]],
) -> None:
    expected_windows = tuple(item["window_fingerprint"] for item in coverage)
    if tuple(payload.get("planned_index", {}).get("window_fingerprints", ())) != expected_windows:
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    ordered_records = sorted(snapshot.records, key=lambda row: row.expected_ordinal)
    observed_windows = tuple(record.metadata.get("window_fingerprint") for record in ordered_records)
    if observed_windows != expected_windows or len(snapshot.vectors) != len(snapshot.records):
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    if not all(_snapshot_row_matches_expected_coverage(r, e) for r, e in zip(ordered_records, coverage)):
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")


def _expected_pilot_source_assets(
    inventory: Sequence[Mapping[str, Any]],
) -> list[tuple[str, str, str]]:
    asset_map: dict[tuple[str, str], str] = {}
    for item in inventory:
        key = (item["source_sha256"], item["source_revision_id"])
        if key in asset_map and asset_map[key] != item["authorization_ref"]:
            raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
        asset_map[key] = item["authorization_ref"]
    return sorted((src, rev, ref) for (src, rev), ref in asset_map.items())


def _check_pilot_source_scope(
    payload: Mapping[str, Any],
    inventory: Sequence[Mapping[str, Any]],
    identity: Mapping[str, Any],
) -> None:
    expected_assets = _expected_pilot_source_assets(inventory)
    corpus = payload.get("corpus", {})
    assets = corpus.get("assets")
    if type(assets) not in (list, tuple) or corpus.get("declared_inventory_sha256") != identity["declared_inventory_sha256"]:
        raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
    observed_assets = sorted(
        (item.get("source_sha256"), item.get("source_revision_id"), item.get("authorization_ref"))
        for item in assets
    )
    if observed_assets != expected_assets:
        raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")


def _has_complete_snapshot_sections(
    snapshot: "AdmittedVideoRevisionSnapshot",
    generation: dict[str, object],
    inventory: tuple[Any, ...],
    coverage: tuple[Any, ...],
) -> bool:
    if not all((generation, inventory, coverage)):
        return False
    required_commitments = {"manifest", "database", "vectors", "seal", "admission"}
    return (
        set(snapshot.artifact_commitments) == required_commitments
        and set(snapshot.seal) == _SEAL_RECEIPT_FIELDS
    )


def _extract_authenticated_snapshot_sections(
    snapshot: "AdmittedVideoRevisionSnapshot",
) -> tuple[dict[str, object], tuple[Any, ...], tuple[Any, ...]]:
    generation = dict(snapshot.generation)
    inventory = tuple(_detached_json_value(item) for item in snapshot.declared_inventory)
    coverage = tuple(_detached_json_value(item) for item in snapshot.expected_coverage)
    if not _has_complete_snapshot_sections(snapshot, generation, inventory, coverage):
        raise ValueError("PILOT_BUILD_SNAPSHOT_EVIDENCE_INCOMPLETE")
    for value in snapshot.artifact_commitments.values():
        _require_digest(value, "PILOT_AUTHENTICATED_ARTIFACT_COMMITMENT")
    return generation, inventory, coverage


def _verify_pilot_build_payload_matches_snapshot(
    payload: Mapping[str, Any],
    snapshot: "AdmittedVideoRevisionSnapshot",
    sections: tuple[dict[str, object], tuple[Any, ...], tuple[Any, ...]],
) -> dict[str, object]:
    generation, inventory, coverage = sections
    identity = {
        "generation_id": snapshot.generation_id,
        "revision_id": snapshot.revision_id,
        "space_id": snapshot.video_space_id,
        "policy_id": generation.get("video_policy_id"),
        "declared_inventory_sha256": generation.get("declared_inventory_sha256"),
        "expected_coverage_sha256": generation.get("expected_coverage_sha256"),
    }
    gen_consistent = (
        generation.get("video_space_id") == snapshot.video_space_id
        and generation.get("runtime_identity") == snapshot.runtime_identity
    )
    if not gen_consistent or payload.get("planned_index", {}).get("identity") != identity:
        raise ValueError("PILOT_BUILD_INDEX_IDENTITY_MISMATCH")
    _check_pilot_source_scope(payload, inventory, identity)
    if payload.get("representation", {}).get("profile_fingerprint") != snapshot.runtime_identity:
        raise ValueError("PILOT_BUILD_REPRESENTATION_MISMATCH")
    policy = dict(snapshot.policy)
    sampling = payload.get("sampling", {})
    sampling_keys = ("window_construction_id", "sampling_policy_id", "sampling_policy_version")
    if any(sampling.get(key) != policy.get(key) for key in sampling_keys):
        raise ValueError("PILOT_BUILD_SAMPLING_POLICY_MISMATCH")
    _check_pilot_window_scope(payload, snapshot, coverage)
    return identity


def _reconcile_pilot_build_to_authenticated_snapshot(
    build_authority: object,
    snapshot: "AdmittedVideoRevisionSnapshot",
) -> dict[str, str]:
    """Reconcile an independently verified BUILD envelope with authenticated persisted bytes."""
    from vip_fvs.pilot_authority import PilotBuildAuthority

    if type(build_authority) is not PilotBuildAuthority or type(snapshot) is not AdmittedVideoRevisionSnapshot:
        raise ValueError("PILOT_BUILD_SNAPSHOT_RECONCILIATION_INPUT_INVALID")
    if snapshot._seal is not _ADMITTED_VIDEO_SNAPSHOT_SEAL:
        raise ValueError("PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED")
    if snapshot.authentication_sha256 != _authenticated_snapshot_digest(snapshot):
        raise ValueError("PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED")
    sections = _extract_authenticated_snapshot_sections(snapshot)
    identity = _verify_pilot_build_payload_matches_snapshot(build_authority.payload, snapshot, sections)
    _, inventory, coverage = sections
    canonical_artifact_inventory = {
        key: snapshot.artifact_commitments[key] for key in ("manifest", "database", "vectors", "seal")
    }
    observed = observed_pilot_artifact_identities(
        runtime_identity=snapshot.runtime_identity,
        space=snapshot.space,
        policy=snapshot.policy,
        declared_inventory=inventory,
        expected_coverage=coverage,
        seal=snapshot.seal,
        artifact_inventory=canonical_artifact_inventory,
    )
    return {
        "build_authority_sha256": build_authority.digest,
        "observed_generation_id": snapshot.generation_id,
        "observed_revision_id": snapshot.revision_id,
        "observed_index_identity_sha256": hashlib.sha256(canonical_json_bytes(identity)).hexdigest(),
        "observed_inventory_coverage_sha256": observed["observed_inventory_coverage_sha256"],
        "execution_output_evidence_sha256": observed["execution_output_evidence_sha256"],
    }


def _invoke_pilot_authority_verifier(verifier: Any, authorization: object) -> Any:
    try:
        return verifier(authorization)
    except Exception as exc:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_NO_LONGER_VALID") from exc


def _validate_verified_pilot_authority_mapping(verified: object) -> dict[str, object]:
    if not isinstance(verified, Mapping) or set(verified) != _ACTUAL_PILOT_AUTHORITY_FIELDS:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID")
    for key in _ACTUAL_PILOT_AUTHORITY_FIELDS - {"authorization_ref"}:
        _require_digest(verified[key], "ACTUAL_PILOT_" + key.upper())
    if not _is_nonempty_str(verified["authorization_ref"]):
        raise ValueError("ACTUAL_PILOT_AUTHORIZATION_REF_INVALID")
    return dict(verified)


def _verify_actual_pilot_authority(authorization: object, verifier: object) -> dict[str, object]:
    from vip_fvs import pilot_authority

    if verifier is not pilot_authority.verify_actual_pilot_operational_authority:
        raise ValueError("ACTUAL_PILOT_TRUSTED_VERIFIER_REQUIRED")
    if type(authorization) is pilot_authority.VerifiedPilotOperationalRelease and authorization.test_only:
        _invoke_pilot_authority_verifier(verifier, authorization)
    if type(authorization) is not pilot_authority.VerifiedPilotOutputAttestation:
        raise ValueError("ACTUAL_PILOT_OUTPUT_ATTESTATION_REQUIRED")
    return _validate_verified_pilot_authority_mapping(
        _invoke_pilot_authority_verifier(verifier, authorization)
    )


def _reconcile_persisted_actual_pilot_artifacts(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    verified_authority: Mapping[str, object],
    output_evidence_sha256: str,
) -> tuple[dict[str, str], dict[str, str]]:
    if parse_canonical_json(paths.seal_receipt.read_bytes()) != dict(seal):
        raise ValueError("ACTUAL_PILOT_SEAL_MISMATCH")
    identity = _identity_from_persisted(paths, str(seal["generation_id"]), str(seal["revision_id"]))
    _validate_seal_payload(paths, identity, dict(seal))
    if identity.generation.get("qualification_mode") != "REAL_EG2":
        raise ValueError("ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED")
    inventory = _hash_four_sealed_artifacts(paths)
    observed = observed_pilot_artifact_identities(
        runtime_identity=str(identity.generation["runtime_identity"]),
        space=identity.space,
        policy=identity.policy,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        seal=seal,
        artifact_inventory=inventory,
    )
    reconciled = _reconcile_actual_pilot_output_commitments(verified_authority, observed)
    if (
        verified_authority["output_evidence_sha256"] != output_evidence_sha256
        or reconciled["execution_output_evidence_sha256"] != output_evidence_sha256
    ):
        raise ValueError("ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
    return inventory, reconciled
