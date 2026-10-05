"""Durable exact-view policy issue and resolution for source-scope enumeration."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

from . import enumeration_contracts as contracts
from .enumeration_store import DurableRecordUnresolvedError, RegistryDriftError
from .source_scope_view import StableSourceView


class ScopePolicyRefused(ValueError):
    """A scope-policy decision is absent, stale, or does not bind this view."""

    def __init__(self, code: str, message: str | None = None) -> None:
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code


@dataclass(frozen=True, slots=True, init=False)
class ResolvedScopePolicy:
    """Sealed, current durable ALLOW result for one exact stable source view."""

    decision: contracts.ScopePolicyDecision
    registry_generation: int
    registry_digest: str
    authority_generation: int

    def __init__(self, decision, registry_generation, registry_digest, authority_generation, *, _seal):
        if _seal is not _POLICY_SEAL:
            raise TypeError("ResolvedScopePolicy values must come from policy resolution")
        object.__setattr__(self, "decision", decision)
        object.__setattr__(self, "registry_generation", registry_generation)
        object.__setattr__(self, "registry_digest", registry_digest)
        object.__setattr__(self, "authority_generation", authority_generation)


_POLICY_SEAL = object()


def _require_stable_view(view: Any) -> StableSourceView:
    if type(view) is not StableSourceView:
        raise ScopePolicyRefused("SOURCE_VIEW_MISMATCH", "policy requires a resolver-created stable source view")
    return view


def _trusted_now() -> datetime:
    """Read the process UTC clock; callers cannot supply an effectiveness time."""
    return datetime.now(timezone.utc)


def _binding_matches(decision: contracts.ScopePolicyDecision, view: StableSourceView) -> bool:
    return (
        decision.source_scope_id == view.source_scope_id
        and decision.scope_definition_digest == view.scope_definition_digest
        and decision.source_view_ref == view.source_view_ref
        and decision.source_view_digest == view.source_view_digest
        and decision.purpose == "ENUMERATE_SOURCE_SCOPE"
    )


def issue_scope_policy(
    stable_view: StableSourceView,
    store: Any,
    *,
    decision_id: str,
    policy_configuration: Mapping[str, Any],
    decision: str,
    issued_at: str,
    not_before: str,
    expires_at: str,
) -> contracts.ScopePolicyDecision:
    """Issue a decision using the trusted store principal, then resolve it durably."""
    view = _require_stable_view(stable_view)
    if decision not in {"ALLOW", "DENY"}:
        raise ScopePolicyRefused("INVALID_DECISION")
    try:
        writer = store._authenticated_writer()
        registry = store._require_pinned_registry()
        issuer = registry.require_issuer(writer, contracts.POLICY_ROLE)
        policy_digest = contracts.policy_configuration_digest(policy_configuration)
        if policy_digest not in issuer.allowed_policy_config_digests:
            raise ScopePolicyRefused("POLICY_CONFIG_MISMATCH")
        body = {
            "schema_version": contracts.POLICY_SCHEMA,
            "decision_id": decision_id,
            "source_scope_id": view.source_scope_id,
            "scope_definition_digest": view.scope_definition_digest,
            "source_view_ref": view.source_view_ref,
            "source_view_digest": view.source_view_digest,
            "purpose": "ENUMERATE_SOURCE_SCOPE",
            "decision": decision,
            "issuer_id": writer,
            "issued_at": issued_at,
            "not_before": not_before,
            "expires_at": expires_at,
            "revocation_ref": "c03:policy-revocation-status:" + decision_id.rsplit(":", 1)[-1],
            "policy_config_digest": policy_digest,
        }
        record = contracts.ScopePolicyDecision(
            **body,
            decision_digest=contracts.canonical_digest(body),
        )
        store.put_policy_decision(record)
        return record
    except ScopePolicyRefused:
        raise
    except (RegistryDriftError, DurableRecordUnresolvedError) as exc:
        code = "REGISTRY_DRIFT" if isinstance(exc, RegistryDriftError) else "DURABLE_RECORD_UNRESOLVED"
        raise ScopePolicyRefused(code) from exc
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        message = str(exc)
        code = next((candidate for candidate in (
            "UNKNOWN_ISSUER", "WRONG_ISSUER_ROLE", "ISSUER_REVOKED", "POLICY_CONFIG_MISMATCH",
            "REGISTRY_DRIFT", "DURABLE_RECORD_UNRESOLVED", "IDENTITY_PAYLOAD_CONFLICT",
        ) if candidate in message), "POLICY_ISSUANCE_REFUSED")
        raise ScopePolicyRefused(code) from exc


def _parse_timestamp(value: str) -> datetime:
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError) as exc:
        raise ScopePolicyRefused("INVALID_TRUSTED_TIME") from exc


def resolve_scope_policy(
    decision_id: str,
    store: Any,
    *,
    expected_view: StableSourceView,
) -> ResolvedScopePolicy:
    """Resolve only an exact, currently effective, durable ALLOW decision."""
    view = _require_stable_view(expected_view)
    trusted_now = _trusted_now()
    try:
        snapshot_before = store.snapshot_authority()
        registry_before = store._require_pinned_registry()
        record = store.get_policy_decision(decision_id)
        if not _binding_matches(record, view):
            raise ScopePolicyRefused("SOURCE_VIEW_MISMATCH")
        if record.issuer_id != store._authenticated_writer():
            raise ScopePolicyRefused("UNKNOWN_ISSUER", "decision issuer differs from authenticated policy principal")
        issuer = registry_before.require_issuer(record.issuer_id, contracts.POLICY_ROLE)
        if record.policy_config_digest not in issuer.allowed_policy_config_digests:
            raise ScopePolicyRefused("POLICY_CONFIG_MISMATCH")
        if not store._has_authority_event("decision", decision_id):
            raise ScopePolicyRefused("DURABLE_RECORD_UNRESOLVED")
        if record.decision != "ALLOW":
            raise ScopePolicyRefused("DECISION_DENY", "decision is not ALLOW")
        if not (_parse_timestamp(record.not_before) <= trusted_now < _parse_timestamp(record.expires_at)):
            raise ScopePolicyRefused("DECISION_NOT_EFFECTIVE", "decision is not effective at the trusted time")
        status = store.get_revocation_status(decision_id)
        if status != "UNREVOKED":
            raise ScopePolicyRefused("DECISION_REVOKED")
        registry_after = store._require_pinned_registry()
        snapshot_after = store.snapshot_authority()
        if (
            snapshot_before.authority_generation != snapshot_after.authority_generation
            or snapshot_before.registry_generation != snapshot_after.registry_generation
            or snapshot_before.trust_registry_digest != snapshot_after.trust_registry_digest
            or registry_before.registry_generation != registry_after.registry_generation
            or registry_before.registry_digest != registry_after.registry_digest
        ):
            raise ScopePolicyRefused("REGISTRY_OR_AUTHORITY_DRIFT")
        return ResolvedScopePolicy(
            record,
            registry_after.registry_generation,
            registry_after.registry_digest,
            snapshot_after.authority_generation,
            _seal=_POLICY_SEAL,
        )
    except ScopePolicyRefused:
        raise
    except (RegistryDriftError, DurableRecordUnresolvedError) as exc:
        code = "REGISTRY_DRIFT" if isinstance(exc, RegistryDriftError) else "DURABLE_RECORD_UNRESOLVED"
        raise ScopePolicyRefused(code) from exc
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        message = str(exc)
        code = next((candidate for candidate in (
            "REGISTRY_DRIFT", "AUTHORITY_GENERATION_CHANGED", "DURABLE_RECORD_UNRESOLVED",
            "UNKNOWN_ISSUER", "WRONG_ISSUER_ROLE", "ISSUER_REVOKED",
        ) if candidate in message), "POLICY_RESOLUTION_REFUSED")
        raise ScopePolicyRefused(code) from exc
