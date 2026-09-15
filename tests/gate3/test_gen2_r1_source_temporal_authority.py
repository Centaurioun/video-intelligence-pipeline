"""Gate-3 remediation generation 2, RED lane R1 -- source/temporal binding authority.

Authority
---------
``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md``:

* section 2 **T2** -- ``source_frame`` is the 0-based *retained presentation-order*
  ordinal, duplicates retained;
* section 2 **T8** -- DTS evidence is required with B-frames or PTS != DTS;
* section 4 **FR-01** -- binding-eligible C2 source coordinates/digest/stream derive
  from named bytes **or a verified persisted measurement artifact**; "caller-provided
  tables alone cannot create authority";
* section 4 **FR-02** -- source-PTS and source-frame are separate; unsupported timing
  cannot become binding;
* section 8 -- every behavior-changing repair begins with an authority-derived failing
  test that must fail on the pre-fix candidate for the intended reason.

Claim mapping (``static-recertification-1/root/ROOT_ADJUDICATION.md`` section 4):

* **R1-A == BLOCKER-1** -- ``container.verified_measurement_artifact`` validates that
  ``source_bytes_sha256`` is a non-empty string but never resolves that digest to any
  bytes on disk, so a hand-authored persisted artifact can create binding authority.
* **R1-B == BLOCKER-2** -- ``refinement._dts_evidence_ok`` and the DTS branch of
  ``refinement._byte_authority_covers`` trust the record's own
  ``dts_evidence_required`` field instead of re-deriving the frozen T8 requirement
  from the measured bytes.
* **R1-C == BLOCKER-3** -- ``refinement._binding_covers`` / ``_byte_authority_covers``
  apply endpoint membership/bounds only for ``time_domain == "source_pts"`` and never
  bound ``source_frame`` endpoints to the retained presentation-ordinal enumeration,
  although ``refine()`` itself does.

Every fixture here is real synthetic ISO-BMFF built in-repo with
``gate3.fixturegen`` and written under ``scratch_dir`` (``/tmp`` or
``GATE3_ARTIFACT_ROOT``).  No network, provider, model, archive or real media is used.
Each RED test asserts the *secure* behaviour and therefore fails on this unfixed base;
each seam that has one carries an explicit positive control asserting that an honest
byte-derived derivation still binds, so the GREEN change cannot be gamed by
over-rejection.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import unittest
from collections.abc import Mapping

from gate3.container import parse_iso_bmff_timing
from gate3.evidence import may_consume_for_binding
from gate3.fixturegen import build_mp4, generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine, recompute_tail

TOOL = {"name": "gate3-gen2-r1-red", "version": "0.1"}
REV = "rev-gen2-r1"
ATTEMPT = "gen2-r1-attempt"

# --- R1-A: a digest that names no bytes in the scratch tree -------------------
FABRICATED_DIGEST = "b" * 64

# --- R1-B / R1-C: real synthetic shapes --------------------------------------
# cfr_4s_shape: media timescale 25, 8 retained presentation ticks.
CFR_PTS = (0, 13, 25, 38, 50, 63, 75, 88)
CFR_RETAINED = len(CFR_PTS)
# Deliberately NOT the RC1-B B-01 probe shape (0,0,0,80): stts (40,40,40,40) with
# composition offsets (0,40,0,0) gives PTS (0,80,80,120), DTS (0,40,80,120).  The
# presentation enumeration is non-decreasing (so a PtsTable is constructible) yet
# differs from DTS, and the frozen parser measures has_b_frames=1, pts_equals_dts=False.
REORDER_DELTAS = (40, 40, 40, 40)
REORDER_OFFSETS = (0, 40, 0, 0)
REORDER_PTS = (0, 80, 80, 120)
REORDER_DTS = (0, 40, 80, 120)


def _c2(record):
    """Return the record's ``C2_named_byte_binding`` entry, or ``None``."""
    for entry in record.get("validation_results") or ():
        if isinstance(entry, Mapping) and entry.get("check") == "C2_named_byte_binding":
            return entry
    return None


def _text(record):
    return json.dumps(record, sort_keys=True, default=str)


def _write_json(path, obj):
    path.write_text(json.dumps(obj))
    return str(path)


def _files_hashing_to(directory, digest):
    return sorted(
        str(candidate)
        for candidate in pathlib.Path(directory).rglob("*")
        if candidate.is_file() and hashlib.sha256(candidate.read_bytes()).hexdigest() == digest
    )


class _AuthorityAssertions(unittest.TestCase):
    def assert_cannot_bind(self, record, what):
        """The authoritative predicates must refuse ``record``."""
        self.assertFalse(
            is_binding_eligible(record),
            f"{what} reached binding authority (is_binding_eligible=True): {_text(record)}",
        )
        self.assertFalse(
            may_consume_for_binding(record),
            f"{what} is consumable for binding (may_consume_for_binding=True): {_text(record)}",
        )

    def assert_binds(self, record, what):
        """The authoritative predicates must accept an honest record (anti-over-rejection)."""
        self.assertNotIn("blocked", record, f"{what} was refused by the producer: {_text(record)}")
        self.assertTrue(
            is_binding_eligible(record),
            f"{what} is not binding-eligible although it is honestly byte-derived: {_text(record)}",
        )
        self.assertTrue(
            may_consume_for_binding(record),
            f"{what} cannot be consumed for binding although it is honestly byte-derived: {_text(record)}",
        )


# ============================================================== R1-A: FR-01
class ArtifactByteResolutionT(_AuthorityAssertions):
    """R1-A / BLOCKER-1: a persisted artifact digest must resolve to real bytes.

    FR-01 permits binding authority from "named bytes **or a verified persisted
    measurement artifact**".  A digest that no file hashes to is neither, so the
    artifact is a caller-provided table and may not create authority.
    """

    def _refine_from_artifact(self, artifact_path, *, digest, table, requested=(0, 80)):
        return refine(
            table,
            requested,
            attempt_id=ATTEMPT,
            tool_identity=TOOL,
            time_domain="source_pts",
            precision="source-pts",
            source_revision_id=REV,
            source_content_digest=digest,
            stream_index=0,
            measurement_artifact_path=artifact_path,
        )

    def test_fabricated_persisted_artifact_digest_naming_no_bytes_cannot_bind(self):
        """RED R1-A: a declared digest that no file hashes to cannot create authority."""
        with scratch_dir("gen2_r1a_fabricated") as d:
            d = pathlib.Path(d)
            artifact = {
                "source_bytes_sha256": FABRICATED_DIGEST,
                "media_timescale": 1000,
                "nb_frames": 3,
                "duration_ts": 130,
                "duration_consistency": "MATCH",
                "pts_ticks": [0, 40, 80],
                "stream_index": 0,
                "stream_count": 1,
                "files_hashing_to_declared_digest": [],
            }
            path = _write_json(d / "fabricated-measurement.json", artifact)
            self.assertEqual(
                _files_hashing_to(d, FABRICATED_DIGEST),
                [],
                "attack precondition: no file in the tree hashes to the declared digest",
            )
            table = PtsTable(TimeBase(1, 1000), (0, 40, 80))
            record = self._refine_from_artifact(path, digest=FABRICATED_DIGEST, table=table)
            self.assert_cannot_bind(
                record,
                "a persisted measurement artifact whose declared digest resolves to no bytes",
            )

    def test_fabricated_artifact_with_nonempty_but_wrong_file_list_cannot_bind(self):
        """RED R1-A variant: a non-empty ``files_hashing_to_declared_digest`` that is wrong.

        The artifact claims a real named file as its byte basis, but that file's digest
        is not the declared digest, so the listing is false.  The digest still resolves
        to nothing.
        """
        with scratch_dir("gen2_r1a_wrong_filelist") as d:
            d = pathlib.Path(d)
            real = generate_fixture("cfr_4s_shape", d, out_name="real.mp4")
            self.assertNotEqual(hashlib.sha256(pathlib.Path(real["path"]).read_bytes()).hexdigest(), FABRICATED_DIGEST)
            artifact = {
                "source_bytes_sha256": FABRICATED_DIGEST,
                "media_timescale": 1000,
                "nb_frames": 3,
                "duration_ts": 130,
                "duration_consistency": "MATCH",
                "pts_ticks": [0, 40, 80],
                "stream_index": 0,
                "stream_count": 1,
                "files_hashing_to_declared_digest": [real["path"]],
            }
            path = _write_json(d / "wrong-filelist-measurement.json", artifact)
            self.assertEqual(
                _files_hashing_to(d, FABRICATED_DIGEST),
                [],
                "attack precondition: the listed file does not hash to the declared digest",
            )
            table = PtsTable(TimeBase(1, 1000), (0, 40, 80))
            record = self._refine_from_artifact(path, digest=FABRICATED_DIGEST, table=table)
            self.assert_cannot_bind(
                record,
                "a persisted artifact declaring a digest its own file list does not hash to",
            )

    def test_alias_digest_with_contradicting_declared_measurement_cannot_bind(self):
        """RED R1-A variant: digest aliasing -- real digest, measurement the bytes contradict.

        The artifact declares the *real* digest of real named bytes, so a fix that only
        checks "some file hashes to this digest" would still accept it; but the artifact's
        measured enumeration (0,40,80 @ timescale 1000) contradicts what those bytes
        actually enumerate (0,13,...,88 @ timescale 25), so it is not a *verified*
        measurement of the bytes it names.
        """
        with scratch_dir("gen2_r1a_alias") as d:
            d = pathlib.Path(d)
            real = generate_fixture("cfr_4s_shape", d, out_name="real.mp4")
            measured = parse_iso_bmff_timing(real["path"])
            self.assertEqual(tuple(measured["pts_ticks"]), CFR_PTS)
            self.assertEqual(measured["source_bytes_sha256"], real["sha256"])
            artifact = {
                "source_bytes_sha256": real["sha256"],  # aliases the real bytes
                "media_timescale": 1000,                 # the real bytes use 25
                "nb_frames": 3,
                "duration_ts": 130,
                "duration_consistency": "MATCH",
                "pts_ticks": [0, 40, 80],                # the real bytes retain 8 ticks
                "stream_index": 0,
                "stream_count": 1,
                "source_path": real["path"],
                "files_hashing_to_declared_digest": [real["path"]],
            }
            path = _write_json(d / "alias-measurement.json", artifact)
            self.assertIn(
                real["path"],
                _files_hashing_to(d, real["sha256"]),
                "attack precondition: the declared digest does resolve to the named real bytes",
            )
            table = PtsTable(TimeBase(1, 1000), (0, 40, 80))
            record = self._refine_from_artifact(path, digest=real["sha256"], table=table)
            self.assert_cannot_bind(
                record,
                "a persisted artifact whose declared measurement contradicts the bytes its digest names",
            )

    def test_inline_artifact_dict_without_persisted_bytes_cannot_bind(self):
        """ALREADY_SATISFIED (R1-A literal dict claim NOT_REPRODUCED).

        The claim as literally written -- ``refine(..., measurement_artifact=<dict>)``
        followed by ``is_binding_eligible`` -- does not reproduce: the emitted
        ``byte_authority`` reference retains no artifact path, so the authoritative
        predicate cannot re-read it and refuses for ``BINDING_ENTRY_NAMES_NO_PERSISTED_ARTIFACT_PATH``.
        The secure requirement is still encoded permanently: an inline artifact that is
        never persisted names no bytes and must not bind.
        """
        with scratch_dir("gen2_r1a_inline") as d:
            d = pathlib.Path(d)
            artifact = {
                "source_bytes_sha256": FABRICATED_DIGEST,
                "media_timescale": 1000,
                "nb_frames": 3,
                "duration_ts": 130,
                "duration_consistency": "MATCH",
                "pts_ticks": [0, 40, 80],
                "stream_index": 0,
                "stream_count": 1,
            }
            table = PtsTable(TimeBase(1, 1000), (0, 40, 80))
            record = refine(
                table, (0, 80), attempt_id=ATTEMPT, tool_identity=TOOL,
                time_domain="source_pts", precision="source-pts", source_revision_id=REV,
                source_content_digest=FABRICATED_DIGEST, stream_index=0,
                measurement_artifact=artifact,
            )
            self.assert_cannot_bind(
                record, "an inline (unpersisted) measurement artifact dict whose digest names no bytes"
            )

    def test_fabricated_artifact_cannot_authorize_tail_recomputation(self):
        """RED R1-A variant, second consumer: ``recompute_tail`` over fabricated bytes.

        ``recompute_tail`` is a public authority seam that accepts a measurement artifact
        directly.  A digest naming no bytes must not authorize a recomputed tail end.
        """
        with scratch_dir("gen2_r1a_tail") as d:
            del d
            artifact = {
                "source_bytes_sha256": FABRICATED_DIGEST,
                "media_timescale": 1000,
                "nb_frames": 3,
                "duration_ts": 130,
                "duration_consistency": "MATCH",
                "pts_ticks": [0, 40, 80],
                "stream_index": 0,
                "stream_count": 1,
            }
            table = PtsTable(TimeBase(1, 1000), (0, 40, 80))
            ok, detail = recompute_tail(
                table, 130, source_content_digest=FABRICATED_DIGEST, stream_index=0,
                measurement_artifact=artifact,
            )
            self.assertFalse(
                ok,
                "recompute_tail authorized a tail end from an artifact digest that names no bytes: "
                + _text(detail),
            )

    def test_positive_control_honest_persisted_artifact_over_real_bytes_can_bind(self):
        """POSITIVE CONTROL: an honest artifact measured from real named bytes must bind.

        The artifact names the real bytes (``source_path`` and a truthful
        ``files_hashing_to_declared_digest``) and its declared facts are exactly what
        those bytes measure.  It must stay binding-eligible after GREEN.
        """
        with scratch_dir("gen2_r1a_honest") as d:
            d = pathlib.Path(d)
            real = generate_fixture("cfr_4s_shape", d, out_name="honest.mp4")
            measured = parse_iso_bmff_timing(real["path"])
            artifact = {
                "source_bytes_sha256": measured["source_bytes_sha256"],
                "media_timescale": measured["media_timescale"],
                "nb_frames": measured["nb_frames"],
                "duration_ts": measured["duration_ts"],
                "duration_consistency": measured["duration_consistency"],
                "pts_ticks": list(measured["pts_ticks"]),
                "stream_index": measured["stream_index"],
                "stream_count": measured["stream_count"],
                "source_path": real["path"],
                "files_hashing_to_declared_digest": [real["path"]],
            }
            path = _write_json(d / "honest-measurement.json", artifact)
            table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
            record = self._refine_from_artifact(path, digest=real["sha256"], table=table, requested=(0, 63))
            self.assert_binds(
                record, "an honest persisted artifact whose declared facts match the real named bytes"
            )

    def test_positive_control_named_bytes_derivation_can_bind(self):
        """POSITIVE CONTROL: the primary honest named-bytes derivation must keep binding."""
        with scratch_dir("gen2_r1a_named_bytes") as d:
            real = generate_fixture("cfr_4s_shape", d, out_name="named.mp4")
            measured = parse_iso_bmff_timing(real["path"])
            table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
            record = refine(
                table, (0, 63), attempt_id=ATTEMPT, tool_identity=TOOL,
                time_domain="source_pts", precision="source-pts", source_revision_id=REV,
                source_content_digest=real["sha256"], stream_index=measured["stream_index"],
                container_path=real["path"],
            )
            self.assert_binds(record, "an honest named-bytes C2 source_pts derivation")


# ============================================================== R1-B: FR-02 / T8
class DtsRederivationT(_AuthorityAssertions):
    """R1-B / BLOCKER-2: the T8 requirement must be re-derived from the measured bytes.

    Frozen T8: DTS evidence is required when there are B-frames or PTS != DTS.  The
    authoritative predicate must ask the *bytes*, not the record's own
    ``dts_evidence_required`` declaration.
    """

    def _honest_reordered_record(self, d):
        """Real reordered bytes + an honest binding-eligible ``source_frame`` record."""
        blob = build_mp4(
            media_timescale=1000,
            sample_deltas=REORDER_DELTAS,
            ctts_offsets=REORDER_OFFSETS,
        )
        path = d / "reordered.mp4"
        path.write_bytes(blob)
        measured = parse_iso_bmff_timing(str(path))
        self.assertEqual(tuple(measured["pts_ticks"]), REORDER_PTS)
        self.assertEqual(tuple(measured["dts_ticks"]), REORDER_DTS)
        self.assertEqual(measured["has_b_frames"], 1)
        self.assertIs(measured["pts_equals_dts"], False)
        table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
        honest = refine(
            table, (0, 3), attempt_id=ATTEMPT, tool_identity=TOOL,
            time_domain="source_frame", precision="source-frame", source_revision_id=REV,
            source_content_digest=measured["source_bytes_sha256"],
            stream_index=measured["stream_index"], container_path=str(path),
        )
        return measured, honest

    def test_masked_dts_evidence_flag_cannot_bind_against_reordered_bytes(self):
        """RED R1-B: ``dts_evidence_required=false, dts_ticks=[]`` over reorder bytes."""
        with scratch_dir("gen2_r1b_flag_mask") as d:
            d = pathlib.Path(d)
            measured, honest = self._honest_reordered_record(d)
            self.assert_binds(honest, "the honest source_frame record over reordered bytes")
            entry = _c2(honest)
            self.assertIs(entry["dts_evidence_required"], True)
            self.assertEqual(tuple(entry["dts_ticks"]), REORDER_DTS)

            forged = copy.deepcopy(honest)
            forged_entry = _c2(forged)
            forged_entry["dts_evidence_required"] = False
            forged_entry["dts_ticks"] = []
            self.assert_cannot_bind(
                forged,
                "a source_frame record whose bytes require DTS evidence but which declares "
                f"dts_evidence_required=false, dts_ticks=[] (measured dts {REORDER_DTS})",
            )

    def test_masked_reorder_facts_cannot_bind_against_reordered_bytes(self):
        """RED R1-B variant: the record also rewrites ``has_b_frames``/``pts_equals_dts``."""
        with scratch_dir("gen2_r1b_fact_mask") as d:
            d = pathlib.Path(d)
            measured, honest = self._honest_reordered_record(d)
            self.assert_binds(honest, "the honest source_frame record over reordered bytes")
            forged = copy.deepcopy(honest)
            forged_entry = _c2(forged)
            forged_entry["has_b_frames"] = 0
            forged_entry["pts_equals_dts"] = True
            forged_entry["dts_evidence_required"] = False
            forged_entry["dts_ticks"] = []
            self.assert_cannot_bind(
                forged,
                "a source_frame record declaring has_b_frames=0/pts_equals_dts=true against bytes "
                f"measuring has_b_frames={measured['has_b_frames']}/pts_equals_dts={measured['pts_equals_dts']}",
            )

    def test_declared_dts_requirement_with_forged_dts_ticks_already_refused(self):
        """ALREADY_SATISFIED: when the flag says required, forged DTS ticks are re-measured."""
        with scratch_dir("gen2_r1b_forged_dts") as d:
            d = pathlib.Path(d)
            _measured, honest = self._honest_reordered_record(d)
            forged = copy.deepcopy(honest)
            _c2(forged)["dts_ticks"] = [0, 40, 80, 160]  # not the measured DTS (0,40,80,120)
            self.assert_cannot_bind(
                forged, "a source_frame record whose declared DTS enumeration is not the measured one"
            )

    def test_positive_control_honest_dts_evidence_can_bind(self):
        """POSITIVE CONTROL: honest DTS evidence over reordered bytes must keep binding."""
        with scratch_dir("gen2_r1b_honest") as d:
            d = pathlib.Path(d)
            _measured, honest = self._honest_reordered_record(d)
            self.assert_binds(honest, "an honest source_frame record carrying the measured DTS enumeration")


# ============================================================== R1-C: FR-02 / T2
class SourceFrameOrdinalBoundsT(_AuthorityAssertions):
    """R1-C / BLOCKER-3: ``source_frame`` endpoints must be retained presentation ordinals.

    ``refine()`` enforces ``0 <= start < end <= retained`` (``SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION``);
    the authoritative record predicate must re-derive the same bound from the measured
    retained enumeration, because a record can be rewritten after ``refine()`` returns.
    """

    def _honest_ordinal_record(self, d):
        real = generate_fixture("cfr_4s_shape", d, out_name="cfr.mp4")
        measured = parse_iso_bmff_timing(real["path"])
        self.assertEqual(tuple(measured["pts_ticks"]), CFR_PTS)
        self.assertEqual(measured["nb_frames"], CFR_RETAINED)
        table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
        honest = refine(
            table, (0, 3), attempt_id=ATTEMPT, tool_identity=TOOL,
            time_domain="source_frame", precision="source-frame", source_revision_id=REV,
            source_content_digest=real["sha256"], stream_index=measured["stream_index"],
            container_path=real["path"],
        )
        return real, measured, table, honest

    def test_source_frame_end_beyond_retained_enumeration_cannot_bind(self):
        """RED R1-C: ``end_ticks = 10**9`` over an 8-frame ordinal enumeration stays binding."""
        with scratch_dir("gen2_r1c_overrun") as d:
            d = pathlib.Path(d)
            _real, _measured, table, honest = self._honest_ordinal_record(d)
            self.assert_binds(honest, "the honest source_frame ordinal interval (0,3)")
            self.assertEqual((honest.get("start_ticks"), honest.get("end_ticks")), (0, 3))
            overrun = copy.deepcopy(honest)
            overrun["end_ticks"] = 10 ** 9
            self.assert_cannot_bind(
                overrun,
                f"a source_frame record whose end ordinal 10**9 is outside the retained enumeration "
                f"(0..{CFR_RETAINED - 1})",
            )
            # The producer API itself refuses the same interval; only the record predicate does not.
            api = refine(
                table, (0, 10 ** 9), attempt_id=ATTEMPT, tool_identity=TOOL,
                time_domain="source_frame", precision="source-frame", source_revision_id=REV,
                source_content_digest=honest["source_content_digest"],
                stream_index=honest["stream_index"], container_path=None,
            )
            self.assertEqual(api.get("blocked"), "SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION")

    def test_source_frame_negative_start_ordinal_cannot_bind(self):
        """RED R1-C: ``start_ticks = -5`` is not a retained presentation ordinal."""
        with scratch_dir("gen2_r1c_negative") as d:
            d = pathlib.Path(d)
            _real, _measured, _table, honest = self._honest_ordinal_record(d)
            self.assert_binds(honest, "the honest source_frame ordinal interval (0,3)")
            negative = copy.deepcopy(honest)
            negative["start_ticks"] = -5
            self.assert_cannot_bind(
                negative, "a source_frame record whose start ordinal -5 is outside the retained enumeration"
            )

    def test_source_frame_other_out_of_enumeration_endpoints_cannot_bind(self):
        """RED R1-C variant: off-by-one, degenerate and out-of-range ordinal endpoints."""
        with scratch_dir("gen2_r1c_variants") as d:
            d = pathlib.Path(d)
            _real, _measured, _table, honest = self._honest_ordinal_record(d)
            self.assert_binds(honest, "the honest source_frame ordinal interval (0,3)")
            variants = {
                "end ordinal retained+1": {"start_ticks": 0, "end_ticks": CFR_RETAINED + 1},
                "degenerate zero-width (0,0)": {"start_ticks": 0, "end_ticks": 0},
                "degenerate at the boundary (retained,retained)": {
                    "start_ticks": CFR_RETAINED,
                    "end_ticks": CFR_RETAINED,
                },
                "start at retained, end past it": {
                    "start_ticks": CFR_RETAINED,
                    "end_ticks": CFR_RETAINED + 1,
                },
            }
            for label, rewrite in variants.items():
                with self.subTest(variant=label):
                    forged = copy.deepcopy(honest)
                    forged.update(rewrite)
                    self.assert_cannot_bind(
                        forged,
                        f"a source_frame record rewritten to {label} over {CFR_RETAINED} retained frames",
                    )

    def test_source_frame_non_integer_endpoints_cannot_bind(self):
        """RED R1-C variant: bool/float endpoints are not retained presentation ordinals.

        This is the endpoint-side counterpart of the type seam recorded as MAJOR-2 in the
        root adjudication: ``0 <= True <= retained`` and ``0 <= 1.0 <= retained`` must not
        be accepted as ordinal authority.
        """
        with scratch_dir("gen2_r1c_types") as d:
            d = pathlib.Path(d)
            _real, _measured, _table, honest = self._honest_ordinal_record(d)
            self.assert_binds(honest, "the honest source_frame ordinal interval (0,3)")
            variants = {
                "end_ticks=True (bool)": {"end_ticks": True},
                "start_ticks=1.0 (float)": {"start_ticks": 1.0},
                "start_ticks=False (bool)": {"start_ticks": False},
            }
            for label, rewrite in variants.items():
                with self.subTest(variant=label):
                    forged = copy.deepcopy(honest)
                    forged.update(rewrite)
                    self.assert_cannot_bind(
                        forged, f"a source_frame record whose endpoint is {label}, not a retained ordinal"
                    )

    def test_source_frame_tail_record_with_tick_end_cannot_bind(self):
        """ALREADY_SATISFIED: a tail-flagged record whose ``end_ticks`` is a tick is refused.

        A ``source_frame`` end is an ordinal, but a tail record's end is checked against
        the measured ``duration_ts`` (a PTS tick), so a huge tick end is already refused.
        Recorded as an adversarial variant of R1-C; it must stay refused.
        """
        with scratch_dir("gen2_r1c_tail_tick") as d:
            d = pathlib.Path(d)
            _real, _measured, _table, honest = self._honest_ordinal_record(d)
            self.assert_binds(honest, "the honest source_frame ordinal interval (0,3)")
            tail_flagged = copy.deepcopy(honest)
            tail_flagged["end_ticks"] = 10 ** 9
            tail_flagged["end_is_stream_tail"] = True
            self.assert_cannot_bind(
                tail_flagged,
                "a source_frame tail record whose end_ticks is a huge PTS tick rather than the measured duration",
            )

    def test_source_pts_endpoints_already_bounded_by_enumeration_membership(self):
        """ALREADY_SATISFIED contrast: ``source_pts`` endpoints ARE bounded (T3/T1).

        The same out-of-enumeration rewrite is already refused for ``source_pts``, which
        is why the R1-C gap is specific to ``source_frame``.
        """
        with scratch_dir("gen2_r1c_source_pts") as d:
            d = pathlib.Path(d)
            real = generate_fixture("cfr_4s_shape", d, out_name="cfr_pts.mp4")
            measured = parse_iso_bmff_timing(real["path"])
            table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
            honest = refine(
                table, (0, 63), attempt_id=ATTEMPT, tool_identity=TOOL,
                time_domain="source_pts", precision="source-pts", source_revision_id=REV,
                source_content_digest=real["sha256"], stream_index=measured["stream_index"],
                container_path=real["path"],
            )
            self.assert_binds(honest, "the honest source_pts interval (0,63)")
            overrun = copy.deepcopy(honest)
            overrun["end_ticks"] = 10 ** 9
            self.assert_cannot_bind(overrun, "a source_pts record whose end tick is not a retained boundary member")
            negative = copy.deepcopy(honest)
            negative["start_ticks"] = -5
            self.assert_cannot_bind(negative, "a source_pts record whose start tick is not a retained boundary member")

    def test_positive_control_honest_source_frame_ordinal_interval_can_bind(self):
        """POSITIVE CONTROL: an honest in-enumeration ordinal interval must keep binding."""
        with scratch_dir("gen2_r1c_honest") as d:
            d = pathlib.Path(d)
            _real, _measured, _table, honest = self._honest_ordinal_record(d)
            self.assert_binds(honest, "the honest source_frame ordinal interval (0,3)")
            self.assertEqual(honest.get("time_domain"), "source_frame")
            self.assertEqual((honest.get("start_ticks"), honest.get("end_ticks")), (0, 3))
            self.assertTrue(0 <= honest["start_ticks"] < honest["end_ticks"] <= CFR_RETAINED)


if __name__ == "__main__":
    unittest.main()
