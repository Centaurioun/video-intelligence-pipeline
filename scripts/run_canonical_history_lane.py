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
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_canonical_history_manifest import (
    EXPECTED_NODE_COUNT,
    ManifestValidationError,
    validate_execution_receipt,
    validate_manifest,
    pinned_node_ids,
)


WORKFLOW_PATH = ".github/workflows/canonical-history-regressions.yml"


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
    if not token or not repository or not run_id:
        return None
    url = f"https://api.github.com/repos/{repository}/actions/runs/{run_id}/jobs?per_page=100"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read())
    except (OSError, ValueError):
        return None
    version = ".".join(map(str, sys.version_info[:2]))
    wanted_name = f"Canonical history / Python {version}"
    active = [job["id"] for job in payload.get("jobs", []) if job.get("name") == wanted_name and job.get("status") == "in_progress"]
    return str(active[0]) if len(active) == 1 else None


def _parse_junit(path: Path) -> tuple[bool, dict[str, str], int, int, int, bool]:
    if not path.is_file():
        return False, {}, 0, 0, 0, False
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return False, {}, 0, 0, 0, False
    cases: dict[str, str] = {}
    duplicate = False
    failures = errors = skips = 0
    for case in root.iter("testcase"):
        classname, name = case.get("classname", ""), case.get("name", "")
        node_id = classname.replace(".", "/") + ".py::" + name
        if node_id in cases:
            duplicate = True
        case_failures = list(case.findall("failure"))
        case_errors = list(case.findall("error"))
        case_skips = list(case.findall("skipped"))
        failures += len(case_failures)
        errors += len(case_errors)
        skips += len(case_skips)
        status = "ERROR" if case_errors else "FAIL" if case_failures else "SKIP" if case_skips else "PASS"
        cases[node_id] = status
    suites = list(root.iter("testsuite"))
    declared: dict[str, int | None] = {}
    for field in ("tests", "failures", "errors", "skipped"):
        try:
            declared[field] = sum(int(suite.attrib[field]) for suite in suites)
        except (KeyError, ValueError):
            declared[field] = None
    # Pytest emits one testsuite root; reject malformed/missing summary metadata and duplicates.
    summary_consistent = (
        declared["tests"] == len(list(root.iter("testcase"))) == EXPECTED_NODE_COUNT
        and declared["failures"] == failures
        and declared["errors"] == errors
        and declared["skipped"] == skips
        and not duplicate
    )
    return True, cases, failures, errors, skips, summary_consistent


def _metadata(root: Path, python_version: str) -> dict:
    checkout = _git(root, "rev-parse", "HEAD")
    dependencies = _dependency_inventory()
    dependency_bytes = (json.dumps(dependencies, separators=(",", ":")) + "\n").encode("utf-8")
    return {
        "repository": os.environ.get("GITHUB_REPOSITORY", "Centaurioun/video-intelligence-pipeline"),
        "canonical_base_sha": "bee314b92981b9ae7ea38d83fe2dbae120c474e4",
        "checkout_sha": checkout,
        "candidate_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_HEAD_SHA") or checkout,
        "checkout_tree_sha": _git(root, "rev-parse", "HEAD^{tree}"),
        "pr_base_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_BASE_SHA"),
        "pr_head_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_HEAD_SHA"),
        "pr_merge_sha": os.environ.get("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA"),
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


def execute(root: Path, manifest: Path, junit_path: Path, receipt_path: Path) -> int:
    python_version = ".".join(map(str, sys.version_info[:3]))
    metadata = _metadata(root, python_version)
    receipt = {
        **metadata,
        "expected_nodeids": [], "collected_nodeids": [], "node_results": {},
        "failures": 0, "errors": 0, "skips": 0, "deselected": 0,
        "executed_count": 0, "pytest_exit_code": None,
        "runner_started": False, "collection_error": False,
        "junit_present": False, "junit_consistent": False,
        "blockers": [], "disposition": "BLOCKED",
    }
    try:
        node_ids = validate_manifest(manifest, root)
        receipt["expected_nodeids"] = node_ids
    except ManifestValidationError as exc:
        receipt["expected_nodeids"] = pinned_node_ids()
        receipt["blockers"] = [f"manifest/dependency preflight failed: {exc}"]
        _write_empty_junit(junit_path, receipt["blockers"][0])
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return 2

    if os.environ.get("CANONICAL_HISTORY_INSTALL_OUTCOME") not in (None, "success"):
        receipt["expected_nodeids"] = node_ids
        receipt["blockers"] = ["test dependency installation did not succeed; pytest was not invoked"]
        _write_empty_junit(junit_path, receipt["blockers"][0])
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return 2

    version = subprocess.run([sys.executable, "-m", "pytest", "--version"], cwd=root, text=True, capture_output=True)
    receipt["pytest_version"] = version.stdout.strip() if version.returncode == 0 else None
    if version.returncode != 0:
        receipt["expected_nodeids"] = node_ids
        receipt["blockers"] = ["pytest unavailable; pytest was not invoked"]
        _write_empty_junit(junit_path, receipt["blockers"][0])
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return 2
    execution_json = receipt_path.with_name("canonical-history-execution.json")
    env = os.environ.copy()
    env["CANONICAL_HISTORY_EXECUTION_JSON"] = str(execution_json)
    env["PYTHONPATH"] = os.pathsep.join(["src", "experiments", "scripts", env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    with tempfile.TemporaryDirectory(prefix="canonical-history-") as temp_dir:
        temp_junit = Path(temp_dir) / "canonical-history-junit.xml"
        args = [sys.executable, "-m", "pytest", "-q", "--import-mode=importlib", f"--junitxml={temp_junit}", "-p", "canonical_history_pytest_plugin", *node_ids]
        receipt["runner_started"] = True
        result = subprocess.run(args, cwd=root, env=env, check=False)
        receipt["pytest_exit_code"] = result.returncode
        if temp_junit.is_file():
            junit_path.parent.mkdir(parents=True, exist_ok=True)
            junit_path.write_bytes(temp_junit.read_bytes())
        else:
            _write_empty_junit(junit_path, "pytest did not emit its JUnit report")
        if execution_json.is_file():
            execution = json.loads(execution_json.read_text(encoding="utf-8"))
            receipt.update(execution)
        junit_ok, junit_results, failures, errors, skips, junit_summary_consistent = _parse_junit(junit_path)
        receipt["junit_present"] = junit_ok
        receipt["failures"], receipt["errors"], receipt["skips"] = failures, errors, skips
        receipt["executed_count"] = len(receipt.get("node_results", {}))
        receipt["junit_consistent"] = junit_ok and junit_summary_consistent and junit_results == receipt.get("node_results", {})

    validation = validate_execution_receipt(receipt, expected_python=f"{sys.version_info.major}.{sys.version_info.minor}")
    receipt["blockers"] = list(validation.blockers)
    receipt["disposition"] = validation.disposition
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if validation.disposition == "PASS" else 1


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
