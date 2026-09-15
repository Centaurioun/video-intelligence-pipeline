"""Bounded origin traversal (Spec §7.3)."""
import unittest

from gate3.authority import (
    ORIGIN_DEPTH_BOUND, ORIGIN_MAPPING_ARTIFACT, ORIGIN_MATCH_RELATION,
    ORIGIN_MEASUREMENT_ARTIFACT,
    ORIGIN_NAMED_BYTES, R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED,
    R_ORIGIN_KIND_NOT_ADMITTED, R_ORIGIN_NOT_PRESENT, R_ORIGIN_RESOLUTION_FAILED,
    Origin, Refusal, resolve_origin, traverse_origins,
)

D = lambda c: c * 64


class TestResolveOrigin(unittest.TestCase):
    def test_absent_reference_is_not_present(self):
        out = resolve_origin({}, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,), resolver={})
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_ORIGIN_NOT_PRESENT)

    def test_empty_reference_is_not_present(self):
        out = resolve_origin({"byte_authority": {}}, consumer="binding",
                             admitted_kinds=(ORIGIN_NAMED_BYTES,), resolver={})
        self.assertEqual(out.reason, R_ORIGIN_NOT_PRESENT)

    def test_kind_not_admitted_for_consumer(self):
        rec = {"origin": {"kind": ORIGIN_MAPPING_ARTIFACT, "ref": "m1"}}
        out = resolve_origin(rec, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={(ORIGIN_MAPPING_ARTIFACT, "m1"): D("a")})
        self.assertEqual(out.reason, R_ORIGIN_KIND_NOT_ADMITTED)

    def test_resolvable_origin_returns_typed_origin(self):
        rec = {"origin": {"kind": ORIGIN_NAMED_BYTES, "ref": "/tmp/a.mp4"}}
        out = resolve_origin(rec, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={(ORIGIN_NAMED_BYTES, "/tmp/a.mp4"): D("a")})
        self.assertIsInstance(out, Origin)
        self.assertEqual(out.resolved_digest, D("a"))

    def test_unresolvable_origin_carries_nested_reason(self):
        rec = {"origin": {"kind": ORIGIN_MEASUREMENT_ARTIFACT, "ref": "/tmp/m.json"}}
        out = resolve_origin(rec, consumer="binding",
                             admitted_kinds=(ORIGIN_MEASUREMENT_ARTIFACT,), resolver={})
        self.assertEqual(out.reason, R_ORIGIN_RESOLUTION_FAILED)
        self.assertIsNotNone(out.detail)


class TestTraversal(unittest.TestCase):
    kinds = {
        "/tmp/a.mp4": ORIGIN_NAMED_BYTES,
        "art1": ORIGIN_MEASUREMENT_ARTIFACT,
        "map1": ORIGIN_MATCH_RELATION,
    }
    parent = {"/tmp/a.mp4": None, "art1": "/tmp/a.mp4", "map1": "art1"}

    def test_single_indirection_is_admitted(self):
        # R-P4 correction: the resolver must resolve EVERY ref, not only the terminal one.
        out = traverse_origins("art1", kind_of=self.kinds.get,
                               resolver=lambda k, r: D("a"),
                               parent_of=self.parent.get)
        self.assertIsInstance(out, tuple)
        self.assertEqual(len(out), 2)

    def test_depth_overflow_is_refused(self):
        # R-P4 correction: three non-terminal intermediates before any terminal
        # (mirrors the Task 14 test_depth_overflow shape).
        kinds = {"x": ORIGIN_MEASUREMENT_ARTIFACT, "y": ORIGIN_MEASUREMENT_ARTIFACT,
                 "z": ORIGIN_MEASUREMENT_ARTIFACT}
        parents = {"x": "y", "y": "z", "z": None}
        out = traverse_origins("x", kind_of=kinds.get, resolver=lambda k, r: D("a"),
                               parent_of=parents.get)
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_ORIGIN_DEPTH_EXCEEDED)

    def test_cycle_is_refused(self):
        cyc = {"x": "y", "y": "x"}
        kinds = {"x": ORIGIN_MEASUREMENT_ARTIFACT, "y": ORIGIN_MEASUREMENT_ARTIFACT}
        out = traverse_origins("x", kind_of=kinds.get, resolver=lambda k, r: D("a"),
                               parent_of=cyc.get)
        self.assertIsInstance(out, Refusal)
        self.assertIn(out.reason, (R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED))

    def test_depth_bound_value_is_two(self):
        self.assertEqual(ORIGIN_DEPTH_BOUND, 2)


if __name__ == "__main__":
    unittest.main()
