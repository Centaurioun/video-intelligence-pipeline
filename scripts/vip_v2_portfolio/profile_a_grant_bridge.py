"""Nonoperative bridge between Profile A grant verification and A2 binding.

This composes an offline signed-envelope verifier with A2's strict binding
mode. It does not consume attempts, reserve leases, or admit work. Profile A's
local clock and local-state limits are returned without assurance upgrades.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import json
from typing import NoReturn

from . import grants, local_trust_state, owner_grant_trust
from .contracts import AdmissionIntent, ControlContractError
from .profile_a_time import ClockObservation


ATTEMPT_STATUS = "ATTEMPT_BOUND_BUT_NOT_CONSUMED"
OPERATION_STATUS = "NONOPERATIVE"
SOURCE_BINDING_STATUS = "SIGNED_EXPECTED_CONTEXT_MATCH_ONLY"
_VERIFIED_PROVENANCE = object()

class ProfileAGrantBridgeError(ValueError):
    """A Profile A to A2 compatibility check refused its inputs."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class ProfileAGrantBridgeResult:
    """Verified synthetic binding plus the underlying Profile A assurance."""

    profile_a_grant: owner_grant_trust.VerifiedOwnerGrant
    binding: grants.TrustedGrantBinding
    attempt_status: str = ATTEMPT_STATUS
    operation_status: str = OPERATION_STATUS
    source_binding_status: str = SOURCE_BINDING_STATUS
    # In-process API misuse barrier only. Python callers in this process can
    # inspect private module state; this is not hostile same-process security.
    _provenance: object | None = field(default=None, repr=False, compare=False)

    def _has_verified_provenance(self) -> bool:
        return self._provenance is _VERIFIED_PROVENANCE


def _refuse(code: str, message: str, cause: Exception | None = None) -> NoReturn:
    error = ProfileAGrantBridgeError(code, message)
    if cause is None:
        raise error
    raise error from cause


def verify_profile_a_grant_for_intent(
    intent: AdmissionIntent,
    grant_mapping: Mapping[str, object],
    envelope: bytes,
    signature: bytes,
    *,
    anchors: owner_grant_trust.TrustAnchors,
    trust_state_store: local_trust_state.LocalTrustStateStore,
    current_observation: ClockObservation,
    operation: str,
    paths: tuple[str, ...],
    command_argv: tuple[str, ...],
    resource: str,
    expected_source_tree: str,
    expected_consumed_contracts: Mapping[str, str],
    intent_contract_name: str,
    ssh_keygen: str = "/usr/bin/ssh-keygen",
) -> ProfileAGrantBridgeResult:
    """Verify one exact signed scope and bind it through the A2 strict ABI.

    The source tree and consumed-contract map are explicit expected context;
    they are matched to the signed envelope but are not discovered from Git by
    this function. The caller's attempt is signed and scope-matched, not durably
    consumed, so this function does not provide one-time replay prevention.
    """
    if not isinstance(intent, AdmissionIntent):
        _refuse("CONTEXT_REFUSED", "A1 AdmissionIntent is required")
    if not isinstance(grant_mapping, Mapping) or not isinstance(envelope, bytes) or not envelope:
        _refuse("CONTEXT_REFUSED", "canonical signed grant mapping and envelope are required")
    if not isinstance(signature, bytes) or not signature:
        _refuse("PROFILE_A_REFUSED", "detached owner-grant signature is required")
    if not isinstance(current_observation, ClockObservation):
        _refuse("CLOCK_REFUSED", "Profile A local clock observation is required")
    if not isinstance(paths, tuple) or not paths or any(not isinstance(path, str) for path in paths):
        _refuse("CONTEXT_REFUSED", "exact canonical paths tuple is required")
    if not isinstance(command_argv, tuple) or not command_argv or any(not isinstance(arg, str) or not arg for arg in command_argv):
        _refuse("CONTEXT_REFUSED", "exact command argv tuple is required")
    if not isinstance(operation, str) or not operation or not isinstance(resource, str) or not resource:
        _refuse("CONTEXT_REFUSED", "operation and resource are required")
    if not isinstance(expected_source_tree, str):
        _refuse("CONTEXT_REFUSED", "expected source tree is required")
    if not isinstance(expected_consumed_contracts, Mapping) or not expected_consumed_contracts:
        _refuse("CONTEXT_REFUSED", "complete consumed-contract map is required")
    if not isinstance(intent_contract_name, str) or not intent_contract_name:
        _refuse("CONTEXT_REFUSED", "named intent contract is required")
    if expected_consumed_contracts.get(intent_contract_name) != intent.contract_sha:
        _refuse("CONTEXT_REFUSED", "named consumed-contract digest differs from AdmissionIntent")
    try:
        canonical_mapping = owner_grant_trust.canonical_json(grant_mapping)
    except owner_grant_trust.OwnerGrantVerificationError as exc:
        _refuse("CONTEXT_REFUSED", "grant mapping is not canonicalizable", exc)
    if canonical_mapping != envelope:
        _refuse("CONTEXT_REFUSED", "grant mapping does not equal the signed canonical envelope")
    try:
        # Reparse the immutable byte string so later mutation of the caller's
        # mapping cannot change what A2 sees.
        verified_mapping = json.loads(envelope.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        _refuse("CONTEXT_REFUSED", "signed envelope cannot be decoded", exc)

    expected_scope: dict[str, object] = {
        "portfolio_id": intent.portfolio_id,
        "h0_id": intent.h0_id,
        "node_id": intent.node_id,
        "grant_id": intent.grant_id,
        "attempt_id": intent.attempt_id,
        "source_commit": intent.source_sha,
        "source_tree": expected_source_tree,
        "consumed_contracts": dict(expected_consumed_contracts),
        "operations": [operation],
        "paths": list(paths),
        "commands": [list(command_argv)],
        "resources": [resource],
    }
    try:
        evidence = trust_state_store.to_evidence()
        local_verifier = trust_state_store.trust_state_verifier()
    except local_trust_state.LocalTrustStateError as exc:
        _refuse("TRUST_STATE_REFUSED", "Profile A local trust state is unavailable or inconsistent", exc)

    captured_states: list[owner_grant_trust.AuthenticatedTrustState] = []

    def capture_one_state(evidence_value, observation):
        if captured_states:
            raise owner_grant_trust.OwnerGrantVerificationError("Profile A state callback may run only once")
        state = local_verifier(evidence_value, observation)
        captured_states.append(state)
        return state

    try:
        profile_result = owner_grant_trust.verify_owner_grant(
            envelope,
            signature,
            expected_scope=expected_scope,
            anchors=anchors,
            trust_state_evidence=evidence,
            trust_state_verifier=capture_one_state,
            current_observation=current_observation,
            ssh_keygen=ssh_keygen,
        )
    except owner_grant_trust.OwnerGrantVerificationError as exc:
        _refuse("PROFILE_A_REFUSED", f"Profile A grant/trust/clock verification refused: {exc}", exc)
    if len(captured_states) != 1:
        _refuse("TRUST_STATE_REFUSED", "Profile A verifier did not produce exactly one validated state")
    validated_state = captured_states[0]
    resolved = validated_state.resolved_local_time
    if (
        resolved is None
        or resolved.assurance != "LOCAL_OS_CLOCK_ASSUMED"
        or validated_state.capability_status != "LOCAL_CONSISTENCY_ONLY"
        or validated_state.rollback_status != "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    ):
        _refuse("TRUST_STATE_REFUSED", "Profile A trust and time classification is missing or elevated")

    try:
        binding = grants.TrustedGrantBinding(
            grant_id=profile_result.grant_id,
            source_sha=profile_result.source_commit,
            node_id=verified_mapping["node_id"],
            operation=operation,
            paths=tuple(paths),
            command=None,
            resource=resource,
            expires_at=verified_mapping["expires_at"],
            revoked=False,
            portfolio_id=verified_mapping["portfolio_id"],
            h0_id=verified_mapping["h0_id"],
            attempt_id=profile_result.attempt_id,
            source_tree=profile_result.source_tree,
            consumed_contracts=tuple(sorted(profile_result_contracts(verified_mapping).items())),
            intent_contract_name=intent_contract_name,
            issuer_id=profile_result.issuer_id,
            signature_namespace=owner_grant_trust.GRANT_SIGNATURE_NAMESPACE,
            command_argv=tuple(command_argv),
            resolved_at=resolved.now_utc,
            time_assurance=profile_result.time_assurance,
            time_continuity=profile_result.time_continuity,
            trust_capability=profile_result.trust_capability,
            rollback_status=profile_result.rollback_status,
            revocation_sequence=profile_result.revocation_sequence,
            revocation_snapshot_digest=profile_result.revocation_snapshot_digest,
        )
        checked = grants.verify_owner_grant(
            intent,
            verified_mapping,
            operation=operation,
            paths=tuple(paths),
            command=None,
            resource=resource,
            now=None,
            trusted_binding_verifier=lambda _record: binding,
            expected_source_tree=expected_source_tree,
            expected_consumed_contracts=expected_consumed_contracts,
            intent_contract_name=intent_contract_name,
            command_argv=tuple(command_argv),
        )
    except ControlContractError as exc:
        _refuse("A2_BINDING_REFUSED", f"A2 strict grant binding refused: {exc}", exc)
    return ProfileAGrantBridgeResult(
        profile_a_grant=profile_result,
        binding=checked,
        _provenance=_VERIFIED_PROVENANCE,
    )


def profile_result_contracts(verified_mapping: Mapping[str, object]) -> dict[str, str]:
    """Return the signed contract map after Profile A has accepted its bytes."""
    contracts = verified_mapping.get("consumed_contracts")
    if not isinstance(contracts, dict):
        _refuse("PROFILE_A_REFUSED", "verified envelope consumed-contract map is invalid")
    return contracts
