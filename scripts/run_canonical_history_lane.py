#!/usr/bin/env python3
"""Validate and execute only the pinned canonical-history test selection."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_canonical_history_manifest import (
    EXPECTED_NODE_COUNT,
    ManifestValidationError,
    pull_request_event_identity,
    validate_execution_receipt,
    validate_manifest,
    pinned_node_ids,
)


WORKFLOW_PATH = ".github/workflows/canonical-history-regressions.yml"


@dataclass(frozen=True)
class _ReceiptPaths:
    junit: Path
    receipt: Path


@dataclass(frozen=True)
class _ParsedJUnitCases:
    results: dict[str, str]
    failures: int
    errors: int
    skips: int
    duplicate_cases: bool
    testcase_count: int


@dataclass
class _SelectedTests:
    root: Path
    node_ids: list[str]
    execution_json: Path
    junit_path: Path
    env: dict[str, str]
    receipt: dict


def _sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _dependency_inventory() -> list[str]:
    entries = []
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        version = distribution.version
        if name and version:
            entries.append(f"{name.lower().replace('_', '-')}=={version}")
    return sorted(set(entries))


def _write_empty_junit(path: Path, reason: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    suite = ET.Element("testsuite", name="canonical-history", tests="0", failures="0", errors="0", skipped="0")
    ET.SubElement(suite, "system-err").text = reason
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)


def _git(root: Path, *args: str) -> str | None:
    result = subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def _github_job_id() -> str | None:
    token = os.environ.get("GITHUB_TOKEN")
    repository = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    if any(not value for value in (token, repository, run_id)):
        return None

    payload = _fetch_workflow_jobs(token, repository, run_id)
    if payload is None:
        return None
    job_ids = _matching_in_progress_job_ids(payload, _current_python_job_name())
    if len(job_ids) != 1:
        return None
    return str(job_ids[0])


def _fetch_workflow_jobs(token: str, repository: str, run_id: str) -> dict | None:
    url = f"https://api.github.com/repos/{repository}/actions/runs/{run_id}/jobs?per_page=100"
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read())
    except (OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def _current_python_job_name() -> str:
    version = ".".join(map(str, sys.version_info[:2]))
    return f"Canonical history / Python {version}"


def _matching_in_progress_job_ids(payload: dict, job_name: str) -> list[int | str]:
    jobs = payload.get("jobs")
    if not isinstance(jobs, list):
        return []
    return [
        job["id"]
        for job in jobs
        if isinstance(job, dict)
        and job.get("name") == job_name
        and job.get("status") == "in_progress"
        and isinstance(job.get("id"), (int, str))
    ]


def _parse_junit_cases(root: ET.Element) -> _ParsedJUnitCases:
    cases: dict[str, str] = {}
    duplicate = False
    testcase_count = 0
    failures = errors = skips = 0
    for case in root.iter("testcase"):
        testcase_count += 1
        node_id = _junit_node_id(case)
        if node_id in cases:
            duplicate = True
        case_failures = len(case.findall("failure"))
        case_errors = len(case.findall("error"))
        case_skips = len(case.findall("skipped"))
        failures += case_failures
        errors += case_errors
        skips += case_skips
        cases[node_id] = _junit_case_status(case_errors, case_failures, case_skips)
    return _ParsedJUnitCases(cases, failures, errors, skips, duplicate, testcase_count)


def _junit_node_id(case: ET.Element) -> str:
    classname = case.get("classname", "")
    name = case.get("name", "")
    return classname.replace(".", "/") + ".py::" + name


def _junit_case_status(errors: int, failures: int, skips: int) -> str:
    if errors:
        return "ERROR"
    if failures:
        return "FAIL"
    if skips:
        return "SKIP"
    return "PASS"


def _declared_junit_summaries(root: ET.Element) -> dict[str, int | None]:
    suites = list(root.iter("testsuite"))
    summaries: dict[str, int | None] = {}
    for field in ("tests", "failures", "errors", "skipped"):
        try:
            summaries[field] = sum(int(suite.attrib[field]) for suite in suites)
        except (KeyError, ValueError):
            summaries[field] = None
    return summaries


def _junit_summary_is_consistent(
    parsed: _ParsedJUnitCases,
    declared: dict[str, int | None],
) -> bool:
    return (
        declared["tests"] == parsed.testcase_count == len(parsed.results) == EXPECTED_NODE_COUNT
        and declared["failures"] == parsed.failures
        and declared["errors"] == parsed.errors
        and declared["skipped"] == parsed.skips
        and not parsed.duplicate_cases
    )


def _parse_junit(path: Path) -> tuple[bool, dict[str, str], int, int, int, bool]:
    if not path.is_file():
        return False, {}, 0, 0, 0, False
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return False, {}, 0, 0, 0, False
    parsed = _parse_junit_cases(root)
    declared = _declared_junit_summaries(root)
    # Pytest emits one testsuite root; reject malformed/missing summary metadata and duplicates.
    summary_consistent = _junit_summary_is_consistent(parsed, declared)
    return True, parsed.results, parsed.failures, parsed.errors, parsed.skips, summary_consistent


def _metadata(root: Path, python_version: str) -> dict:
    checkout = _git(root, "rev-parse", "HEAD")
    dependencies = _dependency_inventory()
    dependency_bytes = (json.dumps(dependencies, separators=(",", ":")) + "\n").encode("utf-8")
    pull_request_identity = pull_request_event_identity() or {}
    return {
        "repository": os.environ.get("GITHUB_REPOSITORY", "Centaurioun/video-intelligence-pipeline"),
        "canonical_base_sha": "bee314b92981b9ae7ea38d83fe2dbae120c474e4",
        "checkout_sha": checkout,
        "candidate_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_HEAD_SHA") or checkout,
        "checkout_tree_sha": _git(root, "rev-parse", "HEAD^{tree}"),
        "pr_base_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_BASE_SHA"),
        "pr_head_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_HEAD_SHA"),
        "pr_merge_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA"),
        "pr_number": pull_request_identity.get("pr_number"),
        "pr_base_repository": pull_request_identity.get("pr_base_repository"),
        "pr_base_ref": pull_request_identity.get("pr_base_ref"),
        "pr_head_repository": pull_request_identity.get("pr_head_repository"),
        "pr_head_ref": pull_request_identity.get("pr_head_ref"),
        "workflow_path": WORKFLOW_PATH,
        "workflow_sha": _git(root, "rev-parse", f"{checkout}:{WORKFLOW_PATH}") if checkout else None,
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "job_id": _github_job_id(),
        "event_name": os.environ.get("GITHUB_EVENT_NAME", "local"),
        "python_version": python_version,
        "pytest_version": None,
        "lockfile_sha256": _sha256(root / "requirements/gate0.lock"),
        "installed_dependencies": dependencies,
        "installed_dependencies_sha256": hashlib.sha256(dependency_bytes).hexdigest(),
        "manifest_sha256": _sha256(root / "docs/testing/POST_MEGA17_CANONICAL_HISTORY_TEST_MANIFEST.json"),
        "oracle_sha256": _sha256(root / "tests/contracts/canonical_history_expected_nodeids.json"),
    }


def _new_receipt(metadata: dict) -> dict:
    return {
        **metadata,
        "expected_nodeids": [], "collected_nodeids": [], "node_results": {},
        "failures": 0, "errors": 0, "skips": 0, "deselected": 0,
        "executed_count": 0, "pytest_exit_code": None,
        "runner_started": False, "collection_error": False,
        "junit_present": False, "junit_consistent": False,
        "blockers": [], "disposition": "BLOCKED",
    }


def _write_blocked_before_tests(
    receipt: dict,
    node_ids: list[str],
    blocker: str,
    outputs: _ReceiptPaths,
) -> int:
    receipt["expected_nodeids"] = node_ids
    receipt["blockers"] = [blocker]
    _write_empty_junit(outputs.junit, blocker)
    outputs.receipt.parent.mkdir(parents=True, exist_ok=True)
    outputs.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return 2


def _pytest_version(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "pytest", "--version"],
        cwd=root,
        text=True,
        capture_output=True,
    )


def _run_selected_nodes(execution: _SelectedTests) -> None:
    with tempfile.TemporaryDirectory(prefix="canonical-history-") as temp_dir:
        temp_junit = Path(temp_dir) / "canonical-history-junit.xml"
        args = [
            sys.executable, "-m", "pytest", "-q", "--import-mode=importlib",
            f"--junitxml={temp_junit}", "-p", "canonical_history_pytest_plugin", *execution.node_ids,
        ]
        execution.receipt["runner_started"] = True
        result = subprocess.run(args, cwd=execution.root, env=execution.env, check=False)
        execution.receipt["pytest_exit_code"] = result.returncode
        _copy_or_explain_junit(temp_junit, execution.junit_path)
        _merge_execution_results(execution.execution_json, execution.receipt)


def _copy_or_explain_junit(temp_junit: Path, junit_path: Path) -> None:
    if temp_junit.is_file():
        junit_path.parent.mkdir(parents=True, exist_ok=True)
        junit_path.write_bytes(temp_junit.read_bytes())
        return
    _write_empty_junit(junit_path, "pytest did not emit its JUnit report")


def _merge_execution_results(execution_json: Path, receipt: dict) -> None:
    if execution_json.is_file():
        execution = json.loads(execution_json.read_text(encoding="utf-8"))
        receipt.update(execution)


def _record_junit_validation(junit_path: Path, receipt: dict) -> None:
    present, junit_results, failures, errors, skips, summary_consistent = _parse_junit(junit_path)
    receipt["junit_present"] = present
    receipt["failures"] = failures
    receipt["errors"] = errors
    receipt["skips"] = skips
    receipt["executed_count"] = len(receipt.get("node_results", {}))
    receipt["junit_consistent"] = (
        present
        and summary_consistent
        and junit_results == receipt.get("node_results", {})
    )


def _finish_receipt(receipt: dict, expected_python: str, receipt_path: Path) -> int:
    validation = validate_execution_receipt(receipt, expected_python=expected_python)
    receipt["blockers"] = list(validation.blockers)
    receipt["disposition"] = validation.disposition
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return 0 if validation.disposition == "PASS" else 1


def execute(root: Path, manifest: Path, junit_path: Path, receipt_path: Path) -> int:
    python_version = ".".join(map(str, sys.version_info[:3]))
    metadata = _metadata(root, python_version)
    receipt = _new_receipt(metadata)
    outputs = _ReceiptPaths(junit_path, receipt_path)
    try:
        node_ids = validate_manifest(manifest, root)
    except ManifestValidationError as exc:
        return _write_blocked_before_tests(
            receipt,
            pinned_node_ids(),
            f"manifest/dependency preflight failed: {exc}",
            outputs,
        )
    receipt["expected_nodeids"] = node_ids

    if os.environ.get("CANONICAL_HISTORY_INSTALL_OUTCOME") not in (None, "success"):
        return _write_blocked_before_tests(
            receipt,
            node_ids,
            "test dependency installation did not succeed; pytest was not invoked",
            outputs,
        )

    version = _pytest_version(root)
    receipt["pytest_version"] = version.stdout.strip() if version.returncode == 0 else None
    if version.returncode != 0:
        return _write_blocked_before_tests(
            receipt, node_ids, "pytest unavailable; pytest was not invoked", outputs
        )
    execution_json = receipt_path.with_name("canonical-history-execution.json")
    env = os.environ.copy()
    env["CANONICAL_HISTORY_EXECUTION_JSON"] = str(execution_json)
    env["PYTHONPATH"] = os.pathsep.join(["src", "experiments", "scripts", env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    execution = _SelectedTests(root, node_ids, execution_json, junit_path, env, receipt)
    _run_selected_nodes(execution)
    _record_junit_validation(junit_path, receipt)
    return _finish_receipt(
        receipt,
        expected_python=f"{sys.version_info.major}.{sys.version_info.minor}",
        receipt_path=receipt_path,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    return execute(args.repo_root.resolve(), args.manifest, args.junit, args.receipt)


if __name__ == "__main__":
    raise SystemExit(main())
