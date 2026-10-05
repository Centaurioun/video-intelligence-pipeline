from __future__ import annotations

from dataclasses import FrozenInstanceError
import hashlib
import json
from pathlib import Path

import pytest
import vip_fvs.enumeration_contracts as contracts

from vip_fvs.enumeration_contracts import (
    CompletedEnumerationAttempt,
    CompletedEnumerationReceipt,
    IssuerRegistryEntry,
    ProducerRegistryEntry,
    RevocationRecord,
    ScopePolicyDecision,
    canonical_json_bytes,
    completed_attempt_body,
    completed_attempt_digest,
    completed_receipt_body,
    completed_receipt_digest,
    create_once_bytes,
    empty_entry_set_digest,
    issuer_registry_entry_body,
    manifest_entry_set_digest,
    policy_decision_body,
    policy_decision_digest,
    producer_registry_entry_digest,
    producer_registry_entry_body,
    revocation_record_body,
    revocation_record_digest,
    registry_body,
    registry_digest,
    issuer_registry_entry_digest,
    scope_definition_digest,
    source_view_digest,
    validate_entry_set_binding,
    validate_attempt_policy_binding,
    validate_receipt_bindings,
    validate_revocation_binding,
)
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


ATTEMPT = {
    "schema_version": "vip_fvs.completed_enumeration_attempt.v1",
    "attempt_id": "c03:enum-attempt:123e4567-e89b-42d3-a456-426614174000",
    "source_scope_id": "adapter-x:scope-1",
    "scope_definition_digest": "1" * 64,
    "source_view_ref": "view:revision-7",
    "source_view_digest": "2" * 64,
    "snapshot_revision_id": "c03:snapshot-revision:123e4567-e89b-42d3-a456-426614174001",
    "entry_set_digest": "3" * 64,
    "entry_count": 1,
    "producer_id": "local.enumerator.v1",
    "configuration_digest": "4" * 64,
    "state": "COMPLETE",
    "started_at": "2026-10-05T10:00:00.000000Z",
    "finished_at": "2026-10-05T10:00:01.000000Z",
    "enumeration_artifact_ref": {"artifact_id": "c03-enumeration-artifact:sha256:" + "5" * 64, "artifact_digest": "5" * 64},
    "enumeration_artifact_digest": "5" * 64,
    "scope_policy_decision_ref": "c03:scope-policy:123e4567-e89b-42d3-a456-426614174002",
    "scope_policy_decision_digest": "196ad808ecb5172bdbd3343b3e268193dedc9a7d4f9e3262a5d46f0d9106760c",
    "failure_refs": [],
}

POLICY = {
    "schema_version": "vip_fvs.scope_policy_decision.v1",
    "decision_id": "c03:scope-policy:123e4567-e89b-42d3-a456-426614174002",
    "source_scope_id": "adapter-x:scope-1",
    "scope_definition_digest": "1" * 64,
    "source_view_ref": "view:revision-7",
    "source_view_digest": "2" * 64,
    "purpose": "ENUMERATE_SOURCE_SCOPE",
    "decision": "ALLOW",
    "issuer_id": "policy.authority",
    "issued_at": "2026-10-05T09:59:00.000000Z",
    "not_before": "2026-10-05T10:00:00.000000Z",
    "expires_at": "2026-10-05T11:00:00.000000Z",
    "revocation_ref": "c03:policy-revocation-status:123e4567-e89b-42d3-a456-426614174002",
    "policy_config_digest": "7" * 64,
}

RECEIPT = {
    "schema_version": "vip_fvs.completed_enumeration_receipt.v1",
    "receipt_id": "c03:enum-receipt:123e4567-e89b-42d3-a456-426614174003",
    "attempt_id": ATTEMPT["attempt_id"],
    "source_scope_id": ATTEMPT["source_scope_id"],
    "scope_definition_digest": ATTEMPT["scope_definition_digest"],
    "source_view_ref": ATTEMPT["source_view_ref"],
    "source_view_digest": ATTEMPT["source_view_digest"],
    "snapshot_revision_id": ATTEMPT["snapshot_revision_id"],
    "enumeration_status": "COMPLETE",
    "entry_set_digest": ATTEMPT["entry_set_digest"],
    "entry_count": 1,
    "enumeration_artifact_ref": ATTEMPT["enumeration_artifact_ref"],
    "enumeration_artifact_digest": ATTEMPT["enumeration_artifact_digest"],
    "scope_policy_decision_ref": ATTEMPT["scope_policy_decision_ref"],
    "scope_policy_decision_digest": ATTEMPT["scope_policy_decision_digest"],
    "producer_id": ATTEMPT["producer_id"],
    "configuration_digest": ATTEMPT["configuration_digest"],
    "receipt_issuer_id": "receipt.authority",
    "scope_policy_issuer_id": POLICY["issuer_id"],
    "producer_registry_record_digest": "8" * 64,
    "receipt_issuer_registry_record_digest": "9" * 64,
    "policy_issuer_registry_record_digest": "a" * 64,
    "trust_registry_digest": "b" * 64,
    "issued_at": "2026-10-05T10:00:02.000000Z",
}


def _record(cls, values):
    digest_fields = {
        CompletedEnumerationAttempt: "attempt_digest",
        ScopePolicyDecision: "decision_digest",
        CompletedEnumerationReceipt: "receipt_digest",
        RevocationRecord: "revocation_digest",
    }
    digest_field = digest_fields[cls]
    body = {key: value for key, value in values.items() if key != digest_field}
    digest = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    ).hexdigest()
    return cls.from_dict(body | {digest_field: digest})


def test_completed_attempt_is_frozen_and_has_exact_closed_fields():
    record = _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "c" * 64})
    assert set(record.to_dict()) == set(ATTEMPT) | {"attempt_digest"}
    with pytest.raises(FrozenInstanceError):
        record.state = "PARTIAL"
    with pytest.raises(ValueError, match="unknown"):
        _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "c" * 64, "extra": 1})
    missing = dict(ATTEMPT)
    del missing["source_view_ref"]
    with pytest.raises(ValueError, match="missing"):
        _record(CompletedEnumerationAttempt, missing | {"attempt_digest": "c" * 64})


@pytest.mark.parametrize("state", ["RUNNING", "UNKNOWN"])
def test_completed_attempt_rejects_nonterminal_or_unknown_state(state):
    with pytest.raises(ValueError, match="state"):
        _record(CompletedEnumerationAttempt, ATTEMPT | {"state": state, "attempt_digest": "c" * 64})


@pytest.mark.parametrize("bad_count", [True, 1.0, "1", -1, 2**63])
def test_attempt_count_is_a_bounded_json_integer_never_bool(bad_count):
    with pytest.raises((TypeError, ValueError), match="entry_count"):
        _record(CompletedEnumerationAttempt, ATTEMPT | {"entry_count": bad_count, "attempt_digest": "c" * 64})


@pytest.mark.parametrize("bad_id", ["c03:enum-attempt:not-a-uuid", "c03:enum-attempt:123e4567-e89b-12d3-a456-426614174000", "c03:enum-attempt:123E4567-E89B-42D3-A456-426614174000"])
def test_attempt_rejects_malformed_non_v4_or_noncanonical_uuid(bad_id):
    with pytest.raises(ValueError, match="attempt_id"):
        _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_id": bad_id, "attempt_digest": "c" * 64})


@pytest.mark.parametrize("bad_time", ["2026-10-05T10:00:00Z", "2026-10-05T10:00:00.000000+00:00", "2026-10-05T10:00:60.000000Z", "2026-10-05T10:00:00.000000z"])
def test_attempt_rejects_noncanonical_or_invalid_timestamps(bad_time):
    with pytest.raises(ValueError, match="started_at"):
        _record(CompletedEnumerationAttempt, ATTEMPT | {"started_at": bad_time, "attempt_digest": "c" * 64})


def test_attempt_finished_time_cannot_precede_start_and_digests_are_sha256():
    with pytest.raises(ValueError, match="finished_at"):
        _record(CompletedEnumerationAttempt, ATTEMPT | {"finished_at": "2026-10-05T09:59:59.000000Z", "attempt_digest": "c" * 64})
    with pytest.raises(ValueError, match="attempt_digest"):
        CompletedEnumerationAttempt.from_dict(ATTEMPT | {"attempt_digest": "C" * 64})


def test_failure_refs_are_sorted_unique_exact_references():
    for refs in (["z", "a"], ["a", "a"], [""]):
        with pytest.raises(ValueError, match="failure_refs"):
            _record(CompletedEnumerationAttempt, ATTEMPT | {"failure_refs": refs, "attempt_digest": "c" * 64})


def test_only_complete_attempt_can_be_receipt_eligible():
    assert _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "c" * 64}).receipt_eligible is True
    for state in ("PARTIAL", "FAILED", "CANCELLED"):
        record = _record(CompletedEnumerationAttempt, ATTEMPT | {"state": state, "attempt_digest": "c" * 64})
        assert record.receipt_eligible is False
        with pytest.raises(ValueError, match="COMPLETE"):
            _record(CompletedEnumerationReceipt, RECEIPT | {"enumeration_status": state, "receipt_digest": "d" * 64})


def test_policy_decision_binds_exact_scope_and_paired_view_with_trusted_role_name():
    policy = _record(ScopePolicyDecision, POLICY | {"decision_digest": "d" * 64})
    assert policy.purpose == "ENUMERATE_SOURCE_SCOPE"
    for updates in ({"purpose": "DISCOVER"}, {"decision": "MAYBE"}, {"source_scope_id": "*"}, {"source_view_ref": ""}, {"source_view_digest": "not-a-digest"}):
        with pytest.raises(ValueError):
            _record(ScopePolicyDecision, POLICY | updates | {"decision_digest": "d" * 64})
    with pytest.raises(ValueError, match="binding"):
        validate_attempt_policy_binding(
            _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "c" * 64}),
            _record(ScopePolicyDecision, POLICY | {"source_view_ref": "view:other", "decision_digest": "d" * 64}),
        )


def test_policy_rejects_issuer_or_revision_substitution():
    with pytest.raises(ValueError, match="issuer_id"):
        _record(ScopePolicyDecision, POLICY | {"issuer_id": "UpperCase", "decision_digest": "d" * 64})
    with pytest.raises(ValueError, match="unknown"):
        _record(ScopePolicyDecision, POLICY | {"snapshot_revision_id": ATTEMPT["snapshot_revision_id"]})


def test_receipt_is_closed_complete_and_exactly_binds_scope_view_revision_policy_and_issuers():
    record = _record(CompletedEnumerationReceipt, RECEIPT | {"receipt_digest": "d" * 64})
    assert record.enumeration_status == "COMPLETE"
    assert record.scope_policy_issuer_id == "policy.authority"
    with pytest.raises(ValueError, match="unknown"):
        _record(CompletedEnumerationReceipt, RECEIPT | {"receipt_digest": "d" * 64, "entries": []})
    with pytest.raises(ValueError, match="receipt_issuer_id"):
        _record(CompletedEnumerationReceipt, RECEIPT | {"receipt_issuer_id": "bad issuer", "receipt_digest": "d" * 64})
    with pytest.raises(ValueError, match="entry_count"):
        _record(CompletedEnumerationReceipt, RECEIPT | {"entry_count": True, "receipt_digest": "d" * 64})


def test_registry_entries_and_revocation_record_enforce_exact_values():
    producer = {
        "producer_id": "local.enumerator.v1", "implementation_id": "vip_fvs.enumerator:run",
        "implementation_digest": "1" * 64, "allowed_configuration_digests": ["2" * 64, "3" * 64],
        "artifact_schema_version": "vip_fvs.completed_enumeration_artifact.v1", "status": "ACCEPTED",
    }
    issuer = {
        "issuer_id": "policy.authority", "roles": ["ENUMERATE_SOURCE_SCOPE_POLICY"],
        "allowed_policy_config_digests": ["4" * 64], "status": "ACCEPTED",
    }
    revocation = {
        "schema_version": "vip_fvs.scope_policy_revocation.v1",
        "revocation_id": "c03:policy-revocation:123e4567-e89b-42d3-a456-426614174004",
        "decision_id": POLICY["decision_id"], "decision_digest": "196ad808ecb5172bdbd3343b3e268193dedc9a7d4f9e3262a5d46f0d9106760c",
        "issuer_id": "policy.authority", "revoked_at": "2026-10-05T10:00:03.000000Z",
        "reason_code": "POLICY_WITHDRAWN",
    }
    assert set(producer_registry_entry_body(producer)) == set(producer)
    assert set(issuer_registry_entry_body(issuer)) == set(issuer)
    producer_value = ProducerRegistryEntry.from_dict(producer)
    issuer_value = IssuerRegistryEntry.from_dict(issuer)
    assert producer_value.producer_id == "local.enumerator.v1"
    assert issuer_value.roles == ("ENUMERATE_SOURCE_SCOPE_POLICY",)
    with pytest.raises(FrozenInstanceError):
        issuer_value.issuer_id = "producer.selected"
    assert producer_registry_entry_digest(producer_value) == "ba01b3d2730f8bdb263550acc61b137ec9c0e394cb3e0c39c3a7abddedebf677"
    assert issuer_registry_entry_digest(issuer_value) == "0c444cb230ff3ae24f394b9066e4fccc6ab9001cd558cc6099a0dce78a95f7c8"
    registry = registry_body(registry_generation=2, producers=(producer_value,), issuers=(issuer_value,))
    assert registry["registry_generation"] == 2
    assert registry_digest(registry_generation=2, producers=(producer_value,), issuers=(issuer_value,)) == "d9ef8494f28d80c0caefa607f29fe263fbd8a3ed572d36806c50980fdd45e0ca"
    sealed_revocation = _record(RevocationRecord, revocation | {"revocation_digest": "0" * 64})
    assert set(revocation_record_body(sealed_revocation)) == set(revocation) - {"revocation_digest"}
    assert revocation_record_digest(sealed_revocation) == "969090d33acc41629afa098f8d039e0baac355707e230b0d0b3f473f55680da9"
    for bad in (producer | {"unreviewed": True}, producer | {"allowed_configuration_digests": ["3" * 64, "2" * 64]}, producer | {"status": "ENABLED"}):
        with pytest.raises(ValueError):
            producer_registry_entry_body(bad)
    for forbidden in ("issuer_id", "receipt_issuer_id", "scope_policy_issuer_id"):
        with pytest.raises(ValueError, match="unknown"):
            producer_registry_entry_body(producer | {forbidden: "producer.selected"})
    with pytest.raises(ValueError):
        issuer_registry_entry_body(issuer | {"roles": ["ENUMERATION_RECEIPT", "ENUMERATE_SOURCE_SCOPE_POLICY"]})
    with pytest.raises(ValueError, match="reason_code"):
        _record(RevocationRecord, revocation | {"reason_code": "FREEFORM", "revocation_digest": "0" * 64})
    with pytest.raises(ValueError, match="revoked_at"):
        bad_revocation = _record(RevocationRecord, revocation | {"revocation_digest": "0" * 64, "revoked_at": "2026-10-05T09:58:59.000000Z"})
        validate_revocation_binding(_record(ScopePolicyDecision, POLICY), bad_revocation)


def test_canonical_json_preserves_unicode_and_uses_exact_compact_sorted_encoding():
    assert canonical_json_bytes({"z": "ü", "a": 1}) == b'{"a":1,"z":"\xc3\xbc"}'
    with pytest.raises((TypeError, ValueError)):
        canonical_json_bytes({"bad": float("nan")})


def test_scope_definition_and_source_view_preimages_match_independent_golden_bytes():
    from vip_fvs.enumeration_contracts import scope_definition_body, source_view_body

    scope_preimage = b'{"adapter_definition_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","schema_version":"vip_fvs.source_scope_definition.v1","source_adapter_id":"adapter.x","source_scope_id":"scope:\xce\xb1"}'
    view_preimage = b'{"schema_version":"vip_fvs.source_view.v1","scope_definition_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","source_adapter_id":"adapter.x","source_scope_id":"scope:\xce\xb1","source_view_descriptor_digest":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","source_view_ref":"view:rev-1"}'
    assert canonical_json_bytes(scope_definition_body(source_scope_id="scope:α", source_adapter_id="adapter.x", adapter_definition_digest="a" * 64)) == scope_preimage
    assert canonical_json_bytes(source_view_body(source_scope_id="scope:α", scope_definition_digest="b" * 64, source_adapter_id="adapter.x", source_view_ref="view:rev-1", source_view_descriptor_digest="c" * 64)) == view_preimage
    assert scope_definition_digest(
        source_scope_id="scope:α", source_adapter_id="adapter.x", adapter_definition_digest="a" * 64
    ) == "74c37ac8556b494b7a1c246f01b81c646d466d778a57b89de4e5ede10dc91ab8"
    assert source_view_digest(
        source_scope_id="scope:α", scope_definition_digest="b" * 64, source_adapter_id="adapter.x",
        source_view_ref="view:rev-1", source_view_descriptor_digest="c" * 64,
    ) == "37023d1bb2e2826fdacbc9074099f43dd01e3f479a0c49d33128a8e325eb58a0"


def test_attempt_digest_uses_exact_self_excluded_body_golden_preimage():
    record = _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "d" * 64})
    expected = b'{"attempt_id":"c03:enum-attempt:123e4567-e89b-42d3-a456-426614174000","configuration_digest":"4444444444444444444444444444444444444444444444444444444444444444","entry_count":1,"entry_set_digest":"3333333333333333333333333333333333333333333333333333333333333333","enumeration_artifact_digest":"5555555555555555555555555555555555555555555555555555555555555555","enumeration_artifact_ref":{"artifact_digest":"5555555555555555555555555555555555555555555555555555555555555555","artifact_id":"c03-enumeration-artifact:sha256:5555555555555555555555555555555555555555555555555555555555555555"},"failure_refs":[],"finished_at":"2026-10-05T10:00:01.000000Z","producer_id":"local.enumerator.v1","schema_version":"vip_fvs.completed_enumeration_attempt.v1","scope_definition_digest":"1111111111111111111111111111111111111111111111111111111111111111","scope_policy_decision_digest":"196ad808ecb5172bdbd3343b3e268193dedc9a7d4f9e3262a5d46f0d9106760c","scope_policy_decision_ref":"c03:scope-policy:123e4567-e89b-42d3-a456-426614174002","snapshot_revision_id":"c03:snapshot-revision:123e4567-e89b-42d3-a456-426614174001","source_scope_id":"adapter-x:scope-1","source_view_digest":"2222222222222222222222222222222222222222222222222222222222222222","source_view_ref":"view:revision-7","started_at":"2026-10-05T10:00:00.000000Z","state":"COMPLETE"}'
    assert completed_attempt_body(record) == json.loads(expected)
    assert canonical_json_bytes(completed_attempt_body(record)) == expected
    assert completed_attempt_digest(record) == "dc8c471e913e5adec0a5abdb93eb7851a6ec3efa3e3586d9a1c309c3571923a6"


def test_policy_and_receipt_digests_use_their_exact_self_excluded_bodies():
    policy = _record(ScopePolicyDecision, POLICY | {"decision_digest": "d" * 64})
    receipt = _record(CompletedEnumerationReceipt, RECEIPT | {"receipt_digest": "e" * 64})
    assert policy_decision_body(policy)["schema_version"] == "vip_fvs.scope_policy_decision.v1"
    expected_policy = b'{"decision":"ALLOW","decision_id":"c03:scope-policy:123e4567-e89b-42d3-a456-426614174002","expires_at":"2026-10-05T11:00:00.000000Z","issued_at":"2026-10-05T09:59:00.000000Z","issuer_id":"policy.authority","not_before":"2026-10-05T10:00:00.000000Z","policy_config_digest":"7777777777777777777777777777777777777777777777777777777777777777","purpose":"ENUMERATE_SOURCE_SCOPE","revocation_ref":"c03:policy-revocation-status:123e4567-e89b-42d3-a456-426614174002","schema_version":"vip_fvs.scope_policy_decision.v1","scope_definition_digest":"1111111111111111111111111111111111111111111111111111111111111111","source_scope_id":"adapter-x:scope-1","source_view_digest":"2222222222222222222222222222222222222222222222222222222222222222","source_view_ref":"view:revision-7"}'
    assert canonical_json_bytes(policy_decision_body(policy)) == expected_policy
    assert policy_decision_digest(policy) == "196ad808ecb5172bdbd3343b3e268193dedc9a7d4f9e3262a5d46f0d9106760c"
    assert completed_receipt_body(receipt)["schema_version"] == "vip_fvs.completed_enumeration_receipt.v1"
    expected_receipt = b'{"attempt_id":"c03:enum-attempt:123e4567-e89b-42d3-a456-426614174000","configuration_digest":"4444444444444444444444444444444444444444444444444444444444444444","entry_count":1,"entry_set_digest":"3333333333333333333333333333333333333333333333333333333333333333","enumeration_artifact_digest":"5555555555555555555555555555555555555555555555555555555555555555","enumeration_artifact_ref":{"artifact_digest":"5555555555555555555555555555555555555555555555555555555555555555","artifact_id":"c03-enumeration-artifact:sha256:5555555555555555555555555555555555555555555555555555555555555555"},"enumeration_status":"COMPLETE","issued_at":"2026-10-05T10:00:02.000000Z","policy_issuer_registry_record_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","producer_id":"local.enumerator.v1","producer_registry_record_digest":"8888888888888888888888888888888888888888888888888888888888888888","receipt_id":"c03:enum-receipt:123e4567-e89b-42d3-a456-426614174003","receipt_issuer_id":"receipt.authority","receipt_issuer_registry_record_digest":"9999999999999999999999999999999999999999999999999999999999999999","schema_version":"vip_fvs.completed_enumeration_receipt.v1","scope_definition_digest":"1111111111111111111111111111111111111111111111111111111111111111","scope_policy_decision_digest":"196ad808ecb5172bdbd3343b3e268193dedc9a7d4f9e3262a5d46f0d9106760c","scope_policy_decision_ref":"c03:scope-policy:123e4567-e89b-42d3-a456-426614174002","scope_policy_issuer_id":"policy.authority","snapshot_revision_id":"c03:snapshot-revision:123e4567-e89b-42d3-a456-426614174001","source_scope_id":"adapter-x:scope-1","source_view_digest":"2222222222222222222222222222222222222222222222222222222222222222","source_view_ref":"view:revision-7","trust_registry_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}'
    assert canonical_json_bytes(completed_receipt_body(receipt)) == expected_receipt
    assert completed_receipt_digest(receipt) == "86b005dfefd0d594343cc5b30775c2a3a1f758825f800e2e44ebeb2d0ae53e75"


def test_receipt_tuple_must_match_its_attempt_policy_and_exact_source_view():
    attempt = _record(CompletedEnumerationAttempt, ATTEMPT)
    decision = _record(ScopePolicyDecision, POLICY)
    receipt = _record(CompletedEnumerationReceipt, RECEIPT)
    validate_receipt_bindings(attempt, decision, receipt)
    wrong = _record(CompletedEnumerationReceipt, RECEIPT | {"source_view_ref": "view:other"})
    with pytest.raises(ValueError, match="binding mismatch"):
        validate_receipt_bindings(attempt, decision, wrong)


def test_empty_entry_set_is_exact_fixed_legacy_preimage_and_never_empty_manifest():
    expected = b'{"entries":[],"schema_version":"vip_fvs.multi_source_manifest.v1"}'
    assert hashlib.sha256(expected).hexdigest() == "23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae"
    assert empty_entry_set_digest() == "23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae"
    with pytest.raises(ValueError, match="non-empty"):
        MultiSourceManifest(entries=(), manifest_digest=empty_entry_set_digest())
    validate_entry_set_binding(None, entry_set_digest=empty_entry_set_digest(), entry_count=0)
    for count, digest in ((1, empty_entry_set_digest()), (0, "f" * 64)):
        with pytest.raises(ValueError, match="EMPTY"):
            validate_entry_set_binding(None, entry_set_digest=digest, entry_count=count)


def test_populated_entry_set_digest_is_existing_manifest_digest_and_bytes():
    entry = SourceManifestEntry(
        revision_id="rev-α", content_id="sha256:synthetic", source_path=Path("/media/clip.mp4"),
        source_sha256="a" * 64, selected_stream_index=0, selection_source="synthetic",
        inventory_digest="b" * 64, policy_decision_ref="policy.synthetic", custody_state="PRESERVED",
    )
    body = {
        "entries": [{
            "revision_id": "rev-α", "content_id": "sha256:synthetic", "source_path": "/media/clip.mp4",
            "source_sha256": "a" * 64, "selected_stream_index": 0, "selection_source": "synthetic",
            "inventory_digest": "b" * 64, "policy_decision_ref": "policy.synthetic", "custody_state": "PRESERVED",
            "inventory_artifact_id": None, "inventory_payload_digest": None,
        }],
        "schema_version": "vip_fvs.multi_source_manifest.v1",
    }
    expected = b'{"entries":[{"content_id":"sha256:synthetic","custody_state":"PRESERVED","inventory_artifact_id":null,"inventory_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","inventory_payload_digest":null,"policy_decision_ref":"policy.synthetic","revision_id":"rev-\xce\xb1","selected_stream_index":0,"selection_source":"synthetic","source_path":"/media/clip.mp4","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}],"schema_version":"vip_fvs.multi_source_manifest.v1"}'
    expected_digest = "c42fff46a0c0d706a24f75825f4d246dea2f8e4c1ab615ea79190de2fd9f8c9d"
    manifest = MultiSourceManifest((entry,), expected_digest)
    assert hashlib.sha256(expected).hexdigest() == expected_digest
    assert manifest_entry_set_digest(manifest) == expected_digest
    assert canonical_json_bytes(body) == expected
    validate_entry_set_binding(manifest, entry_set_digest=expected_digest, entry_count=1)
    with pytest.raises(ValueError, match="entry count"):
        validate_entry_set_binding(manifest, entry_set_digest=expected_digest, entry_count=0)


def test_create_once_identity_is_idempotent_only_for_identical_canonical_bytes():
    first = _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "d" * 64})
    same = _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_digest": "d" * 64})
    conflict = _record(CompletedEnumerationAttempt, ATTEMPT | {"source_view_ref": "view:other", "attempt_digest": "e" * 64})
    assert create_once_bytes(first, same) == create_once_bytes(first, same)
    with pytest.raises(ValueError, match="IDENTITY_PAYLOAD_CONFLICT"):
        create_once_bytes(first, conflict)
    another_identity = _record(CompletedEnumerationAttempt, ATTEMPT | {"attempt_id": "c03:enum-attempt:123e4567-e89b-42d3-a456-426614174005"})
    with pytest.raises(ValueError, match="ambiguous"):
        create_once_bytes(first, another_identity)


def test_artifact_values_are_closed_and_bind_payload_envelope_and_content_address():
    payload_values = {
        "schema_version": "vip_fvs.completed_enumeration_artifact.v1",
        "attempt_id": ATTEMPT["attempt_id"],
        "source_scope_id": ATTEMPT["source_scope_id"],
        "scope_definition_digest": ATTEMPT["scope_definition_digest"],
        "source_view_ref": ATTEMPT["source_view_ref"],
        "source_view_digest": ATTEMPT["source_view_digest"],
        "snapshot_revision_id": ATTEMPT["snapshot_revision_id"],
        "enumeration_status": "COMPLETE",
        "entry_count": 0,
        "entry_set_digest": "23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae",
        "producer_id": ATTEMPT["producer_id"],
        "configuration_digest": ATTEMPT["configuration_digest"],
        "scope_policy_decision_ref": ATTEMPT["scope_policy_decision_ref"],
        "scope_policy_decision_digest": ATTEMPT["scope_policy_decision_digest"],
        "result_entries": [],
    }
    artifact = contracts.CompletedEnumerationArtifact.from_dict(payload_values)
    assert artifact.entry_count == 0
    assert contracts.completed_artifact_payload_digest(artifact) == "7062eab9ce09a370439501fd2a8d9889c56904ce6e4068c82e9094ae8c08165b"
    expected_payload = b'{"attempt_id":"c03:enum-attempt:123e4567-e89b-42d3-a456-426614174000","configuration_digest":"4444444444444444444444444444444444444444444444444444444444444444","entry_count":0,"entry_set_digest":"23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae","enumeration_status":"COMPLETE","producer_id":"local.enumerator.v1","result_entries":[],"schema_version":"vip_fvs.completed_enumeration_artifact.v1","scope_definition_digest":"1111111111111111111111111111111111111111111111111111111111111111","scope_policy_decision_digest":"196ad808ecb5172bdbd3343b3e268193dedc9a7d4f9e3262a5d46f0d9106760c","scope_policy_decision_ref":"c03:scope-policy:123e4567-e89b-42d3-a456-426614174002","snapshot_revision_id":"c03:snapshot-revision:123e4567-e89b-42d3-a456-426614174001","source_scope_id":"adapter-x:scope-1","source_view_digest":"2222222222222222222222222222222222222222222222222222222222222222","source_view_ref":"view:revision-7"}'
    assert canonical_json_bytes(contracts.completed_artifact_body(artifact)) == expected_payload
    envelope = contracts.EnumerationArtifactEnvelope.from_dict({
        "schema_version": "vip_fvs.enumeration_artifact_envelope.v1",
        "artifact_type": "C03_COMPLETED_ENUMERATION",
        "attempt_id": ATTEMPT["attempt_id"],
        "payload_digest": "7062eab9ce09a370439501fd2a8d9889c56904ce6e4068c82e9094ae8c08165b",
    })
    expected_envelope = b'{"artifact_type":"C03_COMPLETED_ENUMERATION","attempt_id":"c03:enum-attempt:123e4567-e89b-42d3-a456-426614174000","payload_digest":"7062eab9ce09a370439501fd2a8d9889c56904ce6e4068c82e9094ae8c08165b","schema_version":"vip_fvs.enumeration_artifact_envelope.v1"}'
    assert canonical_json_bytes(envelope.to_dict()) == expected_envelope
    envelope_digest = contracts.enumeration_artifact_envelope_digest(envelope)
    assert envelope_digest == "254f9a9eaaadce80c5f858dcc39f1498f17fcda63e116b4465bd88d8be105002"
    artifact_ref = contracts.EnumerationArtifactRef.from_dict({
        "artifact_id": "c03-enumeration-artifact:sha256:" + envelope_digest,
        "artifact_digest": envelope_digest,
    })
    assert contracts.enumeration_artifact_ref(envelope) == artifact_ref
    contracts.validate_artifact_envelope_binding(artifact, envelope, artifact_ref)
    attempt_values = ATTEMPT | {
        "entry_count": 0,
        "entry_set_digest": "23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae",
        "enumeration_artifact_ref": artifact_ref.to_dict(),
        "enumeration_artifact_digest": envelope_digest,
    }
    bound_attempt = _record(CompletedEnumerationAttempt, attempt_values)
    contracts.validate_attempt_artifact_binding(bound_attempt, artifact)
    wrong_scope_artifact = contracts.CompletedEnumerationArtifact.from_dict(payload_values | {"source_scope_id": "adapter-x:other-scope"})
    with pytest.raises(ValueError, match="attempt and artifact binding"):
        contracts.validate_attempt_artifact_binding(bound_attempt, wrong_scope_artifact)
    for bad in (payload_values | {"unknown": 1}, payload_values | {"entry_count": True}):
        with pytest.raises((TypeError, ValueError)):
            contracts.CompletedEnumerationArtifact.from_dict(bad)
    with pytest.raises(ValueError, match="unknown"):
        contracts.EnumerationArtifactEnvelope.from_dict(envelope.to_dict() | {"issuer_id": "producer.selected"})
    with pytest.raises(ValueError, match="artifact_id"):
        contracts.EnumerationArtifactRef.from_dict({"artifact_id": "wrong", "artifact_digest": envelope_digest})
    with pytest.raises(ValueError, match="artifact_digest"):
        contracts.EnumerationArtifactRef.from_dict({"artifact_id": artifact_ref.artifact_id, "artifact_digest": "0" * 64})
    with pytest.raises(ValueError, match="attempt binding"):
        other_attempt_envelope = contracts.EnumerationArtifactEnvelope.from_dict(envelope.to_dict() | {"attempt_id": "c03:enum-attempt:123e4567-e89b-42d3-a456-426614174005"})
        contracts.validate_artifact_envelope_binding(artifact, other_attempt_envelope, contracts.enumeration_artifact_ref(other_attempt_envelope))

    partial_values = payload_values | {"enumeration_status": "PARTIAL"}
    partial_artifact = contracts.CompletedEnumerationArtifact.from_dict(partial_values)
    assert partial_artifact.entry_count == 0
    with pytest.raises(ValueError, match="attempt and artifact"):
        contracts.validate_attempt_artifact_binding(_record(CompletedEnumerationAttempt, ATTEMPT | {"state": "PARTIAL"}), partial_artifact)
    with pytest.raises(ValueError, match="COMPLETE"):
        _record(CompletedEnumerationReceipt, RECEIPT | {"enumeration_status": "PARTIAL"})

    populated_entry = {
        "revision_id": "rev-α", "content_id": "sha256:synthetic", "source_path": "/media/clip.mp4",
        "source_sha256": "a" * 64, "selected_stream_index": 0, "selection_source": "synthetic",
        "inventory_digest": "b" * 64, "policy_decision_ref": "policy.synthetic", "custody_state": "PRESERVED",
        "inventory_artifact_id": None, "inventory_payload_digest": None,
    }
    populated_values = payload_values | {"entry_count": 1, "entry_set_digest": "c42fff46a0c0d706a24f75825f4d246dea2f8e4c1ab615ea79190de2fd9f8c9d", "result_entries": [populated_entry]}
    populated_artifact = contracts.CompletedEnumerationArtifact.from_dict(populated_values)
    assert populated_artifact.entry_count == 1
    with pytest.raises(ValueError, match="entry_set_digest"):
        contracts.CompletedEnumerationArtifact.from_dict(populated_values | {"entry_set_digest": "d" * 64})


@pytest.mark.parametrize("configuration_helper", [
    contracts.configuration_digest,
    contracts.policy_configuration_digest,
    contracts.adapter_definition_digest,
    contracts.source_view_descriptor_digest,
])
def test_configuration_and_descriptor_digest_helpers_require_maps(configuration_helper):
    with pytest.raises(TypeError, match="mapping"):
        configuration_helper(["not", "a", "map"])
    configuration_helper({"mode": "fixed"})
