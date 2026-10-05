from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import inspect
import json

import pytest

from vip_fvs import enumeration_contracts as contracts
from vip_fvs.enumeration_store import (
    EnumerationStore,
    TrustRegistryReleasePin,
    load_trust_registry_from_bytes,
    verify_registry_pin,
)
_TASK4_MODULES_EXIST = all(
    importlib.util.find_spec(name) is not None
    for name in ("vip_fvs.source_scope_view", "vip_fvs.scope_enumeration_policy")
)
if _TASK4_MODULES_EXIST:
    from vip_fvs.scope_enumeration_policy import ScopePolicyRefused, issue_scope_policy, resolve_scope_policy
    from vip_fvs.source_scope_view import (
        STABILITY_LEASE_DISPOSITION,
        STABILITY_LEASE_SUPPORTED,
        SourceScopeViewRefused,
        resolve_stable_source_view,
    )


POLICY = {"rule": "exact-scope-view-test"}
POLICY_DIGEST = hashlib.sha256(
    json.dumps(
        {"schema_version": "vip_fvs.scope_enumeration_policy_config.v1", "configuration": POLICY},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
).hexdigest()
ISSUER = "synthetic-scope-policy-issuer"
def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _synthetic_registry(generation=1, roles=("ENUMERATE_SOURCE_SCOPE_POLICY",)):
    raw = contracts.canonical_json_bytes(
        {
            "schema_version": "vip_fvs.enumeration_trust_registry.v1",
            "registry_generation": generation,
            "producers": [],
            "issuers": [
                {
                    "issuer_id": ISSUER,
                    "roles": list(roles),
                    "allowed_policy_config_digests": [POLICY_DIGEST] if "ENUMERATE_SOURCE_SCOPE_POLICY" in roles else [],
                    "status": "ACCEPTED",
                }
            ],
        }
    )
    generation, digest, producers, issuers = load_trust_registry_from_bytes(raw)
    return verify_registry_pin(
        (generation, digest, producers, issuers), TrustRegistryReleasePin(generation, digest)
    )


class SyntheticStore(EnumerationStore):
    def __init__(self, root, registry=None, writer=ISSUER):
        super().__init__(root, authenticated_writer_provider=lambda: writer)
        self.registry = registry or _synthetic_registry()
        self.pin = TrustRegistryReleasePin(self.registry.registry_generation, self.registry.registry_digest)

    def _require_pinned_registry(self):
        return verify_registry_pin(self.registry, self.pin)


_UNSET = object()


class TrapAdapter:
    def __init__(self, *, scope="archive:synthetic-a", token="snapshot:42", before="generation:42", after="generation:42", proof_kind=None, proof_ref=_UNSET, corrupt_digest=False, members="immutable-generation"):
        self.scope = scope
        self.token = token
        self.before = before
        self.after = after
        self.proof_kind = proof_kind or ("IMMUTABLE_SNAPSHOT" if token else "STABILITY_LEASE")
        self.proof_ref = proof_ref
        self.corrupt_digest = corrupt_digest
        self.members = members
        self.enumeration_calls = 0

    def resolve_scope_definition(self, source_scope_id):
        assert source_scope_id == self.scope
        return {"source_adapter_id": "synthetic-adapter", "definition": {"root": "opaque-root-a", "include": ["video"]}}

    def acquire_stable_source_view(self, source_scope_id, scope_definition_digest):
        descriptor = {"generation": self.token, "members": self.members}
        adapter_id = "synthetic-adapter"
        view_digest = contracts.source_view_digest(
            source_scope_id=source_scope_id,
            scope_definition_digest=scope_definition_digest,
            source_adapter_id=adapter_id,
            source_view_ref=self.token,
            source_view_descriptor_digest=contracts.source_view_descriptor_digest(descriptor),
        )
        return {
            "source_scope_id": source_scope_id,
            "scope_definition_digest": scope_definition_digest,
            "source_view_ref": self.token,
            "source_view_descriptor": descriptor,
            "source_view_digest": "0" * 64 if self.corrupt_digest else view_digest,
            "proof_kind": self.proof_kind,
            "proof_ref": self.proof_ref if self.proof_ref is not _UNSET else (self.token if self.proof_kind == "IMMUTABLE_SNAPSHOT" else "stability-lease:42"),
            "membership_generation_before": self.before,
            "membership_generation_after": self.after,
        }

    def enumerate_members(self, source_view):
        self.enumeration_calls += 1
        raise AssertionError("Task 4 must never enumerate members")


def _view(adapter=None, **kwargs):
    adapter = adapter or TrapAdapter()
    return adapter, resolve_stable_source_view(adapter, source_scope_id=adapter.scope, **kwargs)


def _issue(store, view, decision="ALLOW", **kwargs):
    issued_at = kwargs.pop("issued_at", _stamp(datetime.now(timezone.utc) - timedelta(minutes=1)))
    not_before = kwargs.pop("not_before", _stamp(datetime.now(timezone.utc) - timedelta(minutes=1)))
    expires_at = kwargs.pop("expires_at", _stamp(datetime.now(timezone.utc) + timedelta(minutes=1)))
    return issue_scope_policy(
        view,
        store,
        decision_id="c03:scope-policy:550e8400-e29b-41d4-a716-446655440000",
        policy_configuration=POLICY,
        decision=decision,
        issued_at=issued_at,
        not_before=not_before,
        expires_at=expires_at,
        **kwargs,
    )


def test_task4_modules_are_implemented_before_authority_tests_run():
    assert _TASK4_MODULES_EXIST, "Task 4 source-view and policy modules are missing"
    assert STABILITY_LEASE_SUPPORTED is False
    assert STABILITY_LEASE_DISPOSITION == "FAIL_CLOSED_PENDING_REVIEWED_LIFETIME_CONTRACT"


def test_exact_snapshot_view_resolves_immutable_scope_and_view_digests():
    adapter, view = _view()
    definition_digest = _digest(
        {
            "schema_version": "vip_fvs.source_scope_definition.v1",
            "source_scope_id": "archive:synthetic-a",
            "source_adapter_id": "synthetic-adapter",
            "adapter_definition_digest": _digest(
                {"schema_version": "vip_fvs.source_adapter_scope_definition.v1", "definition": {"root": "opaque-root-a", "include": ["video"]}}
            ),
        }
    )
    view_digest = _digest(
        {
            "schema_version": "vip_fvs.source_view.v1",
            "source_scope_id": "archive:synthetic-a",
            "scope_definition_digest": definition_digest,
            "source_adapter_id": "synthetic-adapter",
            "source_view_ref": "snapshot:42",
            "source_view_descriptor_digest": _digest(
                {"schema_version": "vip_fvs.source_view_descriptor.v1", "descriptor": {"generation": "snapshot:42", "members": "immutable-generation"}}
            ),
        }
    )
    assert view.source_scope_id == "archive:synthetic-a"
    assert view.scope_definition_digest == definition_digest
    assert view.source_view_ref == "snapshot:42"
    assert view.source_view_digest == view_digest
    with pytest.raises((FrozenInstanceError, AttributeError)):
        view.source_view_ref = "snapshot:other"
    assert adapter.enumeration_calls == 0


def test_wrong_scope_definition_and_view_scope_replay_are_refused():
    adapter = TrapAdapter()
    with pytest.raises(SourceScopeViewRefused, match="SCOPE_DEFINITION_MISMATCH"):
        resolve_stable_source_view(adapter, source_scope_id=adapter.scope, expected_scope_definition_digest="0" * 64)

    class ReplayAdapter(TrapAdapter):
        def acquire_stable_source_view(self, source_scope_id, scope_definition_digest):
            result = super().acquire_stable_source_view(source_scope_id, scope_definition_digest)
            result["source_scope_id"] = "archive:other-scope"
            return result

    with pytest.raises(SourceScopeViewRefused, match="SCOPE_MISMATCH"):
        resolve_stable_source_view(ReplayAdapter(), source_scope_id="archive:synthetic-a")
    assert adapter.enumeration_calls == 0


def test_mutation_during_acquisition_and_unavailable_snapshot_are_not_observed():
    mutating = TrapAdapter(before="generation:42", after="generation:43")
    with pytest.raises(SourceScopeViewRefused, match="UNSTABLE_SOURCE_VIEW") as mutation:
        resolve_stable_source_view(mutating, source_scope_id=mutating.scope)
    assert mutation.value.completeness == "NOT_OBSERVED"

    unavailable = TrapAdapter(token="", before="", after="")
    with pytest.raises(SourceScopeViewRefused, match="UNSTABLE_SOURCE_VIEW") as missing:
        resolve_stable_source_view(unavailable, source_scope_id=unavailable.scope)
    assert missing.value.completeness == "NOT_OBSERVED"
    assert mutating.enumeration_calls == unavailable.enumeration_calls == 0


@pytest.mark.parametrize(
    "proof_ref,before,after",
    [
        ("stability-lease:forged", "generation:42", "generation:42"),
        ("", "generation:42", "generation:42"),
        (None, "generation:42", "generation:42"),
        ("stability-lease:forged", "generation:42", "generation:43"),
        ("stability-lease:forged", "", ""),
    ],
)
def test_stability_lease_never_establishes_a_stable_view(proof_ref, before, after):
    adapter = TrapAdapter(
        token="snapshot:forged",
        before=before,
        after=after,
        proof_kind="STABILITY_LEASE",
        proof_ref=proof_ref,
    )
    with pytest.raises(SourceScopeViewRefused, match="UNSTABLE_SOURCE_VIEW") as refusal:
        resolve_stable_source_view(adapter, source_scope_id=adapter.scope)
    assert refusal.value.availability == "NOT_OBSERVED"
    assert refusal.value.completeness == "NOT_OBSERVED"
    assert adapter.enumeration_calls == 0


def test_fabricated_stability_lease_cannot_issue_or_resolve_an_allow(tmp_path):
    adapter = TrapAdapter(
        token="snapshot:forged",
        proof_kind="STABILITY_LEASE",
        proof_ref="stability-lease:forged",
    )
    store = SyntheticStore(tmp_path)
    with pytest.raises(SourceScopeViewRefused, match="UNSTABLE_SOURCE_VIEW"):
        view = resolve_stable_source_view(adapter, source_scope_id=adapter.scope)
        _issue(store, view)
    assert list(tmp_path.iterdir()) == []
    assert adapter.enumeration_calls == 0


def test_immutable_snapshot_proof_reference_must_equal_exact_view_reference():
    adapter = TrapAdapter(proof_ref="snapshot:other")
    with pytest.raises(SourceScopeViewRefused, match="UNSTABLE_SOURCE_VIEW") as refusal:
        resolve_stable_source_view(adapter, source_scope_id=adapter.scope)
    assert refusal.value.availability == "NOT_OBSERVED"
    assert refusal.value.completeness == "NOT_OBSERVED"
    assert adapter.enumeration_calls == 0


def test_boolean_trusted_view_and_mutable_or_cross_scope_view_are_rejected():
    adapter = TrapAdapter()
    with pytest.raises(TypeError):
        resolve_stable_source_view(adapter, source_scope_id=adapter.scope, trusted_view=True)
    with pytest.raises(SourceScopeViewRefused, match="UNSTABLE_SOURCE_VIEW"):
        resolve_stable_source_view(TrapAdapter(token="", before="generation:42", after="generation:43", proof_kind="STABILITY_LEASE"), source_scope_id="archive:synthetic-a")
    with pytest.raises(SourceScopeViewRefused, match="SOURCE_VIEW_MISMATCH"):
        resolve_stable_source_view(TrapAdapter(corrupt_digest=True), source_scope_id="archive:synthetic-a")
    assert adapter.enumeration_calls == 0


def test_only_exact_durable_current_allow_resolves_and_task4_never_enumerates(tmp_path):
    adapter, view = _view()
    store = SyntheticStore(tmp_path)
    issued = _issue(store, view)
    resolved = resolve_scope_policy(issued.decision_id, store, expected_view=view)
    assert resolved.decision.decision == "ALLOW"
    assert resolved.decision.source_scope_id == view.source_scope_id
    assert resolved.decision.scope_definition_digest == view.scope_definition_digest
    assert resolved.decision.source_view_ref == view.source_view_ref
    assert resolved.decision.source_view_digest == view.source_view_digest
    assert store.get_policy_decision(issued.decision_id) == issued
    assert store.get_revocation_status(issued.decision_id) == "UNREVOKED"
    assert adapter.enumeration_calls == 0


@pytest.mark.parametrize(
    "scope,kwargs,match",
    [
        ("archive:*", {}, "wildcard"),
        ("archive:synthetic-a", {"decision": "DENY"}, "not ALLOW"),
    ],
)
def test_wildcard_and_deny_never_resolve_as_enumeration_allow(tmp_path, scope, kwargs, match):
    adapter = TrapAdapter(scope=scope)
    if "wildcard" in match:
        with pytest.raises(SourceScopeViewRefused, match="wildcard"):
            resolve_stable_source_view(adapter, source_scope_id=scope)
        return
    _, view = _view()
    store = SyntheticStore(tmp_path)
    decision = _issue(store, view, **kwargs)
    with pytest.raises(ScopePolicyRefused, match=match):
        resolve_scope_policy(decision.decision_id, store, expected_view=view)
    assert adapter.enumeration_calls == 0


@pytest.mark.parametrize("field,value", [
    ("source_scope_id", "archive:other"),
    ("scope_definition_digest", "1" * 64),
    ("source_view_ref", "snapshot:other"),
    ("source_view_digest", "2" * 64),
])
def test_policy_resolution_refuses_every_exact_view_binding_substitution(tmp_path, field, value):
    _, view = _view()
    store = SyntheticStore(tmp_path)
    decision = _issue(store, view)
    if field == "source_scope_id":
        altered_adapter = TrapAdapter(scope="archive:other")
        altered_view = resolve_stable_source_view(altered_adapter, source_scope_id="archive:other")
    elif field == "scope_definition_digest":
        class AlteredDefinitionAdapter(TrapAdapter):
            def resolve_scope_definition(self, source_scope_id):
                return {"source_adapter_id": "synthetic-adapter", "definition": {"root": "opaque-root-a", "include": ["other"]}}
        altered_view = resolve_stable_source_view(AlteredDefinitionAdapter(), source_scope_id="archive:synthetic-a")
    elif field == "source_view_ref":
        altered_view = resolve_stable_source_view(TrapAdapter(token="snapshot:other"), source_scope_id="archive:synthetic-a")
    else:
        altered_view = resolve_stable_source_view(TrapAdapter(members="different-membership"), source_scope_id="archive:synthetic-a")
    with pytest.raises(ScopePolicyRefused, match="SOURCE_VIEW_MISMATCH"):
        resolve_scope_policy(decision.decision_id, store, expected_view=altered_view)


def test_policy_issuer_is_store_derived_and_wrong_role_or_spoofed_identity_fails(tmp_path):
    _, view = _view()
    wrong_store = SyntheticStore(tmp_path, writer="synthetic-unregistered-issuer")
    with pytest.raises(ValueError, match="UNKNOWN_ISSUER"):
        _issue(wrong_store, view)

    wrong_role = _synthetic_registry(roles=("ENUMERATION_RECEIPT",))
    with pytest.raises(ScopePolicyRefused, match="WRONG_ISSUER_ROLE"):
        _issue(SyntheticStore(tmp_path / "wrong-role", registry=wrong_role), view)
    assert "issuer_id" not in inspect.signature(issue_scope_policy).parameters


def test_resolver_rejects_a_durable_decision_with_wrong_purpose(tmp_path):
    _, view = _view()
    decision = _issue(SyntheticStore(tmp_path / "source"), view)
    store = SyntheticStore(tmp_path / "tampered")
    altered_body = decision.to_dict()
    altered_body["purpose"] = "ENUMERATE_REVISION"
    altered_body.pop("decision_digest")
    altered_body["decision_digest"] = contracts.canonical_digest(altered_body)
    store.create_once_bytes(
        f"decision:{decision.decision_id}",
        contracts.canonical_json_bytes(altered_body),
    )
    store.create_once_bytes(store._revocation_stream_id(decision.decision_id), b'{"status":"UNREVOKED"}')
    store._record_authority_event("decision", decision.decision_id)
    with pytest.raises(ScopePolicyRefused, match="UNRESOLVED"):
        resolve_scope_policy(decision.decision_id, store, expected_view=view)


@pytest.mark.parametrize("future", [False, True])
def test_expired_or_not_yet_effective_policy_is_refused(tmp_path, future):
    _, view = _view()
    store = SyntheticStore(tmp_path)
    now = datetime.now(timezone.utc)
    if future:
        decision = _issue(store, view, issued_at=_stamp(now), not_before=_stamp(now + timedelta(minutes=1)), expires_at=_stamp(now + timedelta(minutes=2)))
    else:
        decision = _issue(store, view, issued_at=_stamp(now - timedelta(minutes=3)), not_before=_stamp(now - timedelta(minutes=2)), expires_at=_stamp(now - timedelta(minutes=1)))
    with pytest.raises(ScopePolicyRefused, match="DECISION_NOT_EFFECTIVE"):
        resolve_scope_policy(decision.decision_id, store, expected_view=view)


def test_revoked_unresolved_or_registry_drifted_policy_is_refused(tmp_path):
    from vip_fvs.enumeration_contracts import RevocationRecord, canonical_digest

    _, view = _view()
    store = SyntheticStore(tmp_path / "revoked")
    decision = _issue(store, view)
    body = {
        "schema_version": "vip_fvs.scope_policy_revocation.v1",
        "revocation_id": "c03:policy-revocation:650e8400-e29b-41d4-a716-446655440000",
        "decision_id": decision.decision_id,
        "decision_digest": decision.decision_digest,
        "issuer_id": ISSUER,
        "revoked_at": "2026-10-05T12:00:00.000000Z",
        "reason_code": "POLICY_WITHDRAWN",
    }
    revocation = RevocationRecord(**(body | {"revocation_digest": canonical_digest(body) }))
    # Task 3's revocation writer currently selects decision_id as the typed
    # record identity; seed the same create-once record and authority event
    # through its lower-level synthetic store primitives to exercise resolution.
    store.create_once_bytes(
        f"revocation:{revocation.revocation_id}",
        contracts.canonical_json_bytes(revocation.to_dict()),
    )
    store._record_authority_event("revocation", revocation.revocation_id)
    assert store.get_revocation_status(decision.decision_id) == "REVOKED"
    with pytest.raises(ScopePolicyRefused):
        resolve_scope_policy(decision.decision_id, store, expected_view=view)

    unresolved_store = SyntheticStore(tmp_path / "unresolved")
    unresolved = _issue(unresolved_store, view)
    status = unresolved_store.record_path(unresolved_store._revocation_stream_id(unresolved.decision_id))
    status.unlink()
    with pytest.raises(ScopePolicyRefused, match="UNRESOLVED"):
        resolve_scope_policy(unresolved.decision_id, unresolved_store, expected_view=view)

    drift_store = SyntheticStore(tmp_path / "drift")
    drifted = _issue(drift_store, view)
    drift_store.registry = _synthetic_registry(generation=2)
    with pytest.raises(ScopePolicyRefused, match="REGISTRY"):
        resolve_scope_policy(drifted.decision_id, drift_store, expected_view=view)


def test_revision_scoped_or_plain_caller_decision_cannot_replace_scope_policy(tmp_path):
    _, view = _view()
    store = SyntheticStore(tmp_path)
    decision = _issue(store, view)
    with pytest.raises(ScopePolicyRefused, match="UNRESOLVED"):
        resolve_scope_policy("gate0-policy:revision-1", store, expected_view=view)
    with pytest.raises(ScopePolicyRefused):
        resolve_scope_policy(decision, store, expected_view=view)


def test_no_task4_call_enumerates_members_or_promotes_not_observed_to_complete(tmp_path):
    adapter = TrapAdapter(token="")
    with pytest.raises(SourceScopeViewRefused) as refusal:
        resolve_stable_source_view(adapter, source_scope_id=adapter.scope)
    assert refusal.value.availability == "NOT_OBSERVED"
    assert refusal.value.completeness == "NOT_OBSERVED"
    assert adapter.enumeration_calls == 0
    assert list(tmp_path.iterdir()) == []
