"""Integration tests for Reels journey sampling-cadence pinning and CLI overrides."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path

import pytest

from persistent_local_index import model_space
from vip_fvs import cli_reels_journey as crj


def test_reels_journey_pins_default_sampling_cadence_and_refuses_resume_drift(
    tmp_path: Path,
) -> None:
    """Default window derives from model_space, pins in journal, and fails closed on resume drift."""
    default_dir = tmp_path / "cadence_default"
    crj.run_generated_reels_journey(
        output_root=default_dir,
        query="ballet rehearsal spin performance",
        seed=42,
        stop_after_stage="INDEX_AND_RETRIEVE",
    )
    expected_default = Fraction(str(model_space.SAMPLING_INTERVAL_SECONDS))
    journal_doc = json.loads((default_dir / "journey_journal.json").read_text(encoding="utf-8"))
    assert journal_doc["input_pins"]["near_duplicate_window_seconds"] == {
        "numerator": expected_default.numerator,
        "denominator": expected_default.denominator,
    }
    quality_doc = json.loads(
        (default_dir / "candidate_quality_report.json").read_text(encoding="utf-8")
    )
    assert quality_doc["explicit_duplicate_group_count"] == len(quality_doc["duplicate_groups"])

    with pytest.raises(crj.ReelsJourneyRefusal) as exc_window:
        crj.run_generated_reels_journey(
            output_root=default_dir,
            query="ballet rehearsal spin performance",
            seed=42,
            near_duplicate_window_seconds=Fraction(2, 1),
            resume=True,
        )
    assert exc_window.value.code == crj.JOURNEY_INPUT_PIN_MISMATCH

    resumed = crj.run_generated_reels_journey(
        output_root=default_dir,
        query="ballet rehearsal spin performance",
        seed=42,
        near_duplicate_window_seconds="4.5",
        resume=True,
        stop_after_stage="INDEX_AND_RETRIEVE",
    )
    assert resumed["status"] == "PARTIAL_STOPPED"


def test_reels_journey_cli_override_widens_temporal_window_and_preserves_multi_groups(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """CLI --near-duplicate-window-seconds widens temporal grouping and preserves multi-group IDs."""
    override_dir = tmp_path / "cadence_override"
    rc_ok = crj.main(
        [
            "--output-root",
            str(override_dir),
            "--query",
            "ballet rehearsal spin performance",
            "--seed",
            "42",
            "--near-duplicate-window-seconds",
            "7",
            "--stop-after-stage",
            "INDEX_AND_RETRIEVE",
        ]
    )
    assert rc_ok == 0
    _ = json.loads(capsys.readouterr().out)
    override_journal = json.loads(
        (override_dir / "journey_journal.json").read_text(encoding="utf-8")
    )
    assert override_journal["input_pins"]["near_duplicate_window_seconds"] == {
        "numerator": 7,
        "denominator": 1,
    }
    override_quality = json.loads(
        (override_dir / "candidate_quality_report.json").read_text(encoding="utf-8")
    )
    assert override_quality["explicit_duplicate_group_count"] == len(
        override_quality["duplicate_groups"]
    )
    group_kinds = {g["group_kind"] for g in override_quality["duplicate_groups"]}
    assert "IDENTICAL_CONTENT_OCCURRENCES" in group_kinds
    assert "TEMPORAL_PROXIMITY_SAME_SOURCE" in group_kinds
    multi_group_views = [
        v for v in override_quality["selected_candidates"] if len(v["duplicate_group_ids"]) >= 2
    ]
    assert multi_group_views, (
        "expected duplicated source candidates to retain both identical and temporal group IDs"
    )
    for view in multi_group_views:
        assert view["duplicate_group_id"] == view["duplicate_group_ids"][0]


@pytest.mark.parametrize("bad_val", ["-1", "not-a-number"])
def test_reels_journey_cli_refuses_invalid_near_duplicate_window(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bad_val: str
) -> None:
    """Invalid --near-duplicate-window-seconds values fail closed with JOURNEY_INPUT_PIN_MISMATCH."""
    rc_bad = crj.main(
        [
            "--output-root",
            str(tmp_path / f"bad_{bad_val}"),
            "--near-duplicate-window-seconds",
            bad_val,
        ]
    )
    assert rc_bad == 1
    err_doc = json.loads(capsys.readouterr().out)
    assert err_doc["status"] == "REFUSED"
    assert err_doc["error"] == crj.JOURNEY_INPUT_PIN_MISMATCH
