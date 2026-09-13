"""Oracles for the v2 receipt envelope, its only producer, and the frozen v1 fixture.

Task 5 of the Gate-0 Stage-B C² plan.  The producer/verifier separation is the
point of this file: a producer may emit OBSERVATION and DECLARED primitives
only, and the validator refuses any producer-authored DERIVED security
conclusion rather than trusting it.  The value/type oracles below complete the
declarative-schema vs code parity that Task 1 left structurally enforced only.

N-row coverage in this file:

* **N15** -> ``test_n15_provider_identity_cannot_be_producer_claimed``
* **N17** -> ``test_absent_transmitted_bytes_is_never_zero``

The full N1-N24 coverage map lives in
``test_macos_stage_b_v2_repeatability.py``.
"""
import hashlib
import json
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V2,
    V2_FORBIDDEN_DERIVED_FIELDS,
    WORKER_SCHEMA_VERSION_V1,
    WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_v1_receipt,
    validate_stage_b_v2_receipt,
)

LITERAL = "stage-b-synthetic-resolver-probe.invalid"
HOSTNAME = "hostname_resolver_shaped"
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")

import conftest as _shared

_V1_RECEIPT_PATH = (
    Path(__file__).resolve().parents[1] / "fixtures" / "stage-b-v2" / "v1_receipt.json"
)
# Pinned by Task 8's freeze test; recomputed by
# test_frozen_v1_receipt_fixture_digest_is_pinned below.
V1_RECEIPT_SHA256 = "2fcd375d08c2a823ef0f4c8e4667d23e33ed5757f755e713566169658e958147"


# ---------------------------------------------------------------------------
# Fixtures: producer-authored rows carry primitives only.
#
# Task 8 migration: the hostname row now comes from the shared conftest factory.
# ``generic_row`` and ``v2_receipt`` remain local on purpose -- this file needs a
# *minimal* envelope with the optional ``inventory_complete`` /
# ``temporary_exceptions`` extensions absent, which is a different fixture from
# the shared COMPLETE_PASS_CANDIDATE, not a duplicate of it.
# ---------------------------------------------------------------------------

def generic_row(execution_id: str) -> dict:
    """Producer-authored generic row: PRIMITIVES ONLY. No boundary/outcome."""
    return {"probe_execution_id": execution_id, "attempted": True, "connected": False,
            "attempted_bytes": 0, "transmitted_bytes": 0,
            "os_permission_denied": True, "errno_observed": 1}


def hostname_row() -> dict:
    return _shared.make_hostname_row()


def v2_probes() -> dict:
    probes = {key: generic_row(f"run-1:{key}") for key in GENERIC_KEYS}
    probes[HOSTNAME] = hostname_row()
    return probes


def v2_receipt() -> dict:
    return {"schema_version": STAGE_B_SCHEMA_VERSION_V2, "status": "SUCCEEDED",
            "backend_id": "macos_app_sandbox_v1", "run_id": "run-1",
            "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
            "scope": "SYNTHETIC_ONLY",
            "worker_receipt": {"schema_version": WORKER_SCHEMA_VERSION_V2},
            "network": {"probes": v2_probes()},
            "bundle": {"app_sandbox": True},
            "signing": {"signature_status": "VALID", "identity": "Apple Development: synthetic",
                        "designated_requirement": "anchor apple generic"},
            "entitlements": {"app_sandbox": True, "network_client": False,
                             "network_server": False, "inherit": False},
            "runtime_identity": {}, "model": {}, "ffmpeg": {},
            "filesystem": {"allow": {}, "deny": {}},
            "child_inheritance": {}, "lifecycle": {}, "repeatability": {},
            "prohibited_actions": {}}


def _row(value: dict, key: str) -> dict:
    return value["network"]["probes"][key]


# ---------------------------------------------------------------------------
# Plan Task 5 Step 1 oracles.
# ---------------------------------------------------------------------------

def test_producer_generic_rows_carry_primitives_only():
    validated = validate_stage_b_v2_receipt(v2_receipt())
    for key in GENERIC_KEYS + (HOSTNAME,):
        row = validated["network"]["probes"][key]
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row)), f"{key} carries a DERIVED field"


@pytest.mark.parametrize("field", ["boundary", "outcome", "observed_stage", "stage_fidelity",
                                   "attribution_candidate_count", "destination_identity",
                                   "name_attribution", "verdict"])
@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
def test_producer_authored_derived_field_is_rejected_on_every_v2_row(field, row):
    value = v2_receipt()
    value["network"]["probes"][row][field] = "APP_SANDBOX"
    with pytest.raises(ValueError, match=f"FORBIDDEN_DERIVED_FIELD:.*:{field}"):
        validate_stage_b_v2_receipt(value)


def test_absent_transmitted_bytes_is_never_zero():
    # N17: an absent byte count is never coerced to a measured zero (D3/S6).
    value = v2_receipt()
    del _row(value, HOSTNAME)["transmitted_bytes"]
    with pytest.raises(ValueError, match="TRANSMITTED_BYTES_NOT_OBSERVED"):
        validate_stage_b_v2_receipt(value)


# ---------------------------------------------------------------------------
# N15: provider identity is DERIVED, never producer-claimed (§8.3).
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field,payload", [
    ("provider_identity_claim", "MEASURED"),
    ("provider_identity_specific_transport_observed", True),
])
def test_n15_provider_identity_cannot_be_producer_claimed(field, payload):
    """A producer cannot author a provider-identity claim or measurement."""
    assert field in V2_FORBIDDEN_DERIVED_FIELDS
    value = v2_receipt()
    _row(value, HOSTNAME)[field] = payload
    with pytest.raises(ValueError, match=f"FORBIDDEN_DERIVED_FIELD:.*:{field}"):
        validate_stage_b_v2_receipt(value)


def test_unknown_field_on_a_generic_row_fails_closed():
    value = v2_receipt()
    _row(value, "remote_tcp")["extra"] = 1
    with pytest.raises(ValueError, match="UNKNOWN_FIELD"):
        validate_stage_b_v2_receipt(value)


def test_scope_is_explicitly_declared():
    value = v2_receipt()
    del value["scope"]
    with pytest.raises(ValueError, match="SCOPE_MISSING"):
        validate_stage_b_v2_receipt(value)


def test_stage_vocabulary_is_closed():
    value = v2_receipt()
    _row(value, HOSTNAME)["denied_stage"] = "MAYBE"
    with pytest.raises(ValueError, match="INVALID_DENIED_STAGE"):
        validate_stage_b_v2_receipt(value)


# ---------------------------------------------------------------------------
# Obligation 3: declarative-schema vs code value/type parity.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", ["", 1, None, True])
def test_probe_execution_id_must_be_a_non_empty_string(row, bad):
    value = v2_receipt()
    _row(value, row)["probe_execution_id"] = bad
    with pytest.raises(ValueError, match="INVALID_PROBE_EXECUTION_ID"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["", 1, None, True])
def test_intent_label_must_be_a_non_empty_string(bad):
    value = v2_receipt()
    _row(value, HOSTNAME)["intent_label"] = bad
    with pytest.raises(ValueError, match="INVALID_INTENT_LABEL"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["", 1, None, True])
def test_os_evidence_ref_must_be_a_non_empty_string(bad):
    value = v2_receipt()
    _row(value, HOSTNAME)["os_evidence_ref"] = bad
    with pytest.raises(ValueError, match="INVALID_OS_EVIDENCE_REF"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["", 1, None, True])
def test_target_safety_validation_ref_must_be_a_non_empty_string(bad):
    value = v2_receipt()
    _row(value, HOSTNAME)["target_safety_validation_ref"] = bad
    with pytest.raises(ValueError, match="INVALID_TARGET_SAFETY_VALIDATION_REF"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["", 1, None, True])
def test_run_id_must_be_a_non_empty_string(bad):
    value = v2_receipt()
    value["run_id"] = bad
    with pytest.raises(ValueError, match="INVALID_RUN_ID"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["", "hostname_resolver_shaped", "RESOLVER_SUPPORT", None, 1,
                                 "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH "])
def test_semantic_role_must_be_the_closed_hostname_resolver_role(bad):
    value = v2_receipt()
    _row(value, HOSTNAME)["semantic_role"] = bad
    with pytest.raises(ValueError, match="INVALID_SEMANTIC_ROLE"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", [1, 0, "true", None, []])
def test_attempted_must_be_boolean(row, bad):
    value = v2_receipt()
    _row(value, row)["attempted"] = bad
    with pytest.raises(ValueError, match="INVALID_ATTEMPTED"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", [0, 1, "false", None, []])
def test_connected_must_be_boolean(row, bad):
    value = v2_receipt()
    _row(value, row)["connected"] = bad
    with pytest.raises(ValueError, match="INVALID_CONNECTED"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", [1, 0, "true", None, []])
def test_os_permission_denied_must_be_boolean(row, bad):
    value = v2_receipt()
    _row(value, row)["os_permission_denied"] = bad
    with pytest.raises(ValueError, match="INVALID_OS_PERMISSION_DENIED"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", [-1, 1.5, "0", None, True])
def test_attempted_bytes_must_be_a_non_negative_integer(row, bad):
    value = v2_receipt()
    _row(value, row)["attempted_bytes"] = bad
    with pytest.raises(ValueError, match="INVALID_ATTEMPTED_BYTES"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", [1.0, "7001", True, []])
def test_process_identity_must_be_an_integer_or_null(bad):
    value = v2_receipt()
    _row(value, HOSTNAME)["process_identity"] = bad
    with pytest.raises(ValueError, match="INVALID_PROCESS_IDENTITY"):
        validate_stage_b_v2_receipt(value)


def test_process_identity_null_is_accepted_as_not_observed():
    """A failed-spawn row has no process identity; null is the honest value."""
    value = v2_receipt()
    _row(value, HOSTNAME)["process_identity"] = None
    assert validate_stage_b_v2_receipt(value)["network"]["probes"][HOSTNAME][
        "process_identity"] is None


@pytest.mark.parametrize("bad", [[], "window", 1, None, "2026-09-13"])
def test_attribution_window_must_be_a_mapping(bad):
    value = v2_receipt()
    _row(value, HOSTNAME)["attribution_window"] = bad
    with pytest.raises(ValueError, match="attribution_window_MUST_BE_OBJECT"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", [1.5, "8", True, [], {}])
def test_errno_observed_must_be_an_integer_or_null(row, bad):
    value = v2_receipt()
    _row(value, row)["errno_observed"] = bad
    with pytest.raises(ValueError, match="INVALID_ERRNO_OBSERVED"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
def test_errno_observed_null_and_absence_are_both_accepted(row):
    """NOT_OBSERVED is a legitimate primitive; only a non-integer is a failure."""
    value = v2_receipt()
    _row(value, row)["errno_observed"] = None
    assert validate_stage_b_v2_receipt(value)["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
    value = v2_receipt()
    del _row(value, row)["errno_observed"]
    assert validate_stage_b_v2_receipt(value)["schema_version"] == STAGE_B_SCHEMA_VERSION_V2


@pytest.mark.parametrize("row", ["remote_tcp", HOSTNAME])
@pytest.mark.parametrize("bad", [False, 0.0, "0", None, []])
def test_transmitted_bytes_must_be_integer_zero(row, bad):
    value = v2_receipt()
    _row(value, row)["transmitted_bytes"] = bad
    with pytest.raises(ValueError, match="INVALID_TRANSMITTED_BYTES"):
        validate_stage_b_v2_receipt(value)


def test_unknown_field_on_the_network_object_fails_closed():
    value = v2_receipt()
    value["network"]["ports"] = []
    with pytest.raises(ValueError, match="UNKNOWN_FIELD:network"):
        validate_stage_b_v2_receipt(value)


def test_unknown_field_on_the_probes_object_fails_closed():
    value = v2_receipt()
    value["network"]["probes"]["icmp"] = generic_row("run-1:icmp")
    with pytest.raises(ValueError, match="UNKNOWN_FIELD:network_probes"):
        validate_stage_b_v2_receipt(value)


def test_unknown_field_on_the_entitlements_object_fails_closed():
    value = v2_receipt()
    value["entitlements"]["network_client_allowed"] = True
    with pytest.raises(ValueError, match="UNKNOWN_FIELD:entitlements"):
        validate_stage_b_v2_receipt(value)


def test_known_v2_entitlement_extensions_remain_accepted():
    value = v2_receipt()
    value["entitlements"]["inventory_complete"] = True
    value["entitlements"]["temporary_exceptions"] = ["com.apple.security.network.client"]
    assert validate_stage_b_v2_receipt(value)["run_id"] == "run-1"


# ---------------------------------------------------------------------------
# The v2 assembler: the only producer of a v2-labelled envelope.
# ---------------------------------------------------------------------------

def _worker_receipt() -> dict:
    return {
        "schema_version": WORKER_SCHEMA_VERSION_V2, "status": "SUCCEEDED", "run_id": "run-1",
        "stage_a": {"runtime_identity": {"device": "cpu"}, "model": {"sha256": "m"},
                    "ffmpeg": {"version": "6"}},
        "filesystem": {"allow": {"outcome": "ALLOWED"}, "deny": {"outcome": "DENIED"}},
        "network": {"probes": v2_probes()},
        "child_inheritance": {"boundary": "APP_SANDBOX", "observed": True},
    }


def _assemble(**overrides) -> dict:
    from gate0.feasibility.macos_stage_b_receipt import assemble_stage_b_v2_receipt

    kwargs = dict(
        run_id="run-1", scope="SYNTHETIC_ONLY", worker_receipt=_worker_receipt(),
        runner_attestation={"lifecycle": {"exit_status": 0, "post_cleanup_alive": False}},
        signing={"signature_status": "VALID", "identity": "dev",
                 "designated_requirement": "anchor apple generic"},
        bundle={"app_sandbox": True},
        entitlements={"app_sandbox": True, "network_client": False,
                      "network_server": False, "inherit": False},
        repeatability={}, prohibited_actions={},
    )
    kwargs.update(overrides)
    return assemble_stage_b_v2_receipt(**kwargs)


def test_v2_assembler_stamps_v2_and_supplies_the_worker_v2_subreceipt():
    receipt = _assemble()
    assert receipt["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
    assert receipt["worker_receipt"]["schema_version"] == WORKER_SCHEMA_VERSION_V2
    assert validate_stage_b_v2_receipt(receipt)["run_id"] == "run-1"


def test_v2_assembler_emits_observation_and_declared_fields_only():
    receipt = _assemble()
    assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(receipt))
    for key, row in receipt["network"]["probes"].items():
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row)), f"{key} carries a DERIVED field"


def test_v2_assembler_never_authors_boundary_or_outcome_on_a_row():
    receipt = _assemble()
    for row in receipt["network"]["probes"].values():
        assert "boundary" not in row and "outcome" not in row


def test_v2_assembler_rejects_a_v1_worker_subreceipt():
    worker = _worker_receipt()
    worker["schema_version"] = WORKER_SCHEMA_VERSION_V1
    with pytest.raises(ValueError, match="INVALID_WORKER_SCHEMA_VERSION"):
        _assemble(worker_receipt=worker)


# ---------------------------------------------------------------------------
# The frozen v1 receipt fixture (Task 8 pins the digest).
# ---------------------------------------------------------------------------

def test_frozen_v1_receipt_fixture_is_a_valid_v1_receipt():
    receipt = json.loads(_V1_RECEIPT_PATH.read_text(encoding="utf-8"))
    validated = validate_stage_b_v1_receipt(receipt)
    assert validated["schema_version"] == "stage-b-app-sandbox.v1"
    assert validated["status"] == "SUCCEEDED"


def test_frozen_v1_receipt_fixture_digest_is_pinned():
    digest = hashlib.sha256(_V1_RECEIPT_PATH.read_bytes()).hexdigest()
    assert digest == V1_RECEIPT_SHA256
