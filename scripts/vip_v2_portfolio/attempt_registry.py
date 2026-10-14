"""Single-append synthetic attempt consumption and lease reservation.

This is a local control-plane experiment. It neither creates READY state nor
provides operational authorization or hostile same-process protection. The
injected expected-head append does not prevent whole-state rollback, direct
external writers that bypass the store protocol, or ABA to an earlier OID.
"""

from __future__ import annotations

from .contracts import AdmissionIntent
from .journal import AppendOnlyJournal
from .lease_registry import LeaseRegistryError
from .profile_a_grant_bridge import (
    ATTEMPT_STATUS,
    OPERATION_STATUS,
    SOURCE_BINDING_STATUS,
    ProfileAGrantBridgeResult,
)


class AttemptRegistryError(ValueError):
    """Attempt consumption or its associated lease cannot be recorded."""


class AttemptRegistry:
    def __init__(self, journal: AppendOnlyJournal):
        if not isinstance(journal, AppendOnlyJournal):
            raise TypeError("journal must be an AppendOnlyJournal")
        self._journal = journal

    def consume(
        self,
        intent: AdmissionIntent,
        bridge: ProfileAGrantBridgeResult,
        *,
        expected_head: str | None,
    ) -> str:
        if type(intent) is not AdmissionIntent:
            raise AttemptRegistryError("exact AdmissionIntent is required")
        if type(bridge) is not ProfileAGrantBridgeResult or not bridge._has_verified_provenance():
            raise AttemptRegistryError("Profile A bridge verification provenance is required")
        if (
            bridge.attempt_status != ATTEMPT_STATUS
            or bridge.operation_status != OPERATION_STATUS
            or bridge.source_binding_status != SOURCE_BINDING_STATUS
        ):
            raise AttemptRegistryError("Profile A bridge labels changed")
        binding = bridge.binding
        profile = bridge.profile_a_grant
        if (
            binding.portfolio_id != intent.portfolio_id
            or binding.h0_id != intent.h0_id
            or binding.node_id != intent.node_id
            or binding.source_sha != intent.source_sha
            or binding.grant_id != intent.grant_id
            or binding.attempt_id != intent.attempt_id
            or binding.source_tree is None
            or binding.intent_contract_name is None
            or binding.consumed_contracts is None
            or binding.operation is None
            or not binding.paths
            or not binding.command_argv
            or binding.resource not in intent.resource_keys
            or binding.issuer_id is None
            or binding.signature_namespace is None
            or type(binding.revocation_sequence) is not int
            or binding.revocation_snapshot_digest is None
        ):
            raise AttemptRegistryError("bridge binding does not match complete AdmissionIntent context")
        contracts = dict(binding.consumed_contracts)
        if contracts.get(binding.intent_contract_name) != intent.contract_sha:
            raise AttemptRegistryError("named consumed contract differs from AdmissionIntent")
        if tuple(binding.paths) != tuple(intent.requested_paths) or tuple(intent.resource_keys) != (binding.resource,):
            raise AttemptRegistryError("intent paths or resource differ from verified binding")
        if (
            profile.grant_id != intent.grant_id
            or profile.attempt_id != intent.attempt_id
            or profile.source_commit != intent.source_sha
            or profile.issuer_id != binding.issuer_id
            or profile.revocation_sequence != binding.revocation_sequence
            or profile.revocation_snapshot_digest != binding.revocation_snapshot_digest
        ):
            raise AttemptRegistryError("Profile A result differs from verified binding")

        entries = self._journal.entries()
        leases: dict[str, dict[str, str]] = {}
        consumed: set[str] = set()
        for entry in entries:
            payload = entry["payload"]
            if payload.get("kind") == "attempt_consumption":
                attempt_id = payload.get("attempt_id")
                if isinstance(attempt_id, str):
                    consumed.add(attempt_id)
            if payload.get("kind") in {"lease_transition", "attempt_consumption"}:
                raw = payload.get("leases")
                if not isinstance(raw, dict):
                    raise AttemptRegistryError("journal lease snapshot is invalid")
                leases = {}
                for key, claim in raw.items():
                    if not isinstance(key, str) or not isinstance(claim, dict):
                        raise AttemptRegistryError("journal lease snapshot entry is invalid")
                    if key != claim.get("resource_key") or set(claim) != {"attempt_id", "lease_id", "owner", "resource_key"}:
                        raise AttemptRegistryError("journal lease snapshot claim is invalid")
                    if any(not isinstance(value, str) or not value for value in claim.values()):
                        raise AttemptRegistryError("journal lease snapshot claim is invalid")
                    leases[key] = dict(claim)
        if intent.attempt_id in consumed:
            raise AttemptRegistryError("attempt has already been consumed")
        resource = binding.resource
        if resource in leases:
            raise LeaseRegistryError("resource already has an active lease")
        lease = {
            "attempt_id": intent.attempt_id,
            "lease_id": f"lease:{intent.attempt_id}",
            "owner": intent.node_id,
            "resource_key": resource,
        }
        leases[resource] = lease
        payload = {
            "kind": "attempt_consumption",
            "portfolio_id": intent.portfolio_id,
            "h0_id": intent.h0_id,
            "node_id": intent.node_id,
            "source_commit": intent.source_sha,
            "source_tree": binding.source_tree,
            "grant_id": intent.grant_id,
            "attempt_id": intent.attempt_id,
            "contract_sha": intent.contract_sha,
            "intent_contract_name": binding.intent_contract_name,
            "consumed_contracts": contracts,
            "operation": binding.operation,
            "paths": list(binding.paths),
            "command_argv": list(binding.command_argv),
            "resource": resource,
            "issuer_id": binding.issuer_id,
            "signature_namespace": binding.signature_namespace,
            "revoked": False,
            "revocation_sequence": binding.revocation_sequence,
            "revocation_snapshot_digest": binding.revocation_snapshot_digest,
            "time_assurance": binding.time_assurance,
            "time_continuity": binding.time_continuity,
            "trust_capability": binding.trust_capability,
            "rollback_status": binding.rollback_status,
            "attempt_status": bridge.attempt_status,
            "operation_status": bridge.operation_status,
            "source_binding_status": bridge.source_binding_status,
            "lease": lease,
            "leases": leases,
        }
        return self._journal.append(payload, expected_head=expected_head)

