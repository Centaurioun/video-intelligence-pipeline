"""Validation and guarded triage helpers for the Git-backed Code Health portfolio."""

import copy
import json
import math
import re
from datetime import datetime


_SHA = re.compile(r"^[0-9a-f]{40}$")
_SCOPES = {"FULL_REPOSITORY_TARGET_SELECTION", "PULL_REQUEST_DELTA"}
_QUALITY_DISPOSITIONS = {
    "DISCOVERY_READY", "REFRACTOR_CANDIDATE", "WRITE_READY",
    "BLOCKED_OWNERSHIP", "PARKED", "ACCEPTED",
}


def validate_snapshot(snapshot: dict) -> dict:
    if not isinstance(snapshot, dict) or snapshot.get("schema_version") != "vip-code-health-snapshot.v1":
        raise ValueError("unsupported snapshot schema")
    _validate_analysis_identity(snapshot)
    _validate_scan_context(snapshot)
    _validate_scanned_revision(snapshot)
    _validate_scan_timestamp(snapshot)
    _validate_files(snapshot.get("files"))
    return snapshot


def _validate_analysis_identity(snapshot: dict) -> None:
    if (not isinstance(snapshot.get("repo"), str) or not snapshot["repo"]
            or not isinstance(snapshot.get("analysis_id"), str) or not snapshot["analysis_id"]
            or snapshot.get("scan_kind") not in _SCOPES):
        raise ValueError("missing analysis identity or invalid scan kind")


def _validate_scan_context(snapshot: dict) -> None:
    for field in ("scanned_branch", "source_url", "provenance"):
        if not isinstance(snapshot.get(field), str) or not snapshot[field]:
            raise ValueError(f"missing {field}")
    if not snapshot["source_url"].startswith(("https://", "http://")):
        raise ValueError("invalid source URL")
    if not isinstance(snapshot.get("comparison_scope"), str) or not snapshot["comparison_scope"]:
        raise ValueError("missing comparison scope")
    for field in ("codescene_project_id", "codescene_configuration_id", "baseline_id"):
        if field in snapshot and (not isinstance(snapshot[field], str) or not snapshot[field]):
            raise ValueError(f"invalid {field}")


def _validate_scanned_revision(snapshot: dict) -> None:
    if not _SHA.fullmatch(snapshot.get("scanned_commit", "")):
        raise ValueError("invalid scanned commit SHA")


def _validate_scan_timestamp(snapshot: dict) -> None:
    timestamp = snapshot.get("scan_timestamp_utc", snapshot.get("scanned_at_utc"))
    if timestamp == "NOT_OBSERVED":
        if not snapshot.get("limitations"):
            raise ValueError("unobserved timestamp requires a limitation")
        return
    try:
        parsed_timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError("invalid scan timestamp") from None
    if parsed_timestamp.tzinfo is None or parsed_timestamp.utcoffset().total_seconds() != 0:
        raise ValueError("scan timestamp must be timezone-aware UTC")


def _validate_files(files: list) -> None:
    if not isinstance(files, list) or not files:
        raise ValueError("snapshot must contain files")
    paths = []
    for record in files:
        paths.append(_validate_file(record))
    if len(paths) != len(set(paths)):
        raise ValueError("duplicate file path")


def _validate_file(record: dict) -> str:
    path = record.get("repo_path") if isinstance(record, dict) else None
    if (not isinstance(path, str) or not path or path.startswith("/") or "\\" in path
            or any(part in {"", ".", ".."} for part in path.split("/"))):
        raise ValueError("invalid repository path")
    score = record.get("code_health_display")
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(score) or not 1 <= score <= 10:
        raise ValueError("Code Health score must be between 1 and 10")
    if record.get("code_health_scale") != "1.0-10.0":
        raise ValueError("missing or invalid Code Health scale")
    if not isinstance(record.get("score_source"), str) or not record["score_source"]:
        raise ValueError("missing per-file score source")
    return path


def validate_snapshot_set(snapshots: list[dict]) -> list[dict]:
    """Validate and deterministically deduplicate scan records by analysis ID."""
    if not isinstance(snapshots, list):
        raise ValueError("snapshots must be a list")
    by_analysis = {}
    for snapshot in snapshots:
        validate_snapshot(snapshot)
        identity = snapshot["analysis_id"]
        serialized = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
        previous = by_analysis.get(identity)
        if previous is not None and previous[0] != serialized:
            raise ValueError(f"conflicting analysis identity: {identity}")
        by_analysis.setdefault(identity, (serialized, snapshot))
    return [by_analysis[key][1] for key in sorted(by_analysis)]


def classify_scope(left: dict, right: dict) -> dict:
    validate_snapshot(left)
    validate_snapshot(right)
    if left["scan_kind"] != right["scan_kind"]:
        return {"comparable": False, "reason": "different_scan_kind"}
    if left["repo"] != right["repo"]:
        return {"comparable": False, "reason": "different_repository"}
    if left["scanned_commit"] != right["scanned_commit"] or left["scanned_branch"] != right["scanned_branch"]:
        return {"comparable": False, "reason": "different_scanned_revision"}
    if left.get("comparison_scope") != right.get("comparison_scope"):
        return {"comparable": False, "reason": "different_comparison_scope"}
    if {item["repo_path"] for item in left["files"]} != {item["repo_path"] for item in right["files"]}:
        return {"comparable": False, "reason": "different_file_coverage"}
    context_fields = ("codescene_project_id", "codescene_configuration_id", "baseline_id")
    if any(not left.get(field) or not right.get(field) for field in context_fields):
        return {"comparable": False, "reason": "comparison_context_not_observed"}
    if any(left[field] != right[field] for field in context_fields):
        return {"comparable": False, "reason": "different_comparison_context"}
    return {"comparable": True, "reason": "matching_scan_kind_revision_scope_and_coverage"}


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
    """Pure proposal merge with caller assertions; this is not a lock or CAS."""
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


def admit_quality_task(state: dict, task_id: str, event_id: str) -> dict:
    """Route a WRITE_READY quality task through the shared H0 scheduler transition."""
    task = state.get("tasks", {}).get(task_id)
    if task is None or task.get("lane") != "CODE_QUALITY":
        raise ValueError("task is not owned by the Code Quality lane")
    if task.get("quality_disposition") not in _QUALITY_DISPOSITIONS:
        raise ValueError("quality task has an invalid disposition")
    if task["quality_disposition"] != "WRITE_READY":
        raise ValueError("quality task is not WRITE_READY")
    from .scheduling_state import apply_event

    return apply_event(state, {"event_id": event_id, "task_id": task_id, "to": "ADMITTED"})
