import json
from pathlib import Path

from gate0.temporal import Window, build_windows


def test_fixture_catalog_has_exact_required_entries():
    payload = json.loads((Path(__file__).parents[1] / "fixtures" / "catalog.json").read_text())
    assert [item["id"] for item in payload["fixtures"]] == ["cfr_4s", "vfr_nonunit", "vfr_negative", "duplicate_pts", "missing_pts", "tie_oracle", "boundary_end"]
    required = {"generation_method", "check_in_method", "codec_container", "time_base", "pts", "duration_seconds", "duplicate_state", "expected_target_schedule", "expected_outcome", "checksum"}
    assert all(required <= set(item) for item in payload["fixtures"])


def test_windows_are_four_second_half_open_intervals():
    assert build_windows(2) == (Window(0, 0, 4), Window(1, 4, 8))


def test_incomplete_final_window_is_omitted():
    assert build_windows(1, duration=5) == (Window(0, 0, 4),)
