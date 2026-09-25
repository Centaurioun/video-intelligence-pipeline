"""I-R4 / FALSIFY-F2-005: the target sampler must stay inside the frozen vocabulary.

`docs/implementation-spec-v1.1.md` section 9.2 is normative and states that the
required-field matrix "is the implementation contract; future machine-readable
validators must encode it without widening it".  It freezes exactly two status
namespaces for `sample_target`:

    coverage_status: PLANNED SELECTED FAILED OMITTED QUARANTINED EMPTY
    pts_status:      VALID MISSING NON_MONOTONE DISCONTINUOUS OUT_OF_RANGE
                     WRONG_STREAM AMBIGUOUS

Root I had widened both with `SUCCEEDED`, `MIXED_TIME_BASE`,
`MISSING_TIE_EVIDENCE`, `MISSING_PTS` and `NO_COVERAGE`.  These tests pin the
repaired producer to the frozen namespace, pin the approved honest remapping of
every widened condition, and prove that a non-monotone-but-covering presentation
sequence can no longer be reported as VALID/SELECTED.

They also pin the I-R3 V1-002 schema decision (lane I4 amendment): the
`normalized_pts => mapping_ref` direction is removed so an identity-less
selected row -- which legitimately carries `normalized_pts` and cannot carry a
frame reference -- validates, while `mapping_ref => normalized_pts` and the
frame-identity requirement stay in force.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from gate0.adapters.decoder import DecodedFrame
from gate0.inventory import RevisionRef
from gate0.temporal import Rational, sample_targets, target_conservation

ROOT = Path(__file__).resolve().parents[3]
VERIFIER_PATH = ROOT / "scripts" / "verify-gate0.py"
SCHEMA_PATH = ROOT / "schemas" / "gate0" / "window_sample_manifest.json"
DIGEST = "a" * 64

REV = RevisionRef("rev_1", "content_1", "synthetic", 0, "config")

# The frozen vocabularies, transcribed from implementation-spec-v1.1.md 9.2.
FROZEN_PTS_STATUS = frozenset(
    {"VALID", "MISSING", "NON_MONOTONE", "DISCONTINUOUS", "OUT_OF_RANGE", "WRONG_STREAM", "AMBIGUOUS"}
)
FROZEN_COVERAGE_STATUS = frozenset({"PLANNED", "SELECTED", "FAILED", "OMITTED", "QUARANTINED", "EMPTY"})

# The five names Root I added without authority.  None may be emitted anywhere.
REMOVED_STATUS_NAMES = frozenset(
    {"SUCCEEDED", "MIXED_TIME_BASE", "MISSING_TIE_EVIDENCE", "MISSING_PTS", "NO_COVERAGE"}
)

# The frozen status contract is a closed set: the producing code may only emit
# (pts_status, coverage_status) pairs from this table.
FROZEN_PAIRS = frozenset(
    {
        ("VALID", "SELECTED"),
        ("MISSING", "FAILED"),
        ("NON_MONOTONE", "FAILED"),
        ("DISCONTINUOUS", "FAILED"),
        ("OUT_OF_RANGE", "FAILED"),
        ("WRONG_STREAM", "FAILED"),
        ("AMBIGUOUS", "FAILED"),
    }
)


def frame(pts: int | None, ordinal: int | None, identity: str | None = None, **kwargs) -> DecodedFrame:
    """Frame on a 1/2 time base, i.e. raw ticks are half seconds."""
    return DecodedFrame(pts, 1, 2, ordinal, ordinal, identity, b"pixels", **kwargs)


def status_pairs(rows) -> set[tuple[str, str]]:
    return {(row.pts_status, row.coverage_status) for row in rows}


def load_verifier():
    spec = importlib.util.spec_from_file_location("gate0_verifier_status_contract", VERIFIER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def verifier():
    return load_verifier()


@pytest.fixture(scope="module")
def schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def envelope(row) -> dict:
    return {
        "record_id": row.target_id,
        "record_type": "sample_target",
        "record_schema_version": "gate0.v1",
        "record_digest": DIGEST,
        "payload": row.to_dict(),
    }


# ---------------------------------------------------------------------------
# The frozen vocabulary itself.
# ---------------------------------------------------------------------------

def test_schema_declares_exactly_the_frozen_pts_status_enum(schema):
    assert set(schema["properties"]["payload"]["properties"]["pts_status"]["enum"]) == FROZEN_PTS_STATUS


def test_schema_declares_exactly_the_frozen_coverage_status_enum(schema):
    assert set(schema["properties"]["payload"]["properties"]["coverage_status"]["enum"]) == FROZEN_COVERAGE_STATUS


def test_schema_enums_contain_no_removed_status_name(schema):
    declared = set(schema["properties"]["payload"]["properties"]["pts_status"]["enum"]) | set(
        schema["properties"]["payload"]["properties"]["coverage_status"]["enum"]
    )
    assert not (declared & REMOVED_STATUS_NAMES)


# Every state the producer can reach, exercised through the real entry point.
PRODUCER_SCENARIOS: dict[str, tuple] = {
    "monotone_cover": tuple(frame(tick, tick, f"f{tick}") for tick in range(8)),
    "duplicate_pts": (frame(0, 0, "d0"), frame(0, 1, "d1"), frame(5, 2, "d2")),
    "non_monotone_cover": (frame(0, 0, "n0"), frame(3, 1, "n3"), frame(1, 2, "n1")),
    "strict_descent": (frame(3, 0, "s3"), frame(0, 1, "s0")),
    "missing_pts": (frame(0, 0, "m0"), DecodedFrame(None, 1, 2, 1, 1, "m1", b"pixels")),
    "mixed_time_base": (frame(0, 0, "x0"), DecodedFrame(1, 1, 3, 1, 1, "x1", b"pixels")),
    "invalid_time_base": (frame(0, 0, "y0"), DecodedFrame(1, 0, 2, 1, 1, "y1", b"pixels")),
    "missing_tie_evidence": (DecodedFrame(0, 1, 2, None, None, None, b"pixels"),),
    "no_coverage": (frame(8, 0, "far"),),
}


@pytest.mark.parametrize("scenario", sorted(PRODUCER_SCENARIOS))
def test_every_emitted_status_pair_is_in_the_frozen_vocabulary(scenario):
    rows = sample_targets(REV, PRODUCER_SCENARIOS[scenario], window_count=1, duration=8)
    assert rows
    pairs = status_pairs(rows)
    assert pairs <= FROZEN_PAIRS, (scenario, sorted(pairs - FROZEN_PAIRS))
    for row in rows:
        assert row.pts_status in FROZEN_PTS_STATUS, (scenario, row.pts_status)
        assert row.coverage_status in FROZEN_COVERAGE_STATUS, (scenario, row.coverage_status)
        assert row.pts_status not in REMOVED_STATUS_NAMES, (scenario, row.pts_status)
        assert row.coverage_status not in REMOVED_STATUS_NAMES, (scenario, row.coverage_status)


def test_producer_never_emits_a_removed_status_name_across_every_scenario():
    for name, frames in PRODUCER_SCENARIOS.items():
        for row in sample_targets(REV, frames, window_count=1, duration=8):
            assert row.pts_status not in REMOVED_STATUS_NAMES, (name, row.pts_status)
            assert row.coverage_status not in REMOVED_STATUS_NAMES, (name, row.coverage_status)


def test_selected_is_the_only_successful_coverage_status():
    """No row may report success under any other name, and SELECTED implies VALID."""
    for frames in PRODUCER_SCENARIOS.values():
        for row in sample_targets(REV, frames, window_count=1, duration=8):
            if row.coverage_status == "SELECTED":
                assert row.pts_status == "VALID"
            elif row.pts_status == "VALID":
                pytest.fail(f"VALID row {row.target_id} is not SELECTED: {row.coverage_status}")


# ---------------------------------------------------------------------------
# Approved honest mapping of every widened condition.
# ---------------------------------------------------------------------------

def test_monotone_covering_sequence_is_valid_selected():
    rows = sample_targets(REV, tuple(frame(tick, tick, f"f{tick}") for tick in range(8)), window_count=1)
    assert status_pairs(rows) == {("VALID", "SELECTED")}
    assert [row.tick for row in rows] == list(range(8))
    assert target_conservation(rows)


def test_current_succeeded_coverage_status_maps_to_selected():
    # `SUCCEEDED` -> `SELECTED`; the target really did succeed and must not be FAILED.
    rows = sample_targets(REV, (frame(0, 0, "f0"),), window_count=1)
    assert (rows[0].pts_status, rows[0].coverage_status) == ("VALID", "SELECTED")
    assert ("SUCCEEDED", "SUCCEEDED") not in status_pairs(rows)


def test_non_monotone_covering_sequence_is_non_monotone_failed():
    # Presentation order 0, 3, 1 half-seconds is globally strictly decreasing, so
    # NO row may remain VALID/SELECTED (design 9.2 global precedence, V2-004).
    # Before that rule, only ticks 0 and 1 failed: ticks whose satisfying set did
    # not contain the inverted f1 stayed SELECTED.
    rows = sample_targets(REV, (frame(0, 0, "f0"), frame(3, 1, "f3"), frame(1, 2, "f1")), window_count=1)
    pairs = status_pairs(rows)
    assert ("NON_MONOTONE", "FAILED") in pairs, sorted(pairs)
    assert ("VALID", "SELECTED") not in pairs, sorted(pairs)
    # Ticks 0 and 1 are covered by f3 first and then by the smaller f1.
    assert [row.pts_status for row in rows[:2]] == ["NON_MONOTONE", "NON_MONOTONE"]
    assert [row.coverage_status for row in rows[:2]] == ["FAILED", "FAILED"]
    # Ticks 2 and 3 can only be covered by f3, but the whole observed sequence
    # is non-monotone, so their success claim is refused too.
    assert [row.pts_status for row in rows[2:4]] == ["NON_MONOTONE"] * 2
    assert [row.coverage_status for row in rows[2:4]] == ["FAILED"] * 2
    assert all(row.pts_status == "OUT_OF_RANGE" for row in rows[4:])


def test_strictly_decreasing_candidates_are_non_monotone_failed():
    # Frames at 0.0s, 2.0s and 1.5s: the whole presentation sequence is strictly
    # decreasing, so every target that would otherwise be covered fails closed,
    # including tick 4 whose own satisfying set held only the 2.0s frame.
    rows = sample_targets(REV, (frame(0, 0, "s0"), frame(4, 1, "s4"), frame(3, 2, "s3")), window_count=1)
    assert [row.pts_status for row in rows[:5]] == ["NON_MONOTONE"] * 5, [r.pts_status for r in rows]
    assert [row.coverage_status for row in rows[:5]] == ["FAILED"] * 5
    assert ("VALID", "SELECTED") not in status_pairs(rows), sorted(status_pairs(rows))
    # Ticks 5..7 are unreachable by either 1.5s/2.0s frame, so no selection was
    # ever improvable there and the honest no-coverage state is preserved.
    assert all(row.pts_status == "OUT_OF_RANGE" for row in rows[5:])


def test_duplicate_pts_is_acceptable_and_not_reported_as_non_monotone():
    """Documented decision: equal PTS in presentation order is NON-DECREASING.

    A re-presentation of the same instant is a duplicate, not a backwards step,
    so duplicates stay VALID/SELECTED and are surfaced through
    `duplicate_reason` / the tie-evidence rule instead of a false non-monotone
    failure.  Only a strict decrease (next < previous) is NON_MONOTONE.
    """
    rows = sample_targets(REV, (frame(0, 0, "d0"), frame(0, 1, "d1"), frame(5, 2, "d2")), window_count=1)
    assert ("NON_MONOTONE", "FAILED") not in status_pairs(rows)
    assert rows[0].coverage_status == "SELECTED"
    assert rows[0].selected_frame_id == "d0"  # first presentation-order frame wins
    assert [row.pts_status for row in rows[:4]] == ["VALID"] * 4
    assert [row.selected_frame_id for row in rows[:4]] == ["d0", "d2", "d2", "d2"]
    # The equal-PTS pair is still surfaced as a duplicate selection, not as
    # non-monotone timing.
    only_d0 = sample_targets(REV, (frame(0, 0, "d0"), frame(0, 1, "d0")), window_count=1)
    assert all(row.duplicate_reason == "REPEATED_SOURCE_FRAME" for row in only_d0 if row.coverage_status == "SELECTED")
    assert ("NON_MONOTONE", "FAILED") not in status_pairs(only_d0)


def test_missing_pts_is_missing_failed():
    # Uncovered targets in a sequence that contains an absent-PTS frame are
    # MISSING: the PTS evidence needed to place them is absent, so it is never a
    # success.  (Absent evidence outranks "no frame landed in this interval".)
    frames = (frame(0, 0, "m0"), DecodedFrame(None, 1, 2, 1, 1, "m1", b"pixels"))
    rows = sample_targets(REV, frames, window_count=1)
    pairs = status_pairs(rows)
    assert ("MISSING", "FAILED") in pairs, sorted(pairs)
    assert ("VALID", "SELECTED") in pairs, sorted(pairs)
    assert all(row.coverage_status != "SELECTED" for row in rows if row.pts_status == "MISSING")


def test_missing_pts_only_sequence_is_missing_failed():
    rows = sample_targets(REV, (DecodedFrame(None, 1, 2, 0, 0, "u0", b"pixels"),), window_count=1)
    assert status_pairs(rows) == {("MISSING", "FAILED")}


def test_mixed_timebase_is_ambiguous_failed():
    frames = (frame(0, 0, "x0"), DecodedFrame(1, 1, 3, 1, 1, "x1", b"pixels"))
    rows = sample_targets(REV, frames, window_count=1)
    assert status_pairs(rows) == {("AMBIGUOUS", "FAILED")}


def test_missing_tie_evidence_is_ambiguous_failed():
    # The only frame that could satisfy any target carries no tie evidence, so
    # every target whose selection it would have decided is AMBIGUOUS; the
    # targets it cannot reach at all stay OUT_OF_RANGE.
    rows = sample_targets(REV, (DecodedFrame(0, 1, 2, None, None, None, b"pixels"),), window_count=1)
    assert status_pairs(rows) == {("AMBIGUOUS", "FAILED"), ("OUT_OF_RANGE", "FAILED")}


def test_no_coverage_is_out_of_range_failed():
    # A single frame at 4s is exactly at the half-open window end, so no source
    # PTS lands inside any target interval.
    rows = sample_targets(REV, (frame(8, 0, "far"),), window_count=1, duration=8, origin_pts_ticks=0)
    assert status_pairs(rows) == {("OUT_OF_RANGE", "FAILED")}


def test_every_failed_target_stays_failed_under_the_new_names():
    for frames in PRODUCER_SCENARIOS.values():
        for row in sample_targets(REV, frames, window_count=1, duration=8):
            if row.pts_status != "VALID":
                assert row.coverage_status == "FAILED", (row.pts_status, row.coverage_status)


# ---------------------------------------------------------------------------
# I-R3 V1-002 amendment: the identity-less selected row must validate.
# ---------------------------------------------------------------------------


def identityless_selected_row():
    """A selected frame with a decoder ordinal but no frame identity at all."""
    decoded = DecodedFrame(0, 1, 25, 7, 3, None, b"", dts_ticks=0, frame_index=0)
    return sample_targets(REV, (decoded,), window_count=1)[0]


def test_identityless_selected_row_is_valid_selected():
    row = identityless_selected_row()
    assert (row.pts_status, row.coverage_status) == ("VALID", "SELECTED")
    assert row.normalized_pts is not None
    assert row.selected_frame_id is None
    assert row.mapping_ref is None


def test_identityless_selected_row_validates_against_the_schema(verifier, schema):
    errors = verifier.validate_instance(
        envelope(identityless_selected_row()), schema, schema_name="window_sample_manifest.jsonl"
    )
    assert errors == []


def test_mapping_ref_still_requires_normalized_pts(verifier, schema):
    """The `mapping_ref => normalized_pts` direction stays in force."""
    payload = dict(envelope(identityless_selected_row())["payload"])
    payload["mapping_ref"] = "rev_1-f0"
    payload.pop("normalized_pts")
    errors = verifier.validate_instance(envelope_from_payload(payload), schema)
    assert any("normalized_pts" in error and "required" in error for error in errors), errors


def envelope_from_payload(payload: dict) -> dict:
    return {
        "record_id": payload["target_id"],
        "record_type": "sample_target",
        "record_schema_version": "gate0.v1",
        "record_digest": DIGEST,
        "payload": payload,
    }


def test_frame_identity_still_requires_mapping_ref(verifier, schema):
    """A row that does carry frame identity must still reference it."""
    row = sample_targets(REV, (frame(0, 0, "f0"),), window_count=1)[0]
    payload = dict(row.to_dict())
    payload.pop("mapping_ref")
    errors = verifier.validate_instance(envelope_from_payload(payload), schema)
    assert any("mapping_ref" in error and "required" in error for error in errors), errors


# ---------------------------------------------------------------------------
# V3-001 - the row the producer emits must carry the reference its own schema
# requires whenever EITHER frame identity is present.
# ---------------------------------------------------------------------------


def source_identity_only_selected_row():
    """A selected frame whose identity is observable only as `source_frame_identity`.

    `DecodedFrame.__post_init__` copies `selected_frame_id` into
    `source_frame_identity`, but never the reverse: a caller that supplies only
    `source_frame_identity` leaves `selected_frame_id` as ``None``.  The amended
    schema's `allOf[1]` still demands `mapping_ref` for that row, so deriving the
    reference from `selected_frame_id` alone produced a row the producer's own
    verifier necessarily refused.
    """
    decoded = DecodedFrame(0, 1, 25, 7, 3, None, None, source_frame_identity="frame_alpha")
    return sample_targets(REV, (decoded,), window_count=1)[0]


def test_source_identity_only_selected_row_carries_a_mapping_ref():
    row = source_identity_only_selected_row()
    assert (row.pts_status, row.coverage_status) == ("VALID", "SELECTED")
    assert row.selected_frame_id is None
    assert row.source_frame_identity == "frame_alpha"
    assert row.mapping_ref is not None
    assert row.to_dict()["mapping_ref"] == row.mapping_ref


def test_source_identity_only_selected_row_validates_against_the_schema(verifier, schema):
    errors = verifier.validate_instance(
        envelope(source_identity_only_selected_row()), schema, schema_name="window_sample_manifest.jsonl"
    )
    assert errors == [], errors


def test_identityless_selected_row_keeps_an_absent_mapping_ref():
    """The genuinely identity-less case must not gain a fabricated reference."""
    row = identityless_selected_row()
    assert row.selected_frame_id is None and row.source_frame_identity is None
    assert row.mapping_ref is None
    assert "mapping_ref" not in row.to_dict()


# ---------------------------------------------------------------------------
# V2-005 - the removed producer vocabulary may not survive in the verifier.
# ---------------------------------------------------------------------------

# `SUCCEEDED` is deliberately excluded: it legitimately remains in the distinct
# stage/run/representation status namespaces.
REMOVED_PRODUCER_VOCABULARY = ("MIXED_TIME_BASE", "MISSING_TIE_EVIDENCE", "MISSING_PTS", "NO_COVERAGE")


def test_verifier_source_uses_no_removed_producer_vocabulary():
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    survivors = [name for name in REMOVED_PRODUCER_VOCABULARY if name in source]
    assert survivors == [], survivors


def test_normalized_selected_row_with_identity_validates(verifier, schema):
    row = sample_targets(REV, (frame(0, 0, "f0"),), window_count=1)[0]
    errors = verifier.validate_instance(envelope(row), schema, schema_name="window_sample_manifest.jsonl")
    assert errors == []


# ---------------------------------------------------------------------------
# Frozen numerics are untouched by the status repair.
# ---------------------------------------------------------------------------

def test_approved_mapping_does_not_move_wire_numerics():
    rows = sample_targets(REV, (frame(0, 0, "f0"), frame(2, 1, "f2"), frame(4, 2, "f4")), window_count=1)
    assert [row.tick for row in rows] == list(range(8))
    assert [row.target_offset for row in rows[:3]] == [Rational(0, 1), Rational(1, 2), Rational(1, 1)]
    assert rows[0].raw_pts == {"ticks": 0, "time_base_num": 1, "time_base_den": 2}
    assert rows[0].normalized_pts == Rational(0, 1)
    assert rows[1].normalized_pts == Rational(1, 1)
    assert rows[1].selected_frame_id == "f2"


# ---------------------------------------------------------------------------
# V2-004 / design 9.2 - WHOLE-OBSERVED-SEQUENCE presentation monotonicity.
#
# The per-target rule above only sees the frames that satisfy ONE target
# interval.  An inversion whose two sides land in different windows is
# therefore invisible to it: for a single declared time base a frame in window
# 1 (absolute PTS in [4,8)) is never comparable, by any one target, with a
# later-presented frame in window 0 (absolute PTS in [0,4)).  Design 9.2
# closes that hole at the producer boundary: if the whole observed presentation
# sequence contains a strict decrease, no sampling row may remain
# VALID/SELECTED.  The rule is presentation-PTS-only, exact-rational-only, and
# refuses to invent a comparison for a mixed time base.
# ---------------------------------------------------------------------------


def second_frame(pts: int | None, ordinal: int, identity: str | None = None, **kwargs) -> DecodedFrame:
    """Frame on a 1/1 time base, i.e. raw ticks are whole seconds."""
    return DecodedFrame(pts, 1, 1, ordinal, ordinal, identity, b"pixels", **kwargs)


def test_cross_window_presentation_regression_fails_closed():
    """Presentation PTS 0,1,2,3,4,5,6,7,3 on a whole-second base.

    The ``7`` is a window-1 frame and the final, backwards ``3`` is a window-0
    frame, so no target interval observes both sides of the inversion.  The
    whole-sequence check must still fail the affected output closed.
    """
    ticks = (0, 1, 2, 3, 4, 5, 6, 7, 3)
    frames = tuple(second_frame(tick, ordinal, f"w{ordinal}") for ordinal, tick in enumerate(ticks))
    rows = sample_targets(REV, frames, window_count=2)
    pairs = status_pairs(rows)
    assert ("NON_MONOTONE", "FAILED") in pairs, sorted(pairs)
    assert not all(row.coverage_status == "SELECTED" for row in rows)
    # The global fact removes every success claim, not just the inverted pair's.
    assert ("VALID", "SELECTED") not in pairs, sorted(pairs)


def test_fully_covered_cross_window_regression_cannot_remain_all_selected():
    """The exact V2-004 projection: every row VALID/SELECTED before the fix.

    Ticks 0..15 on the 1/2s base cover both windows completely, and the final
    frame repeats tick 7 (3.5s, window 0) after tick 15 (7.5s, window 1).  The
    sequence is globally strictly decreasing, yet no per-target interval sees
    both sides, so the pre-fix producer emitted 16/16 VALID/SELECTED.
    """
    frames = tuple(frame(tick, tick, f"c{tick}") for tick in range(16)) + (frame(7, 16, "c_back"),)
    rows = sample_targets(REV, frames, window_count=2)
    assert len(rows) == 16
    assert status_pairs(rows) == {("NON_MONOTONE", "FAILED")}, sorted(status_pairs(rows))
    assert all(row.coverage_status == "FAILED" for row in rows)
    # Conservation and row count are untouched by the status projection.
    assert target_conservation(rows, planned=16)
    assert [row.tick for row in rows] == list(range(8)) * 2


def test_within_window_presentation_regression_still_fails_closed():
    """The already-fixed single-window case must stay failed closed."""
    rows = sample_targets(REV, (frame(0, 0, "n0"), frame(3, 1, "n3"), frame(1, 2, "n1")), window_count=1)
    pairs = status_pairs(rows)
    assert ("NON_MONOTONE", "FAILED") in pairs, sorted(pairs)
    assert ("VALID", "SELECTED") not in pairs, sorted(pairs)


def test_duplicate_pts_without_strict_decrease_is_not_non_monotone():
    """Equal PTS is a re-presentation, never a backwards step."""
    rows = sample_targets(REV, (frame(0, 0, "d0"), frame(0, 1, "d1"), frame(4, 2, "d4"), frame(4, 3, "d4b"), frame(8, 4, "d8")), window_count=1)
    assert ("NON_MONOTONE", "FAILED") not in status_pairs(rows), sorted(status_pairs(rows))
    assert ("VALID", "SELECTED") in status_pairs(rows)
    only_duplicates = sample_targets(REV, (frame(0, 0, "e0"), frame(0, 1, "e1")), window_count=1)
    assert ("NON_MONOTONE", "FAILED") not in status_pairs(only_duplicates)


def test_monotone_vfr_rational_pts_remains_valid():
    """Irregular rational presentation spacing is monotone, not non-monotone."""
    ticks = (0, 2, 5, 8, 11, 15, 18, 21, 23)
    frames = tuple(DecodedFrame(tick, 1, 6, ordinal, ordinal, f"v{ordinal}", b"pixels") for ordinal, tick in enumerate(ticks))
    rows = sample_targets(REV, frames, window_count=1)
    assert status_pairs(rows) == {("VALID", "SELECTED")}, sorted(status_pairs(rows))
    assert [row.tick for row in rows] == list(range(8))


def test_decode_order_inversion_with_monotone_presentation_pts_remains_valid():
    """DTS/decode-order inversion alone is NOT presentation non-monotonicity."""
    frames = tuple(
        frame(tick, tick, f"b{tick}", dts_ticks=10 - tick, frame_index=tick)
        for tick in range(8)
    )
    rows = sample_targets(REV, frames, window_count=1)
    assert status_pairs(rows) == {("VALID", "SELECTED")}, sorted(status_pairs(rows))
    assert [row.dts_ticks for row in rows] == list(range(10, 2, -1))
    assert [row.presentation_order for row in rows] == list(range(8))


def test_missing_pts_does_not_erase_an_observable_strict_decrease():
    """An absent-PTS frame must not mask a decrease visible among real PTS.

    Presentation PTS 0, 1, 4, <absent>, 3: the ``4`` is a window-1 frame and
    the final ``3`` a window-0 frame, so the observable decrease is independent
    of the absent frame.  Selection claims may not survive it, while genuinely
    uncovered targets keep the honest MISSING evidence state.
    """
    frames = (
        second_frame(0, 0, "p0"),
        second_frame(1, 1, "p1"),
        second_frame(4, 2, "p4"),
        DecodedFrame(None, 1, 1, 3, 3, "p_none", b"pixels"),
        second_frame(3, 4, "p3"),
    )
    rows = sample_targets(REV, frames, window_count=2)
    pairs = status_pairs(rows)
    assert ("NON_MONOTONE", "FAILED") in pairs, sorted(pairs)
    assert ("VALID", "SELECTED") not in pairs, sorted(pairs)
    assert ("MISSING", "FAILED") in pairs, sorted(pairs)


def test_mixed_time_base_stays_ambiguous_not_a_fabricated_global_comparison():
    """Two declared time bases: refuse honestly, never compare across them."""
    decreasing_raw = (DecodedFrame(3, 1, 2, 0, 0, "m0", b"pixels"), DecodedFrame(1, 1, 3, 1, 1, "m1", b"pixels"))
    increasing_raw = (DecodedFrame(1, 1, 2, 0, 0, "n0", b"pixels"), DecodedFrame(3, 1, 3, 1, 1, "n1", b"pixels"))
    for frames in (decreasing_raw, increasing_raw):
        rows = sample_targets(REV, frames, window_count=2)
        assert status_pairs(rows) == {("AMBIGUOUS", "FAILED")}, sorted(status_pairs(rows))


# ---------------------------------------------------------------------------
# F-TEMPORAL-001: an invalid (non-positive) time base is unresolvable, not
# "no source PTS in this interval".  The binding clause is "mixed/invalid
# timebase stays honestly AMBIGUOUS/FAILED"; the invalid half was previously
# reported as OUT_OF_RANGE while sibling rows still claimed VALID/SELECTED.
# ---------------------------------------------------------------------------

INVALID_TIME_BASES = (
    pytest.param(0, 2, id="zero_numerator"),
    pytest.param(1, 0, id="zero_denominator"),
    pytest.param(-1, 2, id="negative_numerator"),
    pytest.param(1, -2, id="negative_denominator"),
)


def invalid_time_base_frame(num: int, den: int, ordinal: int) -> DecodedFrame:
    """A frame that DO carry a PTS but declares an unresolvable time base."""
    return DecodedFrame(ordinal, num, den, ordinal, ordinal, f"i{ordinal}", b"pixels")


@pytest.mark.parametrize(("num", "den"), INVALID_TIME_BASES)
def test_invalid_time_base_alone_is_ambiguous_failed_not_out_of_range(num, den):
    """An unresolvable declared basis is AMBIGUOUS, never "no PTS here"."""
    rows = sample_targets(REV, (invalid_time_base_frame(num, den, 0),), window_count=1)
    pairs = status_pairs(rows)
    assert pairs == {("AMBIGUOUS", "FAILED")}, sorted(pairs)
    assert ("OUT_OF_RANGE", "FAILED") not in pairs, sorted(pairs)


@pytest.mark.parametrize(("num", "den"), INVALID_TIME_BASES)
@pytest.mark.parametrize("invalid_first", [False, True], ids=["valid_then_invalid", "invalid_then_valid"])
def test_invalid_time_base_leaves_no_sibling_row_valid_selected(num, den, invalid_first):
    """Once a frame's presentation basis is unresolvable, no row may claim a selection.

    The invalid-basis frame is excluded from the numeric candidates (no
    comparison may be fabricated across it), but its presence must still make
    the affected result honestly AMBIGUOUS/FAILED instead of silently dropping
    it while a sibling row reports VALID/SELECTED.
    """
    valid = frame(0, 0, "v0")
    invalid = invalid_time_base_frame(num, den, 1)
    frames = (invalid, valid) if invalid_first else (valid, invalid)
    rows = sample_targets(REV, frames, window_count=1, duration=8)
    pairs = status_pairs(rows)
    assert pairs == {("AMBIGUOUS", "FAILED")}, sorted(pairs)
    assert ("VALID", "SELECTED") not in pairs, sorted(pairs)
    assert ("OUT_OF_RANGE", "FAILED") not in pairs, sorted(pairs)
    assert all(row.coverage_status == "FAILED" for row in rows)
    assert target_conservation(rows)
