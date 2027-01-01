from __future__ import annotations

import pytest
import json
import re

from vip_fvs.core_report import (
    build_point_semantic_location,
    compute_core_report_digest,
    publish_core_semantic_report,
    validate_core_semantic_report,
)


def _report():
    point = build_point_semantic_location(9000, 1, 90000)
    return {
        "schema_version": 1,
        "report_kind": "vip_fvs.query_driven_semantic_report.v1",
        "analysis_kind": "semantic_retrieval",
        "attempt_id": "attempt-synthetic-1",
        "stage_status": "SUCCEEDED",
        "result_kind": "MATCHES_FOUND",
        "runtime_mode": "SYNTHETIC",
        "source": {
            "source_locator": "fixture://video-1",
            "source_revision_id": "fixture-rev-1",
            "source_sha256": "a" * 64,
            "source_byte_count": 1,
            "stream_index": 2,
            "timebase": {"num": 1, "den": 90000},
        },
        "model": {"identity": "fixture-embedder", "semantic_space_id": "space-fixture", "runtime_mode": "SYNTHETIC"},
        "generation": {"generation_id": "generation-fixture"},
        "query": {"text": "a red kite", "digest": "b" * 64},
        "matches": [
            {
                "row_id": 4,
                "rank": 1,
                "score": 0.75,
                "source_sha256": "a" * 64,
                "source_revision_id": "fixture-rev-1",
                "stream_index": 2,
                "source_pts": 9000,
                "timebase": {"num": 1, "den": 90000},
                "approx_semantic_location": point,
                "relevance": {"evidence_class": "MATCHED", "binding_eligible": False},
                "timing": {"evidence_class": "MEASURED", "availability": "OBSERVED"},
            }
        ],
        "match_count": {"returned": 1, "total_eligible": 1, "total_eligible_state": "OBSERVED"},
        "limitations": ["synthetic fixture; no authentic inference"],
        "NOT_OBSERVED": ["authentic model inference"],
    }


def test_point_is_exact_rational_and_has_no_interval_bounds():
    point = build_point_semantic_location(9000, 1, 90000)
    assert point == {
        "location_kind": "POINT",
        "time_domain": "semantic_seconds",
        "position_seconds": {"num": 1, "den": 10, "canonical": "1/10"},
        "window_width_seconds": "NOT_OBSERVED",
    }
    assert "start" not in point and "end" not in point


@pytest.mark.parametrize("args", [(True, 1, 1), (1.0, 1, 1), (0, 0, 1), (0, 1, 0)])
def test_invalid_pts_and_timebase_refuse(args):
    with pytest.raises(ValueError):
        build_point_semantic_location(*args)


def test_negative_source_pts_preserves_exact_rational_origin():
    assert build_point_semantic_location(-1, 1, 90000)["position_seconds"] == {
        "num": -1, "den": 90000, "canonical": "-1/90000"
    }


def test_match_never_measured_edit_cut():
    report = _report()
    validate_core_semantic_report(report)
    report["matches"][0]["relevance"]["evidence_class"] = "MEASURED"
    with pytest.raises(ValueError):
        validate_core_semantic_report(report)


def test_not_observed_is_not_evidence_class():
    report = _report()
    report["matches"][0]["relevance"]["evidence_class"] = "NOT_OBSERVED"
    with pytest.raises(ValueError):
        validate_core_semantic_report(report)


def test_report_digest_recomputed_without_self_field():
    report = _report()
    digest = compute_core_report_digest(report)
    assert len(digest) == 64
    report["report_digest"] = digest
    assert compute_core_report_digest(report) == digest
    report["attempt_id"] = "changed"
    assert compute_core_report_digest(report) != digest


def test_published_report_contains_verifiable_digest(tmp_path):
    target = tmp_path / "published" / "report.json"
    target.parent.mkdir()
    publish_core_semantic_report(_report(), target, output_root=tmp_path)

    persisted = json.loads(target.read_text(encoding="utf-8"))
    digest = persisted.get("report_digest")
    assert isinstance(digest, str)
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert compute_core_report_digest(persisted) == digest
    validate_core_semantic_report(persisted)


def test_published_bytes_are_deterministic_across_destinations(tmp_path):
    destinations = [tmp_path / "first", tmp_path / "second"]
    for destination in destinations:
        destination.mkdir()
        publish_core_semantic_report(_report(), destination / "report.json", output_root=destination)

    first, second = (destination.joinpath("report.json").read_bytes() for destination in destinations)
    assert first == second
    for payload in (first, second):
        persisted = json.loads(payload)
        assert compute_core_report_digest(persisted) == persisted["report_digest"]


def test_published_report_tampering_is_refused(tmp_path):
    target = tmp_path / "report.json"
    publish_core_semantic_report(_report(), target, output_root=tmp_path)
    persisted = json.loads(target.read_text(encoding="utf-8"))
    persisted["attempt_id"] = "tampered"

    with pytest.raises(ValueError, match="CORE_REPORT_DIGEST_MISMATCH"):
        validate_core_semantic_report(persisted)


def test_zero_match_is_success_without_fake_hits():
    report = _report()
    report.update(result_kind="ZERO_MATCH", matches=[])
    report["match_count"] = {"returned": 0, "total_eligible": 0, "total_eligible_state": "OBSERVED"}
    validate_core_semantic_report(report)


def test_source_and_runtime_evidence_required():
    report = _report()
    del report["source"]["source_revision_id"]
    with pytest.raises(ValueError):
        validate_core_semantic_report(report)


def test_existing_report_refuses_without_clobber(tmp_path):
    target = tmp_path / "report.json"
    target.write_bytes(b"prior bytes")
    with pytest.raises(FileExistsError):
        publish_core_semantic_report(_report(), target, output_root=tmp_path)
    assert target.read_bytes() == b"prior bytes"


def test_symlink_escape_refuses(tmp_path):
    outside = tmp_path.parent / (tmp_path.name + "-outside")
    outside.mkdir()
    outside_target = outside / "report.json"
    outside_target.write_bytes(b"prior symlink target bytes")
    target = tmp_path / "report.json"
    target.symlink_to(outside_target)
    with pytest.raises(ValueError):
        publish_core_semantic_report(_report(), target, output_root=tmp_path)
    assert target.is_symlink()
    assert outside_target.read_bytes() == b"prior symlink target bytes"


def test_partial_publish_does_not_clobber(tmp_path, monkeypatch):
    from vip_fvs import core_report

    def fail_link(*_args, **_kwargs):
        raise OSError("injected link failure")

    monkeypatch.setattr(core_report.os, "link", fail_link)
    with pytest.raises(OSError):
        publish_core_semantic_report(_report(), tmp_path / "report.json", output_root=tmp_path)
    assert not (tmp_path / "report.json").exists()
    assert not list(tmp_path.glob(".core-report-*.tmp"))


def test_parent_fsync_failure_may_leave_digest_verified_target(tmp_path, monkeypatch):
    import os
    from vip_fvs import core_report

    real_fsync = os.fsync
    calls = 0

    def fail_second_fsync(fd):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("injected parent directory fsync failure")
        return real_fsync(fd)

    monkeypatch.setattr(core_report.os, "fsync", fail_second_fsync)
    target = tmp_path / "report.json"
    with pytest.raises(OSError, match="injected parent directory fsync failure"):
        publish_core_semantic_report(_report(), target, output_root=tmp_path)

    assert target.exists()
    persisted = json.loads(target.read_text(encoding="utf-8"))
    assert compute_core_report_digest(persisted) == persisted["report_digest"]
    assert not list(tmp_path.glob(".core-report-*.tmp"))


@pytest.mark.parametrize(
    ("mutator", "expected_code"),
    [
        (lambda r: r["source"].__setitem__("source_byte_count", True), "CORE_REPORT_SOURCE_SIZE_INVALID"),
        (lambda r: r["source"].__setitem__("stream_index", False), "CORE_REPORT_STREAM_INVALID"),
        (lambda r: r["match_count"].__setitem__("total_eligible", True), "CORE_REPORT_MATCH_TOTAL_INVALID"),
        (lambda r: r["matches"][0].__setitem__("row_id", True), "CORE_REPORT_SAMPLE_ROW_REQUIRED"),
        (lambda r: r["matches"][0].__setitem__("source_pts", True), "CORE_REPORT_SOURCE_PTS_INVALID"),
        (lambda r: r["matches"][0].__setitem__("score", True), "CORE_REPORT_SCORE_INVALID"),
        (lambda r: r["matches"][0].__setitem__("score", float("nan")), "CORE_REPORT_SCORE_INVALID"),
        (lambda r: r["matches"][0].__setitem__("score", float("inf")), "CORE_REPORT_SCORE_INVALID"),
        (lambda r: r["matches"][0].__setitem__("score", float("-inf")), "CORE_REPORT_SCORE_INVALID"),
    ],
)
def test_validate_rejects_bool_ints_and_non_finite_scores(mutator, expected_code):
    report = _report()
    mutator(report)
    with pytest.raises(ValueError, match=f"^{expected_code}$"):
        validate_core_semantic_report(report)


def test_validate_preserves_stage_error_precedence():
    # Header error precedes source/identity, match-count, hit, availability, and digest errors.
    report = _report()
    report["report_digest"] = "0" * 64
    report["limitations"] = "not-a-list"
    report["matches"][0]["timing"]["availability"] = "NOT_OBSERVED"
    report["match_count"]["returned"] = 99
    report["source"]["source_sha256"] = "not-hex"
    report["schema_version"] = 999
    with pytest.raises(ValueError, match="^CORE_REPORT_SCHEMA_UNSUPPORTED$"):
        validate_core_semantic_report(report)

    # Source/identity error precedes match-count, hit, availability, and digest errors.
    report["schema_version"] = 1
    with pytest.raises(ValueError, match="^CORE_REPORT_SOURCE_DIGEST_INVALID$"):
        validate_core_semantic_report(report)

    # Match-count error precedes per-hit, availability, and digest errors.
    report["source"]["source_sha256"] = "a" * 64
    with pytest.raises(ValueError, match="^CORE_REPORT_MATCH_COUNT_INVALID$"):
        validate_core_semantic_report(report)

    # Per-hit error precedes availability and digest errors.
    report["match_count"]["returned"] = 1
    with pytest.raises(ValueError, match="^CORE_REPORT_TIMING_EVIDENCE_INVALID$"):
        validate_core_semantic_report(report)

    # Availability error precedes digest mismatch.
    report["matches"][0]["timing"]["availability"] = "OBSERVED"
    with pytest.raises(ValueError, match="^CORE_REPORT_AVAILABILITY_INVALID$"):
        validate_core_semantic_report(report)

    # Digest mismatch fires once all earlier stages pass.
    report["limitations"] = ["synthetic fixture"]
    with pytest.raises(ValueError, match="^CORE_REPORT_DIGEST_MISMATCH$"):
        validate_core_semantic_report(report)


@pytest.mark.parametrize(
    ("bad_point", "bad_timebase", "code"),
    [
        (True, False, "CORE_REPORT_SEMANTIC_POINT_INVALID"),
        (False, True, "TIMEBASE_INVALID"),
        (True, True, "CORE_REPORT_SEMANTIC_POINT_INVALID"),
    ],
)
def test_point_shape_precedes_timebase_formatting(bad_point, bad_timebase, code):
    hit_report = _report()
    hit = hit_report["matches"][0]
    if bad_point:
        hit["approx_semantic_location"]["start"] = 0
    if bad_timebase:
        # True compares equal to the source numerator 1 but is not a valid integer.
        hit["timebase"]["num"] = True
    with pytest.raises(ValueError, match=f"^{code}$"):
        validate_core_semantic_report(hit_report)
