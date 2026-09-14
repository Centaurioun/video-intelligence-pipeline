"""FR-01 RED -- named-byte-bound ordinary C2 source authority.

Authority: docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md sec.4 FR-01.

  Required result: binding-eligible C2 source coordinates/digest/stream derive from named
  bytes or a verified persisted measurement artifact. Caller-provided tables alone cannot
  create authority.
  Acceptance: forged table/digest/stream against named bytes cannot bind; honest derivation can.

Every forged case below names real synthetic container bytes and a forged caller input. The
record must not reach binding authority. The final positive control is the anti-over-rejection
oracle: honest byte-derived derivation from the same named bytes must still bind (it is
expected to pass both before and after the GREEN change).

Synthetic bytes are built with the in-repo deterministic fixture generator only; no network,
no protected media.
"""
import contextlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.evidence import may_consume_for_binding
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine

TOOL = {"name": "gate3", "version": "0.1"}

# Real named bytes: recipe cfr_4s_shape, media timescale 25, enumerated PTS
# (0, 13, 25, 38, 50, 63, 75, 88), one timing-bearing trak (stream_index 0).
REAL_PTS = (0, 13, 25, 38, 50, 63, 75, 88)
# Caller-authored PTS table that the named bytes do NOT enumerate.
FORGED_PTS = (0, 7, 14, 21, 28)
# Byte digest that is not the digest of the named bytes.
FORGED_DIGEST = "f" * 64
# Stream index that the named container does not have (it has exactly one timing trak).
FORGED_STREAM_INDEX = 7


class NamedByteAuthorityT(unittest.TestCase):
    @contextlib.contextmanager
    def named_bytes(self, name):
        """Yield (fixture, measured container facts) for real named synthetic bytes."""
        with scratch_dir(name) as d:
            o = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            m = parse_iso_bmff_timing(o["path"])
            self.assertEqual(m["pts_ticks"], REAL_PTS)
            self.assertEqual(m["source_bytes_sha256"], o["sha256"])
            self.assertEqual(m["stream_index"], 0)
            yield o, m

    def assert_cannot_bind(self, record, what):
        """A record forged against named bytes must not hold binding authority."""
        self.assertFalse(
            is_binding_eligible(record),
            f"{what} produced a binding-eligible C2 source authority record: {record!r}",
        )
        self.assertFalse(
            may_consume_for_binding(record),
            f"{what} produced a record consumable for binding: {record!r}",
        )

    def test_forged_caller_pts_table_against_named_bytes_cannot_bind(self):
        """FR-01 RED 1: a caller-authored PTS table the bytes never enumerate cannot bind."""
        with self.named_bytes("fr01_forged_table") as (o, m):
            self.assertEqual(m["nb_frames"], 8)  # the container has 0..7, not the forged table
            table = PtsTable(TimeBase(1, 25), FORGED_PTS)
            record = refine(
                table,
                (0, 28),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="rev",
                source_content_digest=o["sha256"],
                stream_index=0,
            )
            self.assert_cannot_bind(
                record,
                "forged caller PTS table (0,7,14,21,28) against named bytes enumerating (0,13,25,38,50,63,75,88)",
            )

    def test_forged_source_content_digest_against_named_bytes_cannot_bind(self):
        """FR-01 RED 2: a caller-declared digest unrelated to the named bytes cannot bind."""
        with self.named_bytes("fr01_forged_digest") as (o, m):
            self.assertNotEqual(FORGED_DIGEST, o["sha256"])
            table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
            record = refine(
                table,
                (0, 63),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="rev",
                source_content_digest=FORGED_DIGEST,
                stream_index=0,
            )
            self.assert_cannot_bind(
                record, "forged source_content_digest 'f'*64 against real named bytes"
            )

    def test_forged_stream_index_against_named_bytes_cannot_bind(self):
        """FR-01 RED 3: a caller-declared stream index absent from the bytes cannot bind."""
        with self.named_bytes("fr01_forged_stream") as (o, m):
            self.assertEqual(m["stream_count"], 1)
            self.assertGreaterEqual(FORGED_STREAM_INDEX, m["stream_count"])
            table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
            record = refine(
                table,
                (0, 63),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="rev",
                source_content_digest=o["sha256"],
                stream_index=FORGED_STREAM_INDEX,
            )
            self.assert_cannot_bind(
                record, "forged stream_index=7 against a container with exactly one timing trak"
            )

    def test_honest_digest_with_forged_pts_table_cannot_bind(self):
        """FR-01 RED 4: digest-only byte binding is insufficient; the coordinates must bind too.

        The harder case discovered by L01: the declared digest IS the honest digest of the
        named bytes, but the caller PTS table/interval is forged. A fix that only compares the
        digest against the bytes would wrongly accept this record.
        """
        with self.named_bytes("fr01_honest_digest_forged_table") as (o, _m):
            table = PtsTable(TimeBase(1, 25), FORGED_PTS)
            record = refine(
                table,
                (0, 28),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="rev",
                source_content_digest=o["sha256"],
                stream_index=0,
                container_path=o["path"],
            )
            self.assert_cannot_bind(
                record,
                "honest named-byte digest paired with a forged PTS table (0,7,14,21,28)",
            )

    def test_caller_table_without_any_named_byte_artifact_cannot_bind(self):
        """FR-01 RED 5: caller-provided tables alone cannot create authority (no artifact at all)."""
        table = PtsTable(TimeBase(1, 25), FORGED_PTS)
        record = refine(
            table,
            (0, 28),
            attempt_id="a",
            tool_identity=TOOL,
            time_domain="source_pts",
            precision="source-pts",
            source_revision_id="rev",
            source_content_digest=FORGED_DIGEST,
            stream_index=0,
        )
        self.assert_cannot_bind(
            record,
            "caller-authored table/digest/stream with no named bytes or persisted measurement artifact",
        )

    def test_honest_byte_derived_derivation_can_bind(self):
        """FR-01 positive control (ALREADY_PASSES oracle): honest derivation must still bind.

        Must hold before and after GREEN. If a fix rejects this, the repair has over-rejected
        and broken the acceptance clause 'honest derivation can'.
        """
        with self.named_bytes("fr01_honest_control") as (o, m):
            table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
            self.assertTrue(table.is_boundary_member(0))
            self.assertTrue(table.is_boundary_member(63))
            record = refine(
                table,
                (0, 63),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="rev",
                source_content_digest=m["source_bytes_sha256"],
                stream_index=m["stream_index"],
                container_path=o["path"],
            )
            self.assertNotIn(
                "blocked",
                record,
                f"honest byte-derived derivation was refused: {record!r}",
            )
            self.assertEqual(record.get("evidence_class"), "MEASURED")
            self.assertTrue(
                is_binding_eligible(record),
                f"honest byte-derived derivation is not binding-eligible: {record!r}",
            )
            self.assertTrue(
                may_consume_for_binding(record),
                f"honest byte-derived derivation cannot be consumed for binding: {record!r}",
            )


if __name__ == "__main__":
    unittest.main()
