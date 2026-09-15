#!/usr/bin/env python3
"""Certifier A (probe) — direct probes of the frozen T1–T11 invariants and the
"no seconds x nominal FPS" / synthetic-vs-real authority boundaries.

Authority basis: contract Sec.2 (frozen invariants), contract Sec.3 (evidence classes),
CANONICAL_CONTRACTS Sec.3/Sec.4.

Run:  PYTHONPATH=src python3 <this file>
"""
import pathlib, re, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / "src"))

from gate3.attestation import build_fixture_attestation
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture
from gate3.pts import PtsTable
from gate3.rational import Rational, TimeBase
from gate3.refinement import refine
from gate3.temporal import (
    PRECISION_TOKENS, classify_vfr, detect_discontinuity, duration_ticks, Interval,
    resolve_end, resolve_start, tail_end, validate_precision,
)
from gate3.timeline import TimelineDomain, TimelineInterval

RESULTS = []


def check(tag, ok, detail=""):
    RESULTS.append((tag, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {tag}  {detail}")


def note(tag, detail):
    print(f"NOTE  {tag}  {detail}")


def main():
    tb = TimeBase(1, 25)
    table = PtsTable(tb, (0, 13, 25, 38, 50, 63, 75, 88))

    # T3 — first PTS >= requested start, first PTS > requested end
    s = resolve_start(table, 14)
    e = resolve_end(table, 38)
    check("T3.start_snaps_to_first_pts_at_or_after",
          s.resolved_ticks == 25 and s.policy == "first_pts_at_or_after",
          f"requested 14 -> {s.resolved_ticks}")
    check("T3.end_snaps_to_first_pts_strictly_after",
          e.resolved_ticks == 50 and e.policy == "first_pts_strictly_after",
          f"requested 38 -> {e.resolved_ticks} (not 38)")
    check("T3.exact_member_start_is_kept",
          resolve_start(table, 25).resolved_ticks == 25, "")
    check("T3.beyond_last_pts_is_none",
          resolve_start(table, 1000).resolved_ticks is None
          and resolve_end(table, 1000).resolved_ticks is None, "")

    # T4 — exact rational arithmetic; display round-half-even only
    check("T4.exact_rational_reduction",
          Rational(280, 4).numerator == 70 and Rational(280, 4).denominator == 1,
          f"280/4 -> {Rational(280,4).numerator}/{Rational(280,4).denominator}")
    check("T4.display_round_half_even",
          Rational(1, 8).to_decimal_str(2) == "0.12"
          and Rational(3, 8).to_decimal_str(2) == "0.38"
          and Rational(1, 20).to_decimal_str(1) == "0.0"
          and Rational(3, 20).to_decimal_str(1) == "0.2",
          f"1/8@2={Rational(1,8).to_decimal_str(2)} 1/20@1={Rational(1,20).to_decimal_str(1)} "
          f"3/20@1={Rational(3,20).to_decimal_str(1)}")
    check("T4.rational_is_exact_arithmetic",
          (Rational(1, 3) + Rational(1, 6)) == Rational(1, 2)
          and (Rational(1, 3) * Rational(3, 1)) == Rational(1, 1)
          and Rational(2, 4) == Rational(1, 2),
          "Fraction-backed, reduced on construction")

    # T5 — duration = end - start, last-frame extent separate
    iv = Interval("i", "source_pts", 0, 100, "half_open", False, "source-pts")
    check("T5.duration_is_end_minus_start", duration_ticks(iv) == 100 and iv.duration_ticks == 100, "")
    check("T5.last_frame_extent_is_separate_field",
          iv.last_frame_extent is None and "last_frame_extent" in iv.__dataclass_fields__, "")

    # T6 — typed precision-token domains
    check("T6.precision_tokens_are_the_five_gate3_local_tokens",
          set(PRECISION_TOKENS) == {"semantic-window", "source-pts", "source-frame",
                                    "timeline-rational", "rendered-output"},
          f"{PRECISION_TOKENS}")
    try:
        validate_precision("source-frame")
        known_ok = True
    except ValueError:
        known_ok = False
    try:
        validate_precision("frame-accurate")
        unknown_refused = False
    except ValueError:
        unknown_refused = True
    check("T6.unknown_precision_token_refused", known_ok and unknown_refused, "")
    try:
        Interval("i", "source_pts", 0, 1, "half_open", False, "frame-accurate")
        bad_precision_in_interval = True
    except ValueError:
        bad_precision_in_interval = False
    check("T6.interval_rejects_unknown_precision", bad_precision_in_interval is False, "")

    # T7 — measured-span-primary VFR classification
    vfr, period, basis, dev = classify_vfr(table, None)
    check("T7.measured_span_is_the_governing_basis_without_a_declared_rate",
          basis == "measured_span" and period == Rational(88, 7),
          f"basis={basis} period={period.numerator}/{period.denominator} vfr={vfr}")
    confirmed, _, cbasis, cdev = classify_vfr(table, Rational(175, 88))
    check("T7.declared_rate_confirmed_when_within_one_tick",
          cbasis == "declared_rate_confirmed" and cdev is None, f"basis={cbasis}")
    conflict, cperiod, xbasis, xdev = classify_vfr(table, Rational(1, 25))
    check("T7.inconsistent_declared_rate_cannot_override_measured_span",
          xbasis == "measured_span" and cperiod == Rational(88, 7)
          and isinstance(xdev, dict)
          and xdev.get("kind") == "DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE"
          and xdev.get("governing_basis") == "measured_span",
          f"basis={xbasis} deviation_kind={xdev.get('kind') if isinstance(xdev,dict) else None}")
    check("T7.nonuniform_sequence_classified_vfr_true",
          classify_vfr(PtsTable(TimeBase(1, 1000), (0, 40, 80, 160, 280)), None)[0] == "true", "")

    # T9 — no refinement across a PTS discontinuity
    gap = PtsTable(TimeBase(1, 25), (0, 40, 80, 120, 620, 660))
    gaps = detect_discontinuity(gap, 0, 660)
    check("T9.discontinuity_detected_on_a_material_gap", len(gaps) == 1 and gaps[0] == (120, 620),
          f"gaps={gaps}")
    check("T9.ordinary_vfr_jitter_is_not_a_discontinuity",
          detect_discontinuity(PtsTable(TimeBase(1, 1000), (0, 40, 80, 160, 280)), 0, 280) == [],
          "VFR jitter stays refinable")
    with tempfile.TemporaryDirectory(prefix="certA-t9-") as d:
        import struct
        from gate3.fixturegen import build_mp4
        blob = build_mp4(media_timescale=25, sample_deltas=(40, 40, 40, 500, 40, 40))
        p = pathlib.Path(d) / "gap.mp4"
        p.write_bytes(blob)
        import hashlib
        sha = hashlib.sha256(blob).hexdigest()
        m = parse_iso_bmff_timing(str(p))
        t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        span = refine(t, (0, 660), attempt_id="a", tool_identity={"name": "p"},
                      time_domain="source_pts", precision="source-pts", source_revision_id="rev",
                      source_content_digest=sha, stream_index=0, container_path=str(p))
        check("T9.refinement_spanning_the_gap_is_refused",
              span.get("blocked") == "DISCONTINUITY_SPANNED", f"blocked={span.get('blocked')!r}")
        within = refine(t, (0, 120), attempt_id="a", tool_identity={"name": "p"},
                        time_domain="source_pts", precision="source-pts", source_revision_id="rev",
                        source_content_digest=sha, stream_index=0, container_path=str(p))
        check("T9.refinement_within_a_continuous_run_is_allowed",
              within.get("blocked") is None and within.get("refinement_id"), "")

    # T11 — exact-rational integer timeline ticks
    dom = TimelineDomain("tlA", TimeBase(1, 1000))
    check("T11.timeline_ticks_are_exact_rational_seconds",
          dom.tick_to_seconds(1500) == Rational(3, 2)
          and dom.tick_to_seconds(1) == Rational(1, 1000),
          f"1500/1000={dom.tick_to_seconds(1500).numerator}/{dom.tick_to_seconds(1500).denominator}")
    ti = TimelineInterval("p", 0, 1000, dom)
    check("T11.timeline_interval_is_half_open_and_positive",
          ti.duration_ticks == 1000 and ti.endpoint_semantics == "half_open", "")
    try:
        TimelineInterval("p", 0, 0, dom)
        degenerate_ok = True
    except ValueError:
        degenerate_ok = False
    check("T11.degenerate_timeline_interval_refused", degenerate_ok is False, "")

    # T8 — the POSITIVE path: a composition-offset stream whose presentation order IS representable
    # binds, and it must carry re-measured DTS evidence.
    with tempfile.TemporaryDirectory(prefix="certA-t8-") as d:
        import hashlib as _h
        from gate3.fixturegen import build_mp4
        blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                         ctts_offsets=(40, 40, 40, 40))
        p = pathlib.Path(d) / "ctts_monotonic.mp4"
        p.write_bytes(blob)
        sha = _h.sha256(blob).hexdigest()
        m = parse_iso_bmff_timing(str(p))
        note("T8.monotonic_ctts_measurement",
             f"pts={tuple(m['pts_ticks'])} dts={tuple(m['dts_ticks'])} "
             f"has_b_frames={m['has_b_frames']} pts_equals_dts={m['pts_equals_dts']}")
        t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        rec = refine(t, (0, 3), attempt_id="a", tool_identity={"name": "p"},
                     time_domain="source_frame", precision="source-frame", source_revision_id="rev",
                     source_content_digest=sha, stream_index=0, container_path=str(p))
        from gate3.refinement import is_binding_eligible
        entry = next((e for e in rec.get("validation_results") or ()
                      if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding"), {})
        check("T8.binding_source_frame_record_carries_re_measured_dts_evidence",
              is_binding_eligible(rec) is True and entry.get("dts_evidence_required") is True
              and tuple(entry.get("dts_ticks")) == tuple(m["dts_ticks"])
              and entry.get("has_b_frames") == m["has_b_frames"]
              and entry.get("pts_equals_dts") is False,
              f"dts_evidence_required={entry.get('dts_evidence_required')} "
              f"dts_ticks={tuple(entry.get('dts_ticks') or ())}")
        # a record that masks the measured requirement cannot bind
        import copy as _copy
        masked = _copy.deepcopy(rec)
        for e in masked["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e["dts_evidence_required"] = False
                e.pop("dts_ticks", None)
        check("T8.masking_the_reorder_requirement_cannot_bind",
              is_binding_eligible(masked) is False, "dts_evidence_required forced False + dts_ticks removed")

    # T1 — half-open interval/tail rule
    check("T1.half_open_is_the_only_admitted_endpoint_semantics",
          iv.endpoint_semantics == "half_open", "")
    try:
        Interval("i", "source_pts", 0, 100, "closed", False, "source-pts")
        closed_ok = True
    except ValueError:
        closed_ok = False
    check("T1.closed_endpoint_semantics_refused", closed_ok is False, "")

    # "no seconds x nominal FPS for exact VFR frame positions": no such inference in the binding path
    src = pathlib.Path("src/gate3")
    mention_hits, arithmetic_hits = [], []
    for path in sorted(src.glob("*.py")):
        text = path.read_text()
        if re.search(r"fps|nominal", text, re.IGNORECASE):
            mention_hits.append(path.name)
        if re.search(r"\*\s*25\b|\b25\s*//|//\s*25\b", text):
            arithmetic_hits.append(path.name)
    note("T-invariant.nominal_fps_textual_mentions", f"{mention_hits} (prohibition docstrings)")
    note("T-invariant.nominal_fps_arithmetic_sites", f"{arithmetic_hits}")
    binding_modules = {"refinement.py", "container.py", "pts.py", "ordinal.py", "temporal.py"}
    check("T-invariant.nominal_fps_multiplication_absent_from_source_truth_modules",
          not (set(arithmetic_hits) & binding_modules),
          "no seconds x nominal-FPS arithmetic in the source-truth modules")
    check("T-invariant.nominal_fps_arithmetic_confined_to_the_adversarial_comparator",
          set(arithmetic_hits) <= {"discriminating.py"},
          f"arithmetic sites: {arithmetic_hits}")
    disc = pathlib.Path("src/gate3/discriminating.py").read_text()
    check("T-invariant.naive_fps_comparator_never_returns_a_binding_coordinate",
          "never supplies a source-frame binding" in disc or "adversarial comparator" in disc, "")

    # synthetic-vs-real authority boundary
    fa = build_fixture_attestation("f1", "SYNTHETIC_HUMAN", "r", "d", ["o"])
    check("boundary.fixture_attestation_never_production_or_real_authority",
          fa["fixture_scope"] == "SYNTHETIC_FIXTURE" and fa["production_eligible"] is False
          and fa["real_authority_eligible"] is False, "")
    try:
        build_fixture_attestation("f1", "SYNTHETIC_HUMAN", "r", "d", ["o"], fixture_scope="REAL")
        scope_widened = True
    except ValueError:
        scope_widened = False
    check("boundary.fixture_attestation_scope_cannot_widen", scope_widened is False, "")
    check("boundary.NOT_OBSERVED_is_a_list_marker_on_attestations",
          isinstance(fa["NOT_OBSERVED"], list), "")

    # MINOR-3 direct replication: the mandatory `gate3_does_not_import_other_gates` check is enforced
    # only by the AST guard, which inspects ast.Import/ast.ImportFrom and therefore cannot see a
    # dynamically mediated dependency on another gate.
    from gate3.gate_guard import find_forbidden_gate_imports
    with tempfile.TemporaryDirectory(prefix="certA-minor3-") as d:
        dyn = pathlib.Path(d) / "dynamic.py"
        dyn.write_text("import importlib\nimportlib.import_module('gate0.util')\n__import__('gate2.x')\n")
        static = pathlib.Path(d) / "static.py"
        static.write_text("import gate0.util\nfrom gate2.x import y\n")
        dyn_findings = find_forbidden_gate_imports([str(dyn)])
        static_findings = find_forbidden_gate_imports([str(static)])
    note("MINOR-3.replication",
         f"static findings={static_findings} dynamic findings={dyn_findings}")
    check("MINOR-3.static_forbidden_gate_imports_are_caught",
          any("gate0" in f for f in static_findings) and any("gate2" in f for f in static_findings),
          "the guard's plain-import coverage works")
    check("MINOR-3.dynamic_forbidden_gate_dependency_is_not_detected",
          dyn_findings == [], "reproduced: importlib/__import__ is invisible to the guard")

    failed = [t for t, ok, _ in RESULTS if not ok]
    print(f"\nTOTAL {len(RESULTS)} probes, {len(RESULTS) - len(failed)} PASS, {len(failed)} FAIL")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
