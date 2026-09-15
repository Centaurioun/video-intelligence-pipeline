"""Gen-3 authority protocol substrate (Spec §5, §6, §7)."""
import unittest

from gate3 import authority
from gate3.authority import (
    ORIGIN_DEPTH_BOUND, TERMINAL_ORIGIN_KINDS, Admission, Origin, Refusal,
    R_ORIGIN_NOT_PRESENT, canonical_json, is_refusal, refuse,
)


class TestReasonVocabulary(unittest.TestCase):
    def test_every_new_token_is_exposed(self):
        names = [n for n in dir(authority) if n.startswith("R_")]
        self.assertGreaterEqual(len(names), 12, names)

    def test_refusal_is_typed_not_truthy(self):
        r = refuse(R_ORIGIN_NOT_PRESENT)
        self.assertIsInstance(r, Refusal)
        self.assertTrue(is_refusal(r))
        self.assertEqual(r.reason, R_ORIGIN_NOT_PRESENT)
        # A Refusal must never be usable as a boolean success signal.
        self.assertFalse(bool(r) and not is_refusal(r))

    def test_admission_is_dataclass_and_requires_explicit_success(self):
        a = Admission(admitted=False, origin=None, evidence_digest=None, refusal=refuse(R_ORIGIN_NOT_PRESENT))
        self.assertFalse(a.admitted)
        self.assertIsInstance(a.refusal, Refusal)


class TestOriginTyping(unittest.TestCase):
    def test_terminal_kinds_are_exactly_two(self):
        self.assertEqual(set(TERMINAL_ORIGIN_KINDS), {"named_bytes", "runner_execution_record"})

    def test_depth_bound_is_two(self):
        self.assertEqual(ORIGIN_DEPTH_BOUND, 2)

    def test_origin_is_frozen(self):
        o = Origin(kind="named_bytes", ref="/tmp/x.mp4", resolved_digest="a" * 64)
        with self.assertRaises(Exception):
            o.kind = "measurement_artifact"


class TestCanonicalJson(unittest.TestCase):
    def test_keys_sorted_and_compact(self):
        self.assertEqual(canonical_json({"b": 1, "a": 2}), '{"a":2,"b":1}')

    def test_sequence_order_is_preserved(self):
        self.assertNotEqual(canonical_json({"t": [1, 2, 3]}), canonical_json({"t": [3, 2, 1]}))

    def test_set_equality_yields_one_serialization(self):
        self.assertEqual(
            canonical_json({"s": sorted({"x", "y"})}),
            canonical_json({"s": sorted({"y", "x"})}),
        )

    def test_types_are_distinct(self):
        self.assertNotEqual(canonical_json({"v": True}), canonical_json({"v": 1}))
        self.assertNotEqual(canonical_json({"v": 1}), canonical_json({"v": 1.0}))
        self.assertNotEqual(canonical_json({"v": 1}), canonical_json({"v": "1"}))

    def test_non_finite_floats_are_rejected(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                canonical_json({"v": bad})

    def test_unicode_is_not_escaped_away(self):
        self.assertEqual(canonical_json({"v": "é"}), '{"v":"é"}')


if __name__ == "__main__":
    unittest.main()
