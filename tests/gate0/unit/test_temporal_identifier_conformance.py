"""GAP-I-003: sample-target identifiers must satisfy the frozen opaque-id contract.

`sample_targets` writes `target_id`, `window_id`, `interval_id` and
`mapping_ref` into `window_sample_manifest.jsonl`, whose records are consumed by
`gate0.contracts.validator.validate_artifact_set` (target_id via `_id`) and by
`schemas/gate0/window_sample_manifest.json` (all four fields carry the frozen
opaque-id pattern).  These tests exercise the producer against that contract
without modifying the frozen validator or schemas.

Lane R4 adds the GAP-I-003 residuals: a missing frame identity must not be
encoded as `_x00004eone` (F4-009), a caller-supplied `interval_id` must fail
closed by name (F4-010), and the separator-escape injectivity tests must catch a
non-injective `_encode_component` (F1/F2).
"""
from __future__ import annotations

import itertools
import json
import re
from pathlib import Path

import pytest

from gate0.adapters.decoder import DecodedFrame
from gate0.contracts.validator import _id
from gate0.inventory import RevisionRef
from gate0.temporal import IdentifierContractError, _opaque_id, sample_targets

REV = RevisionRef("rev_1", "content_1", "synthetic", 0, "config")
SCHEMA_PATH = Path(__file__).parents[3] / "schemas" / "gate0" / "window_sample_manifest.json"
HEX32 = re.compile(r"[0-9a-f]{32}")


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
    frames = [frame(0, 0, "f0"), frame(3, 1, "f3"), frame(8, 2, "f8")]
    rows = sample_targets(REV, frames, window_count=1)
    assert [row.tick for row in rows] == list(range(8))
    # First satisfying frame in presentation order: tick 1 is satisfied only by
    # the 1.5s frame, and the 4.0s frame is excluded by the half-open end.
    assert [row.selected_frame_id for row in rows[:4]] == ["f0", "f3", "f3", "f3"]
    assert [row.coverage_status for row in rows[:4]] == ["SELECTED"] * 4
    assert all(row.coverage_status == "FAILED" and row.pts_status == "OUT_OF_RANGE" for row in rows[4:])


def test_window_end_is_exclusive_for_frames_and_targets():
    # 8 half-ticks on the 1/2 time base is exactly the window end (4s), which
    # the half-open predicate must exclude for every target tick.  The origin is
    # pinned so this frame is the only candidate and lands at exactly 4s.
    rows = sample_targets(REV, [frame(8, 0, "f_at_end")], window_count=1, duration=8, origin_pts_ticks=0)
    assert all(row.selected_frame_id is None for row in rows)
    assert all(row.coverage_status == "FAILED" and row.pts_status == "OUT_OF_RANGE" for row in rows)


def test_window_start_is_inclusive():
    rows = sample_targets(REV, [frame(0, 0, "f0")], window_count=1)
    assert rows[0].coverage_status == "SELECTED"
    assert rows[0].selected_frame_id == "f0"
    assert all(row.coverage_status == "FAILED" for row in rows[1:])


def test_target_lower_bound_is_inclusive():
    # Target tick 7 is 7/2 == 3.5s; a frame exactly at 3.5s satisfies r >= target.
    frames = [frame(0, 0, "f0"), frame(7, 1, "f_at_lower_bound")]
    rows = sample_targets(REV, frames, window_count=1)
    assert rows[7].coverage_status == "SELECTED"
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


# ---------------------------------------------------------------------------
# Lane R4 residuals of GAP-I-003 (falsification F4-009 / F4-010 / F4-011).
# ---------------------------------------------------------------------------

# A selected frame that carries no identity at all.  `decoder_ordinal` alone
# satisfies the existing tie-evidence guard, so the frame IS selected while
# `selected_frame_id` and (through `DecodedFrame.__post_init__`) the derived
# `source_frame_identity` both stay `None`.
def identityless_frame(*, pts: int = 0, ordinal: int = 7) -> DecodedFrame:
    return DecodedFrame(pts, 1, 25, ordinal, 3, None, b"", dts_ticks=0, frame_index=0)


def test_a_selected_frame_without_identity_is_reachable():
    """Proves the F4-009 scenario is LIVE, not a latent construction."""
    rows = sample_targets(REV, [identityless_frame()], window_count=1)
    row = rows[0]
    assert row.coverage_status == "SELECTED"
    assert row.pts_status == "VALID"
    assert row.selected_frame_id is None
    assert row.source_frame_identity is None
    assert row.normalized_pts is not None


def test_mapping_ref_is_absent_when_the_selected_frame_has_no_identity():
    """F4-009: a missing identity must never be encoded as if it were real."""
    row = sample_targets(REV, [identityless_frame()], window_count=1)[0]
    assert row.mapping_ref is None
    assert "mapping_ref" not in row.to_dict()


def test_no_produced_identifier_encodes_the_literal_text_none():
    encoded_none = "_x00004eone"  # _encode_component("None")
    for pts in (None, 0, 5):
        frames = [identityless_frame(pts=0 if pts is None else pts)]
        row = sample_targets(REV, frames, window_count=1)[0]
        for value in row.to_dict().values():
            assert not isinstance(value, str) or encoded_none not in value, value


def test_mapping_ref_still_references_the_selected_frame_when_an_identity_is_present():
    def succeeded_refs(frame_id: str) -> set[str | None]:
        rows = sample_targets(REV, [frame(0, 0, frame_id)], window_count=1)
        return {row.mapping_ref for row in rows if row.coverage_status == "SELECTED"}

    refs = succeeded_refs("f0")
    assert len(refs) == 1 and None not in refs
    ref = refs.pop()
    assert _id(ref, "mapping_ref") == ref
    other = succeeded_refs("f1").pop()
    assert other is not None and other != ref


INVALID_INTERVAL_IDS = (
    "interval:0",  # the F4-010 colon form
    "Interval_0",  # uppercase
    "",  # empty
    " interval_0",
    "interval_0 ",
    "interval.0",
    "interval/0",
    "interval_0\n",  # Python `$` would match before this; fullmatch must not
    "-interval_0",
    "_interval_0",
    "\u0131nterval_0",  # dotless i is outside the ASCII alphabet
    "a" * 129,  # one character past the frozen 128 bound
)

VALID_INTERVAL_IDS = (
    "interval_0",
    "interval-1",
    "interval__2",
    "i",
    "0",
    "a" * 128,
    "id_" + "0" * 32,  # a value that already looks like the sha256 fallback form
)


@pytest.mark.parametrize("value", INVALID_INTERVAL_IDS)
def test_invalid_interval_id_is_rejected_with_a_named_error(value):
    """F4-010: fail closed at the boundary instead of emitting an invalid row."""
    with pytest.raises(IdentifierContractError) as excinfo:
        sample_targets(REV, [frame(0, 0, "f0")], window_count=1, interval_id=value)
    assert "interval_id" in str(excinfo.value)


def test_interval_id_is_validated_at_the_boundary_before_any_row_is_built():
    with pytest.raises(IdentifierContractError):
        sample_targets(REV, (), window_count=0, interval_id="interval:0")


def test_non_string_interval_id_is_rejected_with_the_same_named_error():
    with pytest.raises(IdentifierContractError):
        sample_targets(REV, [frame(0, 0, "f0")], window_count=1, interval_id=0)


def test_default_interval_id_is_unchanged():
    rows = sample_targets(REV, [frame(0, 0, "f0")], window_count=1)
    assert {row.interval_id for row in rows} == {"interval_0"}


@pytest.mark.parametrize("value", VALID_INTERVAL_IDS)
def test_valid_interval_ids_are_preserved_verbatim(value):
    rows = sample_targets(REV, [frame(0, 0, "f0")], window_count=1, interval_id=value)
    assert rows and {row.interval_id for row in rows} == {value}


@pytest.mark.parametrize("value", VALID_INTERVAL_IDS)
def test_every_produced_identifier_matches_the_frozen_pattern_for_valid_interval_ids(value):
    rows = sample_targets(REV, [frame(0, 0, "f0")], window_count=1, interval_id=value)
    for wire in (row.to_dict() for row in rows):
        for field in ("target_id", "window_id", "interval_id"):
            assert declared_pattern(field).fullmatch(wire[field]), (field, wire[field])
            assert _id(wire[field], field) == wire[field]
        if "mapping_ref" in wire:
            assert declared_pattern("mapping_ref").fullmatch(wire["mapping_ref"]), wire["mapping_ref"]
            assert _id(wire["mapping_ref"], "mapping_ref") == wire["mapping_ref"]


def test_identifiers_match_the_frozen_pattern_for_every_interval_id_state():
    """Both end states (present/absent mapping_ref) stay pattern-conformant."""
    wire_rows = [
        sample_targets(REV, [frame(0, 0, "f0")], window_count=1)[0].to_dict(),
        sample_targets(REV, [identityless_frame()], window_count=1)[0].to_dict(),
    ]
    assert "mapping_ref" in wire_rows[0] and "mapping_ref" not in wire_rows[1]
    for wire in wire_rows:
        for field, pattern in (("target_id", "target_id"), ("window_id", "window_id"), ("interval_id", "interval_id")):
            assert declared_pattern(pattern).fullmatch(wire[field]), (field, wire[field])


# --- Injectivity of the separator escape (F4-011 / F1 / F2) -----------------

ESCAPE_SENSITIVE_ALPHABET = (
    "", "a", "b", "c", "a-b", "b-c", "a_b", "b_c", "a:c", "b:c",
    "A", "\u00e9", "-", "_", "id_" + "0" * 32, "a" * 128,
)


def test_opaque_id_is_injective_over_escape_sensitive_components():
    """Non-injective escapes must collide here, not slip through.

    `("a-b", "c")` and `("a", "b-c")` both encode to `a-b-c` if `-` is not
    escaped, which is exactly the F1/F2 `_encode_component -> identity`
    mutation.  The alphabet also covers `_`, `:`, uppercase, non-ASCII, the
    empty component and a component that already looks like the fallback form.
    """
    seen: dict[str, tuple[str, ...]] = {}
    for left in ESCAPE_SENSITIVE_ALPHABET:
        for right in ESCAPE_SENSITIVE_ALPHABET:
            parts = (left, right)
            produced = _opaque_id(*parts)
            assert seen.setdefault(produced, parts) == parts, (produced, seen[produced], parts)
    assert len(seen) == len(ESCAPE_SENSITIVE_ALPHABET) ** 2


def test_mapping_refs_are_unique_across_hyphen_bearing_identities():
    """The end-to-end artifact surface for the same collision."""
    pairs = (
        ("a-b", "c"), ("a", "b-c"),
        ("a-b", "c-d"), ("a", "b-c-d"),
        ("a-b-c", "d"),
        ("rev-1", "f-0"), ("rev", "-1f-0"),
        ("", "a-b"), ("a", "b-"),
    )
    seen: dict[str, tuple[str, str]] = {}
    for revision_id, frame_id in pairs:
        revision = RevisionRef(revision_id, "content_1", "synthetic", 0, "config")
        rows = sample_targets(revision, [frame(0, 0, frame_id)], window_count=1)
        ref = rows[0].mapping_ref
        assert ref is not None

        assert seen.setdefault(ref, (revision_id, frame_id)) == (revision_id, frame_id), (ref, seen[ref], (revision_id, frame_id))
    assert len(seen) == len(pairs)


# --- Length bound and sha256 fallback --------------------------------------

def test_identifiers_remain_conformant_and_distinct_at_the_128_character_bound():
    at_bound = _opaque_id("r" * 64, "f" * 63)
    assert len(at_bound) == 128 and "-" in at_bound
    assert declared_pattern("target_id").fullmatch(at_bound)
    over_bound = _opaque_id("r" * 65, "f" * 63)
    assert over_bound.startswith("id_") and len(over_bound) == 35
    assert declared_pattern("target_id").fullmatch(over_bound)
    assert _id(over_bound, "target_id") == over_bound
    assert at_bound != over_bound


def test_sha256_fallback_ids_are_conformant_and_collision_free():
    seen: dict[str, tuple[str, ...]] = {}
    for length in range(60, 80):
        for suffix in ("a", "b"):
            parts = ("r" * 200, "f" * length + suffix)
            produced = _opaque_id(*parts)
            assert produced.startswith("id_") and len(produced) == 35
            assert declared_pattern("target_id").fullmatch(produced)
            assert seen.setdefault(produced, parts) == parts, (produced, seen[produced], parts)
    assert len(seen) == 40


def test_long_sample_target_identifiers_use_the_fallback_and_stay_distinct():
    revision_id = "r" * 128
    revision = RevisionRef(revision_id, "content_1", "synthetic", 0, "config")
    for frame_id in ("f0", "f1"):
        row = sample_targets(revision, [frame(0, 0, frame_id)], window_count=1)[0]
        assert row.target_id.startswith("id_")
        assert row.mapping_ref is not None and row.mapping_ref.startswith("id_")
        assert _id(row.target_id, "target_id") == row.target_id
        assert _id(row.mapping_ref, "mapping_ref") == row.mapping_ref


def test_fallback_ids_are_disjoint_from_direct_two_and_three_component_ids():
    """Direct arity >= 2 ids always carry the `-` join separator, while every
    sha256 fallback id is separator-free, so the two namespaces cannot collide
    for the arities `sample_targets` actually uses (2 and 3)."""
    components = ("", "a", "a-b", "a" * 200, "\u00e9")
    for arity in (2, 3):
        for combination in itertools.product(components, repeat=arity):
            produced = _opaque_id(*combination)
            if produced.startswith("id_") and len(produced) == 35 and HEX32.fullmatch(produced[3:]):
                continue
            assert "-" in produced, (combination, produced)
