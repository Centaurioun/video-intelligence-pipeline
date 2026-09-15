# tests/gate3/test_gen2_r8_stream_index_type_authority.py
#
# Gate-3 selected-candidate remediation generation 2 — lane R8
# (MAJOR-B: type-aware stream/index authority at the schema/producer seam).
#
# Base SHA: 6a38c5522ccac6c385bbcd567aa08633c4d94f26
#
# Claim under test (R8-A / adjudicated MAJOR-2, FR-02 / FR-10):
#   `src/gate3/refinement.py` compares stream/index slots with bare Python `!=`,
#   so a Python `bool` or `float` satisfies a comparison whose authority domain is
#   an EXACT INTEGER stream identity.  Generation 2 requires: "Stream/index
#   authority must not admit Python bool/numeric coercion or float-shaped values
#   where an exact integer stream identity is required.  Use type-aware semantics."
#
# Authority for the required behaviour (all read at the base SHA):
#   * `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2 (frozen T2/T8/T11),
#     §4 FR-01/FR-02 (named-byte-bound stream identity; explicit selected stream;
#     fail-closed on unsupported/ambiguous timing) and §4 FR-10 (Appendix-A
#     schema/conformance restoration, affected paths explicitly include
#     `schema_subset.py`).
#   * `.../static-recertification-1/root/ROOT_ADJUDICATION.md` §4 MAJOR-2 and §5
#     (FR-02 board = NOT_MET, with MAJOR-2 recorded).
#   * `schemas/gate3/refinement.json:11,15,19` — `stream_index`, `start_ticks`,
#     `end_ticks` and `time_base.den` are declared `{"type":"integer"}`.
#
# In-repo normative pattern for "type-aware" (followed, not invented):
#   * `src/gate3/container.py:157,160,164,166,168,177` —
#     `verified_measurement_artifact` guards every integer-identity admission with
#     `isinstance(x, int) and not isinstance(x, bool)`.
#   * `src/gate3/container.py:93-94` — `_select_stream` refuses a bool/float
#     `selected_stream_index` with a deterministic `ValueError`.
#   * `src/gate3/ordinal.py:9,14` and `src/gate3/pts.py:12,40` — the ordinal/table
#     seams already refuse bool and non-int.
#   * `tests/gate3/test_fx08_ingress_boolean_identity.py` — the repo's
#     PRODUCER/SCHEMA AGREEMENT discipline: "whatever the producer emits satisfies
#     the frozen schema"; "downstream catches it" is not a producer fix.
#
# The defect reproduced here is a producer-side authority/type confusion.  It does
# NOT cross streams (Probe: coercion only passes when it coincides numerically
# with the measured stream), but it IS load-bearing: the producer grants binding
# authority to records the normative schema rejects, mints distinct refinement
# identities for one source interval, and raises `TypeError` instead of failing
# closed on a float ordinal.  The cross-stream negative controls below make the
# "no cross-stream authorization" statement an observed fact rather than an
# assumption.

from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact
from gate3.evidence import _stream_binding_ok
from gate3.fixturegen import build_mp4, generate_fixture
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import (
    is_binding_eligible,
    is_structurally_eligible,
    recompute_tail,
    refine,
)
from gate3.schema_subset import validate

REFINEMENT_SCHEMA = json.loads(
    pathlib.Path("schemas/gate3/refinement.json").read_text()
)
BINDING_CHECK = "C2_named_byte_binding"
TOOL_IDENTITY = {"name": "gen2-r8-synthetic-tool", "version": "1"}
STREAM_MISMATCH = "STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES"


def _measurement_artifact(facts, digest):
    """Canonical persisted measurement-record shape for a measured enumeration."""
    return {
        "source_bytes_sha256": digest,
        "media_timescale": facts["media_timescale"],
        "nb_frames": facts["nb_frames"],
        "duration_ts": facts["duration_ts"],
        "duration_consistency": facts["duration_consistency"],
        "pts_ticks": list(facts["pts_ticks"]),
        "stream_index": facts["stream_index"],
        "stream_count": facts["stream_count"],
    }


class _ByteAuthorityCase(unittest.TestCase):
    """Shared synthetic byte authority: one stream-0, one stream-1, edge fixtures."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="gen2-r8-")
        root = pathlib.Path(cls._tmp.name)

        # (a) single video trak -> measured stream_index 0, timescale 25.
        info0 = generate_fixture("cfr_4s_shape", str(root), out_name="cfr.mp4")
        cls.path0, cls.digest0 = info0["path"], info0["sha256"]
        cls.facts0 = parse_iso_bmff_timing(cls.path0)
        cls.table0 = PtsTable(TimeBase(1, cls.facts0["media_timescale"]), cls.facts0["pts_ticks"])

        # (b) audio trak precedes the sole video trak -> measured stream_index 1.
        info1 = generate_fixture("audio_then_video", str(root), out_name="av.mp4")
        cls.path1, cls.digest1 = info1["path"], info1["sha256"]
        cls.facts1 = parse_iso_bmff_timing(cls.path1)
        cls.table1 = PtsTable(TimeBase(1, cls.facts1["media_timescale"]), cls.facts1["pts_ticks"])

        # (c) two frames with enumeration (0, 1): a bool `True` is numerically
        #     equal to a retained tick, so it reaches the membership comparisons.
        blob2 = build_mp4(media_timescale=1000, sample_deltas=(1, 1))
        p2 = root / "two.mp4"
        p2.write_bytes(blob2)
        cls.path2, cls.digest2 = str(p2), hashlib.sha256(blob2).hexdigest()
        cls.facts2 = parse_iso_bmff_timing(cls.path2)
        cls.table2 = PtsTable(TimeBase(1, cls.facts2["media_timescale"]), cls.facts2["pts_ticks"])

        # (d) one frame: the only non-degenerate interval is a stream tail, and its
        #     binding entry carries nb_frames == 1 (so bool `True` == len).
        blob3 = build_mp4(media_timescale=1000, sample_deltas=(40,))
        p3 = root / "one.mp4"
        p3.write_bytes(blob3)
        cls.path3, cls.digest3 = str(p3), hashlib.sha256(blob3).hexdigest()
        cls.facts3 = parse_iso_bmff_timing(cls.path3)
        cls.table3 = PtsTable(TimeBase(1, cls.facts3["media_timescale"]), cls.facts3["pts_ticks"])

        # (e) media timescale 1: a bool `True` is numerically equal to the
        #     measured timescale, so it reaches the timescale comparisons.
        blob4 = build_mp4(media_timescale=1, sample_deltas=(1, 1))
        p4 = root / "ts1.mp4"
        p4.write_bytes(blob4)
        cls.path4, cls.digest4 = str(p4), hashlib.sha256(blob4).hexdigest()
        cls.facts4 = parse_iso_bmff_timing(cls.path4)
        cls.table4 = PtsTable(TimeBase(1, cls.facts4["media_timescale"]), cls.facts4["pts_ticks"])

        for name, facts in (("0", cls.facts0), ("1", cls.facts1)):
            assert facts["stream_index"] == int(name), facts
        assert cls.facts2["pts_ticks"] == (0, 1), cls.facts2["pts_ticks"]
        assert cls.facts4["media_timescale"] == 1, cls.facts4["media_timescale"]

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    # -- builders -----------------------------------------------------------

    def honest_record(self, *, requested=(0, 50), stream_index=0, table=None,
                      path=None, digest=None, time_domain="source_pts",
                      precision="source-pts"):
        table = self.table0 if table is None else table
        path = self.path0 if path is None else path
        digest = self.digest0 if digest is None else digest
        return refine(table, requested, attempt_id="att_r8", tool_identity=TOOL_IDENTITY,
                      time_domain=time_domain, precision=precision, source_revision_id="rev_r8",
                      source_content_digest=digest, stream_index=stream_index,
                      container_path=path)

    def stream_one_record(self):
        return self.honest_record(requested=(0, 100), stream_index=1,
                                  table=self.table1, path=self.path1, digest=self.digest1)

    def one_frame_tail_record(self):
        return self.honest_record(requested=(0, 40), stream_index=0,
                                  table=self.table3, path=self.path3, digest=self.digest3)

    @staticmethod
    def binding_entry(record):
        for entry in record.get("validation_results") or ():
            if isinstance(entry, dict) and entry.get("check") == BINDING_CHECK:
                return entry
        raise AssertionError("record carries no C2 named-byte binding entry")

    def assert_no_schema_invalid_binding(self, record, label):
        """PRODUCER/SCHEMA AGREEMENT (FX-08 discipline): a record the producer grants
        binding authority to must satisfy the normative refinement schema."""
        if record.get("blocked"):
            return  # a deterministic named refusal is always an admissible outcome
        errors = validate(record, REFINEMENT_SCHEMA)
        self.assertFalse(
            is_binding_eligible(record) and errors,
            f"{label}: the producer granted binding authority to a record the normative "
            f"refinement schema rejects: {errors}",
        )


# ---------------------------------------------------------------------------
# Positive controls: honest exact-integer identity must keep working.
# ---------------------------------------------------------------------------

class TestHonestIntegerStreamIdentityStillBinds(_ByteAuthorityCase):

    def test_stream_zero_record_is_binding_eligible_and_schema_valid(self):
        rec = self.honest_record(stream_index=0, requested=(0, 50))
        self.assertIsNone(rec.get("blocked"))
        self.assertTrue(is_structurally_eligible(rec))
        self.assertTrue(is_binding_eligible(rec))
        self.assertEqual(validate(rec, REFINEMENT_SCHEMA), [])
        self.assertIs(type(rec["stream_index"]), int)
        self.assertEqual(rec["stream_index"], 0)

    def test_stream_one_record_is_binding_eligible_and_schema_valid(self):
        rec = self.stream_one_record()
        self.assertIsNone(rec.get("blocked"))
        self.assertTrue(is_binding_eligible(rec))
        self.assertEqual(validate(rec, REFINEMENT_SCHEMA), [])
        self.assertIs(type(rec["stream_index"]), int)
        self.assertEqual(rec["stream_index"], 1)

    def test_recompute_tail_admits_every_honest_integer_stream_index(self):
        for table, path, digest, index in ((self.table0, self.path0, self.digest0, 0),
                                           (self.table1, self.path1, self.digest1, 1)):
            with self.subTest(stream_index=index):
                ok, detail = recompute_tail(table, None, source_content_digest=digest,
                                            stream_index=index, container_path=path)
                self.assertTrue(ok, detail)
                self.assertIn("derivation", detail)

    def test_verified_measurement_artifact_admits_an_honest_integer_artifact(self):
        for facts, digest in ((self.facts0, self.digest0), (self.facts1, self.digest1)):
            with self.subTest(stream_index=facts["stream_index"]):
                out, reason = verified_measurement_artifact(_measurement_artifact(facts, digest))
                self.assertIsNotNone(out, reason)
                self.assertIs(type(out["stream_index"]), int)
                self.assertEqual(out["stream_index"], facts["stream_index"])

    def test_honest_source_frame_ordinals_are_admitted(self):
        rec = self.honest_record(requested=(0, 4), time_domain="source_frame",
                                 precision="source-frame")
        self.assertIsNone(rec.get("blocked"))
        self.assertTrue(is_binding_eligible(rec))
        self.assertEqual(validate(rec, REFINEMENT_SCHEMA), [])
        self.assertIs(type(rec["start_ticks"]), int)
        self.assertIs(type(rec["end_ticks"]), int)
        self.assertEqual(rec["frame_ordinal_basis"],
                         {"ordering": "presentation", "dedupe_policy": "RETENTION"})


# ---------------------------------------------------------------------------
# "No cross-stream authorization" — demonstrated, not assumed.
# ---------------------------------------------------------------------------

class TestCoercionNeverAuthorizesADifferentStream(_ByteAuthorityCase):
    """A bool/float is only ever numerically equal to ONE measured stream, and the
    named-byte comparison refuses it for every other stream.  These are permanent
    guards: they pass on the unfixed base and must keep passing after the repair."""

    def test_boolean_true_is_refused_against_measured_stream_zero(self):
        ok, detail = recompute_tail(self.table0, None, source_content_digest=self.digest0,
                                    stream_index=True, container_path=self.path0)
        self.assertFalse(ok, f"stream_index=True authorized stream 0: {detail}")
        self.assertEqual(detail.get("blocked"), STREAM_MISMATCH)

    def test_float_one_is_refused_against_measured_stream_zero(self):
        ok, detail = recompute_tail(self.table0, None, source_content_digest=self.digest0,
                                    stream_index=1.0, container_path=self.path0)
        self.assertFalse(ok, f"stream_index=1.0 authorized stream 0: {detail}")
        self.assertEqual(detail.get("blocked"), STREAM_MISMATCH)

    def test_boolean_false_is_refused_against_measured_stream_one(self):
        ok, detail = recompute_tail(self.table1, None, source_content_digest=self.digest1,
                                    stream_index=False, container_path=self.path1)
        self.assertFalse(ok, f"stream_index=False authorized stream 1: {detail}")
        self.assertEqual(detail.get("blocked"), STREAM_MISMATCH)

    def test_float_zero_is_refused_against_measured_stream_one(self):
        ok, detail = recompute_tail(self.table1, None, source_content_digest=self.digest1,
                                    stream_index=0.0, container_path=self.path1)
        self.assertFalse(ok, f"stream_index=0.0 authorized stream 1: {detail}")
        self.assertEqual(detail.get("blocked"), STREAM_MISMATCH)

    def test_inexact_float_is_refused_against_any_stream(self):
        for path, digest, table in ((self.path1, self.digest1, self.table1),):
            ok, detail = recompute_tail(table, None, source_content_digest=digest,
                                        stream_index=1.0000001, container_path=path)
            self.assertFalse(ok, f"stream_index=1.0000001 authorized a stream: {detail}")
            self.assertEqual(detail.get("blocked"), STREAM_MISMATCH)

    def test_string_stream_selector_is_refused(self):
        ok, detail = recompute_tail(self.table1, None, source_content_digest=self.digest1,
                                    stream_index="1", container_path=self.path1)
        self.assertFalse(ok, f"stream_index='1' authorized a stream: {detail}")
        self.assertEqual(detail.get("blocked"), STREAM_MISMATCH)


# ---------------------------------------------------------------------------
# R8-A: the stream-index authority slot is not type-aware.
# ---------------------------------------------------------------------------

class TestStreamIndexAdmissionIsTypeAware(_ByteAuthorityCase):
    """`recompute_tail` reaches `refinement.py:83-85` with no stream-index guard at all
    (unlike `refine`, which guards it at `refinement.py:287`).  A bool/float that
    coincides numerically with the measured stream is therefore admitted as stream
    AUTHORITY where an exact integer stream identity is required."""

    def _assert_tail_refused(self, *, table, path, digest, value):
        ok, detail = recompute_tail(table, None, source_content_digest=digest,
                                    stream_index=value, container_path=path)
        self.assertFalse(
            ok,
            f"recompute_tail admitted stream_index={value!r} ({type(value).__name__}) on the "
            f"stream {table is self.table1 and 1 or 0} authority path; an exact integer stream "
            f"identity is required and bool/float-shaped values are not admissible",
        )
        self.assertIn("blocked", detail, f"refusal must be named, got {detail!r}")

    def test_recompute_tail_refuses_boolean_true_on_stream_one(self):
        self._assert_tail_refused(table=self.table1, path=self.path1, digest=self.digest1,
                                  value=True)

    def test_recompute_tail_refuses_float_one_on_stream_one(self):
        self._assert_tail_refused(table=self.table1, path=self.path1, digest=self.digest1,
                                  value=1.0)

    def test_recompute_tail_refuses_boolean_false_on_stream_zero(self):
        self._assert_tail_refused(table=self.table0, path=self.path0, digest=self.digest0,
                                  value=False)

    def test_recompute_tail_refuses_float_zero_on_stream_zero(self):
        self._assert_tail_refused(table=self.table0, path=self.path0, digest=self.digest0,
                                  value=0.0)

    def _assert_binding_refused(self, record, value, label):
        mutated = copy.deepcopy(record)
        mutated["stream_index"] = value
        self.binding_entry(mutated)["measured_stream_index"] = value
        self.assertFalse(
            is_binding_eligible(mutated),
            f"{label}: is_binding_eligible admitted stream_index={value!r} "
            f"({type(value).__name__}); refinement.json:11 requires an exact integer",
        )

    def test_binding_predicate_refuses_boolean_false_on_stream_zero(self):
        self._assert_binding_refused(self.honest_record(), False, "stream 0")

    def test_binding_predicate_refuses_float_zero_on_stream_zero(self):
        self._assert_binding_refused(self.honest_record(), 0.0, "stream 0")

    def test_binding_predicate_refuses_boolean_true_on_stream_one(self):
        self._assert_binding_refused(self.stream_one_record(), True, "stream 1")

    def test_binding_predicate_refuses_float_one_on_stream_one(self):
        self._assert_binding_refused(self.stream_one_record(), 1.0, "stream 1")


# ---------------------------------------------------------------------------
# R8-A generalization: coordinate and derivation-input integer identity slots.
# ---------------------------------------------------------------------------

class TestCoordinateIdentityIsTypeAware(_ByteAuthorityCase):
    """`refine` has no integer guard on `requested`.  `table.is_boundary_member`
    (`pts.py:14`) uses `in`, which equates `False==0`, `True==1` and `0.0==0`, so a
    float/bool coordinate is admitted, emitted into the record, and then accepted by
    `_binding_covers` (`refinement.py:154-155`) — producing a binding-eligible record
    that `schemas/gate3/refinement.json:15` rejects."""

    def _assert_coordinates_are_exact_ints_or_refused(self, requested, label, **kwargs):
        rec = self.honest_record(requested=requested, **kwargs)
        self.assert_no_schema_invalid_binding(rec, f"{label} requested={requested!r}")
        if not rec.get("blocked"):
            for field in ("start_ticks", "end_ticks"):
                self.assertIs(
                    type(rec[field]), int,
                    f"{label}: {field}={rec[field]!r} ({type(rec[field]).__name__}) is not an "
                    "exact integer; refinement.json:15 declares start_ticks/end_ticks "
                    "as JSON type integer",
                )

    def test_float_start_ticks_is_not_admitted_as_authority(self):
        self._assert_coordinates_are_exact_ints_or_refused((0.0, 50), "float start")

    def test_float_end_ticks_is_not_admitted_as_authority(self):
        self._assert_coordinates_are_exact_ints_or_refused((0, 50.0), "float end")

    def test_boolean_start_ticks_is_not_admitted_as_authority(self):
        self._assert_coordinates_are_exact_ints_or_refused((False, 50), "bool start (False==0)")

    def test_float_end_ticks_on_the_one_tick_enumeration_is_not_admitted(self):
        self._assert_coordinates_are_exact_ints_or_refused(
            (0, 1.0), "float end (1.0==1)", table=self.table2, path=self.path2,
            digest=self.digest2)

    def test_boolean_end_ticks_on_the_one_tick_enumeration_is_not_admitted(self):
        self._assert_coordinates_are_exact_ints_or_refused(
            (0, True), "bool end (True==1)", table=self.table2, path=self.path2,
            digest=self.digest2)

    def test_hand_authored_float_start_ticks_is_not_binding_eligible(self):
        rec = copy.deepcopy(self.honest_record())
        rec["start_ticks"] = 0.0
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted start_ticks=0.0 through the `in` membership test "
            "(refinement.py:154); refinement.json:15 requires an exact integer",
        )

    def test_hand_authored_boolean_start_ticks_is_not_binding_eligible(self):
        rec = copy.deepcopy(self.honest_record())
        rec["start_ticks"] = False
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted start_ticks=False through the `in` membership test "
            "(refinement.py:154); refinement.json:15 requires an exact integer",
        )

    def test_hand_authored_float_end_ticks_is_not_binding_eligible(self):
        rec = copy.deepcopy(self.honest_record())
        rec["end_ticks"] = 50.0
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted end_ticks=50.0 through the `in` membership test "
            "(refinement.py:155); refinement.json:15 requires an exact integer",
        )


class TestSourceFrameOrdinalIdentityIsTypeAware(_ByteAuthorityCase):
    """FR-02/T2: `source_frame` endpoints are retained presentation ordinals.
    `refinement.py:300` slices `table.ticks[start:end]` with the caller value: a bool
    is silently accepted (`bool.__index__`), a float raises an uncaught `TypeError`
    instead of a deterministic fail-closed refusal."""

    def test_boolean_ordinal_is_not_admitted_as_authority(self):
        rec = self.honest_record(requested=(False, 4), time_domain="source_frame",
                                 precision="source-frame")
        self.assert_no_schema_invalid_binding(rec, "source_frame bool ordinal")

    def test_float_ordinal_refuses_deterministically_and_never_raises_typeerror(self):
        problems = []
        for requested in ((0.0, 4), (0, 4.0)):
            try:
                rec = self.honest_record(requested=requested, time_domain="source_frame",
                                         precision="source-frame")
            except TypeError as exc:
                problems.append(
                    f"requested={requested!r}: refine() raised TypeError instead of a "
                    f"deterministic fail-closed refusal (FR-02/FR-05 discipline): {exc}"
                )
                continue
            if is_binding_eligible(rec):
                problems.append(
                    f"requested={requested!r}: refine() granted binding authority with a "
                    f"non-integer ordinal"
                )
        self.assertEqual(problems, [], "; ".join(problems))

    def test_boolean_ordinal_tail_is_not_admitted_as_authority(self):
        rec = self.honest_record(requested=(0, True), time_domain="source_frame",
                                 precision="source-frame", table=self.table2,
                                 path=self.path2, digest=self.digest2)
        self.assert_no_schema_invalid_binding(rec, "source_frame bool end ordinal")


class TestOtherIntegerIdentitySlotsAreTypeAware(_ByteAuthorityCase):
    """Every remaining integer-identity comparison/admission at the producer seam,
    tested individually.  Each is compared with bare `!=` or `in`."""

    def test_float_time_base_den_is_not_binding_eligible(self):
        # refinement.py:258 `time_base.get("den") != facts["media_timescale"]`
        rec = copy.deepcopy(self.honest_record())
        rec["time_base"] = {"num": 1, "den": float(self.facts0["media_timescale"])}
        self.assertEqual(validate(rec, REFINEMENT_SCHEMA),
                         ["$.time_base.den: expected ['integer'], got float"])
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted a float time_base.den "
            "(refinement.py:258); refinement.json:19 requires an exact integer",
        )

    def test_boolean_time_base_den_is_not_binding_eligible(self):
        # timescale-1 fixture so that bool `True` is numerically equal to the measurement.
        rec = self.honest_record(requested=(0, 1), stream_index=0, table=self.table4,
                                 path=self.path4, digest=self.digest4)
        rec["time_base"] = {"num": True, "den": True}
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted a bool time_base.den/num "
            "(refinement.py:258); refinement.json:19 requires an exact integer",
        )

    def test_float_binding_entry_media_timescale_is_not_binding_eligible(self):
        # refinement.py:256 `declared_timescale != facts["media_timescale"]`
        rec = copy.deepcopy(self.honest_record())
        self.binding_entry(rec)["media_timescale"] = float(self.facts0["media_timescale"])
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted a float entry media_timescale "
            "(refinement.py:256); the named-byte timescale is an exact integer",
        )

    def test_boolean_binding_entry_nb_frames_is_not_binding_eligible(self):
        # refinement.py:152 `entry.get("nb_frames") != len(enumerated)`
        rec = self.one_frame_tail_record()
        self.assertIsNone(rec.get("blocked"))
        self.assertEqual(self.binding_entry(rec)["nb_frames"], 1)
        mutated = copy.deepcopy(rec)
        self.binding_entry(mutated)["nb_frames"] = True
        self.assertFalse(
            is_binding_eligible(mutated),
            "is_binding_eligible admitted nb_frames=True for a 1-frame enumeration "
            "(refinement.py:152); a frame count is an exact integer",
        )

    def test_float_binding_entry_nb_frames_is_not_binding_eligible(self):
        rec = self.one_frame_tail_record()
        mutated = copy.deepcopy(rec)
        self.binding_entry(mutated)["nb_frames"] = 1.0
        self.assertFalse(
            is_binding_eligible(mutated),
            "is_binding_eligible admitted nb_frames=1.0 "
            "(refinement.py:152); a frame count is an exact integer",
        )

    def test_float_binding_entry_dts_ticks_is_not_binding_eligible(self):
        # refinement.py:260 `tuple(entry.get("dts_ticks")) != tuple(facts.get("dts_ticks"))`
        rec = copy.deepcopy(self.honest_record(requested=(0, 4), time_domain="source_frame",
                                               precision="source-frame"))
        entry = self.binding_entry(rec)
        entry["dts_evidence_required"] = True
        entry["dts_ticks"] = [float(t) for t in self.facts0["dts_ticks"]]
        self.assertFalse(
            is_binding_eligible(rec),
            "is_binding_eligible admitted float dts_ticks "
            "(refinement.py:260); decode timestamps are exact integers",
        )

    def test_float_facts_duration_ts_versus_tail_end_is_not_admitted(self):
        # refinement.py:265 `facts.get("duration_ts") != record.get("end_ticks")`
        rec = self.one_frame_tail_record()
        mutated = copy.deepcopy(rec)
        mutated["end_ticks"] = float(mutated["end_ticks"])
        self.assertTrue(mutated["end_is_stream_tail"])
        self.assertFalse(
            is_binding_eligible(mutated),
            "is_binding_eligible admitted a float tail end_ticks "
            "(refinement.py:265); a tail end is an exact integer tick",
        )

    def test_verified_measurement_artifact_refuses_float_nb_frames(self):
        # container.py:162 is the ONE integer-identity admission in
        # `verified_measurement_artifact` that is not type-guarded (contrast
        # container.py:157,160,164,166,168,177).  Use the 1-frame artifact so that a
        # bool `True` is numerically equal to the frame count as well.
        artifact = _measurement_artifact(self.facts3, self.digest3)
        self.assertEqual(artifact["nb_frames"], 1)
        self.assertIsNotNone(verified_measurement_artifact(dict(artifact))[0])
        for value in (1.0, True):
            mutated = dict(artifact)
            mutated["nb_frames"] = value
            facts, reason = verified_measurement_artifact(mutated)
            self.assertIsNone(
                facts,
                f"verified_measurement_artifact admitted nb_frames={value!r} "
                f"({type(value).__name__}); every integer identity field of a persisted "
                f"measurement artifact must be an exact integer, matching "
                f"container.py:157,160,164,166,168,177",
            )


class TestRefinementIdentityIsStableAcrossNumericSpelling(_ByteAuthorityCase):
    """`refinement_id` is derived from the caller's `attempt_id`, `stream_index`,
    `start` and `end` (`refinement.py:317,334`) and is the FR-11 cross-link identity.
    Because `start`/`end` carry no integer guard, `(0, 50)` and `(0.0, 50)` — the same
    source interval — mint two different binding-eligible identities."""

    def test_one_source_interval_does_not_mint_two_binding_identities(self):
        integer_spelling = self.honest_record(requested=(0, 50))
        float_spelling = self.honest_record(requested=(0.0, 50))
        both_bind = is_binding_eligible(integer_spelling) and is_binding_eligible(float_spelling)
        self.assertFalse(
            both_bind and integer_spelling["refinement_id"] != float_spelling["refinement_id"],
            f"the same source interval (0, 50) minted two binding-eligible identities: "
            f"{integer_spelling['refinement_id']!r} (int) and "
            f"{float_spelling['refinement_id']!r} (float)",
        )


class TestProducerSchemaAgreementOverEveryRequestedSpelling(_ByteAuthorityCase):
    """FX-08 discipline applied to the whole `refine` surface: whatever coordinate
    spelling the producer admits with binding authority must satisfy the frozen
    refinement schema."""

    CASES = (
        ((0, 50), 0, "source_pts", "source-pts", "honest int"),
        ((0.0, 50), 0, "source_pts", "source-pts", "float start"),
        ((0, 50.0), 0, "source_pts", "source-pts", "float end"),
        ((False, 50), 0, "source_pts", "source-pts", "bool start"),
        ((0, 4), 0, "source_frame", "source-frame", "honest ordinal"),
        ((False, 4), 0, "source_frame", "source-frame", "bool ordinal"),
    )

    def test_no_binding_eligible_producer_record_is_schema_invalid(self):
        violations = []
        for requested, stream_index, domain, precision, label in self.CASES:
            rec = self.honest_record(requested=requested, stream_index=stream_index,
                                     time_domain=domain, precision=precision)
            if is_binding_eligible(rec):
                errors = validate(rec, REFINEMENT_SCHEMA)
                if errors:
                    violations.append(f"{label} requested={requested!r}: {errors}")
        self.assertEqual(
            violations, [],
            "producer granted binding authority to records the normative refinement "
            "schema rejects: " + "; ".join(violations),
        )


class TestVerifierStreamIdentitySeamIsTypeAware(_ByteAuthorityCase):
    """The same coercion reaches the FR-06 consumption gate.
    `src/gate3/evidence.py:52` (`_stream_binding_ok`, composed into
    `may_consume_for_pass`) and `src/gate3/qc.py:31-32` compare stream identity with
    bare `!=`, and `src/gate3/verify.py:34` with bare `==`."""

    def _attestation(self, value):
        return {"observations": [{"refinement_id": "ref_r8", "measured_stream_index": value}]}

    def test_evidence_stream_binding_admits_an_honest_integer_stream_index(self):
        record = {"refinement_id": "ref_r8", "stream_index": 0}
        self.assertTrue(_stream_binding_ok(self._attestation(0), record))

    def test_evidence_stream_binding_refuses_a_float_stream_index(self):
        record = {"refinement_id": "ref_r8", "stream_index": 0.0}
        self.assertFalse(
            _stream_binding_ok(self._attestation(0.0), record),
            "evidence._stream_binding_ok (evidence.py:52) admitted a float stream identity, "
            "so may_consume_for_pass could consume a record whose stream identity is not an "
            "exact integer",
        )

    def test_evidence_stream_binding_refuses_a_boolean_stream_index(self):
        record = {"refinement_id": "ref_r8", "stream_index": False}
        self.assertFalse(
            _stream_binding_ok(self._attestation(False), record),
            "evidence._stream_binding_ok (evidence.py:52) admitted a boolean stream identity",
        )


if __name__ == "__main__":
    unittest.main()
