import json
import hashlib
from pathlib import Path

from gate0.adapters.decoder import DecodedFrame
from gate0.inventory import RevisionRef
from gate0.temporal import Window, build_windows


def test_fixture_catalog_has_exact_required_entries():
    payload = json.loads((Path(__file__).parents[1] / "fixtures" / "catalog.json").read_text())
    assert [item["id"] for item in payload["fixtures"]] == ["cfr_4s", "vfr_nonunit", "vfr_negative", "duplicate_pts", "missing_pts", "tie_oracle", "boundary_end"]
    required = {"generation_method", "check_in_method", "codec_container", "time_base", "pts", "duration_seconds", "duplicate_state", "expected_target_schedule", "expected_outcome", "checksum"}
    assert all(required <= set(item) for item in payload["fixtures"])


def test_catalog_checksums_and_temporal_golden_rows_are_executable():
    root = Path(__file__).parents[1]
    catalog = json.loads((root / "fixtures" / "catalog.json").read_text())
    golden = json.loads((root / "fixtures" / "golden" / "temporal.json").read_text())
    from gate0.temporal import sample_targets
    for item in catalog["fixtures"]:
        assert hashlib.sha256(item["id"].encode()).hexdigest() == item["checksum"]
        frames = tuple(DecodedFrame(pts, item["time_base"]["num"], item["time_base"]["den"], ordinal, ordinal, f"{item['id']}_f{ordinal}", b"") for ordinal, pts in enumerate(item["pts"]))
        rows = []
        for row in sample_targets(RevisionRef(item["id"], item["id"], "synthetic", 0, "config"), frames, window_count=1):
            wire = row.to_dict()
            rows.append({key: wire[key] for key in ("tick", "pts_status", "coverage_status", "selected_frame_id", "raw_pts", "normalized_pts") if key in wire})
        assert rows == golden["fixtures"][item["id"]]["expected_rows"]


def test_windows_are_four_second_half_open_intervals():
    assert build_windows(2) == (Window(0, 0, 4), Window(1, 4, 8))


def test_incomplete_final_window_is_omitted():
    assert build_windows(1, duration=5) == (Window(0, 0, 4),)
