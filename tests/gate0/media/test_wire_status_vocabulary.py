"""Wire-vocabulary guard for sampled targets and the temporal golden fixture.

The producer keeps the historical internal selection tokens (``SUCCEEDED`` /
``MISSING_PTS``) because the out-of-scope execution owner classifies and joins
on them; only the serialized ``window_sample_manifest.jsonl`` payload must use
the frozen vocabulary (``SELECTED`` / ``MISSING``).  These tests pin the wire
boundary and the regenerated golden rows to the checked-in closed schema.
"""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from gate0.adapters.decoder import DecodedFrame
from gate0.inventory import RevisionRef
from gate0.temporal import sample_targets

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = json.loads((ROOT / "schemas/gate0/window_sample_manifest.json").read_text(encoding="utf-8"))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)
GOLDEN = json.loads((ROOT / "tests/gate0/fixtures/golden/temporal.json").read_text(encoding="utf-8"))
REVISION = RevisionRef("rev_1", "content_1", "synthetic", 0, "config")

LEGACY_WIRE_TOKENS = {"SUCCEEDED", "MISSING_PTS"}


def _record(payload: dict) -> dict:
    return {
        "record_id": "sample_0001",
        "record_type": "sample_target",
        "record_schema_version": "gate0.v1",
        "record_digest": "0" * 64,
        "payload": payload,
    }


def _wire_rows() -> list[dict]:
    scenarios = (
        (DecodedFrame(0, 1, 2, 0, 0, "f0", b""),),
        (DecodedFrame(0, 1, 2, 0, 0, "f0", b""), DecodedFrame(None, 1, 2, 1, 1, "u", b"")),
        (DecodedFrame(0, 1, 2, 0, 0, "a", b""), DecodedFrame(1, 1, 3, 1, 1, "b", b"")),
        (DecodedFrame(0, 1, 2, None, None, None, b""),),
    )
    rows: list[dict] = []
    for frames in scenarios:
        rows.extend(row.to_dict() for row in sample_targets(REVISION, frames, window_count=1))
    return rows


def test_every_emitted_wire_row_is_schema_valid_and_canonical():
    rows = _wire_rows()
    statuses = {str(row["coverage_status"]) for row in rows}
    assert {"SELECTED", "FAILED"} <= statuses
    assert "<" not in "".join(statuses) and statuses.isdisjoint(LEGACY_WIRE_TOKENS)
    for row in rows:
        errors = list(VALIDATOR.iter_errors(_record(row)))
        assert errors == [], (row, errors)


def test_golden_temporal_rows_pin_the_canonical_wire_vocabulary():
    expected_pts = set(SCHEMA["$defs"]["sample_target_payload"]["properties"]["pts_status"]["enum"])
    expected_coverage = set(
        SCHEMA["$defs"]["sample_target_payload"]["properties"]["coverage_status"]["enum"]
    )
    seen_pts: set[str] = set()
    seen_coverage: set[str] = set()
    for fixture in GOLDEN["fixtures"].values():
        for row in fixture["expected_rows"]:
            seen_pts.add(str(row["pts_status"]))
            seen_coverage.add(str(row["coverage_status"]))
            assert row["pts_status"] in expected_pts, row
            assert row["coverage_status"] in expected_coverage, row
    assert seen_coverage == {"SELECTED", "FAILED"}
    assert "MISSING" in seen_pts
    assert seen_pts.isdisjoint(LEGACY_WIRE_TOKENS)
