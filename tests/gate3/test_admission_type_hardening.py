"""Exact-type admission hardening at the Gate-3 render and conformance boundaries (lane W12).

Repairs the falsification-verified MEDIUM_LOW/GAP findings of the F2 lane, all of which let a
DIFFERENTLY-TYPED or SELF-DECLARED value stand in for the exact checked value:

* F2-F1 -- the plan-scope allowlist compared with ``==``, so an in-process ``str`` SUBCLASS whose
  ``__eq__`` returns True was ADMITTED under a self-declared ``"real"`` scope and then stamped
  ``SYNTHETIC_FIXTURE``.  Admission must be TYPE-exact.
* F2-F2 -- ``placement_id`` was only key-checked and then ``str()``-coerced, so ``""``, ``None``,
  ``7``, ``7.0``, ``True`` and ``b"x"`` were admitted and became the mapping parents
  ``""``/``"None"``/``"7"``/...; duplicate INLINE ids were admitted (the same id twice in
  ``parents``); and ``render_synthetic`` validated no id at all.
* F2-F3 -- ``verify_rendered_interval_conformance`` used ``int(start)``/``int(end)``, silently
  TRUNCATING ``[(1024.9, 16384.9)]`` into a conforming 15360 (and accepting ``"1024"``).
* F2-F4 -- without ``source_presentation_pts_ticks`` the expected frame count came from the
  PRODUCER's own enumeration, so a 1-frame render of a 30-frame interval conformed.
* F2-F5 -- the adapter's mapping projection ``int()``-coerced segment ticks that
  ``_checked_placement`` refuses, so two seams of ONE admission disagreed about the input domain.

Every refusal assertion is paired with a guard-satisfying POSITIVE CONTROL in the same test body (or
a named sibling), so an always-raising or always-refusing implementation cannot pass this file.

Synthetic only: each fixture is a minimal in-temp-path ISO-BMFF byte string; no real, protected, or
archive media is read or written, and no render filter graph, alias guard, exit gate, or
non-overwrite guard is exercised differently from the predecessor lanes.
"""
import json
import pathlib

import pytest

from gate3 import functional_prototype as fp
from gate3 import render_adapter as ra

FIXTURE_BYTES = b"\x00\x00\x00\x08ftypisom" + b"W12-ADMISSION-PAYLOAD" * 3
SEGMENT = {"placement_id": "p1", "timeline_start_ticks": 1024, "timeline_end_ticks": 16384}

# The integrated chain's own F1/real coordinates: a 15360-timescale 30 fps source whose measured
# enumeration holds 30 frames inside [1024, 16384).
SRC_TIMESCALE = 15360
SRC_PTS = [1024 + 512 * i for i in range(30)]
SRC_INTERVALS = [(1024, 16384)]
CONFORMING = {"duration_ts": 15360, "media_timescale": 15360, "nb_frames": 30,
              "presentation_pts_ticks": [512 * i for i in range(30)],
              "source_presentation_pts_ticks": list(SRC_PTS)}


class _LyingScope(str):
    """A ``str`` subclass that claims equality with anything -- the F2-F1 attack shape."""

    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    __hash__ = str.__hash__


class _WrappingScope(str):
    """A ``str`` subclass that merely wraps the CORRECT scope string, overriding nothing."""


def _source(tmp_path, name="source.bin"):
    """A minimal synthetic ISO-BMFF fixture: the adapter's own checked source-byte admission."""
    path = tmp_path / name
    path.write_bytes(FIXTURE_BYTES)
    return path


def _plan(*, scope=ra.SYNTHETIC_SCOPE, segments=None):
    return {"plan_scope": scope,
            "placements": [dict(SEGMENT)] if segments is None else segments}


def _render(plan, out_path, **kwargs):
    return ra.SyntheticRenderAdapter().render(plan, out_path=str(out_path), **kwargs)


def _render_synthetic(source, out_path, placement):
    return ra.render_synthetic(source_path=source, out_path=out_path, placement=placement,
                               mapping_artifact_ref="map-w12", producer_attempt_id="w12-attempt")


def _refused(check):
    """A REFUSAL has happened; nothing conforming was certified and nothing was left unmeasured.

    ``verify_rendered_interval_conformance``'s locked contract (see the 31-parameter malformed-input
    lock in ``test_render_exit_gate_adversarial.py``) is a CLOSED refusal -- ``conforms`` False with a
    named reason -- rather than an exception, so this helper accepts either form of refusal; a
    conforming result is never a refusal.  It returns the closed result mapping (with the refusal
    fields available) so the caller can assert what was NOT computed.
    """
    try:
        result = check()
    except ValueError as exc:
        return {"conforms": False, "reason": str(exc), "raised": True}
    assert isinstance(result, dict), f"a refusal must be a result mapping: {result!r}"
    assert result["conforms"] is False, f"the input was certified as conforming: {result!r}"
    assert result["reason"], f"a closed refusal must carry a named reason: {result!r}"
    return result


def _conformance(measurement, intervals, *, timescale=SRC_TIMESCALE, **kwargs):
    return fp.verify_rendered_interval_conformance(measurement, intervals,
                                                   source_timescale=timescale, **kwargs)


# ==============================================================================================
# F2-F1 -- plan-scope admission must be TYPE-exact, not only value-equal
# ==============================================================================================

def test_plan_scope_admission_is_closed_over_str_subclasses(tmp_path):
    """F2-F1: a self-declared REAL scope cannot be admitted by a custom ``__eq__``.

    Positive control (same body): the exact builtin ``str`` scope renders, is stamped
    ``SYNTHETIC_FIXTURE`` and independently re-measures as a verified artifact.
    """
    liar = _LyingScope("real")
    # The attack is real: the plan really does serialize a self-declared REAL scope.
    assert json.loads(json.dumps({"plan_scope": liar}))["plan_scope"] == "real"
    assert liar == ra.SYNTHETIC_SCOPE, "the attack shape must compare equal, or it proves nothing"

    lie_out = tmp_path / "subclass-lie.bin"
    with pytest.raises(ValueError):
        _render(_plan(scope=liar), lie_out)
    assert not lie_out.exists(), "a refused admission must leave no output file"

    wrap = _WrappingScope(ra.SYNTHETIC_SCOPE)
    assert type(wrap) is not str and wrap == ra.SYNTHETIC_SCOPE
    wrap_out = tmp_path / "subclass-wrap.bin"
    with pytest.raises(ValueError):
        _render(_plan(scope=wrap), wrap_out)
    assert not wrap_out.exists(), "a str subclass is not the exactly-typed scope"

    control_out = tmp_path / "genuine-str.bin"
    control = _render(_plan(scope=ra.SYNTHETIC_SCOPE), control_out)
    assert control_out.is_file()
    assert control["artifact"]["scope"] == ra.SYNTHETIC_SCOPE
    assert ra.verify_rendered_output(control["artifact"]) is True


# ==============================================================================================
# F2-F2 -- placement identity: exactly-typed, non-empty, and unique
# ==============================================================================================

@pytest.mark.parametrize("label,placement_id", [
    ("empty_string", ""),
    ("none", None),
    ("int", 7),
    ("float", 7.0),
    ("bool", True),
    ("bytes", b"x"),
])
def test_inline_placement_id_must_be_an_exact_non_empty_string(tmp_path, label, placement_id):
    """F2-F2: attribution is BY ID, so a coerced ``str()`` of anything is not an attributable id.

    Positive control (same body): the exactly-typed id renders and appears exactly once in the
    mapping's ``parents`` projection.
    """
    segment = dict(SEGMENT, placement_id=placement_id)
    out = tmp_path / (label + ".bin")
    with pytest.raises(ValueError):
        _render(_plan(segments=[segment]), out)
    assert not out.exists(), "a refused admission must leave no output file"

    control = _render(_plan(), tmp_path / (label + ".control.bin"))
    assert control["mapping"].parents.count(SEGMENT["placement_id"]) == 1
    assert ra.verify_rendered_output(control["artifact"]) is True


def test_duplicate_inline_placement_id_is_refused_before_the_first_write(tmp_path):
    """F2-F2: the same id twice makes the mapping's parent projection ambiguous.

    The L4 record-resolution path already refuses a duplicate id; the INLINE segment set must fail
    closed the same way, and before the first filesystem write.

    Positive control (same body): two distinct ids render, each appearing exactly once.
    """
    duplicate = _plan(segments=[
        {"placement_id": "dup", "timeline_start_ticks": 0, "timeline_end_ticks": 10},
        {"placement_id": "dup", "timeline_start_ticks": 10, "timeline_end_ticks": 20}])
    out = tmp_path / "duplicate-inline.bin"
    with pytest.raises(ValueError):
        _render(duplicate, out)
    assert not out.exists(), "a refused admission must leave no output file"

    distinct = _plan(segments=[
        {"placement_id": "p1", "timeline_start_ticks": 0, "timeline_end_ticks": 10},
        {"placement_id": "p2", "timeline_start_ticks": 10, "timeline_end_ticks": 20}])
    control = _render(distinct, tmp_path / "distinct-inline.bin")
    assert control["mapping"].parents.count("p1") == 1
    assert control["mapping"].parents.count("p2") == 1
    assert ra.verify_rendered_output(control["artifact"]) is True


@pytest.mark.parametrize("label,placement", [
    ("id_key_absent", {"timeline_start_ticks": 0, "timeline_end_ticks": 10}),
    ("id_empty", {"placement_id": "", "timeline_start_ticks": 0, "timeline_end_ticks": 10}),
    ("id_none", {"placement_id": None, "timeline_start_ticks": 0, "timeline_end_ticks": 10}),
    ("id_int", {"placement_id": 7, "timeline_start_ticks": 0, "timeline_end_ticks": 10}),
])
def test_module_level_render_synthetic_requires_a_usable_placement_id(tmp_path, label, placement):
    """F2-F2: the module-level writer validated the interval but never the id.

    Refusal must be the canonical ``ValueError`` and must happen before any write.

    Positive control (same body): the checked placement renders and re-measures.
    """
    source = _source(tmp_path)
    out = tmp_path / (label + ".bin")
    with pytest.raises(ValueError):
        _render_synthetic(source, out, placement)
    assert not out.exists(), "a refused render must leave no output file"

    control = _render_synthetic(source, tmp_path / (label + ".control.bin"), dict(SEGMENT))
    assert pathlib.Path(control["path"]).is_file()
    assert ra.verify_rendered_output(control) is True


# ==============================================================================================
# F2-F5 -- one admission, one tick domain: no int() coercion at either seam
# ==============================================================================================

@pytest.mark.parametrize("label,value", [
    ("string_tick", "1024"),
    ("float_tick", 1024.0),
    ("bool_tick", True),
    ("numeric_string_end", "16384"),
])
def test_adapter_segment_ticks_must_be_exact_integers(tmp_path, label, value):
    """F2-F5: the projection must demand the same exact integer ``_checked_placement`` admits.

    Positive control (same body): the exact-integer segment renders and re-measures.
    """
    segment = dict(SEGMENT)
    segment["timeline_start_ticks" if label != "numeric_string_end" else "timeline_end_ticks"] = value
    out = tmp_path / (label + ".bin")
    with pytest.raises(ValueError):
        _render(_plan(segments=[segment]), out)
    assert not out.exists(), "a refused admission must leave no output file"

    control = _render(_plan(), tmp_path / (label + ".control.bin"))
    assert ra.verify_rendered_output(control["artifact"]) is True


def test_adapter_refuses_a_segment_without_exact_timeline_ticks_canonically(tmp_path):
    """F2-F5: a checked segment with no ``timeline_*_ticks`` is a ValueError, never a raw KeyError.

    ``_checked_placement`` accepts the minimal legacy ``start``/``end`` interval shape, but the
    mapping projection only owns the plan-segment ``timeline_*_ticks`` fields.  The projection must
    therefore refuse with the canonical checked error BEFORE the write instead of leaking a raw
    ``KeyError`` from the projection seam.

    Positive control (same body): the same plan with the exact integer ticks renders.
    """
    out = tmp_path / "legacy-shape.bin"
    with pytest.raises(ValueError):
        _render(_plan(segments=[{"placement_id": "p1", "start": 0, "end": 10}]), out)
    assert not out.exists(), "a refused admission must leave no output file"

    control = _render(_plan(), tmp_path / "legacy-shape.control.bin")
    assert ra.verify_rendered_output(control["artifact"]) is True


# ==============================================================================================
# F2-F3 -- conformance refuses every non-exact integer, with NO truncation
# ==============================================================================================

@pytest.mark.parametrize("label,intervals", [
    ("float_bounds", [(1024.9, 16384.9)]),
    ("float_end_only", [(1024, 16384.9)]),
    ("string_bounds", [("1024", "16384")]),
    ("bool_lower_bound", [(True, 16384)]),
])
def test_conformance_refuses_non_exact_interval_bounds(label, intervals):
    """F2-F3: ``int(1024.9) == 1024`` must never turn a fractional request into a conforming one.

    The refusal must not report a truncated expectation either: nothing was computed from the
    coerced bound.

    Positive control (same body): the exact integer form of the same request conforms.
    """
    refusal = _refused(lambda: _conformance(dict(CONFORMING), intervals))
    assert refusal.get("expected_duration_ticks") != 15360, "the float bound was truncated"
    assert refusal.get("expected_duration_ticks") is None, "a refused request computes no expectation"

    assert _conformance(dict(CONFORMING), SRC_INTERVALS)["conforms"] is True


@pytest.mark.parametrize("label,kwargs", [
    ("float_timescale", {"timescale": 15360.0}),
    ("string_timescale", {"timescale": "15360"}),
    ("bool_timescale", {"timescale": True}),
])
def test_conformance_refuses_non_exact_source_timescale(label, kwargs):
    """F2-F3: a timescale is an exact integer; a numeric string is not a timescale.

    Positive control (same body): the exact integer timescale conforms.
    """
    _refused(lambda: _conformance(dict(CONFORMING), SRC_INTERVALS, **kwargs))
    assert _conformance(dict(CONFORMING), SRC_INTERVALS)["conforms"] is True


@pytest.mark.parametrize("label,measurement", [
    ("float_frame_count", dict(CONFORMING, nb_frames=30.0)),
    ("string_frame_count", dict(CONFORMING, nb_frames="30")),
    ("float_duration", dict(CONFORMING, duration_ts=15360.0)),
    ("string_duration", dict(CONFORMING, duration_ts="15360")),
    ("float_media_timescale", dict(CONFORMING, media_timescale=15360.0)),
    ("string_media_timescale", dict(CONFORMING, media_timescale="15360")),
])
def test_conformance_refuses_non_exact_measurement_integers(label, measurement):
    """F2-F3: duration, timescale and frame count are exact integers, never parsed numerics.

    Positive control (same body): the all-integer measurement conforms.
    """
    _refused(lambda: _conformance(measurement, SRC_INTERVALS))
    assert _conformance(dict(CONFORMING), SRC_INTERVALS)["conforms"] is True


@pytest.mark.parametrize("label,pts", [
    ("float_tick", [0.0] + [512 * i for i in range(1, 30)]),
    ("string_tick", ["0"] + [512 * i for i in range(1, 30)]),
    ("bool_tick", [True] + [512 * i for i in range(1, 30)]),
])
def test_conformance_refuses_non_exact_ticks_in_the_enumeration(label, pts):
    """F2-F3: the produced PTS enumeration is an exact integer sequence, with no coercion.

    Positive control (same body): the exact integer enumeration conforms and binds.
    """
    result = _refused(lambda: _conformance(dict(CONFORMING, presentation_pts_ticks=pts), SRC_INTERVALS))
    if not result.get("raised"):
        assert "integer" in result["reason"], result["reason"]

    control = _conformance(dict(CONFORMING), SRC_INTERVALS)
    assert control["conforms"] is True
    assert control["frames_bind_to_source_pts"] is True


@pytest.mark.parametrize("label,source_pts", [
    ("float_source_tick", [1024.0] + SRC_PTS[1:]),
    ("string_source_tick", [str(SRC_PTS[0])] + SRC_PTS[1:]),
])
def test_conformance_refuses_non_exact_source_pts_enumeration(label, source_pts):
    """F2-F3: the source enumeration is exact ticks too, so a float tick cannot bind a frame count.

    Positive control (same body): the exact source enumeration conforms with the exact count.
    """
    _refused(lambda: _conformance(
        dict(CONFORMING, source_presentation_pts_ticks=source_pts), SRC_INTERVALS))

    control = _conformance(dict(CONFORMING), SRC_INTERVALS)
    assert control["conforms"] is True
    assert control["expected_frame_count"] == len(SRC_PTS)


# ==============================================================================================
# F2-F4 -- frame-count binding is fail-closed by default and only opt-in duration-only
# ==============================================================================================

def _producer_declared(nb_frames=1, pts=(0,), duration_ts=15360):
    return {"duration_ts": duration_ts, "media_timescale": 15360, "nb_frames": nb_frames,
            "presentation_pts_ticks": list(pts)}


def test_conformance_default_refuses_an_uncounted_frame_binding():
    """F2-F4: with no source enumeration the expected count is the PRODUCER's own, so the default
    must not certify it -- and must not fail with an opaque error either.

    Positive control (same body): the same measurement WITH the source enumeration conforms, so the
    refusal is about the missing binding evidence and not about the measurement's duration.
    """
    result = _conformance(_producer_declared(), SRC_INTERVALS)
    assert isinstance(result, dict)
    assert result["conforms"] is False
    assert result["duration_match"] is True, "the duration itself does bind exactly"
    assert result["reason"] and "source presentation PTS" in result["reason"], result["reason"]

    control = _conformance(dict(CONFORMING), SRC_INTERVALS)
    assert control["conforms"] is True


def test_conformance_opt_in_evaluates_duration_only():
    """F2-F4: the explicit opt-in releases the frame-count obligation, never silently.

    Positive control (same body): the opted-in call whose duration does NOT bind still refuses, so
    the opt-in is not a blanket bypass.
    """
    # The producer's own count is internally inconsistent (1 declared frame, 30 enumerated ticks):
    # if it gates the verdict, the opt-in did not evaluate duration-only.
    duration_only = _conformance(_producer_declared(pts=[512 * i for i in range(30)]), SRC_INTERVALS,
                                allow_producer_declared_frame_count=True)
    assert duration_only["duration_match"] is True
    assert duration_only["frame_count_match"] is False, "the producer count is still reported"
    assert duration_only["conforms"] is True, "the opt-in verdict must rest on duration alone"

    mismatch = _conformance(_producer_declared(duration_ts=15359), SRC_INTERVALS,
                            allow_producer_declared_frame_count=True)
    assert mismatch["conforms"] is False, "a duration that does not bind is still refused"


def test_conformance_with_the_source_enumeration_keeps_the_exact_count_behaviour():
    """F2-F4: when the source enumeration IS present the predecessor behaviour is unchanged."""
    one_frame = _producer_declared(pts=(0,), )
    one_frame["source_presentation_pts_ticks"] = list(SRC_PTS)
    result = _conformance(one_frame, SRC_INTERVALS)
    assert result["conforms"] is False
    assert result["expected_frame_count"] == 30
    assert result["rendered_frame_count"] == 1
    assert result["frame_count_match"] is False
    assert result["frames_bind_to_source_pts"] is False

    # Positive control: the exact 30-frame render with the source enumeration conforms.
    control = _conformance(dict(CONFORMING), SRC_INTERVALS)
    assert control["conforms"] is True
    assert control["frame_count_match"] is True
    assert control["frames_bind_to_source_pts"] is True
    assert control["expected_frame_count"] == 30
