import copy
import json
from pathlib import Path

import pytest

from scripts.vip_controller.code_health_portfolio import (
    apply_backlog_proposal,
    classify_scope,
    priority_band,
    validate_snapshot,
)


def snapshot(kind="FULL_REPOSITORY_TARGET_SELECTION", analysis_id="a1", sha="a" * 40):
    timestamp = "2026-11-16T04:19:39Z" if kind.startswith("FULL") else "NOT_OBSERVED"
    limitation = [] if timestamp != "NOT_OBSERVED" else ["timestamp unavailable"]
    return {
        "schema_version": "vip-code-health-snapshot.v1",
        "repo": "Centaurioun/video-intelligence-pipeline",
        "analysis_id": analysis_id,
        "scan_kind": kind,
        "scanned_branch": "main" if kind.startswith("FULL") else "feature",
        "scanned_commit": sha,
        "scan_timestamp_utc": timestamp,
        "comparison_scope": "TEST_SCOPE",
        "source_url": "https://codescene.io/example",
        "limitations": limitation,
        "files": [{"repo_path": "src/example.py", "code_health_display": 5.0}],
    }


def test_validate_snapshot_rejects_invalid_identity_path_and_score():
    valid = snapshot()
    assert validate_snapshot(valid) == valid
    for mutate in (
        lambda value: value.pop("scanned_commit"),
        lambda value: value["files"][0].update(repo_path="../secret"),
        lambda value: value["files"][0].update(code_health_display=10.01),
        lambda value: value["files"].append(copy.deepcopy(value["files"][0])),
        lambda value: value.update(scan_timestamp_utc="NOT_OBSERVED"),
    ):
        bad = copy.deepcopy(valid)
        mutate(bad)
        with pytest.raises(ValueError):
            validate_snapshot(bad)


def test_full_scan_and_pr_delta_are_not_comparable():
    result = classify_scope(snapshot(), snapshot("PULL_REQUEST_DELTA", "b2", "b" * 40))
    assert result == {"comparable": False, "reason": "different_scan_kind"}


def test_snapshot_without_declared_scope_cannot_support_comparison():
    left = snapshot()
    right = snapshot(analysis_id="b2", sha="b" * 40)
    right.pop("comparison_scope")
    with pytest.raises(ValueError, match="comparison scope"):
        classify_scope(left, right)


def test_backlog_proposal_requires_current_base_and_single_writer():
    previous = {"findings": [{"finding_id": "old", "status": "NEEDS_TRIAGE"}]}
    proposal = {"findings": [{"finding_id": "new", "health_score": 5.0}]}
    with pytest.raises(ValueError, match="stale"):
        apply_backlog_proposal(previous, proposal, "expected", "actual", "CODE_QUALITY_SINGLE_WRITER")
    with pytest.raises(ValueError, match="writer"):
        apply_backlog_proposal(previous, proposal, "same", "same", "scanner")
    updated = apply_backlog_proposal(previous, proposal, "same", "same", "CODE_QUALITY_SINGLE_WRITER")
    assert [item["finding_id"] for item in updated["findings"]] == ["new", "old"]
    assert previous["findings"][0]["status"] == "NEEDS_TRIAGE"


def test_score_band_never_authorizes_work_or_fabricates_p0():
    assert priority_band(2.51) == "URGENT_ASSESSMENT_CANDIDATE"
    assert priority_band(9.0) == "HEALTHY_MONITOR"
    with pytest.raises(ValueError):
        priority_band(0)


def test_preserved_evidence_has_six_historical_and_four_delta_scores():
    root = Path(__file__).parents[2] / "docs/quality/code-health"
    historical = json.loads((root / "snapshots/8440649-96e14fd6.json").read_text())
    delta = json.loads((root / "snapshots/pr295-ce78d713.json").read_text())
    assert len(validate_snapshot(historical)["files"]) == 6
    assert len(validate_snapshot(delta)["files"]) == 4
    assert classify_scope(historical, delta)["comparable"] is False
    assert [item["code_health_display"] for item in historical["files"]] == [1.28, 2.51, 3.45, 3.52, 3.56, 6.94]
    assert [item["code_health_display"] for item in delta["files"]] == [5.77, 7.68, 8.19, 9.69]


def test_replayed_finding_cannot_change_priority_silently():
    old = {"findings": [{"finding_id": "one", "health_score": 4.5}]}
    proposal = {"findings": [{"finding_id": "one", "health_score": 2.0}]}
    with pytest.raises(ValueError, match="conflicting replay"):
        apply_backlog_proposal(old, proposal, "same", "same", "CODE_QUALITY_SINGLE_WRITER")
