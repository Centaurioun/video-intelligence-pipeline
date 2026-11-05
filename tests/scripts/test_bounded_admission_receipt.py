from __future__ import annotations

import copy
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
import sys

import pytest

from bounded_admission_receipt import (
    ReceiptValidationError,
    _identity,
    _parse_collect_output,
    load_expected_nodes,
    required_file_blockers,
    run_receipt,
    ReceiptValidationContext,
    validate_artifact_files,
    validate_receipt_payload,
)
from _bounded_admission.execution import _receipt_status
from _bounded_admission.junit import _validate_expected_node_population


NODES = ["tests/example.py::test_a", "tests/example.py::test_b"]
ROOT = Path(__file__).resolve().parents[2]
NODE_DIGEST = hashlib.sha256((json.dumps(NODES, separators=(",", ":")) + "\n").encode()).hexdigest()
IDENTITY = {
    "repository": "Centaurioun/video-intelligence-pipeline",
    "checkout_commit_sha": "a" * 40,
    "checkout_tree_sha": "b" * 40,
    "pr_source_head_sha": "c" * 40,
    "pr_base_sha": "d" * 40,
    "pr_merge_sha": "a" * 40,
    "workflow_path": ".github/workflows/python-synthetic-smoke.yml",
    "workflow_blob_sha": "f" * 40,
    "implementation_blobs": {"src/a.py": "1" * 40, "src/b.py": "2" * 40},
    "test_blob_sha": "3" * 40,
    "dependency_lock_sha256": "4" * 64,
    "python_version": "3.14",
    "pytest_version": "8.3.3",
    "github_run_id": 123456,
    "github_job_id": None,
    "logical_job_key": "synthetic-smoke-python-3.14",
}


def _junit(nodes: list[str] = NODES, *, skipped: int = 0, failed: int = 0) -> bytes:
    cases = []
    for index, node in enumerate(nodes):
        module, name = node.split("::", 1)
        classname = module.removesuffix(".py").replace("/", ".")
        extra = "<skipped/>" if index < skipped else "<failure/>" if index < failed else ""
        cases.append(
            f'<testcase classname="{classname}" name="{name}">{extra}</testcase>'
        )
    failures = min(failed, len(nodes))
    skips = min(skipped, len(nodes))
    return (
        f'<testsuites tests="{len(nodes)}" failures="{failures}" errors="0" skipped="{skips}">'
        f'<testsuite tests="{len(nodes)}" failures="{failures}" errors="0" skipped="{skips}">'
        + "".join(cases)
        + "</testsuite></testsuites>"
    ).encode()


def _valid(junit: bytes | None = None) -> dict:
    raw = junit if junit is not None else _junit()
    return {
        "schema_version": "bounded-admission-receipt.v1",
        "lane": "canonical",
        "scope": "PR258_BOUNDED_ADMISSION",
        "status": "PASS",
        "test_execution_status": "PASS",
        **copy.deepcopy(IDENTITY),
        "expected_nodes_sha256": NODE_DIGEST,
        "expected_node_ids": NODES.copy(),
        "focused_test_path": "tests/vip_fvs/unit/test_bounded_admission.py",
        "collected_node_ids": NODES.copy(),
        "executed_node_ids": NODES.copy(),
        "counts": {
            "collected": 2, "executed": 2, "passed": 2, "failed": 0,
            "errors": 0, "skipped": 0, "deselected": 0,
        },
        "collection_exit_code": 0,
        "pytest_exit_code": 0,
        "junit_sha256": hashlib.sha256(raw).hexdigest(),
        "blockers": [],
        "not_run_node_ids": [],
        "required_artifacts": ["bounded-admission-junit.xml", "bounded-admission-receipt.json"],
        "authorization": {
            "scope": "SYNTHETIC_ONLY",
            "trusted_root_is_independent_source_authorization": False,
            "source_authorization": "CALLER_POLICY_REQUIRED",
            "source_occurrence_id": "NOT_FABRICATED",
            "source_revision_id": "NOT_FABRICATED",
            "real_media_provenance": "NOT_OBSERVED",
            "human_editorial_approval": "NOT_OBSERVED",
            "source_native_pts": "NOT_MEASURED",
            "gate_acceptance": "NOT_CLAIMED",
            "production_export_approval": "NOT_AUTHORIZED",
        },
        "evidence_attribution": {
            "canonical_history": "NOT_INCLUDED",
            "lab_results": "NOT_INCLUDED",
            "combined_pass": False,
        },
    }


def _validate(receipt: dict, junit: bytes | None = None) -> None:
    raw = junit if junit is not None else _junit()
    validate_receipt_payload(
        receipt,
        raw,
        ReceiptValidationContext(NODES, NODE_DIGEST, IDENTITY),
    )


def _set_valid_github_context(monkeypatch: pytest.MonkeyPatch) -> None:
    checkout = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True, text=True, capture_output=True,
    ).stdout.strip()
    source_head = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD^"], check=True, text=True, capture_output=True,
    ).stdout.strip()
    values = {
        "GITHUB_REPOSITORY": "Centaurioun/video-intelligence-pipeline",
        "GITHUB_EVENT_NAME": "pull_request",
        "PR_NUMBER": "258",
        "GITHUB_REF": "refs/pull/258/merge",
        "PR_SOURCE_HEAD_SHA": source_head,
        "PR_BASE_SHA": "c9d0daffbe8c599a8c65891e69d108c3169f8eb9",
        "PR_MERGE_SHA": checkout,
        "GITHUB_SHA": checkout,
        "EXPECTED_PYTHON_VERSION": f"{sys.version_info.major}.{sys.version_info.minor}",
        "GITHUB_RUN_ID": "123456",
        "GITHUB_JOB_ID": "654321",
        "LOGICAL_JOB_KEY": "synthetic-smoke-python-test",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)


def test_valid_receipt_requires_exact_identity_nodes_and_junit_agreement() -> None:
    _validate(_valid())


def test_validate_receipt_payload_uses_context_call_signature() -> None:
    parameters = inspect.signature(validate_receipt_payload).parameters
    assert list(parameters) == ["receipt", "junit_bytes", "context"]


def test_validate_receipt_payload_accepts_cohesive_validation_context() -> None:
    context = ReceiptValidationContext(NODES, NODE_DIGEST, IDENTITY)
    validate_receipt_payload(_valid(), _junit(), context)


def test_receipt_validation_preserves_header_before_identity_error_order() -> None:
    receipt = _valid()
    receipt["status"] = "BLOCKED"
    receipt["repository"] = "Centaurioun/other"
    with pytest.raises(ReceiptValidationError, match="receipt status is not PASS"):
        _validate(receipt)


@pytest.mark.parametrize(
    ("blockers", "pytest_exit_code", "counts_complete", "expected"),
    [
        ([], None, False, ("NOT RUN", "NOT RUN")),
        (["WRONG_PULL_REQUEST_CONTEXT"], None, False, ("BLOCKED", "NOT RUN")),
        (["COLLECTION_ERROR"], None, False, ("BLOCKED", "NOT RUN")),
        (["COLLECTED_NODE_SET_MISMATCH"], None, False, ("FAIL", "NOT RUN")),
        (["JUNIT_INVALID"], 0, False, ("FAIL", "FAIL")),
        (["PYTEST_EXIT_CODE:1"], 1, False, ("FAIL", "FAIL")),
        ([], 0, False, ("FAIL", "FAIL")),
        (["EXECUTION_COUNTS_NOT_ACCEPTABLE"], 0, False, ("FAIL", "FAIL")),
        ([], 0, True, ("PASS", "PASS")),
    ],
)
def test_status_transitions_preserve_fail_blocked_and_not_run(
    blockers: list[str], pytest_exit_code: int | None, counts_complete: bool,
    expected: tuple[str, str],
) -> None:
    assert _receipt_status(blockers, pytest_exit_code, counts_complete) == expected


def test_missing_required_source_is_a_blocker(tmp_path: Path) -> None:
    (tmp_path / "src/vip_fvs").mkdir(parents=True)
    (tmp_path / "src/vip_fvs/bounded_admission.py").write_text("pass\n")
    blockers = required_file_blockers(tmp_path)
    assert any("_bounded_admission_fs.py" in blocker for blocker in blockers)


def test_missing_expected_node_baseline_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(ReceiptValidationError, match="expected node baseline is missing or invalid"):
        load_expected_nodes(tmp_path)


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ([], "expected node baseline must be a nonempty string list"),
        (["tests/x.py::test_b", 1], "expected node baseline must be a nonempty string list"),
        (["tests/x.py::test_b", "tests/x.py::test_a"], "expected node baseline must be sorted and unique"),
        (["tests/x.py::test_a", "tests/x.py::test_a"], "expected node baseline must be sorted and unique"),
    ],
)
def test_expected_node_population_rejections_are_specific(value: object, reason: str) -> None:
    with pytest.raises(ReceiptValidationError, match=reason):
        _validate_expected_node_population(value)


def test_missing_github_identity_is_blocked_without_trusted_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    names = (
        "GITHUB_REPOSITORY", "GITHUB_EVENT_NAME", "PR_NUMBER", "PR_SOURCE_HEAD_SHA",
        "PR_BASE_SHA", "PR_MERGE_SHA", "GITHUB_SHA", "GITHUB_REF",
        "EXPECTED_PYTHON_VERSION", "GITHUB_RUN_ID", "GITHUB_JOB_ID", "LOGICAL_JOB_KEY",
    )
    for name in names:
        monkeypatch.delenv(name, raising=False)
    identity, blockers = _identity(Path(__file__).resolve().parents[2])
    assert identity["repository"] == "NOT_OBSERVED"
    assert "WRONG_REPOSITORY" in blockers
    assert "WRONG_PULL_REQUEST_CONTEXT" in blockers
    assert "WRONG_PULL_REQUEST_REF" in blockers
    assert "PR_SOURCE_OR_BASE_SHA_NOT_OBSERVED" in blockers
    assert "PR_MERGE_SHA_NOT_OBSERVED" in blockers
    assert "CHECKOUT_SHA_MISMATCH" in blockers
    assert "GITHUB_RUN_ID_NOT_OBSERVED" in blockers
    assert "LOGICAL_JOB_KEY_NOT_OBSERVED" in blockers
    assert not any(blocker.startswith("ORIGINAL_SOURCE_BLOB_CHANGED:") for blocker in blockers)


def test_complete_github_identity_has_no_context_blockers(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_valid_github_context(monkeypatch)
    _, blockers = _identity(ROOT)
    assert blockers == []


def test_wrong_repository_and_pull_request_context_are_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_valid_github_context(monkeypatch)
    monkeypatch.setenv("GITHUB_REPOSITORY", "Centaurioun/video-intelligence-pipeline-2")
    monkeypatch.setenv("PR_NUMBER", "259")
    monkeypatch.setenv("GITHUB_REF", "refs/pull/259/merge")
    _, blockers = _identity(ROOT)
    assert "WRONG_REPOSITORY" in blockers
    assert "WRONG_PULL_REQUEST_CONTEXT" in blockers
    assert "WRONG_PULL_REQUEST_REF" in blockers


@pytest.mark.parametrize(
    ("name", "value", "expected_blocker"),
    [
        ("GITHUB_RUN_ID", "0", "GITHUB_RUN_ID_NOT_OBSERVED"),
        ("GITHUB_JOB_ID", "not-an-id", "GITHUB_JOB_ID_INVALID"),
    ],
)
def test_invalid_run_or_job_identity_is_blocked(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str, expected_blocker: str,
) -> None:
    _set_valid_github_context(monkeypatch)
    monkeypatch.setenv(name, value)
    _, blockers = _identity(ROOT)
    assert expected_blocker in blockers


def test_missing_focused_test_source_is_a_blocker(tmp_path: Path) -> None:
    for relative in ("src/vip_fvs/_bounded_admission_fs.py", "src/vip_fvs/bounded_admission.py"):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("pass\n")
    blockers = required_file_blockers(tmp_path)
    assert any("test_bounded_admission.py" in blocker for blocker in blockers)


def test_wrong_expected_node_digest_is_rejected() -> None:
    receipt = _valid()
    receipt["expected_nodes_sha256"] = "0" * 64
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_replaced_or_additional_collected_node_is_rejected() -> None:
    receipt = _valid()
    receipt["collected_node_ids"] = [NODES[0], "tests/example.py::substitute"]
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_collection_parser_retains_unexpected_plugin_collected_nodes() -> None:
    expected = "tests/vip_fvs/unit/test_bounded_admission.py::test_a"
    injected = "tests/other.py::test_injected"
    output = f"{expected}\n{injected}\n2 tests collected in 0.01s\n"
    assert _parse_collect_output(output) == sorted((expected, injected))


def test_duplicate_junit_node_is_rejected() -> None:
    raw = _junit([NODES[0], NODES[0]])
    receipt = _valid(raw)
    receipt["expected_node_ids"] = [NODES[0], NODES[0]]
    with pytest.raises(ReceiptValidationError):
        _validate(receipt, raw)


def test_partial_execution_is_rejected() -> None:
    receipt = _valid()
    receipt["executed_node_ids"] = NODES[:1]
    receipt["counts"]["executed"] = 1
    receipt["counts"]["passed"] = 1
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_collection_error_cannot_be_reported_as_pass() -> None:
    receipt = _valid()
    receipt["blockers"] = ["COLLECTION_ERROR"]
    receipt["status"] = "BLOCKED"
    receipt["test_execution_status"] = "NOT RUN"
    receipt["collection_exit_code"] = 2
    receipt["pytest_exit_code"] = None
    receipt["collected_node_ids"] = []
    receipt["executed_node_ids"] = []
    receipt["counts"] = {key: 0 for key in receipt["counts"]}
    receipt["not_run_node_ids"] = NODES.copy()
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_skip_and_deselection_cannot_be_reported_as_pass() -> None:
    raw = _junit(skipped=1)
    receipt = _valid(raw)
    receipt["counts"]["skipped"] = 1
    receipt["counts"]["passed"] = 1
    with pytest.raises(ReceiptValidationError):
        _validate(receipt, raw)
    receipt = _valid()
    receipt["counts"]["deselected"] = 1
    with pytest.raises(ReceiptValidationError, match="deselected nodes are not accepted"):
        _validate(receipt)


def test_contradictory_receipt_counts_are_rejected() -> None:
    receipt = _valid()
    receipt["counts"]["passed"] = 3
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_contradictory_junit_counters_are_rejected() -> None:
    raw = _junit().replace(b'tests="2"', b'tests="3"', 1)
    receipt = _valid(raw)
    with pytest.raises(
        ReceiptValidationError,
        match="JUnit declared tests count contradicts testcase population",
    ):
        _validate(receipt, raw)


def test_boolean_pytest_exit_code_cannot_impersonate_zero() -> None:
    receipt = _valid()
    receipt["pytest_exit_code"] = False
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("pr_source_head_sha", "9" * 40),
        ("pr_merge_sha", "c" * 40),
        ("checkout_tree_sha", "8" * 40),
        ("workflow_blob_sha", "8" * 40),
        ("implementation_blobs", {"src/a.py": "7" * 40, "src/b.py": "2" * 40}),
        ("test_blob_sha", "6" * 40),
        ("python_version", "3.11"),
    ],
)
def test_wrong_identity_is_rejected(field: str, value: object) -> None:
    receipt = _valid()
    receipt[field] = value
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_failed_tests_reported_as_pass_are_rejected() -> None:
    raw = _junit(failed=1)
    receipt = _valid(raw)
    receipt["counts"]["failed"] = 1
    receipt["counts"]["passed"] = 1
    with pytest.raises(ReceiptValidationError):
        _validate(receipt, raw)


def test_missing_or_promoted_authorization_evidence_is_rejected() -> None:
    receipt = _valid()
    del receipt["authorization"]
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)
    receipt = _valid()
    receipt["authorization"]["trusted_root_is_independent_source_authorization"] = True
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_canonical_history_or_lab_results_cannot_be_attributed_to_this_slice() -> None:
    receipt = _valid()
    receipt["evidence_attribution"]["canonical_history"] = "PASS"
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)
    receipt = _valid()
    receipt["evidence_attribution"]["lab_results"] = "PASS"
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_receipt_boundary_errors_preserve_validation_order() -> None:
    receipt = _valid()
    receipt["required_artifacts"] = ["wrong.json"]
    receipt["authorization"]["trusted_root_is_independent_source_authorization"] = True
    receipt["evidence_attribution"]["canonical_history"] = "PASS"
    with pytest.raises(ReceiptValidationError, match="required evidence artifact list mismatch"):
        _validate(receipt)

    receipt = _valid()
    receipt["authorization"]["trusted_root_is_independent_source_authorization"] = True
    receipt["evidence_attribution"]["canonical_history"] = "PASS"
    with pytest.raises(ReceiptValidationError, match="authorization boundary is missing or promoted"):
        _validate(receipt)

    receipt = _valid()
    receipt["evidence_attribution"]["canonical_history"] = "PASS"
    with pytest.raises(ReceiptValidationError, match="receipt incorrectly attributes another evidence lane"):
        _validate(receipt)


def test_missing_required_artifact_fails_validation(tmp_path: Path) -> None:
    receipt_path = tmp_path / "bounded-admission-receipt.json"
    junit_path = tmp_path / "bounded-admission-junit.xml"
    receipt_path.write_text("{}\n")
    with pytest.raises(ReceiptValidationError):
        validate_artifact_files(receipt_path, junit_path)


def test_local_receipt_generation_records_not_run_without_hosted_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from bounded_admission_receipt import validate_artifact_files

    for name in (
        "GITHUB_REPOSITORY", "GITHUB_EVENT_NAME", "PR_NUMBER", "PR_SOURCE_HEAD_SHA",
        "PR_BASE_SHA", "PR_MERGE_SHA", "GITHUB_SHA", "GITHUB_REF", "GITHUB_RUN_ID",
        "GITHUB_JOB_ID", "LOGICAL_JOB_KEY", "EXPECTED_PYTHON_VERSION",
    ):
        monkeypatch.delenv(name, raising=False)
    junit = tmp_path / "bounded-admission-junit.xml"
    receipt_path = tmp_path / "bounded-admission-receipt.json"
    result = run_receipt(Path(__file__).resolve().parents[2], junit, receipt_path)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    validate_artifact_files(receipt_path, junit)
    assert result != 0
    assert receipt["status"] == "BLOCKED"
    assert receipt["test_execution_status"] == "NOT RUN"
    assert receipt["pytest_exit_code"] is None
    assert receipt["collection_exit_code"] is None
    assert receipt["executed_node_ids"] == []
    assert receipt["not_run_node_ids"] == load_expected_nodes(Path(__file__).resolve().parents[2])


def test_missing_receipt_field_is_rejected() -> None:
    receipt = _valid()
    del receipt["logical_job_key"]
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_wrong_repository_identity_is_rejected() -> None:
    receipt = _valid()
    receipt["repository"] = "Centaurioun/video-intelligence-pipeline-2"
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_wrong_focused_test_selection_is_rejected() -> None:
    receipt = _valid()
    receipt["focused_test_path"] = "tests/other.py"
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)


def test_invalid_junit_is_rejected() -> None:
    receipt = _valid(b"<not-xml")
    with pytest.raises(ReceiptValidationError):
        _validate(receipt, b"<not-xml")


def test_missing_dependency_identity_is_rejected() -> None:
    receipt = _valid()
    del receipt["dependency_lock_sha256"]
    with pytest.raises(ReceiptValidationError):
        _validate(receipt)
