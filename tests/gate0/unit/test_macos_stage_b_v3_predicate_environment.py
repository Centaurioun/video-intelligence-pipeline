"""Task 12 — environment closure C5/C6/C7 by allowlist, from primitives.

Revision-9 plan, Task 12.

The environment is closed by **allowlist over the measured key set**, using the
contract-owned v3 rule sets.  A producer-authored
``environment_sanitation_state`` is never evidence: the verifier derives
sanitation from the observed keys, the scan scope, the run-id echo and the
governed rule-set identifiers.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_contract import (
    ALLOWED_ENVIRONMENT_KEYS_V2,
    ENVIRONMENT_ALLOWLIST_V3,
)
from gate0.feasibility.macos_stage_b_v3_predicates import predicate_environment


def test_clean_environment_is_satisfied(make_v3_receipt, env_rules):
    assert predicate_environment(make_v3_receipt(), ruleset=env_rules)[0] == "SATISFIED"


def test_v3_rules_do_not_mutate_the_v2_allowlist():
    assert "PYTHONSAFEPATH" not in ALLOWED_ENVIRONMENT_KEYS_V2
    assert ENVIRONMENT_ALLOWLIST_V3 == ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}


def test_a_producer_environment_sanitation_state_is_rejected(make_v3_receipt, env_rules):
    receipt = make_v3_receipt()
    receipt["environment_sanitation_state"] = "SATISFIED"
    status, _detail, _code = predicate_environment(receipt, ruleset=env_rules)
    assert status == "FAILED"


def test_an_unallowlisted_key_is_not_sanitized(make_v3_receipt, env_rules):
    receipt = make_v3_receipt()
    env = receipt["worker_receipt"]["environment"]
    env["keys"] = ["EVIL_PROXY"]
    env["values"] = {"EVIL_PROXY": "1"}
    env["key_count"] = 1
    env["scan_scope_keys"] = ["EVIL_PROXY"]
    _status, _detail, code = predicate_environment(receipt, ruleset=env_rules)
    assert code == "C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:EVIL_PROXY"


def test_a_divergent_scan_scope_is_a_mismatch(make_v3_receipt, env_rules):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["environment"]["scan_scope_keys"] = []
    _status, _detail, code = predicate_environment(receipt, ruleset=env_rules)
    assert code == "C5_C6_C7_ENVIRONMENT_SCAN_SCOPE_MISMATCH"


def test_a_divergent_run_id_echo_is_a_mismatch(make_v3_receipt, env_rules):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["environment"]["run_id_observed"] = "somebody-else"
    _status, _detail, code = predicate_environment(receipt, ruleset=env_rules)
    assert code == "C5_C6_C7_ENVIRONMENT_RUN_ID_MISMATCH"


def test_absent_values_are_not_observed(make_v3_receipt, env_rules):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["environment"].pop("values")
    _status, _detail, code = predicate_environment(receipt, ruleset=env_rules)
    assert code == "ENVIRONMENT_EVIDENCE_NOT_OBSERVED"


def test_a_divergent_rule_set_identifier_is_rejected(make_v3_receipt, env_rules):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["environment"]["allowlist_id"] = "some-other-allowlist"
    status, _detail, _code = predicate_environment(receipt, ruleset=env_rules)
    assert status == "FAILED"
