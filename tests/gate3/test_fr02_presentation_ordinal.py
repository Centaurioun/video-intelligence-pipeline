"""FR-02 RED: presentation-order ``source_frame``, selected stream, reorder safety.

Authority: ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md``
§2 frozen invariants T2 (``source_frame`` = 0-based retained presentation-order
ordinal, duplicates retained) and T8 (DTS evidence required with B-frames or
PTS != DTS), §4 FR-02 (BLOCKER) and §8 test discipline.

Required result (contract §4, verbatim): "source-PTS and source-frame are
separate; source-frame is retained presentation ordinal; selected video stream is
explicit; unsupported ``ctts``, edit-list origin mapping, or ambiguous timing
tracks fail closed unless deterministic support is implemented."
Acceptance: "duplicate PTS retain distinct ordinals; decode order cannot
masquerade as source-frame; unsupported timing cannot become binding."

Fixture bytes
-------------
``gate3.fixturegen.generate_fixture``/``scratch_dir`` cannot express ``ctts``,
multiple ``trak`` boxes, multi-segment/empty/negative ``elst`` or a non-video
handler, so this module carries its own minimal ISO-BMFF builder.  Box layout
produced by the builder (all boxes ``>I`` size + 4-byte type + payload; full
boxes are ``payload[0]=version``, ``payload[1:4]=flags``)::

    ftyp  : "isom" + 0x00000200 + "isomiso2mp41"
    moov  : mvhd + N x trak
      mvhd: version 0, >IIII(0,0,timescale,duration) + 80 zero bytes
      trak: tkhd + [edts] + mdia            (tkhd: version 0, flags 3)
        edts: elst
          elst: version 0, >I(entry_count) + entry_count x >IiHH(seg_duration,
                media_time, rate=1, 0)   (media_time is signed; may be -1)
        mdia: mdhd + hdlr + minf
          mdhd: version 0, >IIIIHH(0,0,timescale,duration,language,0)
          hdlr: version 0, 4 zero bytes + handler ("vide"/"soun") + 12 zeros + name
          minf: stbl
            stbl: stsd + stts + [ctts] + stsc + stsz + stco
              stts: version 0, >I(run_count) + run_count x >II(count,delta)  (decode)
              ctts: version 1, >I(entry_count) + entry_count x >i(offset); the
                    media PTS of sample i is DTS(i) + offset(i), so signed
                    negative offsets are the B-frame reorder case.
    mdat  : 8 zero bytes

The builder is test-local on purpose: adding a ``ctts``/reorder/duplicate/
multi-track recipe to ``src/gate3/fixturegen.py`` plus an entry in
``tests/gate3/fixtures/catalog.json`` is a required GREEN-lane item, and neither
path is owned by this RED lane.

No real/protected media, no network, no provider/model calls.  Every fixture is
written into ``scratch_dir`` (/tmp or ``GATE3_ARTIFACT_ROOT``).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.ordinal import FrameOrdinalBasis, dts_evidence_required
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine

TOOL = {"name": "gate3-fr02-red", "version": "0.1"}

# --------------------------------------------------------------- box builder
def _box(kind, payload):
    return struct.pack(">I", 8 + len(payload)) + kind + payload


def _full(kind, version, payload, flags=0):
    return _box(kind, struct.pack(">B", version) + flags.to_bytes(3, "big") + payload)


def _ftyp():
    return _box(b"ftyp", b"isom" + struct.pack(">I", 0x200) + b"isomiso2mp41")


def _mvhd(timescale, duration):
    return _full(b"mvhd", 0, struct.pack(">IIII", 0, 0, timescale, duration) + b"\0" * 80)


def _tkhd(track, duration):
    return _full(b"tkhd", 0, struct.pack(">II", 0, track) + b"\0" * 4 + struct.pack(">I", duration) + b"\0" * 64, flags=3)


def _mdhd(timescale, duration):
    return _full(b"mdhd", 0, struct.pack(">IIIIHH", 0, 0, timescale, duration, 0x55C4, 0))


def _hdlr(handler=b"vide"):
    return _full(b"hdlr", 0, b"\0" * 4 + handler + b"\0" * 12 + b"Synthetic\0")


def _stsd():
    entry = struct.pack(">I", 16) + b"synt" + b"\0" * 6 + struct.pack(">H", 1)
    return _full(b"stsd", 0, struct.pack(">I", 1) + entry)


def _stts(deltas):
    runs = []
    for delta in deltas:
        if runs and runs[-1][1] == delta:
            runs[-1][0] += 1
        else:
            runs.append([1, delta])
    return _full(b"stts", 0, struct.pack(">I", len(runs)) + b"".join(struct.pack(">II", c, d) for c, d in runs))


def _ctts(offsets):
    """Composition offsets (version 1, signed): PTS(i) = DTS(i) + offset(i)."""
    payload = struct.pack(">I", len(offsets)) + b"".join(struct.pack(">i", int(o)) for o in offsets)
    return _full(b"ctts", 1, payload)


def _tables(count):
    return (_full(b"stsc", 0, struct.pack(">I", 1) + struct.pack(">III", 1, count, 1)) +
            _full(b"stsz", 0, struct.pack(">II", 0, count)) +
            _full(b"stco", 0, struct.pack(">I", 1) + struct.pack(">I", 0)))


def _elst(media_times):
    """One `elst` segment per entry; `media_times` may be empty or negative."""
    payload = struct.pack(">I", len(media_times))
    for media_time in media_times:
        payload += struct.pack(">IiHH", 1000, int(media_time), 1, 0)
    return _full(b"elst", 0, payload)


def _trak(deltas, *, timescale=1000, handler=b"vide", ctts_offsets=None, edit_media_times=None, track=1):
    duration = sum(deltas)
    stbl_children = _stsd() + _stts(deltas)
    if ctts_offsets is not None:
        stbl_children += _ctts(tuple(ctts_offsets))
    stbl_children += _tables(len(deltas))
    mdia = _box(b"mdia", _mdhd(timescale, duration) + _hdlr(handler) + _box(b"minf", _box(b"stbl", stbl_children)))
    edts = _box(b"edts", _elst(list(edit_media_times))) if edit_media_times is not None else b""
    return _box(b"trak", _tkhd(track, duration) + edts + mdia)


def _movie(*traks, timescale=1000, movie_duration=0):
    """`movie_duration` only fills `mvhd`, which the Gate-3 parser does not read."""
    return _ftyp() + _box(b"moov", _mvhd(timescale, movie_duration) + b"".join(traks)) + _box(b"mdat", b"\0" * 8)


def _write(directory, name, blob):
    path = pathlib.Path(directory) / name
    path.write_bytes(blob)
    return str(path)


def _digest(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _measure(path):
    """Return ``("refused", reason)`` on a deterministic refusal, else ``("measured", mapping)``.

    Both admissible refusal shapes are recognised: a raised ``ValueError``/``OSError``
    (the current container idiom) and a returned mapping carrying a ``blocked`` code.
    """
    try:
        out = parse_iso_bmff_timing(path)
    except (OSError, ValueError) as exc:
        return ("refused", f"{type(exc).__name__}: {exc}")
    if isinstance(out, dict) and out.get("blocked"):
        return ("refused", str(out["blocked"]))
    return ("measured", out)


def _record_text(value):
    """Shape-agnostic evidence probe: lower-cased JSON text of a record/measurement."""
    return json.dumps(value, sort_keys=True, default=str).lower()


def _refine(path, table, requested, *, time_domain, source_content_digest, stream_index=0):
    return refine(table, requested, attempt_id="fr02-red", tool_identity=TOOL, time_domain=time_domain,
                  precision="source-frame" if time_domain == "source_frame" else "source-pts",
                  source_revision_id="rev-fr02-red", source_content_digest=source_content_digest,
                  stream_index=stream_index, container_path=str(path))


# Shape constants -----------------------------------------------------------
# stts decode deltas (40,40,40,40) -> DTS (0,40,80,120); ctts (0,80,-40,-40)
# -> composition PTS (0,120,40,80): a reordered (B-frame) source with PTS != DTS.
CTTS_DELTAS = (40, 40, 40, 40)
CTTS_OFFSETS = (0, 80, -40, -40)
CTTS_DTS = (0, 40, 80, 120)
CTTS_PTS = (0, 120, 40, 80)
# stts deltas (5,0,5,5) -> 4 retained frames with PTS (0,5,5,10): tick 5 retained twice.
DUP_DELTAS = (5, 0, 5, 5)
DUP_PTS = (0, 5, 5, 10)
# Plain honest single-track CFR timing (matches the cfr_4s_shape recipe shape).
CFR_DELTAS = (13, 12, 13, 12, 13, 12, 13, 12)
CFR_PTS = (0, 13, 25, 38, 50, 63, 75, 88)


class T(unittest.TestCase):
    # ---------------------------------------------------------------- helpers
    def _assert_attributable_refusal(self, reason, pattern, *, label):
        self.assertRegex(reason.lower(), pattern,
                         msg=f"{label}: refusal must be deterministically attributable, got: {reason!r}")

    # ============================ 1. duplicate PTS retain distinct ordinals
    def test_duplicate_pts_endpoint_cannot_bind_as_a_collapsed_bare_tick(self):
        """T2: two frames sharing a PTS must keep distinct retained ordinals.

        `stts` (5,0,5,5) yields PTS (0,5,5,10).  A `source_frame` endpoint of 5 is
        retained twice, and `PtsTable.ordinal_of(5) == 1` collapses both retained
        frames onto a single ordinal, so a bare duplicate-tick frame coordinate is
        ambiguous and must not produce a binding-eligible retained-ordinal record.
        """
        with scratch_dir("fr02_dup_a") as d:
            p = _write(d, "dup.mp4", _movie(_trak(DUP_DELTAS)))
            m = parse_iso_bmff_timing(p)
            self.assertEqual(tuple(m["pts_ticks"]), DUP_PTS,
                             msg="container measurement must retain duplicate presentation PTS")
            table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
            r = _refine(p, table, (5, 10), time_domain="source_frame", source_content_digest=_digest(p))
            if not is_binding_eligible(r):
                return  # a deterministic refusal of an ambiguous frame coordinate is admissible
            self.assertNotEqual(
                r.get("start_ticks"), 5,
                msg=("tick 5 is retained twice; PtsTable.ordinal_of(5)==1 collapses retained ordinals 1 and 2, "
                     "so a bare duplicate-tick source_frame coordinate cannot identify a distinct retained ordinal "
                     "yet bound as a presentation-ordinal record: " + json.dumps(r, sort_keys=True, default=str)),
            )

    def test_source_frame_coordinates_are_retained_ordinals_not_pts_ticks(self):
        """FR-02: source-PTS and source-frame are separate coordinate representations.

        Over 4 retained frames the retained-ordinal span is (0,3) while the PTS-tick
        span is (0,10).  `refine(time_domain="source_frame")` currently emits the raw
        PTS ticks, so the two domains are not separated.
        """
        with scratch_dir("fr02_dup_b") as d:
            p = _write(d, "dup.mp4", _movie(_trak(DUP_DELTAS)))
            m = parse_iso_bmff_timing(p)
            retained = tuple(m["pts_ticks"])
            self.assertEqual(len(retained), 4, msg="the duplicate fixture must retain 4 frames")
            table = PtsTable(TimeBase(1, m["media_timescale"]), retained)
            r = _refine(p, table, (0, 3), time_domain="source_frame", source_content_digest=_digest(p))
            self.assertTrue(
                is_binding_eligible(r),
                msg=("a source_frame request (0,3) is a valid retained-ordinal span over 4 retained frames, but "
                     "refine() interpreted it as PTS ticks and returned: "
                     + json.dumps(r, sort_keys=True, default=str)),
            )
            span = (r.get("start_ticks"), r.get("end_ticks"))
            self.assertNotEqual(
                span, (0, 10),
                msg=("source_frame coordinates must be retained presentation ordinals (T2), not PTS ticks; "
                     "the record reused the tick span: " + json.dumps(r, sort_keys=True, default=str)),
            )
            self.assertEqual(
                span, (0, 3),
                msg=("half-open ordinal space: the retained-ordinal interval (0,3) over 4 retained frames "
                     "covers ordinals {0,1,2} and must be reported as (0,3), never as (0,4) or a tick span; "
                     f"got {span!r} from " + json.dumps(r, sort_keys=True, default=str)),
            )
            self.assertFalse(
                r.get("end_is_stream_tail"),
                msg=("an ordinal interval whose end ordinal is below the retained-frame count is not a stream "
                     "tail and must not be tail-resolved: " + json.dumps(r, sort_keys=True, default=str)),
            )
            basis = r.get("frame_ordinal_basis")
            self.assertIsInstance(basis, dict, msg="a binding-eligible source_frame record must carry an ordinal basis")
            self.assertEqual(basis.get("dedupe_policy"), "RETENTION")

    # ============================ 2/3. ctts / decode order / DTS evidence
    def test_ctts_decode_order_cannot_be_reported_as_presentation_pts(self):
        """T8: with composition offsets the stts cumulative sum is decode order (DTS)."""
        with scratch_dir("fr02_ctts_a") as d:
            p = _write(d, "reordered.mp4", _movie(_trak(CTTS_DELTAS, ctts_offsets=CTTS_OFFSETS)))
            outcome = _measure(p)
            if outcome[0] == "refused":
                self._assert_attributable_refusal(outcome[1], r"ctts|composition|reorder|unsupported",
                                                  label="unsupported ctts")
                return
            m = outcome[1]
            self.assertEqual(
                tuple(m["pts_ticks"]), CTTS_PTS,
                msg=("composition offsets ignored: the measurement reports stts decode order "
                     f"{CTTS_DTS} as presentation PTS for a source whose ctts offsets {CTTS_OFFSETS} make "
                     f"PTS != DTS (true presentation PTS {CTTS_PTS})"),
            )
            self.assertEqual(
                tuple(m.get("dts_ticks") or ()), CTTS_DTS,
                msg="T8 requires DTS evidence whenever PTS != DTS; the measurement exposes no DTS enumeration",
            )

    def test_unsupported_ctts_cannot_be_silently_reinterpreted_as_presentation_order(self):
        """Contract §4 FR-02: unsupported `ctts` may not become binding by reinterpretation."""
        with scratch_dir("fr02_ctts_b") as d:
            p = _write(d, "reordered.mp4", _movie(_trak(CTTS_DELTAS, ctts_offsets=CTTS_OFFSETS)))
            outcome = _measure(p)
            if outcome[0] == "refused":
                self._assert_attributable_refusal(outcome[1], r"ctts|composition|reorder|unsupported",
                                                  label="unsupported ctts")
                return
            m = outcome[1]
            self.assertTrue(
                any(token in _record_text(m) for token in ("ctts", "composition", "reorder", "dts")),
                msg=("the named bytes carry a ctts box, but the measurement declares no composition/DTS/reorder "
                     "evidence and silently reinterprets decode order as presentation timing: "
                     + json.dumps(m, sort_keys=True, default=str)),
            )

    def test_dts_evidence_requirement_is_enforced_not_merely_defined(self):
        """T8: `dts_evidence_required` must be reachable, not dead code (currently no caller)."""
        self.assertIs(dts_evidence_required(has_b_frames=1, pts_equals_dts=True), True)
        self.assertIs(dts_evidence_required(has_b_frames=0, pts_equals_dts=False), True)
        self.assertIs(dts_evidence_required(has_b_frames=0, pts_equals_dts=True), False)
        with scratch_dir("fr02_ctts_c") as d:
            p = _write(d, "reordered.mp4", _movie(_trak(CTTS_DELTAS, ctts_offsets=CTTS_OFFSETS)))
            table = PtsTable(TimeBase(1, 1000), CTTS_DTS)
            r = _refine(p, table, (0, 160), time_domain="source_frame", source_content_digest=_digest(p))
            if not is_binding_eligible(r):
                return  # a deterministic refusal of the unsupported reordered source is admissible
            self.assertTrue(
                any(token in _record_text(r) for token in ("ctts", "composition", "reorder", "dts")),
                msg=("T8: this source has PTS != DTS (ctts composition offsets), so DTS/reorder evidence is "
                     "required, but a binding-eligible presentation-ordinal refinement was emitted with none: "
                     + json.dumps(r, sort_keys=True, default=str)),
            )

    # ============================ 4. edit-list origin
    def test_unsupported_edit_list_forms_fail_closed(self):
        """Only a single non-negative `elst` media_time has a deterministic origin mapping."""
        unsupported = {
            "empty edit list (entry_count=0)": [],
            "multi-segment edit list (entry_count=2)": [125, 250],
            "negative media_time (-1 empty-edit sentinel)": [-1],
        }
        with scratch_dir("fr02_elst_a") as d:
            for label, media_times in unsupported.items():
                with self.subTest(edit_list=label):
                    slug = "empty" if not media_times else str(media_times[0]).replace("-", "neg")
                    p = _write(d, f"elst_{len(media_times)}_{slug}.mp4",
                               _movie(_trak(CTTS_DELTAS, edit_media_times=list(media_times))))
                    outcome = _measure(p)
                    self.assertEqual(
                        outcome[0], "refused",
                        msg=(f"unsupported edit-list form ({label}) must fail closed; the measurement silently "
                             "accepted it and reported: "
                             + json.dumps(outcome[1], sort_keys=True, default=str)),
                    )
                    self._assert_attributable_refusal(outcome[1], r"edit|elst|origin|unsupported",
                                                      label=f"unsupported edit list ({label})")

    def test_nonzero_edit_list_origin_neither_applied_nor_refused_cannot_bind(self):
        """A non-zero presentation origin must be applied or refused, never ignored while binding."""
        with scratch_dir("fr02_elst_b") as d:
            p = _write(d, "origin.mp4", _movie(_trak(CFR_DELTAS, edit_media_times=[125])))
            outcome = _measure(p)
            self.assertEqual(
                outcome[0], "measured",
                msg=("a single non-negative elst media_time is a deterministic mapping and must stay measurable "
                     "(blanket edts refusal would regress test_container_timing.py::T.test_origin): "
                     + repr(outcome[1])),
            )
            m = outcome[1]
            self.assertEqual(m["media_time_offset"], 125, msg="existing edit-list reporting must be preserved")
            self.assertEqual(m["presentation_origin_ticks"], 125)
            table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
            self.assertEqual(tuple(table.ticks), CFR_PTS)
            r = _refine(p, table, (0, 25), time_domain="source_pts", source_content_digest=_digest(p))
            if not is_binding_eligible(r):
                return  # an explicit refusal of the non-zero origin is admissible
            applied = (r.get("presentation_origin_ticks") == 125 or
                       r.get("media_time_offset") == 125 or
                       r.get("start_ticks") == 125)
            self.assertTrue(
                applied,
                msg=("the named bytes declare presentation_origin_ticks=125, but the binding-eligible record "
                     "neither applied the edit-list origin nor refused it: "
                     + json.dumps(r, sort_keys=True, default=str)),
            )

    # ============================ 5/6. ambiguous tracks / explicit selected stream
    def test_ambiguous_multiple_timing_tracks_fail_closed(self):
        """FR-02: ambiguous timing tracks may not be resolved to first-in-moov-order."""
        with scratch_dir("fr02_multi") as d:
            p = _write(d, "multi.mp4", _movie(
                _trak((40, 40, 40), timescale=1000, track=1),
                _trak((1001, 1001, 1001), timescale=48000, track=2),
            ))
            outcome = _measure(p)
            self.assertEqual(
                outcome[0], "refused",
                msg=("two timing-bearing traks were silently resolved to the first in moov order without an "
                     "explicit selected-stream selector: "
                     + json.dumps(outcome[1], sort_keys=True, default=str)),
            )
            self._assert_attributable_refusal(outcome[1], r"track|stream|selector|ambiguous|multiple",
                                              label="ambiguous multi-timing-track")

    def test_non_video_timing_track_is_not_selected_as_the_video_stream(self):
        """FR-02: the selected stream must be an explicit *video* stream."""
        with scratch_dir("fr02_video") as d:
            p = _write(d, "soun_then_vide.mp4", _movie(
                _trak((40, 40, 40), timescale=1000, handler=b"soun", track=1),
                _trak((50, 50, 50), timescale=1000, handler=b"vide", track=2),
            ))
            outcome = _measure(p)
            if outcome[0] == "refused":
                return  # ambiguity refusal is admissible until an explicit selector exists
            m = outcome[1]
            self.assertEqual(
                m.get("stream_index"), 1,
                msg=("trak 0 is an audio (`soun`) timing track; FR-02 requires an explicitly selected *video* "
                     "stream, but the measurement selected the audio trak as the video stream: "
                     + json.dumps(m, sort_keys=True, default=str)),
            )

    def test_selected_stream_identity_is_explicit_not_a_positional_first_wins_default(self):
        """FR-02: the record must name the selected stream, not inherit an implicit positional default."""
        with scratch_dir("fr02_explicit") as d:
            p = _write(d, "single.mp4", _movie(_trak((40, 40, 40), timescale=1000, handler=b"vide")))
            outcome = _measure(p)
            self.assertEqual(
                outcome[0], "measured",
                msg="a sole timing-bearing video trak must stay measurable: " + repr(outcome[1]),
            )
            m = outcome[1]
            self.assertNotEqual(
                m.get("stream_identity_derivation"), "first_timing_bearing_trak_in_moov_order",
                msg=("the record declares a positional first-wins stream selection instead of an explicitly "
                     "selected stream identity: " + json.dumps(m, sort_keys=True, default=str)),
            )

    # ============================ 7. positive controls (not RED evidence)
    def test_positive_control_honest_single_track_cfr_measurement_and_source_pts_binding(self):
        with scratch_dir("fr02_ctrl") as d:
            o = generate_fixture("cfr_4s_shape", d, out_name="cfr.mp4")
            m = parse_iso_bmff_timing(o["path"])
            self.assertEqual(tuple(m["pts_ticks"]), CFR_PTS)
            self.assertEqual(m["duration_consistency"], "MATCH")
            self.assertEqual(m["source_bytes_sha256"], o["sha256"])
            table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
            r = _refine(o["path"], table, (0, 50), time_domain="source_pts", source_content_digest=o["sha256"])
            self.assertTrue(
                is_binding_eligible(r),
                msg="an honest single-track CFR source_pts refinement must stay admissible: "
                    + json.dumps(r, sort_keys=True, default=str),
            )

    def test_positive_control_duplicate_pts_enumeration_is_retained_not_deduped(self):
        with scratch_dir("fr02_ctrl_dup") as d:
            p = _write(d, "dup.mp4", _movie(_trak(DUP_DELTAS)))
            m = parse_iso_bmff_timing(p)
            self.assertEqual(tuple(m["pts_ticks"]), DUP_PTS)
            self.assertEqual(m["nb_frames"], 4)
            table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
            basis = FrameOrdinalBasis(table, dedupe_policy="RETENTION")
            self.assertEqual(basis.count(), 4)
            self.assertEqual([basis.ordinal_to_tick(i) for i in range(basis.count())], list(DUP_PTS),
                             msg="retained ordinal enumeration must keep both equal-PTS frames")

    def test_positive_control_single_nonnegative_edit_list_origin_stays_measurable(self):
        with scratch_dir("fr02_ctrl_elst") as d:
            p = _write(d, "origin.mp4", _movie(_trak(CFR_DELTAS, edit_media_times=[125])))
            outcome = _measure(p)
            self.assertEqual(
                outcome[0], "measured",
                msg=("a single non-negative elst media_time is deterministic and must not be blanket-refused "
                     "(that would regress test_container_timing.py::T.test_origin): " + repr(outcome[1])),
            )
            self.assertEqual(outcome[1]["media_time_offset"], 125)
            self.assertEqual(outcome[1]["presentation_origin_ticks"], 125)


if __name__ == "__main__":
    unittest.main()
