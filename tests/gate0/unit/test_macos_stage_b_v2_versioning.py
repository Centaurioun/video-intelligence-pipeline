import pytest

# N-row coverage in this file: N16 ->
# test_n16_v1_receipt_on_the_v2_decision_path_is_rejected_not_promoted.  The
# full N1-N24 coverage map lives in test_macos_stage_b_v2_repeatability.py.

import conftest as _shared

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V1,
    STAGE_B_SCHEMA_VERSION_V2,
    WORKER_SCHEMA_VERSION_V1,
    WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_receipt,
    validate_stage_b_v2_receipt,
)


def test_version_constants_are_exact_and_distinct_and_no_alias_exists():
    assert STAGE_B_SCHEMA_VERSION_V1 == "stage-b-app-sandbox.v1"
    assert STAGE_B_SCHEMA_VERSION_V2 == "stage-b-app-sandbox.v2"
    assert WORKER_SCHEMA_VERSION_V1 == "stage-b-worker.v1"
    assert WORKER_SCHEMA_VERSION_V2 == "stage-b-worker.v2"
    import gate0.feasibility.macos_stage_b_contract as contract

    assert not hasattr(contract, "STAGE_B_SCHEMA_VERSION"), (
        "no flip-able version alias may exist"
    )


@pytest.mark.parametrize(
    "bad",
    [
        "stage-b-app-sandbox.v2 ",
        " stage-b-app-sandbox.v2",
        "STAGE-B-APP-SANDBOX.V2",
        "stage-b-app-sandbox.v02",
        2,
        None,
    ],
)
def test_version_discrimination_is_exact_string_equality_only(bad):
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_receipt({"schema_version": bad})


def test_incomplete_v2_receipt_is_rejected_from_the_first_v2_dispatch_commit():
    """A v2 envelope missing required v2 fields must hard-fail.

    There is no partial-v2 mode: the complete validator exists before any v2
    producer does.
    """
    with pytest.raises(
        ValueError, match="MISSING_REQUIRED_FIELDS|MISSING_NETWORK_PROBE|SCOPE_MISSING"
    ):
        validate_stage_b_v2_receipt(
            {
                "schema_version": STAGE_B_SCHEMA_VERSION_V2,
                "backend_id": "macos_app_sandbox_v1",
            }
        )


def test_field_presence_never_upgrades_a_v1_receipt():
    """v2-shaped fields on a v1 envelope are inert; v1 completeness still applies."""
    with pytest.raises(ValueError):
        validate_stage_b_receipt(
            {
                "schema_version": STAGE_B_SCHEMA_VERSION_V1,
                "hostname_resolver_shaped": {"denied_stage": "RESOLVER_SUPPORT"},
            }
        )


def test_prefixed_or_suffixed_version_strings_are_not_accepted_by_dispatch():
    """Dispatch never falls back to the v1 ruleset for an unrecognised version."""
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_receipt({"schema_version": "stage-b-app-sandbox.v1.1"})


# ---------------------------------------------------------------------------
# N16: a v1 receipt reaching the v2 decision path without explicit version
# handling is rejected, never silently promoted into v2 semantics.  The
# subprocess half (v1 receipt -> verifier, v2 receipt -> v1 verifier) lives in
# tests/gate0/integration/test_macos_stage_b_v2_cross_version.py.
# ---------------------------------------------------------------------------

def test_n16_v1_receipt_on_the_v2_decision_path_is_rejected_not_promoted():
    from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

    v1 = {"schema_version": STAGE_B_SCHEMA_VERSION_V1,
          "backend_id": "macos_app_sandbox_v1"}
    result = derive_stage_b_v2_verdict(v1, os_evidence_captures={},
                                       target_safety_artifact=None,
                                       now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "schema_version"
    assert result["failure_code"] == "INVALID_SCHEMA_VERSION"
    # No v1 row is reinterpreted and no v2 field is synthesized onto it.
    assert "denied_stage" not in v1
    assert "observed_stage" not in v1


# ---------------------------------------------------------------------------
# Validator completeness: the v2 validator must be genuinely complete before any
# v2 producer exists.  These oracles guard the fail-open holes found in review.
# ---------------------------------------------------------------------------

def _complete_v2_receipt() -> dict:
    """A minimal complete v2 envelope (Task 8: shared conftest factory).

    The ``inventory_complete`` / ``temporary_exceptions`` extension fields,
    ``environment_sanitation_state`` and ``run_config_digest`` are deliberately
    absent here so the validator's tolerance of their absence stays covered;
    the richer COMPLETE_PASS_CANDIDATE fixture carries them.
    """
    value = _shared.make_v2_receipt()
    del value["entitlements"]["inventory_complete"]
    del value["entitlements"]["temporary_exceptions"]
    del value["environment_sanitation_state"]
    del value["run_config_digest"]
    return value


def test_a_structurally_complete_v2_receipt_is_accepted():
    assert validate_stage_b_v2_receipt(_complete_v2_receipt())["run_id"] == "run-1"


@pytest.mark.parametrize("field", ["probe_execution_id", "attempted", "attempted_bytes",
                                   "os_permission_denied", "semantic_role", "intent_label",
                                   "process_identity", "attribution_window", "os_evidence_ref",
                                   "target_safety_validation_ref"])
def test_v2_hostname_row_missing_a_required_primitive_is_rejected(field):
    value = _complete_v2_receipt()
    del value["network"]["probes"]["hostname_resolver_shaped"][field]
    with pytest.raises(ValueError, match="MISSING_ROW_FIELD"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("field", ["probe_execution_id", "attempted", "attempted_bytes",
                                   "os_permission_denied"])
def test_v2_generic_row_missing_a_required_primitive_is_rejected(field):
    value = _complete_v2_receipt()
    del value["network"]["probes"]["remote_tcp"][field]
    with pytest.raises(ValueError, match="MISSING_ROW_FIELD"):
        validate_stage_b_v2_receipt(value)


def test_v2_network_client_true_is_rejected():
    value = _complete_v2_receipt()
    value["entitlements"]["network_client"] = True
    with pytest.raises(ValueError, match="INVALID_ENTITLEMENT:network_client"):
        validate_stage_b_v2_receipt(value)


def test_v2_missing_entitlement_key_is_rejected():
    value = _complete_v2_receipt()
    del value["entitlements"]["app_sandbox"]
    with pytest.raises(ValueError, match="INVALID_ENTITLEMENT:app_sandbox"):
        validate_stage_b_v2_receipt(value)


def test_v2_missing_worker_subreceipt_is_rejected():
    value = _complete_v2_receipt()
    del value["worker_receipt"]
    with pytest.raises(ValueError, match="MISSING_REQUIRED_FIELDS"):
        validate_stage_b_v2_receipt(value)


def test_v2_embedding_a_v1_worker_subreceipt_is_rejected():
    value = _complete_v2_receipt()
    value["worker_receipt"] = {"schema_version": WORKER_SCHEMA_VERSION_V1}
    with pytest.raises(ValueError, match="INVALID_WORKER_SCHEMA_VERSION"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad_scope", ["LIVE_PROVIDER", None, 1, ""])
def test_v2_scope_value_must_be_the_declared_enum(bad_scope):
    value = _complete_v2_receipt()
    value["scope"] = bad_scope
    with pytest.raises(ValueError, match="INVALID_SCOPE"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("field,payload", [("verdict", "PASS"), ("boundary", "APP_SANDBOX"),
                                           ("observed_stage", "RESOLVER_SUPPORT")])
def test_v2_top_level_derived_field_is_rejected(field, payload):
    value = _complete_v2_receipt()
    value[field] = payload
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:receipt"):
        validate_stage_b_v2_receipt(value)


# ---------------------------------------------------------------------------
# C1: signed App Sandbox identity must be attested in the v2 envelope, not
# merely present as an empty section.  A v2 envelope carrying no bundle or
# signing attestation must not validate.
# ---------------------------------------------------------------------------

def test_v2_bundle_attestation_is_required():
    value = _complete_v2_receipt()
    value["bundle"] = {}
    with pytest.raises(ValueError, match="INVALID_BUNDLE_ATTESTATION"):
        validate_stage_b_v2_receipt(value)


def test_v2_signing_attestation_is_required():
    value = _complete_v2_receipt()
    value["signing"] = {"signature_status": "INVALID"}
    with pytest.raises(ValueError, match="INVALID_SIGNING_ATTESTATION"):
        validate_stage_b_v2_receipt(value)


def test_v2_signing_identity_fields_must_be_non_empty():
    value = _complete_v2_receipt()
    value["signing"] = {"signature_status": "VALID", "identity": "",
                        "designated_requirement": "anchor apple generic"}
    with pytest.raises(ValueError, match="INVALID_SIGNING_IDENTITY"):
        validate_stage_b_v2_receipt(value)
    value = _complete_v2_receipt()
    value["signing"] = {"signature_status": "VALID", "identity": "dev",
                        "designated_requirement": ""}
    with pytest.raises(ValueError, match="INVALID_DESIGNATED_REQUIREMENT"):
        validate_stage_b_v2_receipt(value)


def test_v2_bundle_app_sandbox_must_be_true():
    value = _complete_v2_receipt()
    value["bundle"] = {"app_sandbox": False}
    with pytest.raises(ValueError, match="INVALID_BUNDLE_ATTESTATION"):
        validate_stage_b_v2_receipt(value)


# ---------------------------------------------------------------------------
# Review fixes: full schema<->code parity, controlled enum failures, and a
# projection that only excludes producer-authored DERIVED conclusions.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("section", ["runtime_identity", "model", "ffmpeg",
                                     "child_inheritance", "lifecycle",
                                     "repeatability", "prohibited_actions"])
def test_v2_object_sections_must_really_be_objects(section):
    value = _complete_v2_receipt()
    value[section] = "NOT_AN_OBJECT"
    with pytest.raises(ValueError, match=f"{section}_MUST_BE_OBJECT"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["yes", 3, [], None])
def test_v2_inventory_complete_must_be_boolean_when_present(bad):
    value = _complete_v2_receipt()
    value["entitlements"]["inventory_complete"] = bad
    with pytest.raises(ValueError, match="INVALID_INVENTORY_COMPLETE"):
        validate_stage_b_v2_receipt(value)


@pytest.mark.parametrize("bad", ["notalist", [1, 2], {}])
def test_v2_temporary_exceptions_must_be_a_string_array(bad):
    value = _complete_v2_receipt()
    value["entitlements"]["temporary_exceptions"] = bad
    with pytest.raises(ValueError, match="INVALID_TEMPORARY_EXCEPTIONS"):
        validate_stage_b_v2_receipt(value)


def test_v2_unhashable_enum_values_raise_value_error_not_type_error():
    """An unhashable value must fail closed with a controlled error."""
    value = _complete_v2_receipt()
    value["scope"] = ["SYNTHETIC_ONLY"]
    with pytest.raises(ValueError, match="INVALID_SCOPE"):
        validate_stage_b_v2_receipt(value)
    value = _complete_v2_receipt()
    value["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] = {"a": 1}
    with pytest.raises(ValueError, match="INVALID_DENIED_STAGE"):
        validate_stage_b_v2_receipt(value)
    value = _complete_v2_receipt()
    value["status"] = ["SUCCEEDED"]
    with pytest.raises(ValueError, match="RECEIPT_NOT_SUCCESSFUL"):
        validate_stage_b_v2_receipt(value)


def test_producer_authored_derived_fields_are_banned_only_in_producer_namespaces():
    from gate0.feasibility.macos_stage_b_contract import V2_FORBIDDEN_DERIVED_FIELDS

    value = _complete_v2_receipt()
    assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(value))
    for row in value["network"]["probes"].values():
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row))
    # Copied worker OBSERVATIONs are not producer conclusions and are retained.
    value["child_inheritance"] = {"boundary": "APP_SANDBOX", "observed": True}
    value["filesystem"] = {"allow": {"outcome": "ALLOWED"}, "deny": {"outcome": "DENIED"}}
    validated = validate_stage_b_v2_receipt(value)
    assert validated["child_inheritance"]["boundary"] == "APP_SANDBOX"
    assert validated["filesystem"]["allow"]["outcome"] == "ALLOWED"


def test_repeatability_projection_retains_copied_worker_observations():
    """Divergence in a copied worker observation must be visible, not stripped."""
    import copy as _copy

    from gate0.feasibility.macos_stage_b_contract import compare_stage_b_v2_receipts

    a = _complete_v2_receipt()
    a["filesystem"] = {"allow": {"outcome": "ALLOWED"}, "deny": {"outcome": "DENIED"}}
    a["child_inheritance"] = {"boundary": "APP_SANDBOX", "observed": True}
    b = _copy.deepcopy(a)
    assert compare_stage_b_v2_receipts(a, b) == (True, None)
    b["child_inheritance"]["boundary"] = "NOT_OBSERVED"
    ok, reason = compare_stage_b_v2_receipts(a, b)
    assert ok is False
    assert reason == "child_inheritance"


def test_repeatability_projection_still_excludes_producer_row_conclusions():
    """A DERIVED value in a probe row must not make two receipts differ."""
    import copy as _copy

    from gate0.feasibility.macos_stage_b_contract import compare_stage_b_v2_receipts

    a = _complete_v2_receipt()
    b = _copy.deepcopy(a)
    # These are verifier conclusions layered onto the row after validation;
    # the projection drops them so repeatability compares observations only.
    b["network"]["probes"]["remote_tcp"]["boundary"] = "APP_SANDBOX"
    from gate0.feasibility.macos_stage_b_contract import _v2_projection
    assert "boundary" not in _v2_projection(b["network"]["probes"]["remote_tcp"], ban_derived=True)
