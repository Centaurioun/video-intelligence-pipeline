"""Cross-language bridge wire fixtures stay valid against the Python contract."""

import json
import unittest
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[2] / "contracts" / "bridge_wire"
_EXPECTED_INVALID_CLOSURE_CASES = frozenset({
    "missing-inner-status",
    "non-string-inner-status",
    "coded-error-object-result",
    "search-status-only-success",
    "error-without-code",
    "search-hybrid-unnormalized-operation",
    "search-video-unnormalized-operation",
    "search-by-image-unnormalized-operation",
    "similarity-unnormalized-operation",
})


class BridgeWireFixtureTests(unittest.TestCase):
    def fixture(self, name):
        raw = (FIXTURES / name).read_bytes()
        self.assertTrue(raw.endswith(b"\n"), f"{name} must be one LF-terminated JSONL record")
        self.assertEqual(raw.count(b"\n"), 1, f"{name} must contain exactly one record")
        return raw.rstrip(b"\n"), json.loads(raw)

    def test_legacy_playback_request_uses_supported_occurrence_only_shape(self):
        raw, request = self.fixture("legacy-playback-request.jsonl")
        self.assertEqual(request["protocol_version"], 1)
        self.assertEqual(request["request_id"], "vip-1")
        self.assertEqual(request["operation"], "source_identity_playback")
        self.assertEqual(request["arguments"], {"occurrence_id": "occ-1"})
        self.assertTrue(raw)

    def test_legacy_playback_response_keeps_envelope_and_result_status_aligned(self):
        _, response = self.fixture("legacy-playback-response.jsonl")
        self.assertEqual(response["protocol_version"], 1)
        self.assertEqual(response["request_id"], "__VIP_REQUEST_ID__")
        self.assertEqual(response["status"], response["result"]["status"])
        self.assertEqual(response["result"]["occurrence_id"], "occ-1")

    def test_contradictory_nominal_success_fixture_is_explicit(self):
        _, response = self.fixture("contradictory-ok-error-response.jsonl")
        self.assertEqual(response["status"], "OK")
        self.assertEqual(response["result"]["status"], "OK")
        self.assertIsNotNone(response["error_code"])

    def _assert_valid_closure_envelope(self, case, envelope):
        result = envelope.get("result")
        if envelope.get("error_code"):
            self.assertIsNone(result)
            return
        self.assertIsInstance(result, dict)
        self.assertIsInstance(result.get("status"), str)
        if "operation" in case and "operation" in result:
            self.assertEqual(result["operation"], case["operation"])

    def _assert_closure_case_record(self, line, case):
        self.assertTrue(line.endswith(b"\n"))
        self.assertEqual(line.count(b"\n"), 1)
        envelope = case["envelope"]
        self.assertEqual(envelope["protocol_version"], 1)
        self.assertIsInstance(envelope["request_id"], str)
        if case["valid"]:
            self._assert_valid_closure_envelope(case, envelope)
        else:
            self.assertIn(case["case"], _EXPECTED_INVALID_CLOSURE_CASES)

    def test_closure_cases_are_unique_single_line_contract_records(self):
        raw = (FIXTURES / "closure-cases.jsonl").read_bytes()
        lines = raw.splitlines(keepends=True)
        self.assertEqual(len(lines), 17)
        cases = [json.loads(line) for line in lines]
        names = [case["case"] for case in cases]
        self.assertEqual(len(names), len(set(names)))
        for line, case in zip(lines, cases):
            self._assert_closure_case_record(line, case)


if __name__ == "__main__":
    unittest.main()
