"""Gate-3 harness render safety + produced-media interval conformance.

Two independent contract obligations are covered here.

**Source immutability at the harness render boundary.**  ``functional_prototype``
owns the only real ffmpeg media materialization in the Gate-3 harness
(``render_media_ffmpeg``) plus the two source generators.  All three were observed to
write with ``-y`` to a caller-supplied name and to perform no source/output identity
check, so an ``out_path`` that is a hard link or a symlink to the source physically
rewrites the source inode (probe: 3086 -> 1878 bytes).  ``SOURCE MEDIA IS IMMUTABLE``,
so every one of those seams must fail closed *before* any byte is written.

**Produced-media interval conformance (closes recorded limitation F-2).**  The chain
records ``rendered_measurement`` -- the measured timing of the media it actually
produced -- but nothing ever verified it against the source-native intervals the render
was asked for.  ``verify_rendered_interval_conformance`` binds the produced artifact
back to the requested exact rational interval set.  It compares
``Fraction(duration_ticks, rendered_timescale)`` against
``Fraction(end - start, source_timescale)`` and frame counts as exact integers; it never
compares floats and never multiplies seconds by a nominal FPS.

Synthetic-only: every source is generated locally in ``tmp_path`` with the real
``/opt/homebrew/bin/ffmpeg``.  No protected, archival, or provider media is touched, and
no network is used.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
from fractions import Fraction

import pytest

from gate3 import functional_prototype as fp

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

# Generated once per session: a real, locally decodable, CFR synthetic source.  30 fps at
# a 15360 media timescale means every presentation PTS is an exact integer tick.
SOURCE_RATE = 30
SOURCE_DURATION = 2.0
SOURCE_SIZE = "64x48"

pytestmark = pytest.mark.skipif(
    not (FFMPEG and FFPROBE), reason="local ffmpeg/ffprobe are required for harness render tests")


def _digest(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


@pytest.fixture(scope="session")
def synthetic_source(tmp_path_factory):
    """A real locally generated decodable source; never protected/archival media."""
    directory = tmp_path_factory.mktemp("w4-source")
    out = directory / "source.mp4"
    cmd = [FFMPEG, "-v", "error", "-y", "-f", "lavfi",
           "-i", f"testsrc2=size={SOURCE_SIZE}:rate={SOURCE_RATE}:duration={SOURCE_DURATION}",
           "-c:v", "libx264", "-bf", "0", "-pix_fmt", "yuv420p", "-g", "15", str(out)]
    r = subprocess.run(cmd, text=True, capture_output=True)
    assert r.returncode == 0, f"synthetic source generation failed: {r.stderr[-600:]}"
    assert out.is_file() and out.stat().st_size > 0
    return out


@pytest.fixture
def source_copy(synthetic_source, tmp_path):
    """A private copy per test so a destructive render cannot poison the session fixture."""
    out = tmp_path / "source.mp4"
    shutil.copyfile(synthetic_source, out)
    return out


def _measure(path):
    return fp.measure_source(str(path))


def _intervals_for(measurement, indices):
    return fp.select_intervals(measurement, indices)


def _link_or_skip(kind, target, link):
    """Create a symlink/hard link, skipping only when this filesystem refuses it."""
    try:
        if kind == "symlink":
            os.symlink(target, link)
        else:
            os.link(target, link)
    except (OSError, NotImplementedError) as exc:  # pragma: no cover - fs dependent
        pytest.skip(f"filesystem refuses {kind}: {exc}")


# --------------------------------------------------------------------------------------
# 1-4. render_media_ffmpeg must refuse an output that aliases the immutable source.
# --------------------------------------------------------------------------------------

def test_render_media_ffmpeg_refuses_output_equal_to_source(source_copy):
    source = source_copy
    measurement = _measure(source)
    intervals = _intervals_for(measurement, [(2, 32)])
    before = _digest(source)

    with pytest.raises(ValueError):
        fp.render_media_ffmpeg(source, source, intervals,
                               timescale=int(measurement["media_timescale"]))

    assert _digest(source) == before, "source bytes changed: immutable-source contract violated"


def test_render_media_ffmpeg_refuses_hardlink_alias_of_source(source_copy):
    source = source_copy
    hard = source.parent / "hardlinked-out.mp4"
    _link_or_skip("hardlink", source, hard)
    measurement = _measure(source)
    intervals = _intervals_for(measurement, [(2, 32)])
    before = _digest(source)

    with pytest.raises(ValueError):
        fp.render_media_ffmpeg(source, hard, intervals,
                               timescale=int(measurement["media_timescale"]))

    assert _digest(source) == before, "source bytes changed through the hard link"
    assert _digest(hard) == before


def test_render_media_ffmpeg_refuses_symlink_alias_of_source(source_copy):
    source = source_copy
    link = source.parent / "aliased-out.mp4"
    _link_or_skip("symlink", source, link)
    measurement = _measure(source)
    intervals = _intervals_for(measurement, [(2, 32)])
    before = _digest(source)

    with pytest.raises(ValueError):
        fp.render_media_ffmpeg(source, link, intervals,
                               timescale=int(measurement["media_timescale"]))

    assert link.is_symlink(), "the guard must not have replaced the symlink with a regular file"
    assert _digest(source) == before, "source bytes changed through the symlink"


def test_render_media_ffmpeg_renders_distinct_output_and_leaves_source_unchanged(source_copy,
                                                                                tmp_path):
    """Positive control: a distinct out_path still produces real decodable media."""
    source = source_copy
    measurement = _measure(source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])
    out = tmp_path / "out" / "rendered_media.mp4"
    before = _digest(source)

    rendered = fp.render_media_ffmpeg(source, out, intervals, timescale=source_timescale)

    assert pathlib.Path(rendered["path"]).is_file()
    assert rendered["byte_count"] > 0
    probe = fp.ffprobe_video(rendered["path"])
    assert probe["exit_code"] == 0, probe
    assert (probe["video_stream"] or {}).get("codec_type") == "video"
    assert rendered["production_eligible"] is False
    assert _digest(source) == before, "rendering to a distinct path must not touch the source"


# --------------------------------------------------------------------------------------
# 4b. The source generators must not truncate an existing file at the caller's name.
# --------------------------------------------------------------------------------------

def test_generate_real_synthetic_source_refuses_to_overwrite_existing_file(tmp_path):
    source = fp.generate_real_synthetic_source(tmp_path, name="source.mp4")
    before = _digest(source["path"])

    with pytest.raises(ValueError):
        fp.generate_real_synthetic_source(tmp_path, name="source.mp4")

    assert _digest(source["path"]) == before, "the existing file was truncated by -y"


def test_generate_recipe_source_refuses_to_overwrite_existing_file(tmp_path):
    source = fp.generate_recipe_source(tmp_path, "cfr_4s_shape", name="source.mp4")
    before = _digest(source["path"])

    with pytest.raises(ValueError):
        fp.generate_recipe_source(tmp_path, "vfr_nonuniform", name="source.mp4")

    assert _digest(source["path"]) == before, "the existing fixture was truncated"


def test_generate_recipe_source_refuses_output_that_is_its_source(tmp_path):
    """With an explicit source identity the guard is identity-based, not merely existence-based."""
    source = tmp_path / "source.mp4"
    source.write_bytes(b"\x00\x00\x00\x08ftypisom")
    before = _digest(source)

    with pytest.raises(ValueError):
        fp.generate_recipe_source(source.parent, "cfr_4s_shape", name="source.mp4",
                                  source_path=source)

    assert _digest(source) == before, "source bytes changed: immutable-source contract violated"


# --------------------------------------------------------------------------------------
# 5. verify_rendered_interval_conformance -- exact rationals, fail closed.
# --------------------------------------------------------------------------------------

def _as_rendered(measurement, intervals):
    """Project a measured source onto the fields a RENDERED measurement carries.

    ``parse_iso_bmff_timing`` reports a source as ``pts_ticks``/``media_timescale`` with no
    ``duration_ts`` and with source-domain PTS.  Produced media instead carries the container
    duration and a PTS enumeration rebased to zero by ``setpts=PTS-STARTPTS``: every requested
    interval's frames start again at 0 and the later intervals are offset by the spans before them,
    exactly as ``concat`` lays the segments out.
    """
    pts = list(measurement["pts_ticks"])
    rendered_pts, offset = [], 0
    for start, end in intervals:
        rendered_pts += [value - start + offset for value in pts if start <= value < end]
        offset += end - start
    return {"media_timescale": int(measurement["media_timescale"]),
            "duration_ts": sum(end - start for start, end in intervals),
            "nb_frames": len(rendered_pts),
            "presentation_pts_ticks": rendered_pts}


def _matching_rendered(measurement, intervals, source_timescale, *, frame_count=None):
    """A rendered measurement that encodes the exact requested interval sum and frame count."""
    rendered = _as_rendered(measurement, intervals)
    rendered["media_timescale"] = source_timescale
    rendered["source_presentation_pts_ticks"] = list(
        measurement.get("presentation_pts_ticks") or measurement.get("pts_ticks") or ())
    if frame_count is not None:
        rendered["nb_frames"] = frame_count
    return rendered


def _count_source_pts(measurement, intervals):
    """Presentation PTS values inside the requested HALF-OPEN source intervals."""
    pts = list(measurement.get("presentation_pts_ticks") or measurement.get("pts_ticks") or ())
    return sum(1 for value in pts
               if any(start <= value < end for start, end in intervals))


def test_conformance_accepts_exactly_matching_measurement(synthetic_source):
    measurement = _measure(synthetic_source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])
    rendered = _matching_rendered(measurement, intervals, source_timescale)

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=source_timescale)

    assert result["conforms"] is True
    assert result["duration_match"] is True
    assert result["frame_count_match"] is True
    # The produced frames bind back to the exact source PTS the interval enumerated.
    assert result["frames_bind_to_source_pts"] is True
    assert result["source_pts_positions"] == [
        value for value in measurement["presentation_pts_ticks"]
        if intervals[0][0] <= value < intervals[0][1]]
    assert Fraction(result["rendered_duration_ticks"], result["rendered_timescale"]) == \
        Fraction(result["expected_duration_ticks"], source_timescale)


def test_conformance_accepts_matching_measurement_across_different_timescales(synthetic_source):
    """Equal durations in DIFFERENT timescales must compare equal as exact rationals.

    CALL SHAPE (W12, no asserted outcome changed): this measurement deliberately carries NO
    ``source_presentation_pts_ticks``, and since F2-F4 the frame-count binding is fail-closed by
    default when that key is absent -- the producer's own enumeration cannot certify itself. The
    conforming call therefore opts in explicitly, which certifies the DURATION alone; the tick
    positions are still reported (``frames_bind_to_source_pts`` stays None because the two timebases
    differ) and the producer's own count is still reported in ``frame_count_match``.
    """
    measurement = _measure(synthetic_source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])
    rendered = _as_rendered(measurement, intervals)
    rendered["media_timescale"] = source_timescale * 3
    rendered["duration_ts"] = rendered["duration_ts"] * 3
    # A finer timebase expresses the same instants with three times as many ticks.
    rendered["presentation_pts_ticks"] = [value * 3 for value in rendered["presentation_pts_ticks"]]

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=source_timescale,
        allow_producer_declared_frame_count=True)

    assert result["conforms"] is True, result
    assert result["rendered_timescale"] == source_timescale * 3
    assert result["duration_match"] is True
    assert result["frame_count_match"] is True
    # The tick positions are no longer in a shared timebase, so only the count is comparable.
    assert result["frames_bind_to_source_pts"] is None

    # The count lie is still refused: with no source enumeration at all the default fail-closed rule
    # refuses the call outright (F2-F4), so a producer cannot certify its own shortened count. The
    # count-lie check itself is locked where the source enumeration IS supplied, by
    # test_conformance_frame_count_is_exact_pt_enumeration_not_nominal_fps.
    lying = dict(rendered, nb_frames=rendered["nb_frames"] - 1)
    assert fp.verify_rendered_interval_conformance(
        lying, intervals, source_timescale=source_timescale)["conforms"] is False


def test_conformance_rejects_duration_mismatch(synthetic_source):
    measurement = _measure(synthetic_source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])
    rendered = _matching_rendered(measurement, intervals, source_timescale)
    rendered["duration_ts"] += 1

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=source_timescale)

    assert result["conforms"] is False
    assert result["duration_match"] is False
    assert result["frame_count_match"] is True


def test_conformance_rejects_frame_count_mismatch(synthetic_source):
    measurement = _measure(synthetic_source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])
    expected = _count_source_pts(measurement, intervals)
    rendered = _matching_rendered(measurement, intervals, source_timescale,
                                 frame_count=expected - 1)

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=source_timescale)

    assert result["conforms"] is False
    assert result["frame_count_match"] is False
    assert result["duration_match"] is True
    assert result["rendered_frame_count"] == expected - 1
    assert result["expected_frame_count"] == expected


def test_conformance_rejects_one_frame_short_of_the_source_interval(synthetic_source):
    """A render that dropped one source frame is refused even though its duration is right.

    The frame-count lie is carried by the enumeration itself (which is what the produced media
    actually holds), not only by a ``nb_frames`` field.
    """
    measurement = _measure(synthetic_source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])
    rendered = _matching_rendered(measurement, intervals, source_timescale)
    rendered["presentation_pts_ticks"] = rendered["presentation_pts_ticks"][:1]
    rendered["nb_frames"] = 1

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=source_timescale)

    assert result["conforms"] is False
    assert result["frame_count_match"] is False
    assert result["duration_match"] is True
    assert result["expected_frame_count"] == 30


def test_conformance_frame_count_is_exact_pt_enumeration_not_nominal_fps():
    """The expected frame count is the source PTS enumeration, never seconds x nominal FPS.

    The measurement is chosen so the two rules can be told apart: at timescale 1000 the half-open
    window [50, 300) holds five presentation PTS values, while ``seconds x 30fps`` would demand
    nine.  A conforming check must therefore reject a nine-frame render of that window.

    The produced enumeration is rebased by ``setpts=PTS-STARTPTS``, so the five surviving source
    ticks 50..250 appear as 0, 50, 100, 150, 200.
    """
    measurement = {"media_timescale": 1000, "duration_ts": 400,
                   "presentation_pts_ticks": [0, 50, 100, 150, 200, 250, 300, 350]}
    intervals = [(50, 300)]
    expected_pts_count = 5
    rebased_pts = [0, 50, 100, 150, 200]
    source_pts = list(measurement["presentation_pts_ticks"])
    nominal_fps_count = int(round(float(Fraction(250, 1000)) * SOURCE_RATE))
    assert expected_pts_count != nominal_fps_count

    conforming = {"media_timescale": 1000, "duration_ts": 250, "nb_frames": expected_pts_count,
                  "presentation_pts_ticks": rebased_pts,
                  "source_presentation_pts_ticks": source_pts}
    # A nine-frame render would have to carry nine ticks; this one lies about its count only.
    nominal_rendered = {"media_timescale": 1000, "duration_ts": 250,
                        "nb_frames": nominal_fps_count,
                        "presentation_pts_ticks": rebased_pts,
                        "source_presentation_pts_ticks": source_pts}

    conforming_result = fp.verify_rendered_interval_conformance(
        conforming, intervals, source_timescale=1000)
    nominal_result = fp.verify_rendered_interval_conformance(
        nominal_rendered, intervals, source_timescale=1000)

    assert conforming_result["expected_frame_count"] == expected_pts_count
    assert conforming_result["frames_bind_to_source_pts"] is True
    assert conforming_result["conforms"] is True
    assert nominal_result["conforms"] is False, "frame count was not derived from source PTS"


@pytest.mark.parametrize("rendered", [
    None,
    {},
    "not-a-measurement",
    {"duration_ts": 10},
    {"duration_ts": None, "media_timescale": 1000},
    {"duration_ts": 10, "media_timescale": 0},
    {"duration_ts": -1, "media_timescale": 1000},
    # duration and timescale are usable but the frame-count evidence is not.
    {"duration_ts": 15360, "media_timescale": 15360},
    {"duration_ts": 15360, "media_timescale": 15360, "presentation_pts_ticks": [0, 1],
     "nb_frames": None},
    # a negative produced tick cannot have come from a half-open source interval.
    {"duration_ts": 15360, "media_timescale": 15360, "presentation_pts_ticks": [-5],
     "nb_frames": 1},
])
def test_conformance_fails_closed_without_a_usable_measurement(synthetic_source, rendered):
    measurement = _measure(synthetic_source)
    source_timescale = int(measurement["media_timescale"])
    intervals = _intervals_for(measurement, [(2, 32)])

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=source_timescale)

    assert result["conforms"] is False, f"absent/malformed measurement was accepted: {rendered!r}"


@pytest.mark.parametrize("intervals,timescale", [
    ((), 1000),
    ([(0, 0)], 1000),
    ([(10, 5)], 1000),
    ([(-1, 5)], 1000),
    ([(0, 5)], 0),
    ([(0, 5)], None),
    ("not-intervals", 1000),
])
def test_conformance_fails_closed_on_malformed_request(synthetic_source, intervals, timescale):
    measurement = _measure(synthetic_source)
    rendered = _matching_rendered(measurement, [(2, 32)], int(measurement["media_timescale"]))

    result = fp.verify_rendered_interval_conformance(
        rendered, intervals, source_timescale=timescale)

    assert result["conforms"] is False, f"malformed request was accepted: {intervals!r}"


# --------------------------------------------------------------------------------------
# 6. run_chain-level: the conformance result must be recorded and required where media is
#    materialized (source_kind == "real"), and must NOT be required where it cannot hold.
# --------------------------------------------------------------------------------------

def test_run_chain_requires_and_records_rendered_media_interval_conformance(tmp_path):
    summary = fp.run_chain(out_dir=str(tmp_path / "chain"), scenario="F1", source_kind="real",
                           attempt_id="w4-red")

    assert "rendered_media_interval_conformance" in summary["checks"], \
        "the produced-media conformance check is not recorded by the chain"
    assert "rendered_media_interval_conformance" in summary["required_checks"], \
        "a real-media chain that materializes decodable media must require the check"
    assert summary["checks"]["rendered_media_interval_conformance"] is True, \
        json.dumps(summary.get("rendered_media_interval_conformance"), default=str)
    assert summary["all_checks_passed"] is True


def test_run_chain_does_not_require_conformance_for_recipe_only_source(tmp_path):
    """A committed recipe fixture writes no decodable media, so the check cannot be required."""
    summary = fp.run_chain(out_dir=str(tmp_path / "chain"), scenario="F1", source_kind="recipe",
                           attempt_id="w4-recipe")

    assert "rendered_media_interval_conformance" not in summary["required_checks"]
    assert summary["checks"]["rendered_media_interval_conformance"] is False
    assert summary["all_checks_passed"] is True


def test_run_chain_refuses_to_reuse_an_out_dir_that_already_holds_a_source(tmp_path):
    """Re-running into the same out_dir now fails closed instead of silently overwriting media.

    The guard is what makes the generators non-destructive, so this records the deliberate
    behaviour change: a second chain run over an existing source is refused rather than replacing
    it.  Every caller (including the CLI default flow) uses a fresh directory.
    """
    out_dir = tmp_path / "chain"
    first = fp.run_chain(out_dir=str(out_dir), scenario="F1", source_kind="real", attempt_id="w4-a")
    assert first["all_checks_passed"] is True
    before = _digest(out_dir / "source.mp4")

    with pytest.raises(ValueError):
        fp.run_chain(out_dir=str(out_dir), scenario="F1", source_kind="real", attempt_id="w4-b")

    assert _digest(out_dir / "source.mp4") == before, "the existing source was overwritten"
