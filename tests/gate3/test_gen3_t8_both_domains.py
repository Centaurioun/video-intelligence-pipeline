"""T8 evidence presence in BOTH binding domains (owner ruling R-6, Spec §14, GEN2-BLK-2).

R-P1 root ruling.  The implementation plan's Task 6 Step 1 wrote an early-returning
``source_frame`` T8 case that ``skipTest``\\ s whenever ``"validation_results" not in rec`` and used
the stream-tail interval ``(0, len(pts_ticks))`` -- an interval ``refine()`` legitimately refuses
over the 4-frame reorder stream.  That case can never be a valid RED: this domain's T8 enforcement
pre-existed at the base SHA.  It is REPLACED here by:

1. ``TestT8SourcePtsEndToEndRED`` -- the dispositive end-to-end RED in ``source_pts``;
2. ``TestT8SourceFramePreservedGainLock`` -- a REAL, executable ``source_frame`` regression using a
   non-tail ``(0, 3)`` interval over the same reorder bytes, labelled a **preserved-gain lock**
   (already enforced at the base; explicitly NOT this task's RED);
3. ``TestT8SharedPredicateSymmetry`` -- the domain-symmetric RED on the *shared production
   authority predicate* ``_byte_authority_covers``, which is the non-vacuous proof that one
   predicate enforces T8 in both domains.

No early return, no ``skipTest``, no ``xfail``, and no assertion-free branch appears in this module.
``TestT8DoesNotOverReject`` keeps the plan's no-over-rejection control as a real assertion.
"""
import copy
import hashlib
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import (
    _binding_entry,
    _byte_authority_covers,
    _dts_evidence_ok,
    is_binding_eligible,
    refine,
)
from tests.gate3.protocol_fixtures import TOOL, write_reorder

BINDING_CHECK = "C2_named_byte_binding"
SOURCE_PTS_INTERVAL = (0, 80)
# Non-tail over the 4-frame reorder stream: ordinals 0..3 are retained, so ``end == 3 != 4`` means
# ``end_is_stream_tail is False``.  This is the interval the plan wrongly claimed was
# unconstructible; it constructs, binds honestly, and carries the measured DTS enumeration.
SOURCE_FRAME_INTERVAL = (0, 3)


class _Delete:
    pass


_DELETE = _Delete()


def _record(path, digest, domain, interval, precision):
    """An honest C2 refinement record over the named bytes in ``domain``."""
    m = parse_iso_bmff_timing(str(path))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    return refine(table, interval, attempt_id="att", tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id="rev", source_content_digest=digest,
                  stream_index=0, container_path=str(path))


def _mutate_entry(record, **changes):
    """Deep-copy ``record`` and apply ``changes`` to its C2 entry (``_DELETE`` removes a field)."""
    out = copy.deepcopy(record)
    entry = _binding_entry(out)
    if entry is None:
        raise AssertionError("fixture produced no C2 named-byte binding entry")
    for key, value in changes.items():
        if value is _DELETE:
            entry.pop(key, None)
        else:
            entry[key] = value
    out.pop("evidence_digest", None)
    return out


class _ReorderBytesFixture(unittest.TestCase):
    """Shared honest reorder bytes: PTS != DTS with ``has_b_frames > 0`` (T8 applies)."""

    def setUp(self):
        self.path = pathlib.Path(tempfile.mkdtemp()) / "reorder.mp4"
        self.digest = write_reorder(self.path)
        measured = parse_iso_bmff_timing(str(self.path))
        self.assertEqual(measured["has_b_frames"], 1)
        self.assertIs(measured["pts_equals_dts"], False)
        self.assertEqual(tuple(measured["dts_ticks"]), (0, 40, 80, 120))


class TestT8SourcePtsEndToEndRED(_ReorderBytesFixture):
    """PART 1 -- dispositive end-to-end RED for GEN2-BLK-2 in the ``source_pts`` domain.

    Before the R-6 production change ``test_deleted_dts_evidence_is_refused`` fails with
    ``AssertionError: GEN2-BLK-2: ... : False is not false``.  ``source_pts`` could bind while the
    DTS evidence the measured bytes establish was simply absent from the C2 entry.
    """

    def _honest(self):
        return _record(self.path, self.digest, "source_pts", SOURCE_PTS_INTERVAL, "source-pts")

    def test_honest_source_pts_record_binds(self):
        self.assertTrue(
            is_binding_eligible(self._honest()),
            "positive control: an honest source_pts record over reorder bytes must bind",
        )

    def test_deleted_dts_evidence_is_refused(self):
        stripped = _mutate_entry(self._honest(), dts_ticks=_DELETE)
        self.assertIsNone(_binding_entry(stripped).get("dts_ticks"))
        self.assertFalse(
            is_binding_eligible(stripped),
            "GEN2-BLK-2: source_pts must require the DTS evidence the bytes establish",
        )

    def test_masked_requirement_is_refused(self):
        masked = _mutate_entry(self._honest(), dts_evidence_required=False)
        self.assertFalse(
            is_binding_eligible(masked),
            "a source_pts record may not mask the DTS requirement the measured bytes establish",
        )

    def test_contradicting_reorder_facts_are_refused(self):
        lied = _mutate_entry(self._honest(), has_b_frames=0, pts_equals_dts=True)
        self.assertFalse(
            is_binding_eligible(lied),
            "a source_pts record may not contradict the measured reorder facts",
        )


class TestT8SourceFramePreservedGainLock(_ReorderBytesFixture):
    """PART 2 -- PRESERVED-GAIN LOCK, not a RED, for the ``source_frame`` domain.

    The ``source_frame`` T8 enforcement already existed at the base SHA: at this base
    ``is_binding_eligible(strip_dts(source_frame (0, 3)))`` is already ``False``.  These assertions
    therefore cannot be the RED for Task 6; they exist so the R-6 change (which moves the T8
    presence check out of the ``record.get("time_domain") == "source_frame"`` branch) provably does
    not disturb the domain that already enforced it.  Every assertion below passes both before and
    after the R-6 production change.
    """

    def _honest(self):
        return _record(self.path, self.digest, "source_frame", SOURCE_FRAME_INTERVAL, "source-frame")

    def test_honest_source_frame_record_binds(self):
        honest = self._honest()
        self.assertFalse(honest.get("end_is_stream_tail"),
                         "the (0, 3) interval must be non-tail for this lock to be meaningful")
        self.assertTrue(
            is_binding_eligible(honest),
            "positive control proving the non-tail source_frame fixture is real and binding-eligible",
        )

    def test_honest_source_frame_entry_carries_dts_enumeration(self):
        entry = _binding_entry(self._honest())
        self.assertIsNotNone(entry)
        self.assertTrue(entry.get("dts_ticks"), "the honest entry must carry a non-empty DTS enumeration")
        self.assertEqual(tuple(entry["dts_ticks"]), (0, 40, 80, 120))

    def test_deleted_dts_evidence_is_refused(self):
        stripped = _mutate_entry(self._honest(), dts_ticks=_DELETE)
        self.assertIsNone(_binding_entry(stripped).get("dts_ticks"))
        self.assertFalse(is_binding_eligible(stripped))

    def test_masked_requirement_is_refused(self):
        masked = _mutate_entry(self._honest(), dts_evidence_required=False)
        self.assertFalse(is_binding_eligible(masked))

    def test_contradicting_reorder_facts_are_refused(self):
        lied = _mutate_entry(self._honest(), has_b_frames=0, pts_equals_dts=True)
        self.assertFalse(is_binding_eligible(lied))


class TestT8SharedPredicateSymmetry(_ReorderBytesFixture):
    """PART 3 -- the domain-symmetric RED on the SHARED production authority predicate.

    The same reorder bytes are bound honestly in BOTH binding domains.  ``_dts_evidence_ok`` (the
    reorder-evidence self-consistency predicate) must accept both, and then, for EACH domain,
    ``_byte_authority_covers`` -- the single shared production authority gate -- must refuse the
    record whose C2 entry no longer carries the measured DTS enumeration.

    Before the R-6 production change the ``source_pts`` iteration fails with
    ``AssertionError: ... : True is not false``: the shared predicate enforced T8 presence only for
    ``source_frame``.  After the change both domains pass, proving the unification is
    domain-symmetric rather than asserted only by construction.
    """

    def _honest_by_domain(self):
        # Key order matters: ``source_pts`` is the iteration that currently escapes T8 and is the
        # intended RED surface.
        return {
            "source_pts": _record(self.path, self.digest, "source_pts", SOURCE_PTS_INTERVAL, "source-pts"),
            "source_frame": _record(self.path, self.digest, "source_frame", SOURCE_FRAME_INTERVAL,
                                    "source-frame"),
        }

    def test_dts_evidence_present_is_ok_in_both_domains(self):
        for domain, record in self._honest_by_domain().items():
            self.assertTrue(_dts_evidence_ok(record),
                            f"reorder-evidence self-consistency must accept an honest {domain} record")
            self.assertTrue(is_binding_eligible(record),
                            f"honest {domain} record over reorder bytes must bind")

    def test_shared_predicate_refuses_missing_dts_in_both_domains(self):
        for domain, record in self._honest_by_domain().items():
            stripped = _mutate_entry(record, dts_ticks=_DELETE)
            self.assertIsNone(_binding_entry(stripped).get("dts_ticks"), domain)
            self.assertFalse(
                _byte_authority_covers(stripped, _binding_entry(stripped)),
                "the shared production authority predicate must enforce T8 evidence presence in "
                f"time_domain={domain}",
            )


class TestT8DoesNotOverReject(unittest.TestCase):
    """No-over-rejection control: an intra-only stream needs no DTS evidence in ``source_pts``."""

    def test_intra_only_stream_needs_no_dts_evidence(self):
        blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40))
        path = pathlib.Path(tempfile.mkdtemp()) / "intra.mp4"
        path.write_bytes(blob)
        digest = hashlib.sha256(blob).hexdigest()
        measured = parse_iso_bmff_timing(str(path))
        # Generator-incapacity guard, ASSERTED rather than skipped: the in-repo generator emits
        # ``has_b_frames == 0`` / ``pts_equals_dts is True`` for this intra-only sample grammar
        # without ``ctts_offsets`` (verified at this base), so this control is a real assertion and
        # never an assertion-free branch.  If the generator grammar ever changes, it fails loudly
        # instead of silently not running.
        self.assertEqual(measured["has_b_frames"], 0)
        self.assertIs(measured["pts_equals_dts"], True)
        honest = _record(path, digest, "source_pts", SOURCE_PTS_INTERVAL, "source-pts")
        stripped = _mutate_entry(honest, dts_ticks=_DELETE)
        self.assertTrue(
            is_binding_eligible(stripped),
            "T8 absence must remain admissible when the stream is not reordered",
        )


if __name__ == "__main__":
    unittest.main()
