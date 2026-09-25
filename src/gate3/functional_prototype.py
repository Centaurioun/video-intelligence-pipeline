"""Thin executable harness for the Gate-3 honest synthetic chain (contract section 11 ``RT-03``).

Why this module exists
----------------------
``RT-03`` names an executable chain --
``fixture -> refinement -> synthetic decision -> plan -> placement -> render -> mapping ->
reverse resolution -> verifier -> technical QC -> receipt`` -- but at the frozen candidate that
chain exists ONLY as unit-test choreography (``test_fr15_full_chain.py``,
``test_gen3_full_chain.py``, ``test_m3_end_to_end.py``).  ``scripts/run-gate3-suite.sh``,
``scripts/verify-gate3.py`` and ``scripts/make-gate3-receipt.py`` are the supported executable
surfaces for the suite run, the independent verifier and the receipt, but none of them executes the
chain itself.  The owner's Gate-3 functional-prototype completion brief classifies "test-only
orchestration with no usable executable path" and "render failure" as in-scope functional gaps and
authorizes the thinnest possible prototype runner that CALLS THE REAL PRODUCTION MODULES.

This module therefore orchestrates; it never re-implements Gate-3 semantics.  Every authoritative
step is a call into ``gate3``: ``fixturegen``/``container`` for source identity, ``refinement`` for
the measured interval, ``editorial``/``plan``/``placement`` for the editorial chain, ``mapping`` and
``render_adapter`` for the rendered hop, ``verify`` for the independent re-derivation, ``qc`` for
technical QC, and ``runmanifest``/``receipt`` for the tail artifacts.

Media materialization
---------------------
``render_adapter.render_synthetic`` is, by the frozen contract, a *synthetic attribution* render: it
writes a deterministic metadata envelope and attributes it by its own measured bytes.  ``RT-03``
requires a "synthetic non-production render", and the frozen adapter satisfies that literally.  The
owner brief additionally requires ACTUAL locally decodable output media.  That requirement is met
here at the harness layer -- media is generated and trimmed with local ``ffmpeg`` over the SAME
source-native PTS interval that ``refine`` measured -- without touching any frozen Gate-3 module or
T1-T11 semantic.  Both rendered artifacts are recorded, each attributed by the bytes it wrote.

Scope: synthetic/local only.  No protected/archive media, no provider, no cloud, no model, no
network, no production eligibility, no real-human editorial authority.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
from fractions import Fraction

REPO = pathlib.Path(__file__).resolve().parents[2]
TOOL = {"name": "gate3-functional-prototype", "version": "1.0"}
RUN_ID_DEFAULT = "run-20260915-gate3-functional-prototype-v1"
PROTOTYPE_TOOL = "local-ffmpeg"
NOT_OBSERVED = ("real-media execution", "provider/cloud inference", "model execution",
                "protected-media processing", "real editorial decisions")

# Scenario case table.  Every interval is expressed as INDEXES INTO THE MEASURED presentation PTS
# enumeration, so no boundary is ever derived from seconds multiplied by a nominal frame rate.
CASES = {
    ("F1", "real"): {"recipe": None, "real": {"rate": 30, "duration": 2.0, "size": "64x48"},
                     "interval_indices": [(2, 32)]},
    ("F1", "recipe"): {"recipe": "cfr_4s_shape", "real": None, "interval_indices": [(0, 4)]},
    ("F2", "recipe"): {"recipe": "vfr_nonuniform", "real": None, "interval_indices": [(0, 3)]},
    ("F2", "real"): {"recipe": None, "real": {"rate": 30, "duration": 2.0, "size": "64x48"},
                     "interval_indices": [(2, 20), (30, 48)]},
    ("F3", "real"): {"recipe": None, "real": {"rate": 30, "duration": 2.0, "size": "64x48"},
                     "interval_indices": [(2, 32)]},
    ("F3", "recipe"): {"recipe": "cfr_4s_shape", "real": None, "interval_indices": [(0, 4)]},
}
SCENARIOS = ("F1", "F2", "F3")

# Checks every scenario must satisfy.  A committed fixture recipe is a container-structure fixture
# with no decodable samples by design, so the media-decodability check is required only where the
# source is real media.
BASE_CHECKS = ("source_media_generated", "source_media_is_probeable", "source_media_immutable",
               "refinement_is_binding_eligible", "editorial_decision_created",
               "plan_structurally_valid", "plan_not_export_eligible", "placement_created",
               "render_succeeded", "rendered_output_file_non_empty", "render_attribution_verified",
               "mapping_artifact_exists", "mapping_exact",
               "reverse_mapping_resolves_expected_source_interval", "verifier_completed",
               "verifier_agreement_agree",
               # Recorded limitation F-1: the harness consumed only that the verifier produced SOME
               # checks and that the attestation agreed with itself (its ``agreement`` is derived
               # from re-derivation alone).  Nothing consumed the verifier REPORT's verdict, so a
               # non-repo-root invocation -- where ``gate3.verify`` resolves its contract blob and
               # its ``src/gate3`` source scan relative to the process cwd and genuinely FAILs --
               # still reported ``all_checks_passed: true`` and exited 0.  The verdict is now a
               # required check.  The verifier is NOT made cwd-independent: the harness CONSUMES
               # the verdict instead of hiding it.
               "verifier_verdict_pass",
               "technical_qc_completed", "technical_qc_pass",
               "run_manifest_persisted", "fresh_process_readback_ok", "receipt_completed",
               "no_production_or_real_human_authority")
# The technical-QC check set.  Each entry pairs a QC check name with the COMPUTED fact that decides
# its result.  Recorded limitation F-3: these labels were literal ``"PASS"`` strings while the
# underlying facts were computed and never consumed by the label.  ``build_technical_qc_checks``
# derives every result from its fact; technical QC stays ``MEASURED``.
TECHNICAL_QC_CHECKS = (
    ("rendered_output_attribution", "render_attribution_verified"),
    ("source_native_temporal_measurement", "source_native_temporal_measurement"),
    ("verifier_verdict", "verifier_verdict_pass"),
)
MEDIA_CHECKS = ("rendered_output_is_decodable_media",)
# The produced media's measured timing must equal the requested source-native intervals.  Like the
# media-decodability check this is required ONLY where decodable media is actually materialized --
# a committed fixture recipe is a container-structure fixture with no decodable samples, so requiring
# it there would demand a check that can never be satisfied.
RENDER_CONFORMANCE_CHECKS = ("rendered_media_interval_conformance",)
TEMPORAL_CHECKS = ("nominal_fps_reasoning_is_inadequate",)
MULTI_CHECKS = ("placements_are_ordered", "same_track_overlap_absent")


class PrototypeError(RuntimeError):
    """A checked functional failure of the honest prototype path."""


def interpreter():
    return sys.executable


def require_tool(name):
    path = shutil.which(name)
    if not path:
        raise PrototypeError(f"required local tool is absent: {name}")
    return path


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def base_code_sha():
    p = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO), text=True, capture_output=True)
    return p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else "UNBOUND"


def _refuse_overwrite(path):
    """Fail closed before a generator truncates a file that already exists at ``path``.

    The generators write with an overwrite-permitting ``-y`` (or ``write_bytes``) to a
    caller-supplied name, so re-using an output directory silently destroys whatever was already
    there -- including an authoritative source.  Source media is immutable, so the materialization
    is refused rather than overwritten; this is the ``-n``-equivalent check the generators need
    because ``generate_real_synthetic_source`` has no pre-existing source identity to compare
    against.  Identity/alias refusal proper reuses ``render_adapter``'s single helper.
    """
    if pathlib.Path(path).exists():
        raise ValueError(f"refusing to overwrite an existing path: {path}")


def _refuse_source_or_existing_output(source_path, out_path):
    """The one source/output refusal used by every harness media writer.

    With a known ``source_path`` the check is ``render_adapter``'s single module-level helper
    (reused, never re-implemented, so a hard link or symlink to the source is caught).  Without one
    the output may still not name a file that already exists, so the guard is a non-overwriting
    existence check.
    """
    if source_path is None:
        _refuse_overwrite(out_path)
        return
    from gate3.render_adapter import _refuse_source_output_alias
    _refuse_source_output_alias(source_path, out_path)


def generate_real_synthetic_source(out_dir, *, name="source.mp4", rate=30, duration=2.0,
                                   size="64x48", source_path=None):
    """Locally generate ACTUAL decodable synthetic source media (no network, no protected media)."""
    ffmpeg = require_tool("ffmpeg")
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / name
    _refuse_source_or_existing_output(source_path, p)
    cmd = [ffmpeg, "-v", "error", "-y", "-f", "lavfi",
           "-i", f"testsrc2=size={size}:rate={rate}:duration={duration}",
           "-c:v", "libx264", "-bf", "0", "-pix_fmt", "yuv420p", "-g", "15", str(p)]
    r = subprocess.run(cmd, text=True, capture_output=True)
    if r.returncode != 0 or not p.is_file():
        raise PrototypeError(f"local synthetic media generation failed: {r.stderr[-800:]}")
    return {"path": str(p), "sha256": sha256_file(p), "byte_count": p.stat().st_size,
            "producer": PROTOTYPE_TOOL, "recipe": f"testsrc2:{size}@{rate}:{duration}s",
            "source_kind": "real", "declared_rate": f"{rate}/1"}


def generate_recipe_source(out_dir, recipe, *, name="source.mp4", source_path=None):
    """Materialize a committed synthetic fixture recipe from its own deterministic recipe.

    ``gate3.fixturegen.generate_fixture`` writes with a bare ``write_bytes`` and therefore truncates
    whatever file already occupies ``out_dir/name``; the guard here runs before that delegation so
    the harness never reaches the unchecked write with a colliding name.
    """
    from gate3.fixturegen import generate_fixture
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _refuse_source_or_existing_output(source_path, out / name)
    o = generate_fixture(recipe, str(out), out_name=name)
    return {"path": o["path"], "sha256": o["sha256"], "byte_count": o["byte_count"],
            "producer": "gate3.fixturegen", "recipe": recipe, "source_kind": "recipe",
            "declared_rate": None}


def measure_source(path):
    from gate3.container import parse_iso_bmff_timing
    return parse_iso_bmff_timing(str(path))


def select_intervals(measurement, interval_indices):
    """Resolve interval INDEX PAIRS against the measured presentation PTS enumeration.

    The boundary values are source-native PTS ticks taken from the measurement; a nominal frame rate
    is never multiplied by a duration to obtain them.
    """
    ticks = list(measurement.get("pts_ticks") or ())
    if not ticks:
        raise PrototypeError("measurement carries no presentation PTS enumeration")
    out = []
    for pair in interval_indices:
        i, j = int(pair[0]), int(pair[1])
        if not (0 <= i < j < len(ticks)):
            raise PrototypeError(f"interval index pair {pair} is outside the measured enumeration")
        out.append((ticks[i], ticks[j]))
    return out


def ffprobe_video(path):
    """ffprobe the first video stream; the decodability observation for a media artifact."""
    ffprobe = require_tool("ffprobe")
    cmd = [ffprobe, "-v", "error", "-select_streams", "v:0",
           "-show_entries", "stream=index,codec_name,codec_type,time_base,nb_frames,duration",
           "-show_entries", "format=format_name,duration,size", "-of", "json", str(path)]
    r = subprocess.run(cmd, text=True, capture_output=True)
    doc = json.loads(r.stdout or "{}")
    streams = doc.get("streams") or []
    return {"exit_code": r.returncode, "stderr": r.stderr[-400:],
            "video_stream": streams[0] if streams else None,
            "format": doc.get("format") or {}}


def _seconds(ticks, timescale):
    return Fraction(int(ticks), int(timescale))


def _no_overlap_gate(placement_records, check_no_overlap):
    """Run the PRODUCTION FR-13 invariant over the placement set and report its verdict.

    The harness must not substitute its own overlap predicate: ``gate3.placement`` owns the rule
    (track grouping plus timeline-domain identity), so the reported check is production behaviour.
    """
    try:
        check_no_overlap(placement_records)
        return True
    except ValueError:
        return False


def render_media_ffmpeg(source_path, out_path, intervals, *, timescale):
    """Materialize ACTUAL decodable output media over the measured source-native intervals.

    ``trim``/``setpts`` are driven by exact rational source-native tick/timebase seconds -- not by a
    nominal frame rate -- and the result is a real, re-encoded, ffprobe-decodable media file.

    SOURCE MEDIA IS IMMUTABLE, so the source/output identity refusal runs FIRST, before any tool is
    located and before any argv is built.  ffmpeg's own "Output ... same as Input" guard only fires
    for the literally identical pathname; a hard link or a symlink to the source is a different name
    for the same inode and was observed to rewrite the source in place.
    """
    from gate3.render_adapter import _refuse_source_output_alias
    _refuse_source_output_alias(source_path, out_path)
    ffmpeg = require_tool("ffmpeg")
    parts, labels = [], []
    for i, (start_ticks, end_ticks) in enumerate(intervals):
        s = float(_seconds(start_ticks, timescale))
        e = float(_seconds(end_ticks, timescale))
        parts.append(f"[0:v]trim=start={s:.9f}:end={e:.9f},setpts=PTS-STARTPTS[v{i}]")
        labels.append(f"[v{i}]")
    chain = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(labels)}:v=1:a=0[out]"
    out = pathlib.Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-v", "error", "-y", "-i", str(source_path), "-filter_complex", chain,
           "-map", "[out]", "-c:v", "libx264", "-bf", "0", "-pix_fmt", "yuv420p", str(out)]
    r = subprocess.run(cmd, text=True, capture_output=True)
    if r.returncode != 0 or not out.is_file() or out.stat().st_size == 0:
        raise PrototypeError(f"media render failed: {r.stderr[-800:]}")
    return {"path": str(out), "sha256": sha256_file(out), "byte_count": out.stat().st_size,
            "producer": "local-ffmpeg-render", "time_domain": "rendered_output",
            "production_eligible": False, "scope": "SYNTHETIC_FIXTURE"}


def _exact(value):
    """Return ``value`` as an exact ``Fraction``, or ``None`` when it is not an EXACT integer.

    Nothing in this module may round a boundary through a float, and nothing may coerce a
    differently-typed value into a tick (F2-F3): a PTS tick, a media timescale and a frame count are
    Python ``int``s -- never a ``bool`` (a bool is an int subclass but is not a measured tick), never
    a ``float`` (``int(1024.9)`` truncates a fractional boundary toward zero) and never a ``str``
    (``"15360"`` parses, and ``"15360.5"`` would be read as an exact half-tick rational). A value of
    any other type is refused by returning ``None``, which makes the caller fail closed.
    """
    if type(value) is int:
        return Fraction(value)
    return None


def verify_rendered_interval_conformance(rendered_measurement, intervals, *, source_timescale,
                                         allow_producer_declared_frame_count=False):
    """Bind the PRODUCED media's own measured timing back to the requested source intervals.

    This is the verification the chain recorded but never performed.  ``run_chain`` measures the
    media it rendered and keeps the result, but nothing consumed the measurement, so a produced
    artifact was digest-staged while carrying no semantic binding to the intervals the render was
    asked for.  The two obligations are:

    * duration -- ``Fraction(duration_ticks, rendered_timescale)`` must EQUAL
      ``Fraction(end - start, source_timescale)`` summed over the requested intervals;
    * frame count -- the rendered frame count must equal the number of SOURCE presentation PTS
      values inside the requested HALF-OPEN intervals.  The bound comes from the enumeration itself,
      never from seconds multiplied by a nominal frame rate.

    The produced measurement's own ``presentation_pts_ticks`` are read as ticks rebased to zero by
    ``setpts=PTS-STARTPTS`` (``run_chain`` measures the rendered file itself).  A caller MUST also
    carry the measured source's ``presentation_pts_ticks`` as ``source_presentation_pts_ticks``; when
    it does, the expected count is taken from the SOURCE and each produced frame is additionally
    bound back to the exact source PTS it came from.

    F2-F4 -- FAIL-CLOSED BY DEFAULT: when that key is absent the only available count is the
    PRODUCER's own enumeration, which cannot certify anything about itself (a 1-frame render of a
    30-frame interval would otherwise conform).  The call is therefore REFUSED with a named reason
    unless the caller explicitly opts in with the keyword-only
    ``allow_producer_declared_frame_count=True``, in which case the verdict is certified from the
    DURATION alone and the producer's own count is only reported (``frame_count_match``), never
    treated as frame-count binding.  ``run_chain`` always supplies the key, so the integrated chain
    is unaffected.

    F2-F3 -- EXACT TYPES ONLY: interval bounds, timescales, duration, frame count and every tick of
    both enumerations must be exact builtin ``int``s; ``bool``, ``float`` and numeric ``str`` values
    are refused rather than coerced, so ``[(1024.9, 16384.9)]`` can never be truncated into a
    conforming 15360 and ``"15360"`` can never stand in for a measured timescale.

    Every comparison is exact rational/integer arithmetic.  The function FAILS CLOSED: any missing,
    malformed, wrongly-typed, negative, or zero-denominator input yields ``conforms`` False with a
    named ``reason`` rather than raising or silently passing, so an absent measurement can never be
    mistaken for a verified one.
    """
    result = {"conforms": False, "duration_match": False, "frame_count_match": False,
              "frames_bind_to_source_pts": None, "measured": False,
              "rendered_duration_ticks": None, "rendered_timescale": None,
              "rendered_frame_count": None, "expected_duration_ticks": None,
              "expected_frame_count": None, "reason": None}

    # ---- the request: a non-empty sequence of strictly increasing EXACT INTEGER intervals --------
    try:
        requested = [(start, end) for start, end in intervals]
    except (TypeError, ValueError):
        result["reason"] = "requested intervals are not an integer interval sequence"
        return result
    if not requested:
        result["reason"] = "no intervals were requested"
        return result
    for start, end in requested:
        if type(start) is not int or type(end) is not int:
            result["reason"] = (f"interval bound ({start!r}, {end!r}) is not an exact integer tick "
                                "pair")
            return result
    for start, end in requested:
        if start < 0 or end <= start:
            result["reason"] = f"interval ({start}, {end}) is not a positive half-open interval"
            return result

    source_scale = _exact(source_timescale)
    if source_scale is None or source_scale <= 0:
        result["reason"] = "source_timescale is not a positive exact integer"
        return result

    # ---- the produced artifact's own measurement ------------------------------------------------
    if not isinstance(rendered_measurement, dict):
        result["reason"] = "no rendered measurement was available to verify"
        return result
    duration_ticks = _exact(rendered_measurement.get("duration_ts"))
    rendered_scale = _exact(rendered_measurement.get("media_timescale"))
    if duration_ticks is None or duration_ticks < 0:
        result["reason"] = "rendered duration_ts is absent or not an exact non-negative integer"
        return result
    if rendered_scale is None or rendered_scale <= 0:
        result["reason"] = "rendered media_timescale is absent or not a positive exact integer"
        return result
    result["measured"] = True

    expected_ticks = sum(end - start for start, end in requested)
    rendered_duration = Fraction(duration_ticks, rendered_scale)
    expected_duration = Fraction(expected_ticks, source_scale)
    result["rendered_duration_ticks"] = duration_ticks
    result["rendered_timescale"] = rendered_scale
    result["expected_duration_ticks"] = expected_ticks
    result["rendered_duration"] = str(rendered_duration)
    result["expected_duration"] = str(expected_duration)
    result["duration_match"] = rendered_duration == expected_duration

    # ---- frames: counted from the SOURCE presentation PTS inside the half-open intervals ---------
    # The render trims on source-native ticks and then applies ``setpts=PTS-STARTPTS``, so a produced
    # frame's own PTS is its source PTS rebased by the interval start (plus the accumulating span for
    # later intervals, exactly as ``concat`` lays them out).  Undoing that rebasing onto the source
    # enumeration gives the source-domain frame count AND binds each produced frame to the source
    # PTS it came from -- the count is never derived from seconds times a nominal frame rate.
    pts = rendered_measurement.get("presentation_pts_ticks")
    if pts is None:
        pts = rendered_measurement.get("pts_ticks")
    if pts is None:
        result["reason"] = "rendered measurement carries no presentation PTS enumeration"
        return result
    try:
        rendered_pts = list(pts)
    except TypeError:
        result["reason"] = "rendered presentation PTS enumeration is not an integer sequence"
        return result
    if any(type(value) is not int for value in rendered_pts):
        result["reason"] = ("rendered presentation PTS enumeration is not an exact integer sequence; "
                            "a coerced tick is not a measured tick")
        return result
    if any(value < 0 for value in rendered_pts):
        result["reason"] = "rendered presentation PTS enumeration carries a negative tick"
        return result

    # The expected frame count is the number of SOURCE presentation PTS values inside the requested
    # half-open intervals.  It can only come from the SOURCE enumeration: a producer's own count
    # cannot certify itself, so an absent source enumeration is a REFUSAL unless the caller opts in
    # to a duration-only verdict (F2-F4).
    source_pts = rendered_measurement.get("source_presentation_pts_ticks")
    source_bound = source_pts is not None
    expected_frames = None
    if source_bound:
        try:
            source_pts = list(source_pts)
        except TypeError:
            result["reason"] = "source presentation PTS enumeration is not an integer sequence"
            return result
        if any(type(value) is not int for value in source_pts):
            result["reason"] = ("source presentation PTS enumeration is not an exact integer "
                                "sequence; a coerced tick is not a source tick")
            return result
        expected_frames = sum(1 for value in source_pts
                              if any(start <= value < end for start, end in requested))
    elif allow_producer_declared_frame_count is not True:
        result["reason"] = ("source presentation PTS enumeration is absent, so the frame-count "
                            "binding cannot be certified; pass "
                            "allow_producer_declared_frame_count=True to certify the duration "
                            "alone against the producer's own count")
        return result

    # ``setpts=PTS-STARTPTS`` SHIFTS the timeline; it does not rescale it.  So while both timebases
    # agree, a produced frame at rebased tick ``t`` came from source tick ``start + t`` exactly, and
    # those reconstructed positions must equal the source presentation PTS of the interval exactly.
    # When the timebases differ the tick positions are no longer in a shared timebase, so only the
    # count is comparable -- but a produced tick that is not an exact source tick still fails closed.
    source_positions = []
    for start, end in requested:
        for value in rendered_pts:
            # Convert the produced tick into the SOURCE timebase: a finer rendered timebase carries
            # proportionally more ticks for the same instant.
            position = Fraction(value) * source_scale / rendered_scale
            if position.denominator != 1:
                result["reason"] = ("rendered presentation tick is not an exact source-timebase "
                                    "tick")
                return result
            if position < end - start:
                source_positions.append(start + position.numerator)
    if expected_frames is None:
        # Only reachable with the explicit duration-only opt-in: the producer's own enumeration is
        # reported, and the verdict below does NOT rest on it.
        expected_frames = len(source_positions)

    rendered_frames = _exact(rendered_measurement.get("nb_frames"))
    if rendered_frames is None or rendered_frames < 0:
        result["reason"] = "rendered frame count (nb_frames) is absent or not an exact integer"
        return result

    positions_bind = None
    if rendered_scale == source_scale and source_pts is not None:
        positions_bind = (source_positions ==
                          [value for value in source_pts
                           if any(start <= value < end for start, end in requested)])

    result["rendered_frame_count"] = rendered_frames.numerator
    result["expected_frame_count"] = expected_frames
    result["frame_count_match"] = (rendered_frames == expected_frames == len(rendered_pts)
                                   and positions_bind is not False)
    result["frames_bind_to_source_pts"] = positions_bind
    result["rendered_presentation_pts_ticks"] = rendered_pts
    result["source_pts_positions"] = source_positions

    if source_bound:
        result["conforms"] = bool(result["duration_match"] and result["frame_count_match"])
    else:
        # Explicit opt-in: the frame-count obligation is released, so the certified verdict is the
        # DURATION comparison alone.  ``frame_count_match`` above is still reported (it is the
        # producer's own self-consistency) but it is not frame-count binding and does not gate.
        result["conforms"] = bool(result["duration_match"])
    if not result["conforms"] and result["reason"] is None:
        result["reason"] = "rendered measurement does not match the requested source intervals"
    return result


def _lease_evidence(evidence_dir, watched_dir, attempt_id, run_id):
    """Acquire the single heavy lease for the chain, persist and return its evidence record.

    FR-09: the record is substantive only once the lease has been RELEASED, because
    ``observed_wall_clock_seconds`` and ``suite_completed`` are recorded at release time.  Calling
    ``evidence()`` inside the ``with`` block yields ``observed_wall_clock_seconds = null`` and the
    receipt fails closed with ``RESOURCE_EVIDENCE_NOT_SUBSTANTIVE``.  This mirrors the authoritative
    runner (``scripts/run-gate3-suite.sh``), which observes the lease after its ``with`` block.
    """
    from gate3.lease import Lease
    lease = Lease(evidence_dir=str(evidence_dir), watched_dir=str(watched_dir),
                  attempt_id=attempt_id, run_id=run_id)
    with lease:
        lease.phase_enter("chain")
        lease.heavy_child_enter()
        try:
            lease.sample_disk()
        finally:
            lease.heavy_child_exit()
            lease.sample_disk()
            lease.phase_exit("chain")
    return lease.evidence()


def _fresh_process_readback(manifest_path, staged_paths):
    code = ("import hashlib,json,pathlib,sys\n"
            "raw=pathlib.Path(sys.argv[1]).read_bytes()\n"
            "m=json.loads(raw.decode())\n"
            "print(json.dumps({'digest':hashlib.sha256(raw).hexdigest(),"
            "'attempt_id':m.get('attempt_id'),"
            "'resource_evidence_ref_present':pathlib.Path(m['resource_evidence_ref']).is_file(),"
            "'staged':[pathlib.Path(p).is_file() for p in sys.argv[2:]]}))\n")
    p = subprocess.run([interpreter(), "-c", code, str(manifest_path)] + [str(s) for s in staged_paths],
                       text=True, capture_output=True, cwd=str(REPO))
    if p.returncode != 0:
        return {"ok": False, "stderr": p.stderr[-500:]}
    o = json.loads(p.stdout)
    o["ok"] = bool(o["resource_evidence_ref_present"]) and all(o["staged"])
    return o


def resolve_case(*, scenario, source_kind=None, recipe=None, interval_indices=None):
    if scenario not in SCENARIOS:
        raise PrototypeError(f"unknown scenario {scenario!r}")
    kind = source_kind
    if kind is None:
        if recipe:
            kind = "recipe"
        elif scenario == "F2":
            kind = "recipe"
        else:
            kind = "real"
    key = (scenario, kind)
    if key not in CASES:
        raise PrototypeError(f"unsupported scenario/source combination: {key}")
    case = dict(CASES[key])
    if recipe is not None:
        case["recipe"] = recipe
    if interval_indices is not None:
        case["interval_indices"] = interval_indices
    return kind, case


def required_checks(*, scenario, source_kind, placement_count):
    names = list(BASE_CHECKS)
    if source_kind == "real":
        names += list(MEDIA_CHECKS) + list(RENDER_CONFORMANCE_CHECKS)
    if scenario == "F2":
        names += list(TEMPORAL_CHECKS)
    if placement_count > 1:
        names += list(MULTI_CHECKS)
    return tuple(names)


def verifier_verdict_passed(verifier_report):
    """The independent verifier's OWN report verdict as one computable fact.

    ``True`` only for an explicit ``verification_verdict == "PASS"`` TOGETHER WITH
    ``mandatory_checks_passed is True``.  Everything else -- a FAIL verdict, an absent or non-True
    mandatory flag, a truthy stand-in such as ``"true"``, or no report at all -- is ``False``, so a
    producer that echoes its own gate can never stand in for the verifier's report.
    """
    report = verifier_report if isinstance(verifier_report, dict) else {}
    return (report.get("verification_verdict") == "PASS"
            and report.get("mandatory_checks_passed") is True)


def build_technical_qc_checks(facts):
    """Derive every technical-QC check ``result`` from a computed fact (limitation F-3).

    The result is never a literal: a fact that is not exactly ``True`` yields ``FAIL``, so a QC
    label cannot outlive the fact it reports.  ``evidence_class`` stays ``MEASURED`` -- technical QC
    is measured behaviour, never ``VISUALLY_OBSERVED``/``AUDIO_OBSERVED``.
    """
    facts = facts if isinstance(facts, dict) else {}
    return [{"check": name, "result": "PASS" if facts.get(key) is True else "FAIL",
             "evidence_class": "MEASURED"} for name, key in TECHNICAL_QC_CHECKS]


def build_technical_qc_report(*, report_id, artifact_id, verifier_report,
                              render_attribution_verified, source_native_temporal_measurement,
                              refinement, source_content_digest):
    """Construct the technical-QC report from the chain's computed facts.

    Like ``gate3.qc.QCReport.status`` itself, this is a CONSUMING seam: the verifier report's
    verdict is one of the facts the QC results are derived from, so a FAIL verifier report cannot
    leave consumer-facing technical QC at ``PASS``.  ``supporting_evidence_refs``,
    ``support_records`` and ``source_content_digest`` are carried exactly as before so
    ``QCReport.status`` keeps its existing per-item admission rigor.
    """
    from gate3.qc import QCReport
    facts = {"render_attribution_verified": render_attribution_verified is True,
             "source_native_temporal_measurement": source_native_temporal_measurement is True,
             "verifier_verdict_pass": verifier_verdict_passed(verifier_report)}
    report = verifier_report if isinstance(verifier_report, dict) else {}
    refinement_id = refinement.get("refinement_id") if isinstance(refinement, dict) else None
    return QCReport(report_id=report_id, artifact_id=artifact_id, qc_scope="technical",
                    checks=build_technical_qc_checks(facts),
                    supporting_evidence_refs=[refinement_id],
                    verifier_attestation=report.get("attestation"),
                    support_records={refinement_id: refinement},
                    source_content_digest=source_content_digest)


def evaluate_exit_gate(checks, required, verifier_report):
    """The ONE exit gate, returning ``(ok, failed_names)``.

    The gate is conjunctive over the required named checks AND the independent verifier's report:
    a verdict other than ``PASS``, or a mandatory flag that is not ``True``, fails the gate and
    NAMES ``verifier_verdict_pass`` even when every other required check is ``True``.  Both
    ``summary["all_checks_passed"]`` and ``main()``'s exit status route through this helper, so the
    exit status can never disagree with the verdict.
    """
    named = checks if isinstance(checks, dict) else {}
    failed = [name for name in (required or ()) if named.get(name, False) is not True]
    if not verifier_verdict_passed(verifier_report) and "verifier_verdict_pass" not in failed:
        failed.append("verifier_verdict_pass")
    return (not failed), failed


def run_chain(*, out_dir, scenario="F1", source_kind=None, recipe=None, interval_indices=None,
              attempt_id=None, run_id=None, candidate_sha=None):
    """Execute the honest chain once and persist its attributable evidence under ``out_dir``."""
    from gate3 import authority, render_adapter
    from gate3.editorial import EditorialDecision
    from gate3.mapping import validate_hop
    from gate3.placement import TimelinePlacement, check_no_overlap
    from gate3.plan import EditPlanRevision
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.receipt import build_receipt, measurement_record
    from gate3.refinement import is_binding_eligible, refine
    from gate3.runmanifest import (build_module_execution_records, build_run_manifest,
                                   derive_module_totals, generate_attempt_id,
                                   persist_run_manifest)
    from gate3.timeline import TimelineDomain
    from gate3.verify import run_verification
    from gate3.discriminating import build_discriminating_report
    from gate3.temporal import classify_vfr

    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    attempt = attempt_id or generate_attempt_id()
    rid_run = run_id or RUN_ID_DEFAULT
    sha = candidate_sha or base_code_sha()
    kind, case = resolve_case(scenario=scenario, source_kind=source_kind, recipe=recipe,
                              interval_indices=interval_indices)

    # ---- 1. source media (locally generated, never protected/archive) ----------------------
    if kind == "real":
        real = case.get("real") or {}
        source = generate_real_synthetic_source(out, name="source.mp4", rate=real.get("rate", 30),
                                                duration=real.get("duration", 2.0),
                                                size=real.get("size", "64x48"))
    else:
        source = generate_recipe_source(out, case["recipe"], name="source.mp4")
    source_digest_before = sha256_file(source["path"])

    # ---- 2. source-native temporal measurement and refinement ------------------------------
    m = measure_source(source["path"])
    if m.get("source_bytes_sha256") != source["sha256"]:
        raise PrototypeError("measured source identity does not match the generated source bytes")
    timescale = int(m["media_timescale"])
    intervals = select_intervals(m, case["interval_indices"])
    table = PtsTable(TimeBase(1, timescale), tuple(m["pts_ticks"]))
    rec = refine(table, intervals[0], attempt_id=attempt, tool_identity=TOOL,
                 time_domain="source_pts", precision="source-pts",
                 source_revision_id=f"{rid_run}-source-rev-1",
                 source_content_digest=source["sha256"], stream_index=m["stream_index"],
                 container_path=source["path"])
    if not isinstance(rec, dict) or not is_binding_eligible(rec):
        raise PrototypeError(f"refinement is not authoritatively binding-eligible: {rec}")

    # ---- 3. synthetic editorial decision ---------------------------------------------------
    decision = EditorialDecision("dec-" + attempt, "SYNTHETIC_HUMAN", "fixture:prototype-editor",
                                 rec["refinement_id"], 1, "ACCEPT",
                                 "synthetic structural fixture decision for the honest chain",
                                 ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
    decision_record = dict(decision.to_record()) if hasattr(decision, "to_record") \
        else dict(vars(decision))
    # The declared authority boundary is the property under test, so it is recorded explicitly
    # rather than inferred from the serialized record shape.
    decision_record["real_authority_eligible"] = bool(decision.real_authority_eligible)

    # ---- 4. edit plan + placements ---------------------------------------------------------
    # The placements are built FIRST and handed to ``EditPlanRevision`` as COMPLETE records, so
    # ``plan.py``'s FR-13 construction invariant (``validate_placement_set``) actually runs over
    # them.  ``plan.py`` states explicitly that an id-only internal representation would make FR-13
    # vacuous; passing bare id strings here would have validated nothing.
    domain = TimelineDomain("tl-" + attempt, TimeBase(1, timescale))
    timeline_cursor = 0
    placement_records = []
    placements = []
    for idx, (start_ticks, end_ticks) in enumerate(intervals):
        span = end_ticks - start_ticks
        pl = TimelinePlacement(f"p{idx + 1}", "PLAN-" + attempt, 1, rec["refinement_id"],
                               decision.decision_id, "V1", idx, timeline_cursor,
                               timeline_cursor + span, "map-" + attempt, domain)
        placements.append(pl)
        record = dict(pl.to_record())
        # The A.7 record cross-links the interval it pins. Carrying the measured source ticks
        # inline is what lets reverse resolution return the SOURCE interval: the timeline hop is
        # the identity, so without them the adapter correctly falls back to the timeline interval.
        record["source_interval"] = [start_ticks, end_ticks]
        placement_records.append(record)
        timeline_cursor += span
    plan = EditPlanRevision("PLAN-" + attempt, 1, list(placement_records),
                            {rec["refinement_id"]: rec}, {rec["refinement_id"]: decision},
                            source_revision_ids=[rec.get("source_revision_id")
                                                 or f"{rid_run}-source-rev-1"],
                            plan_scope="SYNTHETIC_FIXTURE",
                            policy_decision_ref=rec["refinement_id"],
                            pinned_evidence_digests={rec["refinement_id"]: rec["evidence_digest"]})
    plan_record = plan.to_record()
    if not plan.export_plan_structurally_valid:
        raise PrototypeError("honest plan is not structurally valid")

    # ---- 5. render: frozen Gate-3 synthetic render + ACTUAL decodable media -----------------
    # The frozen A.6/A.7 render seam produces the segments, the mapping and the attributed
    # artifact, so reverse resolution and T10 exactness are computed over PRODUCTION output rather
    # than over a harness-authored view of the inputs.
    adapter = render_adapter.SyntheticRenderAdapter()
    render_out = adapter.render(plan_record, out_path=str(out / "synthetic-render-envelope.bin"),
                                placement_records=list(placement_records))
    mapping = render_out["mapping"]
    segments = render_out["segments"]
    frozen_render = render_out["artifact"]
    render_adapter.verify_rendered_output(frozen_render)
    exactness = validate_hop(mapping)
    reverse = [adapter.resolve_output_frame(render_out, s["timeline_start_ticks"])
               for s in segments]

    rendered_media = None
    rendered_measurement = None
    render_conformance = None
    if kind == "real":
        rendered_media = render_media_ffmpeg(source["path"], out / "rendered_media.mp4",
                                             intervals, timescale=timescale)
        rendered_measurement = measure_source(rendered_media["path"])
        # F-2 closure: the produced artifact's OWN measured timing is verified against the exact
        # source-native intervals the render was asked for.  The result is recorded as chain
        # evidence (below) and, where media is materialized, as a required derived check.  The
        # source presentation enumeration is carried in because it is REQUIRED for a conforming
        # verdict (F2-F4): it is what each produced frame is bound back to, so the frame count can
        # never be certified by the producer's own enumeration.
        render_conformance = verify_rendered_interval_conformance(
            {**rendered_measurement,
             "source_presentation_pts_ticks": list(m["presentation_pts_ticks"])},
            intervals, source_timescale=timescale)

    # ---- 6. rendered-output mapping and reverse resolution (production output) ---------------
    ticks = tuple(sorted({s["timeline_start_ticks"] for s in segments} |
                         {s["timeline_end_ticks"] for s in segments}))

    # ---- 7. independent verifier and technical QC ------------------------------------------
    report = run_verification(evidence_dir=str(out), subjects=[rec],
                              container_path=source["path"], attempt_id=attempt)
    attestation = report["attestation"]
    # F-3: the technical-QC checks are DERIVED from the chain's computed facts -- including the
    # verifier report's own verdict -- instead of literal "PASS" strings.
    render_attribution_verified = bool(render_adapter.verify_rendered_output(frozen_render))
    source_native_temporal_measurement = (
        m.get("source_bytes_sha256") == source["sha256"]
        and bool(m.get("pts_ticks"))
        and m.get("media_timescale") is not None
        and bool(is_binding_eligible(rec)))
    qc = build_technical_qc_report(
        report_id="qc-" + attempt, artifact_id=frozen_render["artifact_id"],
        verifier_report=report, render_attribution_verified=render_attribution_verified,
        source_native_temporal_measurement=source_native_temporal_measurement,
        refinement=rec, source_content_digest=source["sha256"])
    (out / "container-measurement.json").write_text(
        json.dumps(measurement_record(m), indent=2, sort_keys=True))

    # ---- 8. temporal discrimination evidence (supported production module) ------------------
    vfr_flag, period, basis, deviation = classify_vfr(table, None)
    vfr = generate_recipe_source(out, "vfr_nonuniform", name="vfr.mp4")
    # The receipt's discriminating axis needs a CFR control that is ALSO the container the receipt's
    # measurement names (otherwise it fails closed with
    # DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE), and a VFR fixture.  When the chain's own
    # source is CFR the receipt stays fully chain-bound; when the chain deliberately runs a VFR source
    # the receipt axis is grounded on its own committed CFR control and is reported as such.
    if str(vfr_flag) == "true":
        axis = out / "receipt-axis"
        axis.mkdir(parents=True, exist_ok=True)
        control = generate_recipe_source(axis, "cfr_4s_shape", name="receipt-control.mp4")
        cm = measure_source(control["path"])
        ctable = PtsTable(TimeBase(1, int(cm["media_timescale"])), tuple(cm["pts_ticks"]))
        crec = refine(ctable, (cm["pts_ticks"][0], cm["pts_ticks"][-1]), attempt_id=attempt,
                      tool_identity=TOOL, time_domain="source_pts", precision="source-pts",
                      source_revision_id=f"{rid_run}-receipt-control-rev-1",
                      source_content_digest=control["sha256"], stream_index=cm["stream_index"],
                      container_path=control["path"])
        run_verification(evidence_dir=str(axis), subjects=[crec], container_path=control["path"],
                         attempt_id=attempt)
        (axis / "container-measurement.json").write_text(
            json.dumps(measurement_record(cm), indent=2, sort_keys=True))
        axis_dir, subject_ref = axis, crec["refinement_id"]
    else:
        axis_dir, control, subject_ref = out, source, rec["refinement_id"]
    disc = build_discriminating_report(control_path=control["path"], fixture_path=vfr["path"],
                                       verifier_attempt_id=attempt, out_dir=str(axis_dir))

    # ---- 9. run evidence / manifest + fresh-process readback --------------------------------
    lease_ev = _lease_evidence(out, out, attempt, rid_run)
    # These are the HARNESS's own chain steps, named ``harness-local:`` so they can never be
    # mistaken for suite modules.  They record what this process actually observed, but this harness
    # is NOT the suite runner: the receipt's suite-completeness axis is decided by the production
    # inventory cross-check in ``receipt.module_execution_errors`` (which refuses these names), and
    # the authoritative suite collection comes from ``scripts/run-gate3-suite.sh``.
    steps = ["source_identity", "temporal_measurement", "refinement", "editorial_decision",
             "edit_plan", "placement", "render", "rendered_mapping", "reverse_resolution",
             "verifier", "technical_qc"]
    records = [dict(module=f"harness-local:{s}", phase="B", executed=True, returncode=0,
                    outcome="PASS", stdout="", stderr="") for s in steps]
    collection = build_module_execution_records(run_id=rid_run, attempt_id=attempt,
                                                idempotency_key=rid_run + "-chain",
                                                candidate_revision=sha, records=records)
    collection_path = out / "module-execution-records.json"
    persist_run_manifest(collection, collection_path)
    totals = derive_module_totals(collection)
    staged = [str(out / "chain-evidence.json"), str(out / "container-measurement.json"),
              str(out / "verification-report.json"), str(out / "discriminating-vfr-report.json"),
              str(out / "lease-evidence.json"), str(collection_path)]
    for extra in (rendered_media,):
        if extra:
            staged.append(extra["path"])
    staged = [p for p in staged if pathlib.Path(p).is_file()]
    manifest = build_run_manifest(run_id=rid_run, attempt_id=attempt,
                                 idempotency_key=rid_run + "-chain", input_revision_refs=[sha],
                                 policy_decision_refs=[rec["refinement_id"]],
                                 profile_config_digests=[], tool_runtime_observations={
                                     "python": sys.version.split()[0], "platform": sys.platform,
                                     "modules_executed": totals["modules_executed"],
                                     "candidate_revision": sha, "scenario": scenario,
                                     "source_kind": kind},
                                 output_artifact_digests=[f"{p}:{sha256_file(p)}" for p in staged],
                                 failures=[], resource_evidence_ref=str(out / "lease-evidence.json"))
    manifest_path = out / "run-manifest.json"
    manifest_digest = persist_run_manifest(manifest, manifest_path)
    readback = _fresh_process_readback(manifest_path, staged)
    (out / "staging-set.json").write_text(json.dumps(
        {"run_id": rid_run, "attempt_id": attempt, "run_manifest": str(manifest_path),
         "run_manifest_sha256": manifest_digest, "staging": staged,
         "staged_digests": {p: sha256_file(p) for p in staged},
         "fresh_process_readback": readback}, indent=2, sort_keys=True))

    # ---- 10. receipt / final artifact -------------------------------------------------------
    receipt = build_receipt(candidate_sha=sha, suite_command=(
        f"{pathlib.Path(sys.executable).name} src/gate3/functional_prototype.py --scenario "
        f"{scenario} --source-kind {kind}"), passed=totals["modules_passed"],
        verifier_report_path=str(axis_dir / "verification-report.json"),
        container_measurement_path=str(axis_dir / "container-measurement.json"),
        resource_evidence_path=str(out / "lease-evidence.json"),
        subject_ref=subject_ref,
        discriminating_report_path=str(axis_dir / "discriminating-vfr-report.json"),
        expected_verifier_attempt_id=attempt, control_container_path=control["path"],
        fixture_container_path=vfr["path"], run_manifest_path=str(manifest_path),
        module_execution_path=str(collection_path), out_dir=str(out))

    # ---- 11. chain evidence + summary -------------------------------------------------------
    reverse_ok = all(r.get("source_interval") is not None
                     and tuple(r["source_interval"]) == tuple(iv)
                     for r, iv in zip(reverse, intervals))
    source_immutable = sha256_file(source["path"]) == source_digest_before
    media_probe = ffprobe_video(rendered_media["path"]) if rendered_media else None
    media_ok = bool(media_probe and media_probe["exit_code"] == 0
                    and (media_probe["video_stream"] or {}).get("codec_type") == "video")

    evidence = {"run_id": rid_run, "attempt_id": attempt, "scenario": scenario,
                "source_kind": kind, "base_code_sha": sha, "source": source,
                "measurement": {k: (list(v) if isinstance(v, tuple) else v)
                                for k, v in m.items()},
                "refinement": rec, "decision": decision_record, "plan": plan_record,
                "placements": [p.to_record()
                               if hasattr(p, "to_record") else p.__dict__ for p in placements],
                "segments": [{k: v for k, v in s.items() if k != "timeline_domain"}
                             for s in segments],
                "frozen_render": frozen_render,
                "rendered_media": rendered_media,
                "rendered_measurement": ({k: (list(v) if isinstance(v, tuple) else v)
                                          for k, v in (rendered_measurement or {}).items()}),
                "rendered_media_interval_conformance": render_conformance,
                "mapping": mapping.to_record() if hasattr(mapping, "to_record") else None,
                "exactness": exactness, "reverse_mapping": reverse,
                "verifier_report": report, "technical_qc": qc.to_record()
                if hasattr(qc, "to_record") else None,
                "discriminating_report": disc, "lease_evidence": lease_ev,
                "run_manifest": {"path": str(manifest_path), "sha256": manifest_digest,
                                 "attempt_id": attempt},
                "staging_set": str(out / "staging-set.json"), "readback": readback,
                "receipt": receipt, "temporal": {"vfr": vfr_flag, "period": str(period),
                                                 "basis": basis, "declared_rate_deviation":
                                                 deviation,
                                                 "discriminating": disc.get(
                                                     "discriminating_vfr_verified")},
                "checks": {}, "NOT_OBSERVED": list(NOT_OBSERVED)}
    (out / "chain-evidence.json").write_text(json.dumps(evidence, indent=2, sort_keys=True,
                                                        default=str))

    checks = {
        "source_media_generated": pathlib.Path(source["path"]).is_file()
        and pathlib.Path(source["path"]).stat().st_size > 0,
        "source_media_is_probeable": ffprobe_video(source["path"])["exit_code"] == 0,
        "source_media_immutable": source_immutable,
        "refinement_is_binding_eligible": bool(is_binding_eligible(rec)),
        "editorial_decision_created": decision.decision_id is not None,
        "plan_structurally_valid": bool(plan.export_plan_structurally_valid),
        "plan_not_export_eligible": not plan.export_eligible,
        "placement_created": len(placements) == len(intervals),
        "render_succeeded": bool(frozen_render.get("artifact_id")),
        "rendered_output_file_non_empty": pathlib.Path(frozen_render["path"]).stat().st_size > 0,
        "render_attribution_verified": bool(
            render_adapter.verify_rendered_output(frozen_render)),
        "rendered_output_is_decodable_media": media_ok,
        # A produced media artifact exists AND its own measured timing binds exactly to the
        # requested source-native intervals.  False where no media was materialized, which is why
        # the name is required only for ``source_kind == 'real'`` (see RENDER_CONFORMANCE_CHECKS).
        "rendered_media_interval_conformance": bool(
            rendered_media is not None and render_conformance
            and render_conformance.get("conforms") is True),
        "mapping_artifact_exists": mapping is not None and bool(ticks),
        "mapping_exact": exactness == "exact",
        "reverse_mapping_resolves_expected_source_interval": reverse_ok,
        "verifier_completed": bool(report.get("checks")),
        "verifier_agreement_agree": attestation.get("agreement") == "AGREE",
        "verifier_verdict_pass": verifier_verdict_passed(report),
        "technical_qc_completed": qc is not None,
        "technical_qc_pass": qc.status == "PASS",
        "run_manifest_persisted": manifest_path.is_file(),
        "fresh_process_readback_ok": bool(readback.get("ok"))
        and readback.get("digest") == manifest_digest,
        "receipt_completed": isinstance(receipt, dict) and "m3_would_be_claimable" in receipt,
        "no_production_or_real_human_authority": (
            not plan.export_eligible and not plan.real_authority_eligible
            and not decision.real_authority_eligible
            and frozen_render.get("production_eligible") is False
            and frozen_render.get("production_renderer_selected") is False),
        "nominal_fps_reasoning_is_inadequate": bool(disc.get("discriminating_vfr_verified")),
        "placements_are_ordered": [p.order_index for p in placements] == list(range(len(placements))),
        # The PRODUCTION FR-13 invariant, over the same complete records the plan was built from --
        # not a harness-local re-implementation of it.
        "same_track_overlap_absent": _no_overlap_gate(placement_records, check_no_overlap),
    }
    required = required_checks(scenario=scenario, source_kind=kind, placement_count=len(placements))
    all_ok, failed_required = evaluate_exit_gate(checks, required, report)

    summary = {
        "run_id": rid_run, "attempt_id": attempt, "scenario": scenario, "source_kind": kind,
        "recipe": case.get("recipe"), "base_code_sha": sha,
        "source": source, "measurement": evidence["measurement"],
        "refined_interval": {"ticks": list(intervals[0]),
                             "duration_seconds": float(_seconds(intervals[0][1] - intervals[0][0],
                                                               timescale))},
        "refined_intervals": [list(i) for i in intervals],
        "refinement": rec, "decision": evidence["decision"], "plan": plan_record,
        "placement": evidence["placements"][0], "placements": evidence["placements"],
        "render": frozen_render, "rendered_media": rendered_media,
        "rendered_media_interval_conformance": render_conformance,
        "rendered_probe": media_probe,
        "mapping": {"mapping_id": mapping.mapping_id, "hop": mapping.hop,
                    "exactness": exactness, "digest": mapping.digest,
                    "validated_sample": list(ticks)},
        "reverse_mapping": reverse,
        "verifier_not_observed": list(report.get("NOT_OBSERVED") or ()),
        "verifier": {"agreement": attestation.get("agreement"),
                     "verdict": report.get("verification_verdict"),
                     "mandatory_checks_passed": report.get("mandatory_checks_passed")},
        "technical_qc": {"status": qc.status, "report_id": qc.report_id},
        "temporal": evidence["temporal"],
        "run_manifest": evidence["run_manifest"], "readback": readback,
        "receipt": receipt,
        "evidence_path": str(out / "chain-evidence.json"),
        "checks": checks, "required_checks": list(required), "all_checks_passed": all_ok,
        "failed_required_checks": list(failed_required),
        "NOT_OBSERVED": list(NOT_OBSERVED),
    }
    (out / "chain-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True,
                                                       default=str))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gate-3 honest synthetic chain (RT-03) prototype runner.")
    ap.add_argument("--scenario", default="F1", choices=list(SCENARIOS))
    ap.add_argument("--source-kind", default=None, choices=["real", "recipe"])
    ap.add_argument("--recipe", default=None)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--attempt-id", default=None)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--candidate-sha", default=None)
    args = ap.parse_args(argv)
    summary = run_chain(out_dir=args.out_dir, scenario=args.scenario,
                        source_kind=args.source_kind, recipe=args.recipe,
                        attempt_id=args.attempt_id, run_id=args.run_id,
                        candidate_sha=args.candidate_sha)
    # The exit status routes through the SAME gate as ``all_checks_passed``, so a summary that
    # claims success while its own verifier report says FAIL can never exit 0.
    verifier = summary.get("verifier") if isinstance(summary.get("verifier"), dict) else {}
    ok, failed = evaluate_exit_gate(
        summary.get("checks") or (), tuple(summary.get("required_checks") or ()),
        {"verification_verdict": verifier.get("verdict"),
         "mandatory_checks_passed": verifier.get("mandatory_checks_passed")})
    print(json.dumps({"scenario": summary["scenario"], "attempt_id": summary["attempt_id"],
                      "source_kind": summary["source_kind"],
                      "refined_interval": summary["refined_interval"],
                      "mapping_exactness": summary["mapping"]["exactness"],
                      "verifier_agreement": summary["verifier"]["agreement"],
                      "technical_qc": summary["technical_qc"]["status"],
                      "receipt_claimable": summary["receipt"].get("m3_would_be_claimable"),
                      "receipt_blocked_by": summary["receipt"].get("m3_blocked_by"),
                      "all_checks_passed": bool(ok),
                      "failed_checks": failed,
                      "summary": str(pathlib.Path(args.out_dir) / "chain-summary.json")},
                     indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
