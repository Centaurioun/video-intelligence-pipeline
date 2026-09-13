import pytest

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
# Validator completeness: the v2 validator must be genuinely complete before any
# v2 producer exists.  These oracles guard the fail-open holes found in review.
# ---------------------------------------------------------------------------

def _complete_v2_receipt() -> dict:
    generic = {"probe_execution_id": "run-1:remote_tcp", "attempted": True,
               "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
               "os_permission_denied": True, "errno_observed": 1}
    probes = {key: dict(generic, probe_execution_id=f"run-1:{key}")
              for key in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")}
    probes["hostname_resolver_shaped"] = {
        "probe_execution_id": "run-1:hostname_resolver_shaped", "attempted": True,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": False, "errno_observed": 8,
        "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH",
        "intent_label": "stage-b-synthetic-resolver-probe.invalid",
        "process_identity": 7001,
        "attribution_window": {"started_at": "t0", "finished_at": "t1"},
        "os_evidence_ref": "evidence/hostname.ndjson",
        "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": "docs/gate0/target-safety/x.json",
    }
    return {
        "schema_version": STAGE_B_SCHEMA_VERSION_V2, "status": "SUCCEEDED",
        "backend_id": "macos_app_sandbox_v1", "run_id": "run-1",
        "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
        "scope": "SYNTHETIC_ONLY",
        "worker_receipt": {"schema_version": WORKER_SCHEMA_VERSION_V2},
        "bundle": {"app_sandbox": True},
        "signing": {"signature_status": "VALID", "identity": "Apple Development: synthetic",
                    "designated_requirement": "anchor apple generic"},
        "entitlements": {"app_sandbox": True, "network_client": False,
                         "network_server": False, "inherit": False},
        "runtime_identity": {}, "model": {}, "ffmpeg": {},
        "filesystem": {"allow": {}, "deny": {}}, "network": {"probes": probes},
        "child_inheritance": {}, "lifecycle": {}, "repeatability": {},
        "prohibited_actions": {},
    }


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
