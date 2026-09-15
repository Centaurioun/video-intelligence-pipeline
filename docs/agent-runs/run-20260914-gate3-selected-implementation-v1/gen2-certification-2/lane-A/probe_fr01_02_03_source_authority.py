#!/usr/bin/env python3
"""Certifier A (authority/spec) independent probes for FR-01 / FR-02 / FR-03.

Every probe is derived from the authority text FIRST (contract Sec.4 FR-01..FR-03, contract Sec.2
T1/T2/T5/T8/T9/T10, CANONICAL_CONTRACTS Sec.4, Appendix A.3) and then executed against the
production entry points. Nothing here reads a prior certifier memo or the freeze artifact's claims.

Run:  PYTHONPATH=src python3 <this file>
"""
import copy, hashlib, json, os, pathlib, struct, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / "src"))

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact, _parse_ctts, _parse_elst
from gate3.fixturegen import generate_fixture
from gate3.ordinal import FrameOrdinalBasis
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import measurement_record
from gate3.refinement import (
    is_binding_eligible, is_structurally_eligible, refine, recompute_tail,
)

TOOL = {"name": "certA-probe", "version": "1"}
RESULTS = []


def check(tag, ok, detail=""):
    RESULTS.append((tag, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {tag}  {detail}")


def note(tag, detail):
    print(f"NOTE  {tag}  {detail}")


def binding_entry(record):
    for entry in record.get("validation_results") or ():
        if isinstance(entry, dict) and entry.get("check") == "C2_named_byte_binding":
            return entry
    return None


def tmpdir():
    return tempfile.TemporaryDirectory(prefix="certA-fr010203-")


def main():
    os.environ.pop("GATE3_ARTIFACT_ROOT", None)

    # ------------------------------------------------------------------ FR-01
    with tmpdir() as d:
        fx = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])

        honest = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                       time_domain="source_pts", precision="source-pts",
                       source_revision_id="rev", source_content_digest=fx["sha256"],
                       stream_index=0, container_path=fx["path"])
        check("FR-01.honest_named_bytes_binds", is_binding_eligible(honest) is True,
              f"refinement_id={honest.get('refinement_id')}")

        # Caller-provided table/digest/stream alone cannot create authority (FR-01 core clause).
        no_bytes = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                          time_domain="source_pts", precision="source-pts",
                          source_revision_id="rev", source_content_digest=fx["sha256"],
                          stream_index=0)
        check("FR-01.no_named_bytes_refused",
              no_bytes.get("blocked") == "BYTE_BOUND_SOURCE_AUTHORITY_REQUIRED"
              and is_binding_eligible(no_bytes) is False,
              f"blocked={no_bytes.get('blocked')!r}")

        # Forged digest (invented, real wrong-byte digest shape) against named bytes.
        forged_digest = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                               time_domain="source_pts", precision="source-pts",
                               source_revision_id="rev", source_content_digest="b" * 64,
                               stream_index=0, container_path=fx["path"])
        check("FR-01.forged_digest_refused",
              forged_digest.get("blocked") == "SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES"
              and is_binding_eligible(forged_digest) is False
              and forged_digest.get("produced_by_gate3_refinement_attempt") is False,
              f"blocked={forged_digest.get('blocked')!r}")

        # Wrong stream against the named bytes.
        wrong_stream = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                              time_domain="source_pts", precision="source-pts",
                              source_revision_id="rev", source_content_digest=fx["sha256"],
                              stream_index=3, container_path=fx["path"])
        check("FR-01.wrong_stream_refused",
              wrong_stream.get("blocked") == "STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES",
              f"blocked={wrong_stream.get('blocked')!r}")

        # Forged enumeration: a NON-contiguous caller table (a contiguous sub-sequence is
        # explicitly admissible, so dropping the tail alone would be a wrong probe).
        forged_table = PtsTable(TimeBase(1, m["media_timescale"]), (0, 25, 50))
        forged_enum = refine(forged_table, (0, 25), attempt_id="a", tool_identity=TOOL,
                             time_domain="source_pts", precision="source-pts",
                             source_revision_id="rev", source_content_digest=fx["sha256"],
                             stream_index=0, container_path=fx["path"])
        check("FR-01.forged_enumeration_refused",
              forged_enum.get("blocked") == "ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES",
              f"blocked={forged_enum.get('blocked')!r}")

        # Forged timescale.
        forged_tb = PtsTable(TimeBase(1, 90000), m["pts_ticks"])
        forged_ts = refine(forged_tb, (0, 50), attempt_id="a", tool_identity=TOOL,
                           time_domain="source_pts", precision="source-pts",
                           source_revision_id="rev", source_content_digest=fx["sha256"],
                           stream_index=0, container_path=fx["path"])
        check("FR-01.forged_time_base_refused",
              forged_ts.get("blocked") == "TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES",
              f"blocked={forged_ts.get('blocked')!r}")

        # Absent named bytes.
        absent = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                        time_domain="source_pts", precision="source-pts",
                        source_revision_id="rev", source_content_digest=fx["sha256"],
                        stream_index=0, container_path=str(pathlib.Path(d) / "nope.mp4"))
        check("FR-01.absent_bytes_refused",
              absent.get("blocked") == "CONTAINER_UNMEASURABLE",
              f"blocked={absent.get('blocked')!r}")

        # Post-hoc tamper of an honest binding record: the AUTHORITATIVE predicate must re-measure.
        t1 = copy.deepcopy(honest)
        binding_entry(t1)["pts_ticks"] = [0, 13, 25, 38, 50, 63, 75, 88, 999]
        check("FR-01.tampered_enumeration_after_production_refused",
              is_binding_eligible(t1) is False, "entry pts_ticks rewritten post-production")

        t2 = copy.deepcopy(honest)
        binding_entry(t2)["byte_authority"]["container_path"] = str(pathlib.Path(d) / "nope.mp4")
        check("FR-01.tampered_byte_authority_path_refused",
              is_binding_eligible(t2) is False, "byte_authority points at absent bytes")

        # Cross-container swap: honest record from fixture X, byte_authority re-pointed at fixture Y
        # (bytes that DO exist and DO measure) must be refused because the digest no longer matches.
        other = generate_fixture("vfr_nonuniform", d, out_name="other.mp4")
        t3 = copy.deepcopy(honest)
        binding_entry(t3)["byte_authority"]["container_path"] = other["path"]
        check("FR-01.cross_container_swap_refused",
              is_binding_eligible(t3) is False, "byte_authority re-pointed at different real bytes")

        # The entry's own declared digest is re-checked against the resolved digest.
        t4 = copy.deepcopy(honest)
        binding_entry(t4)["source_bytes_sha256"] = "c" * 64
        check("FR-01.entry_digest_tamper_refused",
              is_binding_eligible(t4) is False, "entry source_bytes_sha256 rewritten")

        # ---- persisted measurement artifact route (FR-01 second disjunct)
        artifact = measurement_record(m)
        facts, reason = verified_measurement_artifact(artifact, require_resolved_bytes=True)
        check("FR-01.persisted_artifact_without_named_bytes_refused",
              facts is None and reason == "MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED",
              f"reason={reason!r}")

        art_false_listing = dict(artifact, files_hashing_to_declared_digest=[str(pathlib.Path(d) / "nope.mp4")])
        facts, reason = verified_measurement_artifact(art_false_listing, require_resolved_bytes=True)
        check("FR-01.persisted_artifact_false_file_listing_refused",
              facts is None and reason == "MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED",
              f"reason={reason!r}")

        art_wrong_digest = dict(artifact, source_path=fx["path"], source_bytes_sha256="d" * 64)
        facts, reason = verified_measurement_artifact(art_wrong_digest, require_resolved_bytes=True)
        check("FR-01.persisted_artifact_declared_digest_not_matching_its_bytes_refused",
              facts is None and reason == "MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED",
              f"reason={reason!r}")

        # Honest byte-resolved artifact binds.
        art_ok = dict(artifact, source_path=fx["path"])
        apath = pathlib.Path(d) / "measurement.json"
        apath.write_text(json.dumps(art_ok))
        via_artifact = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                              time_domain="source_pts", precision="source-pts",
                              source_revision_id="rev", source_content_digest=fx["sha256"],
                              stream_index=0, measurement_artifact_path=str(apath))
        check("FR-01.honest_persisted_artifact_binds",
              is_binding_eligible(via_artifact) is True,
              f"derivation={binding_entry(via_artifact).get('derivation')!r}")

        # Byte-resolved artifact whose DECLARED FACTS contradict the resolved bytes is refused.
        art_bad_facts = dict(art_ok, nb_frames=999)
        bpath = pathlib.Path(d) / "measurement-badfacts.json"
        bpath.write_text(json.dumps(art_bad_facts))
        bad_facts = refine(table, (0, 50), attempt_id="a", tool_identity=TOOL,
                           time_domain="source_pts", precision="source-pts",
                           source_revision_id="rev", source_content_digest=fx["sha256"],
                           stream_index=0, measurement_artifact_path=str(bpath))
        check("FR-01.persisted_artifact_facts_contradicting_bytes_refused",
              bad_facts.get("blocked") in
              ("MEASUREMENT_ARTIFACT_NB_FRAMES_INCONSISTENT_WITH_PTS",
               "MEASUREMENT_ARTIFACT_FACTS_DO_NOT_MATCH_NAMED_BYTES")
              and is_binding_eligible(bad_facts) is False,
              f"blocked={bad_facts.get('blocked')!r}")

        # Source-pts sub-sequence table is permitted (documented), but the emitted binding entry must
        # still carry the FULL measured presentation enumeration.
        sub = refine(PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"][1:5])),
                     (13, 50), attempt_id="a", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=fx["sha256"],
                     stream_index=0, container_path=fx["path"])
        check("FR-01.subsequence_table_entry_still_names_full_measured_enumeration",
              is_binding_eligible(sub) is True
              and tuple(binding_entry(sub)["pts_ticks"]) == tuple(m["pts_ticks"]),
              f"entry_pts={tuple(binding_entry(sub)['pts_ticks'])}")

    # ------------------------------------------------------------------ FR-02
    with tmpdir() as d:
        # duplicate PTS retained -> distinct 0-based presentation ordinals.
        dup = generate_fixture("duplicate_pts_retained", d, out_name="dup.mp4")
        dm = parse_iso_bmff_timing(dup["path"])
        note("FR-02.duplicate_pts_measured_ticks", f"{tuple(dm['pts_ticks'])}")
        dtable = PtsTable(TimeBase(1, dm["media_timescale"]), dm["pts_ticks"])
        basis = FrameOrdinalBasis(dtable, dedupe_policy="RETENTION", ordering="presentation")
        ords = dtable.ordinals_of(5) if 5 in dtable.ticks else ()
        check("FR-02.duplicate_pts_retains_distinct_ordinals", len(ords) == 2 and ords == (1, 2),
              f"ordinals_of(5)={ords} basis_count={basis.count()}")
        try:
            dtable.ordinal_of(5)
            ambiguous_raised = False
        except ValueError:
            ambiguous_raised = True
        check("FR-02.ambiguous_tick_collapse_refused", ambiguous_raised,
              "ordinal_of(ambiguous) must require an occurrence")
        drec = refine(dtable, (0, 4), attempt_id="a", tool_identity=TOOL,
                      time_domain="source_frame", precision="source-frame",
                      source_revision_id="rev", source_content_digest=dup["sha256"],
                      stream_index=0, container_path=dup["path"])
        check("FR-02.source_frame_record_binds_over_retained_enumeration",
              is_binding_eligible(drec) is True,
              f"start/end={drec.get('start_ticks')}/{drec.get('end_ticks')} ordinals, "
              f"basis={drec.get('frame_ordinal_basis')}")
        # source_frame endpoints are ordinals, not ticks: (0,2) covers ticks (0,5).
        drec2 = refine(dtable, (0, 2), attempt_id="a", tool_identity=TOOL,
                       time_domain="source_frame", precision="source-frame",
                       source_revision_id="rev", source_content_digest=dup["sha256"],
                       stream_index=0, container_path=dup["path"])
        check("FR-02.source_frame_ordinal_not_tick",
              drec2.get("start_ticks") == 0 and drec2.get("end_ticks") == 2
              and drec2["method"]["derivation"].startswith("retained_presentation_ordinal"),
              f"end_ticks={drec2.get('end_ticks')} derivation={drec2['method']['derivation']!r}")

        # decode-order ordinal basis is refused outright.
        try:
            FrameOrdinalBasis(dtable, dedupe_policy="RETENTION", ordering="decode")
            decode_ok = False
        except ValueError:
            decode_ok = True
        check("FR-02.decode_order_ordinal_basis_refused", decode_ok, "ordering='decode'")

        # reorder (B-frame) fixture: the emitted pts_ticks is decode-order composition PTS.
        ro = generate_fixture("ctts_reorder_signed", d, out_name="ro.mp4")
        rm = parse_iso_bmff_timing(ro["path"])
        note("FR-02.reorder_pts_ticks", f"{tuple(rm['pts_ticks'])}")
        note("FR-02.reorder_presentation_pts_ticks", f"{tuple(rm['presentation_pts_ticks'])}")
        note("FR-02.reorder_dts_ticks", f"{tuple(rm['dts_ticks'])}")
        check("FR-02.reorder_detected_via_measured_bytes",
              rm["has_b_frames"] == 1 and rm["pts_equals_dts"] is False,
              f"has_b_frames={rm['has_b_frames']} pts_equals_dts={rm['pts_equals_dts']}")
        try:
            PtsTable(TimeBase(1, rm["media_timescale"]), rm["pts_ticks"])
            pts_table_built = True
        except ValueError:
            pts_table_built = False
        check("FR-02.decode_order_sequence_is_not_a_pts_table", pts_table_built is False,
              "PtsTable refuses a non-monotonic (decode-order) enumeration")
        rtable = PtsTable(TimeBase(1, rm["media_timescale"]), rm["presentation_pts_ticks"])
        rrec = refine(rtable, (0, 4), attempt_id="a", tool_identity=TOOL,
                      time_domain="source_frame", precision="source-frame",
                      source_revision_id="rev", source_content_digest=ro["sha256"],
                      stream_index=0, container_path=ro["path"])
        check("FR-02.reordered_source_fails_closed_not_false_green",
              is_binding_eligible(rrec) is False and isinstance(rrec.get("blocked"), str),
              f"blocked={rrec.get('blocked')!r}")
        # Re-measurement admits no decode-order masquerade: a hand-forged record carrying the sorted
        # enumeration as its binding entry is refused because the named bytes did not retain it.
        if is_binding_eligible(rrec) is False and isinstance(rrec.get("validation_results"), list):
            pass
        forged = copy.deepcopy(honest)  # honest source_pts record over the CFR fixture
        fe = binding_entry(forged)
        fe["pts_ticks"] = [0, 40, 80, 120]
        fe["nb_frames"] = 4
        fe["byte_authority"]["container_path"] = ro["path"]
        forged["source_content_digest"] = ro["sha256"]
        fe["source_bytes_sha256"] = ro["sha256"]
        forged["time_domain"] = "source_frame"
        forged["precision"] = "source-frame"
        forged["method"]["derivation"] = "retained_presentation_ordinal_start->ordinal_end_half_open"
        forged["method"]["retained_enumeration"] = True
        forged["frame_ordinal_basis"] = {"ordering": "presentation", "dedupe_policy": "RETENTION"}
        forged["start_ticks"] = 0
        forged["end_ticks"] = 3
        forged["end_is_stream_tail"] = False
        check("FR-02.forged_sorted_enumeration_over_reordered_bytes_refused",
              is_binding_eligible(forged) is False
              and is_structurally_eligible(forged) is True,
              "structurally self-consistent but not byte-verified")

        # BLOCKER-3 / MAJOR-B: the AUTHORITATIVE predicate (not only refine()) must bound
        # source_frame endpoints and type-check every identity field on a post-hoc tampered record.
        base_frame = copy.deepcopy(drec2)          # honest binding source_frame [0,2) over 4 frames
        check("FR-02.tamper_matrix_precondition_honest_record_binds",
              is_binding_eligible(base_frame) is True, f"start/end=0/2")
        tamper_cases = [
            ("negative_ordinal", {"start_ticks": -5}),
            ("ordinal_past_retained", {"end_ticks": 5}),
            ("huge_ordinal", {"end_ticks": 10 ** 9}),
            ("degenerate_equal", {"start_ticks": 3, "end_ticks": 3}),
            ("inverted", {"start_ticks": 2, "end_ticks": 1}),
            ("bool_start", {"start_ticks": True}),
            ("float_end", {"end_ticks": 2.0}),
            ("float_stream_index", {"stream_index": 0.0}),
            ("bool_stream_index", {"stream_index": False}),
            ("float_nb_frames_entry", {"__entry__": {"nb_frames": 4.0}}),
            ("bool_nb_frames_entry", {"__entry__": {"nb_frames": True}}),
            ("float_dts_element", {"__entry__": {"dts_ticks": [0.0, 5, 5, 10]}}),
            ("nonint_measured_stream", {"__entry__": {"measured_stream_index": 0.0}}),
            ("tail_end_off_by_one", {"end_is_stream_tail": True, "end_ticks": 3}),
        ]
        for label, patch in tamper_cases:
            rec = copy.deepcopy(base_frame)
            entry_patch = patch.pop("__entry__", None)
            rec.update(patch)
            if entry_patch:
                binding_entry(rec).update(entry_patch)
            check(f"FR-02.authoritative_predicate_refuses_{label}",
                  is_binding_eligible(rec) is False, f"patch={patch or entry_patch}")
        # a legitimate interior sub-interval over the retained enumeration still binds
        ok_int = copy.deepcopy(base_frame)
        ok_int["start_ticks"] = 1
        ok_int["end_ticks"] = 3
        check("FR-02.authoritative_predicate_admits_interior_ordinal_interval",
              is_binding_eligible(ok_int) is True, "start/end=1/3")

        # ambiguous multi-video track must require an explicit selector.
        amb = generate_fixture("multitrack_video_ambiguous", d, out_name="amb.mp4")
        try:
            parse_iso_bmff_timing(amb["path"])
            ambiguous_ok = False
        except ValueError as exc:
            ambiguous_ok = "ambiguous container" in str(exc)
        check("FR-02.ambiguous_multitrack_fails_closed", ambiguous_ok, "no selector supplied")
        sel = parse_iso_bmff_timing(amb["path"], selected_stream_index=1)
        check("FR-02.explicit_selected_stream_resolves",
              sel["stream_index"] == 1 and sel["stream_identity_derivation"] == "explicitly_selected_trak_ordinal",
              f"stream_index={sel['stream_index']} derivation={sel['stream_identity_derivation']}")
        # selecting a non-video trak index is refused
        av = generate_fixture("audio_then_video", d, out_name="av.mp4")
        try:
            parse_iso_bmff_timing(av["path"], selected_stream_index=0)
            nonvideo_refused = False
        except ValueError:
            nonvideo_refused = True
        check("FR-02.non_video_selected_stream_refused", nonvideo_refused, "trak 0 is soun")
        sole = parse_iso_bmff_timing(av["path"])
        check("FR-02.sole_video_trak_selected_when_audio_precedes",
              sole["stream_index"] == 1 and sole["stream_identity_derivation"] == "sole_timing_bearing_video_trak",
              f"stream_index={sole['stream_index']}")

        # edit-list forms fail closed
        for recipe, label in (("elst_empty", "empty"), ("elst_multi_segment", "multi_segment"),
                              ("elst_negative_origin", "negative_origin")):
            e = generate_fixture(recipe, d, out_name=f"{recipe}.mp4")
            try:
                parse_iso_bmff_timing(e["path"])
                refused = False
            except ValueError:
                refused = True
            check(f"FR-02.elst_{label}_refused", refused, recipe)

        # non-zero edit-list origin is measured and refused (no silent reinterpretation)
        onz = generate_fixture("origin_nonzero", d, out_name="onz.mp4")
        om = parse_iso_bmff_timing(onz["path"])
        check("FR-02.nonzero_origin_measured",
              om.get("presentation_origin_ticks") == 125,
              f"presentation_origin_ticks={om.get('presentation_origin_ticks')}")
        onz_rec = refine(PtsTable(TimeBase(1, om["media_timescale"]), om["pts_ticks"]),
                         (0, 25), attempt_id="a", tool_identity=TOOL,
                         time_domain="source_pts", precision="source-pts",
                         source_revision_id="rev", source_content_digest=onz["sha256"],
                         stream_index=0, container_path=onz["path"])
        check("FR-02.edit_list_origin_not_applied_refused",
              onz_rec.get("blocked") == "EDIT_LIST_ORIGIN_NOT_APPLIED",
              f"blocked={onz_rec.get('blocked')!r}")

        # unsupported ctts forms (predicate-level, crafted box bytes: size+type then v+flags+body)
        def ctts_box(version, body):
            payload = bytes([version]) + b"\0\0\0" + body
            return struct.pack(">I", 8 + len(payload)) + b"ctts" + payload

        def ctts_parse(version, body, sample_count):
            raw = ctts_box(version, body)
            return _parse_ctts(raw, (8, len(raw), 0), sample_count)

        try:
            ctts_parse(2, struct.pack(">I", 0), 1)
            v2_refused = False
        except ValueError:
            v2_refused = True
        check("FR-02.ctts_unsupported_version_refused", v2_refused, "version=2")
        iso_zero_run = struct.pack(">I", 1) + struct.pack(">Ii", 0, 0)
        try:
            ctts_parse(1, iso_zero_run, 5)
            zero_run_refused = False
        except ValueError as exc:
            zero_run_refused = "zero-length" in str(exc)
        check("FR-02.ctts_zero_length_run_refused", zero_run_refused, "run_count=0 for 5 samples")
        short = struct.pack(">I", 1) + struct.pack(">Ii", 1, 5)
        try:
            ctts_parse(1, short, 5)
            short_refused = False
        except ValueError as exc:
            short_refused = "cover" in str(exc)
        check("FR-02.ctts_table_not_covering_samples_refused", short_refused, "1 offset for 5 samples")

    # ------------------------------------------------------------------ FR-03
    with tmpdir() as d:
        fx = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        tail = refine(table, (0, m["duration_ts"]), attempt_id="a", tool_identity=TOOL,
                      time_domain="source_pts", precision="source-pts",
                      source_revision_id="rev", source_content_digest=fx["sha256"],
                      stream_index=0, container_path=fx["path"])
        check("FR-03.honest_tail_binds_with_extent_state",
              is_binding_eligible(tail) is True
              and tail.get("end_is_stream_tail") is True
              and tail.get("extent_state") == "DERIVED_NOT_OBSERVED"
              and isinstance(tail.get("tail_measurement_ref"), str)
              and tail["method"]["derivation"] == "pts_start_tick->duration_ts_tail_end",
              f"end={tail.get('end_ticks')} extent_state={tail.get('extent_state')!r}")
        check("FR-03.last_frame_extent_kept_separate",
              tail.get("last_frame_extent") is None
              and any(isinstance(u, dict) and u.get("boundary") == "last_frame_extent"
                      for u in tail.get("uncertainty") or ()),
              "last_frame_extent is null + an UNCERTAIN uncertainty item")

        t = copy.deepcopy(tail)
        t.pop("extent_state", None)
        check("FR-03.tail_without_extent_state_cannot_bind", is_binding_eligible(t) is False,
              "extent_state removed")
        t = copy.deepcopy(tail)
        t["extent_state"] = "OBSERVED_AND_MEASURED"
        check("FR-03.tail_with_unadmitted_extent_state_cannot_bind",
              is_binding_eligible(t) is False, "extent_state='OBSERVED_AND_MEASURED'")
        t = copy.deepcopy(tail)
        t.pop("tail_measurement_ref", None)
        check("FR-03.tail_without_measurement_ref_cannot_bind",
              is_binding_eligible(t) is False, "tail_measurement_ref removed")
        t = copy.deepcopy(tail)
        t["end_ticks"] = tail["end_ticks"] - 1
        check("FR-03.tail_end_disagreeing_with_measured_duration_cannot_bind",
              is_binding_eligible(t) is False,
              f"end_ticks {t['end_ticks']} != measured duration_ts {m['duration_ts']}")
        t = copy.deepcopy(tail)
        for u in t["uncertainty"]:
            if isinstance(u, dict) and "container_facts" in u:
                u["container_facts"] = dict(u["container_facts"], duration_consistency="MISMATCH")
        check("FR-03.tail_without_admissible_end_boundary_evidence_cannot_bind",
              is_binding_eligible(t) is False, "container duration_consistency flipped to MISMATCH")
        # A structural-only (no byte authority) tail record must not bind.
        t = copy.deepcopy(tail)
        binding_entry(t).pop("byte_authority", None)
        check("FR-03.tail_without_byte_authority_cannot_bind", is_binding_eligible(t) is False,
              "byte_authority removed")

        # Public tail recomputation path
        ok, detail = recompute_tail(table, m["duration_ts"], source_content_digest=fx["sha256"],
                                    stream_index=0, container_path=fx["path"])
        check("FR-03.recompute_tail_public_path_binds", ok is True, f"detail={detail}")
        ok2, detail2 = recompute_tail(table, m["duration_ts"], source_content_digest="e" * 64,
                                      stream_index=0, container_path=fx["path"])
        check("FR-03.recompute_tail_wrong_digest_refused", ok2 is False, f"detail={detail2}")

    # ------------------------------------------------------------------ summary
    failed = [tag for tag, ok, _ in RESULTS if not ok]
    print(f"\nTOTAL {len(RESULTS)} probes, {len(RESULTS) - len(failed)} PASS, {len(failed)} FAIL")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
