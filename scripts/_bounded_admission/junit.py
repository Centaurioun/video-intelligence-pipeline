"""Expected-node and JUnit population handling for bounded admission."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

from .contract import EXPECTED_NODE_IDS_SHA256, NODE_BASELINE_PATH, LOCK_PATH, SOURCE_PATHS, TEST_PATH, WORKFLOW, ReceiptValidationError


def _canonical_nodes(node_ids: list[str]) -> bytes:
    return (json.dumps(sorted(node_ids), ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def load_expected_nodes(repo_root: Path) -> list[str]:
    path = repo_root / NODE_BASELINE_PATH
    try:
        node_ids = _decode_expected_nodes(path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReceiptValidationError("expected node baseline is missing or invalid") from exc
    _validate_expected_node_population(node_ids)
    _validate_expected_node_digest(node_ids)
    return node_ids


def _decode_expected_nodes(path: Path) -> Any:
    return json.loads(path.read_bytes())


def _validate_expected_node_population(node_ids: Any) -> None:
    if not isinstance(node_ids, list) or not node_ids:
        raise ReceiptValidationError("expected node baseline must be a nonempty string list")
    _validate_string_nodes(node_ids)
    _validate_sorted_nodes(node_ids)
    _validate_unique_nodes(node_ids)


def _validate_string_nodes(node_ids: list[Any]) -> None:
    if any(not isinstance(item, str) for item in node_ids):
        raise ReceiptValidationError("expected node baseline must be a nonempty string list")


def _validate_sorted_nodes(node_ids: list[str]) -> None:
    if node_ids != sorted(node_ids):
        raise ReceiptValidationError("expected node baseline must be sorted and unique")


def _validate_unique_nodes(node_ids: list[str]) -> None:
    if len(node_ids) != len(set(node_ids)):
        raise ReceiptValidationError("expected node baseline must be sorted and unique")


def _validate_expected_node_digest(node_ids: list[str]) -> None:
    if hashlib.sha256(_canonical_nodes(node_ids)).hexdigest() != EXPECTED_NODE_IDS_SHA256:
        raise ReceiptValidationError("expected node baseline digest mismatch")


def required_file_blockers(repo_root: Path) -> list[str]:
    required = (*SOURCE_PATHS, TEST_PATH, NODE_BASELINE_PATH, WORKFLOW, LOCK_PATH)
    return [f"MISSING_REQUIRED_FILE:{path}" for path in required if not (repo_root / path).is_file()]


def validate_artifact_files(receipt_path: Path, junit_path: Path) -> None:
    missing = [path.name for path in (receipt_path, junit_path) if not path.is_file() or path.stat().st_size == 0]
    if missing:
        raise ReceiptValidationError(f"missing or empty required artifact(s): {', '.join(missing)}")


def _xml_int(value: str, field: str) -> int:
    if re.fullmatch(r"[0-9]+", value) is None:
        raise ReceiptValidationError(f"{field} must be a nonnegative integer")
    return int(value)


def _case_identity(case: ET.Element) -> str:
    values = [prop.get("value", "") for prop in case.findall("./properties/property") if prop.get("name") == "nodeid"]
    if len(values) == 1 and values[0]:
        return values[0]
    if not values and case.get("classname") and case.get("name"):
        return f"{case.get('classname', '').replace('.', '/')}.py::{case.get('name')}"
    raise ReceiptValidationError("JUnit testcase has no unambiguous node identity")


def _case_outcome(case: ET.Element) -> tuple[int, int, int]:
    failed = case.find("failure") is not None
    errored = case.find("error") is not None
    skipped = case.find("skipped") is not None
    if sum((failed, errored, skipped)) > 1:
        raise ReceiptValidationError("JUnit testcase has contradictory outcomes")
    return int(failed), int(errored), int(skipped)


def _validate_suite_counts(suite: ET.Element) -> None:
    cases = list(suite.iter("testcase"))
    expected = {
        "tests": len(cases),
        "failures": sum(case.find("failure") is not None for case in cases),
        "errors": sum(case.find("error") is not None for case in cases),
        "skipped": sum(case.find("skipped") is not None for case in cases),
    }
    for field, count in expected.items():
        if field not in suite.attrib:
            raise ReceiptValidationError(f"JUnit suite is missing declared {field} count")
        if _xml_int(suite.attrib[field], f"JUnit {field}") != count:
            raise ReceiptValidationError(f"JUnit declared {field} count contradicts testcase population")


def _suite_elements(root: ET.Element) -> list[ET.Element]:
    if root.tag == "testsuite":
        return [root]
    suites = list(root.findall(".//testsuite"))
    if not suites:
        raise ReceiptValidationError("JUnit testsuites root has no suite")
    if root.attrib:
        suites.insert(0, root)
    return suites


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
        node_ids.append(_case_identity(case))
        case_failed, case_errors, case_skipped = _case_outcome(case)
        failed += case_failed
        errors += case_errors
        skipped += case_skipped
    for suite in _suite_elements(root):
        _validate_suite_counts(suite)
    return sorted(node_ids), {
        "executed": len(cases), "passed": len(cases) - failed - errors - skipped,
        "failed": failed, "errors": errors, "skipped": skipped,
    }


def _parse_collect_output(output: str) -> list[str]:
    # Keep plugin-injected and otherwise unexpected nodes so exact-set validation rejects additions.
    return sorted(line.strip() for line in output.splitlines() if "::" in line)


def _empty_junit() -> bytes:
    return b'<testsuites tests="0" failures="0" errors="0" skipped="0"><testsuite tests="0" failures="0" errors="0" skipped="0"/></testsuites>'


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
