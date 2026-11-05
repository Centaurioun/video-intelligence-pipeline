"""Generate and verify the synthetic-only PR #258 bounded-admission receipt."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from typing import Any


REPOSITORY = "Centaurioun/video-intelligence-pipeline"
SCOPE = "PR258_BOUNDED_ADMISSION"
SCHEMA = "bounded-admission-receipt.v1"
WORKFLOW = ".github/workflows/python-synthetic-smoke.yml"
TEST_PATH = "tests/vip_fvs/unit/test_bounded_admission.py"
NODE_BASELINE_PATH = "tests/contracts/bounded_admission_expected_nodeids.json"
LOCK_PATH = "requirements/gate0.lock"
SOURCE_PATHS = (
    "src/vip_fvs/_bounded_admission_fs.py",
    "src/vip_fvs/bounded_admission.py",
)
ORIGINAL_SOURCE_BLOBS = {
    "src/vip_fvs/_bounded_admission_fs.py": "bc1db5388d419057d0e7cc375283605e8832dd3d",
    "src/vip_fvs/bounded_admission.py": "995f7435979035c86f4735577d9d57d2d2041b40",
}
ORIGINAL_TEST_BLOB = "5ecbbd33d9d136984424cdcb787669b83be4db84"
EXPECTED_NODE_IDS_SHA256 = "4fd239a941011e352cd3e28d7f1413d36881f009a7bae9c3d6255e86ac7fec3f"
REQUIRED_ARTIFACTS = ["bounded-admission-junit.xml", "bounded-admission-receipt.json"]
AUTHORIZATION = {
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
}
ATTRIBUTION = {
    "canonical_history": "NOT_INCLUDED",
    "lab_results": "NOT_INCLUDED",
    "combined_pass": False,
}
RECEIPT_FIELDS = {
    "schema_version", "lane", "scope", "status", "test_execution_status", "repository",
    "checkout_commit_sha", "checkout_tree_sha", "pr_source_head_sha",
    "pr_base_sha", "pr_merge_sha", "workflow_path", "workflow_blob_sha",
    "implementation_blobs", "test_blob_sha", "dependency_lock_sha256",
    "python_version", "pytest_version", "github_run_id", "github_job_id",
    "logical_job_key", "expected_nodes_sha256", "expected_node_ids",
    "focused_test_path", "collected_node_ids", "executed_node_ids", "counts", "pytest_exit_code",
    "collection_exit_code", "junit_sha256", "blockers", "not_run_node_ids", "required_artifacts",
    "authorization", "evidence_attribution",
}
COUNT_FIELDS = {"collected", "executed", "passed", "failed", "errors", "skipped", "deselected"}


class ReceiptValidationError(ValueError):
    """The receipt cannot support a fail-closed PASS."""


def _canonical_nodes(node_ids: list[str]) -> bytes:
    return (json.dumps(sorted(node_ids), ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def load_expected_nodes(repo_root: Path) -> list[str]:
    path = repo_root / NODE_BASELINE_PATH
    try:
        raw = path.read_bytes()
        node_ids = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReceiptValidationError("expected node baseline is missing or invalid") from exc
    if not isinstance(node_ids, list) or not node_ids or any(not isinstance(item, str) for item in node_ids):
        raise ReceiptValidationError("expected node baseline must be a nonempty string list")
    if node_ids != sorted(node_ids) or len(node_ids) != len(set(node_ids)):
        raise ReceiptValidationError("expected node baseline must be sorted and unique")
    if hashlib.sha256(_canonical_nodes(node_ids)).hexdigest() != EXPECTED_NODE_IDS_SHA256:
        raise ReceiptValidationError("expected node baseline digest mismatch")
    return node_ids


def required_file_blockers(repo_root: Path) -> list[str]:
    required = (*SOURCE_PATHS, TEST_PATH, NODE_BASELINE_PATH, WORKFLOW, LOCK_PATH)
    return [f"MISSING_REQUIRED_FILE:{path}" for path in required if not (repo_root / path).is_file()]


def validate_artifact_files(receipt_path: Path, junit_path: Path) -> None:
    missing = [path.name for path in (receipt_path, junit_path) if not path.is_file() or path.stat().st_size == 0]
    if missing:
        raise ReceiptValidationError(f"missing or empty required artifact(s): {', '.join(missing)}")


def _junit_population(junit_bytes: bytes) -> tuple[list[str], dict[str, int]]:
    try:
        root = ET.fromstring(junit_bytes)
    except ET.ParseError as exc:
        raise ReceiptValidationError("JUnit XML is invalid") from exc
    if root.tag not in ("testsuite", "testsuites"):
        raise ReceiptValidationError("JUnit root must be testsuite or testsuites")
    cases = list(root.iter("testcase"))
    node_ids: list[str] = []
    failed = errors = skipped = 0
    for case in cases:
        values = [prop.get("value", "") for prop in case.findall("./properties/property") if prop.get("name") == "nodeid"]
        if len(values) == 1 and values[0]:
            node_ids.append(values[0])
        elif not values and case.get("classname") and case.get("name"):
            node_ids.append(f"{case.get('classname', '').replace('.', '/')}.py::{case.get('name')}")
        else:
            raise ReceiptValidationError("JUnit testcase has no unambiguous node identity")
        is_failed = case.find("failure") is not None
        is_error = case.find("error") is not None
        is_skipped = case.find("skipped") is not None
        if sum((is_failed, is_error, is_skipped)) > 1:
            raise ReceiptValidationError("JUnit testcase has contradictory outcomes")
        failed += int(is_failed)
        errors += int(is_error)
        skipped += int(is_skipped)
    if root.tag == "testsuites":
        suites = list(root.findall(".//testsuite"))
        if not suites:
            raise ReceiptValidationError("JUnit testsuites root has no suite")
        if root.attrib:
            suites.insert(0, root)
    else:
        suites = [root]
    for suite in suites:
        scoped_cases = list(suite.iter("testcase"))
        expected_counts = {
            "tests": len(scoped_cases),
            "failures": sum(case.find("failure") is not None for case in scoped_cases),
            "errors": sum(case.find("error") is not None for case in scoped_cases),
            "skipped": sum(case.find("skipped") is not None for case in scoped_cases),
        }
        for field, expected_count in expected_counts.items():
            if field not in suite.attrib:
                raise ReceiptValidationError(f"JUnit suite is missing declared {field} count")
            if _xml_int(suite.attrib[field], f"JUnit {field}") != expected_count:
                raise ReceiptValidationError(f"JUnit declared {field} count contradicts testcase population")
    return sorted(node_ids), {
        "executed": len(cases), "passed": len(cases) - failed - errors - skipped,
        "failed": failed, "errors": errors, "skipped": skipped,
    }


def _strict_int(value: Any, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ReceiptValidationError(f"{field} must be a nonnegative integer")
    return value


def _xml_int(value: str, field: str) -> int:
    if re.fullmatch(r"[0-9]+", value) is None:
        raise ReceiptValidationError(f"{field} must be a nonnegative integer")
    return int(value)


def _validate_receipt_header(receipt: dict[str, Any]) -> None:
    if not isinstance(receipt, dict) or set(receipt) != RECEIPT_FIELDS:
        raise ReceiptValidationError("receipt fields are missing or unexpected")
    if receipt["schema_version"] != SCHEMA or receipt["scope"] != SCOPE or receipt["lane"] != "canonical":
        raise ReceiptValidationError("receipt schema, scope, or owner lane mismatch")
    if receipt["status"] != "PASS":
        raise ReceiptValidationError("receipt status is not PASS")
    if receipt["test_execution_status"] != "PASS":
        raise ReceiptValidationError("test execution status is not PASS")


def _validate_receipt_identity(receipt: dict[str, Any], expected_identity: dict[str, Any]) -> None:
    for field, value in expected_identity.items():
        if receipt.get(field) != value:
            raise ReceiptValidationError(f"receipt identity mismatch: {field}")
    if receipt["repository"] != REPOSITORY or receipt["workflow_path"] != WORKFLOW:
        raise ReceiptValidationError("wrong repository or workflow identity")
    if receipt["focused_test_path"] != TEST_PATH:
        raise ReceiptValidationError("wrong focused test selection")
    if not isinstance(receipt["logical_job_key"], str) or not receipt["logical_job_key"]:
        raise ReceiptValidationError("logical job key is required independently of numeric job ID")
    job_id = receipt["github_job_id"]
    if job_id is not None and (type(job_id) is not int or job_id <= 0):
        raise ReceiptValidationError("numeric job ID must be a positive observed integer or null")
    if type(receipt["github_run_id"]) is not int or receipt["github_run_id"] <= 0:
        raise ReceiptValidationError("GitHub run ID must be a positive integer")
    for field in ("checkout_commit_sha", "checkout_tree_sha", "pr_source_head_sha", "pr_base_sha", "workflow_blob_sha", "test_blob_sha"):
        if not isinstance(receipt[field], str) or re.fullmatch(r"[0-9a-f]{40}", receipt[field]) is None:
            raise ReceiptValidationError(f"invalid Git SHA: {field}")
    merge_sha = receipt["pr_merge_sha"]
    if not isinstance(merge_sha, str) or re.fullmatch(r"[0-9a-f]{40}", merge_sha) is None:
        raise ReceiptValidationError("invalid PR merge SHA")
    if merge_sha != receipt["checkout_commit_sha"]:
        raise ReceiptValidationError("PR merge SHA differs from actual checkout commit")
    if merge_sha == receipt["pr_source_head_sha"]:
        raise ReceiptValidationError("PR merge SHA cannot be substituted with source head SHA")
    if receipt["implementation_blobs"] != expected_identity.get("implementation_blobs"):
        raise ReceiptValidationError("implementation blob identity mismatch")


def _validate_node_evidence(
    receipt: dict[str, Any], junit_bytes: bytes, *, expected_node_ids: list[str],
    expected_node_ids_sha256: str,
) -> dict[str, int]:
    if hashlib.sha256(junit_bytes).hexdigest() != receipt["junit_sha256"]:
        raise ReceiptValidationError("JUnit SHA-256 mismatch")
    if receipt["expected_nodes_sha256"] != expected_node_ids_sha256:
        raise ReceiptValidationError("pinned expected-node digest mismatch")
    if receipt["expected_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("receipt expected nodes differ from the pinned baseline")
    for field in ("expected_node_ids", "collected_node_ids", "executed_node_ids"):
        values = receipt[field]
        if not isinstance(values, list) or any(not isinstance(node, str) for node in values):
            raise ReceiptValidationError(f"{field} must be a list of node IDs")
        if len(values) != len(set(values)):
            raise ReceiptValidationError(f"{field} contains duplicate nodes")
    if receipt["collected_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("collected nodes differ from exact expected set")
    if receipt["executed_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("executed nodes differ from exact expected set")
    junit_nodes, junit_counts = _junit_population(junit_bytes)
    if len(junit_nodes) != len(set(junit_nodes)):
        raise ReceiptValidationError("JUnit contains duplicate node IDs")
    if junit_nodes != expected_node_ids:
        raise ReceiptValidationError("JUnit population differs from exact expected node set")
    return junit_counts


def _validate_execution_results(
    receipt: dict[str, Any], expected_node_ids: list[str], junit_counts: dict[str, int],
) -> None:
    counts = receipt["counts"]
    if not isinstance(counts, dict) or set(counts) != COUNT_FIELDS:
        raise ReceiptValidationError("receipt counter fields are missing or unexpected")
    for name, count in counts.items():
        _strict_int(count, f"count {name}")
    if counts["collected"] != len(expected_node_ids) or counts["executed"] != len(expected_node_ids):
        raise ReceiptValidationError("receipt collected/executed totals are incomplete")
    for name in ("passed", "failed", "errors", "skipped"):
        if counts[name] != junit_counts[name]:
            raise ReceiptValidationError(f"JUnit/receipt counter mismatch: {name}")
    if counts["deselected"] != 0:
        raise ReceiptValidationError("deselected nodes are not accepted")
    if counts["passed"] != len(expected_node_ids) or any(counts[name] for name in ("failed", "errors", "skipped", "deselected")):
        raise ReceiptValidationError("PASS requires every expected node to pass without skip or deselection")
    if type(receipt["pytest_exit_code"]) is not int or receipt["pytest_exit_code"] != 0:
        raise ReceiptValidationError("PASS requires a zero pytest exit code")
    if type(receipt["collection_exit_code"]) is not int or receipt["collection_exit_code"] != 0:
        raise ReceiptValidationError("PASS requires a zero pytest collection exit code")
    if receipt["blockers"] != [] or receipt["not_run_node_ids"] != []:
        raise ReceiptValidationError("PASS cannot contain blockers or NOT RUN nodes")


def _validate_receipt_boundaries(receipt: dict[str, Any]) -> None:
    if receipt["required_artifacts"] != REQUIRED_ARTIFACTS:
        raise ReceiptValidationError("required evidence artifact list mismatch")
    if receipt["authorization"] != AUTHORIZATION:
        raise ReceiptValidationError("authorization boundary is missing or promoted")
    if receipt["evidence_attribution"] != ATTRIBUTION:
        raise ReceiptValidationError("receipt incorrectly attributes another evidence lane")


def validate_receipt_payload(
    receipt: dict[str, Any], junit_bytes: bytes, *, expected_node_ids: list[str],
    expected_node_ids_sha256: str, expected_identity: dict[str, Any],
) -> None:
    _validate_receipt_header(receipt)
    _validate_receipt_identity(receipt, expected_identity)
    junit_counts = _validate_node_evidence(
        receipt, junit_bytes, expected_node_ids=expected_node_ids,
        expected_node_ids_sha256=expected_node_ids_sha256,
    )
    _validate_execution_results(receipt, expected_node_ids, junit_counts)
    _validate_receipt_boundaries(receipt)


def _git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo_root), *args], check=True, text=True, capture_output=True)
    return result.stdout.strip()


def _blob(repo_root: Path, path: str) -> str:
    return _git(repo_root, "rev-parse", f"HEAD:{path}")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _identity(repo_root: Path) -> tuple[dict[str, Any], list[str]]:
    blockers = required_file_blockers(repo_root)
    identity: dict[str, Any] = {
        "repository": os.environ.get("GITHUB_REPOSITORY", "NOT_OBSERVED"),
        "checkout_commit_sha": _git(repo_root, "rev-parse", "HEAD"),
        "checkout_tree_sha": _git(repo_root, "rev-parse", "HEAD^{tree}"),
        "pr_source_head_sha": os.environ.get("PR_SOURCE_HEAD_SHA", "NOT_OBSERVED"),
        "pr_base_sha": os.environ.get("PR_BASE_SHA", "NOT_OBSERVED"),
        "pr_merge_sha": os.environ.get("PR_MERGE_SHA") or None,
        "workflow_path": WORKFLOW,
        "workflow_blob_sha": _blob(repo_root, WORKFLOW) if (repo_root / WORKFLOW).is_file() else "NOT_OBSERVED",
        "implementation_blobs": {
            path: _blob(repo_root, path) if (repo_root / path).is_file() else "NOT_OBSERVED"
            for path in SOURCE_PATHS
        },
        "test_blob_sha": _blob(repo_root, TEST_PATH) if (repo_root / TEST_PATH).is_file() else "NOT_OBSERVED",
        "dependency_lock_sha256": _sha256(repo_root / LOCK_PATH) if (repo_root / LOCK_PATH).is_file() else "NOT_OBSERVED",
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
        "pytest_version": importlib.metadata.version("pytest"),
        "github_run_id": _positive_env_int("GITHUB_RUN_ID"),
        "github_job_id": _positive_env_int("GITHUB_JOB_ID", optional=True),
        "logical_job_key": os.environ.get("LOGICAL_JOB_KEY", "NOT_OBSERVED"),
    }
    if identity["repository"] != REPOSITORY:
        blockers.append("WRONG_REPOSITORY")
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request" or os.environ.get("PR_NUMBER") != "258":
        blockers.append("WRONG_PULL_REQUEST_CONTEXT")
    if os.environ.get("GITHUB_REF") != "refs/pull/258/merge":
        blockers.append("WRONG_PULL_REQUEST_REF")
    if not _is_sha(identity["pr_source_head_sha"]) or not _is_sha(identity["pr_base_sha"]):
        blockers.append("PR_SOURCE_OR_BASE_SHA_NOT_OBSERVED")
    if identity["pr_merge_sha"] is not None and not _is_sha(identity["pr_merge_sha"]):
        blockers.append("PR_MERGE_SHA_INVALID")
    if identity["pr_merge_sha"] is None:
        blockers.append("PR_MERGE_SHA_NOT_OBSERVED")
    elif identity["pr_merge_sha"] != identity["checkout_commit_sha"]:
        blockers.append("PR_MERGE_SHA_CHECKOUT_MISMATCH")
    if identity["pr_merge_sha"] == identity["pr_source_head_sha"]:
        blockers.append("PR_MERGE_SHA_CONFUSED_WITH_SOURCE_HEAD")
    github_sha = os.environ.get("GITHUB_SHA")
    if github_sha != identity["checkout_commit_sha"]:
        blockers.append("CHECKOUT_SHA_MISMATCH")
    for field_name in ("pr_source_head_sha", "pr_base_sha"):
        sha = identity[field_name]
        if _is_sha(sha):
            try:
                subprocess.run(
                    ["git", "-C", str(repo_root), "merge-base", "--is-ancestor", sha, "HEAD"],
                    check=True, capture_output=True,
                )
            except subprocess.CalledProcessError:
                blockers.append(f"{field_name.upper()}_NOT_IN_CHECKOUT_ANCESTRY")
    for path, original_blob in ORIGINAL_SOURCE_BLOBS.items():
        if identity["implementation_blobs"].get(path) != original_blob:
            blockers.append(f"ORIGINAL_SOURCE_BLOB_CHANGED:{path}")
    if identity["test_blob_sha"] != ORIGINAL_TEST_BLOB:
        blockers.append("ORIGINAL_BOUNDED_ADMISSION_TEST_BLOB_CHANGED")
    expected_python = os.environ.get("EXPECTED_PYTHON_VERSION")
    if expected_python != identity["python_version"]:
        blockers.append("WRONG_PYTHON_VERSION")
    if identity["github_run_id"] is None:
        blockers.append("GITHUB_RUN_ID_NOT_OBSERVED")
    job_id_env = os.environ.get("GITHUB_JOB_ID")
    if job_id_env not in (None, "") and identity["github_job_id"] is None:
        blockers.append("GITHUB_JOB_ID_INVALID")
    if identity["logical_job_key"] in (None, "", "NOT_OBSERVED"):
        blockers.append("LOGICAL_JOB_KEY_NOT_OBSERVED")
    if (repo_root / LOCK_PATH).is_file():
        lock_text = (repo_root / LOCK_PATH).read_text(encoding="utf-8")
        pinned_pytest = next((line.strip().split("==", 1)[1] for line in lock_text.splitlines()
                              if line.strip().startswith("pytest==") and line.strip().count("==") == 1), None)
        if pinned_pytest is None or identity["pytest_version"] != pinned_pytest:
            blockers.append("PYTEST_VERSION_DIFFERS_FROM_LOCKFILE")
    return identity, blockers


def _positive_env_int(name: str, *, optional: bool = False) -> int | None:
    value = os.environ.get(name)
    if optional and value in (None, ""):
        return None
    if value is None or re.fullmatch(r"[1-9][0-9]*", value) is None:
        return None
    return int(value)


def _is_sha(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _parse_collect_output(output: str) -> list[str]:
    # Pytest emits each collected item as a node ID. Keep every node, including
    # plugin-injected or otherwise unexpected paths, so exact-set validation
    # can reject unauthorized additions instead of silently filtering them.
    return sorted(line.strip() for line in output.splitlines() if "::" in line)


def _empty_junit() -> bytes:
    return b'<testsuites tests="0" failures="0" errors="0" skipped="0"><testsuite tests="0" failures="0" errors="0" skipped="0"/></testsuites>'


def run_receipt(repo_root: Path, junit_path: Path, receipt_path: Path) -> int:
    repo_root = repo_root.resolve()
    blockers = required_file_blockers(repo_root)
    expected: list[str] = []
    try:
        expected = load_expected_nodes(repo_root)
    except ReceiptValidationError as exc:
        blockers.append(f"EXPECTED_NODE_BASELINE_INVALID:{exc}")
    identity, context_blockers = _identity(repo_root)
    blockers.extend(context_blockers)
    collected: list[str] = []
    executed: list[str] = []
    junit_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    junit_path.write_bytes(_empty_junit())
    collect_code: int | None = None
    pytest_code: int | None = None
    counts = {key: 0 for key in COUNT_FIELDS}
    if not blockers:
        collect = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", TEST_PATH],
            cwd=repo_root, env={**os.environ, "PYTHONPATH": "src:experiments:scripts"},
            text=True, capture_output=True,
        )
        collect_code = collect.returncode
        print(collect.stdout, end="")
        if collect.stderr:
            print(collect.stderr, end="", file=sys.stderr)
        collected = _parse_collect_output(collect.stdout)
        counts["collected"] = len(collected)
        if collect.returncode != 0:
            blockers.append("COLLECTION_ERROR")
        elif collected != expected:
            blockers.append("COLLECTED_NODE_SET_MISMATCH")
        if not blockers:
            command = [sys.executable, "-m", "pytest", "-q", "--junitxml", str(junit_path), *expected]
            test_run = subprocess.run(
                command, cwd=repo_root, env={**os.environ, "PYTHONPATH": "src:experiments:scripts"},
                text=True, capture_output=True,
            )
            pytest_code = test_run.returncode
            print(test_run.stdout, end="")
            if test_run.stderr:
                print(test_run.stderr, end="", file=sys.stderr)
            if pytest_code != 0:
                blockers.append(f"PYTEST_EXIT_CODE:{pytest_code}")
            if junit_path.is_file():
                try:
                    executed, junit_counts = _junit_population(junit_path.read_bytes())
                    counts.update(junit_counts)
                    counts["executed"] = len(executed)
                    counts["deselected"] = max(0, len(collected) - len(executed))
                except ReceiptValidationError as exc:
                    blockers.append(f"JUNIT_INVALID:{exc}")
            else:
                blockers.append("JUNIT_MISSING")
    not_run = [node for node in expected if node not in executed]
    counts["collected"] = len(collected)
    counts["executed"] = len(executed)
    counts["passed"] = max(0, counts["executed"] - counts["failed"] - counts["errors"] - counts["skipped"])
    execution_counts_complete = (
        counts["executed"] == len(expected)
        and counts["passed"] == len(expected)
        and not any(counts[key] for key in ("failed", "errors", "skipped", "deselected"))
        and not not_run
    )
    if pytest_code == 0 and not execution_counts_complete:
        blockers.append("EXECUTION_COUNTS_NOT_ACCEPTABLE")
    if not blockers and pytest_code == 0 and execution_counts_complete:
        status = "PASS"
    elif "COLLECTED_NODE_SET_MISMATCH" in blockers or pytest_code is not None:
        status = "FAIL"
    else:
        status = "BLOCKED"
    if pytest_code is None and not blockers:
        status = "NOT RUN"
    receipt = {
        "schema_version": SCHEMA, "lane": "canonical", "scope": SCOPE, "status": status,
        "test_execution_status": "PASS" if pytest_code == 0 and not blockers else (
            "FAIL" if pytest_code is not None else "NOT RUN"
        ),
        **identity,
        "expected_nodes_sha256": EXPECTED_NODE_IDS_SHA256,
        "expected_node_ids": expected, "focused_test_path": TEST_PATH,
        "collected_node_ids": collected,
        "executed_node_ids": executed, "counts": counts,
        "collection_exit_code": collect_code,
        "pytest_exit_code": pytest_code,
        "junit_sha256": _sha256(junit_path), "blockers": sorted(set(blockers)),
        "not_run_node_ids": not_run, "required_artifacts": REQUIRED_ARTIFACTS,
        "authorization": AUTHORIZATION, "evidence_attribution": ATTRIBUTION,
    }
    receipt_path.write_text(json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    if status == "PASS":
        try:
            validate_receipt_payload(
                receipt, junit_path.read_bytes(), expected_node_ids=expected,
                expected_node_ids_sha256=EXPECTED_NODE_IDS_SHA256, expected_identity=identity,
            )
        except ReceiptValidationError as exc:
            receipt["status"] = "FAIL"
            receipt["blockers"].append(f"SELF_VALIDATION_FAILED:{exc}")
            receipt["blockers"] = sorted(set(receipt["blockers"]))
            receipt_path.write_text(json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
            return 1
    return 0 if status == "PASS" else 1


def verify_receipt(repo_root: Path, junit_path: Path, receipt_path: Path) -> None:
    validate_artifact_files(receipt_path, junit_path)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    identity, blockers = _identity(repo_root.resolve())
    if blockers:
        raise ReceiptValidationError("verification context blocked: " + ", ".join(sorted(set(blockers))))
    expected = load_expected_nodes(repo_root.resolve())
    validate_receipt_payload(
        receipt, junit_path.read_bytes(), expected_node_ids=expected,
        expected_node_ids_sha256=EXPECTED_NODE_IDS_SHA256, expected_identity=identity,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "verify"))
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--test-file", default=TEST_PATH)
    parser.add_argument("--junit", type=Path, default=Path("bounded-admission-junit.xml"))
    parser.add_argument("--receipt", type=Path, default=Path("bounded-admission-receipt.json"))
    args = parser.parse_args()
    if args.test_file != TEST_PATH:
        print(f"bounded-admission receipt rejected: unexpected focused test {args.test_file}", file=sys.stderr)
        return 1
    junit = args.junit if args.junit.is_absolute() else args.repo_root / args.junit
    receipt = args.receipt if args.receipt.is_absolute() else args.repo_root / args.receipt
    if args.action == "run":
        return run_receipt(args.repo_root, junit, receipt)
    try:
        verify_receipt(args.repo_root, junit, receipt)
    except (ReceiptValidationError, OSError, json.JSONDecodeError) as exc:
        print(f"bounded-admission receipt rejected: {exc}", file=sys.stderr)
        return 1
    print("bounded-admission receipt PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
