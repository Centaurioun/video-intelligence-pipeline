from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = Path(
    subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--git-common-dir"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
).parent
CONTROLLER_ROOT = MAIN_REPO / ".worktrees" / "controller-2f7599a"


def load_authority():
    spec = importlib.util.spec_from_file_location(
        "remaining_work_authority",
        ROOT / "scripts" / "remaining_work_authority.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def a04_controller_setup():
    assert CONTROLLER_ROOT.is_dir(), f"Controller root not found at {CONTROLLER_ROOT}"
    authority = load_authority()
    atlas = json.loads(
        (CONTROLLER_ROOT / ".orchestration/remaining-work/atlas/atlas.json").read_text()
    )
    node = next(item for item in atlas["nodes"] if item["id"] == "H3-A04")
    core_path = CONTROLLER_ROOT / node["prompt_core_ref"]
    core = json.loads(core_path.with_name("core.json").read_text())["prompt_core"]
    core_digest = hashlib.sha256(core_path.read_bytes()).hexdigest()
    return authority, CONTROLLER_ROOT, node, core, core_digest


def test_a04_v102_authority_addendum_validates_successfully(a04_controller_setup):
    authority, root, node, core, core_digest = a04_controller_setup
    problem, digest = authority.validate_implementation_authority(
        root,
        node,
        core,
        core_digest,
        "IMPLEMENTATION_AND_TEST_EXECUTION",
    )
    assert problem is None
    assert digest == node["implementation_authorization_ref"]["sha256"]

    problem_verify, digest_verify = authority.validate_implementation_authority(
        root,
        node,
        core,
        core_digest,
        "VERIFICATION_AND_EVIDENCE_ADOPTION",
    )
    assert problem_verify is None
    assert digest_verify == digest


@pytest.mark.parametrize(
    "field,bad_value,expected_problem",
    [
        ("record_id", "WRONG-RECORD-ID", "implementation_authorization_record_invalid"),
        ("schema_version", "wrong-schema.v1", "implementation_authorization_record_not_current"),
        ("status", "WRONG_STATUS", "implementation_authorization_record_not_current"),
        ("task_id", "H3-B01", "implementation_authorization_record_not_current"),
        ("authorization_source", "wrong source", "implementation_authorization_record_not_current"),
    ],
)
def test_a04_v102_top_level_mutations_fail_closed(
    tmp_path, a04_controller_setup, field, bad_value, expected_problem
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record[field] = bad_value

    mutated_file = root / "docs/agent-runs/run-20261004-h3-a04-v102-one-path-authority-reconciliation/owner-authority-addendum-mutated.json"
    mutated_bytes = json.dumps(record).encode()
    try:
        mutated_file.write_bytes(mutated_bytes)
        mutated_sha = hashlib.sha256(mutated_bytes).hexdigest()

        test_node = copy.deepcopy(node)
        test_node["implementation_authorization_ref"] = {
            "path": str(mutated_file.relative_to(root)),
            "sha256": mutated_sha,
        }

        problem, digest = authority.validate_implementation_authority(
            root,
            test_node,
            core,
            core_digest,
            "IMPLEMENTATION_AND_TEST_EXECUTION",
        )
        assert problem == expected_problem
    finally:
        mutated_file.unlink(missing_ok=True)


def test_a04_v102_rejects_wrong_task_in_node(a04_controller_setup):
    authority, root, node, core, core_digest = a04_controller_setup
    test_node = copy.deepcopy(node)
    test_node["id"] = "H3-B01"
    problem, _ = authority.validate_implementation_authority(
        root,
        test_node,
        core,
        core_digest,
        "IMPLEMENTATION_AND_TEST_EXECUTION",
    )
    assert problem == "implementation_authorization_record_not_current"


def test_a04_v102_rejects_wrong_prompt_core_version(a04_controller_setup):
    authority, root, node, core, core_digest = a04_controller_setup
    test_core = copy.deepcopy(core)
    test_core["version"] = "h3-a04-core-v1.0.3"
    problem, _ = authority.validate_implementation_authority(
        root,
        node,
        test_core,
        core_digest,
        "IMPLEMENTATION_AND_TEST_EXECUTION",
    )
    assert problem == "implementation_authorization_record_not_current"


def _run_with_mutated_record(authority, root, node, core, core_digest, record, operation="IMPLEMENTATION_AND_TEST_EXECUTION"):
    mutated_file = root / "docs/agent-runs/run-20261004-h3-a04-v102-one-path-authority-reconciliation/owner-authority-addendum-mutated.json"
    mutated_bytes = json.dumps(record).encode()
    try:
        mutated_file.write_bytes(mutated_bytes)
        mutated_sha = hashlib.sha256(mutated_bytes).hexdigest()
        test_node = copy.deepcopy(node)
        test_node["implementation_authorization_ref"] = {
            "path": str(mutated_file.relative_to(root)),
            "sha256": mutated_sha,
        }
        return authority.validate_implementation_authority(
            root, test_node, core, core_digest, operation
        )
    finally:
        mutated_file.unlink(missing_ok=True)


@pytest.mark.parametrize(
    "subfield,bad_value",
    [
        ("path", "docs/wrong/path.json"),
        ("sha256", "0" * 64),
    ],
)
def test_a04_v102_prior_owner_authority_mutations_fail_closed(
    a04_controller_setup, subfield, bad_value
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record["prior_owner_authority"][subfield] = bad_value

    problem, _ = _run_with_mutated_record(authority, root, node, core, core_digest, record)
    assert problem in (
        "implementation_authorization_core_mismatch",
        "implementation_authorization_governing_blob_missing",
    )


@pytest.mark.parametrize(
    "subfield,bad_value",
    [
        ("version", "h3-a04-core-v1.0.0"),
        ("core_sha256", "0" * 64),
        ("metadata_sha256", "0" * 64),
    ],
)
def test_a04_v102_prior_core_mutations_fail_closed(
    a04_controller_setup, subfield, bad_value
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record["prior_core"][subfield] = bad_value

    problem, _ = _run_with_mutated_record(authority, root, node, core, core_digest, record)
    assert problem == "implementation_authorization_core_mismatch"


@pytest.mark.parametrize(
    "subfield,bad_value",
    [
        ("version", "h3-a04-core-v1.0.3"),
        ("core_sha256", "0" * 64),
        ("metadata_sha256", "0" * 64),
    ],
)
def test_a04_v102_successor_core_mutations_fail_closed(
    a04_controller_setup, subfield, bad_value
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record["successor_core"][subfield] = bad_value

    problem, _ = _run_with_mutated_record(authority, root, node, core, core_digest, record)
    assert problem == "implementation_authorization_core_mismatch"


@pytest.mark.parametrize(
    "delta_key,bad_value",
    [
        (
            "added",
            [
                "src/gate0/feasibility/macos_stage_b_evidence_constants.py",
                "src/gate0/feasibility/extra.py",
            ],
        ),
        ("removed", ["src/gate0/feasibility/macos_stage_b_evidence_boundary.py"]),
        ("directories_or_globs", ["src/gate0/*"]),
        ("behavior_change", True),
        ("contract_change", True),
        ("no_other_write_domain_expansion", False),
    ],
)
def test_a04_v102_write_domain_delta_mutations_fail_closed(
    a04_controller_setup, delta_key, bad_value
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record["write_domain_delta"][delta_key] = bad_value

    problem, _ = _run_with_mutated_record(authority, root, node, core, core_digest, record)
    assert problem == "implementation_authorization_core_mismatch"


@pytest.mark.parametrize(
    "preservation_key,bad_value",
    [
        ("goal_unchanged", False),
        ("dependencies_unchanged", False),
        ("expected_deliverables_unchanged", False),
        ("consumed_contracts_unchanged", False),
        ("prohibited_scope_unchanged", False),
        ("test_requirements_unchanged", False),
        ("no_package_install_rule_unchanged", False),
        ("behavioral_semantics_unchanged", False),
        ("v1_0_1_core_unchanged", False),
        ("v1_0_1_owner_record_unchanged", False),
    ],
)
def test_a04_v102_preservation_booleans_fail_closed(
    a04_controller_setup, preservation_key, bad_value
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record["preservation"][preservation_key] = bad_value

    problem, _ = _run_with_mutated_record(authority, root, node, core, core_digest, record)
    assert problem in (
        "implementation_authorization_record_not_current",
        "implementation_authorization_core_mismatch",
        "implementation_authorization_record_invalid",
    )


@pytest.mark.parametrize(
    "auth_key,bad_value",
    [
        ("implementation_authority_continues", False),
        ("verification_authority_continues", False),
        ("dispatch_authorized", True),
        ("canonical_main_integration_authorized", True),
        ("protected_archive_execution_authorized", True),
        ("provider_cloud_authorized", True),
        ("model_download_authorized", True),
        ("gate_promotion_authorized", True),
        ("no_broader_expansion", False),
    ],
)
def test_a04_v102_authorization_flags_fail_closed(
    a04_controller_setup, auth_key, bad_value
):
    authority, root, node, core, core_digest = a04_controller_setup
    addendum_path = root / node["implementation_authorization_ref"]["path"]
    record = json.loads(addendum_path.read_text())
    record["authorization"][auth_key] = bad_value

    problem, _ = _run_with_mutated_record(authority, root, node, core, core_digest, record)
    assert problem == "implementation_authorization_operation_not_covered"
