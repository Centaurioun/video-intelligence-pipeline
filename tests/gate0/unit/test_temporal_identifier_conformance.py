"""GAP-I-003: sample-target identifiers must satisfy the frozen opaque-id contract.

`sample_targets` writes `target_id`, `window_id` and `mapping_ref` into
`window_sample_manifest.jsonl`, whose records are consumed by
`gate0.contracts.validator.validate_artifact_set` (target_id via `_id`) and by
`schemas/gate0/window_sample_manifest.json` (all three fields carry the frozen
opaque-id pattern).  These tests exercise the producer against that contract
without modifying the frozen validator or schemas.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from gate0.adapters.decoder import DecodedFrame
from gate0.contracts.validator import _id
from gate0.inventory import RevisionRef
from gate0.temporal import sample_targets

REV = RevisionRef("rev_1", "content_1", "synthetic", 0, "config")
SCHEMA_PATH = Path(__file__).parents[3] / "schemas" / "gate0" / "window_sample_manifest.json"


def frame(pts: int | None, ordinal: int | None, identity: str | None = None, *, order: int | None = None) -> DecodedFrame:
    """Frame on a 1/2 time base, i.e. raw ticks are half seconds."""
    return DecodedFrame(pts, 1, 2, ordinal, ordinal if order is None else order, identity, b"pixels")


def eight_tick_rows(revision: RevisionRef = REV):
    """One window, eight target ticks, every frame one half second apart."""
    frames = tuple(frame(tick, tick, f"f{tick}") for tick in range(8))
    return sample_targets(revision, frames, window_count=1, duration=8)


def declared_pattern(field: str) -> re.Pattern[str]:
    schema = json.loads(SCHEMA_PATH.read_text())
    return re.compile(schema["properties"]["payload"]["properties"][field]["pattern"])


def test_target_ids_are_accepted_by_the_frozen_validator():
    rows = eight_tick_rows()
    assert len(rows) == 8
    for row in rows:
        assert _id(row.target_id, "target_id") == row.target_id


def test_window_ids_are_accepted_by_the_frozen_validator():
    rows = eight_tick_rows()
    for row in rows:
        assert _id(row.window_id, "window_id") == row.window_id


def test_mapping_refs_are_accepted_by_the_frozen_validator():
    rows = eight_tick_rows()
    mapping_refs = [row.mapping_ref for row in rows]
    assert any(ref is not None for ref in mapping_refs)
    for ref in mapping_refs:
        if ref is not None:
            assert _id(ref, "mapping_ref") == ref


def test_every_produced_identifier_matches_the_frozen_window_sample_manifest_schema():
    rows = eight_tick_rows()
    wire_rows = [row.to_dict() for row in rows]
    for wire in wire_rows:
        for field in ("target_id", "window_id", "interval_id"):
            assert declared_pattern(field).fullmatch(wire[field]), (field, wire[field])
        if "mapping_ref" in wire:
            assert declared_pattern("mapping_ref").fullmatch(wire["mapping_ref"]), wire["mapping_ref"]


def test_target_ids_are_unique_across_ticks():
    rows = eight_tick_rows()
    ids = [row.target_id for row in rows]
    assert len(set(ids)) == len(ids) == 8


def test_target_ids_are_unique_across_revision_window_and_tick_tuples():
    produced: dict[str, tuple[str, str, int]] = {}
    for revision_id in ("a", "a_b", "a-b"):
        revision = RevisionRef(revision_id, "content_1", "synthetic", 0, "config")
        rows = sample_targets(revision, (frame(tick, tick, f"f{tick}") for tick in range(8)), window_count=2, duration=8)
        assert rows
        for row in rows:
            key = (revision_id, row.window_id, row.tick)
            assert produced.setdefault(row.target_id, key) == key, (row.target_id, produced[row.target_id], key)
    assert len(produced) == 3 * 2 * 8


def test_identifiers_are_deterministic_across_identical_calls():
    def identifiers(rows):
        return tuple((row.target_id, row.window_id, row.mapping_ref) for row in rows)

    assert identifiers(eight_tick_rows()) == identifiers(eight_tick_rows())


def test_long_conformant_revision_ids_still_yield_conformant_identifiers():
    revision_id = "r" * 128
    _id(revision_id, "revision_id")
    revision = RevisionRef(revision_id, "content_1", "synthetic", 0, "config")
    rows = sample_targets(revision, (frame(tick, tick, f"f{tick}") for tick in range(8)), window_count=1)
    for row in rows:
        assert _id(row.target_id, "target_id") == row.target_id
        assert _id(row.window_id, "window_id") == row.window_id
        if row.mapping_ref is not None:
            assert _id(row.mapping_ref, "mapping_ref") == row.mapping_ref


def test_half_open_window_selection_and_presentation_order_are_unchanged():
    frames = [frame(0, 0, "f0"), frame(3, 1, "f3"), frame(1, 2, "f1")]
    rows = sample_targets(REV, frames, window_count=1)
    assert [row.tick for row in rows] == list(range(8))
    # First satisfying frame in presentation order, not the smallest PTS.
    assert [row.selected_frame_id for row in rows[:4]] == ["f0", "f3", "f3", "f3"]
    assert [row.coverage_status for row in rows[:4]] == ["SUCCEEDED"] * 4
    assert all(row.coverage_status == "FAILED" and row.pts_status == "NO_COVERAGE" for row in rows[4:])


def test_window_end_is_exclusive_for_frames_and_targets():
    # 8 half-ticks on the 1/2 time base is exactly the window end (4s), which
    # the half-open predicate must exclude for every target tick.  The origin is
    # pinned so this frame is the only candidate and lands at exactly 4s.
    rows = sample_targets(REV, [frame(8, 0, "f_at_end")], window_count=1, duration=8, origin_pts_ticks=0)
    assert all(row.selected_frame_id is None for row in rows)
    assert all(row.coverage_status == "FAILED" and row.pts_status == "NO_COVERAGE" for row in rows)


def test_window_start_is_inclusive():
    rows = sample_targets(REV, [frame(0, 0, "f0")], window_count=1)
    assert rows[0].coverage_status == "SUCCEEDED"
    assert rows[0].selected_frame_id == "f0"
    assert all(row.coverage_status == "FAILED" for row in rows[1:])


def test_target_lower_bound_is_inclusive():
    # Target tick 7 is 7/2 == 3.5s; a frame exactly at 3.5s satisfies r >= target.
    frames = [frame(0, 0, "f0"), frame(7, 1, "f_at_lower_bound")]
    rows = sample_targets(REV, frames, window_count=1)
    assert rows[7].coverage_status == "SUCCEEDED"
    assert rows[7].selected_frame_id == "f_at_lower_bound"


def test_mapping_refs_are_unique_across_revision_and_frame_pairs():
    pairs = (("a_b", "c"), ("a", "b_c"), ("a_b_c", "d"), ("a", "b_c_d"))
    seen: dict[str, tuple[str, str]] = {}
    for revision_id, frame_id in pairs:
        revision = RevisionRef(revision_id, "content_1", "synthetic", 0, "config")
        rows = sample_targets(revision, [frame(0, 0, frame_id)], window_count=1)
        ref = rows[0].mapping_ref
        assert ref is not None
        assert seen.setdefault(ref, (revision_id, frame_id)) == (revision_id, frame_id)
