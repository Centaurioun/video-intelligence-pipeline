"""Validation and guarded triage helpers for the Git-backed Code Health portfolio."""

import copy
import re
from datetime import datetime


_SHA = re.compile(r"^[0-9a-f]{40}$")
_SCOPES = {"FULL_REPOSITORY_TARGET_SELECTION", "PULL_REQUEST_DELTA"}


def validate_snapshot(snapshot: dict) -> dict:
    if not isinstance(snapshot, dict) or snapshot.get("schema_version") != "vip-code-health-snapshot.v1":
        raise ValueError("unsupported snapshot schema")
    if not snapshot.get("repo") or not snapshot.get("analysis_id") or snapshot.get("scan_kind") not in _SCOPES:
        raise ValueError("missing analysis identity or invalid scan kind")
    if not isinstance(snapshot.get("comparison_scope"), str) or not snapshot["comparison_scope"]:
        raise ValueError("missing comparison scope")
    if not _SHA.fullmatch(snapshot.get("scanned_commit", "")):
        raise ValueError("invalid scanned commit SHA")
    timestamp = snapshot.get("scan_timestamp_utc", snapshot.get("scanned_at_utc"))
    if timestamp == "NOT_OBSERVED":
        if not snapshot.get("limitations"):
            raise ValueError("unobserved timestamp requires a limitation")
    else:
        try:
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except (AttributeError, ValueError):
            raise ValueError("invalid scan timestamp") from None
    files = snapshot.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("snapshot must contain files")
    paths = []
    for file in files:
        path = file.get("repo_path") if isinstance(file, dict) else None
        if not isinstance(path, str) or path.startswith("/") or ".." in path.split("/"):
            raise ValueError("invalid repository path")
        paths.append(path)
        score = file.get("code_health_display")
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not 1 <= score <= 10:
            raise ValueError("Code Health score must be between 1 and 10")
    if len(paths) != len(set(paths)):
        raise ValueError("duplicate file path")
    return snapshot


def classify_scope(left: dict, right: dict) -> dict:
    validate_snapshot(left)
    validate_snapshot(right)
    if left["scan_kind"] != right["scan_kind"]:
        return {"comparable": False, "reason": "different_scan_kind"}
    if left["repo"] != right["repo"]:
        return {"comparable": False, "reason": "different_repository"}
    if left.get("comparison_scope") != right.get("comparison_scope"):
        return {"comparable": False, "reason": "different_comparison_scope"}
    if {item["repo_path"] for item in left["files"]} != {item["repo_path"] for item in right["files"]}:
        return {"comparable": False, "reason": "different_file_coverage"}
    return {"comparable": True, "reason": "matching_scan_kind_scope_and_coverage"}


def priority_band(score: float) -> str:
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not 1 <= score <= 10:
        raise ValueError("Code Health score must be between 1 and 10")
    if score < 4:
        return "URGENT_ASSESSMENT_CANDIDATE"
    if score < 6:
        return "HIGH_CANDIDATE"
    if score < 8:
        return "MEDIUM_CANDIDATE"
    if score < 9:
        return "LOW_MONITOR"
    return "HEALTHY_MONITOR"


def apply_backlog_proposal(previous: dict, proposal: dict, expected_base_sha: str,
                           actual_base_sha: str, writer: str) -> dict:
    if expected_base_sha != actual_base_sha:
        raise ValueError("stale backlog base SHA")
    if writer != "CODE_QUALITY_SINGLE_WRITER":
        raise ValueError("writer is not the quality portfolio owner")
    old = {item["finding_id"]: copy.deepcopy(item) for item in previous.get("findings", [])}
    for finding in proposal.get("findings", []):
        identifier = finding["finding_id"]
        if identifier in old and old[identifier] != finding:
            raise ValueError(f"conflicting replay for finding {identifier}")
        old.setdefault(identifier, copy.deepcopy(finding))
    return {**previous, **proposal, "findings": [old[key] for key in sorted(old)]}
