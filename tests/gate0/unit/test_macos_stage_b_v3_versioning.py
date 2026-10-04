"""Task 1 — v3 discriminators, closed vocabularies and rule-set separation.

Revision-9 plan, Task 1 Step 1.  These are the versioning oracles: they pin the
exact v3 discriminator strings, the closed execution-mode and asserted-stage
vocabularies, the Stage-A allowlist applied when Stage-A was not performed, and
the requirement that the v3 environment rule set is *derived from* — and never
mutates — the v2 allowlist.
"""
from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V2, STAGE_B_SCHEMA_VERSION_V3, WORKER_SCHEMA_VERSION_V3,
    ENVIRONMENT_ALLOWLIST_V3, ALLOWED_ENVIRONMENT_KEYS_V2)
from gate0.feasibility.macos_stage_b_v3_schema import (
    CURRENT_CERTIFICATION_VERSION, EXECUTION_MODES, HISTORICAL_V1_NON_PROMOTING,
    HISTORICAL_V2_NON_PROMOTING, ASSERTED_STAGE_VOCABULARY,
    STAGE_A_ALLOWED_WHEN_NOT_PERFORMED)


def test_v3_discriminators_are_exact_and_distinct():
    assert STAGE_B_SCHEMA_VERSION_V3 == "stage-b-app-sandbox.v3"
    assert WORKER_SCHEMA_VERSION_V3 == "stage-b-worker.v3"
    assert STAGE_B_SCHEMA_VERSION_V3 != STAGE_B_SCHEMA_VERSION_V2


def test_current_certification_version_is_v3():
    assert CURRENT_CERTIFICATION_VERSION == "stage-b-app-sandbox.v3"


def test_execution_mode_vocabulary_is_closed():
    assert EXECUTION_MODES == frozenset({"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})


def test_asserted_stage_vocabulary_is_closed():
    assert ASSERTED_STAGE_VOCABULARY == frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})


def test_stage_a_allowlist_permits_only_provenance_fields():
    assert STAGE_A_ALLOWED_WHEN_NOT_PERFORMED == frozenset(
        {"execution_state", "current_run_observation", "historical_certified_candidate_sha"})


def test_v3_rule_sets_do_not_mutate_the_v2_allowlist():
    assert "PYTHONSAFEPATH" not in ALLOWED_ENVIRONMENT_KEYS_V2
    assert ENVIRONMENT_ALLOWLIST_V3 == ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}


def test_historical_wrapper_vocabulary():
    assert HISTORICAL_V1_NON_PROMOTING == "HISTORICAL_V1_NON_PROMOTING"
    assert HISTORICAL_V2_NON_PROMOTING == "HISTORICAL_V2_NON_PROMOTING"


def test_make_v3_receipt_factory_exists_and_is_v3(make_v3_receipt):
    r = make_v3_receipt()
    assert r["schema_version"] == "stage-b-app-sandbox.v3"
    assert r["worker_receipt"]["schema_version"] == "stage-b-worker.v3"
