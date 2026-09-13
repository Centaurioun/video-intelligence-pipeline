import pytest

from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_ROLE, TARGET_SAFETY_ARTIFACT_SCHEMA, TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_RULESET, TARGET_SAFETY_RULESET_VERSION, artifact_digest,
    derive_target_safety_state, validate_target_safety_artifact,
)

LABEL = "stage-b-synthetic-resolver-probe.invalid"
NOW = "2026-09-13T12:00:00+00:00"


def make_artifact(**overrides) -> dict:
    checks = [{"check_id": cid, "rule_version": 1, "status": "PASS", "evidence": []}
              for cid in TARGET_SAFETY_CHECK_IDS]
    value = {"schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA, "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE,
             "target_literal": LABEL, "target_class": "RFC6761_INVALID",
             "ruleset_version": TARGET_SAFETY_RULESET_VERSION, "checks": checks,
             "configuration_binding": {"run_config_path": "config.json", "run_config_digest": "a" * 64,
                                       "receipt_schema_version": "stage-b-app-sandbox.v2",
                                       "entitlement_inventory_digest": "b" * 64},
             "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                                    "literal_present_in_hosts": False, "read_at": NOW},
             "validity": {"created_at": NOW, "expires_at": "2026-09-14T12:00:00+00:00",
                          "max_window_seconds": 86400}}
    value.update(overrides)
    value["artifact_digest"] = artifact_digest(value)
    return value


def derive(artifact, label=LABEL, config="a" * 64, now=NOW):
    return derive_target_safety_state(artifact=artifact, receipt_intent_label=label,
                                      run_config_digest=config,
                                      receipt_schema_version="stage-b-app-sandbox.v2", now=now)


def test_ruleset_is_code_pinned_and_closed():
    assert TARGET_SAFETY_RULESET[1] == TARGET_SAFETY_CHECK_IDS and len(TARGET_SAFETY_CHECK_IDS) == 8


def test_all_checks_pass_derives_validated():
    assert derive(make_artifact()) == "VALIDATED"


def test_any_not_observed_check_derives_not_observed():
    value = make_artifact()
    value["checks"][6]["status"] = "NOT_OBSERVED"      # C07 entitlement inventory, offline
    value["artifact_digest"] = artifact_digest(value)
    assert derive(value) == "NOT_OBSERVED"


def test_candidate_artifact_may_be_written_but_is_not_a_positive_validation():
    value = make_artifact()
    value["checks"][6]["status"] = "NOT_OBSERVED"
    value["artifact_digest"] = artifact_digest(value)
    validate_target_safety_artifact(value)             # durable attempt evidence is allowed
    assert value["artifact_role"] == "VALIDATION_ATTEMPT"
    assert derive(value) == "NOT_OBSERVED"


def test_missing_artifact_and_producer_claim_are_never_security_truth():
    assert derive(None) == "NOT_OBSERVED"


@pytest.mark.parametrize("mutate,expected", [
    (lambda v: v.update(artifact_digest="0" * 64), "STALE"),
    (lambda v: v["configuration_binding"].update(run_config_digest="d" * 64), "STALE"),
])
def test_binding_mismatch_derives_stale(mutate, expected):
    value = make_artifact()
    mutate(value)
    assert derive(value) == expected


def test_wrong_literal_derives_stale():
    assert derive(make_artifact(), label="other.invalid") == "STALE"


def test_expired_derives_stale():
    assert derive(make_artifact(), now="2026-09-15T12:00:00+00:00") == "STALE"


def test_unknown_ruleset_and_eroded_check_set_fail_closed():
    bad = make_artifact(ruleset_version=999)
    assert derive(bad) == "NOT_OBSERVED"
    eroded = make_artifact()
    eroded["checks"] = [c for c in eroded["checks"] if c["check_id"] != "C07_entitlement_inventory"]
    eroded["artifact_digest"] = artifact_digest(eroded)
    assert derive(eroded) == "NOT_OBSERVED"


def test_over_cap_window_fails_closed():
    value = make_artifact()
    value["validity"] = {"created_at": NOW, "expires_at": "2027-09-13T12:00:00+00:00",
                         "max_window_seconds": 86400}
    value["artifact_digest"] = artifact_digest(value)
    assert derive(value) == "NOT_OBSERVED"


def test_unknown_field_rejected():
    value = make_artifact()
    value["unexpected"] = 1
    with pytest.raises(ValueError, match="UNKNOWN_FIELD"):
        validate_target_safety_artifact(value)
