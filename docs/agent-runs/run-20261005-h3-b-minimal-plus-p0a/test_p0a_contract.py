import json
from pathlib import Path


RUN = Path(__file__).parent


def test_protocol_names_one_authority_and_forward_only_recovery():
    protocol = json.loads((RUN / "authority-protocol-v1.json").read_text())

    assert protocol["schema_version"] == "remaining-work-authority-protocol.v1"
    assert protocol["authoritative_ref"] == "refs/heads/controller/remaining-work/authoritative"
    assert protocol["bootstrap"]["mode"] == "CREATE_IF_ABSENT"
    assert protocol["transition"]["expected_old_oid_required"] is True
    assert protocol["transition"]["fast_forward_only"] is True
    assert protocol["transition"]["force_updates_allowed"] is False
    assert protocol["transition"]["force_with_lease_allowed"] is False
    assert protocol["transition"]["operation_count"] == 1
    assert "<proposal_sha>" in protocol["transition"]["command_shape"]
    assert protocol["stale_result"] == "STALE_NOT_ADOPTED"
    assert protocol["recovery"] == "FORWARD_CORRECTION_ONLY_AFTER_CUTOVER"
    assert protocol["recovery_snapshot"]["immutable"] is True
    assert protocol["recovery_snapshot"]["sha"] == "7c598e82a3713290613456c9cbf411b0114ef96a"
    assert protocol["base_selection"]["selection_evidence_ref"] == "root-selection-evidence.json"
    assert protocol["alternate_authority_refs"] == []
    assert "POST_COMPLETION_ONLY SigLIP2/migration documentation" in protocol["scope_exclusions"]
    assert protocol["unrelated_controller_refs"] == [
        "refs/heads/controller/gate1/*",
        "refs/heads/controller/gate2/*",
    ]
    assert "accepted outcome evidence" in protocol["base_selection"]["inventory_basis"]
    assert "no other non-ancestor tip contains a separately accepted shared-controller outcome" in protocol["base_selection"]["acceptance_predicate"]
    assert "same push transaction" in protocol["expected_old_update"]["source"]
    assert protocol["actor_recording"]["authenticated_remote_actor"] == "record only if the push host exposes it; otherwise NOT_OBSERVED"


def test_receipt_schema_binds_base_candidate_and_pointer_separately():
    schema = json.loads((RUN / "p0a-receipt.schema.json").read_text())
    properties = schema["properties"]

    assert schema["properties"]["task"]["const"] == "P0a"
    assert "selected_base" in properties
    assert properties["selected_base"]["properties"]["authority_domain"]["const"] == "REMAINING_WORK_CONTROLLER"
    b05 = properties["accepted_outcome_reconciliation"]["prefixItems"][2]["const"]
    assert b05["task"] == "H3-B05-PRIMARY-VERIFIED-CONTROLLER-ADOPTION-RETRY"
    assert b05["verification_status"] == "VERIFIED_PASS"
    assert b05["adoption_status"] == "ADOPTION_VERIFIED"
    assert "authority_domain" in properties["selected_base"]["required"]
    assert "registry_fingerprints" in properties["base_state_summary"]["required"]
    assert "recovery_snapshot" in schema["required"]
    assert properties["selected_base"]["properties"]["sha"]["const"] == "2cd6095587a957575f02c2b996e881ee26c6285a"
    assert properties["authority_ref_after"]["properties"]["sha"]["const"] == "2cd6095587a957575f02c2b996e881ee26c6285a"
    assert properties["p0b_required_base"]["properties"]["tree"]["const"] == "1db1e32f8d176849f11f91fdef0bc7ac8dabd30a"
    assert properties["bootstrap_operation"]["properties"]["force"]["const"] is False
    assert properties["fixture_tests"]["required"] == ["existing_ref_race", "absent_ref_race"]
    assert properties["remote_semantics"]["properties"]["real_remote_race_tested"]["const"] is False
    assert "p0a_candidate" in properties
    assert "evidence_head" in properties
    assert "authority_ref" in properties
    assert "expected_old_semantics" in properties
    assert "fixture_tests" in properties
    assert "code_review" in properties
    assert "problems" in properties
    assert set(schema["required"]) >= {
        "task",
        "status",
        "selected_base",
        "p0a_candidate",
        "evidence_head",
        "authority_ref",
        "fixture_tests",
        "code_review",
        "problems",
    }


def test_race_fixture_uses_disposable_git_repositories():
    fixture = (RUN / "git-ref-race-fixtures.sh").read_text()
    assert "git init --bare" in fixture
    assert "update-ref" in fixture
    assert 'update-ref "$authority_fixture" "$proposal_b" "$expected_old"' in fixture
    assert 'recorded_old=$(awk' in fixture
    assert "object_format" in fixture
    assert "refs/heads/controller/remaining-work/authoritative" in fixture
    assert "push origin" in fixture
