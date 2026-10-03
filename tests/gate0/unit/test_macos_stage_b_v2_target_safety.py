"""Task 2/8 target-safety oracles (C15, rules T1-T10).

N-row coverage in this file:

* **N6** -> ``test_n6_application_rendered_literal_short_circuit_fails_closed``
* **N7** -> ``test_any_not_observed_check_derives_not_observed``
* **N8** -> ``test_n8_a_target_outside_the_reserved_class_fails_closed``
* **N19** -> ``test_binding_mismatch_derives_stale``
* **N23** -> ``test_missing_artifact_and_producer_claim_are_never_security_truth``

The full N1-N24 coverage map lives in
``test_macos_stage_b_v2_repeatability.py``.
"""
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


# ---------------------------------------------------------------------------
# Review finding I1: an unbound run configuration is absence of evidence, not a
# binding match.  None == None must never read as VALIDATED.
# ---------------------------------------------------------------------------

def test_unbound_artifact_run_config_digest_never_derives_validated():
    value = make_artifact()
    value["configuration_binding"]["run_config_digest"] = None
    value["artifact_digest"] = artifact_digest(value)
    assert derive(value, config=None) == "NOT_OBSERVED"
    assert derive(value, config="a" * 64) == "NOT_OBSERVED"


def test_unbound_caller_run_config_digest_never_derives_validated():
    assert derive(make_artifact(), config=None) == "NOT_OBSERVED"


def test_malformed_caller_run_config_digest_never_derives_validated():
    """A non-digest string cannot bind; it is absence, not a match."""
    assert derive(make_artifact(), config="run-1-config-digest") == "NOT_OBSERVED"


def test_c07_pass_requires_a_measured_entitlement_inventory_digest():
    """An inventory check cannot PASS while the inventory digest is absent."""
    value = make_artifact()
    value["configuration_binding"]["entitlement_inventory_digest"] = None
    value["artifact_digest"] = artifact_digest(value)
    assert derive(value) == "NOT_OBSERVED"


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


# ---------------------------------------------------------------------------
# N6: an application-rendered / environment-substituted literal short-circuits
# the pinned renderer-closure check (T8), so C15 fails closed.
# ---------------------------------------------------------------------------

def test_n6_application_rendered_literal_short_circuit_fails_closed():
    value = make_artifact()
    value["target_literal"] = "env.invalid"
    value["artifact_digest"] = artifact_digest(value)
    with pytest.raises(ValueError, match="TARGET_LITERAL_NOT_RENDERER_CLOSED"):
        validate_target_safety_artifact(value)
    assert derive(value) == "NOT_OBSERVED"


# ---------------------------------------------------------------------------
# N8: a target that could reach a real production service fails closed (T9).
# ---------------------------------------------------------------------------

def test_n8_a_target_outside_the_reserved_class_fails_closed():
    value = make_artifact()
    value["target_literal"] = "example.com"
    value["artifact_digest"] = artifact_digest(value)
    with pytest.raises(ValueError, match="TARGET_CLASS_NOT_PINNED"):
        validate_target_safety_artifact(value)
    assert derive(value) == "NOT_OBSERVED"


def test_n8_a_provider_affiliated_target_fails_closed():
    value = make_artifact()
    value["target_literal"] = "api.openai.invalid"
    value["artifact_digest"] = artifact_digest(value)
    with pytest.raises(ValueError, match="PROVIDER_AFFILIATED_LITERAL"):
        validate_target_safety_artifact(value)
    assert derive(value) == "NOT_OBSERVED"
