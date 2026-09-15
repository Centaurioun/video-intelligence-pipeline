"""Reverse-resolution boundary regression: the selection predicate must be HALF-OPEN.

Authority
---------
``TimelinePlacement`` freezes its endpoint semantics: ``placement.py`` line 12 refuses any value
other than ``"half_open"`` with ``ValueError("outside initial scope")``, and every
``TimelinePlacement`` therefore denotes ``[timeline_start_ticks, timeline_end_ticks)``.  FR-13 makes
same-track no-overlap a construction invariant, so two placements on one track may share exactly one
boundary tick (the earlier placement's exclusive end == the later placement's inclusive origin).

Observed defect at the frozen candidate
---------------------------------------
``SyntheticRenderAdapter.resolve_output_frame`` selected a segment with an INCLUSIVE upper bound
(``lo <= frame <= hi``).  With two contiguous placements ``[0,100)`` and ``[100,200)`` the rendered
coordinate ``100`` -- which is placement 2's first presentation position -- reverse-resolved to
placement 1, and coordinate ``200`` -- outside every half-open placement -- still resolved to
placement 2.  Both are wrong reverse mappings reachable through the supported A.6/A.7 render path.

These controls execute the real production adapter and the real ``TimelinePlacement`` model; they do
not mock the predicate under test.
"""
import unittest

from gate3.mapping import HOP_TIMELINE_TO_RENDERED
from gate3.placement import TimelinePlacement
from gate3.rational import TimeBase
from gate3.render_adapter import SyntheticRenderAdapter
from gate3.timeline import TimelineDomain

PLAN_ID = "PLAN_HALF_OPEN"
PLAN_REVISION = 1


def _placements(spans):
    """Real ``TimelinePlacement`` records over one track, in order, sharing one timeline domain."""
    domain = TimelineDomain("tlA", TimeBase(1, 1000))
    return [TimelinePlacement(pid, PLAN_ID, PLAN_REVISION, f"ref-{pid}", f"dec-{pid}", "V1", i,
                              start, end, "map1", domain)
            for i, (pid, start, end) in enumerate(spans)]


def _render(placements):
    adapter = SyntheticRenderAdapter()
    plan = {"plan_id": PLAN_ID, "plan_revision": PLAN_REVISION,
            "placements": [p.placement_id for p in placements], "plan_scope": "SYNTHETIC_FIXTURE"}
    out = adapter.render(plan, placement_records=placements)
    assert out["mapping"].hop == HOP_TIMELINE_TO_RENDERED
    return adapter, out


class HalfOpenReverseResolutionTests(unittest.TestCase):
    def test_placements_declare_half_open_endpoint_semantics(self):
        """Pre-condition: the model this regression is derived from really is half-open."""
        for p in _placements([("p1", 0, 100), ("p2", 100, 200)]):
            self.assertEqual(p.endpoint_semantics, "half_open")

    def test_any_non_half_open_endpoint_semantics_is_refused(self):
        """Execute the refusal the half-open authority rests on (placement.py:12)."""
        domain = TimelineDomain("tlA", TimeBase(1, 1000))
        for bad in ("closed", "half_closed", "open", "HALF_OPEN"):
            with self.subTest(endpoint_semantics=bad):
                with self.assertRaisesRegex(ValueError, "outside initial scope"):
                    TimelinePlacement("p1", PLAN_ID, PLAN_REVISION, "ref", "dec", "V1", 0, 0, 100,
                                      "map1", domain, endpoint_semantics=bad)

    def test_interior_coordinates_resolve_to_their_own_placement(self):
        adapter, out = _render(_placements([("p1", 0, 100), ("p2", 100, 200)]))
        for frame, pid, interval in ((0, "p1", (0, 100)), (99, "p1", (0, 100)),
                                     (100, "p2", (100, 200)), (150, "p2", (100, 200)),
                                     (199, "p2", (100, 200))):
            with self.subTest(frame=frame):
                got = adapter.resolve_output_frame(out, frame)
                self.assertEqual(got["placement_id"], pid)
                self.assertEqual(tuple(got["timeline_interval"]), interval)

    def test_shared_boundary_tick_belongs_to_the_later_placement(self):
        adapter, out = _render(_placements([("p1", 0, 100), ("p2", 100, 200)]))
        got = adapter.resolve_output_frame(out, 100)
        self.assertEqual(
            got["placement_id"], "p2",
            "half-open authority: tick 100 is placement 1's exclusive end and placement 2's "
            "inclusive origin, so it must reverse-resolve to placement 2",
        )

    def test_coordinate_at_the_final_exclusive_end_resolves_to_nothing(self):
        adapter, out = _render(_placements([("p1", 0, 100), ("p2", 100, 200)]))
        got = adapter.resolve_output_frame(out, 200)
        self.assertIsNone(
            got["placement_id"],
            "half-open authority: tick 200 is outside every placement and must not resolve",
        )
        self.assertIsNone(got["source_interval"])
        self.assertIsNone(got["timeline_interval"])

    def test_gapped_placements_leave_the_gap_unresolved(self):
        adapter, out = _render(_placements([("p1", 0, 100), ("p2", 300, 400)]))
        for frame in (200, 250):
            with self.subTest(frame=frame):
                self.assertIsNone(
                    adapter.resolve_output_frame(out, frame)["placement_id"],
                    f"tick {frame} lies in the gap between two placements and must not resolve",
                )
        self.assertEqual(adapter.resolve_output_frame(out, 300)["placement_id"], "p2")

    def test_single_placement_excludes_its_own_end(self):
        adapter, out = _render(_placements([("p1", 0, 50)]))
        self.assertEqual(adapter.resolve_output_frame(out, 49)["placement_id"], "p1")
        self.assertIsNone(
            adapter.resolve_output_frame(out, 50)["placement_id"],
            "the exclusive end of the only placement is outside it and must not resolve",
        )


if __name__ == "__main__":
    unittest.main()
