from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path

import pytest

from gate0.feasibility import macos_stage_b_evidence_constants as c
from tests.gate0.unit.evidence_dag_interface_manifest import INTERFACE_MANIFEST
from tests.gate0.unit.evidence_dag_fixtures import (
    TestContractError,
    evidence_dag_plan_contract,
    exact_controlled_run_ledger_for,
    exact_ledger_pair_for,
    ExactOutcomeRecorder,
    load_plan_contract,
    scan_synthetic_effect_source,
    verify_effect_scanner_source_contract,
    verify_approved_plan_identity,
    write_effect_policy_variant,
    write_scanner_contract_fixture,
)

AUTH_BASE = "1" * 40
AUTH_PLAN_BLOB = "2" * 40
CANONICAL_V7_PLAN = (
    "docs/superpowers/plans/"
    "2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md"
)


def _mutate_control_input(events, task_step_id, key, value):
    changed = []
    for event in events:
        if event.task_step_id != task_step_id:
            changed.append(event)
            continue
        changed.append(dataclasses.replace(event, control_inputs=tuple(
            (name, value if name == key else current)
            for name, current in event.control_inputs
        )))
    return tuple(changed)


def test_rev18_closed_enum_and_failure_sets():
    assert tuple(x.value for x in c.EvidenceFailureCode) == tuple(
        next(row["values"] for row in INTERFACE_MANIFEST["enums"] if row["name"] == "EvidenceFailureCode")
    )
    assert c.PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 == 32
    assert c.MEASUREMENT_ONLY_DIGEST_KEYS == frozenset({
        "requirements_blob_sha256", "cms_signature_blob_sha256"
    })


def test_fixture_prefix_and_historical_name_are_disjoint():
    from tests.gate0.unit import evidence_dag_fixtures as f
    names = {name for name in vars(f) if not name.startswith("_")}
    assert "evidence_dag_authority" in names
    assert "raw_authority" not in names


def test_plan_owned_interface_manifest_is_unique_and_complete():
    for kind in ("enums", "dataclasses", "callables", "protocols"):
        rows = INTERFACE_MANIFEST[kind]
        keys = [(r.get("module", ""), r["name"]) for r in rows]
        assert len(keys) == len(set(keys))


def test_helper_owner_manifest_has_one_owner_per_name():
    from tests.gate0.unit.evidence_dag_fixtures import HELPER_OWNER_MANIFEST
    names = [row["name"] for row in HELPER_OWNER_MANIFEST]
    assert len(names) == len(set(names))
    assert all(row["owner"] == "tests/gate0/unit/evidence_dag_fixtures.py"
               for row in HELPER_OWNER_MANIFEST)


def test_plan_owned_test_inventory_expands_without_duplicates(evidence_dag_plan_contract):
    ids = evidence_dag_plan_contract.expand_expected_new_test_node_ids()
    assert len(ids) == 960
    assert len(ids) == len(set(ids))


def test_recorder_strict_xpass_pytest_8_3_3_actual_case(tmp_path):
    assert pytest.__version__ == "8.3.3"
    case = tmp_path / "test_strict_xpass.py"
    case.write_text("import pytest\n@ pytest.mark.xfail(strict=True, reason='v6-probe')\ndef test_strict_xpass():\n    assert True\n", encoding="utf-8")
    recorder = ExactOutcomeRecorder()
    code = pytest.main([str(case), "-q"], plugins=[recorder])
    snap = recorder.snapshot()
    assert code == pytest.ExitCode.TESTS_FAILED
    assert tuple(snap["outcomes"].values()) == ("XPASSED",)


def test_effect_policy_serialized_fields_equal_effectpolicy_dataclass_fields(evidence_dag_plan_contract):
    mapping = evidence_dag_plan_contract.effect_policy_mapping()
    assert tuple(mapping) == tuple(c.EffectPolicy.__dataclass_fields__)
    assert c.effect_policy_from_mapping(mapping) == evidence_dag_plan_contract.effect_policy()


def test_fv3_refuses_missing_or_renamed_effect_policy_field(tmp_path, evidence_dag_plan_contract):
    for mode, field in (("DELETE", "shell_true_policy"), ("RENAME", "local_module_call_resolution_policy")):
        bad_plan = write_effect_policy_variant(tmp_path, evidence_dag_plan_contract, mode, field)
        with pytest.raises(TestContractError):
            c.verify_fv3(bad_plan)


def test_effect_scanner_subprocess_alias_is_process():
    result = c.scan_synthetic_effect_source("from subprocess import run as r\ndef f():\n    return r(['true'])\n")
    assert result.has_effect(c.EffectKind.PROCESS)


def test_effect_scanner_shell_true_fails_closed():
    result = c.scan_synthetic_effect_source("import subprocess\ndef f():\n    return subprocess.run('true', shell=True)\n")
    assert result.failed_closed is True


def test_effect_scanner_unlisted_os_callable_fails_closed():
    result = c.scan_synthetic_effect_source("import os\ndef f():\n    return os.getpid()\n")
    assert result.has_effect(c.EffectKind.EFFECT_UNKNOWN)
    assert result.failed_closed is True


def test_allowed_command_manifest_is_exact_and_unique(evidence_dag_plan_contract):
    records = evidence_dag_plan_contract.allowed_commands()
    assert len(records) == 70
    assert len({x.task_step_id for x in records}) == 70
    assert tuple(x.stdin_block_id for x in records if x.stdin_mode is c.StdinMode.EXACT_BYTES) == (
        "PRETASK_BASELINE_PY", "FV1_PY", "FV_DRIVER_PY"
    )


def test_command_manifest_stdin_digests_recompute_from_plan_blocks(evidence_dag_plan_contract):
    for allowed in evidence_dag_plan_contract.allowed_commands():
        if allowed.stdin_mode is c.StdinMode.NONE:
            assert allowed.expected_stdin_octets == 0
            assert allowed.expected_stdin_sha256 is None
            continue
        body = evidence_dag_plan_contract.stdin_block_bytes(allowed.stdin_block_id)
        assert len(body) == allowed.expected_stdin_octets
        assert hashlib.sha256(body).hexdigest() == allowed.expected_stdin_sha256


def test_command_ledger_same_argv_exact_stdin_passes(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    start, end = exact_ledger_pair_for(allowed)
    assert c.validate_command_event_pair(start, end, allowed, start.control_inputs) is True


def test_command_ledger_one_byte_changed_stdin_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    start, end = exact_ledger_pair_for(allowed)
    with pytest.raises(TestContractError):
        c.validate_command_event_pair(start, dataclasses.replace(end, stdin_sha256="0"*64), allowed, start.control_inputs)


def test_command_ledger_same_argv_different_python_program_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    start, end = exact_ledger_pair_for(allowed)
    body = b"raise SystemExit(0)\n"
    changed = dataclasses.replace(end, stdin_sha256=hashlib.sha256(body).hexdigest(), stdin_octets=len(body))
    with pytest.raises(TestContractError):
        c.validate_command_event_pair(start, changed, allowed, start.control_inputs)


def test_command_ledger_exact_stdin_mismatched_octet_count_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    start, end = exact_ledger_pair_for(allowed)
    with pytest.raises(TestContractError):
        c.validate_command_event_pair(start, dataclasses.replace(end, stdin_octets=end.stdin_octets+1), allowed, start.control_inputs)


def test_command_ledger_start_end_stdin_mismatch_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    start, end = exact_ledger_pair_for(allowed)
    with pytest.raises(TestContractError):
        c.validate_command_event_pair(start, dataclasses.replace(end, stdin_sha256="f"*64), allowed, start.control_inputs)


def test_command_ledger_none_with_nonzero_stdin_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("T01_RED")
    start, end = exact_ledger_pair_for(allowed)
    with pytest.raises(TestContractError):
        c.validate_command_event_pair(dataclasses.replace(start, stdin_octets=1), end, allowed, end.control_inputs)


# V7 singleton control-input, Path namespace and source-conformance falsifiers.
def test_command_ledger_same_argv_stdin_different_implementation_base_fails(evidence_dag_plan_contract):
    events = exact_controlled_run_ledger_for(evidence_dag_plan_contract, "PRE_RECEIPT", AUTH_BASE, AUTH_PLAN_BLOB)
    changed = _mutate_control_input(events, "PRETASK_BASELINE_CAPTURE", "G0_REV18_IMPLEMENTATION_BASE", "3"*40)
    with pytest.raises(TestContractError): c.validate_controlled_run_ledger(changed, "PRE_RECEIPT", AUTH_BASE, AUTH_PLAN_BLOB)


def test_command_ledger_same_argv_stdin_different_plan_path_fails(evidence_dag_plan_contract):
    events = exact_controlled_run_ledger_for(evidence_dag_plan_contract, "PRE_RECEIPT", AUTH_BASE, AUTH_PLAN_BLOB)
    changed = _mutate_control_input(events, "FV1_EXACT_TEST_SET", "G0_REV18_V7_PLAN_PATH", "docs/superpowers/plans/not-the-approved-v7.md")
    with pytest.raises(TestContractError): c.validate_controlled_run_ledger(changed, "PRE_RECEIPT", AUTH_BASE, AUTH_PLAN_BLOB)


def test_approved_plan_identity_wrong_bytes_at_canonical_path_fails(tmp_path):
    plan_path = tmp_path / CANONICAL_V7_PLAN
    plan_path.parent.mkdir(parents=True)
    plan_path.write_bytes(b"unapproved plan bytes\n")
    with pytest.raises(TestContractError): c.verify_approved_plan_identity(tmp_path, plan_path, AUTH_PLAN_BLOB)


def test_command_ledger_pre_post_phase_mutation_fails(evidence_dag_plan_contract):
    events = exact_controlled_run_ledger_for(evidence_dag_plan_contract, "PRE_RECEIPT", AUTH_BASE, AUTH_PLAN_BLOB)
    changed = _mutate_control_input(events, "FV2_FV3_FV4_FV5_FV6_FV8_DRIVER", "G0_REV18_VERIFY_PHASE", "POST_RECEIPT")
    with pytest.raises(TestContractError): c.validate_controlled_run_ledger(changed, "PRE_RECEIPT", AUTH_BASE, AUTH_PLAN_BLOB)


def test_command_ledger_start_end_control_input_mismatch_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    exact = (("G0_REV18_V7_PLAN_PATH", CANONICAL_V7_PLAN), ("G0_REV18_APPROVED_PLAN_BLOB", AUTH_PLAN_BLOB))
    start, end = exact_ledger_pair_for(allowed, exact)
    changed_end = dataclasses.replace(end, control_inputs=(exact[0], (exact[1][0], "3"*40)))
    with pytest.raises(TestContractError): c.validate_command_event_pair(start, changed_end, allowed, exact)


def test_command_ledger_missing_required_control_input_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    exact = (("G0_REV18_V7_PLAN_PATH", CANONICAL_V7_PLAN), ("G0_REV18_APPROVED_PLAN_BLOB", AUTH_PLAN_BLOB))
    start, end = exact_ledger_pair_for(allowed, exact)
    with pytest.raises(TestContractError): c.validate_command_event_pair(dataclasses.replace(start, control_inputs=exact[:1]), dataclasses.replace(end, control_inputs=exact[:1]), allowed, exact)


def test_command_ledger_extra_control_input_fails(evidence_dag_plan_contract):
    allowed = evidence_dag_plan_contract.allowed_command("FV1_EXACT_TEST_SET")
    exact = (("G0_REV18_V7_PLAN_PATH", CANONICAL_V7_PLAN), ("G0_REV18_APPROVED_PLAN_BLOB", AUTH_PLAN_BLOB))
    start, end = exact_ledger_pair_for(allowed, exact)
    extra = exact + (("UNAUTHORIZED_CONTROL_INPUT", "x"),)
    with pytest.raises(TestContractError): c.validate_command_event_pair(start, end, allowed, extra)


def test_path_walk_is_fail_closed():
    result = c.scan_synthetic_effect_source("from pathlib import Path\ndef f(p):\n    return Path(p).walk()\n")
    assert any(x.kind is c.EffectKind.EFFECT_UNKNOWN for x in result.findings)


def test_path_unlisted_callable_is_fail_closed():
    result = c.scan_synthetic_effect_source("from pathlib import Path\ndef f(p):\n    return Path(p).exists()\n")
    assert any(x.kind is c.EffectKind.EFFECT_UNKNOWN for x in result.findings)


def test_path_harmless_callable_requires_exact_allowlist_membership(evidence_dag_plan_contract):
    policy = evidence_dag_plan_contract.effect_policy()
    assert policy.path_harmless_call_allowlist == ("Path.as_posix", "Path.is_absolute", "Path.joinpath", "Path.relative_to", "Path.with_name", "Path.with_suffix")
    good = c.scan_synthetic_effect_source("from pathlib import Path\ndef f(p):\n    return Path(p).as_posix()\n")
    bad = c.scan_synthetic_effect_source("from pathlib import Path\ndef f(p):\n    return Path(p).exists()\n")
    assert not good.findings
    assert any(x.kind is c.EffectKind.EFFECT_UNKNOWN for x in bad.findings)


def test_path_listed_traversal_outside_census_leaf_fails():
    result = c.scan_synthetic_effect_source("from pathlib import Path\ndef f(p):\n    return tuple(Path(p).rglob('*'))\n")
    assert any(x.kind is c.EffectKind.TRAVERSAL for x in result.findings)


def test_path_traversal_propagates_through_local_wrapper():
    result = c.scan_synthetic_effect_source("from pathlib import Path\ndef inner(p):\n    return Path(p).walk()\ndef outer(p):\n    return inner(p)\n")
    assert ("synthetic", "synthetic") not in result.resolved_local_edges
    assert any(caller.endswith(".outer") and callee.endswith(".inner") for caller, callee in result.resolved_local_edges)
    assert any(x.kind is c.EffectKind.EFFECT_UNKNOWN for x in result.findings)


def test_path_alias_import_has_same_classification():
    direct = c.scan_synthetic_effect_source("from pathlib import Path\ndef f(p):\n    return Path(p).walk()\n")
    alias = c.scan_synthetic_effect_source("import pathlib as pl\ndef f(p):\n    return pl.Path(p).walk()\n")
    kinds = lambda result: tuple(sorted(x.kind.value for x in result.findings))
    assert kinds(direct) == kinds(alias) == ("EFFECT_UNKNOWN",)


def test_effect_scanner_source_contract_exact_region_is_required(tmp_path):
    plan_path = Path(CANONICAL_V7_PLAN)
    source = load_plan_contract(plan_path).effect_scanner_source_contract_bytes()
    scanner = write_scanner_contract_fixture(tmp_path, source)
    c.verify_effect_scanner_source_contract(plan_path, scanner)


@pytest.mark.parametrize("mutation", ["extra_safe", "renamed_list", "hidden_branch", "absent_from_roots"])
def test_effect_scanner_source_contract_rejects_widening(tmp_path, mutation):
    plan_path = Path(CANONICAL_V7_PLAN)
    source = load_plan_contract(plan_path).effect_scanner_source_contract_bytes()
    if mutation in ("extra_safe", "absent_from_roots"):
        bad = source.replace(b'if symbol.startswith("Path."):\n', b'if symbol == "Path.hidden_safe":\n            return None\n        if symbol.startswith("Path."):\n', 1)
    elif mutation == "renamed_list":
        bad = source.replace(b"policy.path_harmless_call_allowlist", b"EXTRA_PATH_SAFE_LIST", 1)
    else:
        bad = source.replace(b"def classify(symbol: str, *, shell_true: bool) -> EffectKind | None:\n", b"def classify(symbol: str, *, shell_true: bool) -> EffectKind | None:\n        if symbol.endswith('.secret_exception'):\n            return None\n", 1)
    scanner = write_scanner_contract_fixture(tmp_path, bad)
    with pytest.raises(TestContractError): c.verify_effect_scanner_source_contract(plan_path, scanner)
