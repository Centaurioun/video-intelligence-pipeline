"""Verification and revalidation for HARDWARE_SE and LOCAL_POLICY output attestations."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from vip_fvs.source_authority.verification_policy import VerificationDenied

from ._pilot_authority_common import (
    IssuerStatus, PILOT_OUTPUT_ATTESTATION_DOMAIN, PILOT_OUTPUT_ATTESTATION_SCHEMA, PilotAuthorityError,
    PilotAuthorityUnavailable, PilotBuildAuthority, VerifiedPilotOperationalRelease,
    VerifiedPilotOutputAttestation, _FACADE_MODULE, _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL, _VERIFIED_OUTPUT_ATTESTATION_SEAL, _canonical_bytes_hook,
    _decode_signature_bytes, _deep_freeze, _facade_attr, _is_canonical_envelope_dict, _is_sha256_hex,
    _load_strict_json, _parse_time_hook, _plain_authority_value, _text, _verify_domain_signature,
)
from ._pilot_authority_release import (
    _require, revalidate_pilot_operational_release, verify_operational_release_snapshot,
)

_PILOT_OUTPUT_ATTESTATION_FIELDS = frozenset({
    "schema_id", "attestation_id", "issuer_ref", "issuer_fingerprint", "issued_at",
    "expires_at", "status_ref", "release_sha256", "build_authority_sha256", "attempt_id",
    "workload_sha256", "reservation_id", "output_evidence_sha256", "build_checkpoint_sha256",
    "verification_result",
})
_PLANNED_INDEX_IDENTITY_KEYS = (
    "generation_id", "revision_id", "space_id", "policy_id", "declared_inventory_sha256",
    "expected_coverage_sha256",
)


def _validate_local_policy_commitments(commitments: Mapping[str, str]) -> None:
    for name, value in commitments.items():
        _require(_is_sha256_hex(value), f"invalid LOCAL_POLICY commitment digest: {name}")


def _build_local_policy_attestation_payload(
    verified: Any,
    policy_path: str,
    attestation_ref: str,
    commitments: Mapping[str, str],
) -> dict[str, Any]:
    return {
        "schema_id": verified.schema_id,
        "authority_mode": "LOCAL_POLICY",
        "attestation_id": attestation_ref,
        "policy_id": verified.policy_id,
        "policy_sha256": verified.policy_sha256,
        "policy_path": policy_path,
        "generation_id": verified.generation_id,
        "revision_id": verified.revision_id,
        "output_evidence_sha256": verified.output_evidence_sha256,
        "seal_sha256": verified.seal_sha256,
        "inspection_verdict": verified.inspection_verdict,
        "inspector_id": verified.inspector_id,
        "inspected_at": verified.inspected_at,
        **commitments,
    }


def issue_local_policy_verified_output_attestation(
    attestation: object,
    policy: object,
    *,
    execution_identity_sha256: str,
    build_authority_sha256: str,
    source_window_authorization_sha256: str,
    runtime_representation_identity_sha256: str,
    expected_generation_id: str,
    expected_revision_id: str,
    expected_output_evidence_sha256: str,
    expected_seal_sha256: str,
) -> VerifiedPilotOutputAttestation:
    """Wrap a verified LOCAL_POLICY output attestation into a sealed VerifiedPilotOutputAttestation."""
    from vip_fvs.local_policy_authority import (
        LocalPolicyOutputAttestation, VerifiedLocalPolicyAuthority,
        verify_local_policy_output_attestation,
    )

    _require(type(policy) is VerifiedLocalPolicyAuthority, "verified LOCAL_POLICY authority required")
    _require(
        type(attestation) is LocalPolicyOutputAttestation,
        "verified LOCAL_POLICY output attestation required",
    )
    verified = verify_local_policy_output_attestation(
        attestation,  # type: ignore[arg-type]
        policy,  # type: ignore[arg-type]
        expected_generation_id=expected_generation_id,
        expected_revision_id=expected_revision_id,
        expected_output_evidence_sha256=expected_output_evidence_sha256,
        expected_seal_sha256=expected_seal_sha256,
    )
    commitments = {
        "execution_identity_sha256": execution_identity_sha256,
        "build_authority_sha256": build_authority_sha256,
        "source_window_authorization_sha256": source_window_authorization_sha256,
        "runtime_representation_identity_sha256": runtime_representation_identity_sha256,
    }
    _validate_local_policy_commitments(commitments)
    attestation_ref = f"LOCAL_POLICY:{verified.policy_id}:{verified.inspector_id}"
    payload = _build_local_policy_attestation_payload(
        verified, str(policy.policy_path), attestation_ref, commitments  # type: ignore[attr-defined]
    )
    return VerifiedPilotOutputAttestation(
        attestation_id=attestation_ref,
        digest=verified.attestation_sha256,
        payload=payload,
        envelope_bytes=_canonical_bytes_hook(payload),
        operational_release=None,  # type: ignore[arg-type]
        build_authority=None,  # type: ignore[arg-type]
        observed_output=verified,
        trust_config_sha256=policy.policy_sha256,  # type: ignore[attr-defined]
        expected_payload=dict(payload),
        _seal=_VERIFIED_OUTPUT_ATTESTATION_SEAL,
    )


def _is_sealed_local_policy_pilot_attestation(authorization: object) -> bool:
    if type(authorization) is not VerifiedPilotOutputAttestation:
        return False
    return (
        authorization._seal is _VERIFIED_OUTPUT_ATTESTATION_SEAL
        and authorization.payload.get("authority_mode") == "LOCAL_POLICY"
    )


def _reverify_local_policy_observation(observed: Any, payload: Mapping[str, Any]) -> Any:
    from vip_fvs.local_policy_authority import (
        assert_no_emergency_stop, load_pinned_local_policy_authority,
        verify_local_policy_output_attestation,
    )

    try:
        policy = load_pinned_local_policy_authority(payload["policy_path"], payload["policy_sha256"])
        assert_no_emergency_stop(policy)
        return verify_local_policy_output_attestation(
            observed,
            policy,
            expected_generation_id=payload["generation_id"],
            expected_revision_id=payload["revision_id"],
            expected_output_evidence_sha256=payload["output_evidence_sha256"],
            expected_seal_sha256=payload["seal_sha256"],
        )
    except Exception as exc:
        raise PilotAuthorityError(f"LOCAL_POLICY operational authority invalid: {exc}") from exc


def _verify_sealed_local_policy_pilot_attestation(
    authorization: VerifiedPilotOutputAttestation,
) -> Mapping[str, object]:
    from vip_fvs.local_policy_authority import LocalPolicyOutputAttestation

    payload = authorization.payload
    observed = authorization.observed_output
    _require(
        type(observed) is LocalPolicyOutputAttestation,
        "LOCAL_POLICY output attestation object required",
    )
    verified_att = _reverify_local_policy_observation(observed, payload)
    _require(
        verified_att.attestation_sha256 == authorization.digest,
        "LOCAL_POLICY output attestation digest mismatch",
    )
    return MappingProxyType({
        "authorization_digest": verified_att.attestation_sha256,
        "authorization_ref": payload["attestation_id"],
        "execution_identity_sha256": payload["execution_identity_sha256"],
        "build_authority_sha256": payload["build_authority_sha256"],
        "source_window_authorization_sha256": payload["source_window_authorization_sha256"],
        "runtime_representation_identity_sha256": payload["runtime_representation_identity_sha256"],
        "output_evidence_sha256": verified_att.output_evidence_sha256,
    })


def _is_valid_direct_local_policy_header(authorization: Any) -> bool:
    from vip_fvs.local_policy_authority import (LOCAL_POLICY_ATTESTATION_SCHEMA_ID, _ATTESTATION_SEAL)

    if authorization._seal is not _ATTESTATION_SEAL:
        return False
    if authorization.schema_id != LOCAL_POLICY_ATTESTATION_SCHEMA_ID:
        return False
    return authorization.authority_mode == "LOCAL_POLICY" and authorization.inspection_verdict == "PASS"


def _verify_direct_local_policy_attestation(authorization: Any) -> Mapping[str, object]:
    _require(
        _is_valid_direct_local_policy_header(authorization),
        "LOCAL_POLICY output attestation is unsealed or inspection_verdict must be PASS",
    )
    policy_path = getattr(authorization, "_policy_path", None)
    _require(
        isinstance(policy_path, (str, Path)) and bool(str(policy_path).strip()),
        "LOCAL_POLICY output attestation is missing pinned policy path",
    )
    verified = _reverify_local_policy_observation(
        authorization,
        {
            "policy_path": str(policy_path),
            "policy_sha256": authorization.policy_sha256,
            "generation_id": authorization.generation_id,
            "revision_id": authorization.revision_id,
            "output_evidence_sha256": authorization.output_evidence_sha256,
            "seal_sha256": authorization.seal_sha256,
        },
    )
    return MappingProxyType({
        "authority_mode": "LOCAL_POLICY",
        "authorization_digest": verified.attestation_sha256,
        "authorization_ref": f"LOCAL_POLICY:{verified.policy_id}:{verified.inspector_id}",
        "policy_id": verified.policy_id,
        "policy_sha256": verified.policy_sha256,
        "generation_id": verified.generation_id,
        "revision_id": verified.revision_id,
        "output_evidence_sha256": verified.output_evidence_sha256,
        "seal_sha256": verified.seal_sha256,
        "inspection_verdict": verified.inspection_verdict,
    })


def _verify_hardware_se_pilot_attestation(
    authorization: VerifiedPilotOutputAttestation,
) -> Mapping[str, object]:
    att_revalidator = _facade_attr(
        "revalidate_pinned_pilot_output_attestation",
        revalidate_pinned_pilot_output_attestation,
    )
    rel_revalidator = _facade_attr(
        "revalidate_pilot_operational_release", revalidate_pilot_operational_release
    )
    snapshot_fn = _facade_attr("verify_operational_release_snapshot", verify_operational_release_snapshot)
    proof = att_revalidator(authorization)
    release = proof.operational_release
    release_claims = snapshot_fn(rel_revalidator(release, now=datetime.now().astimezone()))
    _require(
        release_claims["test_only"] is False,
        "test-only operational proof cannot admit actual pilot output",
    )
    payload = proof.payload
    return MappingProxyType({
        "authorization_digest": proof.digest,
        "authorization_ref": payload["attestation_id"],
        "execution_identity_sha256": release.payload["execution_identity_sha256"],
        "build_authority_sha256": release.payload["build_authority_sha256"],
        "source_window_authorization_sha256": release.payload["source_window_authorization_sha256"],
        "runtime_representation_identity_sha256": release.payload["runtime_representation_identity_sha256"],
        "output_evidence_sha256": payload["output_evidence_sha256"],
    })


def _is_test_only_release(authorization: object) -> bool:
    return type(authorization) is VerifiedPilotOperationalRelease and authorization.test_only


def verify_actual_pilot_operational_authority(authorization: object) -> dict[str, object]:
    """Project a refreshed BUILD release plus separate signed output attestation (HARDWARE_SE or LOCAL_POLICY)."""
    from vip_fvs.local_policy_authority import LocalPolicyOutputAttestation

    _require(
        not _is_test_only_release(authorization),
        "test-only operational proof cannot admit actual pilot output",
    )
    if _is_sealed_local_policy_pilot_attestation(authorization):
        return _verify_sealed_local_policy_pilot_attestation(authorization)  # type: ignore[arg-type,return-value]
    if type(authorization) is LocalPolicyOutputAttestation:
        return _verify_direct_local_policy_attestation(authorization)  # type: ignore[return-value]
    _require(
        type(authorization) is VerifiedPilotOutputAttestation,
        "verified actual-pilot output attestation required",
    )
    return _verify_hardware_se_pilot_attestation(authorization)  # type: ignore[arg-type,return-value]


def _is_sealed_build_and_release(operational_release: Any, build_authority: Any) -> bool:
    if (
        type(operational_release) is not VerifiedPilotOperationalRelease
        or operational_release._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL
    ):
        return False
    return type(build_authority) is PilotBuildAuthority and build_authority._seal is _VERIFIED_AUTHORITY_SEAL


def _validate_attestation_proof_inputs(
    observed_output: object,
    operational_release: VerifiedPilotOperationalRelease,
    build_authority: PilotBuildAuthority,
    now: str | datetime,
) -> VerifiedPilotOperationalRelease:
    from vip_fvs.pilot_output_evidence import ObservedPilotBuildOutput, _OBSERVATION_SEAL

    _require(
        type(observed_output) is ObservedPilotBuildOutput,
        "independently observed completed BUILD output is required",
    )
    _require(
        observed_output._seal is _OBSERVATION_SEAL,  # type: ignore[attr-defined]
        "independently observed completed BUILD output is required",
    )
    _require(
        _is_sealed_build_and_release(operational_release, build_authority),
        "verified BUILD and operational release proofs are required",
    )
    _require(
        not operational_release.test_only,
        "test-only operational proof cannot attest actual pilot output",
    )
    revalidator = _facade_attr("revalidate_pilot_operational_release", revalidate_pilot_operational_release)
    current_release = revalidator(operational_release, now=now)
    _require(
        current_release.payload.get("operation") == "BUILD",
        "output attestation release does not match verified BUILD",
    )
    _require(
        current_release.payload.get("build_authority_sha256") == build_authority.digest,
        "output attestation release does not match verified BUILD",
    )
    return current_release


def _is_completed_checkpoint_header(observed_output: Any) -> bool:
    checkpoint = observed_output.execution_checkpoint
    if not _is_sha256_hex(observed_output.execution_checkpoint_sha256):
        return False
    return isinstance(checkpoint, Mapping) and checkpoint.get("phase_state") == "BUILD_COMPLETED"


def _checkpoint_release_commitments_match(
    checkpoint: Mapping[str, Any],
    current_release: VerifiedPilotOperationalRelease,
    build_authority: PilotBuildAuthority,
) -> bool:
    rel_payload = current_release.payload
    expected_pairs = (
        ("release_sha256", current_release.digest),
        ("build_authority_sha256", build_authority.digest),
        ("attempt_id", rel_payload["attempt_id"]),
        ("reservation_id", rel_payload["reservation_id"]),
        ("workload_sha256", rel_payload["workload_sha256"]),
        ("execution_identity_sha256", rel_payload["execution_identity_sha256"]),
        ("runtime_representation_identity_sha256", rel_payload["runtime_representation_identity_sha256"]),
        ("source_window_manifest_sha256", rel_payload["source_window_authorization_sha256"]),
    )
    if any(checkpoint.get(key) != expected for key, expected in expected_pairs):
        return False
    expected_windows = tuple(build_authority.payload["planned_index"]["window_fingerprints"])
    if tuple(checkpoint.get("ordered_window_fingerprints", ())) != expected_windows:
        return False
    return dict(checkpoint.get("resource_ceilings", {})) == dict(rel_payload["resource_ceilings"])


def _checkpoint_budget_matches_build(checkpoint_budget: Any, build_authority: PilotBuildAuthority) -> bool:
    if not isinstance(checkpoint_budget, Mapping):
        return False
    if checkpoint_budget.get("authority_sha256") != build_authority.digest:
        return False
    expected_count = len(build_authority.payload["planned_index"]["window_fingerprints"])
    return (
        checkpoint_budget.get("window_count") == expected_count
        and checkpoint_budget.get("query_invocations") == 0
    )


def _non_negative_telemetry_inputs(telemetry: Mapping[str, Any]) -> tuple[int, ...] | None:
    inputs = (telemetry.get("image_inputs"), telemetry.get("video_inputs"), telemetry.get("text_inputs"))
    if any(type(value) is not int or value < 0 for value in inputs):
        return None
    return inputs  # type: ignore[return-value]


def _checkpoint_telemetry_within_ceilings(telemetry: Any, max_encoded_inputs: int) -> bool:
    if not isinstance(telemetry, Mapping):
        return False
    inputs = _non_negative_telemetry_inputs(telemetry)
    if inputs is None or sum(inputs) > max_encoded_inputs:
        return False
    if telemetry.get("model_loads") != 1 or telemetry.get("is_test_double") is not False:
        return False
    return telemetry.get("terminal_stopped") is False and telemetry.get("stop_reason") is None


def _validate_completed_build_checkpoint(
    observed_output: Any,
    current_release: VerifiedPilotOperationalRelease,
    build_authority: PilotBuildAuthority,
) -> Mapping[str, Any]:
    _require(
        _is_completed_checkpoint_header(observed_output),
        "independently verified completed BUILD checkpoint is required",
    )
    checkpoint = observed_output.execution_checkpoint
    max_inputs = current_release.payload["resource_ceilings"]["max_encoded_inputs"]
    _require(
        _checkpoint_telemetry_within_ceilings(checkpoint.get("stage_c_telemetry"), max_inputs),
        "completed BUILD checkpoint does not match operational authority",
    )
    _require(
        _checkpoint_budget_matches_build(checkpoint.get("budget_snapshot"), build_authority),
        "completed BUILD checkpoint does not match operational authority",
    )
    _require(
        _checkpoint_release_commitments_match(checkpoint, current_release, build_authority),
        "completed BUILD checkpoint does not match operational authority",
    )
    return checkpoint


def _inspect_observed_output(observation: Any, attempt_id: str, error_message: str) -> Any:
    try:
        from vip_fvs.pilot_output_evidence import inspect_sealed_pilot_build_output

        return inspect_sealed_pilot_build_output(
            observation.revision_paths,
            generation_id=observation.generation_id,
            revision_id=observation.revision_id,
            execution_evidence_dir=observation.execution_evidence_dir,
            attempt_id=attempt_id,
            expected_checkpoint_sha256=observation.execution_checkpoint_sha256,
        )
    except Exception as exc:
        raise PilotAuthorityError(error_message) from exc


def _recheck_observed_output_stability(observed_output: Any, attempt_id: str) -> None:
    refreshed = _inspect_observed_output(
        observed_output, attempt_id, "completed BUILD evidence changed during verification"
    )
    _require(
        refreshed.execution_output_evidence_sha256
        == observed_output.execution_output_evidence_sha256,
        "completed BUILD evidence changed during verification",
    )
    _require(
        refreshed.execution_checkpoint_sha256 == observed_output.execution_checkpoint_sha256,
        "completed BUILD evidence changed during verification",
    )


def _observed_index_matches_planned(observed_output: Any, planned: Any) -> bool:
    if not isinstance(planned, Mapping):
        return False
    planned_identity = planned.get("identity")
    if not isinstance(planned_identity, Mapping):
        return False
    if any(
        getattr(observed_output, key) != planned_identity.get(key)
        for key in _PLANNED_INDEX_IDENTITY_KEYS
    ):
        return False
    return observed_output.window_fingerprints == tuple(planned["window_fingerprints"])


def _expected_sorted_assets(phase_assets: Any) -> tuple[tuple[str, str, str], ...]:
    return tuple(
        sorted(
            (item["source_sha256"], item["source_revision_id"], item["authorization_ref"])
            for item in phase_assets
        )
    )


def _observed_output_matches_build_scope(
    observed_output: Any,
    build_payload: Mapping[str, Any],
    current_release: VerifiedPilotOperationalRelease,
) -> bool:
    if not _observed_index_matches_planned(observed_output, build_payload.get("planned_index")):
        return False
    phase_assets = build_payload.get("corpus", {}).get("assets", ())
    if tuple(sorted(observed_output.assets)) != _expected_sorted_assets(phase_assets):
        return False
    expected_profile = build_payload.get("representation", {}).get("profile_fingerprint")
    if observed_output.runtime_identity != expected_profile:
        return False
    phase_refs = tuple(sorted({item["authorization_ref"] for item in phase_assets}))
    return phase_refs == tuple(sorted(current_release.payload["authorization_refs"]))


def _verify_observed_output_against_build(
    observed_output: Any,
    current_release: VerifiedPilotOperationalRelease,
    build_authority: PilotBuildAuthority,
) -> None:
    checkpoint = _validate_completed_build_checkpoint(observed_output, current_release, build_authority)
    _recheck_observed_output_stability(observed_output, checkpoint["attempt_id"])
    _require(
        _observed_output_matches_build_scope(observed_output, build_authority.payload, current_release),
        "observed output does not match the signed BUILD phase scope",
    )


def _required_output_attestation_claims(
    config: Any,
    current_release: VerifiedPilotOperationalRelease,
    build_authority: PilotBuildAuthority,
    observed_output: Any,
) -> dict[str, Any]:
    release_payload = current_release.payload
    status_ref = (
        current_release.current_status.status_ref
        if current_release.current_status is not None
        else None
    )
    return {
        "issuer_ref": config.parsed.issuer_ref,
        "issuer_fingerprint": config.parsed.fingerprint_sha256,
        "status_ref": status_ref,
        "release_sha256": current_release.digest,
        "build_authority_sha256": build_authority.digest,
        "attempt_id": release_payload["attempt_id"],
        "workload_sha256": release_payload["workload_sha256"],
        "reservation_id": release_payload["reservation_id"],
        "output_evidence_sha256": observed_output.execution_output_evidence_sha256,
        "build_checkpoint_sha256": observed_output.execution_checkpoint_sha256,
        "verification_result": "VERIFIED",
    }


def _attestation_within_validity_window(payload: Mapping[str, Any], config: Any, current: datetime) -> bool:
    issued = _parse_time_hook(payload.get("issued_at"))
    expires = _parse_time_hook(payload.get("expires_at"))
    if issued > current or expires <= current:
        return False
    if expires <= issued:
        return False
    if issued < _parse_time_hook(config.parsed.effective_at):
        return False
    return expires <= _parse_time_hook(config.parsed.expires_at)


def _is_active_unexpired_status(status: Any, current: datetime) -> bool:
    if not isinstance(status, IssuerStatus) or status.status != "ACTIVE":
        return False
    return status.expires_at is not None and _parse_time_hook(status.expires_at) > current


def _parse_output_attestation_envelope(
    envelope_bytes: bytes,
    expected_digest: str,
    expected_payload: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], str]:
    document = _load_strict_json(envelope_bytes)
    _require(_is_canonical_envelope_dict(document, envelope_bytes), "output attestation envelope is invalid")
    payload = document["payload"]
    _require(type(payload) is dict, "output attestation fields are not closed")
    _require(set(payload) == _PILOT_OUTPUT_ATTESTATION_FIELDS, "output attestation fields are not closed")
    _require(
        payload.get("schema_id") == PILOT_OUTPUT_ATTESTATION_SCHEMA,
        "unsupported output attestation schema",
    )
    _require(
        isinstance(expected_payload, Mapping),
        "output attestation differs from independent expected claims",
    )
    _require(dict(expected_payload) == payload, "output attestation differs from independent expected claims")
    digest = hashlib.sha256(_canonical_bytes_hook(payload)).hexdigest()
    _require(digest == expected_digest, "output attestation digest mismatch")
    return document, payload, digest


def _verify_attestation_binding_and_signature(
    document: Mapping[str, Any],
    required_claims: Mapping[str, Any],
    config: Any,
    release_and_now: tuple[VerifiedPilotOperationalRelease, str | datetime],
) -> None:
    current_release, now = release_and_now
    payload = document["payload"]
    claims_match = all(payload.get(key) == value for key, value in required_claims.items())
    _require(claims_match, "output attestation does not match the observed BUILD output")
    _text(payload.get("attestation_id"), "attestation_id")
    current = _parse_time_hook(now)
    _require(
        _attestation_within_validity_window(payload, config, current),
        "output attestation is outside current validity",
    )
    _require(
        _is_active_unexpired_status(current_release.current_status, current),
        "current output attestation issuer status is unavailable",
        PilotAuthorityUnavailable,
    )
    signature = _decode_signature_bytes(document["signature"])
    _require(
        config.trust_store.anchors.get(payload["issuer_ref"]) is not None,
        "unknown output attestation issuer",
    )
    _verify_domain_signature(config.trust_store, payload, PILOT_OUTPUT_ATTESTATION_DOMAIN, signature)


def _load_output_attestation_config(
    current_release: VerifiedPilotOperationalRelease, *, now: str | datetime
) -> Any:
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, load_pinned_operational_trust_config,
        require_pinned_operational_role,
    )

    config = load_pinned_operational_trust_config(now_utc=now)
    _require(
        type(config) is VerifiedOperationalTrustConfig,
        "pinned operational trust configuration changed",
        PilotAuthorityUnavailable,
    )
    _require(
        config.parsed.config_sha256 == current_release.trust_config_sha256,
        "pinned operational trust configuration changed",
        PilotAuthorityUnavailable,
    )
    require_pinned_operational_role(config, "OUTPUT_ATTESTATION")
    return config


def verify_pinned_pilot_output_attestation(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    expected_payload: Mapping[str, Any],
    operational_release: VerifiedPilotOperationalRelease,
    build_authority: PilotBuildAuthority,
    observed_output: object,
    now: str | datetime,
) -> VerifiedPilotOutputAttestation:
    """Verify a separate output attestation using only pinned trust and its explicit role."""
    current_release = _validate_attestation_proof_inputs(
        observed_output, operational_release, build_authority, now
    )
    _verify_observed_output_against_build(observed_output, current_release, build_authority)
    config = _load_output_attestation_config(current_release, now=now)
    _require(type(envelope_bytes) is bytes, "output attestation envelope and independent digest are required")
    _require(
        _is_sha256_hex(expected_digest),
        "output attestation envelope and independent digest are required",
    )
    required = _required_output_attestation_claims(config, current_release, build_authority, observed_output)
    try:
        document, payload, digest = _parse_output_attestation_envelope(
            envelope_bytes, expected_digest, expected_payload
        )
        _verify_attestation_binding_and_signature(document, required, config, (current_release, now))
    except (PilotAuthorityUnavailable, PilotAuthorityError):
        raise
    except (
        VerificationDenied,
        KeyError,
        TypeError,
        ValueError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        raise PilotAuthorityError("output attestation verification failed closed") from exc
    return VerifiedPilotOutputAttestation(
        payload["attestation_id"],
        digest,
        _deep_freeze(payload),
        envelope_bytes,
        current_release,
        build_authority,
        observed_output,
        config.parsed.config_sha256,
        _deep_freeze(dict(expected_payload)),
        _seal=_VERIFIED_OUTPUT_ATTESTATION_SEAL,
    )


def revalidate_pinned_pilot_output_attestation(
    proof: VerifiedPilotOutputAttestation, *, now: str | datetime | None = None
) -> VerifiedPilotOutputAttestation:
    """Refresh release status, role and the retained independent output signature."""
    _require(type(proof) is VerifiedPilotOutputAttestation, "verified output attestation required")
    _require(proof._seal is _VERIFIED_OUTPUT_ATTESTATION_SEAL, "verified output attestation required")
    effective_now = datetime.now().astimezone() if now is None else now
    current_observation = _inspect_observed_output(
        proof.observed_output,
        proof.operational_release.payload["attempt_id"],
        "completed BUILD evidence is no longer valid",
    )
    verifier = _facade_attr("verify_pinned_pilot_output_attestation", verify_pinned_pilot_output_attestation)
    refreshed = verifier(
        proof.envelope_bytes,
        expected_digest=proof.digest,
        expected_payload=_plain_authority_value(proof.expected_payload),
        operational_release=proof.operational_release,
        build_authority=proof.build_authority,
        observed_output=current_observation,
        now=effective_now,
    )
    _require(refreshed.digest == proof.digest, "output attestation changed during refresh")
    _require(
        refreshed.trust_config_sha256 == proof.trust_config_sha256,
        "output attestation changed during refresh",
    )
    return refreshed


def resolve_pilot_authority_mode(
    mode: object,
    *,
    has_local_policy_inputs: bool = False,
    has_hardware_se_inputs: bool = False,
) -> str:
    """Select explicit authority mode (LOCAL_POLICY or HARDWARE_SE) without fallback."""
    from vip_fvs.local_policy_authority import resolve_authority_mode

    return resolve_authority_mode(
        mode,
        has_local_policy_inputs=has_local_policy_inputs,
        has_hardware_se_inputs=has_hardware_se_inputs,
    )


for _exported_fn in (
    issue_local_policy_verified_output_attestation, resolve_pilot_authority_mode,
    revalidate_pinned_pilot_output_attestation, verify_actual_pilot_operational_authority,
    verify_pinned_pilot_output_attestation,
):
    _exported_fn.__module__ = _FACADE_MODULE
