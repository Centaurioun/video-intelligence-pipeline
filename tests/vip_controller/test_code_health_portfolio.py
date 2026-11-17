import copy
import json
from pathlib import Path

import pytest

from scripts.vip_controller.code_health_portfolio import (
    apply_backlog_proposal,
    classify_scope,
    priority_band,
    validate_snapshot_set,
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
        "provenance": "TEST_FIXTURE",
        "limitations": limitation,
        "files": [{"repo_path": "src/example.py", "code_health_display": 5.0,
                   "code_health_scale": "1.0-10.0", "score_source": "TEST_FIXTURE"}],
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


def test_snapshot_requires_provenance_and_per_file_score_metadata():
    for mutate in (
        lambda value: value.pop("source_url"),
        lambda value: value.pop("scanned_branch"),
        lambda value: value.pop("provenance"),
        lambda value: value["files"][0].pop("code_health_scale"),
        lambda value: value["files"][0].pop("score_source"),
        lambda value: value.update(scan_timestamp_utc="2026-11-16T04:19:39"),
        lambda value: value.update(analysis_id=17),
    ):
        bad = copy.deepcopy(snapshot())
        mutate(bad)
        with pytest.raises(ValueError):
            validate_snapshot(bad)


def test_duplicate_analysis_identity_with_conflicting_evidence_fails_closed():
    left = snapshot()
    right = copy.deepcopy(left)
    right["files"][0]["code_health_display"] = 4.0
    with pytest.raises(ValueError, match="conflicting analysis identity"):
        validate_snapshot_set([left, right])


def test_snapshot_set_is_sorted_and_deduplicates_identical_replays():
    first = snapshot(analysis_id="z")
    second = snapshot(analysis_id="a", sha="b" * 40)
    assert [item["analysis_id"] for item in validate_snapshot_set([first, second, first])] == ["a", "z"]


def test_distinct_revisions_are_not_comparable_as_a_trend():
    left = snapshot("FULL_REPOSITORY_TARGET_SELECTION", "one", "a" * 40)
    right = snapshot("FULL_REPOSITORY_TARGET_SELECTION", "two", "b" * 40)
    assert classify_scope(left, right) == {
        "comparable": False,
        "reason": "different_scanned_revision",
    }


def test_same_revision_without_codescene_configuration_and_baseline_is_not_comparable():
    left = snapshot("FULL_REPOSITORY_TARGET_SELECTION", "one", "a" * 40)
    right = snapshot("FULL_REPOSITORY_TARGET_SELECTION", "two", "a" * 40)
    assert classify_scope(left, right) == {
        "comparable": False,
        "reason": "comparison_context_not_observed",
    }


def test_score_comparison_requires_matching_codescene_context():
    left = snapshot("FULL_REPOSITORY_TARGET_SELECTION", "one", "a" * 40)
    right = snapshot("FULL_REPOSITORY_TARGET_SELECTION", "two", "a" * 40)
    context = {
        "codescene_project_id": "project-1",
        "codescene_configuration_id": "configuration-1",
        "baseline_id": "baseline-1",
    }
    left.update(context)
    right.update(context)
    assert classify_scope(left, right)["comparable"] is True
    right["baseline_id"] = "baseline-2"
    assert classify_scope(left, right) == {
        "comparable": False,
        "reason": "different_comparison_context",
    }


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


def test_quality_admission_uses_shared_h0_scheduler_path_exclusivity():
    from scripts.vip_controller.code_health_portfolio import admit_quality_task

    state = {"events": {}, "tasks": {
        "product": {"state": "ACTIVE", "paths": ["src/shared.py"]},
        "quality": {"state": "PLANNED", "paths": ["src/shared.py"],
                    "lane": "CODE_QUALITY", "quality_disposition": "WRITE_READY"},
    }}
    with pytest.raises(ValueError, match="ownership conflict"):
        admit_quality_task(state, "quality", "quality-admit")

    state["tasks"]["quality"]["paths"] = ["tests/quality.py"]
    admitted = admit_quality_task(state, "quality", "quality-admit")
    assert admitted["tasks"]["quality"]["state"] == "ADMITTED"
    assert state["tasks"]["quality"]["state"] == "PLANNED"


def test_quality_dispositions_are_distinct_and_only_write_ready_can_admit():
    from scripts.vip_controller.code_health_portfolio import admit_quality_task

    for disposition in ("DISCOVERY_READY", "REFRACTOR_CANDIDATE", "BLOCKED_OWNERSHIP", "PARKED", "ACCEPTED"):
        state = {"events": {}, "tasks": {"q": {"state": "PLANNED", "paths": ["src/a.py"],
                  "lane": "CODE_QUALITY", "quality_disposition": disposition}}}
        with pytest.raises(ValueError, match="not WRITE_READY"):
            admit_quality_task(state, "q", "e")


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
