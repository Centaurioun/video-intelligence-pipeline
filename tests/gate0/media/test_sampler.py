from gate0.adapters.decoder import DecodedFrame, SyntheticDecoder
from gate0.inventory import RevisionRef
from gate0.temporal import sample_targets, target_conservation, aggregate_target_slots


REV = RevisionRef("rev_1", "content_1", "synthetic", 2, "config")


def frame(pts, ordinal, identity, *, order=None):
    return DecodedFrame(pts, 1, 2, ordinal, ordinal if order is None else order, identity, b"pixels")


def test_presentation_order_selects_first_satisfying_frame_for_vfr_and_b_frames():
    frames = [frame(0, 0, "f0"), frame(3, 1, "f3"), frame(1, 2, "f1")]
    rows = sample_targets(REV, frames, window_count=1)
    selected = {row.tick: row.selected_frame_id for row in rows if row.selected_frame_id}
    assert selected[0] == "f0"
    assert selected[1] == "f1"
    assert selected[2] == "f3"


def test_equal_pts_uses_decoder_ordinal_then_source_identity_and_missing_tie_fails():
    rows = sample_targets(REV, [frame(0, 0, "z"), frame(0, 1, "a")], window_count=1)
    assert rows[0].selected_frame_id == "z"
    bad = DecodedFrame(0, 1, 2, None, None, None, b"pixels")
    failed = sample_targets(REV, [bad], window_count=1)
    assert failed[0].coverage_status == "FAILED"
    assert failed[0].pts_status == "MISSING_TIE_EVIDENCE"


def test_targets_are_conserved_and_repeated_slot_pooling_is_target_ordered():
    rows = sample_targets(REV, [frame(0, 0, "same"), frame(0, 1, "same")], window_count=1)
    assert len(rows) == 8
    assert sum(row.coverage_status == "SUCCEEDED" for row in rows) + sum(row.coverage_status == "FAILED" for row in rows) == 8
    assert rows[0].duplicate_reason == "REPEATED_SOURCE_FRAME"
    assert target_conservation(rows)
    assert [row.tick for row in aggregate_target_slots(rows)] == list(range(8))


def test_sample_target_serializes_frame_provenance_and_missing_pts_status():
    selected = sample_targets(REV, [DecodedFrame(0, 1, 2, 7, 3, "f", b"", dts_ticks=-1, frame_index=9)], window_count=1)[0]
    wire = selected.to_dict()
    assert wire["stream_index"] == 2
    assert wire["dts_ticks"] == -1
    assert wire["frame_index"] == 9
    assert wire["source_frame_identity"] == "f"
    missing = sample_targets(REV, [DecodedFrame(0, 1, 2, 0, 0, "f", b""), DecodedFrame(None, 1, 2, 1, 1, "unknown", b"")], window_count=1)
    assert any(row.pts_status == "MISSING_PTS" for row in missing)


def test_mixed_time_bases_are_explicitly_rejected():
    rows = sample_targets(REV, [DecodedFrame(0, 1, 2, 0, 0, "a", b""), DecodedFrame(1, 1, 3, 1, 1, "b", b"")], window_count=1)
    assert all(row.pts_status == "MIXED_TIME_BASE" for row in rows)


def test_blank_at_eof_is_not_published_as_a_selected_frame():
    rows = sample_targets(REV, [frame(0, 0, "f0")], window_count=1)
    assert all(row.selected_frame_id is None for row in rows[1:])
    assert all("selected_frame_id" not in row.to_dict() for row in rows[1:])
